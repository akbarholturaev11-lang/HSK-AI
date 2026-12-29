/* Drawing a word's characters in the dictionary (owner, 2026-12-29).
 *
 * The cards are the lesson's own: hsk-writing-card.js draws them and
 * hsk-lesson-shell.css frames them, so the dictionary has no second look and
 * no second stroke check. Every character of the word is drawn along its
 * strokes; then the ones long enough are finished from a half, as `recall`
 * does in a lesson. Nothing is graded, sent or stored.
 *
 * The Android dictionary makes the same deck (DictionaryWriting.kt); a test
 * compares the two. hsk-lugat.html opens it: HSKDictionaryWriting.open(...).
 */
(function (root) {
  "use strict";
  var doc = root.document;
  var ASSETS = ["/assets/characters/hsk-lesson-shell.css?v=20261225-9a19698f8649", "/assets/characters/hsk-writing-card.css?v=20261224-bb526199c05d",
    "/assets/characters/hsk-writing-card.js?v=20261224-190f0be16dea", "/course_v3_data/hsk-cues.js?v=20261224-b082ee9f48f2"];
  var RECALL_MIN_STROKES = 4, SPEAK_MS = 350;
  var WRITE = { uz: "Yozish", ru: "Писать", tj: "Навиштан" };
  var SKIP = { uz: "O‘tkazib yuborish", ru: "Пропустить", tj: "Гузарондан" };
  var SPEAKER = '<svg viewBox="0 0 24 24" width="22" height="22" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M6 15H4a1 1 0 0 1-1-1v-4a1 1 0 0 1 1-1h2l3.5-4.5A.8.8 0 0 1 11 5v14a.8.8 0 0 1-1.5.5zM15 8a5 5 0 0 1 0 8M17.7 5a9 9 0 0 1 0 14"/></svg>';
  var loading = null, open = null;

  function esc(s) { return String(s == null ? "" : s).replace(/[&<>"]/g, function (c) { return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c]; }); }
  function say(lang, key) { return ((root.HSKAI_COURSE_I18N || {})[lang] || {})[key] || ""; }
  function parent() { try { return root.parent !== root && root.parent.document ? root.parent : null; } catch (e) { return null; } }

  /* Asked for when a word is opened, so that the button answers at once. */
  function load() {
    if (loading) return loading;
    loading = Promise.all(ASSETS.map(function (src) {
      return new Promise(function (done, fail) {
        var css = /\.css\?/.test(src), el = doc.createElement(css ? "link" : "script");
        el.onload = done;
        // Without the sounds the card still works.
        el.onerror = function () { el.remove(); if (/hsk-cues/.test(src)) done(); else fail(new Error(src)); };
        if (css) { el.rel = "stylesheet"; el.href = src; } else el.src = src;
        doc.head.appendChild(el);
      });
    }));
    loading.catch(function () { loading = null; });
    return loading;
  }

  /* `data` is {char: {strokes, medians}}: a character without strokes is left out. */
  function deck(word, data) {
    var chars = Array.from(String(word.zh || "")).filter(function (ch, i, all) { return data[ch] && all.indexOf(ch) === i; });
    function card(mode) {
      return function (ch) {
        var d = data[ch];
        return { mode: mode, zh: word.zh, char: ch, pinyin: word.pinyin || "", given: mode === "recall" ? Math.floor(d.strokes.length / 2) : 0,
          strokes: d.strokes, medians: d.medians };
      };
    }
    return chars.map(card("trace")).concat(chars.filter(function (ch) { return data[ch].strokes.length >= RECALL_MIN_STROKES; }).map(card("recall")))
      .filter(root.HSKWriting.valid);
  }

  function cue(name) {
    var host = parent();
    if (host && typeof root.haptic !== "function" && typeof host.haptic === "function") root.haptic = function (kind) { host.haptic(kind); };
    if (root.HSKCues) root.HSKCues.cue(name);
  }

  /* o: {zh, pinyin, meaning, lang, host, strokes(char, ok, no), speak(zh), failed, closed()} */
  function start(o) {
    close();
    var lang = WRITE[o.lang] ? o.lang : "uz", layer = doc.createElement("section");
    var s = open = { layer: layer, closed: o.closed, timer: 0, at: 0, cards: [] };
    layer.id = "write-layer";
    layer.className = "flow write-layer";
    layer.setAttribute("role", "dialog");
    layer.setAttribute("aria-modal", "true");
    layer.setAttribute("aria-label", WRITE[lang]);
    layer.innerHTML = '<div class="ftop"><button type="button" class="wr-x" aria-label="' + esc(say(lang, "dictionaryPage.close")) + '"><svg viewBox="0 0 24 24" width="26" height="26" fill="none" stroke="currentColor" stroke-width="2.6" stroke-linecap="round" aria-hidden="true"><path d="M6 6l12 12M18 6L6 18"/></svg></button><div class="fpbar"><i></i></div></div>' +
      '<div class="fstage"></div><div class="fbody"></div><button type="button" class="fcta sh-off" disabled>' + esc(say(lang, "check")) + '</button>' +
      '<div class="fbar"><div class="fmsg"></div><button type="button" class="fbtn"></button></div>';
    o.host.appendChild(layer);
    doc.documentElement.classList.add("hsk-shell");
    var body = layer.querySelector(".fbody"), stage = layer.querySelector(".fstage"), panel = layer.querySelector(".fbar"), on = layer.querySelector(".fbtn");
    function here() { return open === s; }
    function speak() { if (here()) o.speak(o.zh); }
    function fail() { if (here()) body.innerHTML = '<p class="wr-fail" role="status">' + esc(o.failed) + "</p>"; }
    function bar() { layer.querySelector(".fpbar>i").style.width = (s.cards.length ? s.at / s.cards.length * 100 : 0) + "%"; }
    function draw() {
      bar();
      if (s.at >= s.cards.length) { close(); return; }
      var card = s.cards[s.at];
      panel.className = "fbar";
      body.scrollTop = 0;
      root.HSKWriting.show(card, { body: body, stage: stage, lang: lang, meaning: o.meaning, listen: say(lang, "listen"), skip: SKIP[lang],
        still: root.matchMedia("(prefers-reduced-motion: reduce)").matches, cue: cue,
        done: function (result) {
          if (!here()) return;
          s.at++; bar();
          var last = s.at >= s.cards.length;
          if (result.drawn > 0) cue("right1");
          layer.querySelector(".fmsg").textContent = say(lang, result.drawn > 0 ? "correct" : "mistakesPage.done");
          on.textContent = say(lang, last ? "mistakesPage.done" : "next");
          panel.className = "fbar show ok";
        },
        skipped: function () { if (here()) { s.at++; draw(); } } });
      body.querySelector(".sh-au").innerHTML = SPEAKER;
      root.clearTimeout(s.timer);
      s.timer = root.setTimeout(speak, SPEAK_MS);
    }
    on.onclick = function () { if (panel.classList.contains("show")) draw(); };
    layer.querySelector(".wr-x").onclick = close;
    body.addEventListener("click", function (event) { if (event.target.closest(".sh-au")) { root.clearTimeout(s.timer); speak(); } });
    layer.addEventListener("keydown", function (event) {
      if (event.key === "Escape") { event.preventDefault(); close(); }
    });
    layer.querySelector(".wr-x").focus({ preventScroll: true });

    var chars = Array.from(String(o.zh || "")).filter(function (ch, i, all) { return /[\u4e00-\u9fff]/.test(ch) && all.indexOf(ch) === i; }), data = {};
    Promise.all([load()].concat(chars.map(function (ch) {
      return new Promise(function (next) { o.strokes(ch, function (d) { data[ch] = d; next(); }, function () { next(); }); });
    }))).then(function () {
      if (!here()) return;
      s.cards = deck({ zh: o.zh, pinyin: o.pinyin }, data);
      if (s.cards.length) draw(); else fail();
    }, fail);
  }
  function close() {
    var s = open;
    if (!s) return false;
    open = null;
    root.clearTimeout(s.timer);
    if (root.HSKWriting) root.HSKWriting.stop();
    s.layer.remove();
    doc.documentElement.classList.remove("hsk-shell");
    if (s.closed) s.closed();
    return true;
  }

  /* «Yangi» beside the button, twice and never again: the count, the key and the
     times of HSKMoments.fresh, which lives in the page around this frame. */
  var KEY = "dictionary_writing", told = false;
  function fresh(button, lang) {
    var host = parent(), old = button.querySelector(".wr-new"), store = "hsk_new_label_v1:", counts;
    if (old) old.remove();
    try { store += host && typeof host.localUserScope === "function" ? host.localUserScope() : "preview"; counts = JSON.parse(root.localStorage.getItem(store)) || {}; } catch (e) { counts = {}; }
    if (told || Number(counts[KEY]) >= 2 || !say(lang, "newLabel")) return;
    var tag = doc.createElement("i");
    tag.className = "wr-new"; tag.setAttribute("aria-hidden", "true"); tag.innerHTML = "<b>" + esc(say(lang, "newLabel")) + "</b>";
    button.appendChild(tag);
    root.setTimeout(function () {
      if (!tag.isConnected || !tag.getClientRects().length || told || open) { tag.remove(); return; }
      told = true; tag.classList.add("on");
      counts[KEY] = (Number(counts[KEY]) || 0) + 1;
      try { root.localStorage.setItem(store, JSON.stringify(counts)); } catch (e) {}
      root.setTimeout(function () { tag.classList.remove("on"); }, 1700);
      root.setTimeout(function () { tag.remove(); }, 2200);
    }, 900);
  }

  root.HSKDictionaryWriting = { open: start, close: close, load: load, deck: deck, fresh: fresh, label: function (lang) { return WRITE[lang] || WRITE.uz; },
    labels: WRITE, recallMin: RECALL_MIN_STROKES };
})(window);
