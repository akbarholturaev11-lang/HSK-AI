"""Loading placeholders and the in-memory section cache of the Admin PWA.

The shipped shell, CSS, catalogue and CSP are real; the API answers are
synthetic and can be held back, so what the owner sees while waiting is checked
without timing guesses.
Run: python -m tests.e2e.admin_pwa_loading_browser --output /tmp/admin-pwa-loading
"""
import argparse
import asyncio
import json
from pathlib import Path
from types import SimpleNamespace

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from playwright.async_api import async_playwright, expect

from app.admin_api.pwa_bootstrap import create_admin_pwa_bootstrap_router

ORIGIN = "https://hskai.app"
STAMP = "2026-10-25T01:00:00+00:00"
API = ORIGIN + "/api/admin/v1/"
SECTIONS = {"home": "analytics", "stats": "analytics", "users": "users/search", "payments": "payments/list"}


class Server:
    """Answers at once unless a path is held; ``version`` changes the data."""

    def __init__(self):
        self.calls, self.gates, self.failing, self.version, self.unread = [], {}, set(), 1, 1

    def hold(self, path):
        self.gates[path] = asyncio.Event()

    def release(self, path):
        self.gates.pop(path).set()

    def answer(self, path, body):
        data = {"ok": True}
        if path == "me":
            data.update(user_id=101, auth_method="webauthn", push_available=False)
        elif path == "analytics":
            data.update(available=True, platform="overall", period=body["period"], generated_at=STAMP,
                        scope={"section": body["section"]}, metrics={
                            "users_total": 10 + self.version, "new_accounts": 1, "active_accounts": 2, "active_pro": 1,
                            "active_today": 2, "pending_current": 0, "expiring_pro": 1, "paying_accounts": 1,
                            "bot_blocked": 0, "blocked_current": 0, "activity": {"points": []}, "levels": [],
                            "languages": [], "payments_by_status": {"pending": 0, "approved": 1, "rejected": 0},
                            "course_engagement": {"engaged_accounts": 2, "started_accounts": 1, "completed_accounts": 1}})
        elif path == "users/search":
            data.update(next_before_id=None, items=[
                {"user_id": n, "name": f"Synthetic {n}", "username": None, "language": "tj", "level": "hsk2",
                 "created_at": STAMP, "status": "free"} for n in range(1, 2 + self.version)])
        elif path == "payments/list":
            data.update(next_before_id=None, items=[
                {"payment_id": 5, "name": "Synthetic payer", "amount": 10, "currency": "TJS", "status": "pending",
                 "payment_method": "dc_city", "plan_type": "1_month", "submitted_at": STAMP, "source": "pwa"}])
        elif path == "inbox/unread-count":
            data.update(unread_count=self.unread, capped=False)
        elif path == "inbox/list":
            data.update(next_before=None, items=[{
                "source": "technical", "source_id": 1, "user_id": 7, "triage_status": "new" if self.unread else "read",
                "triage_priority": "normal", "triage_revision": 0, "triage_assigned_to": None, "created_at": STAMP,
                "message": "Synthetic", "has_attachment": False, "image_preview_available": False,
                "feedback_parts": None}])
        elif path == "inbox/mark-all-read":
            self.unread = 0
            data.update(updated=1, has_more=False, cutoff=STAMP)
        return data


async def check(output, width, height):
    app = FastAPI()
    app.include_router(create_admin_pwa_bootstrap_router(settings_obj=SimpleNamespace(
        ADMIN_PWA_ENABLED=True, ADMIN_PWA_PUBLIC_ORIGIN=ORIGIN)))
    server, errors = Server(), []

    async def serve(route):
        request = route.request
        assert request.url.startswith(ORIGIN + "/"), request.url
        if request.url == ORIGIN + "/admin/sw.js":
            await route.abort()
            return
        if not request.url.startswith(API):
            async with AsyncClient(transport=ASGITransport(app=app), base_url=ORIGIN) as client:
                response = await client.get(request.url.removeprefix(ORIGIN))
            headers = {k: v for k, v in response.headers.items() if k != "content-length"}
            await route.fulfill(status=response.status_code, headers=headers, body=response.content)
            return
        path = request.url.removeprefix(API)
        body = request.post_data_json if request.method == "POST" else None
        server.calls.append(path)
        if path in server.gates:
            await server.gates[path].wait()
        if path in server.failing:
            await route.fulfill(status=503, content_type="application/json", body='{"ok":false,"error":"unavailable"}')
            return
        await route.fulfill(status=200, content_type="application/json", body=json.dumps(server.answer(path, body)))

    async with async_playwright() as pw:
        browser = await pw.chromium.launch()
        context = await browser.new_context(viewport={"width": width, "height": height}, service_workers="block")
        await context.route("**/*", serve)
        page = await context.new_page()
        page.on("pageerror", lambda error: errors.append(str(error)))
        waiting = page.locator("#content .skeleton")
        nav = page.locator(".mobile-tabs" if width < 761 else ".sidebar .nav")
        rows = page.locator(".directory-user-card:visible, .user-row:visible")

        async def open_section(route):
            await nav.locator(f"[data-route={route}]").click()

        async def shot(name):
            await page.wait_for_timeout(350)
            await page.screenshot(path=str(output / f"{name}-{width}.png"))

        # First visit: placeholders, not an empty screen with one word.
        server.hold("analytics")
        await page.goto(ORIGIN + "/admin/")
        await expect(waiting).to_have_attribute("data-skeleton", "home")
        await expect(waiting).to_have_attribute("role", "status")
        await expect(waiting.locator(".sk-card")).to_have_count(4)
        assert await waiting.locator(".sk-shapes").get_attribute("aria-hidden") == "true"
        await shot("loading-home")
        shape = await waiting.locator(".sk-card").first.bounding_box()
        server.release("analytics")
        await expect(page.locator(".home-metric")).to_have_count(4)
        await expect(waiting).to_have_count(0)
        real = await page.locator(".home-metric").first.bounding_box()
        # The real card lands where its placeholder was.
        assert abs(shape["x"] - real["x"]) <= 1 and abs(shape["y"] - real["y"]) <= 1, (shape, real)
        assert abs(shape["width"] - real["width"]) <= 1 and abs(shape["height"] - real["height"]) <= 16, (shape, real)

        # The section's own search and filters stay usable while it is read.
        for route, control in (("users", "#userQuery"), ("payments", ".finance-tabs"), ("stats", ".stats-category-tabs")):
            path = SECTIONS[route]
            server.hold(path)
            await open_section(route)
            await expect(waiting).to_be_visible()
            await expect(page.locator(control)).to_be_visible()
            await shot("loading-" + route)
            server.release(path)
            await expect(waiting).to_have_count(0)
        assert await page.evaluate("document.documentElement.scrollWidth<=innerWidth")

        # Second visit: the last answer is there at once and is read again behind it.
        server.hold("users/search")
        before = server.calls.count("users/search")
        await open_section("users")
        await expect(rows).to_have_count(2)
        await expect(waiting).to_have_count(0)
        # An answer that arrives now keeps the typed text and the focus.
        await page.locator("#userQuery").click()
        await page.keyboard.type("aki")
        server.version = 2
        server.release("users/search")
        await expect(rows).to_have_count(3)
        assert server.calls.count("users/search") == before + 1, server.calls
        await expect(page.locator("#userQuery")).to_have_value("aki")
        await expect(page.locator("#userQuery")).to_be_focused()

        # An open menu is not closed by the answer; the new figures follow it.
        server.hold("analytics")
        await open_section("home")
        await expect(page.locator(".home-metric .metric-value").first).to_have_text("11")
        await page.locator("[data-action=platform]").click()
        choice = page.locator("[data-platform=iphone_pwa]")
        await expect(choice).to_be_visible()
        server.release("analytics")
        await page.wait_for_timeout(700)
        await expect(choice).to_be_visible()
        await page.keyboard.press("Escape")
        await expect(page.locator(".home-metric .metric-value").first).to_have_text("12")

        # A failed second read says so instead of leaving old figures unmarked.
        server.failing.add("payments/list")
        await open_section("payments")
        await expect(page.locator("#content .state-panel [data-action=reload]")).to_be_visible()
        server.failing.clear()
        await page.locator("#content [data-action=reload]").click()
        await expect(page.locator("#content .state-panel [data-action=reload]")).to_have_count(0)

        # Any change empties the cache, so nothing older than it is shown again.
        await page.locator(".topbar [data-action=feedback]").click()
        await page.locator("[data-inbox-mark-all]").click()
        await expect(page.locator("[data-inbox-mark-all]")).to_have_count(0)
        await page.locator(".drawer-close").click()
        await expect(page.locator("#overlay")).to_have_count(0)
        server.hold("users/search")
        await open_section("users")
        await expect(waiting).to_be_visible()
        server.release("users/search")
        await expect(rows).to_have_count(3)

        # Private data stays in this page: nothing on disk, nothing after offline.
        stored = await page.evaluate(
            "(async()=>JSON.stringify([{...localStorage},{...sessionStorage},await caches.keys()]))()")
        assert "Synthetic" not in stored and "users/search" not in stored, stored
        await page.evaluate("window.dispatchEvent(new Event('offline'))")
        await expect(rows).to_have_count(0)
        server.hold("users/search")
        await page.locator("[data-action=boot]").click()
        await expect(waiting).to_have_attribute("data-skeleton", "list")
        server.release("users/search")
        await expect(rows).to_have_count(3)
        assert not errors, errors
        await context.unroute_all(behavior="ignoreErrors")
        await browser.close()


async def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", required=True)
    output = Path(parser.parse_args().output)
    output.mkdir(parents=True, exist_ok=True)
    await check(output, 390, 844)
    await check(output, 1280, 900)
    print("Loading: placeholders in place of the first read, instant second visit with a background read, typed text "
          "and open menu kept, change/offline empty the cache, nothing stored, at 390/1280 passed")


if __name__ == "__main__":
    asyncio.run(main())
