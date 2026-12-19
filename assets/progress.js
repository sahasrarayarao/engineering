// Reads Sahasra's progress from a Google Sheet. Ticking "Done" there moves an idea to Projects.
const SHEET = "https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/gviz/tq?tqx=out:json&headers=1";
const root = document.body.dataset.root || ".";
const all = s => [...document.querySelectorAll(s)];
const make = (tag, text, props = {}) => Object.assign(document.createElement(tag), { textContent: text }, props);

function readRows(reply) {
  const { table } = JSON.parse(reply.slice(reply.indexOf("{"), reply.lastIndexOf("}") + 1));
  const text = c => c && c.v != null ? String(c.f ?? c.v) : "";
  return table.rows.map(({ c }) => ({
    id: text(c[0]), title: text(c[1]), done: c[2]?.v === true, date: text(c[3]),
    measured: text(c[4]), learned: text(c[5]), photo: text(c[6]), video: text(c[7])
  })).filter(r => r.id);
}
function details(r) {
  const box = document.createElement("div");
  if (r.date) box.append(make("p", "Finished " + r.date));
  if (r.measured) box.append(make("p", "Measured: " + r.measured));
  if (r.learned) box.append(make("p", "Learned: " + r.learned));
  for (const [label, url] of [["See the photo", r.photo], ["Watch the video", r.video]])
    if (url.startsWith("https://")) { const p = make("p", ""); p.append(make("a", label, { href: url, rel: "noopener" })); box.append(p); }
  if (!box.children.length) box.append(make("p", "Done. Notes are on the way."));
  return box;
}
function show(rows) {
  const done = rows.filter(r => r.done), ids = new Set(done.map(r => r.id));
  all("[data-idea]").forEach(li => li.hidden = ids.has(li.dataset.idea));
  all("[data-next]").forEach(ul => {
    [...ul.children].filter(li => !li.hidden).forEach((li, i) => li.hidden = i >= +ul.dataset.next);
  });
  all("[data-level]").forEach(s => s.hidden = !s.querySelector("li:not([hidden])"));
  all("[data-count]").forEach(p => p.textContent = `${done.length} of ${rows.length} done`);
  all("[data-finished]").forEach(ul => ul.replaceChildren(...done.slice(0, +ul.dataset.finished || undefined).map(r => {
    const li = document.createElement("li"), h = make("h3", "");
    h.append(make("a", r.title, { href: `${root}/ideas/${encodeURIComponent(r.id)}.html` }));
    li.append(h, details(r));
    return li;
  })));
  all("[data-none]").forEach(p => p.hidden = done.length > 0);
  all("[data-has-finished]").forEach(d => d.hidden = !done.length);
  all("[data-result]").forEach(box => {
    const r = done.find(r => r.id === box.dataset.result);
    box.hidden = !r;
    if (r) box.replaceChildren(make("h2", "Sahasra's result"), details(r));
  });
  all("[data-mark] a").forEach(a => a.textContent = ids.has(a.parentNode.dataset.mark) ? "Sahasra: edit this result" : "Sahasra: mark this as done");
}
const KEY = "engineering-progress";
try { show(JSON.parse(localStorage.getItem(KEY))); } catch { all("[data-next]").forEach(ul => [...ul.children].forEach((li, i) => li.hidden = i >= +ul.dataset.next)); }
fetch(SHEET).then(r => r.text()).then(t => {
  const rows = readRows(t);
  show(rows);
  try { localStorage.setItem(KEY, JSON.stringify(rows)); } catch {}
}).catch(() => all("[data-count]").forEach(p => { if (!p.textContent) p.textContent = "Progress couldn't load. Refresh to try again."; }));
