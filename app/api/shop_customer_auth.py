"""Isolated P3 Shop customer OAuth router.

Mounted independently in app/main.py so learner PWA routes and analytics remain untouched.
"""

from __future__ import annotations

import base64
import hashlib
import json
from urllib.parse import parse_qs, urlsplit

from fastapi import APIRouter, Request
from fastapi.responses import JSONResponse, RedirectResponse
from fastapi.routing import APIRoute
from starlette.routing import Match

from app.services.pwa_auth_service import PWA_SESSION_COOKIE, PwaAuthError, PwaAuthService

_NO_STORE = {"Cache-Control": "no-store", "Pragma": "no-cache"}


_SHARED_OAUTH_ROUTES = frozenset({("/oauth/authorize", "GET"), ("/oauth/token", "POST")})


def _shop_oauth_intent(scope, settings_obj):
    """Classify shared endpoints without bypassing either handler's validation."""
    client = getattr(settings_obj, "SHOP_CUSTOMER_CLIENT_ID", "")
    if scope["method"] == "GET":
        raw = scope.get("query_string", b"")
        if len(raw) > 4096:
            return False
        try:
            values = parse_qs(raw.decode("ascii"), keep_blank_values=True, max_num_fields=64)
        except (UnicodeError, ValueError):
            return False
        # A malformed attempt declaring Shop intent must reach its validator,
        # including duplicate parameters (which the validator rejects).
        return ("shop_customer_signin" in values.get("purpose", [])
                or bool(client and client in values.get("client_id", [])))
    # Admin MCP strictly requires no Authorization header. Shop requires
    # one exact confidential client Basic header. Never inspect the body,
    # decode a second header, or log credential data.
    headers = [value for name, value in scope.get("headers", []) if name.lower() == b"authorization"]
    if len(headers) != 1 or len(headers[0]) > 2048 or not headers[0].startswith(b"Basic "):
        return False
    try:
        username, _ = base64.b64decode(headers[0][6:], validate=True).decode("ascii").split(":", 1)
    except (ValueError, UnicodeError):
        return False
    return bool(client and username == client)


def create_shop_customer_router(*, session_factory, settings_obj, shared_dispatch: bool | None = None) -> APIRouter:
    """Parent customer issuer; independent from all learner/admin/P7 routes."""
    from app.services.shop_customer_auth_service import ShopCustomerIssuer, SHOP_ACCOUNT_COOKIE, SHOP_LOGIN_COOKIE, SHOP_ACCOUNT_TTL
    from app.services.shared_principal_service import PrincipalError
    from app.services.oidc_verifier import OidcVerificationError
    class ShopOAuthIntentRoute(APIRoute):
        def matches(self, scope):
            match, child_scope = super().matches(scope)
            if match == Match.FULL and not _shop_oauth_intent(scope, settings_obj):
                return Match.NONE, {}
            return match, child_scope

    router = APIRouter(tags=["shop-customer-auth"],
                       route_class=ShopOAuthIntentRoute if shared_dispatch is True else APIRoute)

    def error(exc):
        return JSONResponse({"error": getattr(exc,"code","invalid_grant")},
            status_code=getattr(exc,"status_code",401),headers=_NO_STORE)

    def query(request):
        if len(request.url.query)>4096 or any(len(request.query_params.getlist(k)) != 1 for k in request.query_params):
            raise PwaAuthError("invalid_request",status_code=400)
        return dict(request.query_params)

    def cookie(response, name, value, age):
        response.set_cookie(name,value,max_age=age,path="/",secure=True,httponly=True,samesite="lax")

    @router.get("/.well-known/jwks.json")
    async def shop_jwks():
        try:
            async with session_factory() as db:
                return JSONResponse(ShopCustomerIssuer(db,settings_obj).jwks(),headers=_NO_STORE)
        except PwaAuthError as exc:
            return error(exc)

    @router.get("/oauth/authorize")
    async def shop_authorize(request: Request):
        try:
            async with session_factory() as db:
                svc = ShopCustomerIssuer(db,settings_obj)
                values = svc.validate_authorization(query(request))
                account_cookie = request.cookies.get(SHOP_ACCOUNT_COOKIE)
                new_cookie = None
                if not account_cookie and request.cookies.get(PWA_SESSION_COOKIE):
                    user,_ = await PwaAuthService(db,settings_obj).actor(request.cookies[PWA_SESSION_COOKIE])
                    principal = await svc.principals.for_learner(user.id)
                    account_cookie = new_cookie = await svc.mint_account_session(principal.id,method="existing_session")
                if account_cookie:
                    principal, current = await svc.account_actor(account_cookie)
                    # Explicitly choosing another method must verify that
                    # method against the same owner; prompt=none is the
                    # continuity path and never requests a new provider.
                    hint = values.get("method_hint")
                    if values.get("prompt") != "none" and hint and hint != current.method:
                        start = svc.start_telegram if hint == "telegram" else svc.start_google
                        destination, browser = await start(values, expected_principal_id=principal.id)
                        response = RedirectResponse(destination,status_code=303,headers=_NO_STORE)
                        cookie(response,SHOP_LOGIN_COOKIE,browser,300)
                    else:
                        destination = await svc.authorize(values,account_cookie)
                        response = RedirectResponse(destination,status_code=303,headers=_NO_STORE)
                    if new_cookie:
                        cookie(response,SHOP_ACCOUNT_COOKIE,new_cookie,SHOP_ACCOUNT_TTL)
                elif values.get("prompt") == "none":
                    raise PwaAuthError("login_required")
                elif values.get("method_hint") == "google":
                    destination,browser = await svc.start_google(values)
                    response = RedirectResponse(destination,status_code=303,headers=_NO_STORE)
                    cookie(response,SHOP_LOGIN_COOKIE,browser,300)
                elif values.get("method_hint") == "telegram":
                    destination,browser = await svc.start_telegram(values)
                    response = RedirectResponse(destination,status_code=303,headers=_NO_STORE)
                    cookie(response,SHOP_LOGIN_COOKIE,browser,300)
                else:
                    raise PwaAuthError("login_required")
                await db.commit()
                return response
        except (PwaAuthError,PrincipalError) as exc:
            return error(exc)

    @router.get("/oauth/google/callback")
    async def shop_google_callback(request: Request):
        try:
            values = query(request)
            # Google may send the RFC 9207 authorization response issuer.
            # Accept only Google's exact issuer; provider token verification
            # and the original browser/state/PKCE binding remain mandatory.
            if (set(values) - {"state","code","scope","authuser","prompt","iss"}
                or not values.get("state") or not values.get("code")
                or ("iss" in values and values["iss"] != "https://accounts.google.com")):
                raise PwaAuthError("invalid_grant",status_code=400)
            async with session_factory() as db:
                svc = ShopCustomerIssuer(db,settings_obj)
                destination,account = await svc.finish_google(values["state"],values["code"],request.cookies.get(SHOP_LOGIN_COOKIE))
                await db.commit()
                response = RedirectResponse(destination,status_code=303,headers=_NO_STORE)
                cookie(response,SHOP_ACCOUNT_COOKIE,account,SHOP_ACCOUNT_TTL)
                response.delete_cookie(SHOP_LOGIN_COOKIE,path="/",secure=True)
                return response
        except (PwaAuthError,PrincipalError,OidcVerificationError) as exc:
            return error(exc)

    @router.get("/oauth/telegram/return")
    async def shop_telegram_return_page(request: Request):
        # Keep the proof in the original browser; do not poll, weaken the
        # binding, or transport it to a different browser on failure.
        from html import escape
        from fastapi.responses import HTMLResponse
        from app.public_site.content import SHOP_TELEGRAM_RETURN

        language = "ru"
        for item in request.headers.get("accept-language", "").split(","):
            code = item.split(";", 1)[0].strip().lower().split("-", 1)[0]
            code = "tj" if code == "tg" else code
            if code in SHOP_TELEGRAM_RETURN:
                language = code
                break
        copy = SHOP_TELEGRAM_RETURN[language]
        # The only restart link is a clean page on a configured Shop callback
        # origin. It never contains the failed transaction or return proof.
        retry_url = ""
        for callback_uri in getattr(settings_obj, "SHOP_CUSTOMER_REDIRECTS", ()):
            try:
                target = urlsplit(callback_uri)
                if (target.scheme == "https" and target.netloc
                    and not target.username and not target.password
                    and target.path == "/api/v1/auth/callback"):
                    retry_url = f"{target.scheme}://{target.netloc}" + ("/ru/auth" if language == "ru" else "/auth")
                    break
            except ValueError:
                continue
        # The issuer document remains interactive until the Shop callback
        # commits. Do not offer a competing navigation on a valid handoff.
        link = f'<a id="retry" hidden href="{escape(retry_url, quote=True)}">{escape(copy["back"])}</a>' if retry_url else ""
        noscript_link = f'<a href="{escape(retry_url, quote=True)}">{escape(copy["back"])}</a>' if retry_url else ""
        style = """body{font:16px system-ui,sans-serif;line-height:1.55;color:#20242b;
background:#fff;margin:0;padding:28px}main{max-width:32rem;margin:8vh auto}
h1{font-size:24px;line-height:1.25}a[hidden]{display:none}a{display:inline-block;padding:12px 16px;
background:#1763ae;color:#fff;border-radius:8px;text-decoration:none;font-weight:600}"""
        script = """
const status = document.getElementById('status');
const messages = document.getElementById('messages').dataset;
const retry = document.getElementById('retry');
function failure(reason) {
  status.textContent = messages[reason] || messages.retry;
  if (retry) retry.hidden = false;
}
(async () => {
  try {
    const data = Object.fromEntries(new URLSearchParams(location.hash.slice(1)));
    history.replaceState(null, '', location.pathname);
    if (!data.attempt || !data.proof) { failure('retry'); return; }
    const controller = new AbortController();
    const timer = setTimeout(() => controller.abort(), 15000);
    try {
      const response = await fetch('/oauth/telegram/return', {
        method:'POST', headers:{'Content-Type':'application/json'},
        body:JSON.stringify(data), signal:controller.signal
      });
      const result = await response.json();
      if (response.ok && typeof result.destination === 'string') {
        status.textContent = messages.opening;
        location.replace(result.destination);
        return;
      }
      failure(response.status === 409 && result.error === 'owner_mismatch' ? 'ownerMismatch' :
        response.status === 409 && result.error === 'owner_collision' ? 'ownerCollision' : 'retry');
    } finally { clearTimeout(timer); }
  } catch (_) { failure('retry'); }
})();
"""
        # Keep messages in HTML attributes rather than dynamically injecting
        # localized strings into the hashed script or trusting error text.
        html = f"""<!doctype html><html lang="{language}"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta name="referrer" content="no-referrer"><title>{escape(copy["title"])}</title>
<style>{style}</style></head><body><main>
<h1>{escape(copy["title"])}</h1><p id="status" role="status" aria-live="polite">{escape(copy["pending"])}</p>
<div id="messages" hidden data-owner-mismatch="{escape(copy['owner_mismatch'], quote=True)}"
data-owner-collision="{escape(copy['owner_collision'], quote=True)}"
data-retry="{escape(copy['retry'], quote=True)}" data-opening="{escape(copy['opening'], quote=True)}"></div>
{link}<noscript><p>{escape(copy["retry"])}</p>{noscript_link}</noscript></main>
<script>{script}</script></body></html>"""
        script_hash = base64.b64encode(hashlib.sha256(script.encode()).digest()).decode()
        style_hash = base64.b64encode(hashlib.sha256(style.encode()).digest()).decode()
        return HTMLResponse(html,headers={**_NO_STORE,"X-Frame-Options":"DENY",
            "Referrer-Policy":"no-referrer",
            "Content-Security-Policy":f"default-src 'none'; script-src 'sha256-{script_hash}'; style-src 'sha256-{style_hash}'; connect-src 'self'; base-uri 'none'; frame-ancestors 'none'"})

    @router.post("/oauth/telegram/return")
    async def shop_telegram_return(request: Request):
        try:
            if request.headers.get("origin") != str(settings_obj.SHOP_CUSTOMER_ISSUER).rstrip("/"):
                raise PwaAuthError("browser_binding_mismatch",status_code=403)
            raw = await request.body()
            if len(raw)>1024:
                raise PwaAuthError("invalid_request",status_code=400)
            values = json.loads(raw)
            if not isinstance(values,dict) or set(values)!={"attempt","proof"} or any(not isinstance(v,str) or len(v)>128 for v in values.values()):
                raise PwaAuthError("invalid_request",status_code=400)
            async with session_factory() as db:
                destination,account = await ShopCustomerIssuer(db,settings_obj).finish_telegram(
                    values["attempt"],values["proof"],request.cookies.get(SHOP_LOGIN_COOKIE),
                    active_cookie=request.cookies.get(SHOP_ACCOUNT_COOKIE))
                await db.commit()
                response = JSONResponse({"destination":destination},headers=_NO_STORE)
                cookie(response,SHOP_ACCOUNT_COOKIE,account,SHOP_ACCOUNT_TTL)
                response.delete_cookie(SHOP_LOGIN_COOKIE,path="/",secure=True)
                return response
        except (PwaAuthError,PrincipalError) as exc:
            return error(exc)
        except (ValueError,TypeError):
            return error(PwaAuthError("invalid_request",status_code=400))

    # Per-process bound on successfully authenticated alias requests. The
    # confidential client does not share this route with public browsers.
    from collections import deque
    from time import monotonic
    alias_calls = deque()

    @router.post("/oauth/shop-telegram-subject")
    async def shop_telegram_subject(request: Request):
        """Derive one alias for the trusted Shop worker, not an auth session."""
        try:
            header = request.headers.get("authorization", "")
            if not header.startswith("Basic ") or len(header) > 1024:
                raise PwaAuthError("invalid_client")
            try:
                client, credential = base64.b64decode(header[6:], validate=True).decode("ascii").split(":", 1)
            except (ValueError, UnicodeError):
                raise PwaAuthError("invalid_client") from None
            # Authenticate BEFORE reading any body or doing HMAC work.
            svc = ShopCustomerIssuer(None, settings_obj)
            svc.require_telegram_alias_client(client, credential)
            now = monotonic()
            while alias_calls and now - alias_calls[0] >= 60:
                alias_calls.popleft()
            if len(alias_calls) >= 120:
                raise PwaAuthError("rate_limited", status_code=429)
            alias_calls.append(now)
            if request.headers.get("content-type", "").split(";")[0] != "application/json":
                raise PwaAuthError("invalid_request", status_code=400)
            raw = bytearray()
            async for chunk in request.stream():
                if len(raw) + len(chunk) > 512:
                    raise PwaAuthError("invalid_request", status_code=413)
                raw.extend(chunk)
            values = json.loads(raw)
            if not isinstance(values, dict) or set(values) != {"purpose", "telegram_id"} or values["purpose"] != "shop_telegram_subject":
                raise PwaAuthError("invalid_request", status_code=400)
            # Stateless: no database connection or identity lookup.
            subject = svc.telegram_subject_for_client(values["telegram_id"], client, credential)
            return JSONResponse({"subject": subject}, headers=_NO_STORE)
        except PwaAuthError as exc:
            return error(exc)
        except (ValueError, TypeError):
            return error(PwaAuthError("invalid_request", status_code=400))

    @router.post("/oauth/token")
    async def shop_token(request: Request):
        try:
            if request.headers.get("content-type","").split(";")[0] != "application/x-www-form-urlencoded":
                raise PwaAuthError("invalid_request",status_code=400)
            raw = await request.body()
            if len(raw)>4096:
                raise PwaAuthError("invalid_request",status_code=413)
            from urllib.parse import parse_qs
            params = parse_qs(raw.decode("ascii"),keep_blank_values=True)
            if any(len(v)!=1 for v in params.values()):
                raise PwaAuthError("invalid_request",status_code=400)
            values = {k:v[0] for k,v in params.items()}
            if set(values)-{"grant_type","code","client_id","redirect_uri","code_verifier","state","audience","purpose"}:
                raise PwaAuthError("invalid_request",status_code=400)
            headers = request.headers.getlist("authorization")
            header = headers[0] if len(headers) == 1 else ""
            if not header.startswith("Basic ") or len(header)>2048:
                raise PwaAuthError("invalid_client")
            try:
                client,credential = base64.b64decode(header[6:],validate=True).decode("ascii").split(":",1)
            except (ValueError,UnicodeError):
                raise PwaAuthError("invalid_client") from None
            if client != values.get("client_id"):
                raise PwaAuthError("invalid_client")
            async with session_factory() as db:
                payload = await ShopCustomerIssuer(db,settings_obj).exchange(values,credential)
                await db.commit()
                return JSONResponse(payload,headers=_NO_STORE)
        except (PwaAuthError,PrincipalError) as exc:
            return error(exc)
        except UnicodeError:
            return error(PwaAuthError("invalid_request",status_code=400))

    @router.post("/oauth/parent-switch")
    async def shop_parent_switch(request: Request):
        try:
            raw = await request.body()
            if len(raw) > 2048:
                raise PwaAuthError("invalid_request", status_code=413)
            values = json.loads(raw)
            if (not isinstance(values, dict)
                    or set(values) - {"host", "destination", "native_continuity_verified", "custom_uri"}
                    or not isinstance(values.get("host"), str)):
                raise PwaAuthError("invalid_request", status_code=400)
            auth_header = request.headers.get("authorization", "")
            bearer = auth_header[7:].strip() if auth_header.startswith("Bearer ") else None
            async with session_factory() as db:
                result = await ShopCustomerIssuer(db, settings_obj).plan_parent_switch(
                    host=values["host"],
                    destination=values.get("destination"),
                    native_continuity_verified=values.get("native_continuity_verified") is True,
                    account_cookie=request.cookies.get(SHOP_ACCOUNT_COOKIE),
                    pwa_cookie=request.cookies.get(PWA_SESSION_COOKIE),
                    access_token=bearer,
                    custom_uri=values.get("custom_uri"),
                )
                await db.commit()
                return JSONResponse(result, headers=_NO_STORE)
        except (PwaAuthError, PrincipalError) as exc:
            return error(exc)
        except (ValueError, TypeError):
            return error(PwaAuthError("invalid_request", status_code=400))

    @router.post("/oauth/parent-switch/return")
    async def shop_parent_switch_return(request: Request):
        try:
            raw = await request.body()
            if len(raw) > 2048:
                raise PwaAuthError("invalid_request", status_code=413)
            values = json.loads(raw)
            if (not isinstance(values, dict)
                    or set(values) - {"switch_id", "check_token", "host", "custom_uri"}
                    or not isinstance(values.get("switch_id"), str)
                    or not isinstance(values.get("check_token"), str)
                    or not isinstance(values.get("host"), str)):
                raise PwaAuthError("invalid_request", status_code=400)
            auth_header = request.headers.get("authorization", "")
            bearer = auth_header[7:].strip() if auth_header.startswith("Bearer ") else None
            async with session_factory() as db:
                result = await ShopCustomerIssuer(db, settings_obj).recheck_parent_switch_owner(
                    switch_id=values["switch_id"],
                    check_token=values["check_token"],
                    host=values["host"],
                    account_cookie=request.cookies.get(SHOP_ACCOUNT_COOKIE),
                    pwa_cookie=request.cookies.get(PWA_SESSION_COOKIE),
                    access_token=bearer,
                    custom_uri=values.get("custom_uri"),
                )
                await db.commit()
                return JSONResponse(result, headers=_NO_STORE)
        except (PwaAuthError, PrincipalError) as exc:
            return error(exc)
        except (ValueError, TypeError):
            return error(PwaAuthError("invalid_request", status_code=400))

    if shared_dispatch is not None:
        # Only the two colliding routes move in front of Admin MCP, with
        # a conditional match. Other Shop endpoints keep their old position.
        router.routes = [
            route for route in router.routes
            if (any((route.path, method) in _SHARED_OAUTH_ROUTES for method in route.methods)
                == shared_dispatch)
        ]
    return router
