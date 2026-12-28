"""The Shop before an ordinary ad at the end of a lesson: whom, what, how often, on three hosts."""
import json
import unittest
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock, patch

from fastapi import FastAPI
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.api.android_features import create_android_features_router
from app.api.miniapp_ads import create_miniapp_ads_router
from app.db.models.course_ad import CourseAdCreative, CourseAdView
from app.db.models.course_mistake_target import CourseMistakeTarget
from app.db.models.user import User
from app.repositories.bot_setting_repo import BotSettingRepository
from app.services import shop_advice, shop_scenes
from app.services.ad_placement_service import AdPlacementService
from app.services.course_ad_service import CourseAdService
from app.services.shop_catalog_snapshot import SNAPSHOT_KEY
from app.services.shop_recommendation_policy import DEFAULTS, SHOP_RECOMMENDATION_POLICY_KEY
from tests import test_admin_pwa_shop_p7_bridge as bridge
from tests import test_pro_offer_doors as doors

NOTEBOOK, CARDS = "prd_notebook", "prd_cards"
PAGE = {NOTEBOOK: "https://laklak.tj/tg/products/501", CARDS: "https://laklak.tj/ru/products/502"}


def product(ref, tags, **change):
    return {"ref": ref, "source": "laklak", "available": True, "url": PAGE.get(ref, PAGE[CARDS]), "tags": tags,
            "titles": {"uz": f"{ref} uz", "ru": f"{ref} ru", "tj": f"{ref} tj"}, "video": None,
            "photo_url": f"{bridge.SHOP_ORIGIN}/i/{ref}.webp", "price_tjs_minor": 2500, **change}


class AdviceTests(unittest.IsolatedAsyncioTestCase):
    headers = doors.OfferTransportTests.headers

    async def asyncSetUp(self):
        await doors.OfferTransportTests.asyncSetUp(self)
        await self.client.aclose()
        for key, value in vars(bridge.settings(SHOP_P7_COUNTRY_HEADER="X-Country")).items():
            if key.startswith("SHOP_P7_"):
                setattr(self.settings, key, value)
        app = FastAPI()
        for create in (create_miniapp_ads_router, create_android_features_router):
            app.include_router(create(session_factory=self.sessions, settings_obj=self.settings))
        self.client = AsyncClient(transport=ASGITransport(app=app), base_url=doors.ORIGIN)
        media = patch.object(CourseAdService, "ensure_media_available", AsyncMock(return_value=(True, False)))
        library = shop_scenes.library()
        sold = {NOTEBOOK: library["writing-notebook"], CARDS: library["blank-cards"]}
        scenes = patch.object(shop_scenes, "of_product", sold.get)
        for each in (media, scenes):
            each.start()
            self.addCleanup(each.stop)
        self.now = datetime.now(timezone.utc)
        async with self.sessions() as session:
            learner = await session.get(User, 1)
            learner.language, learner.level = "uz", "hsk1"
            learner.created_at = self.now - timedelta(days=9)
            session.add(CourseAdCreative(id=5, title="Ad", media_path="5.mp4", media_type="video", language="all",
                                         ad_type="odiy", placements="lesson_end,screen_center", duration_seconds=7,
                                         link_url="https://example.com/", is_active=True))
            await AdPlacementService(session).save_settings({"version": 2, "placements": {
                place: {"daily_cap": 0} for place in ("lesson_end", "screen_center")}})
            await session.commit()
        await self.policy(enabled=True)
        await self.shop(product(NOTEBOOK, ["characters", "hsk1"]))
        await self.wrong("character", "你", 4)
        await self.wrong("character", "好", 2)
        await self.wrong("character", "我", 1)

    async def asyncTearDown(self):
        await doors.OfferTransportTests.asyncTearDown(self)

    async def put(self, key, value):
        async with self.sessions() as session:
            await BotSettingRepository(session).set(key, json.dumps(value))
            await session.commit()

    async def policy(self, **change):
        await self.put(SHOP_RECOMMENDATION_POLICY_KEY, {**DEFAULTS, **change})

    async def shop(self, *offers, age_hours=1):
        await self.put(SNAPSHOT_KEY, {"revision": "r1", "offers": list(offers),
                                      "generated_at": int((self.now - timedelta(hours=age_hours)).timestamp())})

    async def wrong(self, category, zh, count, *, first=3, last=0, status="active", **payload):
        async with self.sessions() as session:
            session.add(CourseMistakeTarget(
                user_id=1, category=category, kind="word", target_key=f"{category}:{zh}", zh=zh, level="hsk1",
                payload_json=json.dumps(payload, ensure_ascii=False), status=status, wrong_count=count,
                first_seen_at=self.now - timedelta(days=first), last_seen_at=self.now - timedelta(days=last)))
            await session.commit()

    async def words(self):
        for zh, pinyin, meaning in (("学习", "xuéxí", "o'qimoq; o'rganmoq"), ("时间", "shíjiān", "vaqt"),
                                    ("朋友", "péngyou", "do'st"), ("天气", "tiānqì", "")):
            await self.wrong("word", zh, 3, pinyin=pinyin, meaning={"uz": meaning})

    async def ask(self, host="pwa", *, offers=1, country="TJ", place="lesson_end", **headers):
        path, name = {"telegram": ("", "placement"), "pwa": ("/pwa", "placement")}.get(host, ("/android", "slot"))
        query = f"?{name}={place}" + (f"&offers={offers}" if offers else "")
        if path == "/android":
            query += f"&channel={'play' if host == 'android_play' else 'direct'}"
        response = await self.client.get(f"/api/v3{path}/ad{query}", headers={
            **self.headers("android" if path == "/android" else host), **({"X-Country": country} if country else {}), **headers})
        return response.json() if response.status_code == 200 else {"error": response.status_code}

    async def tell(self, host="pwa", **body):
        path = {"telegram": "", "pwa": "/pwa"}.get(host, "/android")
        response = await self.client.post(f"/api/v3{path}/ad/view", headers=self.headers(host),
                                          json={"placement": "lesson_end", **body})
        return response.status_code, response.json()

    async def views(self):
        async with self.sessions() as session:
            return list((await session.scalars(select(CourseAdView).order_by(CourseAdView.id))).all())

    # ---- what comes

    async def test_every_host_gets_the_shop_first_with_the_learners_own_character(self):
        for host in ("telegram", "pwa", "android"):
            with self.subTest(host=host):
                answer = await self.ask(host)
                offer = answer["offer"]
                self.assertEqual((f"laklak:{NOTEBOOK}", f"{NOTEBOOK} uz", "25", PAGE[NOTEBOOK], "Do'konda ko'rish"), (
                    offer["ref"], offer["title"], offer["price"], offer["link_url"], offer["button"]))
                self.assertEqual("«你»da 4 marta adashdingiz", offer["scene"]["say"])
                self.assertFalse(answer.get("ad") or answer.get("ads"), "one thing at a time")
        self.assertEqual([], await self.views(), "nothing is counted before it is seen")

    async def test_the_words_that_slip_away_choose_the_cards(self):
        await self.words()
        await self.shop(product(NOTEBOOK, ["characters"]), product(CARDS, ["vocabulary", "hsk1"]))
        offer = (await self.ask())["offer"]
        self.assertEqual(f"laklak:{CARDS}", offer["ref"], "four words weigh more than three characters")
        text = json.dumps(offer["scene"], ensure_ascii=False)
        for expected in ("学习", "xuéxí", "o'qimoq", "朋友"):
            self.assertIn(expected, text)
        self.assertNotIn("o'rganmoq", text, "only the first meaning fits a card")

    async def test_the_button_opens_the_seller_of_the_product_and_nobody_else(self):
        mine = f"{bridge.SHOP_ORIGIN}/p/notebook"
        await self.policy(enabled=True, china_preorder_enabled=True)
        for language, button in (("uz", "Do'konda ko'rish"), ("ru", "Посмотреть в магазине"), ("tj", "Дидан дар мағоза")):
            async with self.sessions() as session:
                (await session.get(User, 1)).language = language
                await session.commit()
            for host in ("telegram", "pwa", "android"):
                for source, url in (("laklak", PAGE[NOTEBOOK]), ("china_preorder", mine)):
                    with self.subTest(language=language, host=host, source=source):
                        await self.shop(product(NOTEBOOK, ["characters"], source=source, url=url))
                        offer = (await self.ask(host))["offer"]
                        self.assertEqual((url, button, source == "china_preorder"),
                                         (offer["link_url"], offer["button"], offer["preorder"]))
        # An address of the other seller is no address: better no card than a button that lies.
        for source, url in (("laklak", mine), ("china_preorder", PAGE[NOTEBOOK]), ("china_preorder", "https://other.example/p/1")):
            with self.subTest(source=source, url=url):
                await self.shop(product(NOTEBOOK, ["characters"], source=source, url=url))
                await self.ordinary()

    # ---- when it does not come, an ordinary ad does

    async def ordinary(self, **asked):
        answer = await self.ask(**asked)
        self.assertIsNone(answer["offer"])
        self.assertEqual(5, (answer.get("ad") or answer["ads"][0])["id"])

    async def test_an_older_app_and_google_play_get_an_ordinary_ad(self):
        for host in ("telegram", "pwa", "android"):
            await self.ordinary(host=host, offers=0)
        await self.ordinary(host="android_play")
        await self.ordinary(place="screen_center")

    async def test_a_doubt_means_no_card(self):
        await self.ordinary(country=None)
        await self.ordinary(country="UZ")
        await self.policy(enabled=False)
        await self.ordinary()
        await self.policy(enabled=True)
        for offers in ([], [product(NOTEBOOK, ["characters"], available=False)], [product("prd_other", ["characters"])],
                       [product(NOTEBOOK, ["characters"], photo_url=None)], [product(NOTEBOOK, ["characters"], price_tjs_minor=None)],
                       [product(NOTEBOOK, ["characters", "hsk4"])], [product(NOTEBOOK, ["grammar"])],
                       [product(NOTEBOOK, ["characters"], titles={"uz": None, "ru": "R", "tj": "T"})]):
            with self.subTest(offers=offers):
                await self.shop(*offers)
                await self.ordinary()
        await self.shop(product(NOTEBOOK, ["characters"]), age_hours=30)
        await self.ordinary()

    async def test_one_day_of_mistakes_or_old_ones_prove_nothing(self):
        async with self.sessions() as session:
            for row in await session.scalars(select(CourseMistakeTarget)):
                row.first_seen_at = row.last_seen_at = self.now
            await session.commit()
        await self.ordinary()
        async with self.sessions() as session:
            for row in await session.scalars(select(CourseMistakeTarget)):
                row.first_seen_at, row.last_seen_at = self.now - timedelta(days=60), self.now - timedelta(days=40)
            await session.commit()
        await self.ordinary()

    async def test_a_new_account_and_a_paying_learner(self):
        async with self.sessions() as session:
            (await session.get(User, 1)).created_at = self.now - timedelta(hours=20)
            await session.commit()
        await self.ordinary()
        async with self.sessions() as session:
            learner = await session.get(User, 1)
            learner.created_at, learner.status = self.now - timedelta(days=9), "active"
            learner.payment_status, learner.end_date = "approved", self.now + timedelta(days=9)
            await session.commit()
        answer = await self.ask()
        self.assertEqual((None, None), (answer["offer"], answer["ad"]))
        self.assertGreater(datetime.fromisoformat(answer["again_at"]), self.now + timedelta(hours=5))

    async def test_a_failure_of_the_advice_never_costs_the_ordinary_ad(self):
        with patch.object(shop_advice, "difficulties", AsyncMock(side_effect=RuntimeError("x"))):
            with self.assertLogs("app.services.ad_placement_service", "ERROR"):
                await self.ordinary()

    async def test_a_listed_account_tries_it_after_every_lesson_and_nobody_else_does(self):
        await self.policy(enabled=False)
        async with self.sessions() as session:
            learner = await session.get(User, 1)
            learner.status, learner.payment_status, learner.end_date = "active", "approved", self.now + timedelta(days=900)
            await session.commit()
        self.settings.SHOP_ADVICE_TRIAL_IDS = "3, 11"
        self.assertIsNone((await self.ask())["offer"], "another number is not this account")
        self.settings.SHOP_ADVICE_TRIAL_IDS = "3, 1"
        for host in ("telegram", "pwa", "android"):
            with self.subTest(host=host):
                offer = (await self.ask(host))["offer"]
                self.assertEqual(f"laklak:{NOTEBOOK}", offer["ref"])
                self.assertEqual(200, (await self.tell(host, offer=offer["ref"]))[0], "each showing is recorded as usual")
        self.assertIsNone((await self.ask(place="screen_center"))["offer"])
        # One mistake is enough and the owner may be anywhere; what it shows stays real.
        async with self.sessions() as session:
            for row in (await session.scalars(select(CourseMistakeTarget).where(CourseMistakeTarget.zh != "你"))).all():
                await session.delete(row)
            await session.commit()
        self.assertEqual("«你»da 4 marta adashdingiz", (await self.ask(country=None))["offer"]["scene"]["say"])
        await self.shop(product(NOTEBOOK, ["characters"]), age_hours=30)
        quiet = {"offer": None, "ad": None, "again_at": None}
        answer = await self.ask()
        self.assertEqual(quiet, {key: answer[key] for key in quiet}, "an old catalogue shows nothing, and the phone asks again")

    # ---- pauses and the record

    async def test_the_pauses_run_from_the_moment_it_is_seen_on_every_device(self):
        ref = (await self.ask())["offer"]["ref"]
        status, told = await self.tell(offer=ref, lesson_order=4)
        self.assertEqual((200, True), (status, told["ok"]))
        self.assertEqual(told["view_id"], (await self.tell(offer=ref))[1]["view_id"], "a retry is the same view")
        await self.ordinary(host="telegram")
        await self.ordinary(host="android")
        for days, comes in ((2, False), (4, False), (8, True)):
            async with self.sessions() as session:
                (await session.get(CourseAdView, told["view_id"])).created_at = self.now - timedelta(days=days)
                await session.commit()
            with self.subTest(days=days):
                self.assertEqual(comes, (await self.ask())["offer"] is not None)

    async def test_the_answer_is_kept_once_and_only_for_its_owner(self):
        view = (await self.tell(offer=f"laklak:{NOTEBOOK}"))[1]["view_id"]
        self.assertEqual((200, {"ok": True}), await self.tell(view_id=view, watched_seconds=9, action="link"))
        await self.tell(view_id=view, watched_seconds=2, action="other")
        row = (await self.views())[0]
        self.assertEqual((None, f"laklak:{NOTEBOOK}", "link", 9, "pwa", "lesson_end"),
                         (row.ad_id, row.offer_ref, row.action, row.watched_seconds, row.client, row.placement))
        async with self.sessions() as session:
            self.assertFalse(await shop_advice.record_answer(
                session, SimpleNamespace(id=77, telegram_id=77), view_id=view, watched_seconds=1, action="link"))
        for wrong in ({"offer": "laklak:prd_other"}, {"offer": "shop"}, {"offer": 5}, {"view_id": 999}):
            self.assertIn((await self.tell(**wrong))[0], (404, 409), wrong)

    async def test_the_card_uses_the_days_number_of_the_place(self):
        async with self.sessions() as session:
            await AdPlacementService(session).save_settings({"version": 2, "placements": {"lesson_end": {"daily_cap": 1}}})
            await session.commit()
        await self.tell(offer=(await self.ask())["offer"]["ref"])
        answer = await self.ask("telegram")
        self.assertEqual((None, None), (answer["offer"], answer["ad"]))
        self.assertGreater(datetime.fromisoformat(answer["again_at"]), self.now)
        self.assertEqual([], (await self.ask("android"))["ads"], "an empty answer with a time, not an error")
        self.assertEqual({"error": 404}, await self.ask("android", offers=0))

    async def test_the_admin_sees_the_shop_apart_from_the_ads(self):
        view = (await self.tell(offer=f"laklak:{NOTEBOOK}"))[1]["view_id"]
        await self.tell(view_id=view, watched_seconds=5, action="link")
        for host, action in (("pwa", "link"), ("telegram", None)):
            self.assertEqual(200, (await self.tell(host, ad_id=5, watched_seconds=9, action=action))[0])
        async with self.sessions() as session:
            stats = (await AdPlacementService(session).view_stats())["placements"]
        self.assertEqual({"views": 1, "completed": 1, "opened": 1}, stats["shop"]["pwa"])
        self.assertEqual({"views": 1, "completed": 1, "opened": 1}, stats["lesson_end"]["pwa"])
        self.assertEqual({"views": 1, "completed": 1, "opened": 0}, stats["lesson_end"]["miniapp"])

    # ---- where the learner is

    async def test_every_sign_of_tajikistan_the_product_holds_is_used(self):
        async def place(language, currency, **headers):
            learner = SimpleNamespace(language=language, subscription_currency=currency)
            return shop_advice.learner_place(SimpleNamespace(headers=headers), self.settings, learner)

        zone = {"X-HSK-Time-Zone": "Etc/GMT-5"}
        for expected, asked in (
            ("TJ", ("uz", None, {"X-HSK-Time-Zone": "Asia/Dushanbe"})), ("TJ", ("tj", None, zone)), ("TJ", ("ru", "TJS", zone)),
            (None, ("ru", None, zone)), (None, ("uz", "UZS", zone)), ("TJ", ("ru", "TJS", {})), (None, ("tj", None, {})),
            ("UZ", ("tj", "TJS", {"X-Country": "UZ"})),
        ):
            with self.subTest(asked=asked):
                self.assertEqual(expected, await place(asked[0], asked[1], **asked[2]))

    async def test_a_picture_is_kept_by_the_phone_for_good(self):
        layer = (await self.ask())["offer"]["scene"]["layers"][0]
        response = await self.client.get(layer["url"])
        self.assertEqual((200, "image/webp"), (response.status_code, response.headers["content-type"]))
        self.assertIn("immutable", response.headers["cache-control"])
        self.assertEqual(404, (await self.client.get("/shop-scenes/0000000000000000/notebook.webp")).status_code)

    def test_the_price_is_written_as_people_read_it(self):
        self.assertEqual(["25", "25,50", "0,99"], [shop_advice.price(minor) for minor in (2500, 2550, 99)])


if __name__ == "__main__":
    unittest.main()
