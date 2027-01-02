"""Owner decision (2026-11-30): Profile fetches the checkout's prices quietly.

Chromium or WebKit (PWA_E2E_ENGINE), with the production-like course document
and the checkout page built the way app/api/pwa_auth.py builds it. When Profile
opens for a learner without Pro, the course asks for the checkout overview
with `inline_preview` (the server records no visit for it). The embedded
checkout then shows those plans at once, instead of waiting under the cover
for its own answer, and keeps its pay button off until that answer arrives.
Its own request has no `inline_preview`, so the visit is recorded as before.
"""
import pytest

from tests.e2e.test_pwa_checkout_cover import COVER, CoverPage, open_checkout, wait_revealed
from tests.e2e.test_pwa_installed_trial import browser  # noqa: F401
from tests.e2e.test_subscription_plan_layout import overview as plans_overview

FRAME = "#pwa-checkout-layer iframe"
PAY_ON = f"""() => {{ const d = document.querySelector('{FRAME}')?.contentDocument;
  const b = d && d.getElementById('nextBtn'); return !!b && !b.disabled; }}"""
PLANS = f"""() => {{ const d = document.querySelector('{FRAME}').contentDocument;
  return [...d.querySelectorAll('[data-screen].active .plan')].filter(el => el.getBoundingClientRect().width).length; }}"""


def quiet(fixture):
    return [p for p in fixture.payloads if p.get("inline_preview") is True]


def checkout_requests(fixture):
    return [p for p in fixture.payloads if not p.get("inline_preview")]


def open_profile(page):
    page.locator('#nav [data-s="profile"]').click()
    page.locator("#s-profile.on .phero").wait_for()


def profile_fixture(language="ru"):
    fixture = CoverPage(language)
    fixture.answer = plans_overview(language, 3)
    return fixture


def wait_quiet(page, fixture, count=1):
    for _ in range(150):
        if len(quiet(fixture)) >= count:
            return
        page.wait_for_timeout(20)
    raise AssertionError(f"no quiet overview request: {fixture.payloads}")


@pytest.mark.parametrize("language,width", [("uz", 320), ("ru", 390), ("tj", 430)])
def test_profile_fetches_the_prices_and_the_checkout_opens_on_them(browser, language, width):
    fixture = profile_fixture(language)
    page = fixture.open(browser, width)
    errors = []
    page.on("pageerror", lambda error: errors.append(str(error)))
    open_profile(page)
    wait_quiet(page, fixture)
    assert quiet(fixture)[0]["source"] == "profile_subscription"
    assert quiet(fixture)[0]["mode"] == "subscription"
    # The checkout's own answer waits; its plans show from the kept prices.
    fixture.hold = True
    open_checkout(page, language)
    wait_revealed(page)
    assert page.evaluate(PLANS) == 3
    assert page.evaluate(PAY_ON) is False, "no payment from kept prices"
    assert len(fixture.held) == 1
    own = checkout_requests(fixture)
    assert len(own) == 1 and own[0]["source"] == "profile_subscription"
    fixture.release(page=page)
    page.wait_for_function(PAY_ON)
    assert page.evaluate(PLANS) == 3
    assert not errors


def test_a_failed_own_answer_is_a_failed_load_not_the_kept_prices(browser):
    fixture = profile_fixture("ru")
    page = fixture.open(browser, 390)
    open_profile(page)
    wait_quiet(page, fixture)
    fixture.hold = True
    open_checkout(page, "ru")
    wait_revealed(page)
    assert page.evaluate(PLANS) == 3
    fixture.release({"ok": False}, status=500, page=page)
    status = page.frame_locator(FRAME).locator("#status")
    page.wait_for_function(f"""() => document.querySelector('{FRAME}').contentDocument
      .getElementById('status').classList.contains('show')""")
    assert status.text_content().strip()
    assert page.evaluate(PAY_ON) is False


def test_profile_asks_once_in_two_minutes_and_never_for_pro(browser):
    fixture = profile_fixture("ru")
    page = fixture.open(browser, 390)
    open_profile(page)
    wait_quiet(page, fixture)
    page.locator('#nav [data-s="course"]').click()
    open_profile(page)
    page.wait_for_timeout(1300)
    assert len(quiet(fixture)) == 1

    pro = profile_fixture("ru")
    pro.data["user"].update(plan="pro", state="PRO_ACTIVE", is_paid=True)
    page = pro.open(browser, 390)
    open_profile(page)
    page.wait_for_timeout(1300)
    assert quiet(pro) == []


def test_without_kept_prices_the_cover_waits_for_the_checkout_answer(browser):
    # Another source than Profile's: nothing kept, the cover stays as before.
    fixture = profile_fixture("ru")
    page = fixture.open(browser, 390)
    fixture.hold = True
    page.evaluate("App.openPwaCheckout(new URLSearchParams({lang: 'ru', source: 'v3_paywall', mode: 'subscription'}))")
    page.wait_for_function(f"document.querySelector('{FRAME}')?.contentDocument?.readyState === 'complete'")
    page.wait_for_timeout(300)
    assert page.locator(COVER).count() == 1
    fixture.release(page=page)
    wait_revealed(page)
    page.wait_for_function(PAY_ON)


def wait_overviews(page,fixture,count):
    for _ in range(200):
        if len(fixture.held)>=count:return
        page.wait_for_timeout(20)
    raise AssertionError(f"expected {count} reads; got {fixture.payloads}")


def test_pending_profile_prices_show_without_enabling_pay_or_losing_current_country(browser):
    fixture=profile_fixture("ru")
    page=fixture.open(browser)
    fixture.hold=True
    # Profile's overview includes the whole server regional table. The matching
    # child applies the verified owner's current choice rather than a preview's default.
    page.evaluate("owner=>localStorage.setItem('hsk_sub_region_v1:pwa:'+owner,'other')",fixture.owner_id)
    open_profile(page)
    wait_quiet(page,fixture)
    open_checkout(page,"ru")
    wait_overviews(page,fixture,2)
    fixture.release(page=page)
    wait_revealed(page)
    child=page.locator(FRAME).element_handle().content_frame()
    assert child.evaluate("state.region")=="other"
    assert page.evaluate(PLANS)==3 and page.evaluate(PAY_ON) is False
    fresh=plans_overview("ru",1)
    fixture.release(fresh,page=page)
    page.wait_for_function(PAY_ON)
    assert page.evaluate(PLANS)==1
    assert len(quiet(fixture))==1 and len(checkout_requests(fixture))==1


def test_profile_preview_from_another_account_is_never_displayed(browser):
    fixture=profile_fixture("ru")
    page=fixture.open(browser)
    fixture.hold=True
    open_profile(page)
    wait_quiet(page,fixture)
    fixture.child_owner=fixture.owner_id+1
    open_checkout(page,"ru")
    wait_overviews(page,fixture,2)
    fixture.release(page=page)
    page.wait_for_timeout(150)
    assert page.locator(COVER).is_visible() and not page.evaluate(PLANS)
    fixture.release(plans_overview("ru",1),page=page)
    wait_revealed(page)
    page.wait_for_function(PAY_ON)
    assert page.evaluate(PLANS)==1


def test_quick_profile_tap_does_not_launch_an_unneeded_preview_behind_checkout(browser):
    fixture=profile_fixture("ru")
    page=fixture.open(browser)
    fixture.hold=True
    # Same event task; the scheduled background timer has not fired yet.
    page.evaluate("""()=>{App.show('profile');App.openPwaCheckout(new URLSearchParams(
      {source:'profile_subscription',lang:'ru',mode:'subscription'}))}""")
    wait_overviews(page,fixture,1)
    page.wait_for_timeout(1000)
    assert len(checkout_requests(fixture))==1 and quiet(fixture)==[]
    fixture.release(page=page)
    page.wait_for_function(PAY_ON)


def test_late_quiet_result_cannot_replace_the_current_real_price(browser):
    fixture=profile_fixture("ru")
    page=fixture.open(browser)
    fixture.hold=True
    open_profile(page)
    wait_quiet(page,fixture)
    open_checkout(page,"ru")
    wait_overviews(page,fixture,2)
    real=fixture.held.pop(1)
    real.fulfill(json=plans_overview("ru",1))
    wait_revealed(page)
    page.wait_for_function(PAY_ON)
    assert page.evaluate(PLANS)==1
    fixture.release(plans_overview("ru",3),page=page)
    page.wait_for_timeout(150)
    assert page.evaluate(PLANS)==1 and page.evaluate(PAY_ON) is True


@pytest.mark.parametrize("empty_region", [False, True], ids=["empty-prices","preferred-region-unavailable"])
def test_incomplete_profile_preview_keeps_cover_until_real_regional_prices(browser,empty_region):
    fixture=profile_fixture("ru")
    page=fixture.open(browser)
    fixture.hold=True
    page.evaluate("owner=>localStorage.setItem('hsk_sub_region_v1:pwa:'+owner,'other')",fixture.owner_id)
    open_profile(page);wait_quiet(page,fixture)
    open_checkout(page,"ru");wait_overviews(page,fixture,2)
    partial=plans_overview("ru",1)
    if empty_region:
        partial["lava"]={"mode":"manual_only","plans":[]}
        partial["card_prices"]={}
    else:
        partial.update(prices={},card_prices={},lava={"mode":"manual_only","plans":[]})
    fixture.release(partial,page=page)
    page.wait_for_timeout(180)
    assert page.locator(COVER).is_visible() and not page.evaluate(PLANS)
    fixture.release(plans_overview("ru",2),page=page)
    wait_revealed(page);page.wait_for_function(PAY_ON)
    assert page.locator(FRAME).element_handle().content_frame().evaluate("state.region")=="other"
    assert page.evaluate(PLANS)==2
