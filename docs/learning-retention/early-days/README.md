# The first days, stage A: the pictures

OpenSpec `early-days-retention`, parts R1 to R3. Everything here is closed by default. The owner reads the three languages before a switch opens; the Tajik lines still wait for a Tajik speaker (task 8.3).

| File | What it shows |
|---|---|
| `web.jpg` | The shared page of the Telegram Mini App and the iPhone PWA in Chromium: the question, the levels of «Men buni bilaman», the goal for the year, the promise. 390 px, then 320 px, each in UZ, RU, TJ. The pictures of the two hosts were identical byte for byte, so one sheet stands for both. |
| `android.jpg` | The Android windows in the same order of sizes and languages: the question, the same question with Starter 0 as the easier start, the question of a beginner who left Starter 0, the goal, a promise that was not saved, the promise. |
| `android-large-font.jpg` | Android at 320 dp with the phone's font at 2.0 and 1.3. |

The web pictures come from `EARLY_DAYS_REVIEW_DIR=… EARLY_DAYS_REVIEW_SCALE=2 python -m pytest tests/e2e/test_early_days_web.py`. The Android pictures are layoutlib renders (Paparazzi, in a copy of the project like `android/tools/render_presence_gallery.py`): they show the content of the real composables on a plain background, not the course behind them. The level sheet on Android is the existing one of the course with fewer levels and has no picture here. None of this was seen on a real phone.

## R1: the six reminder texts

| | UZ | RU | TJ |
|---|---|---|---|
| 1 | 📖 Darsingiz chala qoldi<br>Davom etamizmi? | 📖 Урок не закончен<br>Продолжим? | 📖 Дарс нотамом монд<br>Идома медиҳем? |
| 2 | 🐼 Panda sizni kutyapti<br>Birinchi darsni birga tugatamizmi? | 🐼 Панда ждёт вас<br>Закончим первый урок вместе? | 🐼 Панда интизор аст<br>Дарси аввалро якҷоя тамом мекунем? |
| 3 | 🔥 Birinchi olov yaqin<br>Darsni tugatsangiz, seriyangiz boshlanadi. | 🔥 Первый огонь близко<br>Закончите урок, и серия начнётся. | 🔥 Оташи аввал наздик<br>Дарсро тамом кунед, силсила оғоз мешавад. |
| 4 | 👋 Bir kirib o‘ting<br>Boshlagan darsingizni yakunlab qo‘yamiz. | 👋 Загляните к нам<br>Закончим начатый урок. | 👋 Як бор биёед<br>Дарси оғозкардаатонро тамом мекунем. |
| 5 | 🥟 Issig‘ida yeb qo‘ying<br>Boshlagan darsingiz sizni kutyapti. | 🥟 Пока не остыло<br>Начатый урок ждёт вас. | 🥟 То гарм аст, бихӯред<br>Дарси оғозкардаатон интизор аст. |
| 6 | 🎯 Bitta dars yetadi<br>Bugun faqat boshlaganingizni tugating. | 🎯 Всего один урок<br>Сегодня закончите только начатое. | 🎯 Як дарс кофист<br>Имрӯз танҳо ҳамон дарсро тамом кунед. |
