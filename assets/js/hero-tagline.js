/* Hero headline rotator — see the .hero-rotator block in layouts/home.html and
   site.Params.taglines in hugo.toml. Cross-fades one line at a time and stands
   still when motion is reduced, the tab is hidden, the headline is scrolled out
   of view, or a keyboard user has focus inside it. */
(function () {
  "use strict";

  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)");
  var MIN_INTERVAL = 600;
  var DEFAULT_INTERVAL = 1200;

  function initRotator(root) {
    var lines = Array.prototype.slice.call(root.querySelectorAll(".hero-line"));
    if (lines.length < 2) return;

    // Focus inside the hero (the CTA buttons) stills the headline, which gives
    // keyboard users a way to stop the motion while they read.
    var hero = root.closest(".home-hero") || root;

    var interval = parseInt(root.getAttribute("data-interval"), 10);
    if (!isFinite(interval) || interval < MIN_INTERVAL) interval = DEFAULT_INTERVAL;

    var current = 0;
    var timer = null;
    var onScreen = true;
    var focused = false;

    function show(index) {
      lines[current].classList.remove("is-active");
      current = index;
      lines[current].classList.add("is-active");
    }

    function start() {
      if (timer !== null || reduce.matches || document.hidden || !onScreen || focused) return;
      timer = window.setInterval(function () {
        show((current + 1) % lines.length);
      }, interval);
    }

    function stop() {
      if (timer !== null) window.clearInterval(timer);
      timer = null;
    }

    // A keyboard user reading the headline should not have it change under them.
    hero.addEventListener("focusin", function () {
      focused = true;
      stop();
    });
    hero.addEventListener("focusout", function () {
      focused = false;
      start();
    });

    document.addEventListener("visibilitychange", function () {
      if (document.hidden) stop();
      else start();
    });

    if ("IntersectionObserver" in window) {
      new IntersectionObserver(function (entries) {
        entries.forEach(function (entry) {
          onScreen = entry.isIntersecting;
          if (onScreen) start();
          else stop();
        });
      }).observe(root);
    }

    function onReduceChange() {
      if (reduce.matches) {
        stop();
        show(0);
      } else {
        start();
      }
    }
    if (typeof reduce.addEventListener === "function") {
      reduce.addEventListener("change", onReduceChange);
    } else if (typeof reduce.addListener === "function") {
      reduce.addListener(onReduceChange);
    }

    start();
  }

  function ready() {
    Array.prototype.forEach.call(
      document.querySelectorAll("[data-tagline-rotator]"),
      initRotator
    );
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ready);
  } else {
    ready();
  }
})();
