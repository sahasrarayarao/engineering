// The "kit only" switch on the page of things built around the world.
const only = document.getElementById("kit-only"), count = document.getElementById("built-count"), before = count.textContent;
function filter() {
  document.querySelectorAll("[data-extra]").forEach(li => li.hidden = only.checked);
  document.querySelectorAll("[data-hard], [data-interest]").forEach(s => s.hidden = !s.querySelector("li:not([hidden])"));
  count.textContent = only.checked ? `${document.querySelectorAll(".built > li:not([hidden])").length} builds that need nothing extra` : before;
}
only.onchange = filter;
filter();
