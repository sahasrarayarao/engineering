// Makes the wiring pictures touchable: trace a wire, wire the circuit yourself, or try a simulation of it.
(() => {
const NS = "http://www.w3.org/2000/svg", RED = "#ff4b3e";
const S = (tag, props, into) => { const e = document.createElementNS(NS, tag); for (const k in props) e.setAttribute(k, props[k]); if (into) into.append(e); return e; };
const H = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const still = matchMedia("(prefers-reduced-motion: reduce)");

document.querySelectorAll("[data-bench]").forEach(box => {
  const info = JSON.parse(box.querySelector("script").textContent), id = box.dataset.bench;
  const view = box.querySelector(".view"), svg = view.querySelector("svg");
  const tabs = H("div", { className: "tabs" }), say = H("p", { className: "say" }), panel = H("div", { className: "panel" });
  say.setAttribute("role", "status"); tabs.setAttribute("role", "group"); tabs.setAttribute("aria-label", "Ways to use this picture");
  box.prepend(tabs); view.after(say, panel);
  const part = n => svg.querySelector(`[data-part="${n}"]`), art = n => part(n).querySelector(".art");
  const wires = [...svg.querySelectorAll(".w")], pins = [...svg.querySelectorAll(".pin")];
  const owner = n => n.slice(0, n.indexOf("."));
  // Every hole in a rail is the same point, and so is every GND pin.
  const same = n => /^(plus|ground)\./.test(n) ? owner(n) : /^uno\.GND/.test(n) ? "uno.GND" : n;
  const pair = (a, b) => [same(a), same(b)].sort().join();
  let stop;

  /* Look around */
  const light = (list, parts) => {
    svg.classList.add("dim");
    wires.forEach(w => w.classList.toggle("on", list.includes(w)));
    svg.querySelectorAll(".part").forEach(p => p.classList.toggle("on", parts.includes(p.dataset.part)));
  };
  const clear = () => { svg.classList.remove("dim"); svg.querySelectorAll(".on").forEach(e => e.classList.remove("on")); };
  function tell(text, href, label) { say.replaceChildren(text); if (href) say.append(" ", H("a", { href, textContent: label })); }
  function showWire(i) { const w = wires[i]; light([w], [owner(w.dataset.a), owner(w.dataset.b)]); tell(`Wire ${i + 1} of ${wires.length}: ${info.wires[i]}.`); }
  function showPart(n) {
    light(wires.filter(w => owner(w.dataset.a) === n || owner(w.dataset.b) === n), [n]);
    const p = info.parts[n]; tell(`${p.title}. ${p.about}`, p.page && `../components/${p.page}.html`, "Read all about it");
  }
  function look() {
    const start = "Tap any part or wire to see what it does.";
    let at = -1; const go = d => { at = at < 0 ? (d > 0 ? 0 : wires.length - 1) : (at + d + wires.length) % wires.length; showWire(at); };
    tell(start);
    panel.append(H("button", { textContent: "Previous wire", onclick: () => go(-1) }), H("button", { textContent: "Next wire", onclick: () => go(1) }),
      H("button", { textContent: "Show everything", onclick: () => { clear(); at = -1; tell(start); } }));
    svg.onclick = e => { const w = e.target.closest(".w"), p = e.target.closest(".part"); if (w) showWire(at = wires.indexOf(w)); else if (p) showPart(p.dataset.part); else clear(); };
  }

  /* Wire it yourself */
  function build() {
    const left = new Set(wires.map((_, i) => i)); let from = null, rubber = null, moved = false;
    wires.forEach(w => w.classList.add("off"));
    const count = () => `${wires.length - left.size} of ${wires.length} wires are in.`;
    const spots = new Map(pins.map(p => [p, [+p.getAttribute("cx"), +p.getAttribute("cy")]]));
    const label = p => info.pins[p.dataset.pin], big = t => t[0].toUpperCase() + t.slice(1);
    const pick = p => { pins.forEach(q => q.classList.toggle("picked", q === p)); from = p; };
    const point = e => { const q = new DOMPoint(e.clientX, e.clientY).matrixTransform(svg.getScreenCTM().inverse()); return [q.x, q.y]; };
    const near = (at, skip) => { let best = null, d = 30; for (const [p, c] of spots) { const k = Math.hypot(c[0] - at[0], c[1] - at[1]); if (p !== skip && k < d) { d = k; best = p; } } return best; };
    function place(i) {
      left.delete(i); wires[i].classList.remove("off");
      if (!still.matches) wires[i].animate([{ opacity: 0 }, { opacity: 1 }], 250);
      pick(null); pins.forEach(p => p.classList.remove("hint"));
      tell(left.size ? `Right: ${info.wires[i]}. ${count()}` : "Every wire is in. On the real one, check it once more before you plug in the USB cable.");
    }
    function join(a, b) {
      const key = pair(a.dataset.pin, b.dataset.pin), match = i => pair(wires[i].dataset.a, wires[i].dataset.b) === key;
      const i = [...left].find(match);
      if (i != null) return place(i);
      tell(wires.some((_, k) => match(k)) ? "That wire is already in." : `Not that pair: ${label(a)} doesn't go to ${label(b)}. Try another pin, or ask for a hint.`);
      pick(null);
    }
    function touch(p) {
      if (!from) { pick(p); tell(`${big(label(p))}. Where does it go?`); }
      else if (from === p) { pick(null); tell(count()); }
      else join(from, p);
    }
    tell("Drag from one pin to another, or tap one and then the other. " + count());
    svg.classList.add("building");
    pins.forEach(p => { p.setAttribute("tabindex", 0); p.setAttribute("role", "button"); p.setAttribute("aria-label", label(p)); });
    svg.onkeydown = e => { const p = e.target.closest(".pin"); if (p && (e.key === "Enter" || e.key === " ")) { e.preventDefault(); touch(p); } };
    svg.onpointerdown = e => {
      const p = near(point(e)); if (!p) return;
      e.preventDefault(); const first = !from; touch(p);
      if (first) { moved = false; svg.setPointerCapture(e.pointerId); rubber = S("path", { class: "rubber", d: "" }, svg); rubber.from = spots.get(p); }
    };
    svg.onpointermove = e => {
      if (!rubber) return; const [x, y] = point(e), c = rubber.from;
      if (Math.hypot(x - c[0], y - c[1]) > 14) moved = true;
      const goal = near([x, y], from); pins.forEach(q => q.classList.toggle("near", q === goal));
      rubber.setAttribute("d", `M${c}Q${(c[0] + x) / 2} ${Math.max(c[1], y) + 40} ${x} ${y}`);
    };
    svg.onpointerup = svg.onpointercancel = e => {
      if (!rubber) return; rubber.remove(); rubber = null; pins.forEach(q => q.classList.remove("near"));
      if (moved && e.type === "pointerup") { const p = near(point(e), from); if (p) join(from, p); else { pick(null); tell("The wire fell out. Drop it right on a pin."); } }
    };
    panel.append(
      H("button", { textContent: "Give me a hint", onclick: () => {
        if (!left.size) return; const i = [...left][0], w = wires[i]; pick(null);
        pins.forEach(p => p.classList.toggle("hint", p.dataset.pin === w.dataset.a || p.dataset.pin === w.dataset.b)); tell(`Join the two ringed pins: ${info.wires[i]}.`); } }),
      H("button", { textContent: "Start again", onclick: () => open("build") }));
    return () => {
      wires.forEach(w => w.classList.remove("off")); svg.classList.remove("building"); if (rubber) rubber.remove();
      pins.forEach(p => { p.classList.remove("picked", "hint", "near"); ["tabindex", "role", "aria-label"].forEach(a => p.removeAttribute(a)); });
    };
  }

  /* Try it */
  const sim = window.SIMS && window.SIMS[id];
  function attempt() {
    const added = [], timers = [], undo = [], glows = {}, bubbles = {};
    let sound, boardLed, lines;
    const on = (e, type, fn) => { e.addEventListener(type, fn); undo.push(() => e.removeEventListener(type, fn)); };
    const api = {
      panel, part, art, H, still, RED,
      add: (n, tag, props) => { const e = S(tag, props, art(n)); added.push(e); return e; },
      say: t => say.textContent = t,
      restore: fn => undo.push(fn),
      slider(label, min, max, value, fn, show = v => v) {
        const out = H("output"), i = H("input", { type: "range", min, max, value }), go = () => { out.textContent = show(+i.value); fn(+i.value); };
        i.oninput = go; panel.append(H("label", {}, H("span", { textContent: label }), i, out)); go();
      },
      field(label, props) { const i = H("input", props); panel.append(H("label", {}, H("span", { textContent: label }), i)); return i; },
      button(label, fn) { const b = H("button", { textContent: label }); b.onclick = () => fn(b); panel.append(b); return b; },
      pick(label, options, fn) {
        const g = H("div", { className: "choices" }, H("span", { textContent: label }));
        const set = k => { g.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === k)); fn(options[k][1]); };
        options.forEach((o, k) => g.append(H("button", { textContent: o[0], onclick: () => set(k) }))); panel.append(g); set(0);
      },
      hold(n, label, down, up) { // the part itself and a matching button both work
        const b = H("button", { textContent: label }); let held = false;
        const press = e => { if (e.button) return; e.preventDefault(); if (!held) { held = true; down(); } }, free = () => { if (held) { held = false; up(); } };
        on(b, "pointerdown", press); on(part(n), "pointerdown", press); on(window, "pointerup", free); on(window, "pointercancel", free);
        b.onkeydown = e => { if ((e.key === " " || e.key === "Enter") && !e.repeat) press(e); }; b.onkeyup = b.onblur = free;
        panel.append(b); api.touchable(n);
      },
      tap(n, fn) { on(part(n), "click", fn); api.touchable(n); },
      drag(n, fn) {
        const p = part(n); let held = false;
        const go = e => { const r = p.getBoundingClientRect(); fn((e.clientX - r.left) / r.width * 2 - 1, (e.clientY - r.top) / r.height * 2 - 1); };
        const free = () => { if (held) { held = false; fn(0, 0, true); } };
        p.style.touchAction = "none"; undo.push(() => p.style.touchAction = "");
        on(p, "pointerdown", e => { held = true; e.preventDefault(); p.setPointerCapture(e.pointerId); go(e); }); on(p, "pointermove", e => held && go(e));
        on(p, "pointerup", free); on(p, "pointercancel", free); api.touchable(n);
      },
      touchable(n) { part(n).classList.add("touch"); undo.push(() => part(n).classList.remove("touch")); },
      glow(n, color = RED, level = 1) { // light from an LED: 0 is off, 1 is full
        const rgb = part(n).dataset.kind === "rgb";
        const g = glows[n] ||= api.add(n, "circle", { cx: rgb ? 33 : 30, cy: rgb ? 30 : 24, "pointer-events": "none", style: "filter:blur(5px)" });
        g.setAttribute("fill", color); g.setAttribute("r", 12 + 22 * level); g.setAttribute("opacity", level ? .25 + .65 * level : 0);
      },
      boardLight(lit) { boardLed ||= api.add("uno", "circle", { cx: 182, cy: 66, r: 11, fill: "#ffb300", "pointer-events": "none" }); boardLed.setAttribute("opacity", lit ? .95 : 0); },
      turn(n, cls, deg) { const e = part(n).querySelector("." + cls); e.style.transform = `rotate(${deg}deg)`; if (!e.undo) { e.undo = true; undo.push(() => { e.style.transform = ""; e.undo = false; }); } },
      tilt(n, deg) { const a = art(n); a.style.cssText = `transform-box:fill-box;transform-origin:center;transform:rotate(${deg}deg)`; undo.push(() => a.style.cssText = ""); },
      screen(one, two = "", contrast = 1) {
        if (!lines) {
          api.add("screen", "rect", { x: 70, y: 69, width: 322, height: 72, fill: "#6cb201" });
          lines = [93, 127].map(y => api.add("screen", "text", { x: 78, y, "font-size": 30, "font-family": "Consolas,Menlo,monospace", fill: "#10240a", style: "white-space:pre" }));
        }
        [one, two].forEach((t, i) => { lines[i].textContent = t.slice(0, 16); lines[i].setAttribute("opacity", contrast); });
      },
      bubble(n, t) {
        const b = bubbles[n] ||= (() => { const box = part(n).getBBox(), g = S("g", { "pointer-events": "none" }, svg); added.push(g);
          return { box, r: S("rect", { rx: 8, fill: "#fff", stroke: "#15264b", "stroke-width": 3, height: 40 }, g), t: S("text", { "font-size": 22, "text-anchor": "middle", fill: "#15264b", "font-weight": 700 }, g) }; })();
        const w = t.length * 12.5 + 24, x = b.box.x + b.box.width / 2, y = b.box.y + b.box.height / 2 - 20;
        b.t.textContent = t; b.t.setAttribute("x", x); b.t.setAttribute("y", y + 28); b.r.setAttribute("x", x - w / 2); b.r.setAttribute("y", y); b.r.setAttribute("width", w);
      },
      seven(n, lit) { const p = part(n).querySelectorAll("polygon"); lit.forEach((v, i) => p[i].setAttribute("fill", v ? "red" : "#444")); },
      tone(hz, ms) {
        sound ||= new AudioContext(); const o = sound.createOscillator(), g = sound.createGain();
        o.type = "square"; o.frequency.value = hz; g.gain.value = .04; o.connect(g).connect(sound.destination); o.start();
        if (ms) o.stop(sound.currentTime + ms / 1000); return () => o.stop();
      },
      every: (ms, fn) => timers.push(setInterval(fn, ms)),
      frame(fn) { let last = performance.now(), live = true; const go = t => { if (!live) return; fn(Math.max(0, Math.min(.1, (t - last) / 1000))); last = t; requestAnimationFrame(go); }; requestAnimationFrame(go); undo.push(() => live = false); }
    };
    sim(api);
    panel.append(H("p", { className: "small", textContent: "This is a simulation with perfect parts. Real ones differ a little, and finding out by how much is your job." }));
    return () => { timers.forEach(clearInterval); undo.forEach(f => f()); added.forEach(e => e.remove()); if (sound) sound.close(); };
  }

  function open(next) {
    if (stop) stop();
    clear(); panel.replaceChildren(); say.textContent = "";
    ["onclick", "onpointerdown", "onpointermove", "onpointerup", "onpointercancel", "onkeydown"].forEach(k => svg[k] = null);
    tabs.querySelectorAll("[data-mode]").forEach(b => b.setAttribute("aria-pressed", b.dataset.mode === next));
    stop = { look, build, try: attempt }[next]();
  }
  for (const [m, label] of [["look", "Look around"], ["build", "Wire it yourself"], ["try", "Try it"]])
    if (m !== "try" || sim) { const b = H("button", { textContent: label, onclick: () => open(m) }); b.dataset.mode = m; tabs.append(b); }
  const zoom = H("button", { textContent: "Zoom in", className: "zoom", onclick: () => { zoom.textContent = view.classList.toggle("big") ? "Zoom out" : "Zoom in"; } });
  tabs.append(zoom);
  box.querySelectorAll("[data-wire]").forEach(b => b.onclick = () => { open("look"); showWire(+b.dataset.wire); tabs.scrollIntoView({ block: "nearest" }); });
  open(location.hash === "#try" && sim ? "try" : "look");
  if (location.hash === "#try") box.scrollIntoView();
});
})();
