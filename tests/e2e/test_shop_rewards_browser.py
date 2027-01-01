"""Exercise the local rewards page with the bundled SDK and synthetic learner responses."""
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from playwright.sync_api import expect

from tests.e2e.test_course_quests_web import browser  # noqa: F401

STATIC = Path(__file__).resolve().parents[2] / "app" / "static"
ORIGIN = "https://rewards.example.test"
MARKER = "synthetic-qr-for-browser-check"


@pytest.mark.parametrize("mode", ["guest", "pwa", "telegram"])
def test_qr_transport_does_not_persist_the_claim(browser, mode):
    page = browser.new_page(viewport={"width": 375, "height": 812})
    calls, errors = [], []
    page.on("pageerror", lambda e: errors.append(str(e)))

    def serve(route):
        request = route.request
        path = urlsplit(request.url).path
        assert request.url.startswith(ORIGIN + "/")
        assert MARKER not in request.url
        if path == "/shop-rewards":
            return route.fulfill(path=STATIC / "shop-rewards.html")
        if path in ("/assets/telegram-web-app.js", "/course_v3_data/design-tokens.css"):
            return route.fulfill(path=STATIC / path[1:])
        if path == "/api/v3/pwa-auth/session":
            assert mode != "telegram"
            if mode == "guest":
                return route.fulfill(status=401, json={"ok": False})
            return route.fulfill(json={"ok": True, "csrf": "synthetic-csrf"})
        prefix = "/api/v3/shop/" if mode == "telegram" else "/api/v3/pwa/shop/"
        assert path.startswith(prefix) and request.method == "POST"
        if mode == "telegram":
            assert request.headers.get("x-telegram-init-data") == "synthetic-init"
            assert "x-hsk-pwa-csrf" not in request.headers
        else:
            assert request.headers.get("x-hsk-pwa-csrf") == "synthetic-csrf"
            assert "x-telegram-init-data" not in request.headers
        calls.append(path.removeprefix(prefix))
        if calls[-1] == "qr/claim":
            assert request.post_data_json == {"token": MARKER}
            return route.fulfill(json={"ok": True, "status": "claimed"})
        return route.fulfill(json={"ok": True, "status": "ok", "shop_origin": "https://shop.example.test",
                                   "milestones": [{"milestone": "streak:7", "proof": "synthetic-proof"}]})

    try:
        page.route("**/*", serve)
        extra = "&tgWebAppData=synthetic-init" if mode == "telegram" else ""
        page.goto(f"{ORIGIN}/shop-rewards?lang=uz#qr={MARKER}{extra}")
        if mode == "guest":
            expect(page.locator("#authCard")).to_be_visible()
            assert not calls
        else:
            expect(page.locator("#msList a")).to_have_attribute(
                "href", "https://shop.example.test/rewards#milestone=synthetic-proof")
            assert calls == ["qr/claim", "milestones"]
            checkout = "/subscription.html" if mode == "telegram" else "/iphone-pwa/checkout"
            expect(page.locator("#qrAction")).to_have_attribute("href", checkout)
            page.locator('[data-lang="ru"]').click()
            expect(page.locator("#msList a")).to_have_attribute(
                "href", "https://shop.example.test/ru/rewards#milestone=synthetic-proof")
        assert not errors
        assert MARKER not in page.url
        for store in ("sessionStorage", "localStorage", "window.Telegram.WebView.initParams"):
            assert not page.evaluate(f"marker => JSON.stringify({store}).includes(marker)", MARKER), store
    finally:
        page.close()
