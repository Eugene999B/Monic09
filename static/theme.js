(() => {
  try {
    const saved = (window.Monic09Privacy ? window.Monic09Privacy.getPreference("monic09-theme", "light") : (localStorage.getItem("monic09-theme") || "light"));
    const resolved = saved === "system"
      ? (matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light")
      : saved;
    document.documentElement.dataset.theme = resolved;
    document.documentElement.dataset.themePreference = saved;
  } catch (_) {
    document.documentElement.dataset.theme = "light";
    document.documentElement.dataset.themePreference = "light";
  }
})();
