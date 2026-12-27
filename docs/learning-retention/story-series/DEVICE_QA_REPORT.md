# Lenta va Trenirovka (Android): emulyator sinovi hisoboti

Sana: 2026-12-27. Ilova kodi: `83692637c` (main, PR 518), 1.7.38 (69). Shox: `qa/lenta-android-20261227`; mahsulot kodiga
tegilmagan, faqat test kodi tuzatilgan (`83e4b6532`). Talablar: [`spec.md`](../../../openspec/changes/story-series-training-hub/specs/story-series/spec.md).

## Xulosa

| Savol | Javob |
|---|---|
| Lentani shu kod bilan hammaga ochish mumkinmi? | **Yo'q.** Avval 1, 2, 3 va 4-xatolar tuzatilsin |
| Android versiyasini chiqarish mumkinmi? | Kalit yopiq turganda **xavfsiz**: eski Mashq va AI joyida, yiqilish yo'q (23, 24-qadam). Lekin to'rt xatoning hammasi ilova kodida, ya'ni tuzatish yangi versiya bilan boradi. Shuning uchun **avval 1–4 ni tuzatib, keyin chiqarish tavsiya etiladi**, aks holda Lenta uchun yana bitta versiya kerak bo'ladi |
| Play qoidasi buzilganmi? | Yo'q: Lenta limitida narx va sotuv matni yo'q |

24 qadamdan 17 tasi o'tdi, 1 tasi (14) qisman, 6 tasida (5, 8, 13, 15, 17, 19) xato bor. Ilovaga tegishli yiqilish yoki ANR bo'lmadi.

Bu emulyator natijasi. Haqiqiy telefonda ovozni quloq bilan eshitish va mobil tarmoqda ko'rish egasida qoladi (tasks.md 4.2, 5.2).

## Tuzatishlar (2026-12-27, `fix/lenta-android-1-4-20261227`)

1–4-xatolar tuzatildi, har biriga eski kodda yiqiladigan test bor. 5–9-xatolar ochiq. Yuqoridagi xulosa tuzatishgacha bo'lgan kodniki.

- **1:** almashayotgan sahifa olib kelgan qismini ushlab turadi. Yuqoriga surishda ham shu chaqnash bor edi.
- **2:** «qolmadi» sahifasida film chizilmaydi.
- **3:** `main` dagi #522 buni o'zi ham tuzatgan: oldindan so'ralgan `feed` qolgan sonni aytmaydi. Uning yechimi qoldi, bu shoxdan
  faqat testi qo'shildi (himoya olib tashlansa yiqiladi).
- **4:** pastdagi sabab to'liq emas edi: `adjustResize` ning o'zi yordam bermadi, xato xabari oynasida ham tugma klaviatura ostida edi.
  Umumiy `HskModal` tuzatildi; 320×568 da joy yetmasa sarlavhadagi qo'shimchalar yozish paytida yashirinadi.

`main` (`5143af045`, #522 bilan) qo'shilgach qayta tekshirildi: unit testlar `Direct` 1316 va `Play` 1227, ekran testlari ikkalasida
36 / 36. To'rttala xato `Direct` da ilovaning o'zida ham ko'rildi, `Play` da qo'lda qayta ko'rilmadi. Haqiqiy telefonda **sinalmagan**.

## Muhit

- AVD `hsk_lenta_36`: Android 16 (API 36, Google APIs, arm64), Pixel 8, 1080×2400, 420 dpi, 3 GB, port 5580.
- `Direct` debug va `Play` debug, ikkalasi lab manziliga yig'ilgan. Server: shu commit, bo'sh Postgres 15, Lab A = id 1, Lab B = id 2.
- Filmlar `https://media.hskai.app` dan o'qildi. Emulyator soatiga tegilmadi.
- **Emulyator 12:34 dan boshlab oynasiz (`-no-window`) ishladi.** Oynada sichqoncha bosishlari kelib, bitta sinovga aralashgan edi
  (`deviceId=12`); o'sha urinish hisobga olinmadi va qaytarildi.
- Kompyuter shu vaqtda boshqa og'ir ishlar bilan band edi (load 15–105), media hostdan tezlik ~90–118 KB/s. Shuning uchun
  vaqtlar telefonnikidan uzun; ular bu yerda baho sifatida ishlatilmadi.
- Ovoz quloq bilan eshitilmadi: tizim ovoz oqimi va signal kuchi (`media.audio_flinger`, −42…−75 dB) orqali tekshirildi.

## Topilgan xatolar

| № | Jiddiyligi | Qisqacha |
|---|---|---|
| 1 | o'rta | Pastga surganda bir lahza begona sahifa chaqnaydi |
| 2 | o'rta | Oxirgi videodan keyingi sahifada eski kadr qotib qoladi |
| 3 | o'rta | «Bugun yana 1 ta yangi qism bor» deydi, bosilganda limit chiqadi |
| 4 | o'rta | Fikr yozishda klaviatura «Davom etish»ni yopib qo'yadi |
| 5 | past | Tarmoq qaytgach «Internet uzildi» o'zi ketmaydi |
| 6 | past | Katta shriftda pastki menyu yozuvlari kesiladi |
| 7 | past | Shrift 2.0 da gap oynasidagi yozish maydoni qisiladi |
| 8 | past | 320×568 da «Xatolarim» kartasining pasti menyu ostida |
| 9 | past | Yuklanayotganda oyna ochib yopilsa, video o'zi boshlanmaydi |

**1. Pastga surganda begona sahifa chaqnaydi (o'rta).**
Qadamlar: Lentada bir necha qismni ko'rib, keyin rasmni pastga suring. Kutilgan: oldingi qism keladi. Haqiqiy: u joyiga yetgach, bir
lahza undan ham oldingi qismning posteri, birinchi qismga qaytganda esa **«Yangi videolar hozircha qolmadi»** sahifasi ko'rinadi, keyin
to'g'ri video ochiladi. Uch yozuvdan uchtasida (Direct 2, Play 1) bitta chizilgan kadr; band kompyuterda u 0,1–0,3 s turdi, tez telefonda qisqaroq bo'ladi.
Sabab: `StorySwipe.go` avval `other(step)` ni chaqiradi (ro'yxatdagi joy o'zgaradi), `at = 0` esa keyingi kadrda; shu orada
`StoriesScreen.kt:219` `state.beside(swipe.coming)` ni **yangi** joydan qayta hisoblaydi. Rasm: [02](device-qa/02-xato1-pastga-surish-chaqnash.jpg).

**2. Oxirgi videodan keyin eski kadr qotib qoladi (o'rta).**
Qadamlar: `seen`, bitta qism qoldiring, uni ko'rib javob bering. Kutilgan: video o'rnida toza sahifa. Haqiqiy: «Yangi videolar hozircha
qolmadi» yozuvi ortida oxirgi filmning chetidan kesilgan kadri turadi, ilova fonga o'tib qaytmaguncha ketmaydi. 4 / 4 marta (Direct 3, Play 1).
Lenta to'g'ridan-to'g'ri shu sahifaga ochilsa, toza. Sabab: `none()` pleyerni bo'shatadi (`StoriesViewModel.kt:285`), lekin
`StoryFilm` `none` holatida ham chiziladi (`StoriesScreen.kt:338`), `story_film.xml` da esa parda shaffof, shuning uchun
`TextureView` oxirgi kadrni saqlaydi. Rasm: [03](device-qa/03-xato2-qotgan-kadr.jpg).

**3. Qolgan qismlar soni noto'g'ri (o'rta).**
Qadamlar: bepul hisob, kunning 3-qismini oxirigacha ko'ring (2 / 2: Lab A Direct'da, Lab B Play'da). Kutilgan: son yo'q yoki 0. Haqiqiy: «Bugun yana 1 ta yangi qism bor»;
«Davomini ko'rish» bosilsa darhol «Bugungi yangi qismlar tugadi». Sabab: 5-soniyada `start` va `feed` bir vaqtda ketadi
(`StoriesViewModel.kt:426–437`; server logida ikkalasi 12:59:28,782 va ,783). `start` 0 ni qaytaradi, `feed` esa undan oldingi 1 ni, va
kech kelgani bosib yozadi (`:212` va `:494`). Qism 5-soniyagacha to'liq yuklangan bo'lsa chiqadi, ya'ni tez tarmoqda ko'proq.
Rasm: [04](device-qa/04-xato3-notogri-qolgan-son.jpg).

**4. Klaviatura «Davom etish»ni yopadi (o'rta).**
Qadamlar: 3 ta qismdan keyin Lentadan chiqing, «Boshqa»ni tanlab yozing. Kutilgan: tugma klaviatura ustida. Haqiqiy: tugma to'liq
klaviatura ostida, Enter yangi qator qo'shadi; davom etish uchun klaviaturani yopishni bilish kerak. Fikrlarning eng qimmatli, yozma
qismi yo'qolishi mumkin. Sabab: `ActivityFeedbackDialog.kt:79` `HskCenteredModal` ga `adjustResize = true` bermaydi,
`BugReportDialog.kt:159` beradi. Rasm: [05](device-qa/05-xato4-klaviatura-tugmani-yopadi.jpg).

**5. «Internet uzildi» o'zi ketmaydi (past).**
Qadamlar: samolyot rejimida qismni oxirigacha ko'ring, keyin tarmoqni yoqing. Kutilgan: davom etadi. Haqiqiy: 38 soniyadan keyin ham
xabar turibdi, «Qayta urinish» bosilsa darhol ishlaydi. Javob esa fonda o'zi yetib bordi. Sabab: `StoriesHost.kt:63` `online()` ni faqat
ilova **tarmoqsiz ochilgan** holatdan (`AuthState.Offline`) chiqqanda chaqiradi. Rasm: [06](device-qa/06-xato5-tarmoq-qaytdi-xabar-qoldi.jpg).

**6. Menyu yozuvlari kesiladi (past).** 320 dp enida shrift 1.3 da «Trenirovk», 2.0 da «Lent», «Trenir», «Reyt», «Profi».
Oddiy enda (411 dp) 1.3 da hammasi sig'adi, 2.0 da «Trenirov», «Reytin». Sabab: `MainScaffold.kt:363, 380` bitta qator, qisqarmaydi. Rasm: [07](device-qa/07-kichik-ekran-shrift-1.3.jpg), [08](device-qa/08-kichik-ekran-shrift-2.0.jpg).

**7. Yozish maydoni qisiladi (past).** 320×568, shrift 2.0, uzun gapda «AI'dan so'rang…»: oyna balandligi yetmaydi, surilmaydi va maydon
matni yarmidan kesiladi ([08](device-qa/08-kichik-ekran-shrift-2.0.jpg), 5-rasm). Maydonga tegilsa oyna ko'tariladi.

**8. «Xatolarim» kartasi (past).** 320×568 dp, shrift 1.0: kartaning pastki ~11 dp qismi menyu ostida. Yozuvi ko'rinadi, bosiladi, surish
mumkin. Avtomatik sinov buni sezmaydi: u kartani menyu panelining chetiga emas, undagi yozuvga solishtiradi.

**9. Video o'zi boshlanmaydi (past).** Qadamlar: kesh bo'sh, Lentani oching va aylanma belgi turganda «AI'dan so'rang…»ni bosib, oynani yoping. Kutilgan: video boshlanadi.
Haqiqiy: pleyer belgisi turadi, qo'lda bosish kerak (2 / 2, 9 soniya kutildi). Sabab: `StoriesViewModel.kt:761` faqat video aylanayotganini eslab qoladi, kutayotganini emas.

**Matn bo'yicha kuzatuv.** «Yulduzli hikoya» 3-qism, 直观点的例子: 点 so'zi ostida «soat (soat uchun o'lchov so'zi)» turibdi, bu yerda u
«biroz, ...roq». Uch tilda ham shunday. Qolgan matnlar tekshirilmadi (tasks.md 5.4).

## Avtomatik sinovlar

| Nima | Natija |
|---|---|
| `Direct`: `StoriesScreenTest` 12, `StoriesNewsTest` 2, `TrainingHubTest` 9, birinchi yurgizish | 21 / 23 |
| Shu 23 ta, test tuzatilgach | 23 / 23 |
| Shu 23 ta, `Play` | 23 / 23 |
| `LessonWritingUiTest` beqaror sinovi, eski holatda | 17 / 20 |
| Shu sinov, tuzatilgach | 20 / 20 |
| `LessonWritingUiTest` to'liq sinfi, tuzatilgach | 7 / 7 |

**Yiqilgan 2 tasi test xatosi edi.** `theTextIsUnderThePictureOnTheSmallestPhone` va `allSixCardsFitTheSmallestPhoneAboveTheTabs` 320×568 li
sahifani Pixel 8 oynasi ichida chizadi, shunda undan Pixel'ning 50 dp li kamera o'yig'i ayiriladi. Emulyatorning o'zi 320×568 ga
o'tkazilganda ikkalasi tuzatishsiz ham o'tdi. Endi test kichik telefon panellarini beradi (`SmallPhoneBars.kt`).

**Yozuv sinovi: sabab testda.** Uch yiqilishning hammasi 261-qatorda, «Klaviaturani xitoychaga o'tkazing» yozuvini kutishda. O'lchov
qo'yilgan urinishda tugma aynan bosish paytida 1800 dan 980 px ga ko'chdi va yozuv umuman paydo bo'lmadi: sahifa hali klaviatura ortidan
siljiyotgan edi, bosish bo'sh joyga tushdi. Endi test sahifa klaviatura bilan bir balandlikka kelganini kutadi; kutish vaqtlari
o'zgarmadi. Ilovada xato yo'q. (Bitta urinish menga tegishli sabab bilan buzilib, qaytarildi.)

**CI'da yo'q:** bu 23 sinov `android-flow-regressions` ro'yxatiga qo'shilmagan, shuning uchun hozir hech qayerda o'zi yurmaydi.

## Qo'lda sinash (`Direct`)

| № | Natija |
|---|---|
| 1 | o'tdi: bitta sarlavha, ikki qator, oxirida «Sinab ko'rish»; Lenta ochildi; qayta ochganda chiqmadi. Lab B da ham chiqdi ([01](device-qa/01-yangi-bolim-kurs-trenirovka.jpg)) |
| 2 | o'tdi: Kurs, Lenta, Trenirovka, Reyting, Profil; Trenirovka boshqalari bilan bir xil |
| 3 | o'tdi: to'liq ekran, menyusiz; skelet → poster → video va ovoz signali; fon joyida |
| 4 | o'tdi: tugmalar chiqib ~2,4 s da yo'qoladi; yonga surish Kursga menyu bilan qaytardi |
| 5 | **yiqildi** (1-xato). Qolgani o'tdi: yuqoriga boshqa serial, ozgina tortilsa qaytadi, uzun matn avval suriladi |
| 6 | o'tdi: variantlar ustma-ust va markazda, javob darhol, «qayta ko'rish» belgisi, davomi o'sha serialda |
| 7 | o'tdi: javobsiz 1-qism yozildi (`finished_at` bor, `correct` bo'sh), qayta ochganda 2-qism chiqdi |
| 8 | **yiqildi** (2-xato). Sahifa, doimiy tugma va takror ishlaydi |
| 9 | o'tdi: ma'no, ovoz so'rovi, saqlash, «Saqlangan»da bor; Lab B da 0 ta so'z ([12](device-qa/12-lab-b-hsk1-va-saqlangan.jpg)) |
| 10 | o'tdi: oyna ko'tariladi, maydon klaviatura ustida, tayyor savollar javob beradi. Erkin savolda: «AI javob bermadi. Savolni qayta yuboring.», savol saqlanadi ([09](device-qa/09-soz-oynasi-va-klaviatura.jpg)) |
| 11 | o'tdi: beshalasi darhol ishladi va qayta ochganda saqlandi |
| 12 | o'tdi: server ushlanganda javob baholandi va keyingi qism ochildi; bo'shagach `finished_at` yozildi |
| 13 | **yiqildi** (3-xato). 4-qism ochilmadi, «Yangi qism ertaga ochiladi», eski qismlar ochiladi, Pro oynasi chiqadi |
| 14 | qisman o'tdi: 300 kbit/s da ~8 s da boshlanib, yengil nusxada to'xtamay o'ynadi. Qism **o'rtasida** almashish ko'rilmadi: yengil nusxa har gal boshidayoq tanlandi. Emulyatorning `network speed/delay` buyrug'i ~1 KB/s gacha tushirib yubordi, o'rnida kompyuterdagi cheklovchi proksi ishlatildi |
| 15 | **yiqildi** (5-xato). Qism o'rtasida va orasida uzilish: yiqilish yo'q, keyingi qism qurilmadan o'ynadi |
| 16 | o'tdi: Home, qo'ng'iroq, ekran o'chishi: ovoz to'xtadi, joyi saqlandi; burish va Back ishlaydi |
| 17 | **yiqildi** (4-xato). Ikki savol ham «Boshqa» bilan tugaydi, chiqish bitta, «Rahmat» server ushlab turganda ham darhol; Admin uchun `android` deb yozildi |
| 18 | o'tdi: oltala bo'lim ochiladi va Trenirovkaga qaytadi (mashqda avval «Mashqdan chiqasizmi?»). Suhbat AI'siz: «AI Voice xizmati ishlamayapti» |
| 19 | **yiqildi** (6, 7, 8-xatolar). Asosiy tugmalarning hammasi bosiladi |
| 20 | o'tdi: UZ yorug', RU va TJ tungi mavzuda to'liq; kesilgan yoki aralash matn yo'q ([10](device-qa/10-ruscha-tungi.jpg), [11](device-qa/11-tojikcha-tungi.jpg)). RU va TJ yorug' mavzuda Trenirovka, Lenta matni va suhbat ko'rildi ([15](device-qa/15-ruscha-tojikcha-yorug.jpg)), UZ tungi mavzuda **ko'rilmadi** |
| 21 | o'tdi: «Birinchi serial tayyorlanmoqda» va Trenirovkaga tugma ([12](device-qa/12-lab-b-hsk1-va-saqlangan.jpg)). HSK 3 ga o'tkazilganda oddiy hisobda ham Lenta ochildi |
| 22 | o'tdi: qo'lda ko'rganda 8 MB dan oshmadi. Chegara ilovaning o'z kesh sinfiga lokal serverdan 104 MB berib tekshirildi: eng ko'pi 63,8 MiB, eng eskilari o'zi o'chdi (vaqtinchalik sinov, commit qilinmagan) |
| 23 | o'tdi: Mashq va AI qaytdi, Lenta va Trenirovka yo'q, Lenta so'rovi ketmadi; kalit qayta ochilganda saqlangan so'z joyida ([13](device-qa/13-yopiq-holat.jpg)) |
| 24 | o'tdi: `FATAL` ham, ilovaning ANR'i ham yo'q; tizim ham ilova yiqilganini yozmagan. Bitta ANR emulyatorning Google Photos ilovasida |

## `Play` yig'masi

Kirgan hisob Direct ustidan o'rnatilganda saqlandi. `REQUEST_INSTALL_PACKAGES` yo'q.

| № | Natija |
|---|---|
| 3 | o'tdi |
| 5 | **yiqildi**: 1-xato shu yerda ham |
| 6 | o'tdi |
| 8 | **yiqildi**: 2-xato shu yerda ham |
| 13 | limit sahifasida narx ham, sotuv matni ham, Pro tugmasi ham yo'q ([14](device-qa/14-play-savol-va-limit.jpg)); **3-xato** shu yerda ham |
| 18 | o'tdi: oltala bo'lim ochilib, Trenirovkaga qaytadi |

Egasi bilishi kerak bo'lgan ikki joy:
- Server `play_button` kalitini ochsa, Play'da ham limit ostida «Pro bilan hozir ko'rish» tugmasi chiqadi (`StoriesScreen.kt:697`). Labda u yopiq edi.
- Fikr oynasi Play'da ham «Javob bering — 30 daqiqa limitsiz Pro oling.» deydi. Bu bepul mukofot, sotuv emas.

## Bajarilmagani

- Haqiqiy telefon, haqiqiy mobil tarmoq, ovozni quloq bilan eshitish.
- 14: qism o'rtasida yengil nusxaga almashish (mantig'i `StoriesViewModelTest` da bor).
- 20: UZ tungi mavzuda; RU va TJ so'z oynasi yorug' mavzuda.
- 16: haqiqiy aloqa qo'ng'irog'i (emulyatorning sinov qo'ng'irog'i ishlatildi).
