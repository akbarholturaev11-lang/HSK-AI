// The clips of the public pages: one of the whole product in the hero of the home page, one of every section.
(function () {
  "use strict";
  if (window.HSKProPanda) {
    document.querySelectorAll("[data-panda-pose]").forEach(function (visual) {
      window.HSKProPanda.mount(visual, {pose: visual.dataset.pandaPose});
    });
  }
  // The Panda behind the hero changes its pose together with the background colour. The seconds are those
  // of HERO in scripts/record_public_site_media.py.
  var scenes = [[0, "map", "cheer"], [1.65, "path", "teach"], [4, "word", "front"], [6.5, "voice", "listen"],
    [8.5, "writing", "write"], [13.5, "lenta", "cheer"], [19, "dictionary", "teach"], [27.6, "dialogue", "say"],
    [30.8, "training", "front"], [34.3, "test", "write"], [37.8, "ai", "ask"], [42.4, "tasks", "cheer"],
    [46.4, "rating", "front"]];
  var hero = document.querySelector(".home-hero");
  var pandas = document.createElement("div");
  function showPanda(pose) {
    Array.prototype.forEach.call(pandas.children, function (panda) {
      panda.classList.toggle("is-on", panda.dataset.pose === pose);
    });
  }
  if (hero && window.HSKPandaScenes) {
    pandas.className = "scene-pandas";
    pandas.setAttribute("aria-hidden", "true");
    pandas.innerHTML = scenes.map(function (scene) { return scene[2]; }).filter(function (pose, at, all) {
      return all.indexOf(pose) === at;
    }).map(function (pose) {
      return '<span data-pose="' + pose + '">' + window.HSKPandaScenes.svg(pose, .9, "-10 0 124 110") + "</span>";
    }).join("");
    hero.prepend(pandas);
    showPanda(scenes[0][2]);
  }
  var motion = matchMedia("(prefers-reduced-motion: reduce)");
  var data = matchMedia("(prefers-reduced-data: reduce)");

  // Plays while its frame is on the screen and motion is welcome. ``still`` is what a section shows until then,
  // and what is left when the clip does not load.
  function present(frame, video, still, failure) {
    var visible = false, failed = false, wantsMotion = true;
    function update() {
      if (failed || !visible || document.hidden || !wantsMotion || motion.matches ||
          data.matches || (navigator.connection && navigator.connection.saveData)) {
        video.pause();
        return;
      }
      if (!video.src) video.src = video.dataset.src;
      if (still.isConnected) still.replaceWith(video);
      video.muted = true;
      video.play().catch(function () { /* Browser power saving may block autoplay. */ });
    }
    video.addEventListener("error", function () {
      failed = true;
      if (failure) failure();
      video.replaceWith(still);
    });
    // Keep the frame clear of player chrome. Keyboard users can stop motion.
    video.tabIndex = 0;
    video.addEventListener("keydown", function (event) {
      if (event.key !== " " && event.key !== "Enter") return;
      event.preventDefault();
      wantsMotion = !wantsMotion;
      update();
    });
    if (!window.IntersectionObserver) return;
    new IntersectionObserver(function (entries) {
      visible = entries[entries.length - 1].isIntersecting;
      update();
    }, {threshold: .2}).observe(frame);
    document.addEventListener("visibilitychange", update);
    motion.addEventListener("change", update);
    data.addEventListener("change", update);
  }

  var main = document.querySelector("[data-product-video]");
  if (main) {
    var poster = new Image(main.width, main.height);
    poster.alt = main.getAttribute("aria-label");
    main.addEventListener("timeupdate", function () {
      var scene = scenes.filter(function (one) { return main.currentTime >= one[0]; }).pop();
      if (document.body.dataset.scene === scene[1]) return;
      document.body.dataset.scene = scene[1];
      showPanda(scene[2]);
    });
    present(main.parentNode, main, poster, function () {
      poster.src = main.poster;
      delete document.body.dataset.scene;
      showPanda(scenes[0][2]);
    });
  }
  document.querySelectorAll("img[data-clip]").forEach(function (still) {
    var video = document.createElement("video");
    video.width = still.getAttribute("width");
    video.height = still.getAttribute("height");
    video.poster = still.src;
    video.dataset.src = still.dataset.clip;
    video.muted = video.loop = video.playsInline = video.disablePictureInPicture = true;
    video.setAttribute("playsinline", "");
    video.setAttribute("aria-label", still.closest("section,article").querySelector("h2,h3").textContent);
    present(still.parentNode, video, still);
  });
})();
