"""PWA Pro checkout requests the verified payment page externally, keeps the
app available and offers a user-gesture link to the same invoice if a popup
is blocked. Only server status decides the payment outcome."""
import json
import mimetypes
import os
from pathlib import Path
from urllib.parse import urlsplit

import pytest

from tests.e2e.test_pwa_installed_trial import browser  # noqa: F401
from tests.e2e.test_pwa_pro_sheet import ProPage
from tests.e2e.test_miniapp_pro_checkout_layer import TelegramLayer, TELEGRAM_SDK

playwright = pytest.importorskip("playwright.sync_api")
STATIC = Path(__file__).resolve().parents[2] / "app/static"
ORIGIN = "https://hsk-lava-link-qa.invalid"
COURSE = """<!doctype html>
  <html lang="uz"><head><meta charset="utf-8">
  <meta name="viewport" content="width=device-width,initial-scale=1">
  <link rel="stylesheet" href="/course_v3_data/iphone-pwa-inline-pro.css?v=e2e">
  </head><body>
  <script src="/course_v3_data/hsk-subscription-presentation.js?v=e2e"></script>
                <script src="/course_v3_data/iphone-pwa-inline-pro.js?v=e2e"></script>
  </body></html>"""


def _server(url, captured, status):
    def serve(route):
        path = urlsplit(route.request.url).path
        if route.request.url.startswith("https://app.lava.top/"):
            route.fulfill(status=200, body="<html><body>Provider checkout ready</body></html>",
                          content_type="text/html; charset=utf-8")
            return
        if path == "/iphone-pwa/course":
            route.fulfill(status=200, content_type="text/html; charset=utf-8", body=COURSE)
            return
        if path == "/api/v3/pwa-auth/session":
            route.fulfill(status=200, json={"ok": True, "csrf": "qa-csrf", "user_id": 1})
            return
        if path == "/api/v3/pwa/subscription/overview":
            route.fulfill(status=200, json={"ok": True, "lava": {
                "mode": "both", "email": "buyer@example.com",
                "plans": [
                    {"plan_type": "1_month", "amount": "7.90", "currency": "USD"},
                    {"plan_type": "12_months", "amount": "64.90", "currency": "USD"},
                ]}})
            return
        if path == "/api/v3/pwa/subscription/lava/start":
            payload = json.loads(route.request.post_data)
            assert payload["plan_type"] == "1_month"
            assert payload["email"] == "buyer@example.com"
            captured.append(("start", payload))
            checkout_id = 4241 + sum(c[0] == "start" for c in captured)
            route.fulfill(status=200, json={"ok": True, "checkout_id": checkout_id, "payment_url": url})
            return
        if path == "/api/v3/pwa/subscription/lava/status":
            payload = json.loads(route.request.post_data)
            captured.append(("status", payload["checkout_id"]))
            route.fulfill(status=200, json={"ok": True, "status": status["value"]})
            return
        if path == "/api/v3/pwa/subscription/exit-offer":
            payload = json.loads(route.request.post_data)
            captured.append(("offer", payload["action"]))
            route.fulfill(status=200, json={"ok": True, "available": True, "percent": 20})
            return
        if path == "/api/v3/pwa/subscription/inline-event":
            route.fulfill(status=200, json={"ok": True, "recorded": True})
            return
        if path.startswith("/api/"):
            route.fulfill(status=404, json={"error": "unknown"})
            return
        file = STATIC / path.lstrip("/")
        if file.is_file():
            mime, _ = mimetypes.guess_type(file)
            route.fulfill(path=str(file), content_type=mime or "application/octet-stream")
            return
        route.fulfill(status=404, body="")
    return serve


@pytest.mark.parametrize("url,expected,throws", [
    ("https://app.lava.top/pay/demo", True, False),
    ("https://app.lava.top/pay/demo", True, True),
    ("https://payments.attacker.invalid/pay/demo", False, False),
])
def test_pro_button_opens_verified_payment_page_directly(url, expected, throws):
    captured = []
    status = {"value": "pending"}
    with playwright.sync_playwright() as pw:
        browser = getattr(pw, os.getenv("PWA_E2E_ENGINE", "chromium")).launch()
        context = browser.new_context(**pw.devices["iPhone 13"])
        page = context.new_page()
        context.route("**/*", _server(url, captured, status))
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(ORIGIN + "/iphone-pwa/course")
        # Model a browser that refuses the asynchronous popup, including the
        # case where window.open throws. The fallback must be a real link.
        page.evaluate("""throws => {
            window.paymentOpens = [];
            window.open = (...args) => {
                window.paymentOpens.push(args);
                if (throws) throw new Error("popup unavailable");
                return null;
            };
        }""", throws)
        page.evaluate("HSKPwaInlinePro.open({source:'v3_locked_lesson',lang:'uz'})")
        cta = page.get_by_role("button", name="Pro ⭐️ olish")
        cta.wait_for()
        assert "lava" not in page.locator("#hsk-inline-pro").inner_text().lower()
        cta.click()
        if expected:
            link = page.get_by_role("link", name="To‘lovga o‘tish")
            link.wait_for()
            assert page.evaluate("window.paymentOpens") == [[url, "_blank", "noopener"]]
            assert link.get_attribute("href") == url
            assert link.get_attribute("target") == "_blank"
            assert link.get_attribute("rel") == "noopener noreferrer"
            assert page.url == ORIGIN + "/iphone-pwa/course"
            # The fallback click actually opens a separate browser page; it
            # neither navigates the learner away nor creates another invoice.
            with context.expect_page() as external:
                link.click()
            provider = external.value
            provider.wait_for_url(url)
            assert "Provider checkout ready" in provider.locator("body").inner_text()
            provider.close()
            assert page.url == ORIGIN + "/iphone-pwa/course"
            assert link.is_visible()
            assert page.get_by_role("heading", name="Pro faollashtirildi").count() == 0
            status["value"] = "paid"
            page.bring_to_front()
            page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
            page.get_by_role("heading", name="Pro faollashtirildi").wait_for()
        else:
            page.locator("#hsk-inline-pro .hip-error").wait_for(state="visible")
            assert page.url == ORIGIN + "/iphone-pwa/course"
            assert page.get_by_role("link", name="To‘lovga o‘tish").count() == 0
            assert page.evaluate("window.paymentOpens") == []
        assert len([c for c in captured if c[0] == "start"]) == 1
        assert not errors, errors
        browser.close()


def test_provider_return_resumes_in_app_and_only_server_status_decides():
    captured = []
    status = {"value": "pending"}
    with playwright.sync_playwright() as pw:
        browser = getattr(pw, os.getenv("PWA_E2E_ENGINE", "chromium")).launch()
        context = browser.new_context(**pw.devices["iPhone 13"])
        page = context.new_page()
        context.route("**/*", _server("https://app.lava.top/pay/demo", captured, status))
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        # Successful provider return: the paywall resumes on its own, checks
        # the server and removes the return parameters from the address.
        page.goto(ORIGIN + "/iphone-pwa/course?lang=uz&pro_checkout=4242&pro_return=success")
        page.get_by_role("heading", name="To‘lov tekshirilmoqda…").wait_for()
        assert "pro_checkout" not in page.url and "pro_return" not in page.url
        assert page.url.endswith("/iphone-pwa/course?lang=uz")
        assert ("status", 4242) in captured
        # The redirect itself never shows success; the webhook-backed status does.
        assert page.get_by_role("heading", name="Pro faollashtirildi").count() == 0
        status["value"] = "paid"
        page.evaluate("document.dispatchEvent(new Event('visibilitychange'))")
        page.get_by_role("heading", name="Pro faollashtirildi").wait_for()
        page.get_by_role("button", name="O‘qishga qaytish").click()
        assert page.locator("#hsk-inline-pro").is_hidden()

        # Cancelled payment: back to the plans; X offers the real 20% first.
        page.goto(ORIGIN + "/iphone-pwa/course?lang=uz&pro_checkout=4243&pro_return=cancel")
        page.locator("#hsk-inline-pro button.hip-plan").first.wait_for()
        assert page.get_by_role("heading", name="Limit tugadi").is_visible()
        assert ("status", 4243) not in captured
        page.locator("#hsk-inline-pro .hip-close").click()
        page.get_by_role("button", name="Hozir olaman").wait_for()
        assert ("offer", "view") in captured
        # Malformed ids are ignored and stripped.
        page.goto(ORIGIN + "/iphone-pwa/course?lang=uz&pro_checkout=abc&pro_return=success")
        page.wait_for_timeout(300)
        assert page.locator("#hsk-inline-pro").count() == 0 or page.locator("#hsk-inline-pro").is_hidden()
        assert "pro_checkout" not in page.url
        assert not errors, errors
        browser.close()

def test_retry_after_server_confirmed_failure_polls_new_invoice():
    captured = []
    status = {"value": "failed"}
    with playwright.sync_playwright() as pw:
        browser = getattr(pw, os.getenv("PWA_E2E_ENGINE", "chromium")).launch()
        context = browser.new_context(**pw.devices["iPhone 13"])
        page = context.new_page()
        context.route("**/*", _server("https://app.lava.top/pay/demo", captured, status))
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(ORIGIN + "/iphone-pwa/course")
        page.evaluate("window.open = () => null")
        page.evaluate("HSKPwaInlinePro.open({source:'v3_locked_lesson',lang:'uz'})")
        cta = page.get_by_role("button", name="Pro ⭐️ olish")
        cta.click()
        page.locator("#hsk-inline-pro .hip-error").wait_for(state="visible")
        assert ("status", 4242) in captured
        assert page.get_by_role("link", name="To‘lovga o‘tish").count() == 0

        # A new checkout is intentional only after the server reports failure.
        # The previous polling lock must not suppress its status request.
        status["value"] = "paid"
        cta.click()
        page.get_by_role("heading", name="Pro faollashtirildi").wait_for()
        assert ("status", 4243) in captured
        assert len([c for c in captured if c[0] == "start"]) == 2
        assert not errors, errors
        browser.close()


@pytest.mark.parametrize("language", ["uz", "ru", "tj"])
def test_lava_cancellation_dialog_is_localized_keyboard_safe_and_single_flight(language):
    """The active subscription cancellation prompt stays safe on mobile PWA."""
    captured = []

    def serve(route):
        path = urlsplit(route.request.url).path
        if path == "/iphone-pwa/checkout":
            route.fulfill(status=200, content_type="text/html; charset=utf-8",
                          path=str(STATIC / "subscription.html"))
        elif path == "/api/v3/pwa-auth/session":
            route.fulfill(status=200, json={"ok": True, "csrf": "qa-csrf", "user_id": 1})
        elif path == "/api/v3/pwa/subscription/overview":
            route.fulfill(status=200, json={"ok": True, "language": language,
                "pending_payment": None, "offer": None, "discount": None,
                "payment_details": "", "prices": {}, "lava": {
                    "mode": "lava_only", "email": "buyer@example.com",
                    "plans": [{"plan_type": "1_month", "amount": "7.90", "currency": "USD"}],
                    "subscription": {"auto_renew": True, "pro_until": "2027-01-01T00:00:00+00:00"},
                }})
        elif path == "/api/v3/pwa/subscription/lava/cancel":
            assert route.request.headers["x-hsk-pwa-csrf"] == "qa-csrf"
            captured.append(route.request.post_data_json)
            route.fulfill(status=200, json={"ok": True})
        elif path.startswith("/api/"):
            route.fulfill(status=404, json={"error": "unknown"})
        else:
            file = STATIC / path.lstrip("/")
            if file.is_file():
                mime, _ = mimetypes.guess_type(file)
                route.fulfill(path=str(file), content_type=mime or "application/octet-stream")
            else:
                route.fulfill(status=404, body="")

    with playwright.sync_playwright() as pw:
        browser = getattr(pw, os.getenv("PWA_E2E_ENGINE", "chromium")).launch()
        context = browser.new_context(**pw.devices["iPhone 13"])
        page = context.new_page()
        context.route("**/*", serve)
        errors = []
        page.on("pageerror", lambda exc: errors.append(str(exc)))
        page.goto(ORIGIN + "/iphone-pwa/checkout?lang=" + language, wait_until="networkidle")
        opener = page.locator("#lavaCancelBtn")
        opener.wait_for(state="visible")
        backdrop = page.locator("#lavaCancelBackdrop")
        opener.click()
        dialog = page.locator("#lavaCancelDialog")
        assert dialog.get_attribute("aria-hidden") == "false"
        assert backdrop.get_attribute("aria-label") == page.evaluate("tr().close")
        assert page.evaluate("document.activeElement.id") == "lavaCancelBackBtn"
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") == "lavaCancelConfirmBtn"
        page.keyboard.press("Tab")
        assert page.evaluate("document.activeElement.id") == "lavaCancelBackBtn"
        page.keyboard.press("Shift+Tab")
        assert page.evaluate("document.activeElement.id") == "lavaCancelConfirmBtn"
        page.keyboard.press("Shift+Tab")
        assert page.evaluate("document.activeElement.id") == "lavaCancelBackBtn"
        page.keyboard.press("Escape")
        assert dialog.get_attribute("aria-hidden") == "true"
        assert page.evaluate("document.activeElement.id") == "lavaCancelBtn"
        assert captured == []

        opener.evaluate("button => { button.click(); button.click(); }")
        assert dialog.get_attribute("aria-hidden") == "false"
        with page.expect_response("**/api/v3/pwa/subscription/lava/cancel") as response:
            page.locator("#lavaCancelConfirmBtn").click()
        assert response.value.ok
        assert captured == [{}]
        assert not errors, errors
        context.close()
        browser.close()



SUPPORT_URL = "https://t.me/hsk_support_qa"
CATALOG_ROOT = STATIC.parents[1] / "localization/ui"


def recurring_copy(language):
    return json.loads((CATALOG_ROOT / language / "miniapp.json").read_text())["messages"]


def active_overview(language, count, *, include_count=True):
    """Owner-visible state after the provider activated both linked contracts."""
    data = {"ok": True, "language": language, "mode": "subscription", "support_url": SUPPORT_URL,
            "pending_payment": None, "offer": None, "discount": None, "access": {"is_paid": True},
            "payment_details": "", "prices": {}, "lava": {
                "mode": "lava_only", "email": "buyer@example.com", "plans": [],
                "blocked_reason": "subscription_active",
                "subscription": {"auto_renew": True, "status": "active", "pro_until": "2027-02-01T00:00:00+00:00"},
            }}
    if include_count:
        data["lava"]["subscription"]["active_count"] = count
    return data


class RecurringPage:
    def __init__(self, host, language):
        self.host, self.language = host, language
        self.count = 1
        self.include_count = False  # ordinary legacy single contract: no new field
        self.cancels, self.overviews, self.held, self.writes = [], [], [], []
        self.race = False
        self.race_remaining = 2
        self.race_code = "multiple_active_subscriptions"
        self.recovery_needs_review = False
        self.hold_recheck = False
        self.prefix = "/api/v3/pwa/subscription" if host == "pwa" else "/api/subscription-miniapp"
        self.url = ORIGIN + ("/iphone-pwa/checkout" if host == "pwa" else "/subscription.html") + "?lang=" + language

    def serve(self, route):
        path = urlsplit(route.request.url).path
        if path in ("/iphone-pwa/checkout", "/subscription.html"):
            return route.fulfill(content_type="text/html", path=str(STATIC / "subscription.html"))
        if path == "/assets/telegram-web-app.js":
            return route.fulfill(content_type="application/javascript", body=TELEGRAM_SDK)
        if path == "/api/v3/pwa-auth/session":
            return route.fulfill(json={"ok": True, "csrf": "qa-csrf", "user_id": 1})
        if path.startswith(self.prefix):
            if self.host == "pwa":
                assert route.request.headers["x-hsk-pwa-csrf"] == "qa-csrf"
            else:
                assert route.request.headers["x-telegram-init-data"] == "query_id=layer-parent"
            if path.endswith("/overview"):
                self.overviews.append(route.request.post_data_json)
                if self.hold_recheck:
                    self.held.append(route)
                    return
                data=active_overview(self.language,self.count,include_count=self.include_count)
                if self.recovery_needs_review:
                    data["lava"]["subscription"].update(recovery_needs_review=True,recovery_pending_count=1)
                return route.fulfill(json=data)
            if path.endswith("/lava/cancel"):
                self.cancels.append(route.request.post_data_json)
                if self.race:
                    self.count, self.include_count = self.race_remaining, True
                    self.recovery_needs_review = self.race_code == "checkout_needs_review"
                    return route.fulfill(status=409, json={"ok": False, "error": self.race_code,
                                                               "status": "active", "remaining_active_subscriptions": self.count})
                return route.fulfill(json={"ok": True, "status": "cancelled"})
            if path.endswith(("/lava/start", "/quote", "/submit")):
                self.writes.append(path)
            return route.fulfill(json={"ok": True})
        if path.startswith("/api/"):
            return route.fulfill(json={"ok": True})
        file = STATIC / path.lstrip("/")
        return route.fulfill(path=str(file), content_type=mimetypes.guess_type(file)[0] or "application/octet-stream") if file.is_file() else route.fulfill(status=404, body="")

    def open(self, browser):
        context = browser.new_context(viewport={"width": 390, "height": 844}, is_mobile=True, reduced_motion="reduce")
        page = context.new_page()
        page.set_default_timeout(12000)
        page.add_init_script("window.open=function(url){window.__supportOpened=url;}")
        page.route("**/*", self.serve)
        page.goto(self.url, wait_until="networkidle")
        page.locator("#lavaManage").wait_for(state="visible")
        return page

    def assert_support(self, page):
        page.locator("#lavaManageSupportBtn").click()
        if self.host == "pwa":
            assert page.evaluate("window.__supportOpened") == SUPPORT_URL
        else:
            assert ["openTelegramLink", SUPPORT_URL] in page.evaluate("window.__tgCalls")


@pytest.mark.parametrize("host", ["pwa", "telegram"])
@pytest.mark.parametrize("language", ["uz", "ru", "tj"])
def test_reopened_checkout_shows_both_recurring_subscriptions_and_support(browser, host, language):
    fixture = RecurringPage(host, language)
    page = fixture.open(browser)
    assert page.locator("#lavaCancelBtn").is_visible()
    # The other linked checkout succeeded while this view was closed. Reopen
    # on the same account: only the newly verified count should be shown.
    fixture.count, fixture.include_count = 2, True
    page.reload(wait_until="networkidle")
    copy = recurring_copy(language)
    manage = page.locator("#lavaManage")
    assert manage.locator("#lavaManageTitle").inner_text() == copy["ui.subscription.lava.multipleTitle"]
    assert manage.locator("#lavaManageText").inner_text() == copy["ui.subscription.lava.multipleText"].replace("{count}", "2")
    assert not page.locator("#lavaCancelBtn").is_visible()
    assert not page.locator(".screen.active,#bottom:visible").count()
    # Hidden management cannot still call cancel, even through an earlier handler.
    page.evaluate("cancelLavaRenewal()")
    fixture.assert_support(page)
    assert fixture.cancels == [] and fixture.writes == []
    assert len(fixture.overviews) == 2


@pytest.mark.parametrize("host", ["pwa", "telegram"])
@pytest.mark.parametrize("failed_recheck", [False, True])
def test_cancel_race_refreshes_real_state_without_success_or_second_cancel(browser, host, failed_recheck):
    fixture = RecurringPage(host, "ru")
    page = fixture.open(browser)
    fixture.race = True
    fixture.hold_recheck = True
    page.locator("#lavaCancelBtn").click()
    if host == "pwa":
        page.locator("#lavaCancelConfirmBtn").click()
    page.wait_for_function("state.lavaCancelAmbiguous && state.overviewLoading")
    assert not page.locator("#lavaCancelBtn").is_visible()
    assert page.locator("#lavaManageTitle").inner_text() == recurring_copy("ru")["ui.subscription.lava.renewalUnknownTitle"]
    assert recurring_copy("ru")["ui.subscription.lava.cancelDone"] not in page.locator("#toast").inner_text()
    for _ in range(100):
        if fixture.held:
            break
        page.wait_for_timeout(20)
    assert len(fixture.held) == 1
    fixture.hold_recheck = False
    held = fixture.held.pop()
    if failed_recheck:
        held.fulfill(status=503, json={"ok": False})
        page.locator("#lavaManageRetryBtn").wait_for(state="visible")
        assert not page.locator("#lavaCancelBtn").is_visible()
        page.locator("#lavaManageRetryBtn").click()
    else:
        held.fulfill(json=active_overview("ru", 2))
    page.wait_for_function("!state.overviewLoading && lavaActiveCount()===2")
    assert page.locator("#lavaManageTitle").inner_text() == recurring_copy("ru")["ui.subscription.lava.multipleTitle"]
    assert not page.locator("#lavaCancelBtn").is_visible()
    page.evaluate("cancelLavaRenewal()")
    fixture.assert_support(page)
    assert fixture.cancels == [{}] and fixture.writes == []
    assert len(fixture.overviews) == (3 if failed_recheck else 2)


@pytest.mark.parametrize("host", ["pwa", "telegram"])
def test_cancel_race_partial_cancel_still_shows_verified_active_single_contract(browser, host):
    fixture=RecurringPage(host,"ru")
    page=fixture.open(browser)
    fixture.race=True
    fixture.race_remaining=1
    page.locator("#lavaCancelBtn").click()
    if host=="pwa":
        page.locator("#lavaCancelConfirmBtn").click()
    page.wait_for_function("!state.overviewLoading && lavaActiveCount()===1 && !state.lavaCancelAmbiguous")
    assert page.locator("#lavaCancelBtn").is_visible()
    assert recurring_copy("ru")["ui.subscription.lava.cancelDone"] not in page.locator("#toast").inner_text()
    assert fixture.cancels==[{}] and len(fixture.overviews)==2 and fixture.writes==[]


@pytest.mark.parametrize("host", ["pwa", "telegram"])
def test_provider_completed_needs_review_race_keeps_cancel_locked_until_verified(browser, host):
    fixture=RecurringPage(host,"ru")
    page=fixture.open(browser)
    fixture.race=True
    fixture.race_code="checkout_needs_review"
    fixture.race_remaining=1
    page.locator("#lavaCancelBtn").click()
    if host=="pwa":
        page.locator("#lavaCancelConfirmBtn").click()
    page.wait_for_function("!state.overviewLoading && lavaRecoveryNeedsReview()")
    copy=recurring_copy("ru")
    assert page.locator("#lavaManageTitle").inner_text()==copy["ui.subscription.lava.renewalUnknownTitle"]
    assert copy["ui.subscription.lava.cancelDone"] not in page.locator("#toast").inner_text()
    assert not page.locator("#lavaCancelBtn").is_visible()
    page.evaluate("cancelLavaRenewal()")
    fixture.assert_support(page)
    # Server resolution is required before the sole active contract can be
    # explicitly cancelled again. A refresh is read-only.
    fixture.recovery_needs_review=False
    page.locator("#lavaManageRetryBtn").click()
    page.wait_for_function("!state.overviewLoading && !lavaRecoveryNeedsReview()")
    assert page.locator("#lavaCancelBtn").is_visible()
    assert fixture.cancels==[{}] and fixture.writes==[] and len(fixture.overviews)==3


@pytest.mark.parametrize("host", ["pwa", "telegram"])
@pytest.mark.parametrize("needs_review", [False, True])
def test_inline_paid_status_reports_all_active_renewals_and_support(browser, host, needs_review):
    language="ru"
    data=active_overview(language, 1 if needs_review else 2)
    if needs_review:
        data["lava"]["subscription"].update(recovery_needs_review=True,recovery_pending_count=1)
    if host == "pwa":
        fixture=ProPage(language)
        fixture.answer=data
        page=fixture.open(browser)
        page.evaluate("window.open=function(url){window.__supportOpened=url;}")
    else:
        fixture=TelegramLayer(language)
        page=fixture.open(browser)
        page.route("**/api/subscription-miniapp/overview",lambda route: route.fulfill(json=data))
    page.evaluate("App.openPaywall('lockedLesson')")
    root=page.locator("#hsk-inline-pro[data-screen=status]")
    root.wait_for()
    copy=recurring_copy(language)
    title=copy["ui.subscription.lava.renewalUnknownTitle" if needs_review else "ui.subscription.lava.multipleTitle"]
    summary=copy["ui.subscription.lava.renewalUnknownText" if needs_review else "ui.subscription.lava.multipleText"].replace("{count}","2")
    assert root.locator(".hip-title").inner_text()==title
    assert summary in root.inner_text()
    assert not root.locator("button.hip-plan").count()
    root.locator(".hip-actions .hip-primary").click()
    support=page.locator("#hsk-inline-pro[data-screen=support]")
    support.wait_for()
    support.locator(".hip-actions .hip-primary").click()
    if host=="pwa":
        assert page.evaluate("window.__supportOpened")==SUPPORT_URL
    else:
        assert ["openTelegramLink",SUPPORT_URL] in page.evaluate("window.__tgCalls")
