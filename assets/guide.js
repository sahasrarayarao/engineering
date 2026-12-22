// The step-by-step pages: shows one step, remembers what is done, opens the next one, and takes pictures.
// Visitors' ticks stay in their own browser. Sahasra's private link (#key=...) saves hers to the Google Sheet. See backend/SETUP.md.
(() => {
const box = document.querySelector("[data-guide]"); if (!box) return;
const info = JSON.parse(box.dataset.guide), ID = info.id;
const $ = (s, el = box) => el.querySelector(s), $$ = (s, el = box) => [...el.querySelectorAll(s)];
const H = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const read = (k, d) => { try { return JSON.parse(localStorage.getItem(k)) ?? d; } catch { return d; } };
const keep = (k, v) => { try { localStorage.setItem(k, JSON.stringify(v)); } catch {} };
const still = matchMedia("(prefers-reduced-motion: reduce)");
const BOOK = "https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/gviz/tq?tqx=out:json&headers=1&sheet=";
const steps = $$("[data-step]"), ids = steps.map(s => s.dataset.step), end = $("[data-end]");

// The private link: keep the key in this browser and take it out of the address bar at once.
const link = location.hash.match(/^#key=([0-9a-f]{40})$/);
if (link) { keep("engineering-key", link[1]); history.replaceState(null, "", location.pathname); }
let key = read("engineering-key", ""), server = "", sheet = null;
const own = !!key, MINE = `guide-${ID}${own ? "-sahasra" : ""}`, WAIT = `guide-${ID}-waiting`;
let done = read(MINE, {}), waiting = own ? read(WAIT, {}) : {}, files = [];

/* ---------- the picture ---------- */
const svg = $("#drawing svg"), whole = svg.getAttribute("viewBox"), pieces = $$(".piece", svg), badges = $$(".badge", svg), targets = $$(".target", svg), fan = $(".fan", svg), points = $$(".point", svg);
$("#drawing").remove();
let timer, spin, checker = null;
function paint(n, after) {
  pieces.forEach(p => {
    const from = +p.dataset.from, until = +p.dataset.until, on = from <= n && (until > n || (until === n && !after && "swap" in p.dataset)), fresh = from === n;
    p.style.display = on && (after || !fresh) ? "" : "none";
    p.classList.toggle("fresh", fresh && after);
  });
  badges.forEach(b => b.style.display = after && +b.dataset.at === n ? "" : "none");
  points.forEach(p => p.style.display = +p.dataset.at === n ? "" : "none");
  targets.forEach(b => b.style.display = +b.dataset.at === n ? "" : "none");   // where to aim, before and after
}
function stage(n) {
  clearTimeout(timer); cancelAnimationFrame(spin); fan.style.transform = ""; toAfter = null; point(n, -1);
  const st = $(".stage", steps[n]); if (!st) return;
  const changes = pieces.some(p => +p.dataset.from === n), close = st.dataset.view;
  const before = H("button", { textContent: "Before", type: "button" }), after = H("button", { textContent: "After", type: "button" }), zoom = H("button", { type: "button", className: "zoom" });
  const set = a => { clearTimeout(timer); paint(n, a); before.setAttribute("aria-pressed", !a); after.setAttribute("aria-pressed", a); };
  let big = false; const look = () => { svg.setAttribute("viewBox", big ? whole : close); zoom.textContent = big ? "Zoom in" : "See it all"; };
  before.onclick = () => set(false); after.onclick = () => set(true); zoom.onclick = () => { big = !big; look(); };
  zoom.hidden = close === whole; look();
  const bar = H("div", { className: "tabs" }); if (changes) bar.append(before, after); bar.append(zoom);
  st.replaceChildren(svg, bar); toAfter = () => set(true);
  set(true);
  if (changes && !still.matches) { set(false); timer = setTimeout(() => set(true), 900); }
  if (st.dataset.spin && !still.matches) {
    let t0 = performance.now(), last = t0, turn = 0;
    const go = t => {
      const s = (t - t0) / 1000, c = s % 8;
      const v = st.dataset.spin === "breathe" ? 450 + 300 * Math.cos(s * .8) : c < 3 ? 700 : c < 4 ? 0 : c < 7 ? -700 : 0;
      turn += v * Math.min(.1, (t - last) / 1000); last = t; fan.style.transform = `rotate(${turn}deg)`; spin = requestAnimationFrame(go);
    };
    spin = requestAnimationFrame(go);
  }
}

// Tap an instruction: its number lights up where the work is. Tap it again to see all the numbers.
let toAfter = null;
function point(n, k, move) {
  const s = steps[n], all = $$("[data-point]", s), b = all[k];
  $$(".lit", s).forEach(e => { e.classList.remove("lit"); delete e.dataset.n; });
  all.forEach((x, i) => x.setAttribute("aria-pressed", i === k));
  points.forEach(p => { const mine = +p.dataset.at === n, on = mine && +p.dataset.n === k + 1; p.classList.toggle("on", on); p.classList.toggle("off", mine && k >= 0 && !on); });
  if (!b) return;
  const st = $(".stage", s), drawn = points.some(p => +p.dataset.at === n && +p.dataset.n === k + 1), lit = b.dataset.lit ? $$(b.dataset.lit, s) : [];
  lit.forEach(e => { e.classList.add("lit"); e.dataset.n = k + 1; });
  if (drawn && toAfter) toAfter();
  const goal = drawn ? st : lit[0]; if (!goal || !move) return;
  const top = $(".trail").offsetHeight + 12, r = goal.getBoundingClientRect();
  if (r.top < top || Math.min(r.bottom, r.top + 300) > innerHeight) scrollTo({ top: r.top + scrollY - top, behavior: still.matches ? "auto" : "smooth" });
}

/* ---------- one step at a time ---------- */
let at = -1;
const next = () => { const n = ids.findIndex(i => !done[i]); return n < 0 ? ids.length : n; };
function show(n, move) {
  at = n;
  steps.forEach((s, i) => s.hidden = i !== n);
  end.hidden = n !== ids.length;
  $$(".trail a").forEach((a, i) => { a.toggleAttribute("aria-current", i === n); if (i === n) a.setAttribute("aria-current", "step"); });
  if (n < ids.length) stage(n); else { cancelAnimationFrame(spin); album(); }
  if (move) {
    const s = n < ids.length ? steps[n] : end;
    history.replaceState(null, "", "#" + s.id);
    $("h2", s).focus({ preventScroll: true });
    const bar = $(".trail"), stuck = getComputedStyle(bar).position === "sticky" ? bar.offsetHeight : 0;
    scrollTo({ top: s.getBoundingClientRect().top + scrollY - stuck - 16, behavior: still.matches ? "auto" : "smooth" });
  }
}
function trail() {
  const n = ids.filter(i => done[i]).length;
  $$(".trail a").forEach((a, i) => { a.classList.toggle("done", !!done[ids[i]]); a.textContent = done[ids[i]] ? "✓" : i + 1; });
  let t = n ? `${n} of ${ids.length} steps done.` : `${ids.length} small steps. Do one, press Done, and the next one opens.`;
  if (own) t += Object.keys(waiting).length ? " Some ticks are waiting to reach your sheet." : sheet ? " Saved in your sheet." : "";
  else if (sheet) { const s = Object.keys(sheet).length; if (s) t += ` Sahasra has done ${s}.`; }
  $("[data-trail]").textContent = t;
  steps.forEach((s, i) => { const d = !!done[ids[i]]; s.doneButton.textContent = d ? "Next step" : i === ids.length - 1 ? "Done! I built it" : "Done! Next step"; s.undo.hidden = !d; });
  if (checker) checker.paint();
}
const today = () => { const d = new Date(); return new Date(d - d.getTimezoneOffset() * 6e4).toISOString().slice(0, 10); };
function mark(i, yes) {
  if (yes) done[ids[i]] = today(); else delete done[ids[i]];
  keep(MINE, done);
  if (own) { waiting[ids[i]] = done[ids[i]] || ""; keep(WAIT, waiting); flush(); }
  trail();
}

/* ---------- the Google Sheet ---------- */
async function call(action, more = {}) {
  if (!server) throw Error("offline");
  const r = await fetch(server, { method: "POST", body: JSON.stringify({ key, action, project: ID, ...more }) });   // plain text, so no preflight
  const o = await r.json(); if (!o.ok) throw Error(o.error || "busy"); return o;
}
let sending = false;
async function flush() {
  if (sending || !server) return; sending = true;
  try {
    for (let k; (k = Object.keys(waiting)[0]) != null;) {
      const v = waiting[k]; await call("done", { step: k, done: !!v, date: v });
      if (waiting[k] === v) delete waiting[k];
      keep(WAIT, waiting);
    }
    notice("");
  } catch (e) { notice(e.message === "key" ? "This private link has stopped working. Ask for a new one." : "No connection to the sheet right now. Your ticks are safe here and will be sent later."); }
  sending = false; trail();
}
const note = H("p", { className: "todo", hidden: true }); note.setAttribute("role", "status"); $(".trail").after(note);
const notice = t => { note.textContent = t; note.hidden = !t; };
async function tab(name) {
  const t = await (await fetch(BOOK + name)).text();
  return JSON.parse(t.slice(t.indexOf("{"), t.lastIndexOf("}") + 1)).table.rows.map(r => r.c.map(c => c ? c.v : null));
}
async function connect() {
  try {
    const [rows, set] = await Promise.all([tab("Steps"), tab("Settings")]);
    sheet = {}; rows.forEach(r => { if (r[0] === ID && r[3] === true) sheet[r[1]] = "yes"; });
    const url = String((set.find(r => r[0] === "Web app URL") || [])[1] || "");
    if (/^https:\/\/script\.google\.com\/macros\/s\/[\w-]+\/exec$/.test(url)) server = url;
  } catch { if (own) notice("The sheet couldn't be read. You can keep going. Your ticks are safe here."); }
  if (own && sheet) {
    // The sheet is right, except for ticks that have not reached it yet.
    const was = next();
    done = { ...sheet }; for (const k in waiting) if (waiting[k]) done[k] = waiting[k]; else delete done[k];
    keep(MINE, done);
    if (at === was && next() !== was && !location.hash) show(next());
    if (!server) notice("Saving isn't switched on yet. Ask a parent to finish the setup. Your ticks are safe here.");
  }
  trail();
  if (!server) return;
  if (own) flush();
  try { files = (own ? await call("open") : await (await fetch(`${server}?project=${ID}`)).json()).uploads || []; } catch (e) { if (e.message === "key") notice("This private link has stopped working. Ask for a new one."); }
  gallery(); if (at === ids.length) album();
}

/* ---------- pictures and videos ---------- */
const cache = {};
const photo = id => cache[id] ||= (own ? call("photo", { id }) : fetch(`${server}?photo=${encodeURIComponent(id)}`).then(r => r.json())).then(o => o.data).catch(() => { delete cache[id]; return ""; });
function figure(f, edit) {
  const step = steps[ids.indexOf(f.step)], name = step ? $(".hl", step).textContent : "", fig = H("figure");
  if (f.kind === "photo") {
    const img = H("img", { alt: f.caption || `Sahasra's picture: ${name}`, src: f.local || "" });
    if (!f.local) photo(f.id).then(d => { if (/^data:image\/jpeg;base64,/.test(d)) img.src = d; });
    fig.append(img);
  } else if (f.local) fig.append(H("video", { src: f.local, controls: true, playsInline: true }));
  else if (own) fig.append(H("a", { className: "button", href: `https://drive.google.com/file/d/${encodeURIComponent(f.id)}/view`, target: "_blank", rel: "noopener", textContent: "Watch the video" }));
  else fig.append(H("iframe", { src: `https://drive.google.com/file/d/${encodeURIComponent(f.id)}/preview`, title: f.caption || `Sahasra's video: ${name}`, allow: "fullscreen", loading: "lazy" }));
  fig.append(H("figcaption", { textContent: [f.caption, own ? (f.shown ? "Shown on the site." : "Only you and your family can see this.") : ""].filter(Boolean).join(" ") }));
  if (edit) {
    let sure = false; const b = H("button", { type: "button", textContent: "Delete", onclick: async () => {
      if (!sure) { sure = true; b.textContent = "Tap again to delete"; setTimeout(() => { sure = false; b.textContent = "Delete"; }, 4000); return; }
      b.disabled = true;
      try { await call("remove", { id: f.id }); files = files.filter(x => x !== f); gallery(); } catch { b.disabled = false; b.textContent = "Couldn't delete. Try again"; }
    } }); fig.append(b);
  }
  return fig;
}
function gallery() {
  steps.forEach((s, i) => {
    const mine = files.filter(f => f.step === ids[i]);
    s.pictures.replaceChildren(...(mine.length && !own ? [H("h3", { textContent: "Sahasra's own" })] : []), ...mine.map(f => figure(f, own)));
  });
}
function album() { $("[data-album]").replaceChildren(H("div", { className: "shots" }, ...files.map(f => figure(f)))); }

// Shrinking a photo also drops the hidden place and time that phones store in it.
async function small(file) {
  const bmp = await createImageBitmap(file), k = Math.min(1, 1600 / Math.max(bmp.width, bmp.height));
  const c = H("canvas", { width: Math.round(bmp.width * k), height: Math.round(bmp.height * k) });
  c.getContext("2d").drawImage(bmp, 0, 0, c.width, c.height);
  return new Promise((ok, no) => c.toBlob(b => b ? ok(b) : no(Error("photo")), "image/jpeg", .85));
}
const base64 = blob => new Promise((ok, no) => { const r = new FileReader(); r.onload = () => ok(r.result.slice(r.result.indexOf(",") + 1)); r.onerror = no; r.readAsDataURL(blob); });
const PART = 6 * 1024 * 1024;     // Drive wants multiples of 256 KB
const WHY = { photo: "This photo can't be opened here. Take a new one with the camera button, or save it as JPEG.", type: "Pick a photo or a video.", size: "That video is too big. Keep it under a minute.", offline: "Saving isn't switched on yet.", key: "This private link has stopped working. Ask for a new one." };
async function send(step, file, caption, tell) {
  const video = file.type.startsWith("video/");
  if (!video && !file.type.startsWith("image/")) throw Error("type");
  if (video && file.size > 300 * 1024 * 1024) throw Error("size");
  if (!server) throw Error("offline");
  tell("Getting it ready...");
  const blob = video ? file : await small(file).catch(() => { throw Error("photo"); });
  const { upload } = await call("start", { step, mime: video ? file.type : "image/jpeg", size: blob.size, caption });
  let item;
  for (let from = 0; from < blob.size; from += PART) {
    tell(`Sending: ${Math.round(100 * from / blob.size)}%. Keep this page open.`);
    item = (await call("part", { upload, from, data: await base64(blob.slice(from, from + PART)) })).item;
  }
  if (!item) throw Error("busy");
  files.push({ ...item, local: URL.createObjectURL(blob) }); gallery();
}
function uploader(s, step) {
  const pick = H("input", { type: "file", accept: "image/*,video/*", multiple: true, className: "file", id: "file-" + step }), say = H("p", { className: "small" });
  say.setAttribute("role", "status");
  const words = H("input", { type: "text", maxLength: 200, placeholder: "Caption (optional, anyone can read it)" }); words.setAttribute("aria-label", "Say something about your picture");
  pick.onchange = async () => {
    const list = [...pick.files]; pick.disabled = true; let sent = 0;
    try { for (const f of list) { await send(step, f, words.value, t => say.textContent = (list.length > 1 ? `${sent + 1} of ${list.length}. ` : "") + t); sent++; } say.textContent = "Saved!"; words.value = ""; }
    catch (e) { say.textContent = (sent ? `${sent} saved. ` : "") + (WHY[e.message] || "It didn't go through. Check the internet and try again."); }
    pick.disabled = false; pick.value = "";
  };
  return H("div", { className: "upload" }, words, pick, H("label", { className: "button", htmlFor: pick.id, textContent: "Add a photo or video" }), say);
}
function result() {
  const a = H("textarea", { rows: 2, maxLength: 500 }), b = H("textarea", { rows: 3, maxLength: 1000 }), say = H("span"); say.setAttribute("role", "status");
  tab("Progress").then(rows => { const r = rows.find(r => r[0] === ID); if (r) { a.value ||= r[4] || ""; b.value ||= r[5] || ""; } }).catch(() => {});
  return H("div", { className: "result" }, H("label", {}, "What did you measure? ", a), H("label", {}, "What did you learn? ", b), H("p", { className: "small", textContent: "Everyone can read these two answers on the site." }),
    H("button", { type: "button", textContent: "Save my answers", onclick: async () => { say.textContent = " Saving..."; try { await call("result", { measured: a.value, learned: b.value }); say.textContent = " Saved!"; } catch (e) { say.textContent = " " + (WHY[e.message] || "It didn't save. Try again."); } } }), say);
}

/* ---------- start ---------- */
steps.forEach((s, i) => {
  $$("[data-point]", s).forEach((b, k) => b.onclick = () => point(i, b.getAttribute("aria-pressed") === "true" ? -1 : k, true));
  s.pictures = H("div", { className: "shots" });
  const o = $("[data-own]", s); o.append(s.pictures); if (own) { if (info.result.includes(ids[i])) o.append(result()); o.append(uploader(s, ids[i])); }
  s.doneButton = H("button", { type: "button", className: "go", onclick: () => { if (!done[ids[i]]) mark(i, true); const n = next(); show(i + 1 < ids.length ? i + 1 : n, true); } });
  s.undo = H("button", { type: "button", textContent: "Not done after all", onclick: () => mark(i, false) });
  const back = H("button", { type: "button", textContent: "Back", hidden: !i, onclick: () => show(i - 1, true) });
  o.after(H("div", { className: "moves" }, back, s.undo, s.doneButton));
});
$$(".trail a").forEach((a, i) => a.onclick = e => { e.preventDefault(); show(i, true); });
const got = read(`guide-${ID}-parts`, []);
$$("[data-got]").forEach(b => { const p = b.dataset.got, put = () => b.setAttribute("aria-pressed", got.includes(p)); put(); b.onclick = () => { got.includes(p) ? got.splice(got.indexOf(p), 1) : got.push(p); keep(`guide-${ID}-parts`, got); put(); }; });
$$("[data-copy]").forEach(b => b.onclick = async () => { const c = $("code", b.parentNode), say = $("span", b.parentNode); try { await navigator.clipboard.writeText(c.textContent); say.textContent = "Copied!"; } catch { getSelection().selectAllChildren(c); say.textContent = "Selected. Press Ctrl+C."; } });
box.classList.add("live");
if (window.checkBoard && info.wires) checker = checkBoard({ $, $$, H, ids, steps, own, info, read, keep, svg, call, tab, show, done: () => done });
const asked = location.hash ? ids.indexOf(location.hash.slice(1)) : -1;
show(asked >= 0 ? asked : next()); trail(); if (checker) checker.start(); connect();
addEventListener("online", flush);
addEventListener("hashchange", () => { const n = ids.indexOf(location.hash.slice(1)); if (n >= 0 && n !== at) show(n, true); });
})();
