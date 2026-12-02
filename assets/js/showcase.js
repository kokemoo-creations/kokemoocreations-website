/* Filterable gallery — see layouts/partials/filter-gallery.html.
   Tiles are rendered visible by default; chips only toggle [hidden]. */
(function () {
  "use strict";

  function initGallery(root) {
    var chips = Array.prototype.slice.call(root.querySelectorAll("[data-filter]"));
    var items = Array.prototype.slice.call(root.querySelectorAll(".fg-item"));
    var status = root.querySelector("[data-fg-status]");
    var noun = root.getAttribute("data-noun") || "images";

    function apply(category) {
      var activeChip = null;
      chips.forEach(function (chip) {
        var on = chip.getAttribute("data-filter") === category;
        if (on) activeChip = chip;
        chip.classList.toggle("is-active", on);
        chip.setAttribute("aria-pressed", on ? "true" : "false");
      });

      var shown = 0;
      items.forEach(function (item) {
        var cats = (item.getAttribute("data-cats") || "").split("|");
        var match = category === "*" || cats.indexOf(category) !== -1;
        item.hidden = !match;
        if (match) shown += 1;
      });

      if (status) {
        status.textContent = category === "*"
          ? "Showing all " + shown + " " + noun
          : "Showing " + shown + " " + noun + " in " + category;
      }
    }

    chips.forEach(function (chip) {
      chip.addEventListener("click", function () {
        apply(chip.getAttribute("data-filter"));
      });
    });

    // Exposed for the specialty-card "See examples" buttons, which jump to the
    // portfolio and filter it to a matching category.
    root.__filterBy = apply;
  }

  // "See examples" links on the photography specialty cards: scroll to the
  // gallery (via the #portfolio anchor) and filter it. Without JS the anchor
  // still scrolls, so the gallery is simply shown unfiltered.
  function initFilterLinks() {
    document.addEventListener("click", function (e) {
      var link = e.target && e.target.closest ? e.target.closest("[data-filter-goto]") : null;
      if (!link) return;
      var category = link.getAttribute("data-filter-goto");
      var gallery = document.querySelector("#portfolio [data-fg]");
      if (gallery && typeof gallery.__filterBy === "function") {
        gallery.__filterBy(category);
      }
    });
  }

  function ready() {
    Array.prototype.forEach.call(document.querySelectorAll("[data-fg]"), initGallery);
    initFilterLinks();
  }

  if (document.readyState === "loading") {
    document.addEventListener("DOMContentLoaded", ready);
  } else {
    ready();
  }
})();
