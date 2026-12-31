"""Tests for GET /shop-rewards learner P7 page, milestone shop_origin & Shop QR token interop."""
from __future__ import annotations

import base64
import json
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from types import SimpleNamespace

from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives.serialization import Encoding, NoEncryption, PrivateFormat, PublicFormat
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db.base import Base
from app.db.models.bot_setting import BotSetting
from app.db.models.course_miniapp_profile import CourseMiniAppProfile
from app.db.models.user import User
from app.services import shop_milestones, shop_premium_qr

ROOT = Path(__file__).resolve().parents[1]
SHOP_KEY = Ed25519PrivateKey.generate()
PARENT_KEY = Ed25519PrivateKey.generate()
SHOP_ORIGIN = "https://shop.hskai.app"
PARENT_ORIGIN = "https://hskai.app"
NOW = datetime.now(timezone.utc).replace(microsecond=0)


def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).decode("ascii").rstrip("=")


def _settings(**overrides):
    data = {
        "SHOP_P7_ENABLED": True,
        "SHOP_P7_SHOP_ORIGIN": SHOP_ORIGIN,
        "SHOP_P7_PARENT_ORIGIN": PARENT_ORIGIN,
        "SHOP_P7_SHOP_PUBLIC_KEY": _b64u(SHOP_KEY.public_key().public_bytes(Encoding.Raw, PublicFormat.Raw)),
        "SHOP_P7_SIGNING_KEY": _b64u(PARENT_KEY.private_bytes(Encoding.Raw, PrivateFormat.Raw, NoEncryption())),
        "SHOP_P7_COUNTRY_HEADER": "X-Client-Country",
        "SHOP_CUSTOMER_CLIENT_ID": "shop-web",
        "DESKTOP_AUTH_SIGNING_SECRET": "s" * 40,
    }
    data.update(overrides)
    return SimpleNamespace(**data)


def _shop_signed_qr_token(code_id: str) -> str:
    """Signs a token using the exact header & claims emitted by HSK AI SHOP's `signParentToken`."""
    header = _b64u(json.dumps({"alg": "EdDSA", "typ": "hskai-p7+jwt"}, separators=(",", ":")).encode("utf-8"))
    iat = int((NOW - timedelta(seconds=30)).timestamp())
    payload = _b64u(json.dumps({
        "iss": SHOP_ORIGIN,
        "aud": PARENT_ORIGIN,
        "purpose": "premium_qr_claim",
        "jti": code_id,
        "iat": iat,
        "exp": iat + 600,
    }, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64u(SHOP_KEY.sign(signing_input))
    return f"{header}.{payload}.{sig}"


class ShopRewardsPageTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.engine = create_async_engine("sqlite+aiosqlite:///:memory:")
        async with self.engine.begin() as conn:
            await conn.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine, expire_on_commit=False)
        async with self.sessions() as db:
            db.add(User(id=1, telegram_id=1001, username="learner_tj", language="tj"))
            await db.commit()

    async def asyncTearDown(self):
        await self.engine.dispose()

    def test_shop_rewards_static_html_and_route_security_headers(self):
        html_path = ROOT / "app" / "static" / "shop-rewards.html"
        self.assertTrue(html_path.is_file())
        body = html_path.read_text(encoding="utf-8")
        self.assertIn("/api/v3/shop/", body)
        self.assertIn("/api/v3/pwa/shop/", body)
        self.assertIn("X-Telegram-Init-Data", body)
        self.assertIn("X-HSK-PWA-CSRF", body)
        self.assertIn("history.replaceState", body)
        self.assertIn("#milestone=", body)
        self.assertIn("/iphone-pwa/checkout", body)
        self.assertIn('content="noindex,nofollow,noarchive"', body)

        main_py = (ROOT / "app" / "main.py").read_text(encoding="utf-8")
        self.assertIn('@app.get("/shop-rewards")', main_py)
        self.assertIn("SHOP_REWARDS_HTML_HEADERS", main_py)
        self.assertIn('"Cache-Control": "no-store"', main_py)
        self.assertIn('"Referrer-Policy": "no-referrer"', main_py)
        self.assertIn('"X-Robots-Tag": "noindex, nofollow, noarchive"', main_py)

    async def test_shop_signed_qr_token_claims_personal_pro_offer_and_milestone_returns_shop_origin(self):
        async with self.sessions() as db:
            db.add(BotSetting(
                key=shop_premium_qr.PREMIUM_QR_POLICY_KEY,
                value=json.dumps({"enabled": True, "discount_percent": 20, "offer_hours": 72,
                                  "free_enabled": True, "trial_enabled": True, "pro_enabled": False, "max_claims": 10}),
            ))
            db.add(BotSetting(
                key=shop_milestones.MILESTONE_POLICY_KEY,
                value=json.dumps({"enabled": True, "streak_days": [7], "xp_totals": [], "level_completion": False}),
            ))
            db.add(CourseMiniAppProfile(user_id=1, current_streak=9, longest_streak=9, xp_total=100))
            await db.commit()

            user = await db.get(User, 1)
            token = _shop_signed_qr_token("pqc_1234567890abcdef123456")
            claimed = await shop_premium_qr.claim_premium_qr(db, user, token, _settings(), now=NOW)
            self.assertEqual(claimed["status"], "claimed")
            self.assertEqual(claimed["offer"]["percent"], 20)

            ms = await shop_milestones.milestone_proofs(db, user, _settings(), country="TJ", now=NOW)
            self.assertEqual(ms["status"], "ok")
            self.assertEqual(ms["shop_origin"], SHOP_ORIGIN)
            self.assertEqual([item["milestone"] for item in ms["milestones"]], ["streak:7"])


if __name__ == "__main__":
    unittest.main()
