import base64
import json
import unittest
from types import SimpleNamespace
from urllib.parse import parse_qs, urlsplit
from unittest.mock import patch

import jwt
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from cryptography.hazmat.primitives import serialization
from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import async_sessionmaker, create_async_engine

from app.db import models
from app.db.base import Base
from app.db.models.user import User
from app.db.models.shared_principal import SharedPrincipal
from app.services.pwa_auth_service import PwaAuthError
from app.services.shop_customer_auth_service import ShopCustomerIssuer, SHOP_ACCOUNT_COOKIE, SHOP_LOGIN_COOKIE
from app.api.shop_customer_auth import create_shop_customer_router
from app.services.identity_link_service import IdentityLinkError, IdentityLinkService
from app.services.native_oauth_service import NativeOAuthService
from tests.test_native_oauth_api import _settings, _user, _verified


def issuer_settings(**overrides):
    key = Ed25519PrivateKey.generate().private_bytes(serialization.Encoding.PEM,
        serialization.PrivateFormat.PKCS8,serialization.NoEncryption()).decode()
    settings = vars(_settings()) | dict(SHOP_CUSTOMER_AUTH_ENABLED=False, SHOP_CUSTOMER_AUTH_LOCAL_DEV=True,
        SHOP_CUSTOMER_ISSUER="https://parent.example.test",SHOP_CUSTOMER_CLIENT_ID="hsk-ai-shop-worker-client",
        SHOP_CUSTOMER_AUDIENCE="hsk-ai-shop-customer",SHOP_CUSTOMER_REDIRECTS=["https://shop.example.test/api/v1/auth/callback"],
        SHOP_CUSTOMER_CLIENT_CREDENTIAL="synthetic-customer-client-"+"x"*40,
        SHOP_CUSTOMER_SIGNING_KEY=key,SHOP_CUSTOMER_SIGNING_KID="kid_hsk_2026_ed_02")
    return SimpleNamespace(**(settings|overrides))


def authorization(settings):
    return dict(response_type="code",client_id=settings.SHOP_CUSTOMER_CLIENT_ID,
        redirect_uri=settings.SHOP_CUSTOMER_REDIRECTS[0],scope="openid",state="state-"+"s"*32,
        nonce="nonce-"+"n"*32,code_challenge=NativeOAuthService.code_challenge("v"*43),
        code_challenge_method="S256",purpose="shop_customer_signin")


class CustomerIssuerTests(unittest.IsolatedAsyncioTestCase):
    async def asyncSetUp(self):
        self.settings = issuer_settings()
        self.engine = create_async_engine("sqlite+aiosqlite://")
        async with self.engine.begin() as db:
            await db.run_sync(Base.metadata.create_all)
        self.sessions = async_sessionmaker(self.engine,expire_on_commit=False)
        app = FastAPI()
        app.include_router(create_shop_customer_router(session_factory=self.sessions,settings_obj=self.settings))
        self.client = AsyncClient(transport=ASGITransport(app=app),base_url=self.settings.SHOP_CUSTOMER_ISSUER)
        async with self.sessions() as db:
            svc = ShopCustomerIssuer(db,self.settings)
            principal = await svc.principals.resolve(_verified(subject="shop-only"),purpose="shop_customer_signin")
            self.pid = principal.id
            self.account = await svc.mint_account_session(self.pid,method="google")
            await db.commit()
        self.client.cookies.set(SHOP_ACCOUNT_COOKIE,self.account)

    async def asyncTearDown(self):
        await self.client.aclose()
        await self.engine.dispose()

    async def grant(self):
        values = authorization(self.settings)
        response = await self.client.get("/oauth/authorize",params=values)
        self.assertEqual(response.status_code,303,response.text)
        self.assertEqual(response.headers["cache-control"],"no-store")
        params = parse_qs(urlsplit(response.headers["location"]).query)
        return dict(grant_type="authorization_code",client_id=self.settings.SHOP_CUSTOMER_CLIENT_ID,
            code=params["code"][0],redirect_uri=values["redirect_uri"],code_verifier="v"*43,state=values["state"])

    async def token(self,values,credential=None):
        auth = base64.b64encode((self.settings.SHOP_CUSTOMER_CLIENT_ID+":"+(
            credential or self.settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL)).encode()).decode()
        return await self.client.post("/oauth/token",data=values,headers={"Authorization":"Basic "+auth})

    async def test_learner_unlink_revokes_issuer_session_even_after_explicit_relink(self):
        proof = _verified(subject="shared-learner")
        async with self.sessions() as db:
            db.add_all([_user(1, 70001, "Owner"), _user(2, 70002, "Other learner")])
            await db.flush()
            service = IdentityLinkService(db, self.settings)
            identity = await service.link_to_user(proof, user_id=1)
            issuer = ShopCustomerIssuer(db, self.settings)
            principal = await service.resolve_shop_signin(proof)
            cookie = await issuer.mint_account_session(principal.id, method="google")
            await db.commit()

            await service.unlink(identity.id, user_id=1)
            await db.commit()
            with self.assertRaises(PwaAuthError) as revoked:
                await issuer.account_actor(cookie)
            self.assertEqual(revoked.exception.code, "revoked_epoch")

            # Only an explicit, freshly verified link to the retained owner
            # can reactivate this method. It cannot restore the old session.
            with self.assertRaises(IdentityLinkError) as foreign:
                await service.link_to_user(proof, user_id=2)
            self.assertEqual(foreign.exception.code, "oauth_identity_bound_to_other_user")
            await service.link_to_user(proof, user_id=1)
            await db.commit()
            self.assertEqual(await service.resolve_signin(
                proof, installation_key_hash="fresh", allow_create=True,
            ), 1)
            restored = await service.resolve_shop_signin(proof)
            self.assertEqual(restored.id, principal.id)
            with self.assertRaises(PwaAuthError) as still_revoked:
                await issuer.account_actor(cookie)
            self.assertEqual(still_revoked.exception.code, "revoked_epoch")

    async def test_signed_code_exchange_once_and_account_only_cookie(self):
        values = await self.grant()
        response = await self.token(values)
        self.assertEqual(response.status_code,200,response.text)
        key = (await self.client.get("/.well-known/jwks.json")).json()["keys"][0]
        claims = jwt.decode(response.json()["id_token"],jwt.PyJWK.from_dict(key).key,
            algorithms=["EdDSA"],audience=self.settings.SHOP_CUSTOMER_AUDIENCE,issuer=self.settings.SHOP_CUSTOMER_ISSUER)
        self.assertEqual(claims["purpose"],"shop_customer_signin")
        self.assertEqual(claims["nonce"],authorization(self.settings)["nonce"])
        self.assertFalse(claims["hasLearnerProfile"])
        self.assertNotIn(self.pid,response.text)
        from app.services.shop_auth_contract import FORBIDDEN_CLAIMS
        self.assertFalse(set(claims)&FORBIDDEN_CLAIMS)
        self.assertEqual((await self.token(values)).status_code,400)
        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count(User.id))),0)
        self.assertEqual((await self.client.get("/oauth/authorize",params=authorization(self.settings)|{"prompt":"none"})).status_code,303)

    async def test_telegram_alias_is_scoped_and_disclosed_only_on_verified_method(self):
        async with self.sessions() as db:
            db.add(_user(1, 70001, "Linked learner"))
            await db.flush()
            svc = ShopCustomerIssuer(db, self.settings)
            principal = await svc.principals.resolve(_verified(subject="70001",provider="telegram"),purpose="shop_customer_signin")
            await IdentityLinkService(db,self.settings).link_to_user(_verified(subject="linked-google"),user_id=1)
            google = await svc.principals.resolve(_verified(subject="linked-google"),purpose="shop_customer_signin")
            self.assertEqual(principal.id,google.id)
            cookies = {method: await svc.mint_account_session(principal.id,method=method)
                       for method in ("google","existing_session","telegram")}
            provider_hash = svc.desktop.identity_subject_hash("telegram","70001")
            await db.commit()
        key = (await self.client.get("/.well-known/jwks.json")).json()["keys"][0]
        claims_by_method = {}
        for method, session in cookies.items():
            self.client.cookies.clear()
            self.client.cookies.set(SHOP_ACCOUNT_COOKIE,session)
            response = await self.token(await self.grant())
            self.assertEqual(response.status_code,200,response.text)
            claims_by_method[method] = jwt.decode(response.json()["id_token"],jwt.PyJWK.from_dict(key).key,
                algorithms=["EdDSA"],audience=self.settings.SHOP_CUSTOMER_AUDIENCE,issuer=self.settings.SHOP_CUSTOMER_ISSUER)
        google, existing, telegram = [claims_by_method[m] for m in ("google","existing_session","telegram")]
        self.assertEqual(google["sub"],existing["sub"])
        self.assertEqual(google["sub"],telegram["sub"])
        self.assertIsNone(google["verifiedTelegramSub"])
        self.assertIsNone(existing["verifiedTelegramSub"])
        self.assertNotEqual(telegram["verifiedTelegramSub"],provider_hash)
        self.assertNotIn("70001",telegram["verifiedTelegramSub"])
        alias = telegram["verifiedTelegramSub"]
        auth = base64.b64encode((self.settings.SHOP_CUSTOMER_CLIENT_ID+":"+self.settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL).encode()).decode()
        req = {"purpose":"shop_telegram_subject","telegram_id":"70001"}
        headers={"Authorization":"Basic "+auth}
        endpoint="/oauth/shop-telegram-subject"
        denied=await self.client.post(endpoint,json=req)
        self.assertEqual(denied.status_code,401)
        wrong=base64.b64encode(("wrong-client:"+self.settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL).encode()).decode()
        self.assertEqual((await self.client.post(endpoint,json=req,headers={"Authorization":"Basic "+wrong})).status_code,401)
        for invalid in ({"purpose":"shop_customer_signin","telegram_id":"70001"},req|{"telegram_id":"00"},req|{"telegram_id":70001},req|{"extra":True}):
            self.assertEqual((await self.client.post(endpoint,json=invalid,headers=headers)).status_code,400)
        result=await self.client.post(endpoint,json=req,headers=headers)
        self.assertEqual(result.status_code,200)
        self.assertEqual(result.headers["cache-control"],"no-store")
        self.assertEqual(result.json(),{"subject":alias})
        unknown=await self.client.post(endpoint,json=req|{"telegram_id":"99999"},headers=headers)
        self.assertEqual(unknown.status_code,200)
        self.assertEqual(set(unknown.json()),{"subject"})
        self.assertNotEqual(unknown.json()["subject"],alias)
        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count(User.id))),1)
            # Alias derivation didn't create users/principals.
            self.assertEqual(await db.scalar(select(func.count(SharedPrincipal.id))),2)

    async def test_telegram_alias_auth_first_body_bound_missing_hmac_and_rate_limit(self):
        endpoint="/oauth/shop-telegram-subject"
        auth=base64.b64encode((self.settings.SHOP_CUSTOMER_CLIENT_ID+":"+self.settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL).encode()).decode()
        headers={"Authorization":"Basic "+auth,"Content-Type":"application/json"}
        oversized=b"x"*513
        self.assertEqual((await self.client.post(endpoint,content=oversized)).status_code,401)
        self.assertEqual((await self.client.post(endpoint,content=oversized,headers=headers)).status_code,413)
        req={"purpose":"shop_telegram_subject","telegram_id":"70001"}
        secret=self.settings.DESKTOP_AUTH_SIGNING_SECRET
        self.settings.DESKTOP_AUTH_SIGNING_SECRET=""
        self.assertEqual((await self.client.post(endpoint,json=req,headers=headers)).status_code,503)
        self.settings.DESKTOP_AUTH_SIGNING_SECRET=secret
        for _ in range(118):
            self.assertEqual((await self.client.post(endpoint,json=req,headers=headers)).status_code,200)
        self.assertEqual((await self.client.post(endpoint,json=req,headers=headers)).status_code,429)

    async def test_explicit_telegram_choice_requires_proof_on_google_account(self):
        response=await self.client.get("/oauth/authorize",params=authorization(self.settings)|{"method_hint":"telegram"})
        self.assertEqual(response.status_code,303,response.text)
        self.assertTrue(response.headers["location"].startswith("https://t.me/"))
        self.assertIsNotNone(self.client.cookies.get(SHOP_LOGIN_COOKIE))

    async def test_wrong_pkce_state_redirect_client_audience_purpose_do_not_consume_valid_code(self):
        values = await self.grant()
        for mutation in ({"code_verifier":"w"*43},{"state":"wrong"},{"redirect_uri":"https://evil.example/cb"},
            {"client_id":"admin"},{"audience":"admin"},{"purpose":"account_link"}):
            with self.subTest(mutation=mutation):
                self.assertIn((await self.token(values|mutation)).status_code,{400,401})
        for credential in ("admin-token","service-token","p7-token"):
            self.assertEqual((await self.token(values,credential)).status_code,401)
        self.assertEqual((await self.token(values)).status_code,200)

    async def test_redirect_pin_dev_gate_and_no_uri_session(self):
        values = authorization(self.settings)
        for mutation in ({"redirect_uri":"http://localhost:5173/cb"},{"redirect_uri":values["redirect_uri"]+"/"},
            {"code_challenge_method":"plain"},{"purpose":"admin_session"},{"scope":"openid profile"}):
            with self.subTest(mutation=mutation):
                self.assertEqual((await self.client.get("/oauth/authorize",params=values|mutation)).status_code,400)
        self.client.cookies.clear()
        self.assertEqual((await self.client.get("/oauth/authorize",params=values|{"prompt":"none"})).status_code,401)
        async with self.sessions() as db:
            svc = ShopCustomerIssuer(db,self.settings)
            self.settings.SHOP_CUSTOMER_LOCAL_URLS=["http://localhost:5173/cb"]
            self.settings.SHOP_CUSTOMER_REDIRECTS.append("http://localhost:5173/cb")
            self.assertTrue(svc.valid_url("http://localhost:5173/cb"))
            self.settings.SHOP_CUSTOMER_AUTH_LOCAL_DEV=False
            self.assertFalse(svc.valid_url("http://localhost:5173/cb"))
            with self.assertRaises(PwaAuthError):
                svc.validate_authorization(values)

    async def test_google_callback_requires_original_browser_and_creates_zero_learners(self):
        self.client.cookies.clear()
        response = await self.client.get("/oauth/authorize",params=authorization(self.settings)|{"method_hint":"google"})
        self.assertEqual(response.status_code,303,response.text)
        state = parse_qs(urlsplit(response.headers["location"]).query)["state"][0]
        browser = self.client.cookies.get(SHOP_LOGIN_COOKIE)
        self.client.cookies.clear()
        callback = {"state":state,"code":"test-code","iss":"https://accounts.google.com",
                    "scope":"openid email profile","authuser":"0","prompt":"none"}
        with patch("app.services.google_auth.exchange_code",return_value="synthetic-token") as exchange, patch(
            "app.services.google_auth.verify_desktop_id_token",return_value=_verified(subject="new-buyer")):
            rejected = await self.client.get("/oauth/google/callback",params=callback)
            self.assertEqual(rejected.status_code,400)
            self.client.cookies.set(SHOP_LOGIN_COOKIE,browser)
            for params in (callback | {"iss":"https://example.invalid"}, callback | {"iss":""},
                           callback | {"unexpected":"value"},
                           list(callback.items()) + [("iss","https://accounts.google.com")]):
                result = await self.client.get("/oauth/google/callback",params=params)
                self.assertEqual(result.status_code,400,result.text)
                self.assertNotIn("set-cookie",result.headers)
            exchange.assert_not_called()
            accepted = await self.client.get("/oauth/google/callback",params=callback)
            self.assertEqual(accepted.status_code,303,accepted.text)
            self.assertIsNotNone(self.client.cookies.get(SHOP_ACCOUNT_COOKIE))
            self.client.cookies.set(SHOP_LOGIN_COOKIE,browser)
            self.assertEqual((await self.client.get("/oauth/google/callback",params={"state":state,"code":"test-code"})).status_code,400)
        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count(User.id))),0)

    async def test_epoch_revocation_and_deleted_owner_stop_exchange(self):
        values = await self.grant()
        async with self.sessions() as db:
            principal = await db.get(SharedPrincipal,self.pid)
            principal.revocation_epoch += 1
            await db.commit()
        self.assertEqual((await self.token(values)).status_code,400)
        async with self.sessions() as db:
            principal = await db.get(SharedPrincipal,self.pid)
            principal.status="deleted"
            await db.commit()
        self.assertEqual((await self.client.get("/oauth/authorize",params=authorization(self.settings))).status_code,403)

    async def test_shop_customer_routes_isolated_from_learner_pwa_and_analytics(self):
        from fastapi import FastAPI
        from app.api.pwa_auth import create_pwa_auth_router
        from app.db.models.conversion_funnel_event import ConversionFunnelEvent
        from app.db.models.course_miniapp_event import CourseMiniAppEvent

        from copy import copy
        pwa_settings = copy(self.settings)
        pwa_settings.PWA_AUTH_ENABLED = True
        pwa_router = create_pwa_auth_router(session_factory=self.sessions, settings_obj=pwa_settings)
        shop_router = create_shop_customer_router(session_factory=self.sessions, settings_obj=self.settings)
        pwa_paths = {getattr(r, "path", None) for r in pwa_router.routes}
        shop_paths = {getattr(r, "path", None) for r in shop_router.routes}
        self.assertTrue(shop_paths.isdisjoint(pwa_paths), f"overlapping routes: {shop_paths & pwa_paths}")
        self.assertNotIn("/oauth/authorize", pwa_paths)
        self.assertNotIn("/oauth/token", pwa_paths)

        values = await self.grant()
        exchanged = await self.token(values)
        self.assertEqual(exchanged.status_code, 200, exchanged.text)

        async with self.sessions() as db:
            self.assertEqual(await db.scalar(select(func.count(CourseMiniAppEvent.id))), 0)
            self.assertEqual(await db.scalar(select(func.count(ConversionFunnelEvent.id))), 0)

        combined = FastAPI()
        combined.include_router(pwa_router)
        combined.include_router(shop_router)
        async with AsyncClient(transport=ASGITransport(app=combined), base_url="https://api.hskai.test") as client:
            client.cookies.set(SHOP_ACCOUNT_COOKIE, self.account)
            learner_profile = await client.get("/api/v3/pwa/profile")
            self.assertEqual(learner_profile.status_code, 401)

    async def test_actual_app_shared_oauth_route_table_and_disabled_admin_http(self):
        # Import the real assembled app, not an isolated router. No lifespan,
        # provider requests, DB connection or real token is needed for these
        # invalid/require-login paths.
        from app.config import settings as app_settings
        from starlette.routing import Match
        from urllib.parse import urlencode
        from contextlib import ExitStack
        import importlib

        with ExitStack() as stack:
            stack.enter_context(patch.object(app_settings, "BOT_TOKEN", "9123456:synthetic-test-only-unusable-secret"))
            for key in ("SHOP_CUSTOMER_AUTH_ENABLED", "SHOP_CUSTOMER_AUTH_LOCAL_DEV",
                        "SHOP_CUSTOMER_ISSUER", "SHOP_CUSTOMER_CLIENT_ID", "SHOP_CUSTOMER_AUDIENCE",
                        "SHOP_CUSTOMER_REDIRECTS", "SHOP_CUSTOMER_CLIENT_CREDENTIAL",
                        "SHOP_CUSTOMER_SIGNING_KEY", "SHOP_CUSTOMER_SIGNING_KID"):
                stack.enter_context(patch.object(app_settings, key, getattr(self.settings, key)))
            stack.enter_context(patch.object(app_settings, "ADMIN_PWA_MCP_TRANSPORT_ENABLED", False))
            app = importlib.import_module("app.main").app
            from collections import Counter
            counts = Counter((method, route.path) for route in app.routes
                if getattr(route, "path", "").startswith(("/oauth/", "/.well-known/"))
                for method in getattr(route, "methods", ()))
            self.assertEqual({pair for pair, count in counts.items() if count > 1},
                {("GET", "/oauth/authorize"), ("POST", "/oauth/token")})

            def first(method, path, query=(), headers=()):
                scope = {"type":"http", "method":method, "path":path, "root_path":"",
                         "query_string":urlencode(query).encode("ascii"), "headers":headers}
                return next((r for r in app.routes if r.matches(scope)[0] == Match.FULL), None)

            params = authorization(self.settings) | {"prompt":"none"}
            pairs = list(params.items())
            basic = b"Basic " + base64.b64encode((self.settings.SHOP_CUSTOMER_CLIENT_ID + ":bad").encode())
            self.assertEqual(first("GET","/oauth/authorize",pairs).tags, ["shop-customer-auth"])
            self.assertEqual(first("GET","/oauth/authorize",pairs+[("purpose","other")]).tags, ["shop-customer-auth"])
            self.assertEqual(first("GET","/oauth/authorize",[("client_id","admin-client")]).tags, ["admin-pwa-mcp-consent"])
            self.assertEqual(first("POST","/oauth/authorize").tags, ["admin-pwa-mcp-consent"])
            self.assertEqual(first("POST","/oauth/token",headers=[(b"authorization",basic)]).tags, ["shop-customer-auth"])
            admin_token_route = first("POST","/oauth/token")
            self.assertNotEqual(admin_token_route.tags, ["shop-customer-auth"])
            self.assertEqual(first("POST","/oauth/token",headers=[(b"authorization",basic),(b"authorization",basic)]).tags, admin_token_route.tags)
            for path, method in (("/oauth/authorize","HEAD"),("/oauth/authorize","OPTIONS"),
                                 ("/oauth/token","GET"),("/oauth/token","HEAD"),("/oauth/token","OPTIONS")):
                self.assertIsNone(first(method,path))
            for path,method in (("/.well-known/jwks.json","GET"),("/oauth/google/callback","GET"),
                                ("/oauth/telegram/return","GET"),("/oauth/telegram/return","POST"),
                                ("/oauth/shop-telegram-subject","POST"),("/oauth/parent-switch","POST"),
                                ("/oauth/parent-switch/return","POST")):
                self.assertEqual(first(method,path).tags, ["shop-customer-auth"])

            async with AsyncClient(transport=ASGITransport(app=app),base_url=self.settings.SHOP_CUSTOMER_ISSUER) as client:
                good = await client.get("/oauth/authorize",params=params)
                self.assertEqual((good.status_code,good.json().get("error")),(401,"login_required"))
                bad = await client.get("/oauth/authorize",params=params|{"redirect_uri":"https://bad.example/"})
                self.assertEqual((bad.status_code,bad.json().get("error")),(400,"invalid_callback"))
                duplicate = await client.get("/oauth/authorize",params=pairs+[("purpose","shop_customer_signin")])
                self.assertEqual((duplicate.status_code,duplicate.json().get("error")),(400,"invalid_request"))
                wrong = await client.get("/oauth/authorize",params=params|{"client_id":"admin-client"})
                self.assertEqual(wrong.status_code,400)
                badtoken = await client.post("/oauth/token",data={"client_id":self.settings.SHOP_CUSTOMER_CLIENT_ID},headers={"authorization":basic.decode()})
                self.assertEqual((badtoken.status_code,badtoken.json().get("error")),(401,"invalid_client"))
                self.assertEqual((await client.get("/oauth/authorize",params={"client_id":"admin-client"})).status_code,404)
                self.assertEqual((await client.post("/oauth/token",data={"client_id":"admin-client"})).status_code,404)

    async def test_combined_shop_and_enabled_admin_exchange_boundaries(self):
        from app.admin_api.pwa_mcp_consent_transport import create_admin_pwa_mcp_consent_router
        from app.admin_api.pwa_mcp_http import create_admin_pwa_mcp_http_router
        from tests.mcp_transport_fakes import admit, finish
        from tests.test_admin_pwa_mcp_consent_transport import AUTH, ORIGIN, CLIENT, REDIRECT

        settings = self.settings
        for key,value in dict(ADMIN_PWA_ENABLED=True,ADMIN_PWA_MCP_ENABLED=True,
                              ADMIN_PWA_MCP_TRANSPORT_ENABLED=True,ADMIN_PWA_MCP_RESOURCE=ORIGIN+"/mcp",
                              ADMIN_PWA_MCP_CLIENT_ID=CLIENT,ADMIN_PWA_MCP_REDIRECT_URI=REDIRECT).items():
            setattr(settings,key,value)
        calls=[]
        async def admin_exchange(db, **kwargs):
            calls.append(kwargs)
            return SimpleNamespace(token="synthetic-admin-token",token_type="Bearer",expires_in=300,scope="admin:analytics:read")

        app = FastAPI()
        app.include_router(create_shop_customer_router(session_factory=self.sessions,settings_obj=settings,shared_dispatch=True))
        app.include_router(create_admin_pwa_mcp_http_router(settings_obj=settings,session_factory=self.sessions,
            exchange_service=admin_exchange,admission_service=admit,completion_service=finish))
        app.include_router(create_admin_pwa_mcp_consent_router(settings_obj=settings,session_factory=self.sessions,
            admission_service=admit,completion_service=finish))
        app.include_router(create_shop_customer_router(session_factory=self.sessions,settings_obj=settings,shared_dispatch=False))

        async with AsyncClient(transport=ASGITransport(app=app),base_url=ORIGIN) as client:
            # Valid Admin GET remains its sign-in page; no Shop cookie is minted.
            admin = await client.get("/oauth/authorize",params=AUTH)
            self.assertEqual(admin.status_code,401)
            self.assertIn("mcpSignIn",admin.text)
            self.assertEqual((await client.post("/oauth/authorize",data={})).status_code,403)
            admin_values = dict(grant_type="authorization_code",code="a"*43,code_verifier="v"*43,
                client_id=CLIENT,redirect_uri=REDIRECT,resource=ORIGIN+"/mcp")
            admin_token = await client.post("/oauth/token",data=admin_values)
            self.assertEqual(admin_token.status_code,200)
            self.assertEqual(admin_token.json()["access_token"],"synthetic-admin-token")
            self.assertEqual(len(calls),1)
            # Header presence, including an empty first value followed by
            # Basic, must not be interpreted as public Admin client auth.
            shop_basic = "Basic "+base64.b64encode((settings.SHOP_CUSTOMER_CLIENT_ID+":"+settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL).encode()).decode()
            for headers in ([("authorization","")], [("authorization",""),("authorization",shop_basic)],
                            [("authorization",shop_basic),("authorization","")]):
                denied = await client.post("/oauth/token",data=admin_values,headers=headers)
                self.assertEqual((denied.status_code,denied.json().get("error")),(400,"invalid_client"))
            self.assertEqual(len(calls),1)
            # A Shop account uses the exact same public paths but a different
            # purpose and confidential client. Prove real issued code exchange.
            client.cookies.set(SHOP_ACCOUNT_COOKIE,self.account)
            auth = await client.get("/oauth/authorize",params=authorization(settings))
            self.assertEqual(auth.status_code,303)
            values = dict(grant_type="authorization_code",client_id=settings.SHOP_CUSTOMER_CLIENT_ID,
                code=parse_qs(urlsplit(auth.headers["location"]).query)["code"][0],
                redirect_uri=settings.SHOP_CUSTOMER_REDIRECTS[0],code_verifier="v"*43,state=authorization(settings)["state"])
            basic = "Basic "+base64.b64encode((settings.SHOP_CUSTOMER_CLIENT_ID+":"+settings.SHOP_CUSTOMER_CLIENT_CREDENTIAL).encode()).decode()
            client.cookies.clear()
            for headers in ([("authorization",basic),("authorization",basic)], {"authorization":"Basic garbage"},
                            {"authorization":"Basic "+base64.b64encode((CLIENT+":wrong").encode()).decode()}):
                denied = await client.post("/oauth/token",data=values,headers=headers)
                self.assertGreaterEqual(denied.status_code,400)
            issued = await client.post("/oauth/token",data=values,headers={"authorization":basic})
            self.assertEqual(issued.status_code,200,issued.text)
            self.assertIn("id_token",issued.json())
            self.assertEqual(len(calls),1)
