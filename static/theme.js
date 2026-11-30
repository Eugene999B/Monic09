/* Single theme controller for every browser surface. */
(() => {
  "use strict";
  const root = document.documentElement;
  const key = "monic09-theme";
  const system = matchMedia("(prefers-color-scheme: dark)");
  const valid = value => ["light","dark","system"].includes(value) ? value : null;
  function read() {
    try {
      return valid(sessionStorage.getItem(key))
        || valid(window.Monic09Privacy?.getPreference(key, null)) || "light";
    } catch (_) { return "light"; }
  }
  function render(preference) {
    preference = valid(preference) || "light";
    const dark = preference === "dark" || (preference === "system" && system.matches);
    root.dataset.theme = dark ? "dark" : "light";
    root.dataset.themePreference = preference;
    document.querySelectorAll("[data-theme-toggle]").forEach(button => {
      const words = {en:["Light mode","Dark mode","Switch to light mode","Switch to dark mode"],fr:["Mode clair","Mode sombre","Passer au mode clair","Passer au mode sombre"],tw:["Hann kwan","Sum kwan","Sesa kɔ hann kwan so","Sesa kɔ sum kwan so"]}[root.lang] || ["Light mode","Dark mode","Switch to light mode","Switch to dark mode"];
      const text = words[dark?0:1];
      const label = button.querySelector("[data-theme-label]");
      const icon = button.querySelector("[data-theme-icon]");
      if (label) label.textContent = text;
      if (icon) icon.textContent = dark ? "☀" : "☾";
      button.setAttribute("aria-label", words[dark?2:3]);
      button.title = words[dark?2:3];
      button.setAttribute("aria-pressed", String(dark));
    });
    document.querySelectorAll("[data-theme-choice]").forEach(button => {
      const active = button.dataset.themeChoice === preference;
      button.classList.toggle("active", active);
      button.setAttribute("aria-pressed", String(active));
    });
    const meta = document.querySelector('meta[name="theme-color"]');
    if (meta) meta.content = dark ? "#101827" : "#f5f7fb";
    window.dispatchEvent(new Event("monic09:theme"));
  }
  function choose(value) {
    if (!valid(value)) return;
    // A user's explicit theme selection is remembered for the current tab.
    // Persistent preferences are written only when cookie consent allows them.
    try { sessionStorage.setItem(key, value); } catch (_) {}
    try { window.Monic09Privacy?.setPreference(key, value); } catch (_) {}
    render(value);
  }
  render(read());
  document.addEventListener("DOMContentLoaded", () => render(root.dataset.themePreference));
  document.addEventListener("click", event => {
    const button = event.target.closest?.("[data-theme-toggle], [data-theme-choice]");
    if (!button) return;
    event.preventDefault();
    choose(button.dataset.themeChoice || (root.dataset.theme === "dark" ? "light" : "dark"));
  });
  system.addEventListener?.("change", () => {
    if (root.dataset.themePreference === "system") render("system");
  });
  window.addEventListener("storage", event => {
    if (event.key === key && window.Monic09Privacy?.allows("preferences")) render(read());
  });
})();
