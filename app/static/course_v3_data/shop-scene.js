/* One product advised for the learner's own difficulty: one module for the Telegram Mini App and the learner PWA.
 *
 * The server chooses the product and sends its screen ready to draw (app/services/shop_scenes.py):
 * places, words, pictures and what moves when. This module knows no product, so a new one needs no
 * new version of the page. The Android app draws the same data (feature/ad/scene); the rules of motion
 * here and in SceneClock.kt are the same.
 *
 * Nothing opens before every picture has come; when one does not, nothing opens at all.
 */
(function (root) {
  "use strict";
  if (!root || root.HskShopScene) return;
  var doc = root.document, NS = "http://www.w3.org/2000/svg", open = null;
  var DRAWN = 0.82, GLIDE = 0.5, GRID = 1024, TOP = 900, BRUSH = 0.22, WAIT = 8000;
  var PANDA = { wave: "say", think: "ask", read: "write", write: "write", point: "teach" };

  /* ---------- where everything stands at a moment ---------- */
  function unit(v) { return Math.max(0, Math.min(1, v)); }
  function ease(v) { var x = unit(v); return x < 0.5 ? 2 * x * x : 1 - Math.pow(-2 * x + 2, 2) / 2; }
  function mix(a, b, part) { return [a[0] + (b[0] - a[0]) * part, a[1] + (b[1] - a[1]) * part]; }
  function step(layer, act) { return (layer.steps || []).filter(function (item) { return item.do === act; })[0]; }
  function part(item, t) { return unit((t - item.at) / Math.max(item.lasts === undefined ? 0.3 : item.lasts, 0.01)); }
  function clock(scene) {
    var glyph = scene.glyph || { strokes: [], medians: [] };
    var strokes = Math.min(glyph.strokes.length, glyph.medians.filter(function (line) { return line.length > 1; }).length);
    /* Each stroke takes its equal turn, with a short lift of the pen between two. */
    function stroke(layer, index, t) {
      var write = step(layer, "write");
      return write ? ease((part(write, t) * strokes - index) / DRAWN) : 1;
    }
    function alpha(layer, t) {
      var show = step(layer, "show"), gone = step(layer, "wipe") || step(layer, "hide");
      return (show ? part(show, t) : 1) * (1 - (gone ? part(gone, t) : 0));
    }
    function pop(layer, t) {
      var item = step(layer, "pop"), x = item ? part(item, t) : 1;
      return x === 0 ? 0 : Math.max(0, 1 + 2.2 * Math.pow(x - 1, 3) + 1.2 * Math.pow(x - 1, 2));
    }
    function turned(layer, t) { var item = step(layer, "flip"); return item ? part(item, t) : 0; }
    function route(layer, index) {
      var scale = layer.box[2] / GRID;
      return glyph.medians[index].map(function (p) { return [layer.box[0] + p[0] * scale, layer.box[1] + (TOP - p[1]) * scale]; });
    }
    function along(line, share) {
      var lengths = line.slice(1).map(function (p, i) { return Math.hypot(p[0] - line[i][0], p[1] - line[i][1]); });
      var left = lengths.reduce(function (sum, one) { return sum + one; }, 0) * share;
      for (var i = 0; i < lengths.length; i++) {
        if (left <= lengths[i] || i === lengths.length - 1) return mix(line[i], line[i + 1], lengths[i] ? unit(left / lengths[i]) : 1);
        left -= lengths[i];
      }
      return line[line.length - 1];
    }
    function tip(layer, t) {
      var write = step(layer, "write");
      if (!write || !strokes) return [layer.box[0], layer.box[1]];
      var done = part(write, t) * strokes, index = Math.min(Math.floor(done), strokes - 1);
      var at = along(route(layer, index), ease((done - index) / DRAWN)), lifted = (done - index - DRAWN) / (1 - DRAWN);
      if (lifted <= 0 || index === strokes - 1) return at;
      var over = ease(lifted), next = mix(at, route(layer, index + 1)[0], over);
      return [next[0], next[1] - layer.box[2] * 0.11 * Math.sin(Math.PI * over)];
    }
    /* The tool's point: on the brush while a character is written, gliding between two stops otherwise. */
    function tool(layer, t) {
      var stops = layer.path.map(function (stop) {
        if (stop.to) return { from: stop.at || 0, until: stop.at || 0, start: stop.to, end: stop.to };
        var written = scene.layers.filter(function (one) { return one.kind === "strokes" && one.id === stop.follow; })[0];
        var write = written && step(written, "write");
        return write && { from: write.at, until: write.at + write.lasts, start: tip(written, write.at),
          end: tip(written, write.at + write.lasts), written: written };
      }).filter(Boolean);
      var here = stops.filter(function (stop) { return stop.from <= t; }).pop(), next = stops.filter(function (stop) { return stop.from > t; })[0];
      if (!here) return next ? next.start : [0, 0];
      if (here.written && t <= here.until) return tip(here.written, t);
      if (!next) return here.end;
      var glide = Math.max(Math.min(GLIDE, next.from - here.until), 0.01);
      return mix(here.end, next.start, ease((t - (next.from - glide)) / glide));
    }
    return { strokes: strokes, stroke: stroke, alpha: alpha, pop: pop, tool: tool,
      face: function (layer, t) { return Math.cos(Math.PI * ease(turned(layer, t))); },
      lift: function (layer, t) { return Math.sin(Math.PI * turned(layer, t)); },
      wave: function (layer, t) { var item = step(layer, "press"), x = item ? part(item, t) : 0; return x > 0 && x < 1 ? x : null; } };
  }

  /* ---------- the drawing: made once, then only moved ---------- */
  function node(name, values, parent) {
    var made = doc.createElementNS(NS, name);
    Object.keys(values || {}).forEach(function (key) { made.setAttribute(key, values[key]); });
    if (parent) parent.appendChild(made);
    return made;
  }
  function draw(scene, host) {
    var time = clock(scene), moves = [], ids = 0;
    var svg = node("svg", { viewBox: "0 0 " + scene.size.join(" "), "aria-hidden": "true", focusable: "false" }, host);
    var page = node("g", { transform: "rotate(" + (scene.turn || 0) + " " + scene.size[0] / 2 + " " + scene.size[1] / 2 + ")" }, svg);
    function fades(layer, made) {
      if (layer.steps && layer.steps.length) moves.push(function (t) { made.setAttribute("opacity", time.alpha(layer, t)); });
    }
    var kinds = {
      image: function (layer, into) {
        fades(layer, node("image", { href: layer.url, x: layer.box[0], y: layer.box[1], width: layer.box[2], height: layer.box[3], preserveAspectRatio: "none" }, into));
      },
      text: function (layer, into) {
        var made = node("text", { x: layer.at[0], y: layer.at[1], "font-size": layer.size, fill: layer.ink, "text-anchor": "middle",
          "dominant-baseline": "central", "font-weight": layer.hanzi ? 400 : 700, "class": layer.hanzi ? "ss-han" : "" }, into);
        made.textContent = layer.text;
        var wide = made.getComputedTextLength ? made.getComputedTextLength() : 0;
        if (wide > layer.width) made.setAttribute("font-size", layer.size * layer.width / wide);
        fades(layer, made);
      },
      strokes: function (layer, into) {
        var side = layer.box[2], scale = side / GRID;
        var group = node("g", { transform: "translate(" + layer.box[0] + " " + (layer.box[1] + TOP * scale) + ") scale(" + scale + " " + -scale + ")" }, into);
        fades(layer, group);
        scene.glyph.strokes.slice(0, time.strokes).forEach(function (outline, index) {
          var line = scene.glyph.medians[index], id = "ss-clip-" + (++ids), glow = null;
          node("path", { d: outline }, node("clipPath", { id: id }, group));
          if (layer.glow) {
            glow = node("g", { fill: "none", stroke: layer.ink, "stroke-linejoin": "round" }, group);
            [[0.12, 0.07], [0.07, 0.1], [0.03, 0.16]].forEach(function (ring) { node("path", { d: outline, "stroke-width": GRID * ring[0], opacity: ring[1] }, glow); });
          }
          var brush = node("path", { d: "M" + line.map(function (p) { return p.join(" "); }).join("L"), fill: "none", stroke: layer.ink,
            "stroke-width": GRID * BRUSH, "stroke-linecap": "round", "stroke-linejoin": "round", "clip-path": "url(#" + id + ")",
            pathLength: 1, "stroke-dasharray": "1 2" }, group);
          var whole = node("path", { d: outline, fill: layer.ink }, group);
          moves.push(function (t) {
            var drawn = time.stroke(layer, index, t);
            brush.setAttribute("stroke-dashoffset", 1 - drawn);
            brush.setAttribute("visibility", drawn > 0 && drawn < 1 ? "visible" : "hidden");
            whole.setAttribute("visibility", drawn >= 1 ? "visible" : "hidden");
            if (glow) glow.setAttribute("visibility", drawn >= 1 ? "visible" : "hidden");
          });
        });
      },
      mark: function (layer, into) {
        var made = node("g", {}, into);
        node("circle", { r: 19, fill: "#fff" }, made);
        node("circle", { r: 15, fill: layer.good ? "#1FAE78" : "#E04A40" }, made);
        node("path", { d: layer.good ? "M-7 0L-2 5L7 -5" : "M-6 -6L6 6M6 -6L-6 6", fill: "none", stroke: "#fff", "stroke-width": 4, "stroke-linecap": "round", "stroke-linejoin": "round" }, made);
        moves.push(function (t) { made.setAttribute("transform", "translate(" + layer.at.join(" ") + ") scale(" + Math.max(time.pop(layer, t), 0.001) + ")"); });
      },
      ring: function (layer, into) {
        var made = node("circle", { cx: layer.at[0], cy: layer.at[1], fill: "none", stroke: layer.ink, "stroke-width": 3 }, into);
        moves.push(function (t) {
          var wave = time.wave(layer, t);
          made.setAttribute("visibility", wave === null ? "hidden" : "visible");
          if (wave !== null) { made.setAttribute("r", layer.size + 26 * wave); made.setAttribute("opacity", 1 - wave); }
        });
      },
      card: function (layer, into) {
        var made = node("g", {}, into), sides = [node("g", {}, made), node("g", {}, made)];
        layer.back.forEach(function (one) { kinds[one.kind](one, sides[0]); });
        layer.front.forEach(function (one) { kinds[one.kind](one, sides[1]); });
        moves.push(function (t) {
          var face = time.face(layer, t), lift = time.lift(layer, t);
          made.setAttribute("transform", "translate(" + layer.at.join(" ") + ") rotate(" + (layer.turn || 0) + ") translate(0 " + -10 * lift + ") scale(" + Math.max(Math.abs(face), 0.02) + " " + (1 + 0.05 * lift) + ")");
          sides[0].setAttribute("visibility", face > 0 ? "visible" : "hidden");
          sides[1].setAttribute("visibility", face > 0 ? "hidden" : "visible");
        });
      },
      tool: function (layer, into) {
        var made = node("image", { href: layer.url, width: layer.area[0], height: layer.area[1], preserveAspectRatio: "none" }, into);
        moves.push(function (t) {
          var at = time.tool(layer, t);
          made.setAttribute("transform", "translate(" + (at[0] - layer.tip[0]) + " " + (at[1] - layer.tip[1]) + ")");
        });
      }
    };
    scene.layers.forEach(function (layer) { if (kinds[layer.kind]) kinds[layer.kind](layer, page); });
    return function (t) { moves.forEach(function (move) { move(t); }); };
  }

  /* ---------- the pictures come first ---------- */
  function pictures(layers) {
    return layers.reduce(function (all, layer) {
      return all.concat(layer.url || [], layer.kind === "card" ? pictures(layer.back.concat(layer.front)) : []);
    }, []);
  }
  function loaded(offer) {
    return Promise.all(pictures(offer.scene.layers).concat(offer.photo_url).map(function (url) {
      return new Promise(function (resolve, reject) {
        var image = new root.Image(), timer = setTimeout(reject, WAIT);
        image.onload = function () { clearTimeout(timer); resolve(); };
        image.onerror = function () { clearTimeout(timer); reject(); };
        image.src = url;
      });
    }));
  }
  function still() { try { return root.matchMedia("(prefers-reduced-motion: reduce)").matches; } catch (error) { return false; } }

  /* ---------- the screen: the pain with the way out, the product at work, the real card with the choice ---------- */
  function words(key) { return root.esc(root.courseMessage(key, "")); }
  function show(offer, hooks) {
    var scene = offer.scene, esc = root.esc, from = doc.activeElement, element = doc.createElement("div");
    element.id = "shop-scene";
    element.setAttribute("role", "dialog");
    element.setAttribute("aria-modal", "true");
    element.setAttribute("aria-labelledby", "ss-say");
    element.tabIndex = -1;
    // No cross anywhere (owner, 2026-12-28): «Later» is the one way to close, and it is always there.
    element.innerHTML = '<div class="ss-page"><h2 id="ss-say">' + esc(scene.say) + '</h2><p class="ss-tip">' + esc(scene.tip) + "</p>"
      + '<div class="ss-stage" aria-hidden="true"><div class="ss-art"></div><div class="ss-panda"></div></div>'
      + '<div class="ss-goods"><div class="ss-row"><img alt="" src="' + esc(offer.photo_url) + '"><div><b>' + esc(offer.title) + "</b><strong>"
      + words("shopAdvice.price").replace("{n}", esc(offer.price)) + "</strong>" + (offer.preorder ? "<small>" + words("shopAdvice.preorder") + "</small>" : "") + "</div></div>"
      + '<button type="button" class="ss-go">' + esc(offer.button) + '</button><div class="ss-more">'
      + (offer.practice ? '<button type="button" class="ss-free">' + words("shopAdvice.practice") + "</button>" : "")
      + '<button type="button" class="ss-later">' + words("shopAdvice.later") + "</button></div></div></div>";
    [["--ss-top", scene.back[0]], ["--ss-end", scene.back[scene.back.length - 1]], ["--ss-ink", scene.ink], ["--ss-soft", scene.soft],
      ["--ss-go", scene.button[0]], ["--ss-edge", scene.button[1]]].forEach(function (pair) { element.style.setProperty(pair[0], pair[1]); });
    doc.body.appendChild(element);
    doc.documentElement.classList.add("ss-open");
    var paint = draw(scene, element.querySelector(".ss-art")), panda = element.querySelector(".ss-panda"), calm = still(), begun = 0, seen = 0, last = Date.now();
    paint(calm ? scene.seconds : 0);
    if (root.HSKPandaScenes) root.HSKPandaScenes.play(panda, PANDA[scene.panda] || "say", { seconds: scene.seconds, still: calm });
    function frame(now) {
      if (!open || open.element !== element) return;
      begun = begun || now;
      var t = Math.min((now - begun) / 1000, scene.seconds);
      paint(t);
      if (t < scene.seconds) root.requestAnimationFrame(frame);
    }
    if (!calm) root.requestAnimationFrame(frame);
    // Only the time it can be seen is counted, as with an ad.
    var timer = setInterval(function () {
      var now = Date.now();
      if (doc.visibilityState === "visible") seen += Math.min(500, now - last) / 1000;
      last = now;
    }, 200);
    function leave(action) {
      if (!open || open.element !== element) return;
      open = null;
      clearInterval(timer);
      if (root.HSKPandaScenes) root.HSKPandaScenes.stop(panda);
      element.remove();
      doc.documentElement.classList.remove("ss-open");
      if (from && from.isConnected && from.focus) from.focus({ preventScroll: true });
      hooks.left(action, Math.min(3600, Math.floor(seen)));
    }
    open = { element: element, leave: leave };
    element.querySelector(".ss-go").onclick = function () { hooks.link(offer.link_url); leave("link"); }; // inside the tap, so a browser lets the page open
    if (offer.practice) element.querySelector(".ss-free").onclick = function () { leave("practice"); };
    element.querySelector(".ss-later").onclick = function () { leave(null); };
    element.onkeydown = function (event) {
      if (event.key === "Escape") { event.preventDefault(); leave(null); return; }
      if (event.key !== "Tab") return;
      var controls = element.querySelectorAll("button"), first = controls[0], end = controls[controls.length - 1];
      if (event.shiftKey ? doc.activeElement === first || doc.activeElement === element : doc.activeElement === end) {
        event.preventDefault();
        (event.shiftKey ? end : first).focus();
      }
    };
    element.focus({ preventScroll: true });
  }

  root.HskShopScene = {
    /* hooks: may() — nothing of ours is in the way; shown(); link(url); left(action, seconds). Resolves to whether it opened. */
    open: function (offer, hooks) {
      return loaded(offer).then(function () {
        if (open || !hooks.may()) return false;
        show(offer, hooks);
        hooks.shown();
        return true;
      }, function () {
        if (root.HskDiag) root.HskDiag.report("course_ads", "load_failed", "shop_scene");
        return false;
      });
    },
    target: function () { return open && open.element; },
    close: function () { if (open) open.leave(null); },
    clock: clock
  };
})(window);
