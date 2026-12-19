// Shows the meaning of a dotted word on hover, focus or tap, and filters the dictionary.
const card = document.createElement("div");
card.id = "note"; card.hidden = true; card.setAttribute("role", "status");
document.body.append(card);
let shown, timer;
function openNote(a) {
  clearTimeout(timer); shown = a;
  const links = [];
  if (a.dataset.more && !location.pathname.endsWith(a.dataset.more.replace("..", "")))
    links.push(Object.assign(document.createElement("a"), { href: a.dataset.more, textContent: "Learn the idea" }));
  if (a.dataset.part) links.push(Object.assign(document.createElement("a"), { href: a.dataset.part, textContent: "About the part" }));
  links.push(Object.assign(document.createElement("a"), { href: a.href, textContent: "Open in dictionary" }));
  card.replaceChildren(Object.assign(document.createElement("p"), { textContent: a.dataset.note }), ...links);
  card.hidden = false;
  const r = a.getBoundingClientRect(), w = card.offsetWidth;
  card.style.left = Math.max(12, Math.min(r.left, document.documentElement.clientWidth - w - 12)) + scrollX + "px";
  card.style.top = (r.bottom + card.offsetHeight + 8 > innerHeight && r.top > card.offsetHeight ? r.top - card.offsetHeight - 4 : r.bottom + 4) + scrollY + "px";
}
const close = () => { card.hidden = true; shown = null; };
const closeSoon = () => { clearTimeout(timer); timer = setTimeout(close, 250); };
document.querySelectorAll(".term").forEach(a => {
  a.addEventListener("mouseenter", () => openNote(a));
  a.addEventListener("mouseleave", closeSoon);
  a.addEventListener("focus", () => openNote(a));
  a.addEventListener("click", e => { e.preventDefault(); openNote(a); });
});
card.addEventListener("mouseenter", () => clearTimeout(timer));
card.addEventListener("mouseleave", closeSoon);
document.addEventListener("keydown", e => { if (e.key === "Escape") close(); });
document.addEventListener("click", e => { if (shown && !e.target.closest(".term,#note")) close(); });

const find = document.getElementById("find");
if (find) find.addEventListener("input", () => {
  const q = find.value.trim().toLowerCase(); let any = false;
  document.querySelectorAll("#terms dt").forEach(dt => {
    const dd = dt.nextElementSibling, hit = (dt.textContent + " " + dd.textContent).toLowerCase().includes(q);
    dt.hidden = dd.hidden = !hit; any ||= hit;
  });
  document.getElementById("nothing").hidden = any;
});
