"""Exercise the real customer issuer callback in a fresh browser.

No Telegram/Google network, real credentials, or production rows are used.
Synthetic bot approval uses the existing issuer challenge service, and the
browser crosses the actual HTTPS GET/POST cookie and CSP boundary.
"""
import asyncio
import os
import socket
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

import pytest
import uvicorn
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.x509.oid import NameOID
from fastapi import FastAPI, Request
from sqlalchemy import func, select

from app.api.shop_customer_auth import create_shop_customer_router
from app.db.models.shop_customer_auth import CustomerAccountSession, CustomerLoginAttempt
from app.services.shop_customer_auth_service import SHOP_ACCOUNT_COOKIE, ShopCustomerIssuer
from tests import test_shop_customer_issuer as issuer_fixture

playwright = pytest.importorskip("playwright.async_api")


class TestShopTelegramReturnBrowser(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        await issuer_fixture.CustomerIssuerTests.asyncSetUp(self)
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        path = Path(self.tmp.name)
        key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
        name = x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "localhost")])
        now = datetime.now(timezone.utc)
        cert = (x509.CertificateBuilder().subject_name(name).issuer_name(name)
                .public_key(key.public_key()).serial_number(x509.random_serial_number())
                .not_valid_before(now - timedelta(days=1)).not_valid_after(now + timedelta(days=1))
                .sign(key, hashes.SHA256()))
        (path / "cert.pem").write_bytes(cert.public_bytes(serialization.Encoding.PEM))
        (path / "key.pem").write_bytes(key.private_bytes(
            serialization.Encoding.PEM, serialization.PrivateFormat.PKCS8, serialization.NoEncryption()))
        sock = socket.socket()
        sock.bind(("127.0.0.1", 0))
        self.origin = "https://127.0.0.1:" + str(sock.getsockname()[1])
        self.shop = "https://localhost:" + str(sock.getsockname()[1])
        self.settings.SHOP_CUSTOMER_ISSUER = self.origin
        self.settings.SHOP_CUSTOMER_REDIRECTS = [self.shop + "/api/v1/auth/callback"]
        app = FastAPI()

        self.callback_started = asyncio.Event()
        self.callback_disconnected = asyncio.Event()
        self.resume_callback = asyncio.Event()
        self.resume_callback.set()

        @app.get("/api/v1/auth/callback")
        async def synthetic_shop_callback(request: Request):
            self.callback_started.set()
            while not self.resume_callback.is_set():
                if await request.is_disconnected():
                    self.callback_disconnected.set()
                    break
                await asyncio.sleep(0.02)
            return {"ok": True}

        app.include_router(create_shop_customer_router(session_factory=self.sessions, settings_obj=self.settings))
        self.server = uvicorn.Server(uvicorn.Config(
            app, ssl_certfile=str(path / "cert.pem"), ssl_keyfile=str(path / "key.pem"),
            log_level="error", access_log=False))
        self.server_task = asyncio.create_task(self.server.serve(sockets=[sock]))
        for _ in range(100):
            if self.server.started:
                break
            await asyncio.sleep(0.025)
        self.assertTrue(self.server.started)
        self.pw = await playwright.async_playwright().start()
        self.browser = await getattr(self.pw, os.environ.get("PWA_E2E_ENGINE", "chromium")).launch(headless=True)

    async def asyncTearDown(self):
        await self.browser.close()
        await self.pw.stop()
        self.server.should_exit = True
        await asyncio.wait_for(self.server_task, timeout=10)
        await issuer_fixture.CustomerIssuerTests.asyncTearDown(self)

    async def start(self, context, *, active=False):
        if active:
            await context.add_cookies([{"name": SHOP_ACCOUNT_COOKIE, "value": self.account,
                "url": self.origin, "httpOnly": True, "secure": True, "sameSite": "Lax"}])
        response = await context.request.get(self.origin + "/oauth/authorize",
            params=issuer_fixture.authorization(self.settings) | {"method_hint":"telegram"}, max_redirects=0)
        self.assertEqual(response.status, 303)
        payload = parse_qs(urlsplit(response.headers["location"]).query)["start"][0]
        attempt = payload[len("shop_signin_"):]
        async with self.sessions() as db:
            url = await ShopCustomerIssuer(db,self.settings).shop_telegram_challenge(
                attempt_id=attempt,telegram_id=9001,chat_id=9001,private=True,approve=True)
            await db.commit()
        return url, attempt

    async def browser_context(self, locale="ru-RU"):
        return await self.browser.new_context(ignore_https_errors=True,
            viewport={"width":390,"height":844}, locale=locale)

    async def test_actual_conflicting_account_shows_recovery_without_switch(self):
        context = await self.browser_context()
        url, attempt = await self.start(context, active=True)
        page = await context.new_page()
        async with page.expect_response(lambda r:
                r.url == self.origin + "/oauth/telegram/return" and r.request.method == "POST") as returned:
            await page.goto(url)
        self.assertEqual((await returned.value).status, 409)
        await playwright.expect(page.locator("#status")).to_contain_text("не связан")
        await playwright.expect(page.locator("#retry")).to_be_visible()
        await playwright.expect(page.locator("#retry")).to_have_attribute("href",self.shop + "/ru/auth")
        self.assertEqual(urlsplit(page.url).fragment, "")
        self.assertEqual([x["value"] == self.account for x in await context.cookies()
            if x["name"] == SHOP_ACCOUNT_COOKIE], [True])
        async with self.sessions() as db:
            self.assertIsNone((await db.get(CustomerLoginAttempt, attempt)).consumed_at)
            self.assertEqual(await db.scalar(select(func.count(CustomerAccountSession.token_hash))),1)
        await context.close()

    async def test_original_browser_completes_and_wrong_browser_gets_visible_retry(self):
        original = await self.browser_context("uz-UZ")
        url, attempt = await self.start(original)
        other = await self.browser_context("tg-TJ")
        other_page = await other.new_page()
        async with other_page.expect_response(lambda r:
                r.url == self.origin + "/oauth/telegram/return" and r.request.method == "POST") as returned:
            await other_page.goto(url)
        self.assertEqual((await returned.value).status,400)
        await playwright.expect(other_page.locator("#status")).to_contain_text("анҷом нашуд")
        await playwright.expect(other_page.locator("#retry")).to_be_visible()
        self.assertEqual(urlsplit(other_page.url).fragment,"")
        await other.close()
        # A real browser code/session round trip, terminating at a local mock
        # of the registered relying-party callback, never an external request.
        page = await original.new_page()
        async with page.expect_response(lambda r:
                r.url == self.origin + "/oauth/telegram/return" and r.request.method == "POST") as returned:
            await page.goto(url)
        self.assertEqual((await returned.value).status,200)
        await page.wait_for_url(self.shop + "/api/v1/auth/callback?**")
        self.assertEqual(urlsplit(page.url).fragment,"")
        self.assertTrue(any(x["name"] == SHOP_ACCOUNT_COOKIE for x in await original.cookies()))
        async with self.sessions() as db:
            self.assertIsNotNone((await db.get(CustomerLoginAttempt, attempt)).consumed_at)
            self.assertEqual(await db.scalar(select(func.count(CustomerAccountSession.token_hash))),2)
        await original.close()

    async def test_slow_callback_has_no_competing_restart_navigation(self):
        context = await self.browser_context()
        url, _ = await self.start(context)
        page = await context.new_page()
        # Playwright waits for ongoing navigations before resolving a locator.
        # Observe the old page itself, including its pending navigation state.
        handoff_states = []
        await page.expose_function("observeReturnStatus", lambda text, hidden: handoff_states.append((text, hidden)))
        await page.add_init_script("""addEventListener('DOMContentLoaded', () => {
          const s = document.querySelector('#status'), r = document.querySelector('#retry');
          if (s && r) new MutationObserver(() => window.observeReturnStatus(
            s.textContent, getComputedStyle(r).display === 'none'
          )).observe(s, {childList:true, subtree:true, characterData:true});
        });""")
        posted, continue_post = asyncio.Event(), asyncio.Event()
        async def hold_return(route):
            if route.request.method == "POST":
                posted.set()
                await asyncio.wait_for(continue_post.wait(), 10)
            await route.continue_()
        await context.route(self.origin + "/oauth/telegram/return", hold_return)
        self.resume_callback.clear()
        try:
            await page.goto(url, wait_until="domcontentloaded")
            await asyncio.wait_for(posted.wait(), 10)
            await playwright.expect(page.locator("#status")).to_have_text("Подтверждаем вход…")
            await playwright.expect(page.get_by_role("link")).to_have_count(0)
            continue_post.set()
            await asyncio.wait_for(self.callback_started.wait(), 10)
            # The previous document remains live while a genuine cross-origin
            # HTTP callback is pending. A recovery link here cancels the callback.
            self.assertIn(("Открываем Shop…", True), handoff_states)
            self.resume_callback.set()
            await page.wait_for_url(self.shop + "/api/v1/auth/callback?**")
            await playwright.expect(page.locator("body")).to_contain_text('"ok":true')
            self.assertFalse(self.callback_disconnected.is_set())
        finally:
            continue_post.set()
            self.resume_callback.set()
            await context.close()

    async def test_without_javascript_a_clean_shop_restart_is_available(self):
        context = await self.browser.new_context(ignore_https_errors=True,
            java_script_enabled=False, locale="ru-RU")
        page = await context.new_page()
        await page.goto(self.origin + "/oauth/telegram/return")
        link = page.get_by_role("link", name="Вернуться в Shop")
        await playwright.expect(link).to_have_count(1)
        await playwright.expect(link).to_have_attribute("href", self.shop + "/ru/auth")
        await context.close()

    async def test_missing_fragment_and_network_error_never_leave_blank_page(self):
        context = await self.browser_context("uz-UZ")
        page = await context.new_page()
        await page.goto(self.origin + "/oauth/telegram/return")
        await playwright.expect(page.locator("#status")).to_contain_text("yakunlanmadi")
        url, _ = await self.start(context)
        async def disconnect(route):
            if route.request.method == "POST":
                await route.abort()
            else:
                await route.continue_()
        await context.route(self.origin + "/oauth/telegram/return", disconnect)
        await page.close()
        page = await context.new_page()
        await page.goto(url)
        await playwright.expect(page.locator("#status")).to_contain_text("yakunlanmadi")
        self.assertEqual(urlsplit(page.url).fragment, "")
        await context.close()
