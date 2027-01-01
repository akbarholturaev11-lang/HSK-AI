"""Reviewed public copy. Never derive marketing claims from user statistics."""

from datetime import date
import re
from urllib.parse import urlsplit

DOWNLOAD_PATH = "/download"

# Browser return for the Shop customer issuer, not a learner or marketing page.
SHOP_TELEGRAM_RETURN = {
    "uz": {
        "title": "Telegram orqali kirish",
        "pending": "Kirish tasdiqlanmoqda…",
        "opening": "Shop ochilmoqda…",
        "owner_mismatch": "Bu Telegram hisobi faol HSK AI hisobingizga tegishli emas. Mos Telegram hisobidan foydalaning yoki eski hisobdan chiqib, Shop’da qayta kiring.",
        "owner_collision": "Hisobni aniqlab bo‘lmadi. Shop’ga qayting yoki yordam xizmatiga murojaat qiling.",
        "retry": "Kirish yakunlanmadi. Shop’ni kirishni boshlagan brauzeringizda ochib, qayta urinib ko‘ring.",
        "back": "Shop’ga qaytish",
    },
    "ru": {
        "title": "Вход через Telegram",
        "pending": "Подтверждаем вход…",
        "opening": "Открываем Shop…",
        "owner_mismatch": "Этот Telegram не связан с активным аккаунтом HSK AI. Используйте подходящий Telegram или выйдите из прежнего аккаунта и войдите в Shop заново.",
        "owner_collision": "Не удалось определить аккаунт. Вернитесь в Shop или обратитесь в поддержку.",
        "retry": "Вход не завершён. Откройте Shop в браузере, где вы начали вход, и попробуйте ещё раз.",
        "back": "Вернуться в Shop",
    },
    "tj": {
        "title": "Воридшавӣ тавассути Telegram",
        "pending": "Воридшавӣ тасдиқ мешавад…",
        "opening": "Shop кушода мешавад…",
        "owner_mismatch": "Ин Telegram ба ҳисоби фаъоли HSK AI тааллуқ надорад. Telegram-и мувофиқро истифода баред ё аз ҳисоби пешина баромада, ба Shop аз нав ворид шавед.",
        "owner_collision": "Муайян кардани ҳисоб муяссар нашуд. Ба Shop баргардед ё ба дастгирӣ муроҷиат кунед.",
        "retry": "Воридшавӣ анҷом нашуд. Shop-ро дар браузере, ки воридшавиро оғоз кардед, кушоед ва аз нав кӯшиш кунед.",
        "back": "Бозгашт ба Shop",
    },
}

# Legal notices are kept outside PAGES so they are not treated as marketing pages.
AUTOMATIC_DIAGNOSTICS_DISCLOSURE = (
    "When enabled, Android and our browser apps automatically send technical error reports "
    "to help us fix failures. These reports contain codes, app version and timing, and "
    "are linked to your signed-in account. For an error in our browser apps they can also name "
    "the error type and the place in our own app code where it happened. "
    "They do not include your messages, lesson answers, "
    "audio, screenshots or payment details. After 30 days, account-linked reports no longer count "
    "toward affected-account totals. Scheduled cleanup then deletes the reports. Service interruptions "
    "or a backlog can delay deletion. Deleting your account also removes its reports. We do not share them "
    "with advertisers or other third parties for their own use; our hosting providers process them to operate HSK AI."
)

# /privacy shows it while course friends is open to everyone (openspec/changes/course-friends).
FRIENDS_DISCLOSURE = """<h2 id="friends">Friends and younger learners</h2>
<p>Friends is optional. Another learner becomes your friend only after both of you agree. A friend sees your name, avatar, streak, weekly XP and whether you studied today. Friendship does not show them your email address, Telegram account or payments. The weekly rating is separate: it shows every learner a name, avatar, XP, level and Pro mark, and in the Telegram Mini App also a Telegram username if there is one. Two friends can also agree to share one weekly goal: each then sees the XP the other earns towards it and can send them one ready-made reminder a day, never a text of their own. The shared goal and these reminders each have their own switch. You can remove or block a person, or switch Friends off, at any time. A person you blocked can no longer send you requests or challenges and is not told about it.</p>
<p>We protect learners who are under 13 or under the age of digital consent in their country. If your Telegram profile shows our bot your date of birth, we use it only to work out your age, and we take the country from your device's time zone. If we do not know your age, we ask for your year of birth once, when you first add someone from the rating or when someone from there asks you. You can close the question; until you answer, only those two things wait. We do not keep the date or year itself; we keep the time of the check and whether the protection applies and, for a protected learner, the month when it ends. Other learners never see any of this. If a learner has not told us their age, we do not know that they are younger.</p>
<p>A protected learner can be added only with their exact invite code or link and is not suggested to anyone, and HSK AI gives other learners no way to write to them. In the rating and in challenges other learners see a different first name; the learner's own name is shown only to friends and to people connected with them by an invitation or a code. A learner, parent or guardian can ask us through support to correct this or to delete the account.</p>
"""

GOOGLE_SIGNIN_PRIVACY_PAGES = {
    "/privacy/google-sign-in/uz/": {
        "lang": "uz",
        "title": "Google bilan kirish maxfiyligi — HSK AI",
        "description": "HSK AI Google bilan kirishida qaysi ma’lumotlar ishlatilishi haqida maxfiylik eslatmasi.",
        "updated": "17 oktyabr 2026",
        "h1": "Google bilan kirish: maxfiylik eslatmasi",
        "intro": "Bu eslatma HSK AI’da Google bilan kirish yoki Google hisobini mavjud HSK AI hisobiga ulash uchun qo‘llanadi.",
        "sections": [
            ("Qaysi ma’lumot ishlatiladi", "Google tasdiqlagan hisob identifikatori, email manzili, email tasdiqlanganligi holati va profil nomi olinadi. Bu ma’lumot Google bilan kirish va qaysi HSK AI hisobiga bog‘langanini ko‘rsatish uchun kerak."),
            ("Hisob qanday yaratiladi va bog‘lanadi", "Google orqali birinchi tasdiqlangan kirishda HSK AI hisobi yaratiladi; Telegram talab qilinmaydi. Shu Google hisobi bilan qayta kirish mavjud HSK AI hisobini ochadi. Boshqa kirish usulini mavjud hisobga ulash uchun avval o‘sha HSK AI hisobiga kirib, profildan ulashni boshlang. Email manzili hisoblarni birlashtirish uchun ishlatilmaydi."),
            ("Nima saqlanadi", "Google hisobining barqaror identifikatori kalitli HMAC ko‘rinishida saqlanadi. Bog‘langan hisob uchun email, email tasdiqlanganligi, profil nomi hamda ulash va oxirgi kirish vaqtlari saqlanishi mumkin."),
            ("Tokenlar va tashqi xizmatlar", "Google access va refresh tokenlari saqlanmaydi; HSK AI foydalanuvchi nomidan Google API’lariga murojaat qilmaydi. Google autentifikatsiyasi Google orqali, ilova esa HSK AI texnik infratuzilmasi orqali qayta ishlanadi."),
            ("Sizning tanlovingiz", "Google bilan kirishdan foydalanmaslik mumkin. Hisobda boshqa kirish usuli qolsa, bog‘lanishni HSK AI profilidagi Sozlamalar → Kirish usullari orqali uzish mumkin; bu boshqa qurilmalardagi sessiyalarni ham yakunlaydi. Hisobni o‘chirish so‘rovini ilovada yoki /account-deletion sahifasida yuborish mumkin. Savollar uchun ilovadagi yordam bo‘limidan foydalaning."),
        ],
    },
    "/privacy/google-sign-in/ru/": {
        "lang": "ru",
        "title": "Конфиденциальность входа через Google — HSK AI",
        "description": "Уведомление HSK AI о данных, используемых при входе через Google.",
        "updated": "17 октября 2026",
        "h1": "Вход через Google: конфиденциальность",
        "intro": "Это уведомление относится к входу через Google в HSK AI и к привязке Google-аккаунта к существующему аккаунту HSK AI.",
        "sections": [
            ("Какие данные используются", "Мы получаем подтверждённые Google идентификатор аккаунта, email, статус подтверждения email и имя профиля. Эти данные нужны для входа через Google и отображения связанного аккаунта HSK AI."),
            ("Как создаётся и связывается аккаунт", "При первом подтверждённом входе через Google создаётся аккаунт HSK AI; Telegram не требуется. Повторный вход с тем же Google открывает существующий аккаунт HSK AI. Чтобы добавить способ входа, сначала войдите в нужный аккаунт HSK AI и начните привязку из профиля. Email не используется для объединения аккаунтов."),
            ("Что хранится", "Стабильный идентификатор Google-аккаунта хранится в виде HMAC с секретным ключом. Для привязанного аккаунта могут храниться email, статус его подтверждения, имя профиля, а также время привязки и последнего входа."),
            ("Токены и внешние сервисы", "Google access- и refresh-токены не хранятся; HSK AI не обращается к Google API от имени пользователя. Аутентификация проходит через Google, а работа приложения обрабатывается технической инфраструктурой HSK AI."),
            ("Ваш выбор", "Вход через Google необязателен. Связь можно отключить в HSK AI: Профиль → Настройки → Способы входа, если остаётся другой способ входа; это завершит сессии на других устройствах. Запрос на удаление доступен в приложении и на /account-deletion. По вопросам используйте раздел поддержки в приложении."),
        ],
    },
    "/privacy/google-sign-in/tj/": {
        "lang": "tg",
        "title": "Махфияти воридшавӣ бо Google — HSK AI",
        "description": "Огоҳиномаи HSK AI дар бораи маълумоте, ки ҳангоми воридшавӣ бо Google истифода мешавад.",
        "updated": "17 октябри 2026",
        "h1": "Воридшавӣ бо Google: махфият",
        "intro": "Ин огоҳинома барои воридшавӣ бо Google ба HSK AI ва пайваст кардани ҳисоби Google ба ҳисоби мавҷудаи HSK AI мебошад.",
        "sections": [
            ("Кадом маълумот истифода мешавад", "Мо шиносномаи тасдиқшудаи ҳисоби Google, email, ҳолати тасдиқи email ва номи профилро мегирем. Ин маълумот барои воридшавӣ бо Google ва нишон додани ҳисоби пайвастшудаи HSK AI лозим аст."),
            ("Ҳисоб чӣ гуна сохта ва пайваст мешавад", "Ҳангоми воридшавии аввалини тасдиқшуда бо Google ҳисоби HSK AI сохта мешавад; Telegram лозим нест. Воридшавии такрорӣ бо ҳамон Google ҳисоби мавҷударо мекушояд. Барои илова кардани роҳи воридшавӣ аввал ба ҳисоби лозимаи HSK AI ворид шавед ва пайвасткуниро аз профил оғоз кунед. Email барои якҷо кардани ҳисобҳо истифода намешавад."),
            ("Чӣ нигоҳ дошта мешавад", "Шиносномаи доимии ҳисоби Google ба шакли HMAC бо калиди махфӣ нигоҳ дошта мешавад. Барои ҳисоби пайвастшуда email, ҳолати тасдиқи он, номи профил ва вақти пайвастшавӣ ё воридшавии охирин нигоҳ дошта шуда метавонанд."),
            ("Токенҳо ва хизматрасониҳои беруна", "Google access ва refresh token-ҳо нигоҳ дошта намешаванд; HSK AI аз номи корбар ба Google API муроҷиат намекунад. Тасдиқи шахсият тавассути Google ва кори барнома тавассути инфрасохтори техникии HSK AI анҷом меёбад."),
            ("Интихоби шумо", "Воридшавӣ бо Google ҳатмӣ нест. Агар роҳи дигари воридшавӣ боқӣ монад, пайвастро аз Профил → Танзимот → Роҳҳои воридшавӣ ҷудо кардан мумкин аст; ин сессияҳоро дар дастгоҳҳои дигар ҳам анҷом медиҳад. Дархости ҳазф дар барнома ё /account-deletion дастрас аст. Барои саволҳо бахши ёрии барномаро истифода баред."),
        ],
    },
}

# The unlocalized legal URL is Russian by default; Uzbek has its own locale URL.
GOOGLE_SIGNIN_PRIVACY_PAGES["/privacy/google-sign-in/"] = dict(
    GOOGLE_SIGNIN_PRIVACY_PAGES["/privacy/google-sign-in/ru/"]
)

PAGES = {
    "/": {
        "lang": "ru", "title": "HSK AI — официальный сайт приложения для изучения китайского языка",
        "description": "HSK AI — официальный сайт приложения: уроки китайского HSK 1–4 и HSK 3.0, разговор с AI, словарь, тесты и видео. Android, компьютер, браузер и Telegram.",
        "h1": "HSK AI — изучайте китайский язык с курсами и AI",
        "intro": "Китайский по уровням HSK 1–4 с объяснениями на русском, узбекском и таджикском. Откройте страницу загрузки и начните первый доступный урок.",
        "sections": [
            ("Изучайте китайский с HSK AI", "Обучение организовано по уровням HSK 1–4: лексика, грамматика, диалоги и проверочные упражнения. Прогресс сохраняется в едином аккаунте HSK AI."),
            ("Словарь, тесты и AI-помощник", "Повторяйте слова, тренируйте произношение, задавайте вопросы AI и проверяйте понимание китайских предложений. Ответы AI могут содержать ошибки."),
            ("На телефоне, компьютере и в Telegram", "Используйте HSK AI на Android, macOS или Windows, в браузере телефона или компьютера, как веб-приложение PWA на iPhone или в Telegram Mini App. Способы входа и оплаты зависят от версии."),
            ("Официальный сайт HSK AI", "Именно hskai.app — официальный адрес приложения HSK AI. Это самостоятельный образовательный продукт, а не сайт экзаменационного центра HSK. Здесь доступны загрузки, руководство, поддержка, политика конфиденциальности и удаление аккаунта."),
        ],
    },
    "/tj/": {
        "lang": "tg", "title": "HSK AI — омӯзиши забони чинӣ ба тоҷикӣ",
        "description": "HSK AI — омӯзиши чинӣ ба тоҷикӣ: дарсҳои HSK 1–4 ва HSK 3.0, сӯҳбат бо AI, луғат, тестҳо ва видео. Android, компютер, браузер ва Telegram.",
        "h1": "HSK AI — забони чиниро ба тоҷикӣ омӯзед",
        "intro": "Забони чиниро аз рӯйи сатҳҳои HSK бо шарҳи тоҷикӣ, ӯзбекӣ ё русӣ омӯзед. Саҳифаи боргириро кушоед ва дарси аввали дастрасро оғоз кунед.",
        "sections": [
            ("Курсҳои HSK 1–4", "Курсҳо калима, грамматика ва гуфтугӯро бо машқ мепайванданд. Дар HSK 1 аз ибораҳои сода оғоз кунед; барои идомаи омӯзиш маводи HSK 2, HSK 3 ва HSK 4 мавҷуд аст. Пешрафти дарсҳо дар барнома нишон дода мешавад."),
            ("AI барои фаҳмидани дарс", "Дар саволу ҷавоб аз AI шарҳи калима ё ҷумла пурсед. Барои талаффуз намунаи овозиро гӯш кунед ва такрор намоед; дар машқи овозӣ гуфтугӯ кунед. AI метавонад хато кунад: ҷавоби шубҳанокро бо маводи дарс ё омӯзгор санҷед."),
            ("Санҷиш ва такрор", "Тестҳо, луғат ва бахши хатоҳо барои мустаҳкам кардани мавод ҳастанд. Танҳо тарҷумаро аз ёд накунед: калимаро дар ҷумла истифода баред ва рӯзи дигар бе нигоҳ кардан ба ҷавоб такрор кунед."),
            ("Чӣ тавр оғоз кардан мумкин аст?", "Дар Android HSK AI-ро аз Google Play ё саҳифаи боргирӣ насб кунед, дар компютер — барномаи macOS ё Windows, дар iPhone — PWA барои iPhone. Бе насб ҳам мешавад: тугмаи «Ройгон оғоз кардан» HSK AI-ро дар браузери телефон ё компютер мекушояд. Telegram Mini App низ дастрас аст. Ворид шавед ва дарси аввали дастрасро кушоед."),
        ],
    },
    "/ru/": {
        "lang": "ru", "title": "HSK AI — китайский язык и курсы HSK",
        "description": "Китайский по курсам HSK 1–4 и HSK 3.0: уроки, живой разговор с AI, словарь, тесты и повторение ошибок. Объяснения на русском, узбекском и таджикском.",
        "h1": "HSK AI — учите китайский шаг за шагом",
        "intro": "Изучайте китайский по уровням HSK с объяснениями на русском, узбекском и таджикском. Откройте страницу загрузки и начните первый доступный урок.",
        "sections": [
            ("Курсы HSK 1–4", "Последовательные уроки HSK 1–4 объединяют лексику, грамматику, диалоги и задания. Результаты обучения сохраняются в аккаунте HSK AI."),
            ("Читайте объяснения на своём языке", "Выберите русский, таджикский или узбекский. Иероглиф, пиньинь и перевод помогают прочитать новое слово, услышать его и проверить значение."),
            ("Практикуйтесь с AI и аудио", "Задавайте конкретные вопросы о словах и предложениях, слушайте образец произношения и сверяйте ответы с уроком."),
            ("Выберите способ обучения", "На Android установите HSK AI из Google Play или со страницы загрузки, на компьютер — приложение для macOS или Windows, на iPhone — PWA для iPhone. Можно ничего не устанавливать: кнопка «Начать бесплатно» открывает HSK AI в браузере телефона или компьютера. Telegram Mini App тоже доступен. Войдите и откройте первый доступный урок."),
        ],
    },
    "/uz/": {
        "lang": "uz", "title": "HSK AI — xitoy tili va HSK kurslari",
        "description": "HSK AI — xitoy tilini HSK 1–4 va HSK 3.0 darslari bilan o‘rganish: AI bilan suhbat, lug‘at, testlar va videolar. O‘zbek, rus va tojik tillarida.",
        "h1": "HSK AI — xitoy tilini bosqichma-bosqich o‘rganing",
        "intro": "Xitoy tilini HSK darajalari bo‘yicha o‘zbekcha, ruscha yoki tojikcha izohlar bilan o‘rganing. Yuklab olish sahifasini ochib, birinchi mavjud darsni boshlang.",
        "sections": [
            ("HSK 1–4 kurslari", "Bosqichma-bosqich HSK 1–4 darslari lug‘at, grammatika, dialog va mashqlarni birlashtiradi. O‘quv natijalari HSK AI hisobida saqlanadi."),
            ("Izohlarni o‘z tilingizda o‘qing", "O‘zbek, rus yoki tojik tilini tanlang. Iyeroglif, pinyin va tarjima yangi so‘zni o‘qish, tinglash va ma’nosini tekshirishga yordam beradi."),
            ("AI va audio bilan mashq qiling", "So‘z yoki gap haqida aniq savol bering, talaffuz namunasini tinglang va javobni dars bilan solishtiring."),
            ("O‘rganish usulini tanlang", "Android’ga HSK AI’ni Google Play’dan yoki yuklab olish sahifasidan o‘rnating, kompyuterga — macOS yoki Windows ilovasini, iPhone’da esa iPhone uchun PWA’ni oching. Hech narsa o‘rnatmasangiz ham bo‘ladi: «Bepul boshlash» tugmasi HSK AI’ni telefon yoki kompyuter brauzerida ochadi. Telegram Mini App ham bor. Hisobingizga kirib, birinchi mavjud darsni oching."),
        ],
    },
    "/tj/hsk/": {
        "lang": "tg", "title": "HSK ба тоҷикӣ: курсҳои HSK 1–4 — HSK AI",
        "description": "HSK ба тоҷикӣ: 118 дарси HSK 1–4 ва HSK 3.0 (N1–N3), луғат, грамматика ва тестҳо. Аз куҷо оғоз кардан ва чӣ гуна такрор кардан.",
        "h1": "HSK ба тоҷикӣ: роҳи омӯзиш аз дарс то машқ",
        "intro": "Дар HSK AI дарсҳои HSK 2.0 (сатҳҳои 1–4) ва маводи HSK 3.0 (N1–N3) мавҷуданд. Ин сатҳҳои барномаанд, на тавсифи расмии имтиҳон. Шартҳои дастрасиро дар барнома санҷед.",
        "sections": [
            ("HSK 1: асосҳоро мустаҳкам кунед", "Агар нав оғоз карда бошед, ба пинйин, оҳангҳо ва ҷумлаҳои кӯтоҳ диққат диҳед. Калимаи навро танҳо нахонед: онро гӯш кунед, такрор кунед ва бо маънояш пайваст намоед. Машқ: дӯстатон 对不起 — duìbuqǐ — мебахшед мегӯяд. Шумо чӣ мегӯед, то ӯро ором кунед? Ҷавоб: 没关系 — méi guānxi — ҳеҷ гап не. Ин ибораро баъд аз узрхоҳӣ истифода мебаранд."),
            ("HSK 2: аз калима ба ҷумла", "Пеш аз маводи нав санҷед, ки оё бе нигоҳ кардан ба тарҷума ҷумлаи сода сохта метавонед. Барои машқ як хабарро ба савол табдил диҳед, шахс ё вақтро иваз кунед ва фарқи маъноро шарҳ диҳед."),
            ("HSK 3: матнро бо маъно хонед", "Ҳангоми хондани гуфтугӯ аввал мавзӯъро фаҳмед, баъд калимаҳои ношиносро ҷудо кунед. Ҳар ҷумларо калима ба калима тарҷума накунед. Дар охир мазмунро бо чанд ҷумлаи кӯтоҳи худ бозгӯ кунед."),
            ("HSK 4: истифодаи дақиқтар", "Дар маводи HSK 4 ба интихоби калима ва робитаи ҷумлаҳо диққат диҳед. Ду ҷумлаи монандро муқоиса кунед: чаро дар яке ин калима муносиб аст? Барои ҷавоб аз мисолҳои дарс ва шарҳи AI истифода баред, сипас худатон мисол нависед."),
            ("Дар курсҳо чанд дарс ҳаст?", "Дар HSK 1 ва HSK 2 — 15-дарсӣ, дар HSK 3 ва HSK 4 — 20-дарсӣ, ҳамагӣ 70 дарс. Дар HSK 3.0 сатҳҳои N1 ва N2 — 15-дарсӣ, N3 — 18 дарс: боз 48 дарс ва 970 калима. Ҳар дарс ба қисмҳои кӯтоҳ тақсим шудааст. HSK 3.0 ба обуна дохил нест: он бо пардохти якдафъаинаи алоҳида барои ҳамеша кушода мешавад."),
            ("Санҷиши дарсӣ ва муайян кардани сатҳи HSK", "Аввал маводи дирӯзаро аз хотир такрор кунед, баъд дарсро гузаред ва хатоҳоро таҳлил кунед. Барои HSK 1–4 тестҳои машқии вақтдор ҳам ҳастанд: шунидан, хондан ва аз HSK 3 сар карда навиштан. Санҷиши муайян кардани сатҳ тақрибан панҷ дақиқа мегирад ва нишон медиҳад, ки аз куҷо оғоз кунед. Санҷиши дарсӣ ва муайян кардани сатҳ ҷойи имтиҳони расмии озмоишии HSK-ро намегиранд. Тестҳои формати HSK 3.0 ҳоло омода мешаванд."),
            ("Луғати забони хитоӣ ба тоҷикӣ", "Дар луғати HSK AI зиёда аз 1600 калимаи HSK 2.0 ва HSK 3.0 бо пинйин ва тарҷумаи тоҷикӣ ҳаст. Онҳоро аз рӯи маъно, пинйин ё иероглиф ҷустуҷӯ кунед. Намуна: 你好 — nǐ hǎo — салом; 谢谢 — xièxie — раҳмат. Луғати пурра дар худи барнома дастрас аст; дар ин саҳифа танҳо намунаҳо оварда шудаанд."),
            ("Курсро дар куҷо кушоем?", "HSK AI-ро барои Android, macOS ё Windows аз саҳифаи боргирӣ гиред, PWA барои iPhone ё Telegram Mini App-ро истифода баред, ё онро бе насб дар браузер кушоед. HSK AI тоҷикӣ, русӣ ва ӯзбекиро дастгирӣ мекунад. Шартҳои дастрасӣ дар барнома нишон дода мешаванд."),
        ],
    },
    "/tj/learn-chinese/": {
        "lang": "tg", "title": "Омӯзиши забони чинӣ аз сифр ба тоҷикӣ — HSK AI",
        "description": "Забони чиниро аз сифр оғоз кунед: пинйин, оҳангҳо, иероглиф ва ҷумлаи аввал. Роҳнамои кӯтоҳи тоҷикӣ бо намуна ва машқи мустақилона.",
        "h1": "Забони чиниро аз сифр чӣ гуна омӯзем?",
        "intro": "Дар оғоз се чизро якҷо омӯзед: садо, шакли иероглиф ва маъно. HSK AI — платформаи AI барои омӯзандагони тоҷикзабон — барои ин кор курсҳои HSK 1–4 ва машқҳоро пешниҳод мекунад. Дар Android, PWA барои iPhone, компютер ва Telegram Mini App омӯзед.",
        "sections": [
            ("Алифбои забони хитоӣ: пинйин ва иероглиф", "Навишти чинӣ аз алифбои одии ҳарфӣ иборат нест: дар он иероглифҳо истифода мешаванд. Пинйин навишти талаффуз бо ҳарфҳои лотинӣ аст. Он тарҷума нест ва талаффузаш ҳамеша ба хондани ҳарфи лотинӣ дар тоҷикӣ монанд нест. Намунаи овозиро гӯш кунед ва баъд аз рӯйи пинйин такрор намоед."),
            ("Оҳанг ҷузъи калима аст", "Дар чинии мандарин чор оҳанги асосӣ ва оҳанги бетараф ҳаст. Масалан, 妈 — mā — модар; 马 — mǎ — асп. Оҳанги якум баланду ҳамвор аст; оҳанги сеюм ҳангоми алоҳида гуфтан паст шуда, боз боло меравад. Аломати болои садонокро нодида нагиред. Аввал ҳар калимаро ҷудо, баъд дар ҷумла гӯш кунед."),
            ("Иероглиф, пинйин ва маъно", "Барои ҳар калима се сутун созед: иероглиф, пинйин, маънои тоҷикӣ. Як сутунро пӯшонда, аз хотир ҷавоб диҳед. Агар танҳо пинйинро хонед, шинохтани худи иероглифро алоҳида машқ кунед."),
            ("Ҷумлаи аввалро тағйир диҳед", "Намуна: 我学中文。 — Wǒ xué Zhōngwén. — Ман забони чинӣ меомӯзам. Барои саволи «ҳа» ё «не» ҳиссачаи 吗 — ma-ро дар охири ҷумлаи хабарӣ илова кунед: 你学中文吗？ — Nǐ xué Zhōngwén ma? — Оё ту забони чинӣ меомӯзӣ? Санҷиш: барои «Ман забони чинӣ меомӯзам» кадом ҷонишин лозим аст — 我 (wǒ) ё 你 (nǐ)? Ҷавоб: 我 (wǒ) — ман; 你 (nǐ) — ту."),
            ("Машқи кӯтоҳи ҳаррӯза", "Пешниҳод: чанд дақиқа шунидан, як қисми дарс, баъд як ҷумлаи мустақилона. Рӯзи дигар аз хотир такрор кунед. Дар HSK AI барои навомӯзон дарси «Асосҳо аз сифр» ҳаст, баъд курс, луғат, тестҳо, машқи талаффуз ва навиштани иероглиф. Дар як рӯз чанд дақиқа хонданро худатон интихоб мекунед, нақшаи рӯз ба он мувофиқ мешавад. Русӣ ва ӯзбекӣ низ дастгирӣ мешаванд."),
            ("Барнома барои омӯзиши забони хитоӣ", "HSK AI як барномаи омӯзишӣ (илова) барои телефон ва компютер аст. Аз саҳифаи боргирӣ роҳи мувофиқро интихоб кунед ва дарси аввали дастрасро оғоз намоед."),
            ("Курси забони хитоӣ дар Душанбе — онлайн", "Агар дар Душанбе ё дигар шаҳри Тоҷикистон зиндагӣ кунед, метавонед бо HSK AI забони чиниро онлайн омӯзед. HSK AI барномаи омӯзишӣ аст, на маркази дарсҳои ҳузурӣ дар Душанбе."),
        ],
    },
    "/tj/ai-chinese-teacher/": {
        "lang": "tg", "title": "Ёрдамчии AI барои забони чинӣ ба тоҷикӣ — HSK AI",
        "description": "Аз AI барои омӯзиши чинӣ чӣ гуна истифода барем? Намунаи саволҳо ба тоҷикӣ, таҳлили ҷумла, машқи овозӣ ва санҷидани ҷавобҳои AI дар HSK AI.",
        "h1": "Ёрдамчии AI барои фаҳмидан ва машқ кардани чинӣ",
        "intro": "HSK AI омӯзиши пайдарпайро бо саволу ҷавоби AI мепайвандад. Барои омӯзандагони тоҷикзабон, бо дастгирии русӣ ва ӯзбекӣ. AI ба дарс кумак мекунад; ҷои омӯзгор ё санҷиши мустақили донишро пурра намегирад.",
        "sections": [
            ("Саволи мушаххас диҳед", "Намунаи савол: «我学中文。 — Wǒ xué Zhōngwén. — Ман забони чинӣ меомӯзам. Чаро калимаҳо бо ин тартибанд?» Намунаи шарҳи таҳриршуда: дар ҷумлаи сода аввал мубтадо, баъд феъл ва пуркунанда меоянд: 我 (wǒ) — мубтадо, 学 (xué) — феъл, 中文 (Zhōngwén) — пуркунанда. Ин тартиб барои ҳамин навъи ҷумла аст; ин ҷавоби зиндаи AI нест."),
            ("Аввал кӯшиши худро нишон диҳед", "Худатон ҷумла созед ва баъд пурсед: «Хатои ҷумлаам дар куҷост? Сабабро фаҳмон ва ба ман як машқи монанд деҳ». Бо ин роҳ шарҳ ба мушкили шумо дахл дорад. Ҷавоби тайёрро нусхабардорӣ накунед; ҷумлаи ислоҳшударо аз хотир нависед."),
            ("Овозро ба маъно пайваст кунед", "Дар сӯҳбати зинда бо AI нӯҳ мавзӯъ ҳаст: сӯҳбати озод, рӯзгор, тарабхона, дӯстон, мактаб, харид, сафар, кор ва машқи HSK. Пинйин ва тарҷумаро ҳар вақт фаъол ё хомӯш мекунед. Дар бахши талаффуз намунаро гӯш карда такрор мекунед: ҳар ҳиҷо ва оҳанг алоҳида баҳо дода мешавад. Баҳо ба овози шинохташуда такя мекунад ва баъзан хато шуданаш мумкин."),
            ("Ба хатоҳо баргардед", "Хатоҳое, ки AI дар сӯҳбат ислоҳ кардааст, дар бахши «Хатоҳои ман» нигоҳ дошта мешаванд. Он ҷо онҳо якҷо бо хатоҳои дарс ва тестҳо дар машқ бармегарданд."),
            ("Ҷавобро санҷед", "AI метавонад тарҷума, оҳанг ё қоидаи грамматикаро нодуруст шарҳ диҳад. Агар ҷавоб ба маводи дарс мувофиқ набошад, аз омӯзгор ё манбаи боэътимод санҷед. Хатои шинохти овозро ҳамеша хатои дониши худ ҳисоб накунед."),
            ("Ба курс баргардед", "Пас аз саволу ҷавоб як машқи мустақилона кунед. Дар HSK AI курсҳои HSK 1–4, луғат, тестҳо, такрор ва пешрафт мавҷуданд. Барои оғоз барномаи Android ё компютерро гиред, PWA барои iPhone ё Telegram Mini App-ро кушоед; лимит ва шартҳои дастрасӣ дар барнома нишон дода мешаванд."),
        ],
    },
}


def _page(lang, group, content_group, title, description, h1, intro, sections):
    return {
        "lang": lang,
        "translation_group": group,
        "content_group": content_group,
        "title": title,
        "description": description,
        "h1": h1,
        "intro": intro,
        "sections": sections,
    }


PAGES.update({
    "/uz/hsk/": _page(
        "uz", "hsk", "hsk",
        "HSK imtihoniga tayyorgarlik: HSK 1–4 — HSK AI",
        "HSK 1–4 va HSK 3.0 (N1–N3) ni o‘zbek tilida o‘rganish: 118 ta dars, lug‘at, grammatika va testlar. Android, iPhone uchun PWA, kompyuter va brauzerda.",
        "HSK 1–4 ni bosqichma-bosqich o‘rganing",
        "HSK AI’da HSK 2.0 (1–4-darajalar) va HSK 3.0 (N1–N3) materiallari mavjud. Bu ilovadagi kurslar, imtihonning rasmiy tavsifi emas. Kirish shartlarini ilovada tekshiring.",
        [
            ("HSK 1: asoslardan boshlang", "Pinyin, ohanglar va kundalik iboralarni o‘rganing. Mashq: do‘stingiz 对不起 — duìbuqǐ — kechirasiz, dedi. Uni tinchlantirish uchun nima deysiz? Javob: 没关系 — méi guānxi — hech gap emas. Bu ibora uzrga javoban ishlatiladi."),
            ("HSK 2: gap tuzishni mashq qiling", "Tanish so‘zlarni yangi vaziyatda ishlating. Gapdagi shaxs yoki vaqtni almashtirib, ma’no qanday o‘zgarishini tekshiring."),
            ("HSK 3: matnni mazmuni bilan o‘qing", "Avval dialogning umumiy mazmunini tushuning, so‘ng notanish so‘zlarni ajrating. Oxirida fikrni o‘z so‘zlaringiz bilan qayta ayting."),
            ("HSK 4: aniqroq ifoda qiling", "O‘xshash so‘z va gaplarni dars misollari bilan taqqoslang. AI izohidan yordam sifatida foydalaning va o‘zingiz yangi misol tuzing."),
            ("Kurslarda nechta dars bor?", "HSK 1 va HSK 2’da 15 tadan, HSK 3 va HSK 4’da 20 tadan — jami 70 ta dars. HSK 3.0 bo‘yicha N1 va N2’da 15 tadan, N3’da 18 ta — yana 48 ta dars va 970 ta so‘z. Har bir dars bir necha qisqa qismga bo‘lingan. HSK 3.0 obunaga kirmaydi: u bir martalik to‘lov bilan doimiy ochiladi."),
            ("HSK dars testlari va darajani aniqlash", "Darslarni ketma-ket o‘ting, dars testlarini bajaring va xatolarga qayting. HSK 1–4 uchun vaqt hisoblanadigan mashq testlari ham bor: tinglash, o‘qish, HSK 3’dan boshlab yozish. Darajani aniqlash testi taxminan besh daqiqa oladi va qayerdan boshlashni ko‘rsatadi. Dars testlari va daraja testi rasmiy HSK sinov imtihonining o‘rnini bosmaydi. HSK 3.0 formatidagi testlar hali tayyorlanmoqda."),
        ],
    ),
    "/ru/hsk/": _page(
        "ru", "hsk", "hsk",
        "Подготовка к HSK: уровни 1–4 — HSK AI",
        "Курсы HSK 1–4 и HSK 3.0 (N1–N3) на русском: 118 уроков, лексика, грамматика и тесты. Android, PWA для iPhone, компьютер и браузер.",
        "Изучайте HSK 1–4 последовательно",
        "В HSK AI есть материалы HSK 2.0 (уровни 1–4) и HSK 3.0 (N1–N3). Это уровни курсов приложения, а не официальное описание экзамена. Условия доступа проверяйте в приложении.",
        [
            ("HSK 1: начните с основ", "Изучайте пиньинь, тоны и повседневные фразы. Проверьте себя: друг сказал 对不起 — duìbuqǐ — извини. Как ответить, что ничего страшного? Ответ: 没关系 — méi guānxi — ничего страшного. Так можно ответить на извинение."),
            ("HSK 2: практикуйте построение фраз", "Используйте знакомую лексику в новой ситуации. Меняйте в предложении человека или время и проверяйте, как меняется смысл."),
            ("HSK 3: читайте, понимая содержание", "Сначала уловите общий смысл диалога, затем разберите незнакомые слова. В конце перескажите содержание своими словами."),
            ("HSK 4: выражайте мысли точнее", "Сравнивайте похожие слова и предложения на примерах из урока. Используйте объяснение AI как подсказку и составьте собственный пример."),
            ("Сколько уроков в курсах?", "В HSK 1 и HSK 2 — по 15 уроков, в HSK 3 и HSK 4 — по 20, всего 70. В HSK 3.0 на уровнях N1 и N2 — по 15 уроков, на N3 — 18: ещё 48 уроков и 970 слов. Каждый урок разбит на короткие части. HSK 3.0 не входит в подписку: он открывается навсегда отдельным разовым платежом."),
            ("Учебные тесты HSK и определение уровня", "Проходите уроки по порядку, выполняйте тесты урока и возвращайтесь к ошибкам. Для HSK 1–4 есть и тренировочные тесты на время: аудирование, чтение, а с HSK 3 — письмо. Тест определения уровня занимает около пяти минут и подсказывает, откуда начать. Учебные тесты и проверка уровня не заменяют официальный пробный экзамен HSK. Тесты в формате HSK 3.0 ещё готовятся."),
        ],
    ),
    "/uz/learn-chinese/": _page(
        "uz", "learn-chinese", "learn-chinese",
        "Xitoy tilini noldan o‘rganish — HSK AI",
        "Xitoy tilini noldan boshlang: pinyin, ohanglar, iyerogliflar va sodda gaplar. O‘zbek tilidagi tavsiyalar va HSK AI kurslari.",
        "Xitoy tilini noldan qanday o‘rganish kerak?",
        "Boshida tovush, iyeroglif va ma’noni birga o‘rganing. HSK AI darslari xitoy tilini HSK 1–4 bosqichlari bo‘yicha o‘rganish va mashq qilishga yordam beradi.",
        [
            ("Xitoy tili alifbosi: pinyin va iyeroglif", "Xitoy yozuvida oddiy harfli alifbo emas, iyerogliflar ishlatiladi. Pinyin xitoycha tovushlarni lotin harflarida ko‘rsatadi; u tarjima emas. Harfni o‘qish bilan cheklanmay, audio namunani tinglang va takrorlang."),
            ("Ohangni ham eshiting", "Mandarin tilida to‘rtta asosiy ohang va neytral ohang bor. Masalan, 妈 — mā — ona; 马 — mǎ — ot. Birinchi ohang tekis, uchinchi ohang pastga tushib ko‘tariladi (alohida aytilganda)."),
            ("Iyeroglif, pinyin va tarjima", "Har bir yangi so‘zni uch tomondan eslab qoling: iyeroglifini taning, pinyinini ayting va ma’nosini tushuntiring. Bir ustunni yopib, javobni xotiradan toping."),
            ("Birinchi gapni o‘zgartirib ko‘ring", "我学中文。 — Wǒ xué Zhōngwén. — Men xitoy tilini o‘rganyapman. Mashq: «Sen xitoy tilini o‘rganyapsanmi?» deb so‘rang. Javob: 你学中文吗？ — Nǐ xué Zhōngwén ma? 吗 (ma) darak gap oxirida ha/yo‘q savolini hosil qiladi."),
            ("Qisqa mashqni odat qiling", "Bir darsni o‘ting, bir necha so‘zni takrorlang va mustaqil gap tuzing. HSK AI’da mutlaqo yangi boshlovchilar uchun «0 dan asoslar» darsi, so‘ng kurs, lug‘at, testlar, talaffuz va iyeroglif yozish mashqlari bor. Kuniga qancha vaqt ajratishni o‘zingiz tanlaysiz, kunlik reja shunga moslashadi. Kirish shartlari ilovada ko‘rsatiladi."),
        ],
    ),
    "/ru/learn-chinese/": _page(
        "ru", "learn-chinese", "learn-chinese",
        "Как учить китайский язык с нуля самостоятельно — HSK AI",
        "Начните с нуля: пиньинь, тоны, иероглифы и простые фразы. Практические советы и курсы HSK AI.",
        "Как учить китайский язык с нуля?",
        "С самого начала связывайте звучание, иероглиф и значение. Уроки HSK AI помогают изучать китайский по уровням HSK 1–4 и сразу переходить к практике.",
        [
            ("Китайский алфавит: иероглифы и пиньинь", "Китайское письмо использует иероглифы, а не обычный буквенный алфавит. Пиньинь записывает китайские звуки латинскими буквами, но не является переводом. Слушайте аудиообразец и повторяйте, а не полагайтесь только на чтение."),
            ("Слушайте тоны", "В мандаринском китайском четыре основных тона и нейтральный тон. Например, 妈 — mā — мама; 马 — mǎ — лошадь. Первый тон ровный, третий в изолированном произношении понижается и поднимается."),
            ("Иероглиф, пиньинь и перевод", "Запоминайте новое слово с трёх сторон: узнавайте иероглиф, произносите пиньинь и вспоминайте значение. Закройте один столбец и проверьте себя."),
            ("Измените первую фразу", "我学中文。 — Wǒ xué Zhōngwén. — Я учу китайский. Задание: спросите «Ты учишь китайский?». Ответ: 你学中文吗？ — Nǐ xué Zhōngwén ma? Частица 吗 (ma) в конце утвердительного предложения образует вопрос с ответом «да» или «нет»."),
            ("Занимайтесь небольшими подходами", "Пройдите урок, повторите несколько слов и составьте собственную фразу. В HSK AI для тех, кто начинает с нуля, есть урок «Основы с нуля», а дальше — курс, словарь, тесты, произношение и письмо иероглифов. Вы сами выбираете, сколько минут заниматься в день, и план дня подстраивается под это. Условия доступа показаны в приложении."),
        ],
    ),
    "/uz/ai-chinese-teacher/": _page(
        "uz", "ai-teacher", "ai-teacher",
        "Xitoy tilini o‘rganishda AI yordamchi — HSK AI",
        "AI yordamchidan xitoycha so‘z va gaplarni qanday tushuntirib berishni so‘rash mumkin? Namuna savollar, ovozli mashq va javobni tekshirish bo‘yicha yo‘riqnoma.",
        "AI yordamchi bilan xitoy tilini tushuning va mashq qiling",
        "HSK AI kurs darslarini AI savol-javobi bilan birlashtiradi. Yordamchidan aniq so‘z, gap yoki xato haqida so‘rang; AI javobini dars bilan tekshirib boring.",
        [
            ("Savolni aniq bering", "Namuna savol: «我学中文。 — Wǒ xué Zhōngwén. — Men xitoy tilini o‘rganyapman. Nega so‘zlar shu tartibda?» Tahrirlangan izoh namunasi: bunday sodda gapda avval ega, keyin fe’l va to‘ldiruvchi keladi: 我 (wǒ) — ega, 学 (xué) — fe’l, 中文 (Zhōngwén) — to‘ldiruvchi. Bu AI’ning jonli javobi emas."),
            ("Avval o‘zingiz urinib ko‘ring", "O‘z gapingizni yozib, xatoni va sababini so‘rang. Keyin o‘xshash mashq so‘rab, tuzatilgan gapni xotiradan qayta yozing."),
            ("Ovoz bilan mashq qiling", "AI bilan jonli suhbatda to‘qqiz mavzu bor: erkin suhbat, kundalik hayot, restoran, do‘stlar, maktab, xarid, sayohat, ish va HSK mashqi. Pinyin va tarjimani istagan payt yoqib-o‘chirasiz. Talaffuz bo‘limida namunani tinglab takrorlaysiz: har bir bo‘g‘in va ohang alohida baholanadi. Baho tanilgan ovozga tayanadi, shuning uchun ba’zan xato bo‘lishi mumkin."),
            ("Xatolarga qayting", "Suhbatda AI tuzatgan xatolar «Xatolarim» bo‘limiga saqlanadi. U yerda ular dars va testlardagi xatolar bilan birga mashq bo‘lib qaytadi."),
            ("Javobni tekshiring", "AI ba’zan tarjima, ohang yoki grammatikani noto‘g‘ri izohlashi mumkin. Shubhali javobni dars materiali yoki o‘qituvchi bilan solishtiring."),
            ("Mashqni kursga qaytaring", "AI izohidan keyin shu mavzuga oid testni bajaring yoki o‘zingiz yangi gap tuzing. Bepul foydalanish limitlari va obuna shartlari ilovada ko‘rsatiladi."),
        ],
    ),
    "/ru/ai-chinese-teacher/": _page(
        "ru", "ai-teacher", "ai-teacher",
        "AI-помощник для изучения китайского — HSK AI",
        "Как спрашивать AI о китайских словах и предложениях: примеры запросов, голосовая практика и проверка ответов.",
        "Разбирайте китайский и практикуйтесь с AI-помощником",
        "HSK AI объединяет последовательные уроки с вопросами к AI. Спрашивайте о конкретном слове, предложении или ошибке и сверяйте ответ с материалом урока.",
        [
            ("Задавайте конкретный вопрос", "Пример вопроса: «我学中文。 — Wǒ xué Zhōngwén. — Я учу китайский. Почему слова стоят именно так?» Пример редакционного объяснения: в таком простом предложении сначала идёт подлежащее, затем глагол и дополнение: 我 (wǒ) — подлежащее, 学 (xué) — глагол, 中文 (Zhōngwén) — дополнение. Это не ответ AI в реальном времени."),
            ("Сначала попробуйте сами", "Напишите собственную фразу, затем спросите, где ошибка и почему. Попросите похожее упражнение и попробуйте восстановить исправленное предложение по памяти."),
            ("Практикуйте произношение", "В живом разговоре с AI девять тем: свободная беседа, быт, ресторан, друзья, учёба, покупки, путешествия, работа и подготовка к HSK. Пиньинь и перевод включаются и выключаются в любой момент. В разделе произношения вы слушаете образец и повторяете: каждый слог и тон оцениваются отдельно. Оценка опирается на распознанную речь и иногда ошибается."),
            ("Возвращайтесь к ошибкам", "Ошибки, которые AI исправил в разговоре, сохраняются в разделе «Мои ошибки». Там они возвращаются в упражнениях вместе с ошибками из уроков и тестов."),
            ("Проверяйте ответы", "AI иногда ошибается в переводе, тонах или грамматике. Сомнительное объяснение сравните с уроком или уточните у преподавателя."),
            ("Возвращайтесь к курсу", "После объяснения выполните тест по теме или составьте собственную фразу. Бесплатные лимиты и условия подписки показаны в приложении."),
        ],
    ),
    "/tj/guide/": _page(
        "tg", "guide", "guide",
        "Роҳнамои истифодаи HSK AI — курс, AI ва обуна",
        "Роҳнамои HSK AI ба тоҷикӣ: аз куҷо оғоз кардан, чӣ гуна истифода бурдани курс ва AI, ва чӣ гуна харидани обуна.",
        "Роҳнамои HSK AI",
        "Дар ин ҷо тарзи оғоз, истифодаи курс ва функсияҳо, инчунин қадамҳои обуна шарҳ дода мешаванд. Шартҳои дастрасӣ ва нархи ҷорӣ ҳамеша дар худи барнома нишон дода мешаванд.",
        [
            ("Оғоз ва омӯзиш", "Дар iPhone/iPad аз саҳифаи «Боргирӣ» HSK AI PWA-ро дар Safari кушоед: «Мубодила» → «Ба экрани асосӣ» → «Илова кардан». Барои Android ва desktop барномаи мувофиқро гиред ё HSK AI-ро бевосита дар браузер кушоед; Telegram Mini App низ дастрас аст. Бо ҳисоби HSK AI-и пешина ворид шавед."),
            ("Курс ва функсияҳо", "Дар барнома панҷ бахш ҳаст: Курс, Лента, Тренировка, Рейтинг ва Профил. Нақшаи рӯз дар болои курс нишон медиҳад, ки имрӯз чӣ кор кунед. Дар Тренировка — сӯҳбат бо AI, луғат, тести HSK, шинохти иероглиф, талаффуз ва кор бо хатоҳо. Дар Лента сериалҳои чиниро бо қисмҳои кӯтоҳ тамошо мекунед. Бахшҳои нав ба ҳисобҳо тадриҷан кушода мешаванд."),
            ("Обуна ва пардохт", "Дар экрани пардохт минтақа ва муҳлатро интихоб кунед, нархро бинед ва танҳо реквизитҳои ҳамон экранро истифода баред. Ҳангоми пардохти дастӣ расидро фиристед. Барои обунаи худкор бо корт расид лозим нест."),
        ],
    ),
    "/ru/guide/": _page(
        "ru", "guide", "guide",
        "Руководство HSK AI: курс, функции и подписка",
        "Руководство HSK AI на русском: с чего начать, как пользоваться курсом и AI, как оформить подписку и подтвердить оплату.",
        "Руководство HSK AI",
        "Здесь собраны инструкции по началу обучения, курсу и функциям, а также по оформлению подписки. Актуальные условия доступа и цены всегда отображаются в приложении.",
        [
            ("Начало обучения", "На iPhone/iPad откройте HSK AI PWA со страницы «Скачать» в Safari, затем «Поделиться» → «На экран «Домой»» → «Добавить». Для Android и desktop скачайте соответствующее приложение или откройте HSK AI прямо в браузере; Telegram Mini App тоже доступен. Для сохранения прогресса войдите в прежний аккаунт HSK AI."),
            ("Курс и функции", "В приложении пять разделов: Курс, Лента, Тренировка, Рейтинг и Профиль. План дня над курсом показывает, чем заняться сегодня. В Тренировке — разговор с AI, словарь, тест HSK, распознавание иероглифов, произношение и работа над ошибками. В Ленте — китайские сериалы короткими частями. Новые разделы открываются аккаунтам постепенно."),
            ("Подписка и оплата", "Выберите регион и срок на экране оплаты, проверьте цену и используйте только показанные там реквизиты. При ручной оплате отправьте чек. При автоподписке картой чек не нужен."),
        ],
    ),
    "/uz/guide/": _page(
        "uz", "guide", "guide",
        "HSK AI qo‘llanmasi: kurs, funksiyalar va obuna",
        "HSK AI o‘zbekcha qo‘llanmasi: boshlash, kurs va AI funksiyalaridan foydalanish, obunani olish va to‘lovni tasdiqlash.",
        "HSK AI qo‘llanmasi",
        "Bu bo‘limda o‘qishni boshlash, kurs va funksiyalardan foydalanish hamda obuna olish tartibi tushuntiriladi. Joriy kirish shartlari va narx ilovaning o‘zida ko‘rsatiladi.",
        [
            ("O‘qishni boshlash", "iPhone/iPad’da «Yuklab olish» sahifasidan HSK AI PWA’ni Safari’da oching: «Ulashish» → «Bosh ekranga qo‘shish» → «Qo‘shish». Android va desktop uchun mos ilovani yuklang yoki HSK AI’ni brauzerning o‘zida oching; Telegram Mini App ham bor. Progressni saqlash uchun avvalgi HSK AI hisobingizga kiring."),
            ("Kurs va funksiyalar", "Ilovada beshta bo‘lim bor: Kurs, Lenta, Trenirovka, Reyting va Profil. Kurs tepasidagi kunlik reja bugun nima qilishni ko‘rsatadi. Trenirovkada AI bilan suhbat, lug‘at, HSK testi, iyeroglif tanish, talaffuz va xatolar ustida ishlaysiz. Lentada xitoycha seriallarni qisqa qismlarda ko‘rasiz. Yangi bo‘limlar hisoblarga bosqichma-bosqich ochiladi."),
            ("Obuna va to‘lov", "To‘lov oynasida hudud va muddatni tanlang, narxni tekshiring va faqat o‘sha yerda ko‘rsatilgan rekvizitlardan foydalaning. Qo‘lda to‘lovda chek yuboring. Karta orqali avtomatik obunada chek kerak emas."),
        ],
    ),
    "/tj/guide/features/": _page(
        "tg", "guide-features", "features",
        "Курс ва функсияҳои HSK AI чӣ гуна кор мекунанд?",
        "Тарзи истифодаи дарсҳо, Тренировка, Лента, луғат, тестҳои HSK, такрори хатоҳо, сӯҳбат бо AI, вазифаҳо ва дӯстон дар HSK AI.",
        "Курс ва функсияҳоро чӣ гуна истифода барем?",
        "Барнома аз панҷ бахш иборат аст: Курс, Лента, Тренировка, Рейтинг ва Профил. Дар поён навишта шудааст, ки дар ҳар кадоми онҳо чӣ кор кардан мумкин аст.",
        [
            ("Курсҳои HSK 1–4 ва HSK 3.0", "Дар HSK 1–4 — 70 дарс, дар сатҳҳои N1–N3-и HSK 3.0 — 48 дарс ҳаст. Ҳар дарс ба қисмҳои кӯтоҳ тақсим шудааст. Агар аз сифр оғоз кунед, аввал дарси «Асосҳо аз сифр»-ро гузаред. Сатҳи худро намедонед? Тести кӯтоҳ нишон медиҳад, ки аз куҷо оғоз кунед."),
            ("Нақшаи рӯз", "Дар болои курс нақшаи имрӯза меистад: дарси нав, иероглифҳо, сӯҳбат ва хатоҳо. Дар як рӯз чанд дақиқа хонданро худатон интихоб мекунед ва дарозии дарс ба он мувофиқ мешавад."),
            ("Дар дохили дарс чӣ ҳаст?", "Калимаҳои нав, талаффуз, муколама, грамматика, шунидан ва сохтани ҷумла. Навиштан ҳам ҳаст: аз рӯи хатҳои иероглиф кашидан, хати намерасидаро илова кардан, калимаро бо пинйин навиштан ва аз ҳиҷоҳо ҷамъ кардан. Калимаҳое, ки дар онҳо хато кардед, дар дарсҳои баъдӣ боз меоянд."),
            ("Тренировка: ҳамаи машқҳо дар як ҷо", "Сӯҳбати зинда бо AI, луғат, тести HSK, шинохти иероглиф, талаффуз ва «Хатоҳои ман» дар ҳамин бахшанд. Дар паҳлӯи ҳар машқ дида мешавад, ки имрӯз чанд калима мунтазир аст."),
            ("Сӯҳбати овозӣ бо AI ва талаффуз", "Яке аз нӯҳ мавзӯъро интихоб карда, бо AI ба чинӣ гап занед. Пинйин ва тарҷумаро фаъол ё хомӯш кардан мумкин аст, хатоҳоятон нигоҳ дошта мешаванд. Дар машқи талаффуз ҳар ҳиҷо ва оҳанг алоҳида баҳо дода мешавад."),
            ("Аз AI шарҳ пурсед", "Дар бораи калима, тартиби ҷумла ё хатои худ савол диҳед. Савол ҳар қадар мушаххас бошад, ҷавоб ҳамон қадар муфид аст. AI метавонад хато кунад: шарҳи шубҳанокро бо дарс ё омӯзгор санҷед."),
            ("Луғат ва ибораҳои омода", "Дар луғат зиёда аз 1600 калимаи HSK 2.0 ва HSK 3.0 ҳаст. Аз рӯи маъно, пинйин ё иероглиф ҷустуҷӯ кунед, талаффузро гӯш кунед ва тартиби хатҳоро бинед. Дар «Ибораҳои омода» аз рӯи 12 мавзӯъ 300 ибораи ҳаррӯза ҳаст."),
            ("Тестҳои HSK", "Барои HSK 1–4 тестҳои машқии вақтдор ҳастанд: шунидан, хондан ва аз HSK 3 сар карда навиштан. Тестҳои формати нави HSK 3.0 ҳоло омода мешаванд. Ин машқ аст, на имтиҳони расмии HSK."),
            ("Хатоҳои ман ва такрор", "Хатоҳои дарс, тест, машқ, рақобат ва сӯҳбат бо AI худашон дар «Хатоҳои ман» ҷамъ мешаванд ва дар машқҳои гуногун бармегарданд. Калимаҳои омӯхташуда пас аз 1, 3, 7 ва 21 рӯз барои такрор меоянд."),
            ("Лента: сериалҳои чинӣ", "Видеоҳо ба қисмҳои кӯтоҳ тақсим шудаанд. Ҳар ҷумла бо иероглиф, пинйин, маънои калимаҳо ва тарҷума меояд. Калимаро пахш карда гӯш кунед, ба луғат нигоҳ доред ё аз AI пурсед; дар охири қисм як савол ҳаст. Сериалҳо барои сатҳҳои HSK 1–4 мебошанд, навашон тадриҷан илова мешаванд."),
            ("Вазифаҳо, дӯстон ва рейтинг", "Барои нақшаи рӯз сандуқ мекушоед, бо Панда ё дӯст вазифаи ҳафтаро иҷро мекунед ва барои 20 сандуқ дар як моҳ нишон мегиред. Дӯстро бо код, QR ё пайванд ва бо розигии ҳарду тараф илова мекунанд. Дар рейтинг лигаҳо ва рақобат ҳастанд. Агар як рӯз хонда натавонед, «Яхкунӣ» силсиларо нигоҳ медорад."),
            ("Ёдоварӣ ва виҷетҳои Android", "Вақти хонданро интихоб кунед — барнома дар ҳамон вақт ёдоварӣ мекунад. Дар Android барои экрани асосӣ виҷетҳое ҳастанд, ки силсилаи шуморо нишон медиҳанд."),
            ("Агар ягон бахш дида нашавад", "Бахшҳои нав ба ҳисобҳо тадриҷан кушода мешаванд. Барномаро навсозӣ кунед ва баъдтар аз нав бинед. Лимитҳои истифодаи ройгон дар профил ва бахши обуна нишон дода мешаванд."),
        ],
    ),
    "/ru/guide/features/": _page(
        "ru", "guide-features", "features",
        "Как работают курс и функции HSK AI?",
        "Как пользоваться в HSK AI уроками, Тренировкой, Лентой, словарём, тестами HSK, повторением ошибок, разговором с AI, заданиями и друзьями.",
        "Как пользоваться курсом и функциями?",
        "Приложение состоит из пяти разделов: Курс, Лента, Тренировка, Рейтинг и Профиль. Ниже — что можно делать в каждом из них.",
        [
            ("Курсы HSK 1–4 и HSK 3.0", "В HSK 1–4 — 70 уроков, на уровнях N1–N3 HSK 3.0 — 48. Каждый урок разбит на короткие части. Если начинаете с нуля, сначала пройдите «Основы с нуля». Не знаете свой уровень — короткий тест подскажет, откуда начать."),
            ("План дня", "Над курсом стоит план на сегодня: новый урок, иероглифы, разговор и ошибки. Вы сами выбираете, сколько минут заниматься в день, и длина урока подстраивается под это."),
            ("Что внутри урока?", "Новые слова, произношение, диалог, грамматика, аудирование и составление предложений. Есть и письмо: обвести черты иероглифа, дописать недостающие, набрать слово пиньинем, собрать его из слогов. Слова, в которых вы ошиблись, встречаются снова в следующих уроках."),
            ("Тренировка: вся практика в одном месте", "Здесь живой разговор с AI, словарь, тест HSK, распознавание иероглифов, произношение и «Мои ошибки». Рядом с каждым упражнением видно, сколько слов ждёт сегодня."),
            ("Голосовой разговор с AI и произношение", "Выберите одну из девяти тем и говорите с AI по-китайски. Пиньинь и перевод можно включать и выключать, ваши ошибки сохраняются. В упражнении на произношение каждый слог и тон оцениваются отдельно."),
            ("Попросите AI объяснить", "Задавайте вопросы о слове, порядке слов или собственной ошибке. Чем конкретнее вопрос, тем полезнее ответ. AI может ошибаться: сомнительное объяснение сверьте с уроком или преподавателем."),
            ("Словарь и готовые фразы", "В словаре больше 1600 слов HSK 2.0 и HSK 3.0. Ищите по значению, пиньиню или иероглифу, слушайте произношение и смотрите порядок черт. В «Готовых фразах» — 300 повседневных фраз по 12 темам."),
            ("Тесты HSK", "Для HSK 1–4 есть тренировочные тесты на время: аудирование, чтение, а с HSK 3 и письмо. Тесты в новом формате HSK 3.0 ещё готовятся. Это тренировка, а не официальный экзамен HSK."),
            ("Мои ошибки и повторение", "Ошибки из уроков, тестов, практики, дуэлей и разговора с AI сами собираются в «Моих ошибках» и возвращаются в разных упражнениях. Выученные слова приходят на повторение через 1, 3, 7 и 21 день."),
            ("Лента: китайские сериалы", "Видео разделены на короткие части. Каждая фраза идёт с иероглифами, пиньинем, значением слов и переводом. Нажмите на слово, чтобы послушать его, сохранить в словарь или спросить AI; в конце части — один вопрос. Сериалы рассчитаны на уровни HSK 1–4, новые добавляются постепенно."),
            ("Задания, друзья и рейтинг", "За план дня вы открываете сундуки, с Пандой или другом выполняете задание недели, а за 20 сундуков в месяц получаете значок. Друга можно добавить по коду, QR или ссылке, если согласны оба. В рейтинге есть лиги и дуэли. Если пропустить день, серию сохранит «Заморозка»."),
            ("Напоминания и виджеты Android", "Выберите время занятий — приложение напомнит о них. На Android есть виджеты для главного экрана, которые показывают вашу серию."),
            ("Если раздела не видно", "Новые разделы открываются аккаунтам постепенно. Обновите приложение и проверьте позже. Бесплатные лимиты показаны в профиле и разделе подписки."),
        ],
    ),
    "/uz/guide/features/": _page(
        "uz", "guide-features", "features",
        "HSK AI kursi va funksiyalari qanday ishlaydi?",
        "HSK AI’dagi darslar, Trenirovka, Lenta, lug‘at, HSK testlari, xatolar, AI suhbat, talaffuz, vazifalar va do‘stlar bo‘limidan foydalanish qo‘llanmasi.",
        "Kurs va funksiyalardan qanday foydalaniladi?",
        "Ilova beshta bo‘limdan iborat: Kurs, Lenta, Trenirovka, Reyting va Profil. Quyida har birida nima qilish mumkinligi yozilgan.",
        [
            ("HSK 1–4 va HSK 3.0 kurslari", "HSK 1–4’da 70 ta, HSK 3.0’ning N1–N3 darajalarida 48 ta dars bor. Har bir dars qisqa qismlarga bo‘lingan. Noldan boshlasangiz, avval «0 dan asoslar» darsini o‘ting. Darajangizni bilmasangiz, qisqa daraja testi qayerdan boshlashni ko‘rsatadi."),
            ("Kunlik reja", "Kurs tepasida bugungi reja turadi: yangi dars, iyerogliflar, suhbat va xatolar. Kuniga necha daqiqa o‘qishni o‘zingiz tanlaysiz, dars uzunligi shunga moslashadi."),
            ("Dars ichida nima bor?", "Yangi so‘zlar, talaffuz, dialog, grammatika, tinglash va gap tuzish. Iyeroglif chiziqlarini ustidan chizish, yetishmayotgan chiziqni qo‘shish, so‘zni pinyin bilan yozish va bo‘g‘inlardan yig‘ish mashqlari ham bor. Avval xato qilgan so‘zlaringiz keyingi darslarda yana uchraydi."),
            ("Trenirovka: hamma mashqlar bir joyda", "AI bilan jonli suhbat, lug‘at, HSK testi, iyeroglif tanish, talaffuz va «Xatolarim» shu bo‘limda. Har bir mashq yonida bugun nechta so‘z kutayotgani ko‘rinadi."),
            ("AI bilan ovozli suhbat va talaffuz", "To‘qqiz mavzudan birini tanlab, AI bilan xitoycha gaplashing. Pinyin va tarjimani yoqish yoki o‘chirish mumkin, xatolaringiz saqlanadi. Talaffuz mashqida har bir bo‘g‘in va ohang alohida baholanadi."),
            ("AI’dan izoh so‘rang", "So‘z, gap tartibi yoki o‘zingiz qilgan xato haqida savol bering. Savol qanchalik aniq bo‘lsa, javob shunchalik foydali. AI xato qilishi mumkin: shubhali izohni dars yoki o‘qituvchi bilan tekshiring."),
            ("Lug‘at va tayyor gaplar", "Lug‘atda HSK 2.0 va HSK 3.0’ning 1600 dan ortiq so‘zi bor. So‘zni ma’nosi, pinyini yoki iyeroglifi bo‘yicha qidiring, talaffuzini tinglang va yozilish tartibini ko‘ring. «Tayyor gaplar»da 12 mavzu bo‘yicha 300 ta kundalik gap bor."),
            ("HSK testlari", "HSK 1–4 uchun vaqt hisoblanadigan mashq testlari bor: tinglash, o‘qish, HSK 3’dan boshlab yozish ham. Yangi HSK 3.0 formatidagi testlar hali tayyorlanmoqda. Bu mashq testi, rasmiy HSK imtihoni emas."),
            ("Xatolarim va takrorlash", "Dars, test, mashq, bellashuv va AI suhbatidagi xatolar «Xatolarim»ga o‘zi yig‘iladi va turli mashqlarda qaytadi. O‘rganilgan so‘zlar 1, 3, 7 va 21 kundan keyin takrorlashga chiqadi."),
            ("Lenta: xitoycha seriallar", "Videolar qisqa qismlarga bo‘lingan. Har bir gap iyeroglif, pinyin, so‘z ma’nosi va tarjimasi bilan chiqadi. So‘zni bosib tinglang, lug‘atga saqlang yoki AI’dan so‘rang; qism oxirida bitta savol bo‘ladi. Seriallar HSK 1–4 darajalari uchun, yangilari qo‘shib boriladi."),
            ("Vazifalar, do‘stlar va reyting", "Kunlik reja uchun sandiq ochasiz, Panda yoki do‘stingiz bilan hafta vazifasini bajarasiz, bir oyda 20 ta sandiq uchun nishon olasiz. Do‘st kod, QR yoki havola orqali va ikki tomon rozi bo‘lsa qo‘shiladi. Reytingda ligalar va bellashuv bor. Bir kun o‘tkazib yuborsangiz, «Muzlatish» seriyani saqlab qoladi."),
            ("Eslatmalar va Android vidjetlari", "O‘qish vaqtini tanlang — ilova shu vaqtda eslatadi. Android’da bosh ekran uchun seriyangizni ko‘rsatadigan vidjetlar bor."),
            ("Biror bo‘lim ko‘rinmasa", "Yangi bo‘limlar hisoblarga bosqichma-bosqich ochiladi. Ilovani yangilang va keyinroq qayta tekshiring. Bepul foydalanish limitlari profil va obuna bo‘limida ko‘rinadi."),
        ],
    ),
    "/tj/guide/subscription/": _page(
        "tg", "guide-subscription", "subscription",
        "Чӣ гуна обунаи HSK AI-ро харидан мумкин аст?",
        "Қадамҳои харидани обунаи HSK AI: интихоби муҳлат, дидани нархи ҷорӣ, пардохт, фиристодани расид ва тасдиқ.",
        "Обуна чӣ гуна гирифта мешавад?",
        "Агар дар версияи Google Play лимит тамом шавад ё хариди Pro дастрас набошад, аввал обунаро дар браузер тавассути HSK AI PWA гиред: https://hskai.app/iphone-pwa. Ба ҳамон ҳисоби HSK AI ворид шавед ва бахши обунаро кушоед. Барномаи Android-ро ҳазф кардан ё APK-и дигар насб кардан лозим нест. Нарх ва роҳи пардохт дар PWA нишон дода мешаванд.",
        [
            ("Google Play: Pro-ро дар браузер (PWA) гиред", "Дар браузер https://hskai.app/iphone-pwa-ро кушоед, бо ҳамон ҳисоби HSK AI ворид шавед ва Обунаро интихоб кунед. Пас аз тасдиқи пардохт, Pro ба ҳамин ҳисоб вобаста мешавад ва дар версияи Google Play ҳам дастрас мегардад. Насб кардани APK шарт нест."),
            ("Обунаро кушоед, минтақа ва муҳлатро интихоб кунед", "Ба ҳисоби лозимаи HSK AI ворид шавед ва бахши обунаро дар PWA ё канали дигари дорои харид кушоед. Аввал минтақа нишон дода мешавад: Тоҷикистон, Ӯзбекистон, Русия, Чин ё кишвари дигар. Он худкор муайян мешавад; агар нодуруст бошад, иваз кунед. Баъд муҳлатро интихоб кунед. Telegram барои ҳисоби Google лозим нест."),
            ("Нарх ва роҳи пардохтро бинед", "Нарх мувофиқи танзимоти ҷорӣ ва кишвари пардохт нишон дода мешавад. Барои корт ё Alipay/WeChat танҳо маълумот ва QR-и дохили экрани пардохтро истифода баред; имконот аз минтақа вобастаанд."),
            ("Ду роҳи обуна", "Пардохти дастӣ — барои Тоҷикистон ва Чин: 10 рӯз, 1 ё 3 моҳро бо реквизити корт ё QR-и Alipay/WeChat пардохт карда, расид мефиристед. Обунаи худкор — дар Русия бо рубл, дар Ӯзбекистон ва кишварҳои дигар бо доллар: 1, 3, 6 ё 12 моҳро бо корт дар саҳифаи lava.top пардохт мекунед, пас аз тасдиқ Pro худаш фаъол мешавад, расид лозим нест. Агар экрани пардохт роҳи дигарро нишон диҳад, ба он амал кунед."),
            ("Расиди пардохтро фиристед", "Танҳо ҳангоми пардохти дастӣ, агар талаб шавад, акси расидро дар ҳамин раванд бор кунед. То ҳалли дархости интизорӣ пардохти нав нафиристед; система метавонад дар як вақт пардохти дигари интизориро қабул накунад."),
            ("Тасдиқро интизор шавед", "Ҳангоми пардохти дастӣ админ расидро месанҷад. Дар пардохти аввал Pro метавонад то анҷоми санҷиш муваққатан кушода шавад; агар пардохт рад шавад, он баста мешавад. Расид ҳангоми пардохти худкор бо корт лозим нест: тасдиқ аз хизматрасонии пардохт меояд. Пас аз тасдиқ Pro барои ҳамин ҳисоби HSK AI фаъол мешавад."),
            ("Оё обуна худкор тамдид мешавад?", "Дар пардохти оддӣ бо чек — не: муҳлати навро аз нав интихоб карда, алоҳида пардохт мекунед. Дар обунаи худкор бо корт — ҳа, пас аз анҷоми муҳлати интихобшуда пул худкор гирифта мешавад. Тамдиди худкорро дар бахши обуна ҳар вақт хомӯш кардан мумкин; мӯҳлати пардохтшудаи Pro боқӣ мемонад."),
            ("Тамдид ва кушодани HSK 3.0", "Агар обунаи пулакӣ ҳоло фаъол бошад, муҳлати нав ба охири муҳлати мавҷуда илова мешавад. Якбор кушодани HSK 3.0 маҳсулоти алоҳида аст ва бо обуна омехта намешавад: пас аз пардохт он ҳамеша кушода мемонад."),
            ("Санҷиши ройгони Pro барои 7 рӯз", "Вақте санҷиш ба ҳисоби шумо пешниҳод мешавад, онро худатон фаъол мекунед. Корт лозим нест: пас аз 7 рӯз он худаш тамом мешавад ва пул гирифта намешавад. Шартҳо пеш аз фаъолкунӣ нишон дода мешаванд."),
            ("Тахфифи 20% барои дӯстон", "Агар бо пайванди шумо 3 дӯсти нав оянд ва шартро иҷро кунанд, барои як пардохт 20% тахфиф мегиред. Шарт ва ҳисоб дар бахши обуна дида мешаванд."),
        ],
    ),
    "/ru/guide/subscription/": _page(
        "ru", "guide-subscription", "subscription",
        "Как оформить подписку HSK AI?",
        "Пошаговая инструкция: выбрать срок подписки HSK AI, проверить актуальную цену, оплатить, отправить чек и дождаться подтверждения.",
        "Как оформить подписку?",
        "Если в версии HSK AI из Google Play закончился лимит или недоступна покупка Pro, оформляйте подписку прежде всего через браузерную PWA: https://hskai.app/iphone-pwa. Войдите в тот же аккаунт HSK AI и откройте раздел подписки. Удалять приложение Google Play или устанавливать APK не нужно. Цена и доступные способы оплаты показываются в PWA.",
        [
            ("Google Play: оформите Pro в браузере (PWA)", "Откройте https://hskai.app/iphone-pwa в браузере, войдите в тот же аккаунт HSK AI и выберите «Подписка». После подтверждения платежа Pro закрепляется за аккаунтом и доступен в приложении Google Play. Переустанавливать Android-приложение не требуется."),
            ("Откройте подписку, выберите регион и срок", "Войдите в нужный аккаунт HSK AI и откройте подписку в PWA или другом канале с покупками. Сначала показан регион: Таджикистан, Узбекистан, Россия, Китай или другая страна. Он определяется автоматически; если неверно, измените его. Затем выберите срок. Для входа через Google Telegram не требуется."),
            ("Проверьте цену и способ оплаты", "Цена рассчитывается по текущим настройкам и стране оплаты. Для карты или Alipay/WeChat используйте только реквизиты и QR-код, показанные на экране оплаты; доступность зависит от региона."),
            ("Два способа оформить подписку", "Ручная оплата — для Таджикистана и Китая: оплачиваете 10 дней, 1 или 3 месяца по реквизитам карты либо по QR Alipay/WeChat и отправляете чек. Автоподписка — в рублях для России, в долларах для Узбекистана и других стран: оплачиваете картой 1, 3, 6 или 12 месяцев на странице lava.top, после подтверждения Pro включается сам, чек не нужен. Если экран оплаты предлагает другой способ, следуйте ему."),
            ("Отправьте подтверждение платежа", "Только при ручной оплате загрузите фотографию чека в том же процессе, если это требуется. Не отправляйте новый платёж, пока предыдущий запрос ожидает проверки: система может не принять второй ожидающий платёж."),
            ("Дождитесь проверки", "При ручной оплате администратор проверяет чек. При первом платеже Pro может временно открыться до конца проверки; если платёж отклонён, доступ закрывается. Чек не нужен при автоматической оплате картой: подтверждение поступает от платёжного сервиса. После подтверждения Pro активируется для того же аккаунта HSK AI."),
            ("Подписка продлевается автоматически?", "При обычной оплате с чеком — нет: новый срок выбирается и оплачивается отдельно. При автоподписке картой — да, по окончании выбранного срока списание происходит автоматически. Автопродление можно отключить в разделе подписки в любой момент; оплаченный срок Pro сохраняется."),
            ("Продление и HSK 3.0", "Если платная подписка ещё действует, новый срок добавляется к её текущей дате окончания. Разовая разблокировка HSK 3.0 оформляется отдельно и не является подпиской: после оплаты курс остаётся открытым навсегда."),
            ("Попробовать Pro бесплатно 7 дней", "Когда аккаунту предложен пробный период, вы включаете его сами. Карта не нужна: через 7 дней он закончится сам, и списания не будет. Условия показаны до включения."),
            ("Скидка 20% за друзей", "Если по вашей ссылке придут 3 новых друга и выполнят условие, вы получите скидку 20% на один платёж. Условие и счётчик видны в разделе подписки."),
        ],
    ),
    "/uz/guide/subscription/": _page(
        "uz", "guide-subscription", "subscription",
        "HSK AI obunasini qanday olish mumkin?",
        "HSK AI obunasini olish bo‘yicha qadamlar: muddat va joriy narxni ko‘rish, to‘lov, chekni yuborish va tasdiqni kutish.",
        "Obuna qanday olinadi?",
        "Agar HSK AI’ning Google Play versiyasida limit tugasa yoki Pro sotib olish mavjud bo‘lmasa, avvalo brauzerdagi PWA’dan obuna oling: https://hskai.app/iphone-pwa. O‘sha HSK AI akkauntingizga kiring va obuna bo‘limini oching. Google Play ilovasini o‘chirish yoki boshqa APK o‘rnatish shart emas. Narx va to‘lov usullari PWA’da ko‘rsatiladi.",
        [
            ("Google Play: Pro’ni brauzerdagi PWA orqali oling", "Brauzerda https://hskai.app/iphone-pwa ni oching, o‘sha HSK AI akkauntingizga kiring va «Obuna»ni tanlang. To‘lov tasdiqlangach Pro shu akkauntda faollashadi va Google Play ilovasida ham ishlaydi. APK o‘rnatish shart emas."),
            ("Obunani ochib, hudud va muddatni tanlang", "O‘sha HSK AI akkauntingizda PWA yoki to‘lov mavjud boshqa versiyaning obuna bo‘limini oching. Avval hudud ko‘rsatiladi: Tojikiston, O‘zbekiston, Rossiya, Xitoy yoki boshqa davlat. U avtomatik aniqlanadi, noto‘g‘ri bo‘lsa o‘zgartiring. Keyin muddatni tanlang. Google orqali kirish uchun Telegram talab qilinmaydi."),
            ("Narx va to‘lov usulini tekshiring", "Narx joriy sozlamalar va to‘lov mamlakatiga qarab ko‘rsatiladi. Karta yoki Alipay/WeChat uchun faqat to‘lov oynasidagi rekvizit va QR’dan foydalaning; usullar hududga qarab farq qiladi."),
            ("Obunaning ikki yo‘li", "Qo‘lda to‘lov — Tojikiston va Xitoy uchun: karta rekviziti yoki Alipay/WeChat QR orqali 10 kun, 1 oy yoki 3 oyga to‘lab, chek yuborasiz. Avtomatik obuna — Rossiyada rublda, O‘zbekiston va boshqa davlatlarda dollarda: karta bilan 1, 3, 6 yoki 12 oyga lava.top sahifasida to‘laysiz, tasdiqlangach Pro o‘zi yoqiladi, chek kerak emas. To‘lov oynasida boshqa usul ko‘rsatilsa, o‘sha oynaga amal qiling."),
            ("To‘lov chekini yuboring", "Faqat qo‘lda to‘lovda, talab qilinsa, chek rasmini shu jarayonda yuklang. Oldingi so‘rov tekshirilayotgan paytda yana to‘lov yubormang: tizim bir vaqtda ikkinchi kutilayotgan to‘lovni qabul qilmasligi mumkin."),
            ("Tekshiruv yakunini kuting", "Qo‘lda to‘lovda chekni admin tekshiradi. Birinchi to‘lovda tekshiruv tugaguncha Pro vaqtincha ochilishi mumkin; to‘lov rad etilsa, u yopiladi. Karta bilan avtomatik to‘lovda chek kerak emas: tasdiq to‘lov xizmatidan keladi. Tasdiqlangach Pro shu HSK AI hisobida faollashadi."),
            ("Obuna avtomatik uzayadimi?", "Oddiy (chek bilan) to‘lovda — yo‘q: yangi muddatni qayta tanlab to‘laysiz. Karta orqali avtomatik obunada — ha, tanlangan muddat tugaganda kartadan yechiladi. Avtomatik yangilashni obuna bo‘limida istalgan vaqtda o‘chirish mumkin; to‘langan muddat oxirigacha Pro ishlayveradi."),
            ("Uzaytirish va HSK 3.0", "Agar pulli obunangiz hali faol bo‘lsa, yangi muddat amaldagi tugash sanasiga qo‘shiladi. HSK 3.0’ni bir marta ochish alohida mahsulot, obunaning bir qismi emas: to‘laganingizdan keyin u doimiy ochiq qoladi."),
            ("Pro’ni 7 kun bepul sinash", "Sinov hisobingizga taklif qilinganda uni o‘zingiz yoqasiz. Karta kerak emas: 7 kundan keyin sinov o‘zi tugaydi va pul yechilmaydi. Shartlari yoqishdan oldin ko‘rsatiladi."),
            ("Do‘stlar uchun 20% chegirma", "Taklif havolangiz orqali 3 ta yangi do‘st kelib shartni bajarsa, bitta to‘lovga 20% chegirma olasiz. Shart va hisob obuna bo‘limida ko‘rinadi."),
        ],
    ),
})

PAGE_TRANSLATIONS = {
    "home": {"tg": "/tj/", "ru": "/ru/", "uz": "/uz/", "x-default": "/"},
    "hsk": {"tg": "/tj/hsk/", "ru": "/ru/hsk/", "uz": "/uz/hsk/"},
    "learn-chinese": {"tg": "/tj/learn-chinese/", "ru": "/ru/learn-chinese/", "uz": "/uz/learn-chinese/"},
    "ai-teacher": {"tg": "/tj/ai-chinese-teacher/", "ru": "/ru/ai-chinese-teacher/", "uz": "/uz/ai-chinese-teacher/"},
    "guide": {"tg": "/tj/guide/", "ru": "/ru/guide/", "uz": "/uz/guide/"},
    "guide-features": {"tg": "/tj/guide/features/", "ru": "/ru/guide/features/", "uz": "/uz/guide/features/"},
    "guide-subscription": {"tg": "/tj/guide/subscription/", "ru": "/ru/guide/subscription/", "uz": "/uz/guide/subscription/"},
}

PAGE_TRANSLATIONS["guide-faq"] = {
    "tg": "/tj/guide/faq/", "ru": "/ru/guide/faq/", "uz": "/uz/guide/faq/",
}

PAGES.update({
    "/tj/guide/faq/": _page(
        "tg", "guide-faq", "faq",
        "HSK AI — саволҳои маъмул",
        "Ҷавоб ба саволҳои маъмул дар бораи забонҳои HSK AI, лимитҳо, AI ва санҷиши пардохти обуна.",
        "Саволҳои маъмул",
        "Ҷавобҳои кӯтоҳ ба саволҳое, ки ҳангоми омӯзиш ва истифодаи HSK AI пайдо мешаванд. Маълумоти ҳисоби шумо ва нархи ҷорӣ дар барнома нишон дода мешаванд.",
        [
            ("HSK AI чист?", "HSK AI барномаи омӯзиши забони чинӣ аст: дарсҳои HSK 1–4 ва HSK 3.0 (N1–N3), сӯҳбат бо AI, луғат, тестҳо ва видеоҳои чинӣ. Он дар Android, компютер, браузер, Telegram Mini App ва iPhone PWA кор мекунад; забонҳо: тоҷикӣ, русӣ ва ӯзбекӣ. Сомонаи расмӣ: https://hskai.app."),
            ("HSK AI-ро аз куҷо оғоз кунам?", "Барои iPhone/iPad дар саҳифаи «Боргирӣ» PWA-ро интихоб карда, дар Safari кушоед ва бо «Мубодила» → «Ба экрани асосӣ» илова кунед. Барои Android ва desktop барномаи мувофиқро гиред. Telegram Mini App низ дастрас аст; ҳисоби пешинаи худро истифода баред."),
            ("Бе насб кардан хондан мумкин аст?", "Бале. Дар сайт тугмаи «Ройгон оғоз кардан»-ро пахш кунед: HSK AI дар браузери телефон ё компютер кушода мешавад. Дар компютер саҳифаҳо ба экрани васеъ мувофиқ шудаанд. Дарсҳо, пешрафт ва Pro дар ҳамон ҳисоб нигоҳ дошта мешаванд."),
            ("Обуна чӣ қадар арзиш дорад?", "Нархҳои стандартии 7 ноябри 2026: пардохти якдафъаина 10 рӯз USD 3.15 / ¥19, 1 моҳ USD 7.49 / ¥49, 3 моҳ USD 19.44 / ¥149; обунаи худкори lava.top барои 1/3/6/12 моҳ USD 7.90 / 19.00 / 34.90 / 64.90. Пеш аз пардохт нархи ниҳоии экранро санҷед; шартҳо метавонанд тағйир ёбанд."),
            ("Пас аз фиристодани расид чӣ кор кунам?", "Расидро админ месанҷад. Дар пардохти аввал Pro метавонад то анҷоми санҷиш муваққатан кушода шавад. Дархости интизориро такрор накунед; ҳолати тасдиқ ё рад шудани пардохтро дар барнома бинед."),
            ("Обуна худкор тамдид мешавад?", "Дар пардохти оддӣ бо чек — не. Дар обунаи худкор бо корти Visa/Mastercard — ҳа; онро дар бахши обуна хомӯш кардан мумкин, мӯҳлати пардохтшуда боқӣ мемонад."),
            ("Агар дар Google Play лимит тамом шавад, Pro-ро аз куҷо гирам?", "Аввал дар браузер https://hskai.app/iphone-pwa-ро кушоед ва бо ҳамон ҳисоби HSK AI ба бахши обуна дароед. Версияи Google Play хариди дохилӣ надорад, аммо Pro-и ҳамин ҳисобро мешиносад. Барои харид барномаи ҳозираро ҳазф кардан ё APK насб кардан шарт нест."),
            ("Оё ҷавобҳои AI ҳамеша дурустанд?", "Не. AI метавонад иштибоҳ кунад; шарҳи шубҳанокро бо маводи дарс ё омӯзгор санҷед."),
            ("Чаро ягон функсия барои ман дастрас нест?", "Бахшҳои нав, ба монанди Лента, Тренировка ва Вазифаҳо, ба ҳисобҳо тадриҷан кушода мешаванд: барномаро навсозӣ кунед ва баъдтар бинед. Функсияҳои дигар метавонанд аз лимити рӯзона ё ҳолати ҳисоб вобаста бошанд; лимитҳои ҷориро дар профил ва бахши обуна бинед."),
            ("Барои санҷиши ройгон корт лозим аст?", "Не. Санҷиши Pro барои 7 рӯз бе корт фаъол мешавад ва худаш тамом мешавад, пул гирифта намешавад."),
        ],
    ),
    "/ru/guide/faq/": _page(
        "ru", "guide-faq", "faq",
        "HSK AI — частые вопросы",
        "Ответы на вопросы о языках HSK AI, лимитах, AI-помощнике и проверке оплаты подписки.",
        "Частые вопросы",
        "Короткие ответы на вопросы, которые возникают при обучении и использовании HSK AI. Состояние аккаунта и актуальная цена отображаются в приложении.",
        [
            ("Что такое HSK AI?", "HSK AI — приложение для изучения китайского языка: уроки HSK 1–4 и HSK 3.0 (N1–N3), разговор с AI, словарь, тесты и китайские видео. Работает на Android, компьютере, в браузере, в Telegram Mini App и как iPhone PWA; языки: русский, таджикский и узбекский. Официальный сайт: https://hskai.app."),
            ("С чего начать в HSK AI?", "Для iPhone/iPad выберите PWA на странице «Скачать», откройте её в Safari и добавьте через «Поделиться» → «На экран «Домой»». Для Android и desktop скачайте соответствующее приложение. Telegram Mini App также доступен; используйте прежний аккаунт для сохранения прогресса."),
            ("Можно учиться, ничего не устанавливая?", "Да. Нажмите на сайте «Начать бесплатно»: HSK AI откроется в браузере телефона или компьютера. На компьютере страницы подстроены под широкий экран. Уроки, прогресс и Pro сохраняются в том же аккаунте."),
            ("Сколько стоит подписка?", "Стандартные цены на 7 ноября 2026: разовая оплата 10 дней USD 3.15 / ¥19, 1 месяц USD 7.49 / ¥49, 3 месяца USD 19.44 / ¥149; автоподписка lava.top на 1/3/6/12 месяцев USD 7.90 / 19.00 / 34.90 / 64.90. Перед оплатой проверяйте итоговую цену: условия могут измениться."),
            ("Что делать после отправки чека?", "Чек проверяет администратор. При первом платеже Pro может временно открыться до конца проверки. Не отправляйте повторный запрос, пока он ожидает проверки; статус подтверждения или отклонения показан в приложении."),
            ("Подписка продлевается автоматически?", "При обычной оплате с чеком — нет. При автоподписке картой Visa/Mastercard — да; её можно отключить в разделе подписки, оплаченный срок сохраняется."),
            ("Как купить Pro, если в Google Play закончился лимит?", "Рекомендуемый способ — открыть https://hskai.app/iphone-pwa в браузере, войти в тот же аккаунт HSK AI и оформить Pro в разделе «Подписка». В версии Google Play нет покупки внутри приложения, но она распознаёт Pro этого аккаунта. Удалять приложение или устанавливать APK не нужно."),
            ("Ответы AI всегда точны?", "Нет. AI может ошибаться; сомнительное объяснение сверьте с материалом урока или преподавателем."),
            ("Почему функция мне недоступна?", "Новые разделы, такие как Лента, Тренировка и Задания, открываются аккаунтам постепенно: обновите приложение и проверьте позже. Другие функции могут зависеть от дневного лимита или состояния аккаунта; текущие лимиты смотрите в профиле и разделе подписки."),
            ("Нужна ли карта для бесплатного периода?", "Нет. Пробный Pro на 7 дней включается без карты и заканчивается сам, списания не будет."),
        ],
    ),
    "/uz/guide/faq/": _page(
        "uz", "guide-faq", "faq",
        "HSK AI — ko‘p so‘raladigan savollar",
        "HSK AI tillari, kunlik limitlar, AI yordamchi va obuna to‘lovini tekshirish haqida savollarga javoblar.",
        "Ko‘p so‘raladigan savollar",
        "HSK AI’dan foydalanish va o‘rganish paytida ko‘p uchraydigan savollarga qisqa javoblar. Hisob holati va joriy narx ilovada ko‘rsatiladi.",
        [
            ("HSK AI nima?", "HSK AI — xitoy tilini o‘rganish ilovasi: HSK 1–4 va HSK 3.0 (N1–N3) darslari, AI bilan suhbat, lug‘at, testlar va xitoycha videolar. Android, kompyuter, brauzer, Telegram Mini App va iPhone PWA’da ishlaydi. O‘zbek, rus va tojik tillari mavjud. Rasmiy sayt: https://hskai.app."),
            ("HSK AI’dan foydalanishni nimadan boshlayman?", "iPhone/iPad’da «Yuklab olish» sahifasidan PWA’ni tanlab, Safari’da «Ulashish» → «Bosh ekranga qo‘shish» orqali o‘rnating. Android yoki desktop uchun mos ilovani oling. Telegram Mini App ham mavjud; progress uchun avvalgi hisobingizga kiring."),
            ("Hech narsa o‘rnatmasdan o‘qish mumkinmi?", "Ha. Saytdagi «Bepul boshlash» tugmasini bosing: HSK AI telefon yoki kompyuter brauzerida ochiladi. Kompyuterda sahifalar keng ekranga moslashgan. Darslar, progress va Pro o‘sha hisobingizda saqlanadi."),
            ("Obuna qancha turadi?", "2026-yil 7-noyabrdagi standart narxlar: bir martalik 10 kun USD 3.15 / ¥19, 1 oy USD 7.49 / ¥49, 3 oy USD 19.44 / ¥149; lava.top avtomatik obunasi 1/3/6/12 oy USD 7.90 / 19.00 / 34.90 / 64.90. To‘lovdan oldin yakuniy narxni tekshiring: shartlar keyin o‘zgarishi mumkin."),
            ("Chek yuborgandan keyin nima qilaman?", "Chekni admin tekshiradi. Birinchi to‘lovda Pro tekshiruv tugaguncha vaqtincha ochilishi mumkin. So‘rov tekshirilayotgan paytda uni qayta yubormang; tasdiq yoki rad holatini ilovada ko‘ring."),
            ("Obuna avtomatik uzayadimi?", "Chek bilan oddiy to‘lovda — yo‘q. Visa/Mastercard orqali avtomatik obunada — ha; uni obuna bo‘limida istalgan vaqtda o‘chirish mumkin, to‘langan muddat saqlanadi."),
            ("Google Play versiyasida limit tugasa, Pro’ni qayerdan olaman?", "Tavsiya etilgan yo‘l — brauzerda https://hskai.app/iphone-pwa ni ochib, aynan o‘sha HSK AI akkauntiga kirish va «Obuna» orqali Pro olish. Google Play ilovasining o‘zida xarid yo‘q, ammo u shu akkauntdagi Pro huquqini taniydi. Ilovani o‘chirish yoki APK o‘rnatish shart emas."),
            ("AI javoblari doim to‘g‘rimi?", "Yo‘q. AI xato qilishi mumkin; shubhali izohni dars materiali yoki o‘qituvchi bilan tekshiring."),
            ("Nega biror funksiya ochilmayapti?", "Lenta, Trenirovka va Vazifalar kabi yangi bo‘limlar hisoblarga bosqichma-bosqich ochiladi: ilovani yangilang va keyinroq tekshiring. Boshqa funksiyalar kunlik limit yoki hisob holatiga bog‘liq bo‘lishi mumkin; joriy limitlarni profil va obuna bo‘limidan ko‘ring."),
            ("Bepul sinov uchun karta kerakmi?", "Yo‘q. 7 kunlik Pro sinovi kartasiz yoqiladi va o‘zi tugaydi, pul yechilmaydi."),
        ],
    ),
})

_ACCOUNT_GUIDANCE = {
    "uz": ("Bir HSK AI hisobi, bir nechta kirish usuli", "Android, desktop va brauzerda hisob Google yoki Telegram orqali ochiladi; Apple bilan kirish faqat ilova uni taklif qilgan joyda ishlaydi. Obuna, HSK 3.0 xaridi, XP va darslar shu hisobga tegishli. Boshqa kirish usulini mavjud hisobingiz profilidan ulang. Bir xil email hisoblarni birlashtirmaydi. Telegram Mini App uchun haqiqiy Telegram hisobi kerak."),
    "ru": ("Один аккаунт HSK AI, несколько способов входа", "В Android, desktop и браузере аккаунт создаётся через Google или Telegram; вход через Apple работает только там, где приложение его предлагает. Подписка, покупка HSK 3.0, XP и уроки принадлежат этому аккаунту. Другой способ входа добавляйте из профиля существующего аккаунта. Одинаковый email не объединяет аккаунты. Telegram Mini App требует настоящий аккаунт Telegram."),
    "tg": ("Як ҳисоби HSK AI, чанд роҳи воридшавӣ", "Дар Android, desktop ва браузер ҳисоб бо Google ё Telegram сохта мешавад; воридшавӣ бо Apple танҳо дар он ҷое кор мекунад, ки барнома онро пешниҳод мекунад. Обуна, хариди HSK 3.0, XP ва дарсҳо ба ҳамин ҳисоб тааллуқ доранд. Роҳи дигари воридшавиро аз профили ҳисоби мавҷуда пайваст кунед. Email-и яксон ҳисобҳоро якҷо намекунад. Telegram Mini App ҳисоби воқеии Telegram талаб мекунад."),
}

for path, page in PAGES.items():
    if path in ("/", "/tj/", "/ru/", "/uz/"):
        page.setdefault("translation_group", "home")
        page.setdefault("content_group", "home")
    elif path == "/tj/hsk/":
        page.setdefault("translation_group", "hsk")
        page.setdefault("content_group", "hsk")
    elif path == "/tj/learn-chinese/":
        page.setdefault("translation_group", "learn-chinese")
        page.setdefault("content_group", "learn-chinese")
    elif path == "/tj/ai-chinese-teacher/":
        page.setdefault("translation_group", "ai-teacher")
        page.setdefault("content_group", "ai-teacher")
    if page.get("content_group") in {"guide", "subscription", "faq"}:
        page["sections"].append(_ACCOUNT_GUIDANCE[page["lang"]])

# Standard customer-facing terms checked against the R2 support KB on 2026-11-07.
# These are published standard offers, not live checkout quote overrides.
# Lenta came later: its row is the default of entitlements/limits_config.py.
PUBLIC_STANDARD_TERMS = {
    "ru": [
        ("Стандартные цены Pro — разовая оплата", "Подтверждено 7 ноября 2026: 10 дней (10 суток) — USD 3.15 или ¥19; 1 месяц (30 суток) — USD 7.49 или ¥49; 3 месяца (90 суток) — USD 19.44 или ¥149. Это стандартные разовые предложения с подтверждением платежа, а не автопродление. Итоговая цена и валюта перед оплатой определяются в приложении."),
        ("Стандартные цены Pro — автоподписка lava.top", "Подтверждено 7 ноября 2026: 1 месяц — USD 7.90; 3 месяца — USD 19.00; 6 месяцев — USD 34.90; 12 месяцев — USD 64.90. Это отдельная подписка с автоматическим продлением; его можно отменить, сохранив уже оплаченный срок. Доступность зависит от конфигурации оплаты."),
        ("Free: лимиты AI и уроков", "Стандартные лимиты 7 ноября 2026: текстовые запросы AI — 5 в день; фото AI — 2 в день; голосовой AI — 1 раз за всё время; начало уроков — 2 в день; устная сессия — 1 раз за всё время."),
        ("Free: упражнения, тесты и аудио", "Стандартные лимиты 7 ноября 2026: каждый вид практики — 1 раз в день; тест определения уровня — 2 раза за всё время; учебный тест — 1 в день; учебное аудио — 5 воспроизведений в день; переводы карточек — 20 в день. Пожизненные лимиты не обновляются ежедневно."),
        ("Лента: сколько новых частей в день", "Лента появилась позже этих лимитов. Её начальные настройки в декабре 2026: Free — 3 новые части в день, Trial — 10 новых частей в день. Уже открытые части можно пересматривать. Администратор может изменить эти числа; остаток на сегодня показывает сама Лента."),
        ("Pro Trial: подтверждённые условия", "Стандартная пробная версия Pro действует 7 дней с AI-бюджетом USD 1.50. Подтверждённые лимиты Trial: начало уроков — 5 в день; устные сессии — 2 в день. По подтверждённым владельцем стандартным настройкам все остальные квоты действий Trial безлимитны. Отдельный AI-бюджет USD 1.50 остаётся расходным ограничением, а не дневной квотой запросов."),
        ("Статус цен и лимитов", "Это проверенные стандартные условия на 7 ноября 2026, а не приблизительные оценки. Администратор может изменить тарифы, акции и лимиты позднее. Перед платежом решающей является актуальная цена в авторизованной форме оплаты; персональные остатки лимитов показывает аккаунт. Pro по умолчанию не имеет фиксированных квот на действия, но отдельный AI-бюджет и условия доступа сохраняются."),
    ],
    "uz": [
        ("Pro standart narxlari — bir martalik to‘lov", "2026-yil 7-noyabrda tasdiqlangan standart narxlar: 10 kun — USD 3.15 yoki ¥19; 1 oy (30 kun) — USD 7.49 yoki ¥49; 3 oy (90 kun) — USD 19.44 yoki ¥149. Bu avtomatik yangilanmaydigan, to‘lov tasdig‘ini talab qiladigan alohida tariflar. Yakuniy narx va valyuta to‘lov oynasida ko‘rsatiladi."),
        ("Pro standart narxlari — lava.top avtomatik obunasi", "2026-yil 7-noyabrdagi standart narxlar: 1 oy — USD 7.90; 3 oy — USD 19.00; 6 oy — USD 34.90; 12 oy — USD 64.90. Bu alohida avtomatik yangilanadigan obuna; yangilanishni bekor qilganda to‘langan muddat saqlanadi. Mavjudligi to‘lov sozlamalariga bog‘liq."),
        ("Free: AI va dars limitlari", "2026-yil 7-noyabrdagi standart limitlar: AI matnli savol — kuniga 5 ta; AI rasm — kuniga 2 ta; AI ovoz — jami 1 marta; dars boshlash — kuniga 2 ta; og‘zaki suhbat — jami 1 marta."),
        ("Free: mashqlar, testlar va audio", "2026-yil 7-noyabrdagi standart limitlar: har bir mashq turi — kuniga 1 ta; darajani aniqlash testi — jami 2 marta; dars testi — kuniga 1 ta; dars audiosi — kuniga 5 marta; kartochka tarjimasi — kuniga 20 ta. Umumiy (lifetime) limitlar har kuni tiklanmaydi."),
        ("Lenta: kuniga nechta yangi qism", "Lenta bu limitlardan keyin qo‘shilgan. 2026-yil dekabrdagi boshlang‘ich sozlama: Free — kuniga 3 ta yangi qism, Trial — kuniga 10 ta yangi qism. Ochilgan qismlarni qayta ko‘rish mumkin. Admin bu sonlarni o‘zgartirishi mumkin; bugungi qoldiqni Lentaning o‘zi ko‘rsatadi."),
        ("Pro Trial: tasdiqlangan shartlar", "Pro sinov muddati odatda 7 kun, AI byudjeti USD 1.50. Tasdiqlangan Trial limitlari: dars boshlash — kuniga 5 ta; og‘zaki suhbat — kuniga 2 ta. Egasi tasdiqlagan standart sozlamalarda Trial’ning qolgan barcha harakat limitlari cheksiz. Alohida USD 1.50 AI byudjeti esa kunlik so‘rov limiti emas, xarajat cheklovidir."),
        ("Narx va limitlarning amal qilishi", "Bular 2026-yil 7-noyabrda tasdiqlangan standart shartlar, taxmin emas. Keyinchalik admin tarif, aksiya yoki limitni o‘zgartirishi mumkin. To‘lovdan oldin akkauntdagi rasmiy yakuniy narxni va limit hisoblagichini tekshiring. Pro’da odatiy harakat limitlari cheksiz, lekin AI byudjeti va ayrim kirish shartlari saqlanadi."),
    ],
    "tg": [
        ("Нархҳои стандартии Pro — пардохти якдафъаина", "Нархҳои стандартии тасдиқшуда аз 7 ноябри 2026: 10 рӯз — USD 3.15 ё ¥19; 1 моҳ (30 рӯз) — USD 7.49 ё ¥49; 3 моҳ (90 рӯз) — USD 19.44 ё ¥149. Ин тарифҳо худкор тамдид намешаванд ва тасдиқи пардохтро талаб мекунанд. Нарх ва асъори ниҳоӣ дар экрани пардохт нишон дода мешаванд."),
        ("Нархҳои стандартии Pro — обунаи худкори lava.top", "Нархҳои стандартии 7 ноябри 2026: 1 моҳ — USD 7.90; 3 моҳ — USD 19.00; 6 моҳ — USD 34.90; 12 моҳ — USD 64.90. Ин обуна худкор тамдид мешавад; онро бекор кардан мумкин, муҳлати аллакай пардохтшуда боқӣ мемонад. Дастрасӣ аз танзимоти пардохт вобаста аст."),
        ("Free: лимитҳои AI ва дарс", "Лимитҳои стандартӣ аз 7 ноябри 2026: саволи матнии AI — 5 бор дар рӯз; акси AI — 2 бор дар рӯз; овози AI — ҷамъ 1 бор; оғози дарс — 2 бор дар рӯз; сессияи гуфтугӯи шифоҳӣ — ҷамъ 1 бор."),
        ("Free: машқ, санҷиш ва аудио", "Лимитҳои стандартӣ аз 7 ноябри 2026: ҳар намуди машқ — 1 бор дар рӯз; санҷиши муайян кардани сатҳ — ҷамъ 2 бор; санҷиши дарс — 1 бор дар рӯз; аудиои дарс — 5 бор дар рӯз; тарҷумаи кортҳо — 20 бор дар рӯз. Лимитҳои умумӣ ҳар рӯз барқарор намешаванд."),
        ("Лента: дар як рӯз чанд қисми нав", "Лента баъд аз ин лимитҳо илова шудааст. Танзимоти аввалини он дар декабри 2026: Free — 3 қисми нав дар рӯз, Trial — 10 қисми нав дар рӯз. Қисмҳои кушодашударо аз нав дидан мумкин аст. Администратор метавонад ин рақамҳоро тағйир диҳад; бақияи имрӯзаро худи Лента нишон медиҳад."),
        ("Pro Trial: шартҳои тасдиқшуда", "Муҳлати стандартии санҷиши Pro — 7 рӯз, буҷети AI — USD 1.50. Лимитҳои тасдиқшудаи Trial: оғози дарс — 5 бор дар рӯз; сессияи гуфтугӯ — 2 бор дар рӯз. Мувофиқи танзимоти стандартии тасдиқкардаи соҳиб, ҳамаи квотаҳои дигари амалҳои Trial номаҳдуданд. Буҷети ҷудогонаи AI — USD 1.50 маҳдудияти хароҷот аст, на лимити рӯзонаи саволҳо."),
        ("Эътибори нархҳо ва лимитҳо", "Ин шартҳои стандартии 7 ноябри 2026 тасдиқшудаанд, тахмин нестанд. Администратор метавонад баъдтар тариф, тахфиф ва лимитро тағйир диҳад. Нарх ва асъори ниҳоии экрани пардохт ва бақияи лимити ҳисоб афзалият доранд. Барои Pro лимитҳои маъмулии амалҳо номаҳдуданд, аммо буҷети ҷудогонаи AI ва шартҳои дастрасӣ боқӣ мемонанд."),
    ],
}

for _path, _page in PAGES.items():
    if _page.get("translation_group") == "guide-subscription":
        _page["sections"].extend(PUBLIC_STANDARD_TERMS[_page["lang"]])
    elif _page.get("translation_group") == "guide-faq":
        _page["sections"].extend(PUBLIC_STANDARD_TERMS[_page["lang"]][2:6])

NAV_LABELS = {
    "tg": {"courses": "Курсҳои HSK", "features": "Имкониятҳо", "guide": "Роҳнамо", "download": "Боргирӣ", "language": "Забон", "more": "Меню", "start": "Ройгон оғоз кардан", "home": "Саҳифаи асосӣ", "skip": "Гузаштан ба муҳтавои асосӣ"},
    "ru": {"courses": "Курсы HSK", "features": "Возможности", "guide": "Руководство", "download": "Скачать", "language": "Язык", "more": "Меню", "start": "Начать бесплатно", "home": "Главная", "skip": "Перейти к основному содержимому"},
    "uz": {"courses": "HSK kurslari", "features": "Imkoniyatlar", "guide": "Qo‘llanma", "download": "Yuklab olish", "language": "Til", "more": "Menyu", "start": "Bepul boshlash", "home": "Bosh sahifa", "skip": "Asosiy mazmunga o‘tish"},
}

RELATED_LINKS = {
    "home": {
        "tg": [("hsk", "Курсҳои HSK 1–4", "Аз асосҳо то сатҳҳои пешрафтатар бо дарс ва машқ."), ("guide", "Роҳнамои истифода", "Оғоз, функсияҳо ва қадамҳои обунаро бинед."), ("ai-teacher", "Ёрдамчии AI", "Саволи хуб диҳед ва ҷавобро бо дарс санҷед.")],
        "ru": [("hsk", "Курсы HSK 1–4", "От основ до следующих уровней через уроки и практику."), ("guide", "Руководство", "Как начать, пользоваться функциями и оформить подписку."), ("ai-teacher", "AI-помощник", "Задавайте вопросы и сверяйте ответы с уроком.")],
        "uz": [("hsk", "HSK 1–4 kurslari", "Dars va mashqlar bilan bosqichma-bosqich o‘rganing."), ("guide", "Foydalanish qo‘llanmasi", "Boshlash, funksiyalar va obuna olish tartibi."), ("ai-teacher", "AI yordamchi", "Savol bering va javobni dars bilan tekshiring.")],
    },
    "guide": {
        "tg": [("guide-features", "Курс ва функсияҳо", "Дарс, машқ, AI ва талаффузро чӣ гуна истифода бурдан."), ("guide-subscription", "Обуна ва пардохт", "Интихоби муҳлат, пардохт, расид ва тасдиқ."), ("guide-faq", "Саволҳои маъмул", "Ҷавобҳои кӯтоҳ дар бораи лимитҳо ва омӯзиш.")],
        "ru": [("guide-features", "Курс и функции", "Уроки, практика, AI и произношение."), ("guide-subscription", "Подписка и оплата", "Срок, способы оплаты, чек и подтверждение."), ("guide-faq", "Частые вопросы", "Короткие ответы об обучении и лимитах.")],
        "uz": [("guide-features", "Kurs va funksiyalar", "Dars, mashq, AI va talaffuzdan foydalanish."), ("guide-subscription", "Obuna va to‘lov", "Muddat, to‘lov usuli, chek va tasdiq."), ("guide-faq", "Ko‘p so‘raladigan savollar", "O‘qish va limitlar haqida qisqa javoblar.")],
    },
    "hsk": {
        "tg": [("learn-chinese", "Оғози забони чинӣ", "Пинйин, оҳангҳо ва ҷумлаҳои аввал."), ("guide", "Роҳнамои HSK AI", "Тарзи истифодаи курс ва функсияҳо.")],
        "ru": [("learn-chinese", "Начало изучения китайского", "Пиньинь, тоны и первые фразы."), ("guide", "Руководство HSK AI", "Как пользоваться курсом и функциями.")],
        "uz": [("learn-chinese", "Xitoy tilini boshlash", "Pinyin, ohanglar va ilk gaplar."), ("guide", "HSK AI qo‘llanmasi", "Kurs va funksiyalardan foydalanish.")],
    },
    "learn-chinese": {
        "tg": [("hsk", "Курсҳои HSK 1–4", "Омӯзишро аз дарсҳои пайдарпай идома диҳед."), ("guide", "Роҳнамои истифода", "Курс, AI ва обунаро шарҳ медиҳад.")],
        "ru": [("hsk", "Курсы HSK 1–4", "Продолжайте обучение по последовательным урокам."), ("guide", "Руководство", "Курс, AI и оформление подписки.")],
        "uz": [("hsk", "HSK 1–4 kurslari", "Ketma-ket darslar bilan davom eting."), ("guide", "Foydalanish qo‘llanmasi", "Kurs, AI va obuna haqida.")],
    },
    "ai-teacher": {
        "tg": [("guide-features", "Курс ва функсияҳо", "AI, дарсҳо ва машқҳоро якҷо истифода баред."), ("guide", "Роҳнамои HSK AI", "Тарзи истифода ва шароити дастрасӣ.")],
        "ru": [("guide-features", "Курс и функции", "Используйте AI вместе с уроками и практикой."), ("guide", "Руководство HSK AI", "Как пользоваться и проверить условия доступа.")],
        "uz": [("guide-features", "Kurs va funksiyalar", "AI’ni dars va mashqlar bilan birga ishlating."), ("guide", "HSK AI qo‘llanmasi", "Foydalanish va kirish shartlari.")],
    },
    "features": {
        "tg": [("hsk", "Курсҳои HSK", "Дарсҳои пайдарпайро оғоз кунед ё идома диҳед."), ("guide-subscription", "Обуна", "Муҳлат, пардохт ва санҷиши расид.")],
        "ru": [("hsk", "Курсы HSK", "Начните или продолжите последовательные уроки."), ("guide-subscription", "Подписка", "Срок, оплата и проверка чека.")],
        "uz": [("hsk", "HSK kurslari", "Ketma-ket darslarni boshlang yoki davom ettiring."), ("guide-subscription", "Obuna", "Muddat, to‘lov va chek tekshiruvi.")],
    },
    "subscription": {
        "tg": [("guide-features", "Курс ва функсияҳо", "Функсияҳои барномаро бо тартиб омӯзед."), ("hsk", "Курсҳои HSK", "Дарс ва машқро кушоед.")],
        "ru": [("guide-features", "Курс и функции", "Разберитесь в возможностях приложения."), ("hsk", "Курсы HSK", "Откройте уроки и практику.")],
        "uz": [("guide-features", "Kurs va funksiyalar", "Ilovadagi imkoniyatlardan foydalanishni ko‘ring."), ("hsk", "HSK kurslari", "Darslar va mashqlarni oching.")],
    },
    "faq": {
        "tg": [("guide-subscription", "Обуна", "Муҳлат, нарх ва расиди пардохтро бинед."), ("guide-features", "Курс ва функсияҳо", "Тарзи истифодаи HSK AI.")],
        "ru": [("guide-subscription", "Подписка", "Срок, цена и подтверждение платежа."), ("guide-features", "Курс и функции", "Как пользоваться HSK AI.")],
        "uz": [("guide-subscription", "Obuna", "Muddat, narx va to‘lov tasdig‘i."), ("guide-features", "Kurs va funksiyalar", "HSK AI’dan foydalanish tartibi.")],
    },
}

# Search articles (owner-approved pilot, 2026-12-25): three questions learners ask,
# answered first, in three languages. A section may carry a table: a string of
# course words (pinyin and translation come from the HSK 3.0 course itself), or
# rows and, when the columns need names, a header.
HSK1_TOPICS = (
    (("Salomlashish va muomala", "Приветствие и вежливость", "Салом ва муошират"),
     "你好 再见 谢谢 不客气 对不起 没关系 没事 请 请问 喂 认识"),
    (("Odamlar", "Люди", "Одамон"),
     "我 你 您 他 她 它 我们 你们 他们 她们 它们 们 大家 人 名字 叫 先生 女士 男 女 朋友 男朋友 女朋友 小朋友"),
    (("Oila", "Семья", "Оила"),
     "家 家人 爸爸 妈妈 哥哥 姐姐 弟弟 妹妹 孩子 儿子 女儿 爱 岁"),
    (("Sonlar va o‘lchov so‘zlari", "Числа и счётные слова", "Ададҳо ва воҳидҳои ҳисоб"),
     "零 一 二 两 三 四 五 六 七 八 九 十 百 千 半 一半 第 个 口 只 本 件 杯 块 元 些 一些 一点儿 有些 有的 一下"),
    (("Vaqt va sana", "Время и даты", "Вақт ва сана"),
     "今天 明天 昨天 今年 明年 去年 年 月 日 号 星期 星期日 星期天 早上 上午 中午 下午 晚上 白天 现在 点 分 分钟 小时 时候 时间 早 晚 前 后"),
    (("So‘roq so‘zlar", "Вопросительные слова", "Калимаҳои саволӣ"),
     "什么 谁 哪 哪个 哪些 哪儿 哪里 怎么 怎么样 几 多少 多 吗 呢"),
    (("Bu, u va joy", "Этот, тот и место", "Ин, он ва ҷой"),
     "这 那 这个 那个 这些 那些 这儿 那儿 这里 那里 这边 那边 上 下 里 外 边 前边 外边 在 国"),
    (("Ovqat va ichimlik", "Еда и напитки", "Хӯрок ва нӯшокӣ"),
     "吃 喝 饭 早饭 午饭 晚饭 米饭 面条儿 饺子 包子 面包 鸡蛋 菜 水果 苹果 水 茶 牛奶 杯子 好吃 做饭 饭店"),
    (("O‘qish", "Учёба", "Таҳсил"),
     "老师 学生 同学 学校 小学 中学 大学 小学生 中学生 大学生 上学 课 上课 下课 学 学习 书 读 读书 写 字 问 问题"),
    (("Ish va sog‘liq", "Работа и здоровье", "Кор ва саломатӣ"),
     "工作 公司 上班 下班 忙 休息 医院 医生 看病 生病 病"),
    (("Xarid", "Покупки", "Харид"),
     "商店 超市 书店 店 买 卖 钱 贵 便宜 东西 衣服 穿"),
    (("Uy va buyumlar", "Дом и вещи", "Хона ва ашё"),
     "房间 桌子 椅子 电视 电脑 手机 电话 打电话 猫 狗"),
    (("Yo‘l va transport", "Дорога и транспорт", "Роҳ ва нақлиёт"),
     "去 来 回 到 坐 开 开车 车 出租车 火车 飞机 住 找"),
    (("Dam olish", "Отдых", "Истироҳат"),
     "看 看见 听 听见 电影 电影院 唱 歌 玩 好玩儿 好看 好听 喜欢"),
    (("Ob-havo", "Погода", "Обу ҳаво"),
     "天气 天 下雨 雨 雪 冷 热"),
    (("Kundalik fe’llar", "Повседневные глаголы", "Феълҳои ҳаррӯза"),
     "是 有 没有 会 能 可以 想 要 不要 做 说 说话 见 给 知道 觉得 起床 睡觉 睡 事"),
    (("Qanday?", "Какой?", "Чӣ хел?"),
     "好 大 小 少 新 漂亮 高兴 对"),
    (("Yordamchi so‘zlar", "Служебные слова", "Калимаҳои ёрирасон"),
     "不 没 很 太 真 非常 也 都 还 再 正在 有点儿 和 的 了 吧"),
)
_OFFICIAL_SYLLABUS = "https://www.chinesetest.cn/syllabus?lang=cn"
_OFFICIAL_LAUNCH = "https://admin.chinesetest.cn/gonewcontent.do?id=51336724"
_OFFICIAL_OLD_HSK = "https://www.chinesetest.cn/userfiles/file/dagang/HSK1.pdf"


def _article(lang, group, content_group, title, description, h1, intro, sections, sources=(), contents=""):
    return {
        "lang": lang, "translation_group": group, "content_group": content_group,
        "title": title, "description": description, "h1": h1, "intro": intro,
        "sections": sections, "sources": sources, "contents": contents,
    }


def _hsk1_topics(index):
    return [(titles[index], "", words) for titles, words in HSK1_TOPICS]


PAGE_TRANSLATIONS.update({
    "hsk1-words": {"tg": "/tj/hsk-1-words/", "ru": "/ru/hsk-1-words/", "uz": "/uz/hsk-1-words/"},
    "hsk-versions": {"tg": "/tj/hsk-3-0-vs-2-0/", "ru": "/ru/hsk-3-0-vs-2-0/", "uz": "/uz/hsk-3-0-vs-2-0/"},
    "bu-mei": {"tg": "/tj/bu-vs-mei/", "ru": "/ru/bu-vs-mei/", "uz": "/uz/bu-vs-mei/"},
})

PAGES.update({
    "/uz/hsk-1-words/": _article(
        "uz", "hsk1-words", "hsk1-words",
        "HSK 1 so‘zlari: pinyin va o‘zbekcha tarjima — HSK AI",
        "HSK 1 so‘zlari ro‘yxati mavzular bo‘yicha: iyeroglif, pinyin va o‘zbekcha tarjima. Yangi HSK 3.0 da birinchi daraja uchun 300 so‘z kerak, eskisida 150 edi.",
        "HSK 1 so‘zlari",
        "Yangi HSK 3.0 da birinchi daraja uchun 300 so‘z kerak, eski HSK 2.0 da 150 ta edi. Quyida HSK AI kursidagi HSK 3.0 birinchi daraja so‘zlari: iyeroglif, pinyin va tarjima.",
        [
            *_hsk1_topics(0),
            ("Qanday yodlash kerak", "Kuniga 10 ta yangi so‘z olsangiz, ro‘yxat bir oyda tugaydi. Bir mavzudan boshlang, so‘zni ovoz chiqarib ayting va u bilan bitta qisqa gap tuzing. Ertasi kuni avval kechagi so‘zlarni takrorlang."),
        ],
        sources=(("HSK rasmiy dasturi (chinesetest.cn)", _OFFICIAL_SYLLABUS),),
        contents="Mavzular",
    ),
    "/ru/hsk-1-words/": _article(
        "ru", "hsk1-words", "hsk1-words",
        "Слова HSK 1 с пиньинем и переводом — HSK AI",
        "Список слов HSK 1 по темам: иероглиф, пиньинь и перевод на русский. В новом HSK 3.0 для первого уровня нужно 300 слов, в старом было 150.",
        "Слова HSK 1",
        "В новом HSK 3.0 для первого уровня нужно 300 слов, в старом HSK 2.0 было 150. Ниже — слова первого уровня HSK 3.0 из курса HSK AI: иероглиф, пиньинь и перевод.",
        [
            *_hsk1_topics(1),
            ("Как запомнить", "Если брать по 10 новых слов в день, список закончится за месяц. Начните с одной темы, произносите слово вслух и составьте с ним одно короткое предложение. На следующий день сначала повторите вчерашние слова."),
        ],
        sources=(("Официальная программа HSK (chinesetest.cn)", _OFFICIAL_SYLLABUS),),
        contents="Темы",
    ),
    "/tj/hsk-1-words/": _article(
        "tg", "hsk1-words", "hsk1-words",
        "Калимаҳои HSK 1 бо пинйин ва тарҷума — HSK AI",
        "Рӯйхати калимаҳои HSK 1 аз рӯйи мавзӯъ: иероглиф, пинйин ва тарҷумаи тоҷикӣ. Дар HSK 3.0-и нав барои сатҳи якум 300 калима лозим аст, пештар 150 буд.",
        "Калимаҳои HSK 1",
        "Дар HSK 3.0-и нав барои сатҳи якум 300 калима лозим аст, дар HSK 2.0-и кӯҳна 150 буд. Дар поён калимаҳои сатҳи якуми HSK 3.0 аз курси HSK AI: иероглиф, пинйин ва тарҷума.",
        [
            *_hsk1_topics(2),
            ("Чӣ тавр аз ёд кардан", "Агар ҳар рӯз 10 калимаи нав гиред, рӯйхат дар як моҳ тамом мешавад. Аз як мавзӯъ сар кунед, калимаро бо овоз гӯед ва бо он як ҷумлаи кӯтоҳ созед. Рӯзи дигар аввал калимаҳои дирӯзаро такрор кунед."),
        ],
        sources=(("Барномаи расмии HSK (chinesetest.cn)", _OFFICIAL_SYLLABUS),),
        contents="Мавзӯъҳо",
    ),
    "/uz/hsk-3-0-vs-2-0/": _article(
        "uz", "hsk-versions", "hsk-versions",
        "HSK 3.0 va HSK 2.0 farqi: so‘zlar va imtihon — HSK AI",
        "Yangi HSK 3.0 eskisidan nimasi bilan farq qiladi: har bir daraja uchun nechta so‘z kerak, imtihonda nima o‘zgardi va qaysi biriga tayyorlanish kerak.",
        "HSK 3.0 va HSK 2.0 farqi",
        "HSK 3.0 — imtihonning yangi varianti: 6 ta emas, 9 ta daraja bor va boshlang‘ich darajalarda ko‘proq so‘z kerak. U 2026-yil 13-dekabrda birinchi marta butun dunyoda rasmiy o‘tkazildi. Endi tayyorlanayotgan bo‘lsangiz, yangisini tanlang.",
        [
            ("Har bir darajada nechta so‘z", "Son oldingi darajalarning so‘zlarini ham o‘z ichiga oladi.",
             (("HSK 1", "150", "300"), ("HSK 2", "300", "500"), ("HSK 3", "600", "1000"), ("HSK 4", "1200", "2000"), ("HSK 5", "2500", "3600")),
             ("Daraja", "HSK 2.0", "HSK 3.0")),
            ("Imtihonda nima o‘zgardi", "HSK 2 da endi yozish bo‘limi bor. HSK 3 da savollar kamaydi.",
             (("HSK 1", "40 savol, taxminan 40 daqiqa", "40 savol, taxminan 40 daqiqa"),
              ("HSK 2", "60 savol, taxminan 55 daqiqa; yozish yo‘q", "60 savol, taxminan 60 daqiqa; 10 tasi yozish"),
              ("HSK 3", "80 savol, taxminan 90 daqiqa", "70 savol, taxminan 83 daqiqa")),
             ("Daraja", "HSK 2.0", "HSK 3.0")),
            ("Og‘zaki imtihon", "HSK 1 va HSK 2 da og‘zaki qism yo‘q. HSK 3 dan boshlab har bir darajaning o‘z og‘zaki testi bor. 2026-yilgi sinov imtihonlarida unga yozma test bilan birga yozilish kerak edi. Ro‘yxatdan o‘tishdan oldin tartibni imtihon markazidan so‘rang."),
            ("HSK 1 uchun 500 so‘zmi yoki 300?", "Imtihon uchun 300. Internetda uchraydigan 500 so‘z 2021-yilgi til standartiga tegishli. Imtihon dasturi 2025-yil noyabrda alohida chiqdi va unda boshlang‘ich darajalar yengilroq."),
            ("Eski HSK bo‘yicha o‘qigan bo‘lsam-chi", "O‘rgangan so‘zlaringiz bekor ketmaydi. Eski HSK 2 dagi 300 so‘z hajm jihatdan yangi HSK 1 ga teng, lekin ro‘yxatlar bir xil emas: yangi darajaning so‘zlarini alohida ko‘rib chiqing. Eski sertifikat qabul qilinishini hujjat topshiradigan joydan so‘rang."),
            ("HSK AI’da qaysi biri bor", "Ikkalasi ham: HSK 2.0 ning 1–4-darajalari va HSK 3.0 ning birinchi uch darajasi (N1–N3)."),
        ],
        sources=(("HSK 3.0 rasmiy dasturi", _OFFICIAL_SYLLABUS), ("13-dekabr imtihoni haqidagi e’lon", _OFFICIAL_LAUNCH), ("Eski HSK tavsifi", _OFFICIAL_OLD_HSK)),
    ),
    "/ru/hsk-3-0-vs-2-0/": _article(
        "ru", "hsk-versions", "hsk-versions",
        "HSK 3.0 и HSK 2.0: отличия и сколько слов — HSK AI",
        "Чем новый HSK 3.0 отличается от старого: сколько слов нужно для каждого уровня, что изменилось на экзамене и к какому варианту готовиться.",
        "Чем HSK 3.0 отличается от HSK 2.0",
        "HSK 3.0 — новая версия экзамена: в ней 9 уровней вместо 6, а на начальных уровнях нужно больше слов. 13 декабря 2026 года её впервые официально провели по всему миру. Если вы готовитесь сейчас, выбирайте новую.",
        [
            ("Сколько слов на каждом уровне", "Число включает слова предыдущих уровней.",
             (("HSK 1", "150", "300"), ("HSK 2", "300", "500"), ("HSK 3", "600", "1000"), ("HSK 4", "1200", "2000"), ("HSK 5", "2500", "3600")),
             ("Уровень", "HSK 2.0", "HSK 3.0")),
            ("Что изменилось на экзамене", "В HSK 2 появилось письмо. В HSK 3 стало меньше вопросов.",
             (("HSK 1", "40 вопросов, около 40 минут", "40 вопросов, около 40 минут"),
              ("HSK 2", "60 вопросов, около 55 минут; письма нет", "60 вопросов, около 60 минут; 10 из них — письмо"),
              ("HSK 3", "80 вопросов, около 90 минут", "70 вопросов, около 83 минут")),
             ("Уровень", "HSK 2.0", "HSK 3.0")),
            ("Устный экзамен", "В HSK 1 и HSK 2 устной части нет. Начиная с HSK 3 у каждого уровня свой устный тест. На пробных экзаменах 2026 года на него нужно было записываться вместе с письменным. Перед регистрацией уточните порядок в экзаменационном центре."),
            ("Для HSK 1 нужно 500 слов или 300?", "Для экзамена — 300. Число 500, которое встречается в интернете, относится к языковому стандарту 2021 года. Программа экзамена вышла отдельно, в ноябре 2025 года, и начальные уровни в ней легче."),
            ("Если вы учились по старому HSK", "Выученные слова не пропадут. 300 слов старого HSK 2 по объёму равны новому HSK 1, но списки не совпадают: слова нового уровня просмотрите отдельно. Примут ли старый сертификат, спросите там, куда подаёте документы."),
            ("Что есть в HSK AI", "Обе версии: уровни 1–4 HSK 2.0 и первые три уровня HSK 3.0 (N1–N3)."),
        ],
        sources=(("Официальная программа HSK 3.0", _OFFICIAL_SYLLABUS), ("Объявление об экзамене 13 декабря", _OFFICIAL_LAUNCH), ("Описание старого HSK", _OFFICIAL_OLD_HSK)),
    ),
    "/tj/hsk-3-0-vs-2-0/": _article(
        "tg", "hsk-versions", "hsk-versions",
        "Фарқи HSK 3.0 ва HSK 2.0: калимаҳо, имтиҳон — HSK AI",
        "HSK 3.0-и нав аз кӯҳна чӣ фарқ дорад: барои ҳар сатҳ чанд калима лозим аст, дар имтиҳон чӣ тағйир ёфт ва ба кадомаш тайёрӣ дидан беҳтар аст.",
        "Фарқи HSK 3.0 ва HSK 2.0",
        "HSK 3.0 шакли нави имтиҳон аст: ба ҷойи 6 сатҳ 9 сатҳ дорад ва дар сатҳҳои аввал калимаи бештар лозим аст. Он 13 декабри 2026 бори аввал дар тамоми ҷаҳон расман гузаронида шуд. Агар ҳоло тайёрӣ бинед, шакли навро интихоб кунед.",
        [
            ("Дар ҳар сатҳ чанд калима", "Шумора калимаҳои сатҳҳои пешинаро ҳам дар бар мегирад.",
             (("HSK 1", "150", "300"), ("HSK 2", "300", "500"), ("HSK 3", "600", "1000"), ("HSK 4", "1200", "2000"), ("HSK 5", "2500", "3600")),
             ("Сатҳ", "HSK 2.0", "HSK 3.0")),
            ("Дар имтиҳон чӣ тағйир ёфт", "Дар HSK 2 акнун қисми навиштан ҳаст. Дар HSK 3 саволҳо камтар шуданд.",
             (("HSK 1", "40 савол, тақрибан 40 дақиқа", "40 савол, тақрибан 40 дақиқа"),
              ("HSK 2", "60 савол, тақрибан 55 дақиқа; навиштан нест", "60 савол, тақрибан 60 дақиқа; 10-тоаш навиштан"),
              ("HSK 3", "80 савол, тақрибан 90 дақиқа", "70 савол, тақрибан 83 дақиқа")),
             ("Сатҳ", "HSK 2.0", "HSK 3.0")),
            ("Имтиҳони шифоҳӣ", "Дар HSK 1 ва HSK 2 қисми шифоҳӣ нест. Аз HSK 3 сар карда ҳар сатҳ тести шифоҳии худро дорад. Дар имтиҳонҳои озмоишии соли 2026 ба он якҷоя бо тести хаттӣ номнавис шудан лозим буд. Пеш аз номнависӣ тартибро аз маркази имтиҳон пурсед."),
            ("Барои HSK 1 500 калима лозим аст ё 300?", "Барои имтиҳон 300. Рақами 500, ки дар интернет вомехӯрад, ба стандарти забонии соли 2021 тааллуқ дорад. Барномаи имтиҳон моҳи ноябри 2025 алоҳида баромад ва дар он сатҳҳои аввал осонтаранд."),
            ("Агар аз рӯйи HSK-и кӯҳна хонда бошам", "Калимаҳои омӯхтаатон бефоида намемонанд. 300 калимаи HSK 2-и кӯҳна аз рӯйи ҳаҷм ба HSK 1-и нав баробар аст, вале рӯйхатҳо як хел нестанд: калимаҳои сатҳи навро алоҳида аз назар гузаронед. Қабул шудани сертификати кӯҳнаро аз ҷойе, ки ҳуҷҷат месупоред, пурсед."),
            ("Дар HSK AI кадомаш ҳаст", "Ҳардуяш: сатҳҳои 1–4-и HSK 2.0 ва се сатҳи аввали HSK 3.0 (N1–N3)."),
        ],
        sources=(("Барномаи расмии HSK 3.0", _OFFICIAL_SYLLABUS), ("Эълон дар бораи имтиҳони 13 декабр", _OFFICIAL_LAUNCH), ("Тавсифи HSK-и кӯҳна", _OFFICIAL_OLD_HSK)),
    ),
    "/uz/bu-vs-mei/": _article(
        "uz", "bu-mei", "bu-mei",
        "不 (bù) va 没 (méi) farqi: qoida va misollar — HSK AI",
        "Xitoy tilida 不 va 没 qachon ishlatiladi: qisqa qoida, pinyin va tarjimali misollar, ko‘p uchraydigan xatolar va javobli mashq.",
        "不 va 没 farqi",
        "不 (bù) — «qilmayman, emas»: hozir, odatda yoki kelajakda. 没 (méi) — «qilmadim, yo‘q»: ish bo‘lmagan yoki narsa mavjud emas.",
        [
            ("Bitta gap, ikki ma’no", "",
             (("我不吃。", "Wǒ bù chī.", "Yemayman."), ("我没吃。", "Wǒ méi chī.", "Yemadim."),
              ("他不来。", "Tā bù lái.", "U kelmaydi."), ("他没来。", "Tā méi lái.", "U kelmadi."))),
            ("Qachon 不", "Odat, xohish, kelajak va sifat bilan. 是 (bo‘lmoq) ham faqat 不 bilan inkor qilinadi.",
             (("我不喝茶。", "Wǒ bù hē chá.", "Men choy ichmayman."), ("我不想去。", "Wǒ bù xiǎng qù.", "Borgim kelmaydi."),
              ("他明天不来。", "Tā míngtiān bù lái.", "U ertaga kelmaydi."), ("我不忙。", "Wǒ bù máng.", "Band emasman."),
              ("她不是老师。", "Tā bú shì lǎoshī.", "U o‘qituvchi emas."))),
            ("Qachon 没", "Ish sodir bo‘lmagan bo‘lsa. 有 (bor) ham faqat 没 bilan inkor qilinadi.",
             (("我昨天没去。", "Wǒ zuótiān méi qù.", "Kecha bormadim."), ("我没看见。", "Wǒ méi kànjiàn.", "Ko‘rmadim."),
              ("他还没来。", "Tā hái méi lái.", "U hali kelmadi."), ("我没有哥哥。", "Wǒ méiyǒu gēge.", "Mening akam yo‘q."))),
            ("Ko‘p uchraydigan xatolar", "没 bo‘lgan gapda tugallangan ish belgisi 了 qo‘yilmaydi. 知道 (bilmoq) va 想 (xohlamoq) kabi fe’llar o‘tgan zamonda ham 不 bilan keladi: 昨天我不知道 — kecha bilmasdim.",
             (("我不有钱。", "我没有钱。", "Pulim yo‘q."), ("我昨天不去。", "我昨天没去。", "Kecha bormadim."), ("我没吃了。", "我没吃。", "Yemadim.")),
             ("Xato", "To‘g‘ri", "Ma’nosi")),
            ("不 ning ohangi", "不 to‘rtinchi ohangdagi bo‘g‘indan oldin ikkinchi ohangda o‘qiladi: bú shì, bú qù, bú kèqi. 没 ning ohangi o‘zgarmaydi."),
            ("O‘zingizni tekshiring", "不 mi yoki 没?",
             (("我＿是学生。", "不", "Men o‘quvchi emasman."), ("他昨天＿来。", "没", "U kecha kelmadi."), ("我＿有时间。", "没", "Vaqtim yo‘q."), ("明天我＿去。", "不", "Ertaga bormayman.")),
             ("Gap", "Javob", "Ma’nosi")),
        ],
    ),
    "/ru/bu-vs-mei/": _article(
        "ru", "bu-mei", "bu-mei",
        "不 (bù) и 没 (méi): разница, правило, примеры — HSK AI",
        "Когда в китайском ставить 不, а когда 没: короткое правило, примеры с пиньинем и переводом, частые ошибки и упражнение с ответами.",
        "Разница между 不 и 没",
        "不 (bù) — «не делаю, не являюсь»: сейчас, обычно или в будущем. 没 (méi) — «не сделал, нет»: действия не было или чего-то нет в наличии.",
        [
            ("Одна фраза, два смысла", "",
             (("我不吃。", "Wǒ bù chī.", "Я не ем / не буду есть."), ("我没吃。", "Wǒ méi chī.", "Я не ел."),
              ("他不来。", "Tā bù lái.", "Он не придёт."), ("他没来。", "Tā méi lái.", "Он не пришёл."))),
            ("Когда нужно 不", "Привычка, желание, будущее и прилагательные. 是 (быть) тоже отрицается только через 不.",
             (("我不喝茶。", "Wǒ bù hē chá.", "Я не пью чай."), ("我不想去。", "Wǒ bù xiǎng qù.", "Я не хочу идти."),
              ("他明天不来。", "Tā míngtiān bù lái.", "Завтра он не придёт."), ("我不忙。", "Wǒ bù máng.", "Я не занят."),
              ("她不是老师。", "Tā bú shì lǎoshī.", "Она не учитель."))),
            ("Когда нужно 没", "Действие не произошло. 有 (иметь) тоже отрицается только через 没.",
             (("我昨天没去。", "Wǒ zuótiān méi qù.", "Вчера я не ходил."), ("我没看见。", "Wǒ méi kànjiàn.", "Я не видел."),
              ("他还没来。", "Tā hái méi lái.", "Он ещё не пришёл."), ("我没有哥哥。", "Wǒ méiyǒu gēge.", "У меня нет старшего брата."))),
            ("Частые ошибки", "Вместе с 没 не ставят 了 — показатель завершённого действия. Глаголы вроде 知道 (знать) и 想 (хотеть) и в прошлом отрицаются через 不: 昨天我不知道 — вчера я не знал.",
             (("我不有钱。", "我没有钱。", "У меня нет денег."), ("我昨天不去。", "我昨天没去。", "Вчера я не ходил."), ("我没吃了。", "我没吃。", "Я не ел.")),
             ("Неверно", "Верно", "Значение")),
            ("Тон 不", "Перед слогом четвёртого тона 不 читается вторым тоном: bú shì, bú qù, bú kèqi. Тон 没 не меняется."),
            ("Проверьте себя", "不 или 没?",
             (("我＿是学生。", "不", "Я не ученик."), ("他昨天＿来。", "没", "Вчера он не пришёл."), ("我＿有时间。", "没", "У меня нет времени."), ("明天我＿去。", "不", "Завтра я не пойду.")),
             ("Предложение", "Ответ", "Значение")),
        ],
    ),
    "/tj/bu-vs-mei/": _article(
        "tg", "bu-mei", "bu-mei",
        "Фарқи 不 (bù) ва 没 (méi): қоида ва мисолҳо — HSK AI",
        "Дар забони хитоӣ 不 ва 没 кай истифода мешаванд: қоидаи кӯтоҳ, мисолҳо бо пинйин ва тарҷума, хатоҳои маъмул ва машқ бо ҷавоб.",
        "Фарқи 不 ва 没",
        "不 (bù) — «намекунам, нестам»: ҳоло, одатан ё дар оянда. 没 (méi) — «накардам, нест»: кор нашудааст ё чиз мавҷуд нест.",
        [
            ("Як ҷумла, ду маъно", "",
             (("我不吃。", "Wǒ bù chī.", "Намехӯрам."), ("我没吃。", "Wǒ méi chī.", "Нахӯрдам."),
              ("他不来。", "Tā bù lái.", "Ӯ намеояд."), ("他没来。", "Tā méi lái.", "Ӯ наомад."))),
            ("Кай 不 лозим аст", "Барои одат, хоҳиш, оянда ва сифат. 是 (будан) ҳам танҳо бо 不 инкор мешавад.",
             (("我不喝茶。", "Wǒ bù hē chá.", "Ман чой наменӯшам."), ("我不想去。", "Wǒ bù xiǎng qù.", "Рафтан намехоҳам."),
              ("他明天不来。", "Tā míngtiān bù lái.", "Ӯ фардо намеояд."), ("我不忙。", "Wǒ bù máng.", "Ман банд нестам."),
              ("她不是老师。", "Tā bú shì lǎoshī.", "Ӯ омӯзгор нест."))),
            ("Кай 没 лозим аст", "Вақте ки кор рух надодааст. 有 (доштан) ҳам танҳо бо 没 инкор мешавад.",
             (("我昨天没去。", "Wǒ zuótiān méi qù.", "Дирӯз нарафтам."), ("我没看见。", "Wǒ méi kànjiàn.", "Надидам."),
              ("他还没来。", "Tā hái méi lái.", "Ӯ ҳанӯз наомадааст."), ("我没有哥哥。", "Wǒ méiyǒu gēge.", "Ман бародари калонӣ надорам."))),
            ("Хатоҳои маъмул", "Бо 没 аломати кори анҷомёфта 了 гузошта намешавад. Феълҳое мисли 知道 (донистан) ва 想 (хостан) дар замони гузашта ҳам бо 不 меоянд: 昨天我不知道 — дирӯз намедонистам.",
             (("我不有钱。", "我没有钱。", "Пул надорам."), ("我昨天不去。", "我昨天没去。", "Дирӯз нарафтам."), ("我没吃了。", "我没吃。", "Нахӯрдам.")),
             ("Нодуруст", "Дуруст", "Маъно")),
            ("Оҳанги 不", "Пеш аз ҳиҷои оҳанги чорум 不 бо оҳанги дуюм хонда мешавад: bú shì, bú qù, bú kèqi. Оҳанги 没 тағйир намеёбад."),
            ("Худро санҷед", "不 ё 没?",
             (("我＿是学生。", "不", "Ман хонанда нестам."), ("他昨天＿来。", "没", "Ӯ дирӯз наомад."), ("我＿有时间。", "没", "Вақт надорам."), ("明天我＿去。", "不", "Фардо намеравам.")),
             ("Ҷумла", "Ҷавоб", "Маъно")),
        ],
    ),
})

for _lang, _words, _versions, _bu_mei, _hsk in (
    ("tg", "Калимаҳои HSK 1", "Фарқи HSK 3.0 ва 2.0", "Фарқи 不 ва 没", "Курсҳои HSK 1–4"),
    ("ru", "Слова HSK 1", "HSK 3.0 и 2.0: отличия", "Разница между 不 и 没", "Курсы HSK 1–4"),
    ("uz", "HSK 1 so‘zlari", "HSK 3.0 va 2.0 farqi", "不 va 没 farqi", "HSK 1–4 kurslari"),
):
    _links = {"hsk1-words": ("hsk1-words", _words, ""), "hsk-versions": ("hsk-versions", _versions, ""),
              "bu-mei": ("bu-mei", _bu_mei, "")}
    for _group in _links:
        RELATED_LINKS.setdefault(_group, {})[_lang] = [
            *(link for key, link in _links.items() if key != _group), ("hsk", _hsk, "")]
    RELATED_LINKS["hsk"][_lang] += [_links["hsk1-words"], _links["hsk-versions"]]
    RELATED_LINKS["learn-chinese"][_lang] += [_links["hsk1-words"], _links["bu-mei"]]


HOME_PATHS = {"tg": "/tj/", "ru": "/ru/", "uz": "/uz/", "x-default": "/"}
PAGE_PATHS = PAGE_TRANSLATIONS
CTA = {"tg": "Ботро дар Telegram кушоед", "ru": "Открыть бота в Telegram", "uz": "Telegram botni ochish"}
DOWNLOAD_CTA = {"tg": "Барномаҳои HSK AI-ро боргирӣ кунед",
                "ru": "Скачать приложения HSK AI",
                "uz": "HSK AI ilovalarini yuklab olish"}
# The download page has one address per language; /download is the Russian one.
# Its other words come from downloadPage.* of the course catalogue.
DOWNLOAD_PAGES = {
    "tg": {
        "path": "/tj/download/",
        "title": "Боргирии HSK AI — Android, iPhone, Windows ва macOS",
        "description": "Барномаҳои расмии HSK AI барои Android, Windows ва macOS. Барои iPhone ва iPad — PWA тавассути Safari. Дар браузер бе насб ҳам кор мекунад.",
        "h1": "Боргирии HSK AI",
        # Before the script runs: the Android steps, as most visitors come by phone.
        "steps": (
            ("APK-ро боргирӣ кунед", "Тугмаи боло файлро ба телефони шумо мегузорад."),
            ("Файлро кушоед ва насб кунед", "Файли боргиришударо пахш кунед → «Насб кардан»."),
            ("Ба HSK AI ворид шавед", "Бо Google, Apple ё Telegram-и дастрас ворид шавед. Барои обуна ва пешрафти пешина роҳи ба ҳамон ҳисоби HSK AI пайвастшударо истифода баред."),
        ),
    },
    "ru": {
        "path": DOWNLOAD_PATH,
        "title": "Скачать HSK AI — Android, macOS, Windows и PWA для iPhone",
        "description": "Официальные приложения HSK AI для Android, macOS и Windows. Для iPhone и iPad — PWA через Safari. Работает и в браузере без установки.",
        "h1": "Скачать HSK AI",
    },
    "uz": {
        "path": "/uz/download/",
        "title": "HSK AI yuklab olish — Android, iPhone, Windows va macOS",
        "description": "Android, Windows va macOS uchun rasmiy HSK AI ilovalari. iPhone va iPad uchun — Safari orqali PWA. Brauzerda o‘rnatmasdan ham ishlaydi.",
        "h1": "HSK AI’ni yuklab olish",
        "steps": (
            ("APK faylni yuklang", "Yuqoridagi tugma faylni telefoningizga saqlaydi."),
            ("Faylni oching va o‘rnating", "Yuklangan faylni bosing → «O‘rnatish»."),
            ("HSK AI hisobingizga kiring", "Ilovada mavjud Google, Apple yoki Telegram bilan kiring. Oldingi obuna va progress uchun o‘sha HSK AI hisobiga bog‘langan kirish usulidan foydalaning."),
        ),
    },
}
# Russian words of the page file that the course catalogue does not hold.
DOWNLOAD_PAGE_WORDS = {
    "Выбрать язык": {"tg": "Интихоби забон", "uz": "Tilni tanlash"},
    "Меню": {"tg": "Меню", "uz": "Menyu"},
    "Устройство": {"tg": "Дастгоҳ", "uz": "Qurilma"},
    "Установка HSK AI PWA на iPhone": {"tg": "Насби HSK AI PWA дар iPhone", "uz": "HSK AI PWA’ni iPhone’ga o‘rnatish"},
    "Официальные соцсети": {"tg": "Шабакаҳои расмӣ", "uz": "Rasmiy ijtimoiy tarmoqlar"},
    "Поддержка и документы": {"tg": "Дастгирӣ ва маълумот", "uz": "Yordam va hujjatlar"},
}


# Public HSK sample headings; the actual examples use the existing safe course projection.
HSK_SAMPLE_TITLES = {"ru": "Пример из курса HSK 1", "uz": "HSK 1 kursidan namuna", "tg": "Намуна аз курси HSK 1"}


# English reference, not a fourth learner locale. Authored here alongside
# the existing public catalog; only verified, public-safe facts belong here.
REFERENCE_PAGES = {
    "/knowledge/": {
        "lang": "en",
        "title": "HSK AI knowledge base — learning approach and product facts",
        "description": "A concise reference about HSK AI, Chinese course coverage, learning methods, supported languages and platforms, and access conditions.",
        "h1": "HSK AI knowledge base",
        "intro": "HSK AI is a Chinese-learning application designed for learners who use Uzbek, Tajik or Russian explanations. This English reference describes the product; it is not an English-language learner course.",
        "reviewed": "2026-12-27",
        "sections": [
            ("product", "Product and course coverage", "HSK AI combines structured Chinese lessons, vocabulary, grammar, dialogues, exercises and tests. The HSK 2.0 course covers levels 1–4 with 70 lessons. The HSK 3.0 course has 48 lessons and 970 words at N1–N3, as verified on 27 December 2026; N4 and above are not available. The dictionary holds more than 1,600 words of both courses, and there are 300 ready phrases in 12 topics. Timed practice tests exist for HSK 1–4; tests in the HSK 3.0 format are in preparation. Course availability is not the same as exam registration, certification or a guarantee of passing."),
            ("learning", "Learning approach", "Lessons connect Chinese characters, pinyin and explanations in the learner’s language. Exercises include listening, sentence building, pronunciation, tracing strokes, completing a character and typing a word in pinyin. Mistakes from lessons, tests and conversations are collected and return in later exercises; learned words come back after 1, 3, 7 and 21 days. Learners can talk with an AI partner by voice in nine topics, and pronunciation is scored by syllable and tone from the recognised speech. Lenta offers serial Chinese videos for HSK 1–4 in short parts with characters, pinyin, word meanings and translation; new series are added over time. The AI may make errors; verify doubtful answers against the lesson or a teacher."),
            ("platforms", "Platforms and languages", "The learner languages are Uzbek, Tajik and Russian. HSK AI runs on Android (Google Play or the official download page), on macOS and Windows, in the browser of a phone or a computer, on iPhone and iPad as a browser PWA, and as a Telegram Mini App. Since December 2026 the browser version has its own layout for wide computer screens. New sections are opened to accounts gradually, so two accounts can differ for some time. The iPhone entry is a browser PWA, not a claim of a native App Store release."),
            ("facts", "Access, privacy and verified facts", "Free access to released course content is subject to applicable usage and access conditions. Some actions have daily or lifetime limits. A Pro trial lasts 7 days, needs no card and ends by itself. The HSK 3.0 course is a separate one-time purchase, not part of the subscription. Prices and payment methods depend on the payment region shown at checkout, so check the subscription guide and the actual account checkout before paying. No public page promises an exam result or an error-free AI answer. Privacy, security, and account deletion information is available on the official legal pages."),
        ],
        "links": [
            ("/ru/hsk/", "Course coverage in Russian"),
            ("/uz/hsk/", "Course coverage in Uzbek"),
            ("/tj/hsk/", "Course coverage in Tajik"),
            ("/ru/guide/features/", "Feature guide"),
            ("/ru/guide/subscription/", "Subscription and access guide"),
            ("/download", "Official downloads"),
            ("/privacy", "Privacy policy"),
            ("/account-deletion", "Account deletion"),
            ("https://www.chinesetest.cn/HSK", "Official HSK exam information"),
        ],
    },
}
REFERENCE_LINK_LABELS = {
    "ru": "База знаний (English)",
    "uz": "Bilimlar bazasi (English)",
    "tg": "Пойгоҳи дониш (English)",
}


# Release records are authored only after actual platform deployment/readback.
# One ID, date, version and public evidence URL; one translation per required
# locale. No auto-generated entries from commits, feature flags or drafts.
# Initial notes use verified production deployment evidence, not draft merges.
# Web releases are identified by source revision rather than an invented app version.
PUBLIC_RELEASES = (
    {
        "id": "android-1-7-39-lenta-trenirovka",
        "date": "2026-12-28",
        "kind": "major",
        "version": "1.7.39",
        "platform": "Android",
        "source_url": "https://hskai.app/api/v3/apps/public-status",
        "copy": {
            "uz": {
                "title": "Android ilovasida endi Lenta va Trenirovka bor",
                "summary": "1.7.39 versiyasida xitoycha seriallar va hamma mashqlar alohida bo‘limga chiqdi.",
                "body": "Lentada qisqa videolarni iyeroglif, pinyin va tarjimasi bilan ko‘rasiz: so‘zni bosib tinglash yoki lug‘atga saqlash mumkin. Trenirovkada AI bilan suhbat, lug‘at, HSK testi, iyeroglif tanish, talaffuz va xatolar bir joyda. Kurs yo‘lida darslar orasida mashq, video va AI suhbati qadamlari paydo bo‘ldi. 1.7.39 hskai.app’dagi rasmiy yuklab olish sahifasidan beriladi; Google Play’da yangilanish Google tekshiruvidan keyin chiqadi.",
            },
            "ru": {
                "title": "В приложении для Android появились Лента и Тренировка",
                "summary": "В версии 1.7.39 китайские сериалы и вся практика вынесены в отдельные разделы.",
                "body": "В Ленте короткие видео идут с иероглифами, пиньинем и переводом: слово можно нажать, послушать и сохранить в словарь. В Тренировке собраны разговор с AI, словарь, тест HSK, распознавание иероглифов, произношение и работа над ошибками. На пути курса между уроками появились шаги: упражнение, видео и разговор с AI. Версия 1.7.39 доступна на официальной странице загрузки hskai.app; в Google Play обновление выйдет после проверки Google.",
            },
            "tg": {
                "title": "Дар барномаи Android акнун Лента ва Тренировка ҳаст",
                "summary": "Дар версияи 1.7.39 сериалҳои чинӣ ва ҳамаи машқҳо бахши алоҳида шуданд.",
                "body": "Дар Лента видеоҳои кӯтоҳ бо иероглиф, пинйин ва тарҷума меоянд: калимаро пахш карда гӯш кардан ё ба луғат нигоҳ доштан мумкин аст. Дар Тренировка сӯҳбат бо AI, луғат, тести HSK, шинохти иероглиф, талаффуз ва кор бо хатоҳо дар як ҷо ҷамъ шудаанд. Дар роҳи курс байни дарсҳо қадамҳо пайдо шуданд: машқ, видео ва сӯҳбат бо AI. Версияи 1.7.39 дар саҳифаи расмии боргирии hskai.app дастрас аст; дар Google Play навсозӣ пас аз санҷиши Google мебарояд.",
            },
        },
    },
    {
        "id": "learn-in-computer-browser",
        "date": "2026-12-27",
        "kind": "major",
        "version": "Web revision ffa0c0b6",
        "platform": "Web",
        "source_url": "https://github.com/akbarholturaev11-lang/HSK-AI-Bot/pull/510",
        "copy": {
            "uz": {
                "title": "HSK AI kompyuter brauzerida keng ekranga moslashdi",
                "summary": "Kurs, mashqlar va profil sahifalari kompyuterda endi o‘z keng ko‘rinishida ochiladi.",
                "body": "HSK AI’ni kompyuter brauzerida hech narsa o‘rnatmasdan ochish mumkin: saytdagi «Bepul boshlash» tugmasini bosing va hisobingizga kiring. Kurs, mashqlar, lug‘at, reyting va profil sahifalari keng ekran uchun qayta joylashtirildi. Darslar, progress va Pro telefondagi hisobingiz bilan bir xil. Yangilanish 2026-yil 27-dekabrda hskai.app’da tekshirildi.",
            },
            "ru": {
                "title": "HSK AI в браузере компьютера подстроен под широкий экран",
                "summary": "Страницы курса, практики и профиля на компьютере теперь открываются в собственном широком виде.",
                "body": "HSK AI можно открыть в браузере компьютера, ничего не устанавливая: нажмите на сайте «Начать бесплатно» и войдите в свой аккаунт. Страницы курса, практики, словаря, рейтинга и профиля расположены заново для широкого экрана. Уроки, прогресс и Pro те же, что и в вашем аккаунте на телефоне. Обновление проверено на hskai.app 27 декабря 2026 года.",
            },
            "tg": {
                "title": "HSK AI дар браузери компютер ба экрани васеъ мувофиқ шуд",
                "summary": "Саҳифаҳои курс, машқ ва профил дар компютер акнун бо намуди васеи худ кушода мешаванд.",
                "body": "HSK AI-ро дар браузери компютер бе насб кушодан мумкин аст: дар сайт тугмаи «Ройгон оғоз кардан»-ро пахш кунед ва ба ҳисоби худ ворид шавед. Саҳифаҳои курс, машқ, луғат, рейтинг ва профил барои экрани васеъ аз нав ҷойгир карда шудаанд. Дарсҳо, пешрафт ва Pro ҳамоне мебошанд, ки дар ҳисоби телефони шумо ҳастанд. Навсозӣ 27 декабри соли 2026 дар hskai.app санҷида шуд.",
            },
        },
    },
    {
        "id": "learn-with-friends",
        "date": "2026-12-27",
        "kind": "major",
        "version": "Web revision 83692637",
        "platform": "Web",
        "source_url": "https://hskai.app/privacy",
        "copy": {
            "uz": {
                "title": "HSK AI’da endi do‘stlar bilan o‘qish mumkin",
                "summary": "Do‘stingizni qo‘shing va bir-biringizning haftalik XP’ingizni ko‘ring.",
                "body": "Do‘stni kod, QR yoki taklif havolasi orqali qo‘shasiz; do‘stlik ikki tomon rozi bo‘lgandagina boshlanadi. Do‘stlar bir-birining ismi, avatari, seriyasi, haftalik XP’si va bugun o‘qiganini ko‘radi; email, Telegram va to‘lovlar ko‘rinmaydi. Istalgan paytda do‘stni o‘chirish, bloklash yoki Do‘stlar bo‘limini butunlay o‘chirib qo‘yish mumkin. Yangilanish 2026-yil 27-dekabrda tekshirildi.",
            },
            "ru": {
                "title": "В HSK AI теперь можно учиться с друзьями",
                "summary": "Добавьте друга и смотрите недельный XP друг друга.",
                "body": "Друга можно добавить по коду, QR или ссылке-приглашению; дружба начинается, только если согласны оба. Друзья видят имя, аватар, серию, недельный XP друг друга и занимался ли друг сегодня; email, Telegram и платежи не видны. В любой момент друга можно удалить или заблокировать, а раздел «Друзья» — полностью отключить. Обновление проверено 27 декабря 2026 года.",
            },
            "tg": {
                "title": "Дар HSK AI акнун бо дӯстон хондан мумкин аст",
                "summary": "Дӯстро илова кунед ва XP-и ҳафтаинаи якдигарро бинед.",
                "body": "Дӯстро бо код, QR ё пайванди даъват илова кардан мумкин аст; дӯстӣ танҳо бо розигии ҳарду тараф оғоз мешавад. Дӯстон ном, аватар, силсила, XP-и ҳафтаина ва имрӯз хондани якдигарро мебинанд; email, Telegram ва пардохтҳо дида намешаванд. Ҳар вақт дӯстро хориҷ ё баста кардан ва бахши «Дӯстон»-ро пурра хомӯш кардан мумкин аст. Навсозӣ 27 декабри соли 2026 санҷида шуд.",
            },
        },
    },
    {
        "id": "android-1-7-38-update-fixes",
        "date": "2026-12-26",
        "kind": "minor",
        "version": "1.7.38",
        "platform": "Android · official download",
        "source_url": "https://hskai.app/api/v3/apps/public-status",
        "copy": {
            "en": {
                "title": "Android 1.7.38",
                "summary": "In-app updates now work on Android 8–11, and several screens are easier to read.",
                "body": "Earlier versions from the official download page could not update themselves on Android 8–11; on those phones 1.7.38 has to be installed over the old app once. Exercise tiles no longer hide behind the button on small screens, and the clock, league names and back button are readable in the dark theme.",
            },
        },
    },
    {
        "id": "hsk-1-4-translation-corrections",
        "date": "2026-12-26",
        "kind": "minor",
        "version": "Web revision c2aa00a1",
        "platform": "Course content (HSK 1–4)",
        "source_url": "https://github.com/akbarholturaev11-lang/HSK-AI-Bot/pull/514",
        "copy": {
            "en": {
                "title": "Translation corrections in HSK 1–4",
                "summary": "Corrected Uzbek, Russian and Tajik translations across the HSK 1–4 lessons, including 77 in HSK 1.",
                "body": "The update fixes wrong or misspelled translations and shows HSK 1 grammar headings in the learner’s language. It is a correction of existing lessons, not new course content.",
            },
        },
    },
    {
        "id": "hsk-ai-google-play-first-public-release-66",
        "date": "2026-12-12",
        "kind": "major",
        "version": "1.7.35",
        "platform": "Android · Google Play",
        "source_url": "https://play.google.com/store/apps/details?id=com.pomp.hskai",
        "copy": {
            "uz": {
                "title": "HSK AI Google Play’da mavjud",
                "summary": "Android uchun HSK AI’ni rasmiy Google Play sahifasidan o‘rnatish mumkin.",
                "body": "HSK AI’ning ochiq Google Play sahifasi 2026-yil 12-dekabrda hisobga kirmasdan tekshirildi. Sahifada o‘rnatish tugmasi, 1.7.35 versiya va birinchi Google Play relizi haqidagi izoh mavjud. Do‘konda oxirgi yangilanish sanasi 3-dekabr deb ko‘rsatilgan. Ushbu xabar sanasi mavjudlik tekshirilgan sanani bildiradi. O‘rnatish imkoniyati Google Play hisobingiz, mamlakat va qurilma mosligiga bog‘liq.",
            },
            "ru": {
                "title": "HSK AI доступен в Google Play",
                "summary": "HSK AI для Android можно установить с официальной страницы Google Play.",
                "body": "Открытая страница HSK AI в Google Play проверена 12 декабря 2026 года без входа в аккаунт. На ней есть кнопка установки, версия 1.7.35 и описание первого выпуска в Google Play. Магазин указывает 3 декабря как дату последнего обновления. Дата этой новости обозначает дату проверки доступности. Возможность установки зависит от аккаунта Google Play, страны и совместимости устройства.",
            },
            "tg": {
                "title": "HSK AI дар Google Play дастрас аст",
                "summary": "HSK AI барои Android-ро аз саҳифаи расмии Google Play насб кардан мумкин аст.",
                "body": "Саҳифаи кушодаи HSK AI дар Google Play 12 декабри соли 2026 бе ворид шудан ба ҳисоб санҷида шуд. Дар он тугмаи насб, версияи 1.7.35 ва шарҳи нашри аввал дар Google Play мавҷуд аст. Дӯкон 3 декабрро ҳамчун санаи навсозии охирин нишон медиҳад. Санаи ин хабар санаи санҷиши дастрасиро ифода мекунад. Имкони насб аз ҳисоби Google Play, кишвар ва мувофиқати дастгоҳ вобаста аст.",
            },
        },
    },
    {
        "id": "iphone-pwa-repeat-launch",
        "date": "2026-12-11",
        "kind": "minor",
        "version": "Web revision a5392472",
        "platform": "iPhone PWA",
        "source_url": "https://github.com/akbarholturaev11-lang/HSK-AI-Bot/commit/a5392472120ff66b6b1b9183f60aa5eb63c5999b",
        "copy": {
            "en": {
                "title": "Reduced repeat-launch downloads on iPhone",
                "summary": "The iPhone web app can reuse its application code between launches instead of downloading it with every full page response.",
                "body": "Repeat launches can reuse cached course code where supported. If loading fails, a retry is available in the course screen. This update reduces avoidable downloads; actual loading time depends on the device and connection.",
            },
        },
    },
    {
        "id": "russian-exercise-corrections",
        "date": "2026-12-08",
        "kind": "minor",
        "version": "Web revision 4e936880",
        "platform": "Web course",
        "source_url": "https://github.com/akbarholturaev11-lang/HSK-AI-Bot/pull/406",
        "copy": {
            "en": {
                "title": "Russian word-order exercise corrections",
                "summary": "Corrected 15 reviewed Russian word-order exercise cards.",
                "body": "The update improves wording and answer tiles in the affected exercises. It is a targeted correction, not a new course or an expansion of available HSK levels.",
            },
        },
    },
    {
        "id": "teacher-greeting-russian-exercise",
        "date": "2026-12-08",
        "kind": "minor",
        "version": "Web revision 0259718a",
        "platform": "Web course (HSK 3.0, Level 1)",
        "source_url": "https://github.com/akbarholturaev11-lang/HSK-AI-Bot/pull/405",
        "copy": {
            "en": {
                "title": "Teacher greeting exercise correction",
                "summary": "Clarified the Russian answer tiles for a teacher-greeting exercise.",
                "body": "The exercise now follows the order of the Chinese greeting more clearly, and its explanation recognizes the other natural Russian wording.",
            },
        },
    },
)
NEWS_LABELS = {
    "ru": ("Новости HSK AI", "Проверенные крупные обновления HSK AI.", "Пока нет опубликованных новостей.", "Дата публикации", "Версия", "Платформа", "Источник", "Исправления"),
    "uz": ("HSK AI yangiliklari", "HSK AI’ning tasdiqlangan yirik yangilanishlari.", "Hozircha e’lon qilingan yangilik yo‘q.", "E’lon qilingan sana", "Versiya", "Platforma", "Manba", "Tuzatishlar"),
    "tg": ("Ахбори HSK AI", "Навсозиҳои бузурги тасдиқшудаи HSK AI.", "Ҳоло ахбори нашршуда нест.", "Санаи нашр", "Версия", "Платформа", "Манбаъ", "Ислоҳот"),
    "en": ("HSK AI release notes", "Verified smaller user-facing updates to HSK AI.", "No release notes published yet.", "Published", "Version", "Platform", "Source", "Corrections"),
}
NEWS_PATHS = {"ru": "/ru/news/", "uz": "/uz/news/", "tg": "/tj/news/"}
NEWS_PATHS["en"] = "/release-notes/"


def build_release_pages(records):
    """Build exact public routes from the reviewed release catalog; reject bad records."""
    pages, seen = {}, set()
    grouped = {lang: [] for lang in NEWS_PATHS}
    for release in records:
        slug = release["id"]
        published = date.fromisoformat(release["date"])
        if (not re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", slug)
                or slug in seen or published.isoformat() != release["date"]
                or published > date.today()):
            raise ValueError("Invalid or duplicate public release identity/date")
        seen.add(slug)
        if release["kind"] not in ("major", "minor"):
            raise ValueError("Invalid public release kind")
        locales = ("ru", "uz", "tg") if release["kind"] == "major" else ("en",)
        if set(release["copy"]) != set(locales):
            raise ValueError("Missing or unexpected public release locale")
        if not all(isinstance(release[k], str) and release[k].strip()
                   for k in ("version", "platform", "source_url")):
            raise ValueError("Missing public release evidence")
        source = urlsplit(release["source_url"])
        public_play_listing = release["source_url"] == (
            "https://play.google.com/store/apps/details?id=com.pomp.hskai"
        )
        if (source.scheme != "https" or not source.hostname
                or source.username or source.password or (source.query and not public_play_listing)):
            raise ValueError("Release evidence must be a public HTTPS URL")
        for lang in locales:
            copy = release["copy"][lang]
            if not all(isinstance(copy[k], str) and copy[k].strip()
                       for k in ("title", "summary", "body")):
                raise ValueError("Missing localized release copy")
        for correction in release.get("corrections", ()):
            correction_date = date.fromisoformat(correction["date"])
            if (not published <= correction_date <= date.today()
                    or set(correction["copy"]) != set(locales)
                    or not all(isinstance(v, str) and v.strip() for v in correction["copy"].values())):
                raise ValueError("Invalid public correction history")
        paths = {lang: NEWS_PATHS[lang] + release["date"] + "-" + slug + "/" for lang in locales}
        for lang in locales:
            grouped[lang].append(release)
            if release["kind"] == "minor":
                continue
            copy = release["copy"][lang]
            labels = NEWS_LABELS[lang]
            pages[paths[lang]] = {
                "lang": lang, "title": copy["title"] + " — HSK AI",
                "description": copy["summary"], "h1": copy["title"],
                "intro": copy["summary"], "published": release["date"],
                "date_label": labels[3], "alternates": paths,
                "release_id": slug, "version": release["version"],
                "platform": release["platform"], "source_url": release["source_url"],
                "sections": [("update", copy["title"], copy["body"])],
                "links": [(NEWS_PATHS[lang], labels[0]), (DOWNLOAD_PAGES[lang]["path"], "HSK AI")],
                "corrections": [(item["date"], item["copy"][lang]) for item in release.get("corrections", ())],
            }
    for lang, path in NEWS_PATHS.items():
        labels = NEWS_LABELS[lang]
        entries = []
        for release in sorted(grouped[lang], key=lambda item: (item["date"], item["id"]), reverse=True):
            copy = release["copy"][lang]
            entries.append({
                "id": release["id"], "date": release["date"], "title": copy["title"],
                "summary": copy["summary"], "body": copy["body"] if lang == "en" else "",
                "version": release["version"], "platform": release["platform"],
                "source_url": release["source_url"],
                "url": path + release["date"] + "-" + release["id"] + "/" if lang != "en" else "",
                "corrections": [(item["date"], item["copy"][lang]) for item in release.get("corrections", ())],
            })
        pages[path] = {
            "lang": lang, "title": labels[0], "description": labels[1],
            "h1": labels[0], "intro": labels[1] if entries else labels[2],
            "sections": [], "entries": entries, "noindex": not entries,
            "alternates": {key: NEWS_PATHS[key] for key in ("ru", "uz", "tg")} if lang != "en" else {},
            "links": [("/knowledge/", "HSK AI knowledge base")] if lang == "en" else [(HOME_PATHS[lang], "HSK AI")],
        }
    return pages


REFERENCE_PAGES.update(build_release_pages(PUBLIC_RELEASES))

# Owner-approved website composition. Canonical fixed copy for all three locales.
SITE_DESIGN = {
    "uz": {
        "h1": "Xitoy tilini o‘z tilingizda o‘rganing",
        "intro": "HSK darsliklari asosidagi darslar. Noldan boshlab, bosqichma-bosqich.",
        "android": "Android — Yuklab olish", "ios": "iPhone — O‘rnatish",
        "proofs": (
            ("Noldan boshlab, bosqichma-bosqich", "HSK 1–4 va HSK 3.0 bo‘yicha 118 ta dars. Har kuni tayyor reja."),
            ("O‘qing. Tinglang. Mashq qiling.", "Yangi so‘zlar, dialoglar, talaffuz va iyeroglif yozish. Xatolaringiz takrorlash uchun yig‘iladi."),
            ("Tushunmadingizmi? AI’dan so‘rang.", "Qiyin so‘zlarni o‘z tilingizda tushuning va AI bilan xitoycha ovozda gaplashing."),
        ),
        "show_title": "Har bir bo‘lim qanday ishlaydi",
        "show_intro": "Qisqa yozuvlar ilovaning o‘zidan olingan. Ismlar va ballar namuna uchun.",
        "shows": (
            ("path", "Kurs", "HSK 1–4 va HSK 3.0 bo‘yicha 118 ta dars. Kunlik reja nimadan boshlashni ko‘rsatadi."),
            ("lesson", "Dars", "Yangi so‘zlar, talaffuz va dialoglar. Javob shu zahoti tekshiriladi."),
            ("writing", "Iyeroglif yozish", "Chiziqlarni barmog‘ingiz bilan tartib bo‘yicha chizing. Uch marta adashsangiz, ilova chiziqni o‘zi ko‘rsatadi."),
            ("lenta", "Lenta", "Xitoycha seriallar qisqa qismlarda. So‘zni bosing: ma’nosi, talaffuzi va AI yordami chiqadi."),
            ("training", "Trenirovka", "Ovozli suhbat, lug‘at, HSK testi, iyeroglif tanish, talaffuz va xatolar bitta joyda."),
            ("dictionary", "Lug‘at", "1600 dan ortiq so‘z. Ma’nosi, pinyin yoki iyeroglif bo‘yicha qidiring va yozilish tartibini ko‘ring."),
            ("phrases", "Tayyor gaplar", "12 mavzuda 300 ta gap: pinyin, tarjima va ovoz. Keraklisini saqlab qo‘ying."),
            ("test", "HSK testi", "HSK 1–4 bo‘yicha qisqa sinovlar: tinglash va o‘qish, HSK 3 dan boshlab yozish ham."),
            ("mistakes", "Xatolar ustida ishlash", "Dars va testlardagi xatolar o‘zi yig‘iladi. Har birini uch xil mashqda takrorlaysiz."),
            ("ai", "AI bilan suhbat", "Xitoycha gaplashing yoki yozing. AI javobiga pinyin va tarjimani yoqish mumkin."),
            ("tasks", "Kunlik reja va vazifalar", "Kunlik rejani bajarib, sandiq oching. Haftalik va oylik vazifalar ham bor."),
            ("rating", "Reyting va do‘stlar", "Haftalik reytingda o‘rningizni ko‘ring, do‘st chaqiring va natijalarni solishtiring."),
        ),
        "final": "Xitoy tilini bugun boshlang", "learning": "O‘rganish", "information": "Ma’lumot",
        "trial": "Bepul sinab ko‘rish", "pro": "Pro olish",
        "trial_title": "Avval sinab ko‘ring", "pro_title": "HSK AI Pro bilan davom eting",
        "trial_terms": "Sinov imkoniyati va shartlari hisobingizga kirgandan keyin ko‘rsatiladi. Bosish sinovni avtomatik boshlamaydi.",
        "pro_terms": "Amaldagi narx, muddat va to‘lov usullari hisobingizdagi to‘lov sahifasida ko‘rsatiladi. To‘lovni o‘zingiz tasdiqlaysiz.",
        "play": "Videoni ko‘rish", "pause": "Videoni to‘xtatish",
        "media_fallback": "Mahsulot videosini hozir ko‘rsatib bo‘lmadi.",
    },
    "ru": {
        "h1": "Учите китайский на своём языке",
        "intro": "Уроки по учебникам HSK. С нуля, шаг за шагом.",
        "android": "Android — Скачать", "ios": "iPhone — Установить",
        "proofs": (
            ("С нуля, шаг за шагом", "118 уроков по HSK 1–4 и HSK 3.0. Готовый план на каждый день."),
            ("Читайте. Слушайте. Практикуйтесь.", "Новые слова, диалоги, произношение и письмо иероглифов. Ваши ошибки собираются для повторения."),
            ("Не поняли? Спросите AI.", "Разбирайтесь в сложных словах на своём языке и говорите с AI по-китайски голосом."),
        ),
        "show_title": "Как работает каждый раздел",
        "show_intro": "Короткие записи сделаны в самом приложении. Имена и баллы — для примера.",
        "shows": (
            ("path", "Курс", "118 уроков по HSK 1–4 и HSK 3.0. План дня подсказывает, с чего начать."),
            ("lesson", "Урок", "Новые слова, произношение и диалоги. Ответ проверяется сразу."),
            ("writing", "Письмо иероглифов", "Проводите черты пальцем по порядку. Если трижды ошибётесь, приложение само покажет черту."),
            ("lenta", "Лента", "Китайские сериалы короткими частями. Нажмите на слово: откроются значение, произношение и помощь AI."),
            ("training", "Тренировка", "Голосовой разговор, словарь, тест HSK, распознавание иероглифов, произношение и ошибки в одном месте."),
            ("dictionary", "Словарь", "Более 1600 слов. Ищите по значению, пиньиню или иероглифу и смотрите порядок черт."),
            ("phrases", "Готовые фразы", "300 фраз в 12 темах: пиньинь, перевод и озвучка. Нужные можно сохранить."),
            ("test", "Тест HSK", "Короткие проверки по HSK 1–4: аудирование и чтение, с HSK 3 ещё и письмо."),
            ("mistakes", "Работа над ошибками", "Ошибки из уроков и тестов собираются сами. Каждую вы повторяете в трёх разных упражнениях."),
            ("ai", "Разговор с AI", "Говорите или пишите по-китайски. К ответу AI можно включить пиньинь и перевод."),
            ("tasks", "План дня и задания", "Выполните план дня и откройте сундук. Есть задания на неделю и на месяц."),
            ("rating", "Рейтинг и друзья", "Смотрите своё место в рейтинге недели, зовите друзей и сравнивайте результаты."),
        ),
        "final": "Начните учить китайский сегодня", "learning": "Обучение", "information": "Информация",
        "trial": "Попробовать бесплатно", "pro": "Оформить Pro",
        "trial_title": "Сначала попробуйте", "pro_title": "Продолжайте с HSK AI Pro",
        "trial_terms": "Доступность и условия пробного периода показаны после входа в аккаунт. Переход не запускает его автоматически.",
        "pro_terms": "Актуальные цена, срок и способы оплаты показаны на странице оплаты в вашем аккаунте. Вы сами подтверждаете оплату.",
        "play": "Смотреть видео", "pause": "Приостановить видео",
        "media_fallback": "Сейчас не удалось показать видео продукта.",
    },
    "tg": {
        "h1": "Забони чиниро ба забони худ омӯзед",
        "intro": "Дарсҳо аз рӯи китобҳои HSK. Аз сифр, қадам ба қадам.",
        "android": "Android — Боргирӣ", "ios": "iPhone — Насб кардан",
        "proofs": (
            ("Аз сифр, қадам ба қадам", "118 дарс аз рӯи HSK 1–4 ва HSK 3.0. Барои ҳар рӯз нақшаи тайёр."),
            ("Хонед. Гӯш кунед. Машқ кунед.", "Калимаҳои нав, муколамаҳо, талаффуз ва навиштани иероглиф. Хатоҳоятон барои такрор ҷамъ мешаванд."),
            ("Нафаҳмидед? Аз AI пурсед.", "Калимаҳои душворро ба забони худ фаҳмед ва бо AI ба чинӣ овозӣ гап занед."),
        ),
        "show_title": "Ҳар бахш чӣ тавр кор мекунад",
        "show_intro": "Сабтҳои кӯтоҳ аз худи барнома гирифта шудаанд. Номҳо ва холҳо барои намунаанд.",
        "shows": (
            ("path", "Курс", "118 дарс аз рӯи HSK 1–4 ва HSK 3.0. Нақшаи рӯз нишон медиҳад, ки аз чӣ сар кунед."),
            ("lesson", "Дарс", "Калимаҳои нав, талаффуз ва муколамаҳо. Ҷавоб дарҳол санҷида мешавад."),
            ("writing", "Навиштани иероглиф", "Хатҳоро бо ангушт аз рӯи тартиб кашед. Агар се бор хато кунед, барнома хатро худаш нишон медиҳад."),
            ("lenta", "Лента", "Сериалҳои чинӣ бо қисмҳои кӯтоҳ. Калимаро пахш кунед: маъно, талаффуз ва ёрии AI кушода мешавад."),
            ("training", "Тренировка", "Сӯҳбати овозӣ, луғат, тести HSK, шинохти иероглиф, талаффуз ва хатоҳо дар як ҷо."),
            ("dictionary", "Луғат", "Зиёда аз 1600 калима. Аз рӯи маъно, пинйин ё иероглиф ҷустуҷӯ кунед ва тартиби навиштро бинед."),
            ("phrases", "Ибораҳои омода", "300 ибора дар 12 мавзӯъ: пинйин, тарҷума ва овоз. Ибораҳои даркориро нигоҳ доред."),
            ("test", "Тести HSK", "Санҷишҳои кӯтоҳ аз рӯи HSK 1–4: шунидан ва хондан, аз HSK 3 навиштан ҳам."),
            ("mistakes", "Кор бо хатоҳо", "Хатоҳои дарсҳо ва тестҳо худашон ҷамъ мешаванд. Ҳар кадомро дар се машқи гуногун такрор мекунед."),
            ("ai", "Сӯҳбат бо AI", "Ба чинӣ гап занед ё нависед. Ба ҷавоби AI пинйин ва тарҷумаро фаъол кардан мумкин аст."),
            ("tasks", "Нақшаи рӯз ва вазифаҳо", "Нақшаи рӯзро иҷро карда, сандуқро кушоед. Вазифаҳои ҳафта ва моҳ ҳам ҳастанд."),
            ("rating", "Рейтинг ва дӯстон", "Ҷойи худро дар рейтинги ҳафта бинед, дӯстонро даъват кунед ва натиҷаҳоро муқоиса кунед."),
        ),
        "final": "Омӯзиши забони чиниро имрӯз оғоз кунед", "learning": "Омӯзиш", "information": "Маълумот",
        "trial": "Ройгон санҷидан", "pro": "Гирифтани Pro",
        "trial_title": "Аввал санҷед", "pro_title": "Бо HSK AI Pro идома диҳед",
        "trial_terms": "Дастрасӣ ва шартҳои давраи озмоишӣ пас аз ворид шудан ба ҳисоб нишон дода мешаванд. Гузариш онро худкор оғоз намекунад.",
        "pro_terms": "Нарх, муҳлат ва роҳҳои пардохти ҷорӣ дар саҳифаи пардохти ҳисоби шумо нишон дода мешаванд. Пардохтро худатон тасдиқ мекунед.",
        "play": "Дидани видео", "pause": "Таваққуфи видео",
        "media_fallback": "Ҳоло видеои маҳсулотро нишон додан нашуд.",
    },
}

# Preserve installation and independence disclosures in the help section.
# The acquisition page has a single approved headline and supporting line.
for _lang in ("uz", "ru", "tg"):
    _home = PAGES[HOME_PATHS[_lang]]
    _guide = PAGES[PAGE_PATHS["guide"][_lang]]
    _guide["sections"].insert(0, _home["sections"][-1])
PAGES["/ru/guide/"]["sections"].append(PAGES["/"]["sections"][-1])
for _path in HOME_PATHS.values():
    _home = PAGES[_path]
    _design = SITE_DESIGN[_home["lang"]]
    _home.update(h1=_design["h1"], intro=_design["intro"], sections=_design["proofs"])
