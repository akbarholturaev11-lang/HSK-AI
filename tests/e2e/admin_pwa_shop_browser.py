"""S41 Shop context QA: real Admin ASGI + owner bridge, fake Shop owner API.

The parent Admin PWA signs the bridge assertion itself (real Ed25519 key and
real WebAuthn session). The Shop Worker is replaced by a fixed in-browser
fixture so the four sections, unknown counts, section failure and context
switch are checked without any network call.
"""
import argparse
import asyncio
import base64
import json
import re
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import unquote

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from playwright.async_api import async_playwright, expect
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine
from sqlalchemy.pool import StaticPool

from app.admin_api.pwa_marketing import create_admin_pwa_marketing_router
from app.admin_api.pwa_portfolio import create_admin_pwa_portfolio_router
from app.admin_api.pwa_shop_bridge import create_admin_pwa_shop_bridge_router
from app.db.base import Base
from app.db.models.admin_pwa_step_up import AdminPwaStepUp
from app.db.models.bot_setting import BotSetting
from app.db.models.payment import Payment
from app.db.models.portfolio import PortfolioTransaction
from app.services.limit_restore import LIMIT_RESTORE_KEY, LimitRestoreSettings
from app.services.shop_recommendation_policy import SHOP_RECOMMENDATION_POLICY_KEY, ShopRecommendationPolicy
from sqlalchemy import select, update
from tests.e2e.admin_pwa_browser import (
    Fixture, ORIGIN, authenticate_fresh_launch, setup_fresh_login, wait_js,
    create_admin_pwa_bootstrap_router, create_admin_pwa_read_router,
    create_admin_pwa_passkey_login_router, create_admin_pwa_step_up_router,
)
from tests.e2e.admin_pwa_step_up_gate import install_step_up_gate, wait_step_up, finish_step_up

SHOP='https://shop.example.test'
NOW=datetime.now(timezone.utc).replace(microsecond=0)


def shop_overview():
    return {
        'generated_at':NOW.isoformat(),
        'sections':[
            {'section':'products','available':True,'as_of':NOW.isoformat(),'counts':{
                'products_draft':1,'products_published':2,'products_unpublished':0,
                'offers_published':3,'offers_stale':1,'sources_need_check':0,'unreviewed_new_key':9}},
            {'section':'orders','available':False,'as_of':None,
             'counts':{'needs_action':None,'open':None,'batches_open':None}},
            {'section':'finance','available':True,'as_of':NOW.isoformat(),
             'counts':{'payments_to_confirm':1,'refunds_due':0}},
            {'section':'demand','available':False,'as_of':None,
             'counts':{'requests_open':None,'unmet_searches':None}},
        ],
        'queue':{'total':2,'items':[{
            'action_id':'payment:p1','job_id':None,'section':'finance','kind':'payment_receipt_review',
            'target_kind':'payment','target_ref':'QA-1001','order_ref':'QA-1001','reason':'receipt_pending',
            'blocker_code':None,'priority':2,'created_at':NOW.isoformat(),'age_seconds':60},{
            'action_id':'job:j1','job_id':'j1','section':'products','kind':'offer.refresh',
            'target_kind':'offer','target_ref':'ofr_x','reason':'effect_unknown','blocker_code':None,
            'priority':1,'created_at':NOW.isoformat(),'age_seconds':30}]},
        'pauses':[
            {'scope':'automation','active':False,'revision':1,'reason':None,'changed_at':None},
            {'scope':'new_orders','active':True,'revision':2,'reason':'qa','changed_at':NOW.isoformat()},
        ],
    }


# The Shop's own totals; ``fulfilled`` is unknown on purpose.
DEMAND={'from':'x','until':'y','level':'product','counts':{'visits':40,'productViews':25,'qrScans':3,'requests':2,'boundOrders':1,'quotes':1,'checkouts':2,
    'fundsReceipts':1,'sales':1,'fulfilled':None,'refundTransfers':0}}
PRD,SKU,OFR,MED='prd_'+'a'*22,'sku_'+'a'*22,'ofr_'+'a'*22,'med_'+'a'*22
SRC='src_'+'a'*22
MEDIA={'media':[{'id':MED,'sku_id':SKU,'evidence_id':'ev_'+'a'*22,'status':'APPROVED','rights_state':'VERIFIED_OWNED','public_renderable':True,'revision':2,'alt_tj':'x','alt_ru':'x'}]}
PIXEL=base64.b64decode('UklGRiQAAABXRUJQVlA4IBgAAAAwAQCdASoBAAEAAgA0JaQAA3AA/vuUAAA=')


def product(live):
    """One product as the Shop's owner endpoint returns it."""
    return {'product':{'id':PRD,'slug':'hsk-1-book','title_tj':'Китоби HSK 1','title_ru':'Книга HSK 1','description_tj':'Матн','description_ru':'Текст',
        'scope':'educational','status':'PUBLISHED','categories':['books'],'tags':[],'revision':4,'updated_at':NOW.isoformat(),'pending_jobs':[],
        'skus':[{'id':SKU,'variant_key':'pack=1','attributes':{},'pack_qty':1,'barcode':None,'weight_g':None,'status':'ACTIVE','revision':1,
            'sources':[{'id':SRC,'provider':'1688','price_minor':1200,'currency':'CNY','observed_at':NOW.isoformat(),'revision':2,'monitor_interval_hours':12}],
            'offers':[{'id':OFR,'sku_id':SKU,'channel':'laklak','status':'PUBLISHED' if live else 'UNPUBLISHED','price_tjs_minor':3050,'availability_state':'in_stock',
                'available_qty':12,'observed_at':NOW.isoformat(),'expires_at':(NOW+timedelta(hours=72)).isoformat(),'fresh':True,'eta_min_days':None,'eta_max_days':None,
                'destination_ref':'https://laklak.tj/ru/products/1','revision':6 if live else 7,'updated_at':NOW.isoformat()}]}]}}


async def products_flow(page):
    """Search, one product, a price that is refused before sending, Face ID to take it off."""
    rows=page.locator('.shop-product-row')
    await expect(rows.first).to_contain_text('30,50')
    await expect(rows.nth(1).locator('.pill')).to_have_class('pill gray')
    await page.locator('#shopFind').fill('карточки')
    await expect(rows).to_have_count(1)
    await page.locator('#shopFind').fill('')
    await page.locator('[data-shop=filter][data-arg=PUBLISHED]').click()
    await expect(rows).to_have_count(1)
    await rows.first.click()
    drawer=page.locator('.drawer')
    await expect(page.locator('#drawerTitle')).to_have_text('Китоби HSK 1')
    # The picture is drawn from the owner's private read, not from a public address.
    await expect(drawer.locator('.shop-strip img')).to_have_attribute('src',re.compile('^blob:'))
    await drawer.locator('[data-shop=sources]').click()
    await expect(page.locator(f'#shopWatch-{SRC}')).to_have_value('12')
    await drawer.locator('[data-shop=back]').click()
    await drawer.locator('[data-shop=editSale]').click()
    await page.locator('#shopPrice').fill('беш')
    await drawer.locator('[data-shop=saveSale]').click()
    await expect(page.locator('#shopProblem')).to_be_visible()
    await drawer.locator('[data-shop=back]').click()
    await drawer.locator('[data-shop=unpublish]').click()
    await drawer.locator('[data-shop=unpublishNow]').click()
    await wait_step_up(page)
    await finish_step_up(page)
    # The next screen keeps the message that the last one earned.
    await expect(page.locator('#notice.show')).to_have_text('Сайтдан олинди')
    await expect(drawer.locator('.shop-head .pill')).to_have_class('pill amber')
    await page.locator('.drawer-close').click()
    await expect(page.locator('#overlay')).to_have_count(0)
    await page.locator('[data-shop=filter][data-arg=all]').click()


PRODUCTS={'categories':[{'slug':'books','label_tj':'Китобҳо','label_ru':'Книги'}],'products':[
    {'id':'prd_'+'a'*22,'slug':'hsk-1-book','title_tj':'Китоби HSK 1','title_ru':'Книга HSK 1',
     'scope':'educational','status':'PUBLISHED','categories':[],'revision':1,'updated_at':NOW.isoformat(),
     'sku_count':1,'offer_count':2,'published_offer_count':1,'stale_offer_count':1,'pending_evidence_count':0,'photo_id':MED,'price_tjs_minor':3050},
    {'id':'prd_'+'b'*22,'slug':'hsk-2-cards','title_tj':'','title_ru':'Карточки HSK 2',
     'scope':'educational','status':'DRAFT','categories':[],'revision':1,'updated_at':NOW.isoformat(),
     'sku_count':0,'offer_count':0,'published_offer_count':0,'stale_offer_count':0,'pending_evidence_count':0},
]}
ORDER,CB,CP,CASE='HSK-QA-1','cb_'+'c'*22,'cp_'+'d'*22,'cs_'+'e'*22
ORDERS={'items':[
    {'order_ref':ORDER,'label':'Чўткалар тўплами','quantity':2,'order_status':'inquiry_submitted','payment_state':'not_started','procurement_state':'not_started',
     'logistics_state':'not_started','total_tjs_minor':None,'created_at':NOW.isoformat(),'quote_prepared':True},
    {'order_ref':'HSK-QA-2','label':'Папка','quantity':1,'order_status':'active','payment_state':'verified_paid','procurement_state':'purchased',
     'logistics_state':'arrived_tj','total_tjs_minor':5000,'created_at':NOW.isoformat(),'quote_prepared':False}],'has_more':False}
ROUTE={'policy_version':1,'coverage_id':'clc_qa','coverage_revision':2,'carrier_version':3,'delivery_locality_id':'loc_dushanbe','locality_link_revision':4}
ISSUE={'order_revision':5,'draft_revision':6,'quote_revision':0,'source_review':'csr_qa','has_amounts':True,'pricing_unconfirmed':False,'routes':[{**ROUTE,
    'pickup_point_name':'Омбор','locality_tj':'Душанбе','locality_ru':'Душанбе','supplier_tjs_minor':12000,'freight_tjs_minor':2500,'freight_mode':'entrusted_agency_funds'}]}
PARCEL={'parcel':{'code':'P-1','tracking_code':'YT1','arrived_at':NOW.isoformat(),'quantity':1,'has_evidence':True},'release':None,'delivery':None,'receipt':None,
        'tracking_edit_revision':None}
TERMS={'version':1,'state':'active','seller_legal_name':'QA seller','terms_tj':'Шартҳо','terms_ru':'Условия','payment_collection_approved':True,'entrusted_freight_approved':False,
       'effective_at':NOW.isoformat(),'valid_until':'2099-01-01T00:00:00.000Z'}
PURCHASE={'order_ref':ORDER,'task_status':'ready_to_purchase','contract_kind':'custom_agency','supplier_platform':'1688','exact_variant_spec':'Бамбук, 5 дона','quantity':2,
          'source_url':'https://detail.1688.com/offer/1.html','order_revision':9,'agreed_minor':8000,'agreed_currency':'CNY','cancel_asked':0,'price_discrepancy_minor':None,'unused_principal_owed_minor':None,
          'attempt_status':None,'approved_ceiling_minor':None,'approved_currency':None,'actual_cost_minor':None,'actual_currency':None,'purchased_at':None}
SUPPORT=[{'id':'sup_1','order_ref':'QA-1001','message':'Буюртмам қаерда?','status':'open','reply':None,'replied_at':None,
          'created_at':NOW.isoformat(),'revision':1,'channel':'web','customer_status':'active'}]


BACK,ERL,RM='cs_'+'b'*22,'erl_'+'a'*16,'rm_'+'a'*22
PAYMENT={'order_ref':'QA-1001','title':'Чўткалар тўплами','instruction_id':'pin_qa','revision':3,'receiving_version':2,'account_suffix':'3141','bank_name':'QA Bank','due_minor':13500,
         'payment_state':'receipt_submitted_pending_owner','issued_at':'2026-01-01T00:00:00.000Z','expires_at':'2099-01-01T00:00:00.000Z','received_minor':0,'extra_minor':0,'remaining_minor':13500,'refund_approved':False}
RECEIPT={'id':'prs_'+'a'*22,'revision':1,'status':'pending_owner_verification','submitted_at':NOW.isoformat(),'evidence_id':'ev_'+'d'*22,'content_type':'application/pdf','reason_code':None}


def money_answer(path,query,request,sent):
    """Finance: a passkey for the exact sum and target, and one key for one bank entry."""
    path=path.removeprefix('/api/v1/owner');body=json.loads(request.post_data) if request.method=='POST' and path!='/evidence' else None
    approved=lambda:request.headers['x-step-up-receipt']=='receipt-1' and len(request.headers['idempotency-key'])==32
    if path=='/custom-commerce/payments/QA-1001':
        paid='bank' in sent
        return {'payment':{**PAYMENT,**({'payment_state':'verified_paid','revision':4,'received_minor':13500,'extra_minor':500,'remaining_minor':0} if paid else {})},
                'receipts':[{**RECEIPT,**({'status':'verified_credited'} if paid else {})}],'entries':[]}
    if path=='/custom-commerce/payments/QA-1001/bank-review':
        at=body.pop('received_at')
        assert body=={'expected_revision':3,'statement_evidence':'ev_'+'f'*22,'bank_reference':'QA-77','amount_minor':14000,'receiving_version':2,'account_suffix':'3141',
            'actual_bank_entry_verified':True,'receipt_id':RECEIPT['id']} and at=='2026-06-01T05:30:00.000Z' and approved(), (body,at)
        # The first answer is lost on the way: the second press must repeat the same operation.
        tries=sent.setdefault('bank_keys',[]);tries.append(request.headers['idempotency-key'])
        if len(tries)==1:return 'LOST'
        assert tries[0]==tries[1], tries
        sent['bank']=body;return {'status':'excess_overpaid','paid_amount_verified':True}
    if path=='/custom-commerce/money-back':
        return {'owed':[{'id':ERL,'kind':'extra_payment','order_ref':'QA-1001','amount_minor':500,'since':NOW.isoformat()}] if 'bank' in sent and 'payback' not in sent else [],
                'cancelled':[] if 'refund' in sent else [{'case_ref':BACK,'order_ref':'QA-1002','amount_minor':7000,'since':NOW.isoformat(),'step':'transfer' if 'approved' in sent else 'approve'}],'accounts_ready':True}
    if path=='/custom-commerce/money-back/'+ERL:
        at=body.pop('paid_at');assert body=={'amount_minor':500,'account_suffix':'1141','bank_reference':'QA-BACK','evidence_ref':'ev_'+'f'*22,'confirmed_actual_outgoing_bank_transfer':True} and approved(), (body,at)
        sent['payback']=body;return {'id':'bpb_1','order_ref':'QA-1001','amount_minor':500}
    if path==f'/return-cases/{BACK}/review':
        refund={'refund':{'id':'rfnd_1','amount_minor':7000,'status':'verified_refund' if 'refund' in sent else 'approved_pending','revision':1,'can_record_transfer':'refund' not in sent,'destination_version':1,'account_suffix':'1141'}}
        return {'case_review':{'revision':2,'status':'active','decision':None},**(refund if 'approved' in sent else {'eligible':{'amount_minor':7000,'destination_version':1,'destination_revision':2,'account_suffix':'1141','case_revision':2},'destination':None})}
    if path==f'/return-cases/{BACK}/refund-approval':
        assert body=={'expected_revision':2,'destination_version':1,'destination_revision':2,'confirmed_customer_destination_and_whole_unused_deposit':True} and approved(), body
        sent['approved']=body;return {'id':'rfnd_1','state':'approved_pending','paid':False}
    if path==f'/return-cases/{BACK}/refunds/rfnd_1/transfer':
        assert (body['bank_amount_minor'],body['account_suffix'],body['bank_account'],body['bank_reference'],body['expected_revision'])==(7000,'1141','8888777766661141','QA-REFUND',1) and approved(), body
        sent['refund']=body;return {'id':'rfnd_1','state':'verified_refund','paid':True}
    if path=='/receiving-methods':
        assert query=='include=permit', query
        return {'methods':[{'id':RM,'bank_name':'QA Bank','account_or_card':'•••• 3141','active':'account' in sent,'verified':'account' in sent,'version':1,'revision':1,'permit_until':'2098-01-01T00:00:00.000Z' if 'account' in sent else None,'permit_document':bool('account' in sent and sent['account']['bank_authorization_ref'])}],'more':False}
    if path=='/receiving-methods/activation-policy':return {'policy':{'version':1,'seller_legal_name':'QA seller','valid_until':'2099-01-01T00:00:00.000Z'}}
    if path==f'/receiving-methods/{RM}/state':
        if body['state']=='inactive':
            assert body=={'state':'inactive','expected_revision':1}, body
            sent.pop('account');return {'version':3,'revision':3,'active':False}
        # Without the bank's paper the record holds none, nobody says that the bank allowed it, and the account lives as long as the terms.
        until=body.pop('authorization_valid_until');paper=body['bank_authorization_ref'] is not None
        assert body=={'state':'active','expected_revision':1,'policy_version':1,'bank_authorization_ref':'ev_'+'f'*22 if paper else None,'checked_exact_bank_and_account':True,'approved_for_commercial_receipts':paper} and until.startswith('2098-01-0' if paper else '2099-01-01T00:00:00') and approved(), (body,until)
        sent['account']=body;return {'version':2,'revision':2,'active':True}
    if path=='/finance/settings':
        if request.method=='GET':return {'settings':{'version':4,'budget_tjs_minor':sent.get('limits',{}).get('budget_tjs_minor'),'protected_reserve_tjs_minor':None,'min_margin_bps':2000,'target_margin_bps':3000,'effective_at':NOW.isoformat()},'liquidity_shortage':None}
        assert body=={'expected_version':4,'budget_tjs_minor':1000000,'protected_reserve_tjs_minor':10000,'min_margin_bps':2000,'target_margin_bps':3000} and approved(), body
        sent['limits']=body;return {'version':5}
    if path=='/finance/shop-ledger':
        assert query.startswith('days=30&currency=TJS&filter=cash&offset='), query
        first=query.endswith('=0');return {'items':[{'id':'led_1','category':'cash','entry_kind':'original','accounting_effect':'increase','effective_at':NOW.isoformat(),'cash_movement':1,'proof_available':1,'amount_minor':13500 if first else -500}],'currency':'TJS','next_offset':25 if first else None}
    return None


def order_answer(path,query,request,sent):
    """The Shop's order endpoints; every write must carry exactly what the owner saw."""
    quote='/api/v1/owner/custom-commerce/quotes/'+ORDER
    if path=='/api/v1/owner/orders':
        # A quote that was sent no longer waits for the owner; here the buyer pays it at once.
        first=ORDERS['items'][0]
        if 'quote' in sent:first={**first,'quote_prepared':False,'to_purchase':'bought' not in sent,**({'order_status':'active','payment_state':'verified_paid','procurement_state':'purchased'} if 'bought' in sent else {'order_status':'awaiting_payment'})}
        return {**ORDERS,'items':[first,*ORDERS['items'][1:]]} if query=='view=active' else {'items':[],'has_more':False}
    if path=='/api/v1/owner/queue/custom-requests':return {'requests':[],'has_more':False}
    if path=='/api/v1/owner/custom-commerce/quotes':return {'items':[]}
    if path=='/api/v1/owner/custom-commerce/purchases':
        done='bought' in sent
        return {'items':[{**PURCHASE,'can_record':0 if done else 1,'source_url':None if done else PURCHASE['source_url'],**({'attempt_status':'confirmed_purchased','actual_cost_minor':7650,'actual_currency':'CNY'} if done else {})}] if 'quote' in sent else []}
    if path=='/api/v1/owner/custom-commerce/purchases/'+ORDER:
        body=json.loads(request.post_data);at=body.pop('purchased_at')
        assert body=={'result':'purchased','expected_order_revision':9,'supplier_order':'1688-77','paid_minor':7650,'evidence_ref':'ev_'+'f'*22} and at.endswith('Z'), body
        assert request.headers['x-step-up-receipt']=='receipt-1'
        sent['bought']=body;return {'state':'purchased','order_revision':10}
    if path=='/api/v1/owner/checkout-terms':
        if request.method=='GET':return {'terms':None if 'no_terms' in sent else {**TERMS,**sent.get('terms',{})}}
        body=json.loads(request.post_data);until=body.pop('valid_until')
        reviewed=body['reviewed_by_scholar_and_lawyer'];version=sent.get('terms',TERMS)['version']
        assert body=={'expected_version':version,'seller_legal_name':'QA seller','terms_tj':'Шартҳо','terms_ru':'Новые условия',('review_evidence_ref' if reviewed else 'terms_evidence_ref'):'ev_'+'f'*22,
            'seller_evidence_ref':'ev_'+'f'*22 if reviewed else None,'payment_collection_approved':True,'entrusted_freight_approved':False,'reviewed_by_scholar_and_lawyer':version==2} and until.endswith('Z'), body
        assert request.headers['x-step-up-receipt']=='receipt-1'
        sent['terms']={'version':version+1,'terms_ru':'Новые условия','reviewed_by_scholar_and_lawyer':reviewed,'seller_document':reviewed};return {'version':version+1}
    if path=='/api/v1/owner/finance/rates':
        if request.method=='GET':return {'rates':sent.get('banks') or ([sent['rate']] if 'rate' in sent else [])}
        body=json.loads(request.post_data);assert (body['currency'],body['rate_micros'],body['evidence_ref'])==('CNY',1480000,'ev_'+'f'*22) and body['observed_at'].endswith('Z'), body
        sent['rate']={'currency':'CNY','rate_micros':1480000,'observed_at':body['observed_at'],'expires_at':'2099-01-01T00:00:00.000Z'};return {'id':'fx_1'}
    if path==quote+'/draft':return {'draft':{'order_revision':5,'draft_revision':6,'shipping_estimate_minor':2500,'service_fee_minor':1500,'tentative_total_minor':16000,'expiry_hours':24}}
    if path==quote+'/decision':return {'decision':{'order_revision':5,'quote_revision':0,'state':None,'can_hold':True,'can_reject':True,'can_edit_draft':True}}
    if path==quote+'/issuance' and request.method=='GET':return {'issuance':{**ISSUE,'routes':[]} if 'quote' in sent else ISSUE}
    if path==quote+'/issuance':
        body=json.loads(request.post_data)
        assert body=={'expected_order_revision':5,'expected_draft_revision':6,'expected_quote_revision':0,'source_review':'csr_qa',**ROUTE}, body
        assert request.headers['x-step-up-receipt']=='receipt-1' and len(request.headers['idempotency-key'])==32
        sent['quote']=body;return {'quote_revision':1}
    parcel=f'/api/v1/owner/logistics/batches/{CB}'
    if path==parcel:return {'batch':BATCHES['items'][0],'tracking_code':'TR-1','accepted_at':None,'dispatched_at':None,'arrived_at':NOW.isoformat(),'released_at':None,'cost':None,
        'has_carrier_evidence':True,'parcels':[{'id':CP,'code':'P-1','order_ref':'HSK-QA-2','quantity':1,'custody':'released_to_warehouse','cost':None,'has_evidence':True}],'next_offset':None}
    if path==f'{parcel}/parcels/{CP}':return {**PARCEL,'parcel':{**PARCEL['parcel'],'tracking_code':sent.get('track','YT1')},'tracking_edit_revision':None if 'track' in sent else 9,**({} if 'given' in sent else {'reviewed_delivery':{'phase':'carrier_pending','intent_revision':4,'recipient':{'name':'Али','phone':'+992900000001','street':'Рӯдакӣ 1','locality':'Душанбе'},'request_proof':'ev_'+'f'*22 if 'delivery_req' in sent else None,'quote':None},**({'handover_edits':{'release_revision':8,'parcel_revision':9}} if 'ready' in sent else {'pickup_edits':{'order_revision':7,'parcel_revision':9}})})}
    if path=='/api/v1/owner/evidence':
        assert request.post_data_buffer and query in ('kind=delivery_proof','kind=supplier_document','kind=payment_receipt'), query
        return {'id':'ev_'+'f'*22}
    if path.endswith('/pickup-ready'):
        body=json.loads(request.post_data);assert (body['expected_order_revision'],body['expected_parcel_revision'],body['id_mode'],body['evidence_ref'])==(7,9,'name_and_phone','ev_'+'f'*22), body
        assert 'x-step-up-receipt' not in request.headers;sent['ready']=body;return {}
    if path.endswith('/handover'):
        body=json.loads(request.post_data);assert (body['expected_release_revision'],body['expected_parcel_revision'],body['confirmed_physical_handover_to_authorized_recipient'])==(8,9,True), body
        sent['given']=body;return {}
    if path=='/api/v1/owner/return-cases':return {'items':[{'case_ref':CASE,'order_ref':'HSK-QA-2','quantity':1,'reason_code':'defect_or_damaged','route':'post_receipt_return_review','custody_state':'received',
        'status':'active','evidence_status':'provided','support_assisted':0,'contract_kind':'custom_agency','title_tj':'Папка','title_ru':'Папка','line_no':1,'verified_refunded_minor':None,'finance_link':0},
        {'case_ref':BACK,'order_ref':'QA-1002','quantity':1,'reason_code':'cancel_before_purchase','route':'pre_purchase_cancellation','custody_state':'pre_purchase','status':'active','evidence_status':'unavailable','support_assisted':1,
         'contract_kind':'custom_agency','title_tj':'Қалам','title_ru':'Ручка','line_no':1,'verified_refunded_minor':None,'finance_link':1}],'next_offset':None}
    if path==f'/api/v1/owner/return-cases/{CASE}/review':
        if request.method=='GET':return {'case_review':{'revision':3,'status':'active','decision':sent.get('case')},'eligible':None,'destination':None}
        body=json.loads(request.post_data);assert body=={'expected_revision':3,'decision':'needs_evidence'}, body
        sent['case']='needs_evidence';return {'revision':4,'decision':'needs_evidence'}
    money=money_answer(path,query,request,sent)
    if money is not None:return money
    if path=='/api/v1/owner/support':return {'cases':[] if 'letter' in sent else SUPPORT,'has_more':False,'open_count':0 if 'letter' in sent else 1}
    if path=='/api/v1/owner/support/sup_1':
        body=json.loads(request.post_data);assert body=={'expected_revision':1,'status':'resolved','reply':'Эртага етиб боради.'}, body
        sent['letter']=body;return {'case':{**SUPPORT[0],'status':'resolved'}}
    p=path.removeprefix('/api/v1/owner')
    body=json.loads(request.post_data) if request.method in ('POST','PATCH') and request.post_data else None
    approved=lambda:request.headers.get('x-step-up-receipt')=='receipt-1' and len(request.headers.get('idempotency-key',''))==32
    if p=='/carrier-directory':
        return {'items':[{'id':'csv_amir1','provider_name':'Amir Cargo','provider_code':'amir','service_mode':'ordinary','status':'active','priority':10,'billing_basis':'weight_kg','tariff_rate_minor':320,'tariff_currency':'USD','min_charge_minor':None,'eta_min_days':10,'eta_max_days':14,'pickup_warehouse_address':'Душанбе 1','supports_last_mile':True,'free_storage_days':7,'paid_storage_days':14,'has_evidence':True,'version':1,'edit_revision':1,'coverage':[],'coverage_has_more':False}],'next_offset':None}
    if p=='/carrier-directory/route-localities':
        if request.method=='GET':return {'operational':[{'id':'loc_dsh','tj':'Душанбе','ru':'Душанбе'}],'customer':[{'id':'loc_dsh','tj':'Душанбе','ru':'Душанбе'}],'more':False}
        sent['locality']=body;return {'id':'loc_new'}
    if p=='/carrier-directory/drafts':
        sent['carrier']=body;return {'carrier_id':'csv_new1','version':1}
    if p==f'/skus/{SKU}/bundle':
        if request.method=='GET':return {'sku_id':SKU,'sku_revision':2,'composition':{'bundleSkuId':SKU,'version':1,'components':[{'skuId':'sku_'+'b'*22,'quantity':2}]},'potential':{'kitSku':SKU,'componentVersion':1,'potentialAssemblyKits':4,'isPhysicalStock':False,'sellableAsMarketplaceKit':False,'componentFreeUnits':{'sku_'+'b'*22:8}},'pack_history':[]}
        sent['bundle']=body;return {'revision':3,'version':2}
    if p==f'/skus/{SKU}/stock-ledger/pack':
        assert body['kit_qty']==2;sent['pack']=body;return {'kit_lot_id':'lot_1','kit_qty':2,'unit_cost_minor':3000}
    if p==f'/skus/{SKU}/replenishment':
        return {'sku_id':SKU,'observed_window_days':30,'suggestion':{'status':'ok','sku':SKU,'positionUnits':4,'ropUnits':6,'targetUnits':12,'boundedSuggestionQty':8,'belowRop':True}}
    if p=='/finance/shop-summary':
        return {'from':NOW.isoformat(),'to':NOW.isoformat(),'unverified_proof_count':0,'shared_unallocated_cost_minor':4500,'owner_work_time':{'weeks_recorded':1,'worked_minutes':150,'hours':2.5,'time_cost_tjs_minor':15000,'is_cash_expense':False},'report':{'period':'month','channel':'all','currency':'TJS','partial':False,'recognizedRevenueMinor':485000,'recognizedCostMinor':373000,'netProfitMinor':112000,'cashBalanceMinor':250000,'liabilitiesMinor':0,'inventoryValueMinor':120000}}
    if p=='/marketplace/laklak/summary':
        return {'sale_count':4,'return_count':0,'gross_sales_minor':48500,'known_fees_minor':0,'settlements_minor':48500,'receivable_minor':0}
    if p=='/marketplace/laklak/facts':
        if request.method=='GET':return {'facts':sent.get('llfacts',[])}
        sent.setdefault('llfacts',[]).append({'id':'llf_1','fact_kind':body['fact_kind'],'external_key':body['external_key'],'gross_amount_minor':body.get('gross_amount_minor'),'net_amount_minor':body.get('net_amount_minor'),'event_at':body['event_at']})
        return {'fact':sent['llfacts'][-1],'duplicate':False}
    if p=='/marketplace/laklak/commission-profiles':
        if request.method=='GET':return {'profiles':sent.get('llcomms',[])}
        assert approved(), request.headers
        sent.setdefault('llcomms',[]).append({'id':'lcp_1','profile_code':body['profile_code'],'category_key':body['category_key'],'rate_bps':body['rate_bps'],'effective_from':body['effective_from'],'effective_to':body.get('effective_to')})
        return {'profile':sent['llcomms'][-1]}
    if p=='/marketing/destinations':
        if request.method=='GET':return {'posting_enabled':False,'destinations':[{'id':'dst_ig1','platform':'instagram','provider':'zernio','handle':'@hskai.shop','externalAccountRef':'acc_ig1','channelRole':'organic_marketing','enabled':bool(sent.get('dest_on')),'capabilityState':'VERIFIED' if sent.get('dest_verified') else 'UNVERIFIED','verifiedAt':NOW.isoformat() if sent.get('dest_verified') else None,'revision':2 if sent.get('dest_verified') else 1}]}
        sent['dest']=body;return {'destination':{'id':'dst_new'}}
    if p=='/marketing/destinations/dst_ig1/state':
        assert approved(), request.headers
        if body.get('capability_state')=='VERIFIED':sent['dest_verified']=True
        if body.get('enabled') is True:
            assert sent.get('dest_verified'), 'cannot enable unverified destination'
            sent['dest_on']=True
        return {'destination':{'id':'dst_ig1','enabled':bool(sent.get('dest_on')),'capabilityState':'VERIFIED' if sent.get('dest_verified') else 'UNVERIFIED','revision':3}}
    if p=='/marketing/materials':
        if request.method=='GET':return {'materials':[{'id':'mat_1','creativeKey':'hsk1-post','locale':'tg','version':1,'headline':'Китоби HSK 1','bodyCopy':'Матн','mediaRefs':[],'state':'READY','blockerCode':None,'revision':1,'products':[{'productId':PRD}],'createdAt':NOW.isoformat(),'updatedAt':NOW.isoformat()}]}
        return {'material':{'id':'mat_2'}}
    if p=='/marketing/materials/mat_1/publications':
        return {'publications':[{'id':'pub_1','materialId':'mat_1','destinationId':'dst_ig1','channel':'instagram','provider':'zernio','state':'QUEUED','blockerCode':None,'publishedAt':None,'lastRevalidatedAt':NOW.isoformat(),'scheduledFor':None,'resumable':False,'revision':1}] if sent.get('pub') else []}
    if p=='/marketing/publications':
        assert approved(), request.headers
        sent['pub']=body;return {'job_id':'job_1','outbox_event_id':'out_1','publications':[{'id':'pub_1','state':'QUEUED'}]}
    if p=='/reports/experiments':
        return {'experiments':[{'id':'exp_qa00001','experiment_kind':'approved_copy_revision','hypothesis':'Сарлавҳаи кӯтоҳ','outcome_status':'retain','limitations_note':'Намунаи хурд','next_adjustment':'Идома диҳед'},*sent.get('eval_exps',[])]}
    if p=='/reports/experiments/evaluate':
        assert body['experimentKind']=='approved_copy_revision' and body['materialId']=='mat_1' and body['variantRevision']==2 and len(body['hypothesis'])>=10, body
        sent.setdefault('eval_exps',[]).append({'id':'exp_qa00002','experiment_kind':body['experimentKind'],'hypothesis':body['hypothesis'],'outcome_status':'unknown_insufficient_evidence','limitations_note':'Намуна кам','next_adjustment':'Идома диҳед'})
        return {'ok':True,'experiment':{'id':'exp_qa00002','outcomeStatus':'unknown_insufficient_evidence'}}
    if p=='/operations/history':
        if query=='view=audit':
            return {'kind':'audit','items':[{'created_at':NOW.isoformat(),'category':'payment','outcome':'allowed'},{'created_at':NOW.isoformat(),'category':'marketing','outcome':'denied'}]}
        if query=='view=reports':
            return {'kind':'reports','items':[{'grain':'daily','period_key':'2026-12-29','timezone':'Asia/Dushanbe','completeness':'complete','telegram_delivery_status':'sent','generated_at':NOW.isoformat()}]}
        return {'kind':'alerts','items':[]}
    if p=='/reports/campaign-outcomes/exp_qa00001':
        return {'version':1,'product':'shop','revision':2,'level':'campaign','campaign':'hsk1-q4','source':None,'from':NOW.isoformat(),'until':NOW.isoformat(),'asOf':NOW.isoformat(),'complete':True,'counts':{'requests':5,'convertedRequests':2,'sales':2,'refunds':0,'revenueMinor':19000,'returnedMinor':0,'costMinor':1000}}
    if p=='/recommendations/reviewed-complementary':
        if request.method=='GET':return {'products':[{'id':PRD,'tj':'Китоби HSK 1','ru':'Книга 1'},{'id':'prd_'+'b'*22,'tj':'Карточки HSK 2','ru':'Карточки 2'}],'links':sent.get('recs',[]),'more':False}
        sent.setdefault('recs',[]).append({'id':'cpl_1','source':body['source'],'complement':body['complement'],'active':1,'revision':1,'relation':body['relation'],'source_title':'Китоби HSK 1','complement_title':'Карточки HSK 2','reviewed':1})
        return {'id':'cpl_1','revision':1}
    if p=='/rewards/campaigns':
        if request.method=='GET':return {'rewards_enabled':False,'campaigns':[{'id':'rcmp_qa0001','campaign_kind':'per_unit_pro_qr','title_tj':'Pro QR','title_ru':'Pro QR','benefit_value':14,'max_grants':50,'granted_count':0,'budget_tjs_minor':10000,'state':'ACTIVE' if sent.get('rw_on') else 'DRAFT','revision':1}]}
        return {'campaign':{'id':'rcmp_qa0002'}}
    if p=='/rewards/campaigns/rcmp_qa0001/state':
        assert approved(), request.headers
        assert body.get('owner_approval_ref') and len(body['owner_approval_ref'])>=3, body
        sent['rw_on']=True;return {'campaign':{'id':'rcmp_qa0001','state':'ACTIVE','revision':2}}
    if p=='/rewards/campaigns/rcmp_qa0001/unit-codes':
        sent['mint']=body;return {'codes':[{'id':'pqc_qa0000001','rawCode':'HSKP-QA000001','codeHint':'0001','expiresAt':'2027-12-31T00:00:00.000Z'}]}
    if p=='/feedback/config':
        if request.method=='GET':return {'config':{'enabled':bool(sent.get('fb_on')),'quietStartHourLocal':22,'quietEndHourLocal':8,'timezone':'Asia/Dushanbe','revision':1}}
        sent['fb_on']=body['enabled'];return {'config':{'enabled':body['enabled']}}
    if p=='/feedback/episodes':
        return {'episodes':[{'id':'fep_qa0001','purchase_kind':'direct_purchase','channel':'telegram','locale':'tg','state':sent.get('fb_ep_state','ACTIVE'),'stop_reason':None,'attempts_sent':1,'reply_category':sent.get('fb_reply'),'abandoned_at':NOW.isoformat(),'expires_at':NOW.isoformat()}]}
    if p=='/feedback/episodes/fep_qa0001/reply':
        assert body['reply_category'] in ('price_unclear','delivery_time','stock_or_variant','payment_method','changed_mind','other'), body
        sent['fb_reply']=body['reply_category'];sent['fb_ep_state']='COMPLETED';return {'episode':{'id':'fep_qa0001','state':'COMPLETED'}}
    if p=='/feedback/episodes/fep_qa0001/suppress':
        assert body['reason'] in ('completed_purchase','payment_pending_or_uncertain','opted_out','account_deleted','channel_blocked'), body
        sent['fb_ep_state']='SUPPRESSED';return {'episode':{'id':'fep_qa0001','state':'SUPPRESSED'}}
    if p=='/feedback/insights':
        if request.method=='GET':return {'insights':sent.get('insights',[])}
        sent.setdefault('insights',[]).append({'id':'ins_1','topic':body['topic'],'summary':body['summary'],'sample_size':body['sample_size']})
        return {'insight':sent['insights'][-1]}
    if p=='/reports/telegram-channel':
        if request.method=='GET':return {'channel':{'id':'ch_1','chat_hint':'***9999','quiet_start_hour_local':22,'quiet_end_hour_local':8} if sent.get('tg') else None}
        sent['tg']=body;return {'channel':{'id':'ch_1','chat_hint':'***9999'}}
    if p=='/reports/quotas':
        if request.method=='GET':return {'quotas':sent.get('quotas',[])}
        sent.setdefault('quotas',[]).append({'id':'rqs_1','resourceKind':body['resourceKind'],'measuredValue':body['measuredValue'],'limitValue':body['limitValue'],'unit':body['unit'],'utilizationPct':50,'status':'ok','measuredAt':NOW.isoformat()})
        return {'quota':sent['quotas'][-1]}
    if p=='/reports/generate-reviewed':
        assert body['date']<(datetime.now(timezone.utc)+timedelta(hours=5)).strftime('%Y-%m-%d'), body
        sent['rep']=body;return {'report':{'period_key':body['date'],'grain':body['grain'],'completeness':'complete','generated_at':NOW.isoformat(),'sales':{'productViews':12,'requestsCreated':4,'verifiedSalesCount':3,'verifiedRevenueTjsMinor':14500}}}
    if p==f'/logistics/batches/{CB}/parcels/{CP}/tracking':
        assert body['expected_revision']==9 and body['tracking_code']=='YT-999', body
        sent['track']=body['tracking_code'];return {'revision':10}
    if p==f'/logistics/batches/{CB}/parcels/{CP}/delivery':
        assert body['action']=='request_sent' and body['intent_revision']==4, body
        sent['delivery_req']=True;return {'revision':5,'phase':'carrier_pending'}
    return None


async def orders_flow(page,output):
    """A parcel readied and handed over, proof asked for a return, then the prepared quote sent with Face ID."""
    drawer=page.locator('.drawer');verb=lambda name:drawer.locator(f'[data-shop={name}]').first
    proof={'name':'proof.jpg','mimeType':'image/jpeg','buffer':b'\xff\xd8\xff\xe0proof'}
    await expect(page.locator('.shop-order-row')).to_have_count(1)
    await page.locator('[data-shop=orderView][data-arg=going]').click()
    await expect(page.locator('.shop-order-row')).to_contain_text('Папка')
    await page.locator('.shop-page [data-shop=shipments]').click();await verb('shipment').click();await verb('parcel').click()
    await expect(drawer.locator('[data-shop-admin]')).to_have_count(0)
    await verb('editTracking').click();await page.locator('#shopTrackCode').fill('YT-999');await verb('saveTracking').click()
    await expect(drawer).to_contain_text('YT-999')
    await verb('deliveryForm').click();await page.locator('#shopDelDoc1').set_input_files(proof);await page.locator('#shopSure').check();await verb('saveDelivery').click()
    await verb('readyParcel').click();await verb('readyNow').click()
    # Without the proof and the tick nothing is sent.
    await expect(page.locator('#shopProblem')).to_be_visible()
    await page.locator('#shopParcelDoc').set_input_files(proof);await drawer.locator('[data-segment-value=name_and_phone]').click();await page.locator('#shopSure').check()
    await page.screenshot(path=str(output/'shop-parcel-ready-1280.png'))
    await verb('readyNow').click();await verb('giveParcel').click()
    await page.locator('#shopParcelDoc').set_input_files(proof);await page.locator('#shopSure').check();await verb('giveNow').click()
    await expect(drawer).to_contain_text('Ҳозир сиздан ҳеч нарса керак эмас.')
    await verb('back').click();await expect(page.locator('#drawerTitle')).to_have_text('B-0001');await page.locator('.drawer-close').click()
    await page.locator('.shop-page [data-shop=returns]').click();await verb('returnCase').click()
    await expect(verb('askProof')).to_be_visible();await page.screenshot(path=str(output/'shop-return-1280.png'));await verb('askProof').click()
    await expect(drawer).to_contain_text('Далил сўралди');await page.locator('.drawer-close').click()
    await page.locator('[data-shop=orderView][data-arg=requests]').click()
    await page.locator('.shop-order-row').click()
    await expect(drawer.locator('.shop-line.is-total')).to_contain_text('160 сомони')
    await verb('sendQuote').click();await wait_step_up(page);await finish_step_up(page)
    await expect(page.locator('#notice.show')).to_have_text('Нарх мижозга юборилди')
    await expect(verb('sendQuote')).to_have_count(0)
    # The buyer paid: the exact link, and what was bought is written down once, with Face ID.
    await expect(drawer.locator('a.btn')).to_have_attribute('href',PURCHASE['source_url'])
    await verb('recordPurchase').click();await verb('savePurchase').click();await expect(page.locator('#shopProblem')).to_be_visible()
    await page.locator('#shopSupplierOrder').fill('1688-77');await page.locator('#shopPaid').fill('76,5');await page.locator('#shopPurchaseDoc').set_input_files(proof)
    await page.screenshot(path=str(output/'shop-purchase-1280.png'))
    await verb('savePurchase').click();await wait_step_up(page);await finish_step_up(page)
    await expect(drawer.locator('.shop-line.is-total').last).to_contain_text('76.5 ¥');await expect(drawer.locator('a.btn')).to_have_count(0);await expect(verb('recordPurchase')).to_have_count(0)
    await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
    await page.locator('[data-shop=orderView][data-arg=going]').click();await expect(page.locator('.shop-order-row')).to_have_count(2)


async def terms_flow(page,output):
    """New contract terms with Face ID; the old text is the starting point, and the record says whether anybody reviewed it."""
    drawer=page.locator('.drawer');verb=lambda name:drawer.locator(f'[data-shop={name}]').first
    pick=lambda field:page.locator('#'+field).set_input_files({'name':field+'.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 '+field.encode()})
    await page.locator('.shop-page [data-shop=terms]').click();await expect(drawer.locator('.shop-head .pill')).to_have_text('Амал қиляпти')
    # An answer without the word on a review is shown as neither.
    await expect(drawer).not_to_contain_text('Олим ва юрист кўриги')
    await verb('editTerms').click();await expect(page.locator('#shopTermsRu')).to_have_value('Условия');await page.locator('#shopTermsRu').fill('Новые условия')
    await page.locator('#shopTermsUntil').fill('2098-01-01')
    await verb('saveTerms').click();await expect(page.locator('#shopProblem')).to_be_visible()
    # Nobody reviewed them and the seller has no paper: saved as exactly that.
    await expect(page.locator('#shopSure')).not_to_be_checked();await pick('shopTermsDoc');await page.screenshot(path=str(output/'shop-terms-1280.png'))
    await verb('saveTerms').click();await wait_step_up(page);await finish_step_up(page)
    await expect(page.locator('#notice.show')).to_have_text('Шартлар сақланди');await expect(drawer).to_contain_text('Новые условия')
    await expect(drawer.locator('.shop-line',has_text='Олим ва юрист кўриги')).to_contain_text('Бўлмаган');await expect(drawer.locator('.shop-line',has_text='Сотувчи ҳужжати')).to_contain_text('Йўқ')
    await page.screenshot(path=str(output/'shop-terms-not-reviewed-1280.png'))
    # A conclusion that comes later is a new version; only the owner says that it came.
    await verb('editTerms').click();await expect(page.locator('#shopSure')).not_to_be_checked();await pick('shopTermsDoc');await pick('shopSellerDoc')
    await page.locator('#shopTermsUntil').fill('2098-01-01');await page.locator('#shopSure').check()
    await verb('saveTerms').click();await wait_step_up(page);await finish_step_up(page)
    await expect(drawer.locator('.shop-line',has_text='Олим ва юрист кўриги')).to_contain_text('Бўлган')
    await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)


async def rate_flow(page,output,sent):
    """The rate comes from the banks by itself; without them it is entered with a picture and no Face ID."""
    drawer=page.locator('.drawer')
    await page.locator('.shop-page [data-shop=rate]').click();await drawer.locator('[data-shop=saveRate]').click()
    await expect(page.locator('#shopProblem')).to_be_visible()
    await page.locator('#shopRate').fill('1,48');await page.locator('#shopRateDoc').set_input_files({'name':'rate.jpg','mimeType':'image/jpeg','buffer':b'\xff\xd8\xff\xe0rate'})
    await drawer.locator('[data-shop=saveRate]').click()
    await expect(drawer.locator('.management-row .pill')).to_have_text('1.48 сомони');await page.screenshot(path=str(output/'shop-rate-1280.png'))
    await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
    seen=datetime.now(timezone.utc).isoformat().replace('+00:00','Z')
    sent['banks']=[{'currency':c,'rate_micros':r,'bank':'alif','observed_at':seen,'expires_at':'2099-01-01T00:00:00.000Z'} for c,r in (('CNY',1408700),('USD',9250000))]
    await page.locator('.shop-page [data-shop=rate]').click();await expect(drawer.locator('.management-row .pill')).to_have_text(['1.4087 сомони','9.25 сомони'])
    await expect(drawer).to_contain_text('Алиф');await expect(drawer).to_contain_text('Курс банкдан ўзи янгиланади.')
    await expect(drawer.locator('form,[data-shop=saveRate]')).to_have_count(0);await page.screenshot(path=str(output/'shop-rate-banks-1280.png'))
    await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)


async def money_flow(page,output):
    """A payment above the sum, its payback, a cancelled order paid back, an account opened and the limits."""
    drawer=page.locator('.drawer');verb=lambda name:drawer.locator(f'[data-shop={name}]').first
    pdf=lambda name:{'name':name+'.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 '+name.encode()}
    told=lambda text:expect(page.locator('#notice.show')).to_have_text(text)
    async def face():await wait_step_up(page);await finish_step_up(page)
    async def close():await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
    await page.locator('.shop-duties [data-shop=payment]').click();await expect(drawer.locator('.shop-line.is-total')).to_contain_text('135 сомони')
    await verb('bankSaw').click();await verb('saveBank').click();await expect(page.locator('#shopProblem')).to_be_visible()
    # Before Face ID the screen says what this very sum will do.
    await expect(page.locator('#shopForecast')).to_have_text('Сумма тўлиқ, харид очилади.')
    await page.locator('#shopBankSum').fill('100');await expect(page.locator('#shopForecast')).to_contain_text('35 сомони етишмайди')
    await page.locator('#shopBankSum').fill('140');await expect(page.locator('#shopForecast')).to_contain_text('5 сомони ортиқча')
    await page.locator('#shopBankDoc').set_input_files(pdf('bank'));await page.locator('#shopBankRef').fill('QA-77');await page.locator('#shopBankTime').fill('2026-06-01T10:30');await page.locator('#shopSure').check()
    await page.screenshot(path=str(output/'shop-bank-1280.png'))
    await verb('saveBank').click();await face()
    # The answer was lost: nothing repeats by itself and nothing typed is lost.
    await expect(page.locator('#shopProblem')).to_contain_text('Натижа номаълум');await expect(page.locator('#shopBankRef')).to_have_value('QA-77')
    await verb('saveBank').click();await face();await told('Тўлов ёзилди');await expect(drawer).to_contain_text('Ортиқча тушган');await close()
    await page.locator('.shop-page [data-shop=moneyBack]').click();await expect(drawer.locator('.management-row')).to_have_count(2);await page.screenshot(path=str(output/'shop-money-back-1280.png'))
    await verb('payback').click();await page.locator('#shopSuffix').fill('1141');await page.locator('#shopBankDoc').set_input_files(pdf('back'));await page.locator('#shopBankRef').fill('QA-BACK');await page.locator('#shopBankTime').fill('2026-06-02T10:30')
    await verb('savePayback').click();await expect(page.locator('#shopProblem')).to_be_visible();await page.locator('#shopSure').check();await verb('savePayback').click();await face();await told('Қайтарилгани ёзилди')
    await expect(drawer.locator('.management-row')).to_have_count(1);await verb('returnCase').click();await expect(drawer.locator('.shop-line.is-total')).to_contain_text('70 сомони')
    await verb('approveRefund').click();await face();await verb('recordTransfer').click()
    await page.locator('#shopBank').fill('QA Bank');await page.locator('#shopAccount').fill('8888777766661141');await page.locator('#shopBankDoc').set_input_files(pdf('refund'));await page.locator('#shopBankRef').fill('QA-REFUND');await page.locator('#shopBankTime').fill('2026-06-02T10:31');await page.locator('#shopSure').check()
    await verb('saveTransfer').click();await face();await expect(drawer).to_contain_text('Қайтарилган пул')
    await verb('back').click();await expect(drawer).to_contain_text('Қайтариладиган пул йўқ.');await close()
    await page.locator('.shop-page [data-shop=accounts]').click();await verb('accountState').click();await verb('openAccount').click();await expect(page.locator('#shopProblem')).to_be_visible()
    # A word of the bank without its paper is not taken; without both the account opens and says so.
    await page.locator('#shopSure').check();await page.locator('#shopForShop').check();await verb('openAccount').click();await expect(page.locator('#shopProblem')).to_be_visible()
    await page.locator('#shopForShop').uncheck();await page.screenshot(path=str(output/'shop-account-no-paper-1280.png'));await verb('openAccount').click();await face()
    await expect(drawer.locator('.management-row .pill')).to_have_text('Ишлаяпти');await expect(drawer.locator('.management-row')).to_contain_text('Банк ҳужжати йўқ')
    await verb('accountState').click();await verb('closeAccount').click();await face();await expect(drawer.locator('.management-row .pill')).to_have_text('Ёпиқ');await verb('accountState').click()
    await page.locator('#shopPermit').set_input_files(pdf('permit'));await page.locator('#shopPermitUntil').fill('2098-01-01');await page.locator('#shopSure').check();await page.locator('#shopForShop').check()
    await verb('openAccount').click();await face();await expect(drawer.locator('.management-row .pill')).to_have_text('Ишлаяпти');await expect(drawer.locator('.management-row')).not_to_contain_text('Банк ҳужжати йўқ');await close()
    await page.locator('.shop-page [data-shop=limits]').click();await page.locator('#shopBudget').fill('10000');await page.locator('#shopReserve').fill('100');await page.locator('#shopTargetMargin').fill('10')
    await verb('saveLimits').click();await expect(page.locator('#shopProblem')).to_be_visible();await page.locator('#shopTargetMargin').fill('30');await verb('saveLimits').click();await face();await told('Чегаралар сақланди');await close()
    await page.locator('.shop-page [data-shop=ledger]').click();await verb('ledgerMore').click();await expect(drawer.locator('.shop-sum')).to_have_text(['+135 сомони','−5 сомони']);await expect(verb('ledgerMore')).to_have_count(0);await close()


BATCHES={'items':[{'id':'cb_'+'c'*22,'code':'B-0001','carrier_name':'QA Cargo','mode':'land',
                   'state':'dispatched','locality_tj':'Душанбе','locality_ru':'Душанбе'}],'next_offset':None}


async def check(output):
    fixture=Fixture()
    fixture.engine=create_async_engine('sqlite+aiosqlite:///:memory:',poolclass=StaticPool)
    async with fixture.engine.begin() as conn: await conn.run_sync(Base.metadata.create_all)
    fixture.sessions=async_sessionmaker(fixture.engine,expire_on_commit=False)
    await fixture.seed_payment()
    # Real HSK cash flow, separate from the synthetic Shop response.
    async with fixture.sessions() as db:
        db.add_all([
            Payment(user_id=1, amount=100, currency='TJS', plan_type='1_month', payment_status='approved'),
            Payment(user_id=1, amount=10, currency='USD', plan_type='1_month', payment_status='approved'),
            PortfolioTransaction(transaction_type='expense', source='manual_expense', amount_usd=3.0,
                                 original_amount=30.0, original_currency='TJS'),
        ])
        await db.commit()
    raw=Ed25519PrivateKey.generate().private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())
    fixture.settings.ADMIN_PWA_SHOP_BRIDGE_ENABLED=True
    fixture.settings.ADMIN_PWA_SHOP_API_ORIGIN=SHOP
    fixture.settings.ADMIN_PWA_SHOP_BRIDGE_PRIVATE_KEY=base64.urlsafe_b64encode(raw).rstrip(b'=').decode()
    app=FastAPI()
    for factory in (create_admin_pwa_bootstrap_router,create_admin_pwa_read_router,
                    create_admin_pwa_passkey_login_router,create_admin_pwa_step_up_router,
                    create_admin_pwa_marketing_router,create_admin_pwa_portfolio_router):
        app.include_router(factory(settings_obj=fixture.settings,session_factory=fixture.sessions))
    app.include_router(create_admin_pwa_shop_bridge_router(settings_obj=fixture.settings,session_factory=fixture.sessions))
    shop_calls=[];failures=[];broken={'orders':False,'finance':False};paused={'new_orders':True};on_site={'live':True};sent={}
    cors={'Access-Control-Allow-Origin':ORIGIN,'Access-Control-Allow-Headers':'Authorization, Content-Type, Idempotency-Key, X-Step-Up-Receipt',
          'Access-Control-Allow-Methods':'GET, POST, PATCH','Access-Control-Expose-Headers':'X-Request-Id, Content-Disposition','Cache-Control':'private, no-store','Vary':'Origin'}

    async def shop(route):
        request=route.request;path=request.url.removeprefix(SHOP)
        query=''
        if '?' in path:path,query=path.split('?',1)
        if request.method=='OPTIONS':
            await route.fulfill(status=204,headers=cors);return
        shop_calls.append(path)
        if path=='/api/v1/owner-bridge':
            body=json.loads(request.post_data or '{}')
            assert request.headers.get('origin')==ORIGIN and list(body)==['assertion'], (request.headers,body)
            assert body['assertion'].count('.')==2
            payload={'token':'shop-owner-token','expires_at':(NOW+timedelta(minutes=15)).isoformat()}
        else:
            assert request.headers.get('authorization')=='Bearer shop-owner-token', request.headers
            if path=='/api/v1/owner/overview':
                payload=shop_overview()
                payload['pauses'][1]['active']=paused['new_orders']
            elif path=='/api/v1/owner/products':payload=PRODUCTS
            elif path=='/api/v1/owner/products/'+PRD:payload=product(on_site['live'])
            elif path==f'/api/v1/owner/skus/{SKU}/media':payload=MEDIA
            elif path==f'/api/v1/owner/media/{MED}/webp':
                await route.fulfill(status=200,headers={**cors,'Content-Type':'image/webp'},body=PIXEL);return
            elif path==f'/api/v1/owner/offers/{OFR}/publish':
                assert json.loads(request.post_data)['dry_run'] is True
                payload={'evaluation':{'eligible':True,'blockers':[]}}
            elif path=='/api/v1/owner/offers/'+OFR:
                # Taking a product off the site: a passkey bound to this content and this operation.
                body=json.loads(request.post_data)
                assert body=={'expected_revision':6,'status':'UNPUBLISHED'} and request.headers['x-step-up-receipt']=='receipt-1', (body,request.headers)
                on_site['live']=False;payload={'offer':{}}
            elif path=='/api/v1/owner/analytics/funnel-sources':
                params=dict(item.split('=',1) for item in query.split('&'))
                start=datetime.fromisoformat(unquote(params['from']).replace('Z','+00:00'))
                end=datetime.fromisoformat(unquote(params['until']).replace('Z','+00:00'))
                assert sorted(params)==['from','until'] and end<datetime.now(timezone.utc) and abs((end-start)-timedelta(days=30))<timedelta(seconds=5), params
                payload=DEMAND
            elif path=='/api/v1/owner/reports/alerts':
                payload={'alerts':[] if sent.get('alert') else [{'id':'alt_1','title':'Каталог эскирди','summary':'2 та таклиф','state':'OPEN','revision':1,
                    'canonicalActionPath':'/admin/products?record='+PRD,'createdAt':NOW.isoformat()}]}
            elif path=='/api/v1/owner/reports/alerts/alt_1/resolve':
                assert json.loads(request.post_data)=={'expected_revision':1} and len(request.headers['idempotency-key'])==32
                sent['alert']=True;payload={'state':'RESOLVED','revision':2}
            elif path=='/api/v1/owner/step-up/bridge':
                assert json.loads(request.post_data)['assertion'].count('.')==2
                payload={'receipt_id':'receipt-1','expires_at':(NOW+timedelta(minutes=2)).isoformat()}
            elif path=='/api/v1/owner/pauses/new_orders':
                body=json.loads(request.post_data);assert len(request.headers['idempotency-key'])==32
                # Stopping is immediate; starting again carries the passkey receipt.
                assert ('x-step-up-receipt' in request.headers)==(not body['active']) and body['expected_revision']==2, (body,request.headers)
                paused['new_orders']=body['active'];payload={'scope':'new_orders','revision':3,**body}
            elif path=='/api/v1/owner/finance/export':
                await route.fulfill(status=200,headers={**cors,'Content-Type':'text/csv; charset=utf-8','Content-Disposition':'attachment; filename="shop-finance-month-all.csv"'},body='fact_id,amount\r\nf1,100.00\r\n');return
            elif path=='/api/v1/owner/logistics/batches':payload=BATCHES
            elif path=='/api/v1/owner/orders' and broken['orders']:
                    await route.fulfill(status=503,headers={**cors,'Content-Type':'application/json'},body='{"error":"unavailable"}');return
            elif path=='/api/v1/owner/finance/shop-summary' and broken['finance']:
                    await route.fulfill(status=503,headers={**cors,'Content-Type':'application/json'},body='{"error":"unavailable"}');return
            else:
                payload=order_answer(path,query,request,sent)
                if payload is None:raise AssertionError(path)
                if payload=='LOST':await route.abort('connectionreset');return
        await route.fulfill(status=200,headers={**cors,'Content-Type':'application/json'},body=json.dumps(payload))

    async def serve(route):
        request=route.request
        if request.url.startswith(SHOP+'/'):await shop(route);return
        assert request.url.startswith(ORIGIN+'/'), request.url
        path=request.url.removeprefix(ORIGIN)
        if path=='/admin/sw.js': await route.abort();return
        async with AsyncClient(transport=ASGITransport(app=app),base_url=ORIGIN) as client:
            response=await client.request(request.method,path,headers=await request.all_headers(),content=request.post_data_buffer)
        if response.status_code>=400: failures.append((path,response.status_code))
        headers=dict(response.headers);headers.pop('content-length',None)
        cookies=response.headers.get_list('set-cookie')
        if cookies: headers['set-cookie']='\n'.join(cookies)
        await route.fulfill(status=response.status_code,headers=headers,body=response.content)

    copy=lambda page,key:page.evaluate('(key)=>HSKAI_ADMIN_I18N.uz[key]',key)
    try:
        async with async_playwright() as pw:
            browser=await pw.chromium.launch()
            context=await browser.new_context(viewport={'width':1280,'height':900},service_workers='block')
            await context.route('**/*',serve)
            page=await context.new_page();errors=[]
            await install_step_up_gate(page)
            page.on('pageerror',lambda error:errors.append(str(error)))
            page.on('console',lambda message:errors.append(message.text) if message.type=='error' else None)
            await setup_fresh_login(context,page,fixture)
            await page.goto(ORIGIN+'/admin/');await authenticate_fresh_launch(page)
            errors.clear();failures.clear()
            # Owner UX 2026-12-21: tapping the business name opens the choice.
            async def settled():
                # A load that finishes re-renders the whole shell and closes an
                # open menu (the next tap would reopen it). Open menus only
                # once the current screen has finished loading.
                await expect(page.locator('#root .skeleton')).to_have_count(0,timeout=15000)
            async def choose(context,place='side'):
                await settled()
                await page.locator(f'[data-menu-toggle=contextMenu-{place}]').click()
                await page.locator(f'#contextMenu-{place} [data-workspace-context={context}]').click()
            name=page.locator('.sidebar .brand-switch')
            await expect(name).to_have_attribute('aria-expanded','false')
            await settled()
            await name.click()
            menu=page.locator('#contextMenu-side')
            await expect(menu.locator('[role=menuitemradio]')).to_have_count(2)
            await expect(menu.locator('[data-workspace-context=hsk]')).to_have_attribute('aria-checked','true')
            await expect(menu.locator('[data-workspace-context=shop]')).to_be_enabled()
            await expect(menu.locator('.context-status')).to_have_count(0)
            await page.screenshot(path=str(output/'context-menu-1280.png'))
            await name.click()
            await expect(menu).to_be_hidden()
            # Background-less message and settings icons stay at the top.
            for action in ('feedback','openSettings'):
                icon=page.locator(f'.topbar [data-action={action}]')
                await expect(icon).to_be_visible()
                assert await icon.evaluate("e=>getComputedStyle(e).backgroundColor")=='rgba(0, 0, 0, 0)'
                assert await icon.evaluate("e=>getComputedStyle(e).borderTopWidth")=='0px'
            await expect(page.locator('.sidebar .nav button')).to_have_count(7)
            assert not shop_calls, shop_calls

            # Desktop: the Shop's own sections. Its overview starts with what waits
            # for the owner, each row opening the place to act.
            await choose('shop')
            await expect(page.locator('.sidebar .nav button')).to_have_count(6)
            routes=await page.locator('.sidebar .nav button').evaluate_all('(b)=>b.map(x=>x.dataset.route)')
            assert routes==['shopHome','shopProducts','shopBatches','shopFinance','shopDemand','shopSettings'], routes
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopHome'))
            duties=page.locator('.shop-duties .management-row')
            # The quote that needs only the owner's yes stands first and opens itself.
            await expect(duties).to_have_count(3)
            await expect(duties.nth(0)).to_contain_text('Чўткалар тўплами')
            # The only payment that waits opens from here in one tap.
            await expect(duties.nth(1)).to_contain_text(await copy(page,'shopKind_payment_receipt_review'))
            await expect(duties.nth(1)).to_have_attribute('data-shop','payment')
            await expect(duties.nth(2)).to_contain_text(await copy(page,'shopProductQuestions'))
            await expect(page.locator('.topbar [data-action=feedback] .top-icon-badge')).to_have_text('2')
            await page.screenshot(path=str(output/'shop-home-1280.png'))
            # The bell lists the Shop's own messages and alerts.
            await page.locator('.topbar [data-action=feedback]').click()
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'shopInboxTitle'))
            await expect(page.locator('#drawerContent')).to_contain_text('Буюртмам қаерда?')
            await expect(page.locator('#drawerContent')).to_contain_text('Каталог эскирди')
            # Money that waits is here too, and an alert opens, leads to its product and is settled.
            await expect(page.locator('#drawerContent [data-shop=payment]')).to_have_count(1)
            await page.locator('#drawerContent [data-shop=alert]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('2 та таклиф')
            await expect(page.locator('.drawer [data-shop=product]')).to_have_attribute('data-arg',PRD)
            await page.locator('.drawer [data-shop=settleAlert]').click();await expect(page.locator('#overlay')).to_have_count(0)
            await page.locator('.topbar [data-action=feedback]').click()
            await expect(page.locator('#drawerContent [data-shop=letter]')).to_have_count(1)
            await expect(page.locator('#drawerContent [data-shop=alert]')).to_have_count(0)
            # A letter opens and is answered in place.
            await page.locator('#drawerContent [data-shop=letter]').click()
            await page.locator('#shopAnswer').fill('Эртага етиб боради.')
            await page.locator('.drawer [data-shop=sendAnswer]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Очиқ хат йўқ.')
            await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
            await duties.nth(2).click()
            await expect(page.locator('.sidebar .brand-title')).to_have_text(await copy(page,'contextShop'))
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopProducts'))
            await expect(page.locator('.shop-queue-row')).to_contain_text(await copy(page,'shopKindJob'))
            await expect(page.locator('.shop-product-row')).to_have_count(2)
            await expect(page.locator('.shop-product-row').nth(1)).to_contain_text('Карточки HSK 2')
            await expect(page.locator('.shop-queue-row')).to_have_count(1)
            await expect(page.locator('.shop-queue-row .pill')).to_have_text(await copy(page,'shopReason_effect_unknown'))
            # Only what is stopped is announced; the running automation is not.
            await expect(page.locator('.shop-pauses .pill')).to_have_count(1)
            await expect(page.locator('.shop-pauses .pill.red')).to_contain_text(await copy(page,'shopPause_new_orders'))
            await expect(page.locator('[data-action=shopRefresh]')).to_have_count(0)
            assert shop_calls.count('/api/v1/owner-bridge')==1, shop_calls
            assert await page.evaluate("!document.body.innerText.includes('unreviewed_new_key')")
            await page.screenshot(path=str(output/'shop-products-1280.png'),full_page=True)

            await page.locator('.sidebar .nav [data-route=shopBatches]').click()
            unknown=await copy(page,'shopUnknown')
            await orders_flow(page,output)

            # A failed section list says so and keeps the pauses visible.
            broken['orders']=True
            await page.locator('.sidebar .nav [data-route=shopBatches]').click()
            await expect(page.locator('.shop-page .alert')).to_have_text(await copy(page,'shopSectionError'))
            await expect(page.locator('.shop-pauses .pill')).to_have_count(1)
            # The refresh button exists only where a read failed. A working Shop
            # has no shared header: each section starts with its own figures.
            broken['orders']=False;paused['new_orders']=False
            await page.locator('[data-action=shopRefresh]').click()
            await expect(page.locator('.shop-order-row')).to_have_count(2)
            await expect(page.locator('.shop-page .alert,.shop-pauses,[data-action=shopRefresh]')).to_have_count(0)
            await page.locator('.sidebar .nav [data-route=shopProducts]').click()
            await expect(page.locator('.shop-product-row')).to_have_count(2)
            await products_flow(page)
            paused['new_orders']=True
            failures.clear();errors.clear()

            await page.locator('.sidebar .nav [data-route=shopDemand]').click()
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopDemand'))
            # §11.5: the Shop's own 30-day funnel; a missing value is unknown, never zero.
            funnel=page.locator('.shop-funnel .metric-value')
            await expect(funnel).to_have_text(['40','25','3','2','1','1','2','1','1',unknown,'0'])
            await expect(page.locator('.shop-page')).to_contain_text(await copy(page,'shopDemandPeriod'))
            await page.screenshot(path=str(output/'shop-demand-1280.png'),full_page=True)

            # S11.05a: Demand links to the parent-owned learner policy (default OFF).
            # It opens over the Shop: the owner is not moved to HSK AI.
            await page.locator('[data-action=openShopPolicy]').click()
            await expect(page.locator('.sidebar .nav [data-route=shopDemand]')).to_have_class('active')
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'shopRecommendations'))
            await expect(page.locator('#shopPolicyEnabled')).to_have_value('false')
            await expect(page.locator('#shopPolicyLaklak')).to_be_checked()
            await expect(page.locator('#shopPolicyChina')).not_to_be_checked()
            for key,value in (('new_account_hours','48'),('account_interval_days','3'),('product_repeat_days','7'),('snapshot_max_age_hours','24')):
                await expect(page.locator('#shopPolicy-'+key)).to_have_value(value)
            await expect(page.locator('#drawerContent')).to_contain_text(await copy(page,'shopRegionTJ'))
            await page.screenshot(path=str(output/'shop-policy-1280.png'))
            # Out-of-range input never prepares a signed command.
            await page.locator('#shopPolicy-account_interval_days').fill('0')
            await page.locator('[data-action=managementPrepare]').click()
            await expect(page.locator('#shopPolicy-account_interval_days')).to_have_value('0')
            assert await page.evaluate('!window.stepUpWaiting')
            await page.locator('#shopPolicy-account_interval_days').fill('5')
            await page.locator('#shopPolicyEnabled').select_option('true')
            await page.locator('[data-action=managementPrepare]').click()
            await wait_step_up(page)
            await finish_step_up(page)
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'changesSaved'),timeout=15000)
            async with fixture.sessions() as db:
                stored=ShopRecommendationPolicy.from_raw(await db.scalar(select(BotSetting.value).where(
                    BotSetting.key==SHOP_RECOMMENDATION_POLICY_KEY)))
            assert stored.enabled and stored.account_interval_days==5 and not stored.china_preorder_enabled, stored
            await expect(page.locator('#overlay')).to_have_count(0,timeout=6500)
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopDemand'))

            # The gear opens the Shop's settings. Stopping orders needs no Face ID,
            # starting them again does.
            await page.locator('.topbar [data-action=openSettings]').click()
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopSettings'))
            switch=page.locator('[data-shop-pause=new_orders]')
            await expect(switch).to_have_text(await copy(page,'shopResume'))
            await page.screenshot(path=str(output/'shop-settings-1280.png'))
            await terms_flow(page,output)
            await switch.click();await page.locator('[data-action=shopPauseConfirm]').click()
            await wait_step_up(page);await finish_step_up(page)
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'changesSaved'),timeout=15000)
            await expect(switch).to_have_text(await copy(page,'shopStop'))
            await expect(page.locator('.shop-pauses')).to_have_count(0)
            await expect(page.locator('#overlay')).to_have_count(0,timeout=6500)
            await switch.click();await page.locator('[data-action=shopPauseConfirm]').click()
            await expect(switch).to_have_text(await copy(page,'shopResume'))
            assert not await page.evaluate('!!window.stepUpWaiting')
            await expect(page.locator('#overlay')).to_have_count(0,timeout=6500)

            await choose('hsk')
            await page.locator('.sidebar .nav [data-route=marketing]').click()
            await expect(page.locator('[data-marketing-kind=shop_recommendations]')).to_have_count(1)

            # A lesson back for a watched video: off by default, governed here.
            await page.locator('[data-action=adPlacementsOpen]').click()
            await page.locator('[data-marketing-kind=limit_restore]').click()
            await expect(page.locator('#limitRestoreEnabled')).to_have_value('false')
            await expect(page.locator('#limitRestoreSource')).to_have_value('shop')
            await expect(page.locator('#limitRestoreRegion')).to_have_value('TJ')
            await expect(page.locator('[data-restore-client]:checked')).to_have_count(3)
            assert await page.locator('#drawerContent').evaluate('node => node.scrollWidth <= node.clientWidth')
            await page.screenshot(path=str(output/'limit-restore-1280.png'))
            await page.locator('#limitRestoreEnabled').select_option('true')
            await page.locator('#limitRestoreCap').fill('2')
            await page.locator('#limitRestoreSource').select_option('shop_then_ads')
            await page.locator('#limitRestoreRegion').select_option('all')
            await page.locator('[data-restore-client=android]').uncheck()
            await page.locator('[data-action=managementPrepare]').click()
            await wait_step_up(page)
            await page.screenshot(path=str(output/'limit-restore-confirm-1280.png'))
            await finish_step_up(page)
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'changesSaved'),timeout=15000)
            async with fixture.sessions() as db:
                restore=LimitRestoreSettings.from_raw(await db.scalar(select(BotSetting.value).where(
                    BotSetting.key==LIMIT_RESTORE_KEY)))
            assert (restore.enabled,restore.daily_cap,restore.source,restore.region,restore.clients)==(
                True,2,'shop_then_ads','all',('miniapp','pwa')), restore
            await expect(page.locator('#overlay')).to_have_count(0,timeout=6500)
            failures.clear();errors.clear()

            await choose('shop')
            await page.locator('.sidebar .nav [data-route=shopFinance]').click()
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopFinance'))
            await rate_flow(page,output,sent)
            await expect(page.locator('.shop-product-row,.shop-order-row,.shop-funnel')).to_have_count(0)
            # A receipt that waits for the owner reads as words, with its order, and opens the payment.
            receipt=page.locator('.shop-duties .management-row')
            await expect(receipt).to_have_count(1)
            await expect(receipt).to_contain_text(await copy(page,'shopKind_payment_receipt_review'))
            await expect(receipt).to_contain_text('QA-1001 · '+await copy(page,'shopReason_receipt_pending'))
            await expect(page.locator('.shop-page [data-shop=payments] .pill')).to_have_text('1')
            await expect(page.locator('.shop-page [data-shop=moneyBack] .pill')).to_have_count(0)
            await page.screenshot(path=str(output/'shop-finance-1280.png'))
            # One sign-in may ask for ten passkeys in ten minutes; the walk so far has used them up.
            async with fixture.sessions() as db:
                await db.execute(update(AdminPwaStepUp).values(created_at=AdminPwaStepUp.created_at-timedelta(minutes=11)));await db.commit()
            await money_flow(page,output)
            # The one refused request is the answer lost on purpose.
            assert all('ERR_CONNECTION_RESET' in text for text in errors), errors
            errors.clear()

            # Section search stays inside the active context.
            await page.keyboard.press('Control+k')
            await expect(page.locator('#sectionSearchResults [data-route]')).to_have_count(6)
            await page.locator('#sectionSearchInput').fill('қайтариш')
            # Money that goes back is finished here: nothing about it is left in the Shop's own admin.
            await expect(page.locator('#sectionSearchResults [data-shop=returns]')).to_have_count(1)
            await expect(page.locator('#sectionSearchResults [data-shop=moneyBack]')).to_have_count(1)
            await expect(page.locator('#sectionSearchResults [data-shop-admin]')).to_have_count(0)
            await page.keyboard.press('Escape')
            await expect(page.locator('#overlay')).to_have_count(0)

            # Each context remembers its own section; Shop data is read again.
            before=shop_calls.count('/api/v1/owner/overview')
            await choose('hsk')
            await expect(page.locator('.sidebar .nav button')).to_have_count(7)
            # HSK AI remembers its own last section.
            await expect(page.locator('.sidebar .nav [data-route=marketing]')).to_have_class('active')
            await expect(page.locator('.shop-page')).to_have_count(0)
            await choose('shop')
            await expect(page.locator('.topbar .page-title')).to_have_text(await copy(page,'shopFinance'))
            await wait_js(page,'() => document.querySelector(".shop-page") !== null')
            assert shop_calls.count('/api/v1/owner/overview')==before+1, shop_calls

            # Mobile: four Shop tabs plus More, which carries the same switch.
            await page.set_viewport_size({'width':390,'height':844})
            tabs=await page.locator('.mobile-tabs button').evaluate_all('(b)=>b.map(x=>x.dataset.route||x.dataset.action)')
            assert tabs==['shopHome','shopProducts','shopBatches','shopFinance','more'], tabs
            await page.locator('.mobile-tabs [data-route=shopProducts]').click()
            await expect(page.locator('.shop-product-row')).to_have_count(2)
            assert await page.evaluate('document.documentElement.scrollWidth<=innerWidth')
            await page.screenshot(path=str(output/'shop-products-390.png'),full_page=True)
            # The owner stays in the Shop: leaving the app locks it and drops every
            # figure, and a new Face ID returns to the same section.
            shop_tabs=['shopHome','shopProducts','shopBatches','shopFinance','more']
            mobile_tabs=lambda:page.locator('.mobile-tabs button').evaluate_all('(b)=>b.map(x=>x.dataset.route||x.dataset.action)')
            set_hidden='''value=>{for(const [name,state] of [['hidden',value],['visibilityState',value?'hidden':'visible']])
                Object.defineProperty(document,name,{configurable:true,get:()=>state});
                document.dispatchEvent(new Event('visibilitychange'));}'''
            await page.locator('.mobile-tabs [data-route=shopBatches]').click()
            await page.locator('[data-shop=orderView][data-arg=going]').click()
            await expect(page.locator('.shop-order-row')).to_have_count(2)
            await page.evaluate(set_hidden,True)
            await expect(page.locator('.shop-order-row')).to_have_count(0)
            await page.evaluate(set_hidden,False)
            await authenticate_fresh_launch(page)
            await page.locator('[data-shop=orderView][data-arg=going]').click()
            await expect(page.locator('.shop-order-row')).to_have_count(2)
            assert await mobile_tabs()==shop_tabs, await mobile_tabs()
            # Reopened or updated: the business is kept, and it is the only word stored.
            await page.reload();await authenticate_fresh_launch(page)
            await expect(page.locator('.shop-duties .management-row')).to_have_count(2)
            assert await mobile_tabs()==shop_tabs, await mobile_tabs()
            assert await page.evaluate('JSON.stringify({...localStorage})')=='{"hskai.admin.business":"shop"}'
            # Without a bridge the Shop cannot open, so HSK AI does; it returns with it.
            fixture.settings.ADMIN_PWA_SHOP_BRIDGE_ENABLED=False
            await page.reload();await authenticate_fresh_launch(page)
            assert await mobile_tabs()==['home','stats','users','payments','more'], await mobile_tabs()
            fixture.settings.ADMIN_PWA_SHOP_BRIDGE_ENABLED=True
            await page.reload();await authenticate_fresh_launch(page)
            await expect(page.locator('.shop-duties .management-row')).to_have_count(2)
            failures.clear();errors.clear()

            await page.locator('.mobile-tabs [data-action=more]').click()
            sheet=page.locator('#drawerContent .context-dropdown')
            await sheet.locator('.brand-switch').click()
            await expect(sheet.locator('[role=menuitemradio]')).to_have_count(2)
            await page.screenshot(path=str(output/'shop-more-390.png'))
            # More holds the rest of the Shop: all operational sections open natively here,
            # leaving ONLY settings (Agent OAuth connections) as a link to the Shop.
            await sheet.locator('.brand-switch').click()
            rest=page.locator('#drawerContent .more-sheet-list .management-row')
            await expect(rest).to_have_count(3)
            await rest.last.click()
            await expect(page.locator('#drawerContent [data-shop-admin]')).to_have_count(1)
            await expect(page.locator('#drawerContent [data-shop-admin=settings]')).to_have_count(1)
            await expect(page.locator('#drawerContent [data-shop]')).to_have_count(10)
            assert await page.evaluate("document.querySelector('#drawerContent').scrollWidth<=document.querySelector('#drawerContent').clientWidth")
            await page.screenshot(path=str(output/'shop-sections-390.png'))
            # Walk the new Variant B native sheets through the real browser + passkey step-up.
            async with fixture.sessions() as db:
                await db.execute(update(AdminPwaStepUp).values(created_at=AdminPwaStepUp.created_at-timedelta(minutes=11)));await db.commit()
            pdf={'name':'doc.pdf','mimeType':'application/pdf','buffer':b'%PDF-1.4 doc'}
            # 1) Carriers
            await page.locator('#drawerContent [data-shop=carriers]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Amir Cargo')
            await page.locator('.drawer-close').click()
            # 2) Bundles & Replenishment
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=bundles]').click()
            await page.locator('#drawerContent [data-shop=bundleProduct]').first.click()
            await expect(page.locator('#drawerContent')).to_contain_text('4')
            await page.locator('.drawer [data-shop=packKit]').click()
            await page.locator('#shopPackQty').fill('2')
            await page.locator('.drawer [data-shop=savePackKit]').click()
            await expect(page.locator('#notice.show')).to_have_text('Тўплам омборга йиғилди')
            await page.locator('.drawer [data-shop=bundleSku][data-arg=replenish]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('8')
            await page.locator('.drawer-close').click()
            # 3) A06.1 Finance Summary & CSV + LakLak commission profile (Face ID)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=financeSummary]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('4')
            await page.locator('.drawer [data-shop=downloadFinanceCsv]').click()
            await expect(page.locator('#notice.show')).to_have_text('CSV юклаб олинди')
            await page.locator('.drawer-close').click()
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=laklakSales]').click()
            await page.locator('.drawer [data-shop=laklakCommissions]').click()
            await page.locator('.drawer [data-shop=newLaklakCommission]').click()
            await page.locator('#shopCommCode').fill('LL2027')
            await page.locator('#shopCommRate').fill('5')
            await page.locator('#shopCommDoc').set_input_files(pdf)
            await page.locator('.drawer [data-shop=saveLaklakCommission]').click()
            await wait_step_up(page);await finish_step_up(page)
            await expect(page.locator('#notice.show')).to_have_text('Комиссия профили сақланди')
            await page.locator('.drawer-close').click()
            # 4) Marketing (verify then enable destination + publish post with Face ID + experiment outcome)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=marketing]').click()
            await page.locator('.drawer [data-shop=toggleDest][data-arg="dst_ig1:verify"]').click()
            await wait_step_up(page);await finish_step_up(page)
            await page.locator('.drawer [data-shop=toggleDest][data-arg="dst_ig1:enable"]').click()
            await wait_step_up(page);await finish_step_up(page)
            await expect(page.locator('#drawerContent .pill.green')).to_have_text('Тасдиқланган')
            await page.locator('.drawer [data-shop=marketing][data-arg=materials]').click()
            await expect(page.locator('#drawerContent .pill.green')).to_have_text('Тайёр')
            await page.locator('.drawer [data-shop=material]').first.click()
            await expect(page.locator('#drawerContent')).to_contain_text('Матн')
            await page.locator('.drawer [data-shop=publishMaterial]').click()
            await page.locator('.drawer [data-shop=sendPublish]').click()
            await wait_step_up(page);await finish_step_up(page)
            await expect(page.locator('#notice.show')).to_have_text('Пост навбатга қўйилди')
            await expect(page.locator('#drawerContent')).to_contain_text('@hskai.shop')
            await page.locator('.drawer [data-shop=back]').click()
            await page.locator('.drawer [data-shop=marketing][data-arg=experiments]').click()
            await page.locator('.drawer [data-shop=experimentOutcome]').first.click()
            await expect(page.locator('#drawerContent')).to_contain_text('190 сомони')
            await page.locator('.drawer [data-shop=back]').click()
            await page.locator('.drawer [data-shop=evaluateExperiment]').click()
            await page.locator('#shopExpHyp').fill('Янги сарлавҳа натижани оширади')
            await page.locator('.drawer [data-shop=saveExperimentEval]').click()
            await expect(page.locator('#notice.show')).to_have_text('Тажриба баҳоланди')
            await expect(page.locator('#drawerContent')).to_contain_text('Янги сарлавҳа натижани оширади')
            await page.locator('.drawer-close').click()
            # 5) Recommendations (curated pair)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=recommendations]').click()
            await page.locator('.drawer [data-shop=newComplement]').click()
            await page.locator('#shopRecDoc').set_input_files(pdf)
            await page.locator('#shopSure').check()
            await page.locator('.drawer [data-shop=saveComplement]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Китоби HSK 1 → Карточки HSK 2')
            await page.locator('.drawer-close').click()
            # 6) P7 Rewards (activate with Face ID + mint rawCode)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=rewards]').click()
            await page.locator('.drawer [data-shop=reward]').first.click()
            await page.locator('.drawer [data-shop=rewardState][data-arg="rcmp_qa0001:ACTIVE"]').click()
            await wait_step_up(page);await finish_step_up(page)
            await expect(page.locator('#drawerContent .pill.green')).to_have_text('Фаол')
            await page.locator('.drawer [data-shop=reward]').first.click()
            await page.locator('.drawer [data-shop=mintCodes]').click()
            await page.locator('.drawer [data-shop=saveMintCodes]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('HSKP-QA000001')
            await page.locator('.drawer-close').click()
            # 7) Feedback (PATCH config + episode reply enum) & Ops Reports (Telegram channel + Report with verifiedSalesCount)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=feedback]').click()
            await page.locator('.drawer [data-shop=toggleFeedback]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Фикр сўраш ёқилган')
            await page.locator('.drawer [data-shop=feedbackEpisode]').first.click()
            await page.locator('#shopFbCat').select_option('delivery_time')
            await page.locator('.drawer [data-shop=saveEpisodeReply]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Етказиш муддати')
            await page.locator('.drawer-close').click()
            await page.locator('.mobile-tabs [data-action=more]').click()
            await page.locator('#drawerContent .more-sheet-list .management-row').last.click()
            await page.locator('#drawerContent [data-shop=opsReports]').click()
            await page.locator('#shopTgChat').fill('123459999')
            await page.locator('.drawer [data-shop=saveTgChannel]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('***9999')
            await page.locator('.drawer [data-shop=opsReports][data-arg=report]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('2026-12-29')
            await page.locator('.drawer [data-shop=runReviewedReport]').click()
            await expect(page.locator('#shopRepOut')).to_contain_text('Тўлиқ')
            await expect(page.locator('#shopRepOut')).to_contain_text('145 сомони')
            await page.locator('.drawer [data-shop=opsReports][data-arg=audit]').click()
            await expect(page.locator('#drawerContent')).to_contain_text('Тўловлар')
            await expect(page.locator('#drawerContent')).to_contain_text('Бажарилди')
            await expect(page.locator('#drawerContent')).to_contain_text('Рад этилди')
            await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await sheet.locator('.brand-switch').click()
            await sheet.locator('[data-workspace-context=hsk]').click()
            await expect(page.locator('#overlay')).to_have_count(0)
            tabs=await page.locator('.mobile-tabs button').evaluate_all('(b)=>b.map(x=>x.dataset.route||x.dataset.action)')
            assert tabs==['home','stats','users','payments','more'], tabs
            # Consolidated management finance (Task 18.6, S08.04d): HSK AI + Shop TJS aligned
            # without double-counting shared cost or owner hours, and graceful fallback when Shop is offline.
            await page.locator('.mobile-tabs [data-route=payments]').click()
            await settled()
            await page.locator('#finance-tab-portfolio').click()
            await settled()
            await page.locator('[data-economics-more] > summary').click()
            cons=page.locator('[data-consolidated-finance]')
            await expect(cons).to_contain_text('Умумий бошқарув молияси')
            await expect(cons).to_contain_text('4850.00 TJS')
            await expect(cons).to_contain_text('45.00 TJS')
            await expect(cons).to_contain_text('2.50')
            # HSK 100 − 30 = 70 TJS. Add only the Shop's TJS net of 1120.
            net = cons.locator('tbody tr td:nth-child(4)')
            await expect(net).to_have_text(['70.00 TJS', '1120.00 TJS', '1190.00 TJS'])
            await expect(cons).to_contain_text('10.00 USD')
            await expect(cons).not_to_contain_text('[object Object]')
            await page.screenshot(path=str(output/'consolidated-finance-390.png'))
            broken['finance']=True
            await page.locator('#finance-tab-payments').click()
            await page.locator('#finance-tab-portfolio').click()
            await expect(cons).to_contain_text('Дўкон молияси вақтинча олинмади')
            assert all('503' in text for text in errors), errors
            errors.clear()
            broken['finance']=False
            await cons.locator('[data-action=shopEconomicsRetry]').click()
            await expect(cons).to_contain_text('4850.00 TJS')
            await expect(net).to_have_text(['70.00 TJS', '1120.00 TJS', '1190.00 TJS'])
            assert not errors, (errors,failures)
            assert not failures, failures
            # Assertions are complete; a section read still in flight after the
            # last switch must not turn teardown into a failure (seen on Linux CI).
            await context.unroute_all(behavior='ignoreErrors')
            await browser.close()
        print('Shop context: owner bridge exchange, four sections, unknown counts, isolated section failure, '
              '30-day demand funnel, signed parent recommendation policy, '
              'context memory with fresh reads, scoped search and mobile More switch at 1280/390 passed')
    finally: await fixture.engine.dispose()


async def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',required=True)
    output=Path(parser.parse_args().output);output.mkdir(parents=True,exist_ok=True)
    await check(output)


if __name__=='__main__': asyncio.run(main())
