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
from app.admin_api.pwa_shop_bridge import create_admin_pwa_shop_bridge_router
from app.db.base import Base
from app.db.models.bot_setting import BotSetting
from app.services.limit_restore import LIMIT_RESTORE_KEY, LimitRestoreSettings
from app.services.shop_recommendation_policy import SHOP_RECOMMENDATION_POLICY_KEY, ShopRecommendationPolicy
from sqlalchemy import select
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


# Shop DemandDashboardEvidence shape; ``fulfilled`` is absent on purpose.
DEMAND={'periodStart':'x','periodEnd':'y','sourceRef':None,
    'funnel':{'visits':40,'productViews':25,'qrScans':3,'externalClicks':9,'requestsCreated':2,
              'quotesIssued':1,'checkoutStarted':2,'fundsReceived':1,'verifiedSales':1,'refunded':0},
    'unmetDemand':{'status':'unknown','stockoutRequestsCount':None,'note':'n'},
    'abandonmentReasons':{'reportedVoluntary':{},'verifiedOperational':{}},
    'customerInsights':{'observedBehaviorCount':0,'voluntaryMotivationCount':0,'hypothesisCount':0,'smallSampleCount':0},
    'products':[],'secondaryPersonalizationControl':'not_applicable'}
PRD,SKU,OFR,MED='prd_'+'a'*22,'sku_'+'a'*22,'ofr_'+'a'*22,'med_'+'a'*22
MEDIA={'media':[{'id':MED,'sku_id':SKU,'evidence_id':'ev_'+'a'*22,'status':'APPROVED','rights_state':'VERIFIED_OWNED','public_renderable':True,'revision':2,'alt_tj':'x','alt_ru':'x'}]}
PIXEL=base64.b64decode('UklGRiQAAABXRUJQVlA4IBgAAAAwAQCdASoBAAEAAgA0JaQAA3AA/vuUAAA=')


def product(live):
    """One product as the Shop's owner endpoint returns it."""
    return {'product':{'id':PRD,'slug':'hsk-1-book','title_tj':'Китоби HSK 1','title_ru':'Книга HSK 1','description_tj':'Матн','description_ru':'Текст',
        'scope':'educational','status':'PUBLISHED','categories':['books'],'tags':[],'revision':4,'updated_at':NOW.isoformat(),'pending_jobs':[],
        'skus':[{'id':SKU,'variant_key':'pack=1','attributes':{},'pack_qty':1,'barcode':None,'weight_g':None,'status':'ACTIVE','revision':1,'sources':[],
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
BATCHES={'items':[{'id':'cb_'+'c'*22,'code':'B-0001','carrier_name':'QA Cargo','mode':'land',
                   'state':'dispatched','locality_tj':'Душанбе','locality_ru':'Душанбе'}],'next_offset':None}


async def check(output):
    fixture=Fixture()
    fixture.engine=create_async_engine('sqlite+aiosqlite:///:memory:',poolclass=StaticPool)
    async with fixture.engine.begin() as conn: await conn.run_sync(Base.metadata.create_all)
    fixture.sessions=async_sessionmaker(fixture.engine,expire_on_commit=False)
    await fixture.seed_payment()
    raw=Ed25519PrivateKey.generate().private_bytes(Encoding.Raw,PrivateFormat.Raw,NoEncryption())
    fixture.settings.ADMIN_PWA_SHOP_BRIDGE_ENABLED=True
    fixture.settings.ADMIN_PWA_SHOP_API_ORIGIN=SHOP
    fixture.settings.ADMIN_PWA_SHOP_BRIDGE_PRIVATE_KEY=base64.urlsafe_b64encode(raw).rstrip(b'=').decode()
    app=FastAPI()
    for factory in (create_admin_pwa_bootstrap_router,create_admin_pwa_read_router,
                    create_admin_pwa_passkey_login_router,create_admin_pwa_step_up_router,
                    create_admin_pwa_marketing_router):
        app.include_router(factory(settings_obj=fixture.settings,session_factory=fixture.sessions))
    app.include_router(create_admin_pwa_shop_bridge_router(settings_obj=fixture.settings,session_factory=fixture.sessions))
    shop_calls=[];failures=[];broken={'batches':False};paused={'new_orders':True};on_site={'live':True}
    cors={'Access-Control-Allow-Origin':ORIGIN,'Access-Control-Allow-Headers':'Authorization, Content-Type, Idempotency-Key, X-Step-Up-Receipt',
          'Access-Control-Allow-Methods':'GET, POST','Cache-Control':'private, no-store','Vary':'Origin'}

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
            elif path=='/api/v1/owner/recommendations/demand':
                params=dict(item.split('=',1) for item in query.split('&'))
                start=datetime.fromisoformat(unquote(params['periodStart']).replace('Z','+00:00'))
                end=datetime.fromisoformat(unquote(params['periodEnd']).replace('Z','+00:00'))
                assert sorted(params)==['periodEnd','periodStart'] and abs((end-start)-timedelta(days=30))<timedelta(seconds=5), params
                payload=DEMAND
            elif path=='/api/v1/owner/reports/alerts':
                payload={'alerts':[{'id':'alt_1','title':'Каталог эскирди','summary':'2 та таклиф','state':'OPEN','revision':1,'createdAt':NOW.isoformat()}]}
            elif path=='/api/v1/owner/support':
                payload={'cases':[{'id':'sup_1','order_ref':'QA-1001','message':'Буюртмам қаерда?','status':'open','reply':None,
                    'replied_at':None,'created_at':NOW.isoformat(),'revision':1,'channel':'web','customer_status':'active'}],'has_more':False,'open_count':1}
            elif path=='/api/v1/owner/step-up/bridge':
                assert json.loads(request.post_data)['assertion'].count('.')==2
                payload={'receipt_id':'receipt-1','expires_at':(NOW+timedelta(minutes=2)).isoformat()}
            elif path=='/api/v1/owner/pauses/new_orders':
                body=json.loads(request.post_data);assert len(request.headers['idempotency-key'])==32
                # Stopping is immediate; starting again carries the passkey receipt.
                assert ('x-step-up-receipt' in request.headers)==(not body['active']) and body['expected_revision']==2, (body,request.headers)
                paused['new_orders']=body['active'];payload={'scope':'new_orders','revision':3,**body}
            elif path=='/api/v1/owner/logistics/batches':
                if broken['batches']:
                    await route.fulfill(status=503,headers={**cors,'Content-Type':'application/json'},body='{"error":"unavailable"}');return
                payload=BATCHES
            else:raise AssertionError(path)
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
            await expect(duties).to_have_count(2)
            await expect(duties.nth(0)).to_contain_text(await copy(page,'shopCount_payments_to_confirm'))
            await expect(duties.nth(1)).to_contain_text(await copy(page,'shopProductQuestions'))
            await expect(page.locator('.topbar [data-action=feedback] .top-icon-badge')).to_have_text('1')
            await page.screenshot(path=str(output/'shop-home-1280.png'))
            # The bell lists the Shop's own messages and alerts.
            await page.locator('.topbar [data-action=feedback]').click()
            await expect(page.locator('#drawerTitle')).to_have_text(await copy(page,'shopInboxTitle'))
            await expect(page.locator('#drawerContent')).to_contain_text('Буюртмам қаерда?')
            await expect(page.locator('#drawerContent')).to_contain_text('Каталог эскирди')
            await expect(page.locator('#drawerContent [data-shop-admin=support]')).to_have_attribute('href',SHOP+'/admin/support')
            await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
            await duties.nth(1).click()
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
            await expect(page.locator('.shop-batch-row')).to_have_count(1)
            await expect(page.locator('.shop-batch-row .pill')).to_have_text(await copy(page,'shopBatch_dispatched'))
            unknown=await copy(page,'shopUnknown')
            await expect(page.locator('.shop-metrics .metric-value')).to_have_text([unknown]*3)
            await expect(page.locator('.shop-page')).to_contain_text(await copy(page,'shopSectionPending'))
            await expect(page.locator('.shop-page')).to_contain_text(await copy(page,'shopQueueEmpty'))

            # A failed section list keeps counts, queue and pauses visible.
            broken['batches']=True
            await page.locator('.sidebar .nav [data-route=shopBatches]').click()
            await expect(page.locator('.shop-page .alert')).to_have_text(await copy(page,'shopSectionError'))
            await expect(page.locator('.shop-metrics .metric')).to_have_count(3)
            await expect(page.locator('.shop-pauses .pill')).to_have_count(1)
            # The refresh button exists only where a read failed. A working Shop
            # has no shared header: each section starts with its own figures.
            broken['batches']=False;paused['new_orders']=False
            await page.locator('[data-action=shopRefresh]').click()
            await expect(page.locator('.shop-batch-row')).to_have_count(1)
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
            await expect(funnel).to_have_count(12)
            await expect(funnel).to_have_text(['40','25','3','9','2','1','2','1','1',unknown,'0',unknown])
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
            await expect(page.locator('.shop-product-row,.shop-batch-row,.shop-funnel')).to_have_count(0)
            # A receipt that waits for the owner reads as words, with its order.
            await expect(page.locator('.shop-metrics .metric-value')).to_have_text(['1','0'])
            receipt=page.locator('.shop-queue-row')
            await expect(receipt).to_have_count(1)
            await expect(receipt).to_contain_text(await copy(page,'shopKind_payment_receipt_review'))
            await expect(receipt).to_contain_text('QA-1001')
            await expect(receipt.locator('.pill')).to_have_text(await copy(page,'shopReason_receipt_pending'))

            # Section search stays inside the active context.
            await page.keyboard.press('Control+k')
            await expect(page.locator('#sectionSearchResults [data-route]')).to_have_count(6)
            await page.locator('#sectionSearchInput').fill('қайтариш')
            await expect(page.locator('#sectionSearchResults [data-shop-admin]')).to_have_count(2)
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
            await expect(page.locator('.shop-batch-row')).to_have_count(1)
            await page.evaluate(set_hidden,True)
            await expect(page.locator('.shop-batch-row')).to_have_count(0)
            await page.evaluate(set_hidden,False)
            await authenticate_fresh_launch(page)
            await expect(page.locator('.shop-batch-row')).to_have_count(1)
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
            # More holds the rest of the Shop, finished here or in its own admin.
            await sheet.locator('.brand-switch').click()
            rest=page.locator('#drawerContent .more-sheet-list .management-row')
            await expect(rest).to_have_count(3)
            await rest.last.click()
            await expect(page.locator('#drawerContent [data-shop-admin]')).to_have_count(15)
            assert await page.evaluate("document.querySelector('#drawerContent').scrollWidth<=document.querySelector('#drawerContent').clientWidth")
            await page.screenshot(path=str(output/'shop-sections-390.png'))
            await page.locator('.drawer-close').click();await expect(page.locator('#overlay')).to_have_count(0)
            await page.locator('.mobile-tabs [data-action=more]').click()
            await sheet.locator('.brand-switch').click()
            await sheet.locator('[data-workspace-context=hsk]').click()
            await expect(page.locator('#overlay')).to_have_count(0)
            tabs=await page.locator('.mobile-tabs button').evaluate_all('(b)=>b.map(x=>x.dataset.route||x.dataset.action)')
            assert tabs==['home','stats','users','payments','more'], tabs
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
