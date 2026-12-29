/* Runs before the page is drawn, so the saved light or dark choice never flashes. */
(() => {
  const dark = matchMedia("(prefers-color-scheme: dark)");
  let saved = null;
  try { saved = localStorage.getItem("headroom-theme"); } catch { /* storage can be blocked */ }
  const set = (t) => { document.documentElement.dataset.theme = t; };
  set(saved || (dark.matches ? "dark" : "light"));
  dark.addEventListener("change", (e) => { if (!saved) set(e.matches ? "dark" : "light"); });
  window.switchTheme = () => {
    saved = document.documentElement.dataset.theme === "dark" ? "light" : "dark";
    set(saved);
    try { localStorage.setItem("headroom-theme", saved); } catch { /* lasts for this visit only */ }
    return saved;
  };
})();
