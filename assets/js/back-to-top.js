/* Back-to-top shortcut — see layouts/partials/back-to-top.html.
   The button is only visible in the mobile/band layout (CSS); this script
   reveals it once the top menu has scrolled away and returns the reader to
   the very top. */
(function () {
  "use strict";

  var button = document.querySelector("[data-back-to-top]");
  if (!button) return;

  var reduce = window.matchMedia
    ? window.matchMedia("(prefers-reduced-motion: reduce)")
    : { matches: false };
  var SHOW_AFTER = 320; // just past the 264–304px sidebar band
  var ticking = false;

  function focusTop() {
    var skip = document.querySelector(".skip-link");
    if (!skip) return;
    try {
      skip.focus({ preventScroll: true });
    } catch (e) {
      skip.focus();
    }
  }

  function update() {
    ticking = false;
    var y = window.pageYOffset || document.documentElement.scrollTop || 0;
    var visible = y > SHOW_AFTER;
    var wasVisible = button.classList.contains("is-visible");

    button.classList.toggle("is-visible", visible);

    // If a keyboard user is on the button when it hides at the top, keep focus
    // on the page rather than letting it fall back to <body>.
    if (wasVisible && !visible && document.activeElement === button) {
      var keyboard = false;
      try {
        keyboard = button.matches(":focus-visible");
      } catch (e) {}
      if (keyboard) focusTop();
    }
  }

  function onScroll() {
    if (ticking) return;
    ticking = true;
    if (window.requestAnimationFrame) {
      window.requestAnimationFrame(update);
    } else {
      window.setTimeout(update, 16);
    }
  }

  button.addEventListener("click", function () {
    if (!reduce.matches && "scrollBehavior" in document.documentElement.style) {
      window.scrollTo({ top: 0, behavior: "smooth" });
    } else {
      window.scrollTo(0, 0);
    }
  });

  window.addEventListener("scroll", onScroll, { passive: true });
  window.addEventListener("resize", update, { passive: true });
  update();
})();
