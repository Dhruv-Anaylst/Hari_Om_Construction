(function () {
  var root = document.documentElement;
  var storageKey = "hari-om-theme";
  var themeColor = document.querySelector('meta[name="theme-color"]');

  function applyTheme(theme, save) {
    var dark = theme === "dark";
    root.setAttribute("data-theme", dark ? "dark" : "light");
    if (document.body) document.body.setAttribute("data-theme", dark ? "dark" : "light");
    if (themeColor) themeColor.setAttribute("content", dark ? "#111b24" : "#fffaf5");

    var toggle = document.querySelector(".theme-toggle");
    if (toggle) {
      toggle.setAttribute("aria-pressed", String(dark));
      toggle.setAttribute("aria-label", dark ? "Switch to light mode" : "Switch to dark mode");
      var label = toggle.querySelector(".theme-toggle-label");
      var icon = toggle.querySelector(".theme-toggle-icon");
      if (label) label.textContent = dark ? "Light mode" : "Dark mode";
      if (icon) icon.textContent = dark ? "☀" : "☾";
    }

    if (save) {
      try { localStorage.setItem(storageKey, dark ? "dark" : "light"); } catch (error) {}
    }
  }

  var savedTheme = "light";
  try { savedTheme = localStorage.getItem(storageKey) || "light"; } catch (error) {}
  applyTheme(savedTheme, false);

  document.addEventListener("click", function (event) {
    var toggle = event.target.closest && event.target.closest(".theme-toggle");
    if (!toggle) return;
    applyTheme(root.getAttribute("data-theme") === "dark" ? "light" : "dark", true);
  });

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(root.getAttribute("data-theme"), false);
  });
})();
