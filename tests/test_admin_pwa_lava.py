"""Admin PWA lava.top control: exact passkey proofs, CAS, safe mode rules."""
import unittest
from decimal import Decimal
from datetime import datetime, timedelta, timezone
from unittest.mock import AsyncMock, patch
from uuid import uuid4

from sqlalchemy import func, select

from app.admin_api.pwa_lava import (
    CommandError, ExecuteLavaAction, ExecuteLavaSettings, LavaActionCommand, LavaActionInput,
    LavaSettingsCommand, LavaSettingsInput, execute_lava_action, execute_lava_settings,
    prepare_lava_action, prepare_lava_settings, read_lava, read_lava_catalog,
)
from app.admin_api.pwa_step_up import operation_digest
from app.db.models.admin_pwa_command import AdminPwaCommandAudit
from app.db.models.admin_pwa_step_up import AdminPwaStepUp
from app.db.models.lava import LavaInvoice
from app.db.models.payment import Payment
from app.db.models.user import User
from app.services.ai_usage_budget_service import AIUsageBudgetService
from app.services.lava.config import LavaConfigService
from app.repositories.bot_setting_repo import BotSettingRepository
from tests import test_admin_pwa_payment_review as fixtures
from tests.lava_fakes import API_KEY, OFFER_ID, WEBHOOK_SECRET, FakeLava, RecordingNotifier
from tests.test_admin_pwa_webauthn_crypto_vectors import CRED_ID
from app.services.lava.events import LavaRuntime

PLANS = ("1_month", "3_months", "6_months", "12_months")


def _settings_input(mode="both", enabled=("1_month", "3_months")):
    return LavaSettingsInput(checkout_mode=mode, currency="USD", plans={
        plan: {"enabled": plan in enabled, "offer_id": OFFER_ID if plan in enabled else ""} for plan in PLANS})


class AdminPwaLavaTests(fixtures.PaymentFixtures, unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await fixtures.AdminPwaPaymentReviewTests.asyncSetUp(self)
        for key, value in dict(LAVA_ENABLED=True, LAVA_API_KEY=API_KEY, LAVA_WEBHOOK_SECRET=WEBHOOK_SECRET,
                               LAVA_PROCESSING_PAUSED=False, PUBLIC_SITE_URL="https://hsk.example").items():
            setattr(self.settings, key, value)
        self.fake = FakeLava()
        self.runtime = LavaRuntime(settings=self.settings, session_factory=self.sessions,
                                   notifier=RecordingNotifier(), client_factory=self.fake.client)
        patcher = patch.object(AIUsageBudgetService, "_live_or_manual_usd_rates",
                               new=AsyncMock(return_value={"tjs": 10, "cny": 7}))
        patcher.start()
        self.addCleanup(patcher.stop)

    asyncTearDown = fixtures.AdminPwaPaymentReviewTests.asyncTearDown

    async def proof(self, operation):
        stamp = datetime.now(timezone.utc)
        step_id = str(uuid4())
        async with self.sessions() as db:
            db.add(AdminPwaStepUp(id=step_id, session_id=self.session_id, user_id=101,
                                  action=operation["action"], target=operation["target"],
                                  payload_hash=operation_digest(**operation), challenge=b"L" * 32,
                                  status="verified", credential_id=CRED_ID, verified_at=stamp,
                                  created_at=stamp, expires_at=stamp + timedelta(seconds=40)))
            await db.commit()
        return step_id

    async def prepare_settings(self, request):
        async with self.sessions() as db:
            result = await prepare_lava_settings(db, session_cookie=fixtures.COOKIE, request=request,
                                                 settings_obj=self.settings, runtime_getter=lambda: self.runtime)
        return LavaSettingsCommand.model_validate(result["operation"]["payload"])

    async def save_settings(self, command, proof):
        async with self.sessions() as db:
            return await execute_lava_settings(
                db, session_cookie=fixtures.COOKIE, request=ExecuteLavaSettings(**command.model_dump(), step_up_id=proof),
                settings_obj=self.settings, runtime_getter=lambda: self.runtime)

    async def test_settings_save_snapshots_live_prices_and_is_one_use(self):
        command = await self.prepare_settings(_settings_input())
        self.assertEqual(command.prices, {"1_month": "10.00", "3_months": "27.00"})
        proof = await self.proof(command.operation())
        result = await self.save_settings(command, proof)
        self.assertEqual(result["config"]["checkout_mode"], "both")
        async with self.sessions() as db:
            config = await LavaConfigService(db).load()
            self.assertEqual(str(config.terms["3_months"].price_amount), "27.00")
            self.assertFalse(config.terms["6_months"].enabled)
            self.assertEqual((await db.get(AdminPwaStepUp, proof)).status, "consumed")
            audit = await db.get(AdminPwaCommandAudit, result["command_id"])
            self.assertEqual((audit.action, audit.target), ("lava.settings", "global"))
            self.assertNotIn(API_KEY, audit.result_json)
        with self.assertRaises(CommandError):
            await self.save_settings(command, proof)

    async def test_both_currency_snapshots_are_signed_and_revalidated(self):
        self.fake.rub_prices = {"MONTHLY": "900.00", "PERIOD_90_DAYS": "2400.00"}
        command = await self.prepare_settings(_settings_input())
        self.assertEqual(command.prices, {"1_month": "10.00", "3_months": "27.00"})
        self.assertEqual(command.regional_prices, {"1_month": {"RUB": "900.00"}, "3_months": {"RUB": "2400.00"}})
        proof = await self.proof(command.operation())
        self.fake.rub_prices["MONTHLY"] = "950.00"
        with self.assertRaises(CommandError) as ctx:
            await self.save_settings(command, proof)
        self.assertEqual(str(ctx.exception), "confirmation_changed")
        self.fake.rub_prices["MONTHLY"] = "900.00"
        result = await self.save_settings(command, proof)
        self.assertEqual(result["config"]["plans"]["1_month"]["regional_prices"], {"RUB": "900.00"})
        async with self.sessions() as db:
            config = await LavaConfigService(db).load()
            self.assertEqual(config.terms["1_month"].amount_for("USD"), Decimal("10.00"))
            self.assertEqual(config.terms["1_month"].amount_for("RUB"), Decimal("900.00"))
            self.assertFalse(config.terms["6_months"].enabled)

    async def test_usd_rub_and_both_policies_use_the_existing_signed_save(self):
        self.fake.rub_prices={'MONTHLY':'649.00','PERIOD_90_DAYS':'1800.00'}
        for enabled,default in [(['USD'],'USD'),(['RUB'],'RUB'),(['USD','RUB'],'USD')]:
            request=LavaSettingsInput(**{**_settings_input().model_dump(),
                'currency':default,'enabled_currencies':enabled})
            command=await self.prepare_settings(request)
            result=await self.save_settings(command,await self.proof(command.operation()))
            self.assertEqual(result['config']['enabled_currencies'],enabled)
            self.assertEqual(result['config']['currency'],default)
            if len(enabled)==1:self.assertEqual(command.regional_prices,{})

    async def test_currency_policy_is_bound_to_the_exact_passkey_operation(self):
        self.fake.rub_prices={'MONTHLY':'649.00','PERIOD_90_DAYS':'1800.00'}
        command=await self.prepare_settings(LavaSettingsInput(**{**_settings_input().model_dump(),
            'enabled_currencies':['USD','RUB']}))
        proof=await self.proof(command.operation())
        tampered=LavaSettingsCommand(**{**command.model_dump(),'enabled_currencies':['USD'],'regional_prices':{}})
        with self.assertRaises(CommandError) as caught:await self.save_settings(tampered,proof)
        self.assertEqual(caught.exception.status,403)

    async def test_promo_codes_are_signed_saved_and_audited_by_key_only(self):
        request = _settings_input()
        request = LavaSettingsInput(**{**request.model_dump(), "promo_codes": {
            "referral:20": "HSKREF20", "admin_campaign:30": "SPRING-30"}})
        command = await self.prepare_settings(request)
        self.assertEqual(command.promo_codes, {"referral:20": "HSKREF20", "admin_campaign:30": "SPRING-30"})
        result = await self.save_settings(command, await self.proof(command.operation()))
        self.assertEqual(result["config"]["promo_codes"]["admin_campaign:30"], "SPRING-30")
        async with self.sessions() as db:
            audit = await db.get(AdminPwaCommandAudit, result["command_id"])
        self.assertIn("admin_campaign:30", audit.result_json)
        self.assertNotIn("SPRING-30", audit.result_json)
        bad = LavaSettingsInput(**{**request.model_dump(), "promo_codes": {"referral:20": "no spaces!"}})
        with self.assertRaises(CommandError) as ctx:
            await self.prepare_settings(bad)
        self.assertEqual(str(ctx.exception), "invalid_promo_code")

    async def test_unsafe_modes_are_refused_but_manual_only_always_saves(self):
        self.settings.LAVA_ENABLED = False
        with self.assertRaises(CommandError) as ctx:
            await self.prepare_settings(_settings_input("lava_only"))
        self.assertEqual(ctx.exception.status, 409)
        self.settings.LAVA_ENABLED = True
        with self.assertRaises(CommandError):
            await self.prepare_settings(_settings_input("both", enabled=()))
        self.fake.product_type = "DIGITAL_PRODUCT"
        with self.assertRaises(CommandError) as ctx:
            await self.prepare_settings(_settings_input("both"))
        self.assertEqual(str(ctx.exception), "lava_offer_invalid")
        self.fake.unavailable = True
        command = await self.prepare_settings(_settings_input("manual_only"))
        result = await self.save_settings(command, await self.proof(command.operation()))
        self.assertEqual(result["config"]["checkout_mode"], "manual_only")

    async def test_tampered_or_stale_settings_are_rejected(self):
        command = await self.prepare_settings(_settings_input())
        proof = await self.proof(command.operation())
        tampered = LavaSettingsCommand(**{**command.model_dump(), "checkout_mode": "lava_only"})
        with self.assertRaises(CommandError) as ctx:
            await self.save_settings(tampered, proof)
        self.assertEqual(ctx.exception.status, 403)
        self.fake.prices["MONTHLY"] = "12.00"  # lava price changed after preparation
        with self.assertRaises(CommandError) as ctx:
            await self.save_settings(command, proof)
        self.assertEqual(ctx.exception.status, 409)
        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count()).select_from(AdminPwaCommandAudit)), 0)

    async def _action(self, **fields):
        async with self.sessions() as db:
            prepared = await prepare_lava_action(db, session_cookie=fixtures.COOKIE,
                                                 request=LavaActionInput(**fields), settings_obj=self.settings,
                                                 runtime_getter=lambda: self.runtime)
        command = LavaActionCommand.model_validate(prepared["operation"]["payload"])
        proof = await self.proof(command.operation())
        async with self.sessions() as db:
            return await execute_lava_action(db, session_cookie=fixtures.COOKIE,
                                             request=ExecuteLavaAction(**command.model_dump(), step_up_id=proof),
                                             settings_obj=self.settings, runtime_getter=lambda: self.runtime)

    async def test_link_unmatched_contract_grants_after_api_verification(self):
        contract = self.fake.add_external(amount="27.00")
        now = datetime.now(timezone.utc)
        async with self.sessions() as db:
            db.add(LavaInvoice(contract_id=contract, kind="external", currency="USD", source="admin_link",
                               status="unmatched", created_at=now, updated_at=now))
            await db.commit()
            invoice_id = (await db.execute(select(LavaInvoice.id))).scalar_one()
        result = await self._action(kind="link", invoice_id=invoice_id, user_id=2, plan_type="3_months")
        self.assertEqual(result["outcome"], "applied")
        async with self.sessions() as db:
            user = await db.get(User, 2)
            self.assertEqual(user.status, "active")
            payment = (await db.execute(select(Payment).where(Payment.user_id == 2))).scalar_one()
            self.assertEqual((payment.plan_type, payment.payment_method), ("3_months", "lava"))
        async with self.sessions() as db:
            reading = await read_lava(db, session_cookie=fixtures.COOKIE, settings_obj=self.settings)
        self.assertEqual(reading["lava"]["counts"]["paid_30d"], 1)
        with self.assertRaises(CommandError) as ctx:  # already linked
            await self._action(kind="link", invoice_id=invoice_id, user_id=2, plan_type="3_months")
        self.assertEqual(ctx.exception.status, 409)

    async def test_read_separates_buyer_non_payment_from_technical_incidents(self):
        now = datetime.now(timezone.utc)
        def invoice(*, status, review_reason=None):
            return LavaInvoice(
                contract_id=str(uuid4()), kind="first", user_id=2,
                plan_type="1_month", currency="USD", expected_amount=Decimal("7.90"),
                buyer_email="buyer@example.com", source="pwa", status=status,
                review_reason=review_reason, created_at=now, updated_at=now,
            )
        async with self.sessions() as db:
            db.add_all([
                invoice(status="created"),
                invoice(status="failed"),
                invoice(status="expired"),
                invoice(status="failed", review_reason="create_rejected"),
            ])
            await BotSettingRepository(db).set("lava_last_webhook_auth_failure_at", now.isoformat())
            await BotSettingRepository(db).set("lava_last_webhook_auth_failure_reason", "key_mismatch")
            await db.commit()
        async with self.sessions() as db:
            result = (await read_lava(db, session_cookie=fixtures.COOKIE,
                                      settings_obj=self.settings))["lava"]
        self.assertEqual(result["counts"]["awaiting_payment"], 1)
        self.assertEqual(result["counts"]["unsuccessful_payments"], 2)
        self.assertEqual(len(result["awaiting"]), 1)
        self.assertEqual(result["awaiting"][0]["amount"], "7.90")
        self.assertEqual(result["awaiting"][0]["amount_basis"], "expected")
        self.assertEqual({row["status"] for row in result["unsuccessful"]},
                         {"failed", "expired"})
        self.assertEqual(len(result["attention"]), 1)
        self.assertEqual(result["attention"][0]["review_reason"], "create_rejected")
        self.assertEqual(result["status"]["last_auth_failure_reason"], "key_mismatch")
        self.assertNotIn("buyer@example.com", str(result))

    async def test_read_scoped_unresolved_is_not_provider_failure_and_support_refs_are_distinct(self):
        now=datetime.now(timezone.utc)
        old=now-timedelta(days=4)
        def invoice(**kwargs):
            fields=dict(contract_id=str(uuid4()),kind="first",plan_type="1_month",currency="USD",
                expected_amount=Decimal("7.90"),buyer_email="private@example.com",source="pwa",
                status="created",created_at=old,updated_at=now,user_id=2)
            fields.update(kwargs)
            return LavaInvoice(**fields)
        async with self.sessions.begin() as db:
            direct=invoice(source="android",status="expired",last_checked_at=now)
            parent=invoice(source="miniapp",status="expired",user_id=3)
            db.add_all([direct,parent]);await db.flush()
            successor=invoice(source="android",recovery_parent_id=parent.id,user_id=3)
            marked1=invoice(source="miniapp",status="expired",user_id=4,android_reconcile_requested_at=now)
            marked2=invoice(user_id=4,android_reconcile_requested_at=now)
            completed=invoice(source="android",status="expired",user_id=5,provider_completed_at=now)
            provider_failed=invoice(source="android",status="expired",user_id=6,provider_failed_at=now)
            ordinary_expired=invoice(status="expired",user_id=7)
            ordinary_created=invoice(user_id=7)
            terminal=invoice(source="android",status="failed",user_id=8,review_reason="create_rejected")
            local_unknown=invoice(source="android",status="failed",user_id=9,review_reason="create_uncertain",
                contract_id="local-"+str(uuid4())[:30])
            active1=invoice(source="android",status="paid",user_id=2,paid_at=old,subscription_status="active")
            active2=invoice(status="paid",user_id=2,paid_at=now,subscription_status="active")
            marked_active1=invoice(status="paid",user_id=4,paid_at=old,subscription_status="active",android_reconcile_requested_at=now)
            marked_active2=invoice(source="miniapp",status="paid",user_id=4,paid_at=now,subscription_status="active",android_reconcile_requested_at=now)
            ordinary_active=invoice(status="paid",user_id=7,paid_at=now,subscription_status="active")
            db.add_all([successor,marked1,marked2,completed,provider_failed,ordinary_expired,ordinary_created,
                terminal,local_unknown,active1,active2,marked_active1,marked_active2,ordinary_active])
            await db.flush()
            ids={name:row.id for name,row in locals().copy().items() if isinstance(row,LavaInvoice)}
            refs={row.id:row.contract_id[:8] for row in (direct,parent,successor,marked1,marked2,completed,local_unknown,active1,active2,marked_active1,marked_active2)}
        before=len(self.fake.calls)
        async with self.sessions() as db:
            data=(await read_lava(db,session_cookie=fixtures.COOKIE,settings_obj=self.settings))["lava"]
        self.assertEqual(len(self.fake.calls),before)
        reconciliation={r["id"]:r for r in data["reconciliation"]}
        self.assertEqual(set(reconciliation),{ids[n] for n in ("direct","parent","successor","marked1","marked2","completed","local_unknown")})
        self.assertEqual(data["counts"]["reconciliation_pending"],7)
        self.assertEqual(reconciliation[ids["direct"]]["reconciliation_state"],"local_expiry")
        self.assertEqual(reconciliation[ids["direct"]]["status"],"expired") # read never rewrites ledger
        self.assertIsNone(reconciliation[ids["direct"]]["reconcile_requested_at"])
        self.assertIsNotNone(reconciliation[ids["direct"]]["last_checked_at"])
        self.assertEqual(reconciliation[ids["marked1"]]["reconciliation_state"],"local_expiry")
        self.assertIsNotNone(reconciliation[ids["marked1"]]["reconcile_requested_at"])
        self.assertEqual(reconciliation[ids["completed"]]["reconciliation_state"],"provider_completed")
        self.assertTrue(reconciliation[ids["completed"]]["can_recheck"])
        self.assertFalse(reconciliation[ids["local_unknown"]]["can_recheck"])
        self.assertEqual({r["id"] for r in data["unsuccessful"]},{ids["provider_failed"],ids["ordinary_expired"]})
        self.assertEqual(data["counts"]["unsuccessful_payments"],2)
        self.assertEqual([r["id"] for r in data["awaiting"]],[ids["ordinary_created"]])
        self.assertEqual(data["counts"]["awaiting_payment"],1)
        self.assertEqual([r["id"] for r in data["attention"]],[ids["terminal"]])
        self.assertEqual({r["id"] for r in data["recurring_review"]},{ids[n] for n in ("active1","active2","marked_active1","marked_active2")})
        self.assertEqual(data["counts"]["recurring_review"],4)
        self.assertEqual([r["id"] for r in data["recent"]],[ids["ordinary_active"]])
        self.assertNotIn("recurring_review",data["recent"][0])
        for row in data["reconciliation"]+data["recurring_review"]:
            self.assertEqual(row["contract"],refs[row["id"]])
            self.assertLessEqual(len(row["contract"]),8)
        self.assertNotIn("private@example.com",str(data))
        async with self.sessions() as db:
            self.assertEqual((await db.get(LavaInvoice,ids["direct"])).status,"expired")
            self.assertEqual(await db.scalar(select(func.count()).select_from(AdminPwaCommandAudit)),0)

    async def test_lava_read_catalog_and_amount_basis_do_not_write(self):
        before=datetime.now(timezone.utc)
        async with self.sessions.begin() as db:
            db.add_all([
                LavaInvoice(contract_id=str(uuid4()), kind="first", user_id=2, source="pwa",
                            status="paid", subscription_status="cancelled", plan_type="1_month",
                            paid_amount=Decimal("950"), expected_amount=Decimal("1000"), currency="RUB",
                            paid_at=before, buyer_email="synthetic-private@example.com"),
                LavaInvoice(contract_id=str(uuid4()), kind="first", user_id=2, source="pwa",
                            status="paid", subscription_status=None, plan_type="1_month",
                            paid_amount=Decimal("10"), currency="USD", paid_at=before),
                LavaInvoice(contract_id=str(uuid4()), kind="first", user_id=2, source="pwa",
                            status="created", plan_type="3_months", currency="USD"),
            ])
        self.fake.rub_prices={"MONTHLY":"970.00"}
        async with self.sessions() as db:
            report=(await read_lava_catalog(db, session_cookie=fixtures.COOKIE,
                settings_obj=self.settings,runtime_getter=lambda:self.runtime))["preflight"]
        prices=[(price["currency"],price["amount"]) for price in report["offers"][0]["prices"]
                if price["periodicity"]=="MONTHLY"]
        self.assertEqual(prices,[("USD","10.00"),("RUB","970.00")])
        self.assertEqual(self.fake.calls,[("GET","/api/v2/products")])
        calls=len(self.fake.calls)
        async with self.sessions() as db:
            data=(await read_lava(db,session_cookie=fixtures.COOKIE,settings_obj=self.settings))["lava"]
        self.assertEqual(len(self.fake.calls),calls)
        # Preserve the legacy compatibility count; only the unknown paid
        # first contract qualifies. It remains unknown, not recorded active.
        self.assertEqual(data["counts"]["active_subscriptions"],1)
        self.assertEqual({row["status"] for row in data["recent"]},{"paid"})
        cancelled=next(row for row in data["recent"] if row["subscription_status"]=="cancelled")
        unknown=next(row for row in data["recent"] if row["subscription_status"] is None)
        self.assertEqual((cancelled["amount"],cancelled["amount_basis"],cancelled["currency"]),
                         ("950.00","paid","RUB"))
        self.assertEqual((unknown["amount"],unknown["amount_basis"],unknown["currency"]),
                         ("10.00","paid","USD"))
        self.assertEqual((data["awaiting"][0]["amount"],data["awaiting"][0]["amount_basis"]),(None,None))
        self.assertNotIn("synthetic-private@example.com",str(data))
        self.fake.unavailable=True
        async with self.sessions() as db:
            outage=(await read_lava_catalog(db,session_cookie=fixtures.COOKIE,
                settings_obj=self.settings,runtime_getter=lambda:self.runtime))["preflight"]
        self.assertFalse(next(check["ok"] for check in outage["checks"] if check["code"]=="api_access"))
        self.assertEqual(outage["offers"],[])
        self.assertTrue(all(method=="GET" for method,_ in self.fake.calls))
        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count()).select_from(Payment)),1)
            self.assertEqual(await db.scalar(select(func.count()).select_from(LavaInvoice)),3)
            self.assertEqual(await db.scalar(select(func.count()).select_from(AdminPwaCommandAudit)),0)
            self.assertIsNone((await db.get(User,2)).end_date)

    async def test_action_payload_must_match_kind(self):
        with self.assertRaises(CommandError):
            await self._action(kind="cancel", user_id=2, invoice_id=5)
        with self.assertRaises(CommandError):
            await self._action(kind="chargeback", invoice_id=1)


    async def test_signed_single_marked_legacy_recheck_preserves_unknown_then_grants_paid(self):
        now=datetime.now(timezone.utc)
        contracts=[self.fake.add_external(), self.fake.add_external()]
        for contract in contracts:self.fake.invoices[contract]["status"]="IN_PROGRESS"
        async with self.sessions() as db:
            rows=[LavaInvoice(contract_id=contract,kind="first",user_id=2,plan_type="1_month",currency="USD",
                expected_amount=Decimal("10.00"),buyer_email="buyer@example.com",source="pwa",
                status="expired",created_at=now-timedelta(days=4),android_reconcile_requested_at=now)
                for contract in contracts]
            db.add_all(rows);await db.flush();ids=[row.id for row in rows];await db.commit()
        prepared=LavaActionCommand(kind="recheck",invoice_id=ids[0])
        proof=await self.proof(prepared.operation())
        async with self.sessions() as db:
            with self.assertRaises(CommandError):
                await execute_lava_action(db,session_cookie=fixtures.COOKIE,
                    request=ExecuteLavaAction(kind="recheck",invoice_id=ids[1],step_up_id=proof),
                    settings_obj=self.settings,runtime_getter=lambda:self.runtime)
        self.assertFalse(self.fake.calls)
        result=await self._action(kind="recheck",invoice_id=ids[0])
        self.assertEqual("retry",result["outcome"])
        async with self.sessions() as db:
            row=await db.get(LavaInvoice,ids[0]);self.assertEqual("expired",row.status)
            self.assertIsNone(row.provider_failed_at);self.assertIsNotNone(row.last_checked_at)
            self.assertIsNone((await db.get(LavaInvoice,ids[1])).last_checked_at)
        self.fake.complete(contracts[0])
        result=await self._action(kind="recheck",invoice_id=ids[0])
        self.assertEqual("applied",result["outcome"])
        async with self.sessions() as db:
            self.assertEqual("paid",(await db.get(LavaInvoice,ids[0])).status)
            self.assertEqual("expired",(await db.get(LavaInvoice,ids[1])).status)
        self.assertTrue(all(method=="GET" and path.endswith(contracts[0]) for method,path in self.fake.calls))


if __name__ == "__main__":
    unittest.main()



class LavaCurrencyPolicyFrontendTests(unittest.TestCase):
    def test_reconciliation_rows_show_truthful_labels_and_existing_signed_action_only(self):
        import json, subprocess
        from pathlib import Path
        source=Path("app/static/admin-pwa/app.js").read_text()
        helpers=source[source.index("function lavaInvoiceRow("):source.index("let lavaLinkInvoice=")]
        catalog=Path("app/static/admin-pwa/catalog.js").read_text()
        script="var window={};"+catalog+helpers+r"""
const adminCopy=window.HSKAI_ADMIN_I18N.uz, t=k=>adminCopy[k]||k;
const esc=value=>String(value??'').replaceAll('&','&amp;').replaceAll('<','&lt;');
const date=x=>String(x||'—'),LAVA_TERMS=[['1_month','1_month']];
const lavaStatusLabel=s=>t('lavaStatus_'+s),state={actor:true},drawerId=1,epoch=1;
function closeDrawer(){} function statePanel(){return ''} function btn(){return ''} function lavaWebhookWarning(){return ''}
let output='';function drawer(key,body){output=body};
const common={status:'expired',kind:'first',user_id:2,amount:'7.90',currency:'USD',created_at:'2026-12-29',contract:'abcdefgh'};
const lava={counts:{reconciliation_pending:3,recurring_review:2},reconciliation:[
 {...common,id:11,reconciliation_state:'local_expiry',can_recheck:true,reconcile_requested_at:'2027-01-02'},
 {...common,id:12,reconciliation_state:'provider_completed',can_recheck:true},
 {...common,id:13,reconciliation_state:'unconfirmed',can_recheck:false,contract:'local-xx'}],
 recurring_review:[{...common,id:21,status:'paid',subscription_status:'active',recurring_review:true},
 {...common,id:22,status:'paid',subscription_status:'active',recurring_review:true,contract:'ijklmnop'}],
 recent:[{...common,id:31,status:'paid',user_id:99,subscription_status:'active'}]};
async function api(){return {lava}};
lavaPayments().then(()=>console.log(JSON.stringify({output,copy:adminCopy})));
"""
        result=json.loads(subprocess.check_output(["node","-"],input=script,text=True))
        html,copy=result["output"],result["copy"]
        self.assertIn(copy["lavaReconciliation_local_expiry"],html)
        self.assertIn(copy["lavaReconciliation_provider_completed"],html)
        self.assertIn(copy["lavaReconcileNoProviderRef"],html)
        self.assertIn(copy["lavaRecurringReviewHint"],html)
        self.assertIn(copy["lavaLocalInvoiceRef"]+": #21",html)
        self.assertIn(copy["lavaLocalInvoiceRef"]+": #22",html)
        self.assertIn("ijklmnop",html)
        self.assertNotIn("local-xx",html)
        self.assertEqual(html.count('data-lava-act="recheck"'),2)
        self.assertEqual(html.count('data-lava-act="cancel"'),1)
        self.assertIn('data-lava-invoice="31"',html)
        self.assertNotIn('data-lava-invoice="13"',html)
        self.assertNotIn('data-lava-invoice="21"',html)

    def test_three_choices_preserve_the_legacy_default_and_only_real_edits_enable_save(self):
        import json
        import subprocess
        from pathlib import Path
        source=Path('app/static/admin-pwa/app.js').read_text()
        helpers=source[source.index('function lavaCurrencySelection('):source.index('async function lavaSettings(){')]
        save=source[source.index('function updateEditorSaveEnabled(){'):source.index('function showSavedAndDismiss(')]
        script=helpers+save+r"""
const result={legacy:lavaCurrencySelection({currency:'USD'}),
 usd:lavaCurrencySelection({enabled_currencies:['USD']}),rub:lavaCurrencySelection({enabled_currencies:['RUB']}),
 both:lavaCurrencySelection({enabled_currencies:['USD','RUB']}),
 usdPolicy:lavaCurrencyPolicy('USD','RUB'),rubPolicy:lavaCurrencyPolicy('RUB','USD'),
 bothPolicy:lavaCurrencyPolicy('both','RUB')};
const overlay={},button={disabled:null};let signing=false,changed=false;
const $=id=>id==='overlay'?overlay:null;
const document={querySelector:()=>button},editorBaseline={panel:overlay,value:'same'},managementDraft=null,managementPreparing=false;
function editorActionOnly(){return false}function editorValue(){return changed?'changed':'same'}
updateEditorSaveEnabled();result.unchangedDisabled=button.disabled;
changed=true;updateEditorSaveEnabled();result.editEnabled=!button.disabled;
signing=true;updateEditorSaveEnabled();result.signingDisabled=button.disabled;
signing=false;changed=false;updateEditorSaveEnabled();result.revertedDisabled=button.disabled;
console.log(JSON.stringify(result));
"""
        result=json.loads(subprocess.check_output(['node','-e',script],text=True))
        self.assertEqual({k:result[k] for k in ['legacy','usd','rub','both']},
                         dict(legacy='both',usd='USD',rub='RUB',both='both'))
        self.assertEqual(result['usdPolicy'],dict(currency='USD',enabled_currencies=['USD']))
        self.assertEqual(result['rubPolicy'],dict(currency='RUB',enabled_currencies=['RUB']))
        self.assertEqual(result['bothPolicy'],dict(currency='RUB',enabled_currencies=['USD','RUB']))
        for key in ['unchangedDisabled','editEnabled','signingDisabled','revertedDisabled']:
            self.assertTrue(result[key],key)
        self.assertNotIn('lavaPriceRefreshPending',source)
