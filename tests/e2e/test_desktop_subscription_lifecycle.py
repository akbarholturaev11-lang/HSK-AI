"""Actual Desktop controller and bridge against controllable native responses.

No network, account, or payment provider is touched. Explicit release of each
native invocation reproduces race order rather than relying on sleep timings.
"""
import pytest

from tests.e2e.test_desktop_ui_preview import browser_page, desktop_ui_url


@pytest.fixture()
def checkout(desktop_ui_url, browser_page):
    page, errors = browser_page
    page.route(desktop_ui_url + "/subscription-test", lambda r: r.fulfill(
        content_type="text/html", body="<html><body><main id='checkout'></main></body></html>"
    ))
    page.goto(desktop_ui_url + "/subscription-test")
    page.evaluate("""async () => {
      const {desktopBridge} = await import('/js/bridge.js');
      const {DesktopSubscriptionController} = await import('/js/subscription.js');
      window.calls = [];
      window.accessChanges = [];
      window.expirations = [];
      window.toasts = [];
      const overview = (mode, options={}) => ({
        ok:true, source:'desktop_subscription', mode,
        access:{state:options.paid?'paid':'free',is_paid:!!options.paid},
        prices:options.paid||options.pending?{}:mode==='hsk30_unlock'?
          {visa:{hsk30_unlock:{final_amount:10,currency:'TJS'}}}:
          {visa:{'1_month':{final_amount:49,currency:'TJS'},'3_months':{final_amount:95,currency:'TJS'}},
           alipay:{'1_month':{final_amount:66,currency:'CNY'}}},
        attempt_id:options.paid||options.pending?null:'desktop-fixture-attempt-1234',
        checkout_allowed:!options.paid&&!options.pending,
        pending_payment:options.pending?{plan_type:'1_month',amount:49,currency:'TJS'}:null
      });
      window.__TAURI__ = {core:{invoke:(command,args)=>new Promise((resolve,reject)=>{
        calls.push({command,args,resolve,reject});
      })}};
      window.finish = (index,options={})=>{
        let call=calls[index], a=call.args;
        if(options.error){call.reject(options.error);return;}
        let mode=a.plan==='hsk30_unlock'?'hsk30_unlock':'subscription';
        let result=call.command.endsWith('overview')?overview(a.mode,options):
          call.command.endsWith('quote')?{
            ok:true, source:'desktop_subscription', mode,
            quote:{plan_type:a.plan,payment_method:a.method,card_country:a.country,
                   payment_details:'quote '+a.plan+' '+a.method+' '+a.country,pay_amount:'49',pay_currency:'TJS'}
          }:{ok:true,source:'desktop_subscription',mode,status:'pending'};
        call.resolve(result);
      };
      window.c = new DesktopSubscriptionController({
        host:document.querySelector('#checkout'),bridge:desktopBridge,t:k=>k,language:'uz',
        onAccessChanged:a=>accessChanges.push(a),
        onSessionExpired:e=>{expirations.push(e.code);return !!e.code},
        onToast:t=>toasts.push(t)
      });
      // The real owner session is created by enterWorkspace, not by the name.
      c.setUser({name:'same',is_paid:false},{newSession:true});
      window.openMode=(mode)=>{void c.open({mode})};
    }""")
    yield page
    assert errors == []


def wait_calls(page, count):
    page.wait_for_function("(count)=>calls.length===count", arg=count)


def paid_result(page, index=None):
    page.evaluate("(i)=>finish(i,{paid:true})", index)


def test_mode_and_session_fence_with_same_display_name(checkout):
    page = checkout
    page.evaluate("openMode('subscription')")
    wait_calls(page, 1)
    page.evaluate("openMode('hsk30_unlock')")
    wait_calls(page, 2)
    page.evaluate("finish(1)")
    page.locator('[data-plan="hsk30_unlock"]').wait_for()
    # Late free subscription data must not replace the new HSK 3.0 plan.
    page.evaluate("finish(0)")
    assert page.evaluate("c.overview.mode") == "hsk30_unlock"
    page.evaluate("void c.refresh()")
    wait_calls(page, 3)
    page.evaluate("""() => {
      c.setUser(null,{newSession:true});
      c.setUser({name:'same',is_paid:false},{newSession:true});
      openMode('subscription');
    }""")
    wait_calls(page, 4)
    page.evaluate("finish(2,{error:'desktop_session_invalid'})")
    assert page.evaluate("expirations.length") == 0
    page.evaluate("finish(3)")
    page.locator('[data-plan="1_month"]').wait_for()
    assert page.evaluate("c.overview.mode") == "subscription"
    page.evaluate("void c.refresh()")
    wait_calls(page, 5)
    page.evaluate("c.setUser(null,{newSession:true});finish(4,{paid:true})")
    assert page.evaluate("c.overview") is None
    assert page.evaluate("accessChanges.length") == 0


def test_selection_fences_quotes_files_and_submission(checkout):
    page = checkout
    page.evaluate("openMode('subscription')")
    wait_calls(page, 1)
    page.evaluate("finish(0)")
    page.locator('[data-plan="1_month"]').wait_for()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 2)
    page.locator('[data-plan="3_months"]').click()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 3)
    page.evaluate("finish(1)")
    assert page.evaluate("c.quote") is None
    page.locator('[data-method="alipay"]').click()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 4)
    page.evaluate("finish(2)")
    assert page.evaluate("c.quote") is None
    page.locator('[data-method="visa"]').click()
    page.locator('.payment-country').filter(has_text="country_ru").click()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 5)
    page.evaluate("finish(3)")
    assert page.evaluate("c.quote") is None
    page.locator('.payment-country').filter(has_text="country_uz").click()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 6)
    page.evaluate("finish(4)")
    assert page.evaluate("c.quote") is None
    page.evaluate("finish(5)")
    page.get_by_text("quote 1_month visa uz").wait_for()
    # Real FileReader plus actual bridge validation, no external payment.
    page.locator('#payment-screenshot').set_input_files({
        "name":"receipt.png","mimeType":"image/png","buffer":b"test"
    })
    page.wait_for_function("!document.querySelector('#payment-submit').disabled")
    page.locator('#payment-submit').click()
    wait_calls(page, 7)
    assert page.evaluate("calls[6].args") == {
        'plan':'1_month','method':'visa','country':'uz','screenshotDataUrl':'data:image/png;base64,dGVzdA==',
        'attemptId':'desktop-fixture-attempt-1234',
    }
    assert page.locator('[data-plan="3_months"]').is_disabled()
    page.evaluate("void c.submit();openMode('hsk30_unlock')")
    assert page.evaluate("calls.length") == 7
    page.evaluate("finish(6)")
    wait_calls(page, 8)
    assert page.evaluate("calls[7].args.mode") == "hsk30_unlock"
    page.evaluate("finish(7,{pending:true})")
    page.get_by_text("paymentPendingTitle").wait_for()
    assert page.locator('#payment-submit').count() == 0
    assert page.evaluate("calls.filter(c=>c.command.endsWith('submit')).length") == 1
    assert page.evaluate("toasts") == ["paymentSent"]


def test_paid_refresh_and_rerender_never_open_extra_attempts(checkout):
    page = checkout
    page.evaluate("""() => {
      c.setUser({name:'same',is_paid:true,access_state:'PRO_ACTIVE'},{newSession:true});
      openMode('subscription');openMode('subscription');
    }""")
    wait_calls(page, 1)
    paid_result(page, 0)
    page.get_by_text("subscriptionActiveTitle").wait_for()
    assert page.evaluate("accessChanges.length") == 0
    page.evaluate("c.setLanguage('ru');openMode('subscription');openMode('subscription')")
    assert page.evaluate("calls.length") == 1
    page.get_by_role("button",name="subscriptionRefresh").click()
    wait_calls(page, 2)
    paid_result(page, 1)
    assert page.evaluate("calls.length") == 2
    assert page.evaluate("accessChanges.length") == 0
    page.evaluate("c.deactivate();c.host=document.querySelector('#checkout');openMode('subscription')")
    wait_calls(page, 3)
    paid_result(page, 2)
    page.get_by_text("subscriptionActiveTitle").wait_for()
    assert page.evaluate("calls.length") == 3


def test_late_receipt_file_and_submit_do_not_cross_session(checkout):
    page = checkout
    page.evaluate("openMode('subscription')")
    wait_calls(page, 1)
    page.evaluate("finish(0)")
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 2)
    page.evaluate("finish(1)")
    page.locator('#payment-screenshot').wait_for(state="attached")
    # Hold a real selection's FileReader callback until the selected quote is
    # replaced; a receipt from that old quote must not become actionable.
    page.evaluate("""() => {
      const Original=window.FileReader;
      window.FileReader=class extends Original {
        readAsDataURL(file){
          window.finishFile=()=>super.readAsDataURL(file);
        }
      };
    }""")
    page.locator('#payment-screenshot').set_input_files({
        "name":"old.png","mimeType":"image/png","buffer":b"old"
    })
    page.locator('[data-plan="3_months"]').click()
    page.locator('.subscription-quote-button').click()
    wait_calls(page, 3)
    page.evaluate("finish(2);finishFile()")
    page.locator('#payment-screenshot').wait_for(state="attached")
    page.wait_for_function("document.querySelector('#payment-submit').disabled")
    page.locator('#payment-screenshot').set_input_files({
        "name":"new.png","mimeType":"image/png","buffer":b"new"
    })
    page.evaluate("finishFile()")
    page.wait_for_function("!document.querySelector('#payment-submit').disabled")
    page.locator('#payment-submit').click()
    wait_calls(page, 4)
    page.evaluate("""() => {
      c.setUser(null,{newSession:true});
      c.setUser({name:'same',is_paid:false},{newSession:true});
      openMode('subscription');
    }""")
    wait_calls(page, 5)
    page.evaluate("finish(3)")
    assert page.evaluate("toasts.length") == 0
    assert page.evaluate("calls.length") == 5
    page.evaluate("finish(4)")
    page.locator('[data-plan="1_month"]').wait_for()
    assert page.locator('#payment-submit').count() == 0


def test_failed_overview_stays_local_until_explicit_retry(checkout):
    page = checkout
    page.evaluate("c.onSessionExpired=()=>false;openMode('subscription')")
    wait_calls(page, 1)
    page.evaluate("finish(0,{error:'desktop_subscription_unavailable'})")
    page.get_by_text("subscriptionUnavailableTitle").wait_for()
    page.evaluate("openMode('subscription');c.setLanguage('ru');openMode('subscription')")
    assert page.evaluate("calls.length") == 1
    page.get_by_role("button",name="retry").click()
    wait_calls(page, 2)
    page.evaluate("finish(1)")
    page.locator('[data-plan="1_month"]').wait_for()
