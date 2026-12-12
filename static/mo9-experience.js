/* Native details keeps catalogue filters usable even without JavaScript. */
document.addEventListener("DOMContentLoaded", () => {
  const filters = document.querySelector("[data-mo9-filter]");
  if (!filters) return;
  const mobile = window.matchMedia("(max-width: 760px)");
  const synchronize = () => { filters.open = !mobile.matches; };
  synchronize();
  mobile.addEventListener?.("change", synchronize);
});
