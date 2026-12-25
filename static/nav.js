(function () {
  window.toggleNav = function () {
    var nav = document.getElementById("siteNav");
    var btn = document.getElementById("navToggle");
    if (!nav) return;
    var isOpen = nav.classList.toggle("open");
    if (btn) {
      btn.classList.toggle("active", isOpen);
      btn.setAttribute("aria-expanded", isOpen ? "true" : "false");
    }
  };

  function closeNav() {
    var nav = document.getElementById("siteNav");
    var btn = document.getElementById("navToggle");
    if (nav) nav.classList.remove("open");
    if (btn) {
      btn.classList.remove("active");
      btn.setAttribute("aria-expanded", "false");
    }
  }

  document.addEventListener("click", function (e) {
    var nav = document.getElementById("siteNav");
    var btn = document.getElementById("navToggle");
    if (!nav || !nav.classList.contains("open")) return;
    if (nav.contains(e.target) || (btn && btn.contains(e.target))) return;
    closeNav();
  });

  document.addEventListener("keydown", function (e) {
    if (e.key === "Escape") closeNav();
  });

  document.addEventListener("click", function (e) {
    var link = e.target.closest ? e.target.closest("#siteNav a, #siteNav button") : null;
    if (link) closeNav();
  });
})();
