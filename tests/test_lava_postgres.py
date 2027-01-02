"""Real PostgreSQL concurrency for lava.top activation (row locks, unique keys).

Skipped unless LAVA_TEST_DATABASE_URL points to a disposable database, e.g.
postgresql+asyncpg://postgres@127.0.0.1:55439/lavaconc . All tables in that
database are dropped and recreated.
"""
import asyncio
import os
import unittest
from datetime import timedelta, timezone
from unittest.mock import AsyncMock, patch

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db import models  # noqa: F401
from app.db.base import Base
from app.db.models.lava import LavaInvoice, LavaWebhookEvent
from app.db.models.payment import Payment
from app.db.models.user import User
from app.services.ai_usage_budget_service import AIUsageBudgetService
from app.services.lava import events
from app.services.lava.checkout import LavaCheckoutService
from app.services.lava.config import LavaConfigService, config_from_dict
from app.services.lava.reconcile import LavaReconcileWorker
from tests.lava_fakes import OFFER_ID, WEBHOOK_SECRET, FakeLava, make_runtime, payment_webhook

URL = os.environ.get("LAVA_TEST_DATABASE_URL", "")


@unittest.skipUnless(URL.startswith("postgresql+asyncpg://"), "LAVA_TEST_DATABASE_URL not set")
class LavaPostgresConcurrencyTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine(URL, pool_size=10)
        async with self.engine.begin() as connection:
            await connection.run_sync(Base.metadata.drop_all)
            await connection.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        async with self.sessions() as session:
            session.add(User(id=1, telegram_id=1001, full_name="Learner", language="uz", status="free"))
            await LavaConfigService(session).save(config_from_dict({
                "checkout_mode": "both", "currency": "USD",
                "plans": {"1_month": {"enabled": True, "offer_id": OFFER_ID}},
            }))
            await session.commit()
        self.fake = FakeLava()
        self.runtime = make_runtime(self.sessions, self.fake)
        patcher = patch.object(AIUsageBudgetService, "_live_or_manual_usd_rates",
                               new=AsyncMock(return_value={"tjs": 10, "cny": 7}))
        patcher.start()
        self.addCleanup(patcher.stop)

    async def asyncTearDown(self):
        await self.engine.dispose()

    async def _paid_contract(self):
        started = await LavaCheckoutService(self.runtime).start(
            self.sessions, user_id=1, plan_type="1_month", email="b@x.co", source="miniapp", language="uz")
        contract = started["payment_url"].rsplit("/", 1)[1]
        self.fake.complete(contract)
        return contract

    async def _counts(self):
        async with self.sessions() as session:
            payments = await session.scalar(select(func.count(Payment.id)))
            user = await session.get(User, 1)
            return payments, user

    async def test_concurrent_webhooks_recheck_and_reconcile_grant_once(self):
        contract = await self._paid_contract()
        raw = payment_webhook("payment.success", contract, email="b@x.co")
        worker = LavaReconcileWorker(self.runtime, instance_id="pg")
        results = await asyncio.gather(
            events.ingest(self.runtime, raw, api_key_header=WEBHOOK_SECRET, client_ip=None),
            events.ingest(self.runtime, raw, api_key_header=WEBHOOK_SECRET, client_ip=None),
            events.verify_and_apply(self.runtime, contract),
            events.verify_and_apply(self.runtime, contract),
            worker.check_open_invoices(),
            return_exceptions=True,
        )
        self.assertFalse([r for r in results if isinstance(r, Exception)], results)
        payments, user = await self._counts()
        self.assertEqual(payments, 1)
        end = user.end_date if user.end_date.tzinfo else user.end_date.replace(tzinfo=timezone.utc)
        start = user.start_date if user.start_date.tzinfo else user.start_date.replace(tzinfo=timezone.utc)
        self.assertEqual((end - start).days, 30)
        async with self.sessions() as session:
            self.assertEqual(await session.scalar(select(func.count(LavaWebhookEvent.id))), 1)
            row = (await session.execute(select(LavaInvoice))).scalar_one()
            self.assertEqual((row.status, row.granted_days), ("paid", 30))

    async def test_concurrent_renewal_deliveries_extend_once(self):
        contract = await self._paid_contract()
        await events.verify_and_apply(self.runtime, contract)
        _, before = await self._counts()
        renewal = self.fake.add_renewal(contract)
        raw = payment_webhook("subscription.recurring.payment.success", renewal, parent=contract, email="b@x.co")
        await asyncio.gather(*[events.ingest(self.runtime, raw, api_key_header=WEBHOOK_SECRET, client_ip=None)
                               for _ in range(3)],
                             events.verify_and_apply(self.runtime, renewal, expected_parent=contract, renewal=True))
        payments, after = await self._counts()
        self.assertEqual(payments, 2)
        self.assertEqual(after.end_date - before.end_date, timedelta(days=30))

    async def test_native_exit_claim_and_provider_verification_share_one_canonical_offer(self):
        from app.db.models.pwa_exit_offer import PwaExitOffer
        from app.services.pwa_exit_offer_service import PwaExitOfferService
        async with self.sessions() as db:
            await LavaConfigService(db).save(config_from_dict({
                "checkout_mode":"both", "currency":"USD",
                "plans":{"1_month":{"enabled":True,"offer_id":OFFER_ID,
                                      "price":{"amount":"10.00","currency":"USD"}}},
                "promo_codes":{"exit_offer:20":"NATIVEEXIT20"},
            }))
            await db.commit()
        self.fake.promo_codes["NATIVEEXIT20"] = 20
        async def action(kind):
            async with self.sessions() as db:
                user = await db.get(User,1)
                value = await PwaExitOfferService(db,self.runtime.settings).action(user,action=kind)
                await db.commit()
                return value
        first, second = await asyncio.gather(action("view"),action("view"))
        self.assertEqual(first["expires_at"],second["expires_at"])
        await action("claim")
        checkout = await LavaCheckoutService(self.runtime).start(
            self.sessions,user_id=1,plan_type="1_month",email="native@example.com",
            source="android",language="uz",context_mode="exit_discount")
        contract=checkout["payment_url"].rsplit("/",1)[1]
        self.fake.complete(contract)
        await asyncio.gather(events.verify_and_apply(self.runtime,contract),
                             events.verify_and_apply(self.runtime,contract))
        payments,_=await self._counts()
        self.assertEqual(1,payments)
        async with self.sessions() as db:
            self.assertEqual(1,await db.scalar(select(func.count(PwaExitOffer.user_id))))
            self.assertIsNotNone((await db.get(PwaExitOffer,1)).consumed_at)
            invoice=await db.scalar(select(LavaInvoice).where(LavaInvoice.contract_id==contract))
            self.assertEqual(("android",20,30),(invoice.source,invoice.discount_percent,invoice.granted_days))
        self.assertFalse((await action("view"))["available"])

    async def test_reconcile_lease_has_a_single_runner(self):
        first = LavaReconcileWorker(self.runtime, instance_id="a")
        second = LavaReconcileWorker(self.runtime, instance_id="b")
        self.assertTrue(await first._acquire_lease())
        self.assertFalse(await second._acquire_lease())
        # Locking/join SQL of every reconcile job is valid on PostgreSQL.
        contract = await self._paid_contract()
        await events.verify_and_apply(self.runtime, contract)
        self.fake.add_renewal(contract)
        self.assertEqual(await first.check_subscriptions(), 1)
        await first.alert_overdue_renewals()
        self.assertEqual(await first.drain_events(), 0)

    async def test_concurrent_explicit_successor_only_one_provider_create(self):
        from datetime import datetime
        from app.services.lava.checkout import LavaCheckoutError
        checkout = LavaCheckoutService(self.runtime)
        args = dict(user_id=1,plan_type="1_month",email="native@example.com",source="android",language="uz")
        first = await checkout.start(self.sessions, **args)
        async with self.sessions() as db:
            (await db.get(LavaInvoice, first["checkout_id"])).created_at = datetime.now(timezone.utc)-timedelta(seconds=130)
            await db.commit()
        results = await asyncio.gather(*[checkout.start(self.sessions, **args,
            recovery_checkout_id=first["checkout_id"], confirm_new_payment=True) for _ in range(3)],
            return_exceptions=True)
        self.assertEqual(1, sum(isinstance(r,dict) for r in results), results)
        self.assertTrue(all(isinstance(r,dict) or isinstance(r,LavaCheckoutError) for r in results), results)
        self.assertEqual(2,len(self.fake.invoices))
        async with self.sessions() as db:
            self.assertEqual(1,await db.scalar(select(func.count(LavaInvoice.id)).where(
                LavaInvoice.recovery_parent_id == first["checkout_id"])))
        for contract in self.fake.invoices:
            self.fake.complete(contract)
        results = await asyncio.gather(*[events.verify_and_apply(self.runtime, c) for c in self.fake.invoices for _ in range(2)])
        self.assertEqual(2, sum(result[0] == "applied" for result in results), results)
        self.assertEqual(2, sum(result[0] == "duplicate" for result in results), results)
        self.assertEqual(2, (await self._counts())[0])
        async with self.sessions() as db:
            invoices = list((await db.execute(select(LavaInvoice).order_by(LavaInvoice.granted_from))).scalars())
            self.assertEqual(2, len(invoices))
            self.assertEqual([30, 30], [row.granted_days for row in invoices])
            self.assertEqual(timedelta(days=60), invoices[-1].granted_until - invoices[0].granted_from)
            self.assertEqual(invoices[0].granted_until, invoices[1].granted_from)
            self.assertEqual(["active", "active"], [row.subscription_status for row in invoices])
            self.assertEqual(1, sum(row.review_reason == "recovery_double_paid" for row in invoices))
            newest_contract = invoices[-1].contract_id
            user = await db.get(User, 1)
            self.assertEqual(user.end_date, invoices[-1].granted_until)
            self.assertEqual(2, (await checkout._subscription(db, user, android=True))["active_count"])
            self.assertTrue((await checkout._subscription(db, user))["auto_renew"])
        self.assertEqual(1, sum(code == "needs_review" for code, _ in self.runtime.notifier.alerts))
        # All routes refuse ambiguous cancellation without a provider DELETE.
        for android in (False, True):
            with self.assertRaises(LavaCheckoutError) as blocked:
                await checkout.cancel(self.sessions, user_id=1, android=android)
            self.assertEqual("multiple_active_subscriptions", blocked.exception.code)
        self.assertFalse(any(method == "DELETE" for method, _ in self.fake.calls))
        # Simulate a provider-side contract-specific cancellation; the newer
        # paid row is now cancelled, but the older subscription is still active.
        self.fake.subscriptions[newest_contract] = {"renewals": [], "status": "CANCELLED"}
        await LavaReconcileWorker(self.runtime, instance_id="pg-recovery").check_subscriptions()
        async with self.sessions() as db:
            user = await db.get(User, 1)
            android = await checkout._subscription(db, user, android=True)
            legacy = await checkout._subscription(db, user)
            self.assertEqual(1, android["active_count"])
            self.assertTrue(android["auto_renew"] and legacy["auto_renew"])
            self.assertEqual("active", android["status"])
            self.assertEqual("active", legacy["status"])
            self.assertEqual(invoices[-1].granted_until, user.end_date)


    async def test_concurrent_recovery_after_catalog_failure_releases_only_prepost_slot(self):
        from datetime import datetime
        from app.services.lava.checkout import LavaCheckoutError
        checkout=LavaCheckoutService(self.runtime)
        args=dict(user_id=1,plan_type="1_month",email="native@example.com",source="android",language="uz")
        first=await checkout.start(self.sessions,**args)
        parent=first["checkout_id"]
        async with self.sessions() as db:
            (await db.get(LavaInvoice,parent)).created_at=datetime.now(timezone.utc)-timedelta(seconds=130)
            await db.commit()
        recovery=dict(recovery_checkout_id=parent,confirm_new_payment=True)
        with patch.object(self.runtime,"products",new=AsyncMock(return_value=[])):
            with self.assertRaises(LavaCheckoutError) as failure:
                await checkout.start(self.sessions,**args,**recovery)
            self.assertEqual("plan_unavailable",failure.exception.code)
        self.assertEqual(1,len(self.fake.invoices))
        async with self.sessions() as db:
            failed=await db.scalar(select(LavaInvoice).where(LavaInvoice.recovery_preflight_parent_id==parent))
            self.assertEqual(("failed","catalog_price_unavailable",None,None),
                             (failed.status,failed.review_reason,failed.recovery_parent_id,failed.expected_amount))
        contenders=await asyncio.gather(*[checkout.start(self.sessions,**args,**recovery) for _ in range(3)],
                                        return_exceptions=True)
        self.assertEqual(1,sum(isinstance(r,dict) for r in contenders),contenders)
        self.assertTrue(all(isinstance(r,(dict,LavaCheckoutError)) for r in contenders),contenders)
        self.assertEqual(2,len(self.fake.invoices))
        async with self.sessions() as db:
            self.assertEqual(1,await db.scalar(select(func.count(LavaInvoice.id)).where(
                LavaInvoice.recovery_parent_id==parent)))
            self.assertEqual(1,await db.scalar(select(func.count(LavaInvoice.id)).where(
                LavaInvoice.recovery_preflight_parent_id==parent)))


    async def test_concurrent_legacy_owner_request_scoped_idempotent_worker_and_one_successor(self):
        from datetime import datetime
        from app.services.lava.checkout import (LavaCheckoutError, request_legacy_android_reconciliation,
            legacy_android_pending_count, android_recovery_allowed)
        from app.services.lava.reconcile import LavaReconcileWorker
        service=LavaCheckoutService(self.runtime)
        async with self.sessions() as db:
            db.add(User(id=2,telegram_id=None,full_name="Other",language="uz",status="free"))
            await db.commit()
        by_owner={}
        for owner in (1,2):
            by_owner[owner]=[await service.start(self.sessions,user_id=owner,plan_type="1_month",
                email="legacy@example.com",source=source,language="uz") for source in ("pwa","miniapp")]
        async with self.sessions() as db:
            for values in by_owner.values():
                for value in values:
                    row=await db.get(LavaInvoice,value["checkout_id"])
                    row.created_at=datetime.now(timezone.utc)-timedelta(days=4)
                    row.status="expired"
                await db.commit()
        worker=LavaReconcileWorker(self.runtime,instance_id="pg-legacy")
        self.assertEqual(0,await worker.check_open_invoices())
        await asyncio.gather(*[request_legacy_android_reconciliation(self.sessions,1) for _ in range(3)])
        async with self.sessions() as db:
            ours=[await db.get(LavaInvoice,v["checkout_id"]) for v in by_owner[1]]
            original_stamp=ours[0].android_reconcile_requested_at
            self.assertIsNotNone(original_stamp)
            self.assertEqual(original_stamp,ours[1].android_reconcile_requested_at)
            self.assertEqual(2,await legacy_android_pending_count(db,1))
            self.assertEqual(0,await legacy_android_pending_count(db,2))
            self.assertTrue(all(v.android_reconcile_requested_at is None for v in
                [await db.get(LavaInvoice,value["checkout_id"]) for value in by_owner[2]]))
        await request_legacy_android_reconciliation(self.sessions,1)
        async with self.sessions() as db:
            self.assertEqual(original_stamp,(await db.get(LavaInvoice,by_owner[1][0]["checkout_id"])).android_reconcile_requested_at)
        contract=by_owner[1][0]["payment_url"].rsplit("/",1)[1]
        self.fake.invoices[contract]["status"]="FAILED"
        self.assertEqual(2,await worker.check_open_invoices())
        self.assertEqual(0,await worker.check_open_invoices())
        second=by_owner[1][1]["checkout_id"]
        async with self.sessions() as db:
            self.assertEqual(1,await legacy_android_pending_count(db,1))
            self.assertTrue(await android_recovery_allowed(db,await db.get(LavaInvoice,second)))
        args=dict(user_id=1,plan_type="1_month",email="native@example.com",source="android",language="uz",
            recovery_checkout_id=second,confirm_new_payment=True)
        results=await asyncio.gather(*[service.start(self.sessions,**args) for _ in range(3)],return_exceptions=True)
        self.assertEqual(1,sum(isinstance(result,dict) for result in results),results)
        self.assertTrue(all(isinstance(result,(dict,LavaCheckoutError)) for result in results),results)
        self.assertEqual(5,len(self.fake.invoices))


    async def test_recovery_ambiguous_refund_during_same_owner_second_grant(self):
        from datetime import datetime
        from app.db.models.lava import LavaWebhookEvent
        from app.services.lava import ledger
        from tests.lava_fakes import refund_webhook
        service=LavaCheckoutService(self.runtime)
        args=dict(user_id=1,plan_type="1_month",email="buyer@example.com",source="android",language="uz")
        first=await service.start(self.sessions,**args)
        async with self.sessions() as db:
            (await db.get(LavaInvoice,first["checkout_id"])).created_at=datetime.now(timezone.utc)-timedelta(seconds=130)
            await db.commit()
        second=await service.start(self.sessions,**args,recovery_checkout_id=first["checkout_id"],confirm_new_payment=True)
        contracts=[v["payment_url"].rsplit("/",1)[1] for v in (first,second)]
        self.fake.complete(contracts[0])
        await events.verify_and_apply(self.runtime,contracts[0])
        actual=ledger.revoke_invoice
        async def settle_then_revoke(*a,**kw):
            self.fake.complete(contracts[1])
            await events.verify_and_apply(self.runtime,contracts[1])
            return await actual(*a,**kw)
        raw=refund_webhook()
        with patch.object(ledger,"revoke_invoice",new=settle_then_revoke):
            result=await events.ingest(self.runtime,raw,api_key_header=WEBHOOK_SECRET,client_ip=None)
        self.assertEqual((200,"needs_review"),(result[0],result[1]["result"]))
        self.assertEqual("duplicate",(await events.ingest(self.runtime,raw,api_key_header=WEBHOOK_SECRET,client_ip=None))[1]["result"])
        async with self.sessions() as db:
            rows=list((await db.execute(select(LavaInvoice).where(LavaInvoice.user_id==1))).scalars())
            self.assertEqual(["paid","paid"],[v.status for v in rows])
            self.assertEqual(["approved","approved"],list((await db.execute(select(Payment.payment_status).where(Payment.user_id==1))).scalars()))
            review=(await db.execute(select(LavaWebhookEvent).where(LavaWebhookEvent.error_code=="refund_ambiguous"))).scalar_one()
            self.assertIsNone(review.invoice_id)


    async def test_concurrent_mixed_ordinary_direct_web_collision_shares_marker(self):
        from datetime import datetime
        from app.services.lava.checkout import request_legacy_android_reconciliation,legacy_android_pending_count
        service=LavaCheckoutService(self.runtime)
        rows=[await service.start(self.sessions,user_id=1,plan_type="1_month",email="buyer@example.com",
             source=source,language="uz") for source in ("android","pwa")]
        async with self.sessions() as db:
            for value in rows:
                row=await db.get(LavaInvoice,value["checkout_id"])
                row.created_at=datetime.now(timezone.utc)-timedelta(days=4);row.status="expired"
            await db.commit()
        await asyncio.gather(*[request_legacy_android_reconciliation(self.sessions,1) for _ in range(3)])
        async with self.sessions() as db:
            marked=[await db.get(LavaInvoice,v["checkout_id"]) for v in rows]
            self.assertIsNotNone(marked[0].android_reconcile_requested_at)
            self.assertEqual(marked[0].android_reconcile_requested_at,marked[1].android_reconcile_requested_at)
            self.assertEqual(2,await legacy_android_pending_count(db,1))
        for value in rows:self.fake.complete(value["payment_url"].rsplit("/",1)[1])
        self.assertEqual(2,await LavaReconcileWorker(self.runtime).check_open_invoices())
        async with self.sessions() as db:
            user=await db.get(User,1)
            self.assertEqual(2,(await service._subscription(db,user,android=True))["active_count"])
            self.assertEqual(1,await db.scalar(select(func.count(LavaInvoice.id)).where(
                LavaInvoice.review_reason=="recovery_double_paid")))


if __name__ == "__main__":
    unittest.main()
