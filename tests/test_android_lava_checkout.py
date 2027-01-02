"""Native Direct transport: real shared invoice/offer ledger, no PWA credential fallback."""
import unittest
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from sqlalchemy import select
from app.db.models.user import User
from app.db.models.lava import LavaInvoice
from app.db.models.pwa_exit_offer import PwaExitOffer
from app.db.models.subscription_entry_event import SubscriptionEntryEvent
from app.services.desktop_auth_service import DesktopAuthService, DesktopAuthError
from app.services.lava.config import LavaConfigService
from app.services.conversion_funnel_service import ConversionFunnelService
from tests import test_lava_checkout_api as base
from tests.test_pwa_exit_offer import config


class AndroidLavaCheckoutTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await base.LavaCheckoutApiTests.asyncSetUp(self)
        async with self.sessions() as db:
            await LavaConfigService(db).save(config())
            db.add(User(id=2, telegram_id=None, full_name="Native owner", language="tj", status="free"))
            await db.commit()
        self.fake.promo_codes["HSKEXIT20"] = 20
        self.actor = 1
        self.platform = "android"
        async def authenticate(token):
            if token != "verified":
                raise DesktopAuthError("desktop_auth_invalid", status_code=401)
            async with self.sessions() as db:
                user = await db.get(User, self.actor)
                return SimpleNamespace(user=user, device=SimpleNamespace(platform=self.platform))
        self.auth = patch.object(DesktopAuthService, "authenticate", side_effect=authenticate)
        self.auth.start(); self.addCleanup(self.auth.stop)
        self.events = patch.object(ConversionFunnelService, "record", new=AsyncMock(return_value=True))
        self.funnel = self.events.start(); self.addCleanup(self.events.stop)

    async def asyncTearDown(self):
        await base.LavaCheckoutApiTests.asyncTearDown(self)

    async def post(self, action, body=None, **headers):
        return await self.client.post("/api/v3/android/subscription/lava/" + action,
            json=body or {}, headers={"Authorization": "Bearer verified", "X-HSK-Android-Channel": "direct",
                                    "X-HSK-Lava-Capability": "1", **headers})

    async def test_native_catalog_fetch_releases_auth_and_overview_connections(self):
        import httpx
        from sqlalchemy import event
        from app.services.lava.client import LavaClient
        from tests.lava_fakes import API_KEY
        checked=[0]
        def out(*args):checked[0]+=1
        def back(*args):checked[0]-=1
        def provider(request):
            self.assertEqual(checked[0],0,request.url.path)
            return self.fake.handler(request)
        self.runtime.client_factory=lambda:LavaClient(api_key=API_KEY,transport=httpx.MockTransport(provider))
        self.fake.prices['MONTHLY']='12.00';self.fake.rub_prices={'MONTHLY':'649.00'}
        event.listen(self.engine.sync_engine,'checkout',out);event.listen(self.engine.sync_engine,'checkin',back)
        try:
            response=await self.post('overview',{'origin':'course_limit'})
            self.assertEqual(response.status_code,200,response.text)
            self.assertEqual(response.json()['lava']['plans'][0]['amount'],'12.00')
            self.assertEqual(response.json()['lava']['plans_by_currency']['RUB'][0]['amount'],'649.00')
            self.assertEqual(self.fake.calls,[('GET','/api/v2/products')])
        finally:
            event.remove(self.engine.sync_engine,'checkout',out);event.remove(self.engine.sync_engine,'checkin',back)

    async def test_direct_round_trip_reconciles_owner_and_records_android_source(self):
        overview = await self.post("overview", {"origin": "course_limit"})
        self.assertEqual(200, overview.status_code)
        plans = overview.json()["lava"]["plans"]
        self.assertEqual(["1_month", "12_months"], [p["plan_type"] for p in plans])
        self.assertEqual("10.00", plans[0]["amount"])
        async with self.sessions() as db:
            entry = await db.scalar(select(SubscriptionEntryEvent))
            self.assertEqual((1, "android_course_limit", "lava", "android"),
                             (entry.user_id, entry.source, entry.payment_method, entry.client))
            self.assertEqual(entry.id, overview.json()["provider_entry_id"])
        start = await self.post("start", {"plan_type": "1_month", "email": "native@example.com"})
        self.assertEqual(200, start.status_code)
        value = start.json(); checkout = value["checkout_id"]
        self.assertEqual("no-store", start.headers["cache-control"])
        pending = await self.post("status", {"checkout_id": checkout})
        self.assertEqual("pending", pending.json()["status"])
        lost_reply = (await self.post("overview")).json()["lava"]
        self.assertEqual(checkout, lost_reply["pending_checkout_id"])
        self.actor = 2
        self.assertEqual(404, (await self.post("status", {"checkout_id": checkout})).status_code)
        self.assertEqual(404, (await self.post("cancel")).status_code)
        self.actor = 1
        self.fake.complete(value["payment_url"].rsplit("/", 1)[1])
        async with self.sessions() as db:
            (await db.get(LavaInvoice, checkout)).last_checked_at = None
            await db.commit()
        paid = await self.post("status", {"checkout_id": checkout})
        self.assertEqual("paid", paid.json()["status"])
        self.assertTrue(paid.json()["pro_until"])
        self.assertTrue((await self.post("cancel")).json()["ok"])
        async with self.sessions() as db:
            row = await db.get(LavaInvoice, checkout)
            self.assertEqual("android", row.source)
            self.assertIsNotNone(row.payment_id)
            self.assertEqual("cancelled", row.subscription_status)
        self.assertEqual("android", self.funnel.call_args.kwargs["payload"]["transport"])
        self.assertEqual("checkout_opened", self.funnel.call_args.kwargs["event_name"])

    async def test_expiry_notice_requires_ended_cancelled_contract_and_no_pending_receipt(self):
        from datetime import datetime, timedelta, timezone
        from app.db.models.payment import Payment
        from app.services.subscription_expiry_notice import subscription_expiry_notice

        now = datetime.now(timezone.utc)
        started = (await self.post("start", {"plan_type": "1_month", "email": "a@b.co"})).json()
        self.fake.complete(started["payment_url"].rsplit("/", 1)[1])
        async with self.sessions() as db:
            (await db.get(LavaInvoice, started["checkout_id"])).last_checked_at = None
            await db.commit()
        paid = await self.post("status", {"checkout_id": started["checkout_id"]})
        self.assertEqual("paid", paid.json()["status"])
        async with self.sessions() as db:
            user = await db.get(User, 1)
            invoice = await db.get(LavaInvoice, started["checkout_id"])
            self.assertIsNone(await subscription_expiry_notice(db, user, now=now))
            future = user.end_date.replace(tzinfo=timezone.utc) + timedelta(seconds=1)
            self.assertIsNone(await subscription_expiry_notice(db, user, now=future))
            invoice.subscription_status = "cancelled"
            await db.flush()
            self.assertIsNone(await subscription_expiry_notice(db, user, now=now))
            token = await subscription_expiry_notice(db, user, now=future)
            self.assertIsNotNone(token)
            self.assertEqual(token, await subscription_expiry_notice(db, user, now=future))
            await db.commit()

        with patch("app.services.lava.checkout._now", return_value=now):
            still_paid = (await self.post("overview")).json()["lava"]
            self.assertEqual("cancelled", still_paid["subscription"]["status"])
        with patch("app.services.lava.checkout._now", return_value=future):
            renewed_view = (await self.post("overview", {"origin": "course_expired"})).json()["lava"]
            self.assertIsNone(renewed_view["subscription"])
            self.assertIsNone(renewed_view["blocked_reason"])
            self.assertTrue(renewed_view["plans"])

        async with self.sessions() as db:
            user = await db.get(User, 1)
            entry = await db.scalar(select(SubscriptionEntryEvent).where(
                SubscriptionEntryEvent.source == "android_course_expired"))
            self.assertEqual((1, "android"), (entry.user_id, entry.client))
            db.add(Payment(user_id=1, plan_type="1_month", amount=49, payment_status="pending"))
            await db.flush()
            self.assertIsNone(await subscription_expiry_notice(db, user, now=future))
            await db.rollback()

        with patch("app.services.lava.checkout._now", return_value=future):
            restored = await self.post("start", {"plan_type": "1_month", "email": "a@b.co"})
        self.assertEqual(200, restored.status_code)
        self.assertNotEqual(started["checkout_id"], restored.json()["checkout_id"])

    async def test_missing_or_failed_provider_entry_never_claims_an_opening(self):
        self.runtime.settings.LAVA_ENABLED = False
        disabled = await self.post("overview", {"origin": "course_limit"})
        self.assertIsNone(disabled.json()["lava"])
        self.assertIsNone(disabled.json()["provider_entry_id"])
        self.runtime.settings.LAVA_ENABLED = True
        with patch("app.services.subscription_entry_analytics_service.SubscriptionEntryAnalyticsService.record_entry",
                   new=AsyncMock(return_value=False)):
            failed = await self.post("overview", {"origin": "course_limit"})
        self.assertEqual(200, failed.status_code)
        self.assertIsNotNone(failed.json()["lava"])
        self.assertIsNone(failed.json()["provider_entry_id"])

    async def test_real_android_funnel_storage_and_financial_owner_reach_existing_admin_source_group(self):
        from app.db.models.conversion_funnel_event import ConversionFunnelEvent
        from app.db.models.payment import Payment
        from app.admin_api.pwa_analytics_finance import source_group
        self.events.stop()
        await self.post("overview", {"origin":"course_limit"})
        with patch("app.services.conversion_funnel_service.async_session_maker", self.sessions):
            started = await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})
        self.assertEqual(200, started.status_code, started.text)
        value = started.json()
        self.fake.complete(value["payment_url"].rsplit("/",1)[1])
        self.assertEqual("paid", (await self.post("status", {"checkout_id":value["checkout_id"]})).json()["status"])
        async with self.sessions() as db:
            event = await db.scalar(select(ConversionFunnelEvent).where(ConversionFunnelEvent.event_name == "checkout_opened"))
            self.assertEqual((1,"android_subscription"), (event.user_id,event.source))
            self.assertEqual("android", __import__("json").loads(event.payload_json)["transport"])
            self.assertEqual("android_subscription", await db.scalar(select(source_group(SubscriptionEntryEvent.source))))
            invoice = await db.get(LavaInvoice, value["checkout_id"])
            payment = await db.get(Payment, invoice.payment_id)
            self.assertEqual((1,"lava","approved"), (payment.user_id,payment.payment_method,payment.payment_status))

    async def test_rejects_play_wrong_platform_mixed_identity_and_client_owner(self):
        for headers in ({"X-HSK-Android-Channel": "play"}, {"X-HSK-Android-Channel": ""},
                        {"X-HSK-Lava-Capability": ""}, {"Cookie": "forged=pwa"},
                        {"X-Telegram-Init-Data": "signed"}, {"Authorization": "Bearer bad"}):
            with self.subTest(headers=headers):
                self.assertIn((await self.post("overview", **headers)).status_code, (401, 422))
        self.platform = "macos"
        self.assertEqual(403, (await self.post("overview")).status_code)
        self.platform = "android"
        self.assertEqual(422, (await self.post("start", {"plan_type":"1_month", "email":"a@b.co", "user_id":2})).status_code)
        self.assertEqual(422, (await self.post("overview", {"origin":"hsk30_onboarding"})).status_code)
        self.assertEqual(400, (await self.post("start", {"plan_type":"hsk30_unlock", "email":"a@b.co"})).status_code)

    async def test_native_only_owner_exit_offer_is_shared_and_consumed_after_verified_payment(self):
        self.actor = 2
        refused = await self.post("start", {"plan_type":"1_month", "email":"a@b.co", "mode":"exit_discount"})
        self.assertEqual(409, refused.status_code)
        view = (await self.post("exit-offer", {"action":"view"})).json()
        claim = (await self.post("exit-offer", {"action":"claim"})).json()
        self.assertEqual(view["expires_at"], claim["expires_at"])
        self.assertTrue(claim["accepted"])
        from app.services.pwa_exit_offer_service import PwaExitOfferService
        async with self.sessions() as db:
            owner = await db.get(User, 2)
            self.assertTrue(await PwaExitOfferService(db, self.runtime.settings).active(owner))
        offer = (await self.post("overview", {"mode":"exit_discount"})).json()["lava"]["plans"][0]
        self.assertEqual(("8.00",20), (offer["amount"], offer["discount_percent"]))
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co", "mode":"exit_discount"})).json()
        self.fake.complete(started["payment_url"].rsplit("/",1)[1])
        self.assertEqual("paid", (await self.post("status", {"checkout_id":started["checkout_id"]})).json()["status"])
        async with self.sessions() as db:
            self.assertIsNotNone((await db.get(PwaExitOffer, 2)).consumed_at)
        self.assertFalse((await self.post("exit-offer", {"action":"view"})).json()["available"])

    async def test_sales_disabled_does_not_hide_or_stop_existing_invoice_reconciliation(self):
        start = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        self.runtime.settings.LAVA_ENABLED = False
        restored = (await self.post("overview")).json()["lava"]
        self.assertEqual(start["checkout_id"], restored["pending_checkout_id"])
        self.assertEqual(("manual_only", []), (restored["mode"], restored["plans"]))
        self.assertEqual(409, (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).status_code)
        self.fake.complete(start["payment_url"].rsplit("/",1)[1])
        self.assertEqual("paid", (await self.post("status", {"checkout_id":start["checkout_id"]})).json()["status"])

    async def test_flags_and_uncertain_provider_attempt_cannot_create_a_second_invoice(self):
        self.runtime.settings.LAVA_ENABLED = False
        self.assertIsNone((await self.post("overview")).json()["lava"])
        self.assertEqual(409, (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).status_code)
        self.assertFalse((await self.post("exit-offer", {"action":"view"})).json()["available"])
        self.runtime.settings.LAVA_ENABLED = True
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        async with self.sessions() as db:
            row = await db.get(LavaInvoice, started["checkout_id"])
            row.status = "failed"; row.review_reason = "create_uncertain"
            await db.commit()
        self.assertEqual("checkout_needs_review", (await self.post("overview")).json()["lava"]["blocked_reason"])
        self.assertEqual(409, (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).status_code)
        self.assertEqual(1, len(self.fake.invoices))

    async def test_restart_after_local_expiry_refuses_retry_until_provider_verified_failure(self):
        from datetime import datetime, timedelta, timezone
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        checkout = started["checkout_id"]
        contract = started["payment_url"].rsplit("/",1)[1]
        async with self.sessions() as db:
            row = await db.get(LavaInvoice, checkout)
            row.created_at = datetime.now(timezone.utc)-timedelta(days=4)
            row.status = "expired"  # legacy reconciler's 48-hour local TTL
            await db.commit()
        block = (await self.post("overview")).json()["lava"]
        self.assertEqual(checkout, block["pending_checkout_id"])
        self.assertEqual("checkout_in_progress", block["blocked_reason"])
        self.assertNotIn("pending_payment_url", block)  # the DB never held a hosted URL
        self.fake.invoices[contract]["status"] = "IN_PROGRESS"
        pending = (await self.post("status", {"checkout_id":checkout})).json()
        self.assertEqual("pending", pending["status"])
        self.assertNotIn("payment_url", pending)
        retry = await self.post("start", {"plan_type":"12_months", "email":"a@b.co"})
        self.assertEqual((409, "checkout_in_progress"), (retry.status_code, retry.json()["error"]))
        self.assertEqual(1, len(self.fake.invoices))
        self.fake.invoices[contract]["status"] = "FAILED"
        async with self.sessions() as db:
            (await db.get(LavaInvoice, checkout)).last_checked_at = None
            await db.commit()
        retry = await self.post("start", {"plan_type":"12_months", "email":"a@b.co"})
        self.assertEqual(200, retry.status_code, retry.text)
        self.assertNotEqual(checkout, retry.json()["checkout_id"])
        async with self.sessions() as db:
            row = await db.get(LavaInvoice, checkout)
            self.assertEqual(("failed", None, None), (row.status,row.review_reason,row.payment_id))
            self.assertIsNotNone(row.provider_failed_at)
        self.assertEqual(2, len(self.fake.invoices))

    async def test_unknown_outage_and_missing_provider_contract_are_not_terminal(self):
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        checkout = started["checkout_id"]
        contract = started["payment_url"].rsplit("/",1)[1]
        async with self.sessions() as db:
            (await db.get(LavaInvoice, checkout)).status = "expired"
            await db.commit()
        self.fake.unavailable = True
        self.assertEqual("pending", (await self.post("status", {"checkout_id":checkout})).json()["status"])
        self.fake.unavailable = False
        self.fake.invoices.pop(contract)
        async with self.sessions() as db:
            (await db.get(LavaInvoice, checkout)).last_checked_at = None
            await db.commit()
        retry = await self.post("start", {"plan_type":"12_months", "email":"a@b.co"})
        self.assertEqual((409, "checkout_in_progress"), (retry.status_code, retry.json()["error"]))
        self.assertEqual(1, sum(call == ("POST", "/api/v3/invoice") for call in self.fake.calls))

    async def test_late_provider_paid_from_other_source_blocks_android_new_invoice(self):
        started = (await self._legacy_start_for_other_source()).json()
        checkout = started["checkout_id"]
        contract = started["payment_url"].rsplit("/",1)[1]
        async with self.sessions() as db:
            row = await db.get(LavaInvoice, checkout)
            row.status = "expired"
            self.assertEqual("miniapp", row.source)
            await db.commit()
        self.assertEqual(checkout, (await self.post("overview")).json()["lava"]["pending_checkout_id"])
        self.fake.complete(contract)
        retry = await self.post("start", {"plan_type":"12_months", "email":"a@b.co"})
        self.assertEqual((409,"subscription_active"), (retry.status_code,retry.json()["error"]))
        self.assertEqual("paid", (await self.post("status",{"checkout_id":checkout})).json()["status"])
        self.assertEqual(1,len(self.fake.invoices))

    async def _legacy_start_for_other_source(self):
        return await self.client.post("/api/subscription-miniapp/lava/start",
            json={"plan_type":"1_month","email":"a@b.co"}, headers={"X-Telegram-Init-Data":"signed"})

    async def test_authenticated_failure_webhook_unblocks_without_erasing_history(self):
        from tests.lava_fakes import WEBHOOK_SECRET, payment_webhook
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        checkout = started["checkout_id"]
        contract = started["payment_url"].rsplit("/",1)[1]
        self.fake.invoices[contract]["status"] = "FAILED"
        hook = await self.client.post("/api/payments/lava/webhook",
            content=payment_webhook("payment.failed",contract,status="failed"),
            headers={"X-Api-Key":WEBHOOK_SECRET,"Content-Type":"application/json"})
        self.assertEqual(200,hook.status_code)
        status = (await self.post("status", {"checkout_id":checkout})).json()
        self.assertEqual("failed",status["status"])
        self.assertIsNone((await self.post("overview")).json()["lava"]["pending_checkout_id"])
        self.assertEqual(200,(await self.post("start",{"plan_type":"1_month","email":"a@b.co"})).status_code)

    async def test_pending_manual_receipt_remains_protected(self):
        from app.db.models.payment import Payment
        async with self.sessions() as db:
            db.add(Payment(user_id=1, plan_type="1_month", amount=49, payment_status="pending"))
            await db.commit()
        retry = await self.post("start", {"plan_type":"12_months", "email":"a@b.co"})
        self.assertEqual((409,"payment_pending"), (retry.status_code,retry.json()["error"]))
        self.assertFalse(self.fake.invoices)

    async def test_explicit_recovery_requires_server_age_owner_and_single_successor(self):
        from datetime import datetime, timedelta, timezone
        from app.db.models.payment import Payment
        now = datetime.now(timezone.utc)
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        checkout = started["checkout_id"]
        body = {"plan_type":"12_months", "email":"a@b.co", "recovery_checkout_id":checkout,
                "confirm_new_payment":True}
        for invalid in ({"confirm_new_payment":False}, {"recovery_checkout_id":None}):
            response = await self.post("start", {**body, **invalid})
            self.assertEqual(422,response.status_code,response.text)
        self.actor = 2
        self.assertEqual(404,(await self.post("start",body)).status_code)
        self.actor = 1
        async with self.sessions() as db:
            row = await db.get(LavaInvoice,checkout)
            row.created_at = now-timedelta(seconds=119)
            await db.commit()
        with patch("app.services.lava.checkout._now",return_value=now):
            self.assertFalse((await self.post("overview")).json()["lava"]["recovery_allowed"])
            self.assertEqual(409,(await self.post("start",body)).status_code)
        with patch("app.services.lava.checkout._now",return_value=now+timedelta(seconds=1)):
            self.assertTrue((await self.post("overview")).json()["lava"]["recovery_allowed"])
            self.assertTrue((await self.post("status",{"checkout_id":checkout})).json()["recovery_allowed"])
            started2 = await self.post("start",body)
        self.assertEqual(200,started2.status_code,started2.text)
        second = started2.json()["checkout_id"]
        # A lost response/client tap cannot produce a third contract.
        repeated = await self.post("start",body)
        self.assertEqual(409,repeated.status_code)
        self.assertEqual(second,(await self.post("overview")).json()["lava"]["pending_checkout_id"])
        async with self.sessions() as db:
            row = await db.get(LavaInvoice,second)
            self.assertEqual(checkout,row.recovery_parent_id)
            row.created_at = now-timedelta(days=5)
            first = await db.get(LavaInvoice,checkout)
            first.created_at = now-timedelta(days=5)
            first.status = "expired"
            first.last_checked_at = None; row.last_checked_at = None
            await db.commit()
        response = await self.post("start",{**body,"recovery_checkout_id":second})
        self.assertEqual(409,response.status_code)
        self.assertEqual(2,len(self.fake.invoices))
        async with self.sessions() as db:
            (await db.get(LavaInvoice,checkout)).last_checked_at = None
            (await db.get(LavaInvoice,second)).last_checked_at = None
            await db.commit()
        # Related pair, but not ordinary legacy checkout, fences further legacy starts.
        self.assertEqual(409,(await self._legacy_start_for_other_source()).status_code)
        # Valid late success on both invoices is not discarded and is
        # exactly-once per provider contract (distinct charges).
        from app.services.lava.reconcile import LavaReconcileWorker
        for contract in self.fake.invoices:
            self.fake.complete(contract)
        await LavaReconcileWorker(self.runtime).check_open_invoices()
        for id in (checkout,second):
            self.assertEqual("paid",(await self.post("status",{"checkout_id":id})).json()["status"])
        async with self.sessions() as db:
            rows = list((await db.execute(select(Payment))).scalars())
            self.assertEqual(2,len(rows))
            self.assertTrue(all(p.payment_status=="approved" for p in rows))
            invoices = list((await db.execute(select(LavaInvoice))).scalars())
            self.assertEqual(1,sum(row.review_reason=="recovery_double_paid" for row in invoices))
        self.assertTrue(any(code=="needs_review" for code,_ in self.runtime.notifier.alerts))
        subscription=(await self.post("overview")).json()["lava"]["subscription"]
        self.assertEqual((2,"active",True),(subscription["active_count"],subscription["status"],subscription["auto_renew"]))
        refused=await self.post("cancel")
        self.assertEqual((409,"multiple_active_subscriptions"),(refused.status_code,refused.json()["error"]))
        self.assertEqual(409,(await self.client.post("/api/subscription-miniapp/lava/cancel",json={},
            headers={"X-Telegram-Init-Data":"signed"})).status_code)
        self.assertFalse(any(method=="DELETE" for method,_ in self.fake.calls))
        # An independent verified provider cancellation of one contract leaves
        # the other truthfully active (even if the cancelled contract is latest).
        from tests.lava_fakes import payment_webhook, WEBHOOK_SECRET
        async with self.sessions() as db:
            newer=await db.get(LavaInvoice,second)
            contract=newer.contract_id
        hook=await self.client.post("/api/payments/lava/webhook",
            content=payment_webhook("subscription.cancelled",contract,status="cancelled"),
            headers={"X-Api-Key":WEBHOOK_SECRET,"Content-Type":"application/json"})
        self.assertEqual(200,hook.status_code,hook.text)
        subscription=(await self.post("overview")).json()["lava"]["subscription"]
        self.assertEqual((1,"active",True),(subscription["active_count"],subscription["status"],subscription["auto_renew"]))

    async def test_known_remote_unknown_provider_allows_only_explicit_recovery(self):
        from datetime import datetime,timedelta,timezone
        import httpx
        from tests.lava_fakes import API_KEY
        from app.services.lava.client import LavaClient
        started = (await self.post("start", {"plan_type":"1_month", "email":"a@b.co"})).json()
        checkout = started["checkout_id"]
        async with self.sessions() as db:
            (await db.get(LavaInvoice,checkout)).created_at = datetime.now(timezone.utc)-timedelta(seconds=121)
            await db.commit()
        def provider(request):
            if request.method=="GET" and request.url.path.startswith("/api/v2/invoices/"):
                return httpx.Response(503,json={"error":"temporarily unavailable"})
            return self.fake.handler(request)
        self.runtime.client_factory = lambda:LavaClient(api_key=API_KEY,transport=httpx.MockTransport(provider))
        body = {"plan_type":"12_months","email":"a@b.co"}
        self.assertEqual(409,(await self.post("start",body)).status_code)
        self.assertEqual("pending",(await self.post("status",{"checkout_id":checkout})).json()["status"])
        started2 = await self.post("start",{**body,"recovery_checkout_id":checkout,"confirm_new_payment":True})
        self.assertEqual(200,started2.status_code,started2.text)
        self.assertEqual(2,len(self.fake.invoices))

    async def test_create_response_unknown_without_provider_id_is_support_only(self):
        from datetime import datetime,timedelta,timezone
        import httpx
        from tests.lava_fakes import API_KEY
        from app.services.lava.client import LavaClient
        def provider(request):
            if request.method=="POST" and request.url.path=="/api/v3/invoice":
                self.fake.handler(request)  # provider created, but response lost/malformed
                return httpx.Response(201, content=b"invalid json")
            return self.fake.handler(request)
        self.runtime.client_factory = lambda:LavaClient(api_key=API_KEY,transport=httpx.MockTransport(provider))
        body={"plan_type":"1_month","email":"a@b.co"}
        self.assertEqual(503,(await self.post("start",body)).status_code)
        async with self.sessions() as db:
            row=await db.scalar(select(LavaInvoice))
            self.assertEqual("create_uncertain",row.review_reason)
            row.created_at=datetime.now(timezone.utc)-timedelta(days=3)
            checkout=row.id
            await db.commit()
        block=(await self.post("overview")).json()["lava"]
        self.assertEqual(checkout,block["pending_checkout_id"])
        self.assertFalse(block["recovery_allowed"])
        self.assertEqual("checkout_needs_review",block["blocked_reason"])
        pending=(await self.post("status",{"checkout_id":checkout})).json()
        self.assertEqual(("pending",False,"checkout_needs_review"),
                         (pending["status"],pending["recovery_allowed"],pending["blocked_reason"]))
        response=await self.post("start",{**body,"recovery_checkout_id":checkout,"confirm_new_payment":True})
        self.assertEqual((409,"checkout_needs_review"),(response.status_code,response.json()["error"]))
        self.assertEqual(1,len(self.fake.invoices))

    async def test_explicit_recovery_fresh_get_of_old_paid_suppresses_second(self):
        from datetime import datetime,timedelta,timezone
        started=(await self.post("start",{"plan_type":"1_month","email":"a@b.co"})).json()
        checkout=started["checkout_id"]
        async with self.sessions() as db:
            (await db.get(LavaInvoice,checkout)).created_at=datetime.now(timezone.utc)-timedelta(seconds=122)
            await db.commit()
        self.assertEqual("pending",(await self.post("status",{"checkout_id":checkout})).json()["status"])
        self.fake.complete(started["payment_url"].rsplit("/",1)[1])
        response=await self.post("start",{"plan_type":"12_months","email":"a@b.co",
            "recovery_checkout_id":checkout,"confirm_new_payment":True})
        self.assertEqual((409,"subscription_active"),(response.status_code,response.json()["error"]))
        self.assertEqual("paid",(await self.post("status",{"checkout_id":checkout})).json()["status"])
        self.assertEqual(1,len(self.fake.invoices))


    async def test_ordinary_legacy_checkout_unchanged_before_explicit_recovery_pair(self):
        first = await self._legacy_start_for_other_source()
        second = await self._legacy_start_for_other_source()
        self.assertEqual((200,200),(first.status_code,second.status_code))
        self.assertEqual(2,len(self.fake.invoices))

    async def test_provider_completed_but_activation_review_blocks_second_even_if_would_qualify(self):
        from datetime import datetime,timedelta,timezone
        started=(await self.post("start",{"plan_type":"1_month","email":"a@b.co"})).json()
        checkout=started["checkout_id"]
        contract=started["payment_url"].rsplit("/",1)[1]
        async with self.sessions() as db:
            (await db.get(LavaInvoice,checkout)).created_at=datetime.now(timezone.utc)-timedelta(seconds=130)
            await db.commit()
        self.fake.complete(contract,currency="RUB")  # genuine provider completed, local mismatch
        response=await self.post("start",{"plan_type":"12_months","email":"a@b.co",
            "recovery_checkout_id":checkout,"confirm_new_payment":True})
        self.assertEqual((409,"checkout_needs_review"),(response.status_code,response.json()["error"]))
        self.assertEqual(1,len(self.fake.invoices))
        async with self.sessions() as db:
            row=await db.get(LavaInvoice,checkout)
            self.assertIsNotNone(row.provider_completed_at)
            self.assertIsNone(row.payment_id)
        self.fake.unavailable=True
        block=(await self.post("overview")).json()["lava"]
        self.assertEqual((False,"checkout_needs_review"),(block["recovery_allowed"],block["blocked_reason"]))

    async def test_old_unresolved_known_invoice_worker_checks_daily_and_prioritizes_fresh(self):
        from datetime import datetime,timedelta,timezone
        from app.services.lava.reconcile import LavaReconcileWorker
        from app.services.lava.checkout import LavaCheckoutService
        start=(await self.post("start",{"plan_type":"1_month","email":"a@b.co"})).json()
        old=start["checkout_id"]
        old_contract=start["payment_url"].rsplit("/",1)[1]
        async with self.sessions() as db:
            row=await db.get(LavaInvoice,old)
            row.created_at=datetime.now(timezone.utc)-timedelta(days=4)
            row.last_checked_at=None
            await db.commit()
        self.actor=2
        fresh=(await self.post("start",{"plan_type":"1_month","email":"c@b.co"})).json()
        fresh_contract=fresh["payment_url"].rsplit("/",1)[1]
        worker=LavaReconcileWorker(self.runtime)
        self.fake.calls.clear()
        self.assertEqual(2,await worker.check_open_invoices())
        paths=[p for m,p in self.fake.calls if p.startswith("/api/v2/invoices/")]
        self.assertEqual([fresh_contract, old_contract],[p.rsplit("/",1)[1] for p in paths])
        async with self.sessions() as db:
            (await db.get(LavaInvoice,old)).last_checked_at=datetime.now(timezone.utc)-timedelta(minutes=5)
            (await db.get(LavaInvoice,fresh["checkout_id"])).last_checked_at=datetime.now(timezone.utc)-timedelta(minutes=5)
            await db.commit()
        self.fake.calls.clear()
        self.assertEqual(1,await worker.check_open_invoices())
        self.assertEqual([("GET","/api/v2/invoices/"+fresh_contract)],self.fake.calls)
        self.actor=1
        self.fake.complete(old_contract)
        self.assertEqual("paid",(await self.post("status",{"checkout_id":old})).json()["status"])
