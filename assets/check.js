// "Check my board": compares what a photo shows with the plan, turns the wrong steps red and shows how to fix each one.
// Claude only says which hole each wire end is in (backend/Code.gs, look). Deciding what is a mistake happens here, by plain rules.
(() => {
const LINES = { red_line_by_row_a: "+", blue_line_by_row_a: "-", red_line_by_row_j: "^+", blue_line_by_row_j: "^-" };
// A place is written like the guide does: a27, +, ^+, uno.5, motor. "" means it could not be seen.
function place(e) {
  const n = String(e.name || "").trim().replace(/^~/, "");
  if (LINES[e.place]) return LINES[e.place];
  if (e.place === "hole") return /^[a-j]([1-9]|[1-5]\d|6[0-3])$/i.test(n) ? n.toLowerCase() : "";
  if (e.place === "uno") return /^[\w.]{1,5}$/.test(n) ? "uno." + n.toUpperCase() : "";
  return e.place === "motor" || e.place === "loose" ? e.place : "";
}
// Holes that are joined inside the board count as the same: a to e in one column, f to j in one column, and any hole of a line.
// The two blue lines are joined through the power module. The two red lines are not.
function group(p, shift = 0) {
  if (/^[a-j]\d/.test(p)) return (p[0] < "f" ? "near" : "far") + (+p.slice(1) + shift);
  if (p.startsWith("uno.GND")) return "uno.GND";
  if (p.startsWith("motor")) return "motor";
  if (/^\^?-/.test(p)) return "-";
  return p.replace(/^(\^?\+)\d+$/, "$1");
}
function words(p) {
  if (/^[a-j]\d/.test(p)) return "hole " + p;
  if (p.startsWith("uno.GND")) return "GND on the UNO";
  if (p.startsWith("uno.")) return (/^\d+$/.test(p.slice(4)) ? "pin " : "") + p.slice(4) + " on the UNO";
  if (p.startsWith("motor")) return "the motor";
  if (p === "loose") return "not plugged in";
  return (p[0] === "^" ? "the far " : "the ") + (p.includes("+") ? "red line" : "blue line") + (p[0] === "^" ? "" : " nearest the UNO");
}
const cap = s => s[0].toUpperCase() + s.slice(1);

function judge(seen, wires, ids, done = {}) {
  const out = { steps: {}, unseen: [], extra: [], good: 0 };
  if (!seen || !seen.is_build) return { ...out, blurry: true };
  const chip = seen.chip || {}, shift = chip.there && chip.across_the_gap && chip.lowest_column ? chip.lowest_column - 27 : 0;
  const found = (seen.wires || []).slice(0, 12).map(w => ({ color: w.color, ends: [w.end_1, w.end_2].map(e => ({ at: place(e), sure: e.sure === true, photo: e.photo, x: e.x, y: e.y })) }));
  const fits = (w, i, e) => [i ? w.to : w.from, ...((w.also || {})[i ? "to" : "from"] || [])].some(p => group(p, shift) === group(e.at));
  const cost = (w, f, flip) => !f.ends[0].at && !f.ends[1].at ? 9 : [0, 1].reduce((t, i) => { const e = f.ends[flip ? 1 - i : i]; return t + (!e.at ? .3 : fits(w, i, e) ? 0 : e.at === "loose" ? .8 : 1); }, f.color === w.color ? 0 : .05);
  // Pair every planned wire with the wire in the photo that fits it best, looking at all wires together.
  const memo = {};
  const best = (n, used) => {
    if (n === wires.length) return [0, []];
    const k = n + ":" + used; if (memo[k]) return memo[k];
    let [c, l] = best(n + 1, used), top = [c + 1.5, [null, ...l]];
    found.forEach((f, j) => { if (used >> j & 1) return; for (const flip of [false, true]) { const x = cost(wires[n], f, flip); if (x > 1.45) continue; const [r, m] = best(n + 1, used | 1 << j); if (x + r < top[0] - 1e-9) top = [x + r, [{ j, flip }, ...m]]; } });
    return memo[k] = top;
  };
  const pairs = best(0, 0)[1];
  const step = (w, i) => w.from.startsWith("motor") && !i ? null : w.id + "-" + (i + 1);
  let reach = Math.max(-1, ...ids.map((s, n) => done[s] ? n : -1));     // how far the build has come
  wires.forEach((w, n) => { if (pairs[n]) [0, 1].forEach(i => { const e = found[pairs[n].j].ends[pairs[n].flip ? 1 - i : i]; if (step(w, i) && e.at && e.at !== "loose") reach = Math.max(reach, ids.indexOf(step(w, i))); }); });
  const see = seen.can_see || {}, visible = p => /^[a-e]\d|^[+-]/.test(p) ? see.rows_a_to_e : /^[f-j]\d|^\^/.test(p) ? see.rows_f_to_j : p.startsWith("uno") ? see.uno_pins : see.motor;
  wires.forEach((w, n) => {
    const f = pairs[n] && found[pairs[n].j];
    [0, 1].forEach(i => {
      const id = step(w, i), want = i ? w.to : w.from; if (!id) return;
      if (!f) {
        if (ids.indexOf(id) > reach) return;
        if (visible(w.from) && visible(w.to)) out.steps[id] = { level: "bad", now: "", want, missing: true }; else out.unseen.push(id);
        return;
      }
      const e = f.ends[pairs[n].flip ? 1 - i : i];
      if (!e.at) { if (ids.indexOf(id) <= reach) out.unseen.push(id); return; }
      if (fits(w, i, e)) { out.good++; return; }
      if (e.at === "loose" && !done[id] && ids.indexOf(id) >= reach) return;      // simply not there yet
      const owner = wires.find(o => o !== w && [o.from, o.to].some(p => /^[a-j]\d|^uno/.test(p) && group(p, shift) === group(e.at)));
      out.steps[id] = { level: e.sure ? "bad" : "look", now: e.at, want, photo: e.photo, x: e.x, y: e.y, owner: owner ? owner.name : "" };
    });
  });
  found.forEach((f, j) => { if (f.ends.some(e => e.at) && !pairs.some(p => p && p.j === j)) out.extra.push(f); });
  if (chip.wrong) out.steps.chip = { level: "bad", kind: "type", now: chip.wrong };
  else if (chip.there && !chip.across_the_gap) out.steps.chip = { level: chip.sure ? "bad" : "look", kind: "gap", photo: chip.photo, x: chip.x, y: chip.y };
  else if (shift) out.steps.chip = { level: "look", kind: "column", column: chip.lowest_column, photo: chip.photo, x: chip.x, y: chip.y };
  if (seen.power && /^(OFF|3\.3V)$/.test(seen.power.cap_by_row_a)) out.steps.power = { level: "bad", kind: "cap", now: seen.power.cap_by_row_a };
  return out;
}
// A check typed into the sheet by a Claude session, such as: 2026-12-22 18:05 | red j27 ^+ | blue a27 pin5 | cap 5V | unseen uno
// How to write one: .claude/skills/check-board/SKILL.md
function parse(text) {
  const [at, ...parts] = String(text || "").split("|").map(s => s.trim()); if (!/^\d{4}-\d\d-\d\d \d\d:\d\d/.test(at) || !parts.length) return null;
  const NAMES = { "+": "red_line_by_row_a", "-": "blue_line_by_row_a", "^+": "red_line_by_row_j", "^-": "blue_line_by_row_j" }, spots = { photo: 0, x: 0, y: 0 };
  const seen = { is_build: true, can_see: { rows_a_to_e: true, rows_f_to_j: true, uno_pins: true, motor: true }, chip: { there: false }, power: {}, wires: [] };
  const end = t => { const sure = !t.endsWith("?"), n = sure ? t : t.slice(0, -1), pin = n.match(/^(?:pin(\d+)|(GND|AREF|VIN|5V|3\.3V|A[0-5]))$/);
    return { ...spots, sure, name: pin ? pin[1] || pin[2] : n, place: NAMES[n] || (pin ? "uno" : /^(motor|loose|hidden)$/.test(n) ? n : "hole") }; };
  for (const p of parts) {
    const w = p.split(/\s+/);
    if (w[0] === "unclear") seen.is_build = false;
    else if (w[0] === "wrongchip") seen.chip = { ...spots, there: true, across_the_gap: true, sure: true, lowest_column: 27, wrong: w[1] || "something else" };
    else if (w[0] === "chip") seen.chip = { ...spots, there: true, across_the_gap: true, sure: true, lowest_column: +w[1] || 0 };
    else if (w[0] === "cap") seen.power.cap_by_row_a = w[1];
    else if (w[0] === "unseen") w.slice(1).forEach(k => { const n = { near: "rows_a_to_e", far: "rows_f_to_j", uno: "uno_pins", motor: "motor" }[k]; if (n) seen.can_see[n] = false; });
    else if (w.length === 3) seen.wires.push({ color: w[0], end_1: end(w[1]), end_2: end(w[2]) });
    else return null;      // a typing mistake must not look like a wiring mistake
  }
  return { at, seen };
}
if (typeof module !== "undefined") { module.exports = { judge, words, group, parse }; return; }

/* ---------- on the page ---------- */
window.checkBoard = g => {      // g: what guide.js shares
  const { $, $$, H, ids, steps, own, info, read, keep } = g, SAVE = `guide-${info.id}-check`, ns = "http://www.w3.org/2000/svg";
  const wires = info.wires, byStep = id => wires.find(w => id === w.id + "-1" || id === w.id + "-2");
  let result = read(SAVE, null);
  const marks = () => ids.filter(i => result && result.steps[i]);

  // Where a place is in the drawing. A line has many holes, so it uses the one closest to where the wire should be.
  function spot(p, near) {
    if (/^[a-j]\d/.test(p)) return [40 + 20 * p.slice(1), info.rows[p[0]]];
    if (p.startsWith("uno.")) return info.uno[p.startsWith("uno.GND") ? "GND.1" : p.slice(4)] || null;
    const line = p.match(/^(\^?[+-])(\d*)$/); if (!line) return null;
    let n = +line[2] || Math.max(2, Math.min(35, Math.round(((near || [480])[0] - 40) / 20))); if (n % 6 === 0) n++;
    return [40 + 20 * n, info.rails[line[1]]];
  }
  const S = (tag, a = {}, t) => { const e = document.createElementNS(ns, tag); for (const k in a) e.setAttribute(k, a[k]); if (t != null) e.textContent = t; return e; };
  function drawing(id, m) {
    const n = ids.indexOf(id), good = spot(m.want), bad = m.now ? spot(m.now, good) : null, svg = g.svg.cloneNode(true);
    svg.querySelectorAll(".badge,.target,.point").forEach(e => e.remove());
    svg.querySelectorAll(".piece").forEach(e => { if (+e.dataset.from >= n || +e.dataset.until <= n || "swap" in e.dataset) e.remove(); else { e.style.display = ""; e.classList.remove("fresh"); } });
    const pts = bad ? [good, bad] : [good], xs = pts.map(p => p[0]), ys = pts.map(p => p[1]), mid = a => (Math.min(...a) + Math.max(...a)) / 2;
    const w = Math.max(340, Math.max(...xs) - Math.min(...xs) + 260), h = Math.max(240, Math.max(...ys) - Math.min(...ys) + 190), cx = mid(xs), cy = mid(ys);
    svg.setAttribute("viewBox", [cx - w / 2, cy - h / 2, w, h].map(Math.round).join(" "));
    svg.setAttribute("aria-label", (bad ? `Wrong: ${words(m.now)}. ` : "") + `Right: ${words(m.want)}.`);
    const short = p => words(p).replace(/^hole /, "").replace(/ on the UNO$/, "").replace(/^the (far )?(red|blue) line.*/, "$1$2 line");
    const tag = ([x, y], up, side, color, sign, label) => {
      const tw = 34 + 11.5 * (label.length + 2), tx = Math.max(cx - w / 2 + tw / 2 + 6, Math.min(cx + w / 2 - tw / 2 - 6, x + side * (tw / 2 + 6))), ty = y + (up ? -66 : 66);
      const e = S("g");
      e.append(S("line", { x1: x, y1: y + (up ? -12 : 12), x2: tx, y2: ty, stroke: "#fff", "stroke-width": 9 }), S("line", { x1: x, y1: y + (up ? -12 : 12), x2: tx, y2: ty, stroke: color, "stroke-width": 4.5 }),
        S("circle", { cx: x, cy: y, r: 9.5, fill: "none", stroke: "#fff", "stroke-width": 7 }), S("circle", { cx: x, cy: y, r: 9.5, fill: sign === "✗" ? "none" : "rgba(28,143,77,.35)", stroke: color, "stroke-width": 4 }));
      if (sign === "✗") e.append(S("path", { d: `M${x - 6} ${y - 6}l12 12m0-12l-12 12`, stroke: color, "stroke-width": 4 }));
      e.append(S("rect", { x: tx - tw / 2, y: ty - 18, width: tw, height: 36, rx: 9, fill: color, stroke: "#fff", "stroke-width": 2.5 }),
        S("text", { x: tx, y: ty + 7, "text-anchor": "middle", "font-size": 20, "font-weight": 700, fill: "#fff" }, `${sign} ${label}`));
      return e;
    };
    if (bad && Math.hypot(good[0] - bad[0], good[1] - bad[1]) > 70) {
      const [bx, by] = bad, [gx, gy] = good, a = Math.atan2(gy - by, gx - bx), ex = gx - 20 * Math.cos(a), ey = gy - 20 * Math.sin(a);
      for (const [c, t] of [["#fff", 12], ["#1c8f4d", 6]]) svg.append(S("path", { d: `M${bx + 16 * Math.cos(a)} ${by + 16 * Math.sin(a)}L${ex - 10 * Math.cos(a)} ${ey - 10 * Math.sin(a)}`, stroke: c, "stroke-width": t, "stroke-dasharray": "14 8" }));
      svg.append(S("path", { d: "M0 0l-20-11v22z", fill: "#1c8f4d", stroke: "#fff", "stroke-width": 1.5, transform: `translate(${ex} ${ey}) rotate(${a * 180 / Math.PI})` }));
    }
    const side = bad && bad[0] < good[0] ? -1 : 1, above = !bad || Math.abs(bad[1] - good[1]) < 40 || bad[1] < good[1];
    if (bad) svg.append(tag(bad, above, side, "#c4231a", "✗", short(m.now)));
    svg.append(tag(good, !above, -side, "#1c7a42", "✓", short(m.want)));
    return svg;
  }

  function lesson(id, m) {
    const w = byStep(id), look = m.level === "look", box = H("section", { className: "mistake" + (look ? " look" : "") }), pics = H("div", { className: "pair" }), todo = H("ol");
    const li = t => todo.append(H("li", { textContent: t }));
    let head = look ? "Look closely at this one" : "Mistake here", say = "", why = "";
    li("Press the module's button so its light goes off. Unplug the adapter and the USB cable.");
    if (w) {
      const find = $$(".do li", steps[ids.indexOf(id)])[1], name = w.name, want = words(m.want), first = id.endsWith("-1");
      if (m.missing) { say = `The ${name} is missing.`; if (find) li(find.textContent); li(first ? `Take the ${name}. Push one end into ${want}.` : `Push its other end into ${want}.`); }
      else {
        say = `${look ? "I think the" : "The"} ${name} is ${m.now === "loose" ? "loose at one end" : "in " + words(m.now)}. It belongs in ${want}.`;
        if (m.now === "^+") why = "The far red line gets its power from the other cap, so it can be too weak for the chip.";
        else if (m.owner) why = `${cap(words(m.now))} is for the ${m.owner}.`;
        if (m.now !== "loose") li(`Find the ${name} in ${words(m.now)}. Pull out only that end. Leave its other end where it is.`);
        if (find) li(find.textContent);
        li(`Push it into ${want}.`);
      }
      pics.append(H("figure", {}, drawing(id, m), H("figcaption", { textContent: m.missing || m.now === "loose" ? "Put it at the green ✓." : "Move it from the red ✗ to the green ✓." })));
    } else if (m.kind === "type") {
      say = `This is the wrong chip. It says ${m.now}. The fan needs the one that says L293D.`;
      why = "The two chips look the same and both have 16 legs, but only the L293D is strong enough to run a motor.";
      li("Lift the wrong chip out evenly, a little at each end."); li("Find the chip with L293D printed on it. Tilt it under a light to read the tiny letters.");
      li("Push it into the same place: across the gap, in columns 27 to 34, with the notch toward the power module."); li("Leave all the wires where they are.");
    } else if (m.kind === "gap") { say = "The chip isn't sitting across the middle gap."; li("Lift the chip out evenly. Put it back with 8 legs on each side of the gap, in columns 27 to 34."); }
    else if (m.kind === "column") { say = `The chip looks like it starts at number ${m.column}. This page starts at 27.`; li("Count again from the printed 25. If the chip starts at 27, press the button below. If not, move it so the end nearest the power module is at 27."); }
    else if (m.kind === "cap") { say = `The cap nearest the UNO is on ${m.now}. It must be on 5V.`; li("Pull that little cap straight up. Push it back down on the two pins marked 5V. They are the two nearest the UNO."); }
    if (m.crop) pics.prepend(H("figure", {}, H("img", { src: m.crop, alt: `Your photo, with a ring around the place: ${say}` }), H("figcaption", { textContent: "Your photo. The mistake is in the ring." })));
    const fixed = H("button", { type: "button", className: "go", textContent: look ? "I checked it" : "I fixed it", onclick: () => {
      delete result.steps[id]; save(); const n = marks()[0];
      if (n) g.show(ids.indexOf(n), true); else panel.scrollIntoView({ block: "center" });
    } });
    box.append(H("h3", { textContent: head }), H("p", { className: "what", textContent: say }), ...(why ? [H("p", { textContent: why })] : []), pics, H("h3", { textContent: look ? "Check it" : "Fix it" }), todo, fixed);
    return box;
  }

  const panel = H("section", { className: "checker" }), list = H("div"), status = H("p", { className: "small" }); status.setAttribute("role", "status");
  function save() { keep(SAVE, result); paint(); }
  function paint() {
    $$(".trail a").forEach((a, i) => {
      const m = result && result.steps[ids[i]]; a.classList.toggle("bad", !!m && m.level === "bad"); a.classList.toggle("look", !!m && m.level === "look");
      a.textContent = m ? m.level === "bad" ? "!" : "?" : g.done()[ids[i]] ? "✓" : i + 1;
      a.setAttribute("aria-label", a.title + (m ? m.level === "bad" ? ": mistake here" : ": look closely" : ""));
    });
    steps.forEach((s, i) => { $$(".mistake", s).forEach(e => e.remove()); const m = result && result.steps[ids[i]]; if (m) $("h2", s).after(lesson(ids[i], m)); });
    list.replaceChildren(); if (!result) return;
    const title = i => $(".hl", steps[ids.indexOf(i)]).textContent, bad = marks().filter(i => result.steps[i].level === "bad"), look = marks().filter(i => result.steps[i].level === "look");
    const links = l => H("ul", {}, ...l.map(i => H("li", {}, H("a", { href: "#" + i, textContent: `Step ${ids.indexOf(i) + 1}. ${title(i)}`, onclick: e => { e.preventDefault(); g.show(ids.indexOf(i), true); } }))));
    if (result.blurry) { list.append(H("p", { className: "what", textContent: "I couldn't read the board in that photo. Move closer, use more light and hold the camera straight above." })); return; }
    if (bad.length) list.append(H("p", { className: "what", textContent: bad.length === 1 ? "1 mistake found. Tap it to fix it." : `${bad.length} mistakes found. Fix them one at a time.` }), links(bad));
    if (look.length) list.append(H("p", { textContent: "Not sure about these. Look closely:" }), links(look));
    if (!bad.length && !look.length) list.append(H("p", { className: "what fine", textContent: result.had ? "All fixed! Take a new photo to make sure." : result.good ? `No mistakes in the ${result.good} wire ends I could see.` : "I couldn't see any finished wires yet." }));
    result.extra.forEach(f => list.append(H("p", { textContent: `There is one more ${f.color} wire that isn't in the plan: ${f.ends.map(e => e.at ? words(e.at) : "an end I can't see").join(" to ")}. Follow it with your finger. Does it belong?` })));
    if (result.unseen.length) list.append(H("p", { textContent: "I couldn't see these, so check them yourself or add a photo from another side:" }), links(result.unseen));
    list.append(H("p", { className: "small", textContent: "The photo check can miss things or be wrong. If your board looks like the picture, trust your eyes." }));
  }
  function use(seen, photos = []) {
    result = judge(seen, wires, ids, g.done()); result.had = Object.keys(result.steps).length > 0;
    Object.values(result.steps).forEach(m => {
      const c = photos[m.photo - 1]; if (!c || !(m.x > 0 && m.y > 0 && m.x < c.width && m.y < c.height)) return;
      const w = Math.min(c.width, c.height) * .55, h = w * .75, x = Math.max(0, Math.min(c.width - w, m.x - w / 2)), y = Math.max(0, Math.min(c.height - h, m.y - h / 2)), o = H("canvas", { width: 640, height: 480 }), d = o.getContext("2d"), k = 640 / w;
      d.drawImage(c, x, y, w, h, 0, 0, 640, 480);
      for (const [s, t] of [["#fff", 16], [m.level === "bad" ? "#d92b21" : "#e8a200", 9]]) { d.strokeStyle = s; d.lineWidth = t; d.beginPath(); d.arc((m.x - x) * k, (m.y - y) * k, 48, 0, 7); d.stroke(); }
      m.crop = o.toDataURL("image/jpeg", .8);
    });
    save(); const n = marks()[0]; if (n) g.show(ids.indexOf(n), true);
  }

  // Claude reads a photo at up to 2576 pixels a side and 4784 tiles of 28 pixels. Sent at a size that fits, its pixel positions match ours.
  async function shrink(file) {
    const b = await createImageBitmap(file); let k = Math.min(1, 2000 / Math.max(b.width, b.height));
    while (Math.ceil(b.width * k / 28) * Math.ceil(b.height * k / 28) > 4784) k *= .97;
    const c = H("canvas", { width: Math.round(b.width * k), height: Math.round(b.height * k) }); c.getContext("2d").drawImage(b, 0, 0, c.width, c.height); return c;
  }
  const SORRY = { nokey: "The photo check isn't switched on yet. Ask a parent to finish the setup.", enough: "That's enough photo checks for today. Try again tomorrow, or compare with the pictures.", offline: "Saving isn't switched on yet, and the photo check needs it.", key: "This private link has stopped working. Ask for a new one.", photo: "This photo can't be opened here. Take a new one with the camera button.", claude: "The photo check didn't answer. Try again in a minute.", action: "The sheet has the old script. Ask a parent to paste in the new one." };
  if (own) {
    const pick = H("input", { type: "file", accept: "image/*", multiple: true, className: "file", id: "check-photo" });
    pick.onchange = async () => {
      const files = [...pick.files].slice(0, 3); if (!files.length) return; pick.disabled = true; status.textContent = "Looking at your board. This can take a minute...";
      try {
        const photos = await Promise.all(files.map(f => shrink(f).catch(() => { throw Error("photo"); })));
        const o = await g.call("look", { photos: photos.map(c => c.toDataURL("image/jpeg", .88).split(",")[1]) });
        status.textContent = ""; use(o.seen, photos);
      } catch (e) { status.textContent = SORRY[e.message] || "It didn't go through. Try again with one photo."; }
      pick.disabled = false; pick.value = "";
    };
    panel.append(H("h2", { textContent: "Is my board right?" }), H("p", { textContent: "Switch the power off. Take one photo from straight above, and one from the far side. Get only the board in the picture, no faces. You can pick up to 3 photos." }),
      pick, H("label", { className: "button", htmlFor: pick.id, textContent: "Check my board" }), status, list, H("p", { className: "small", textContent: "The photos are sent to Claude, an AI, to be read. They aren't added to your steps." }));
  } else panel.append(H("h2", { textContent: "Board check" }), list);
  const link = location.hash.match(/^#look=([\w-]{10,20000})$/);       // a check someone else made, sent as a link
  let given = null; if (link) { try { given = JSON.parse(decodeURIComponent(escape(atob(link[1].replace(/-/g, "+").replace(/_/g, "/"))))); } catch {} }
  // Live: this page was opened with #live, so it follows the checks a Claude session writes in the sheet.
  if (location.hash === "#live") keep("guide-live", true);
  const live = read("guide-live", false), LAST = SAVE + "-at", news = H("p", { className: "small" }); news.setAttribute("role", "status");
  async function look() {
    if (document.hidden) return;
    try {
      const r = (await g.tab("Settings")).find(r => r[0] === "Board check"), c = parse(r && r[1]);
      if (c && c.at !== read(LAST, "")) { use(c.seen); keep(LAST, c.at); }
      news.textContent = c ? `Live. Last photo checked: ${c.at}. A new check shows here by itself.` : "Live. Waiting for the first photo check.";
    } catch { news.textContent = "Can't reach the sheet right now. Trying again soon."; }
  }
  if (live) { panel.append(news); setInterval(look, 15000); document.addEventListener("visibilitychange", look); }
  if (own || given || result || live) $(".trail").after(panel);
  return { paint, start: () => { if (given) try { use(given); } catch { result = null; } paint(); if (live) look(); } };
};
})();
