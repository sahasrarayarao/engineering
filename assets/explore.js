// Hands-on models on the component pages, tappable pins, and the search on the component list.
(() => {
const NS = "http://www.w3.org/2000/svg", INK = "#15264b", BLUE = "#1f5fa8", RED = "#d92b21", YELLOW = "#ffc928", GREY = "#b9c4d6";
const H = (tag, props = {}, ...kids) => { const e = Object.assign(document.createElement(tag), props); e.append(...kids); return e; };
const still = matchMedia("(prefers-reduced-motion: reduce)");
const ohms = r => r >= 1e6 ? +(r / 1e6).toPrecision(3) + " MΩ" : r >= 1000 ? +(r / 1000).toPrecision(3) + " kΩ" : +r.toPrecision(3) + " Ω";

/* Tools that each model gets */
function kit(box) {
  const say = H("p", { className: "say" }), panel = H("div", { className: "panel" }); say.setAttribute("role", "status");
  const view = H("div", { className: "view" }); box.append(view, say, panel);
  return {
    say: t => say.textContent = t, panel,
    draw(w, h, label) {
      const svg = document.createElementNS(NS, "svg"); svg.setAttribute("viewBox", `0 0 ${w} ${h}`); svg.setAttribute("role", "group"); svg.setAttribute("aria-label", label); svg.style.maxWidth = w * 1.15 + "px"; view.append(svg);
      const add = (tag, props, text) => { const e = document.createElementNS(NS, tag); for (const k in props) e.setAttribute(k, props[k]); if (text != null) e.textContent = text; svg.append(e); return e; };
      return {
        svg, add,
        line: (d, color = INK, width = 4) => add("path", { d, fill: "none", stroke: color, "stroke-width": width, "stroke-linecap": "round", "stroke-linejoin": "round" }),
        box: (x, y, w, h, fill = "#fff", more = {}) => add("rect", { x, y, width: w, height: h, rx: 5, fill, stroke: INK, "stroke-width": 2, ...more }),
        dot: (cx, cy, r, fill = "#fff", more = {}) => add("circle", { cx, cy, r, fill, stroke: INK, "stroke-width": 2, ...more }),
        text: (x, y, t, size = 16, fill = INK, anchor = "middle") => add("text", { x, y, "font-size": size, fill, "text-anchor": anchor, "font-weight": 700 }, t),
        tap(e, label, fn) { e.classList.add("hit"); e.setAttribute("tabindex", 0); e.setAttribute("role", "button"); e.setAttribute("aria-label", label); e.onclick = fn; e.onkeydown = k => { if (k.key === "Enter" || k.key === " ") { k.preventDefault(); fn(); } }; return e; }
      };
    },
    slider(label, min, max, value, fn, show = v => v, step = 1) {
      const out = H("output"), i = H("input", { type: "range", min, max, step, value }), go = () => { out.textContent = show(+i.value); fn(+i.value); };
      i.oninput = go; panel.append(H("label", {}, H("span", { textContent: label }), i, out)); go(); return i;
    },
    button(label, fn) { const b = H("button", { type: "button", textContent: label }); b.onclick = () => fn(b); panel.append(b); return b; },
    pick(label, options, fn, start = 0) {
      const g = H("div", { className: "choices" }, H("span", { textContent: label })), set = k => { g.querySelectorAll("button").forEach((b, i) => b.setAttribute("aria-pressed", i === k)); fn(options[k][1], k); };
      options.forEach((o, k) => g.append(H("button", { type: "button", textContent: o[0], onclick: () => set(k) }))); panel.append(g); set(start); return set;
    },
    choose(label, names, start, fn) { const s = H("select"); names.forEach((n, i) => s.append(H("option", { textContent: n, value: i }))); s.value = start; s.onchange = () => fn(+s.value); panel.append(H("label", {}, H("span", { textContent: label }), s)); return s; },
    code() { const c = H("code"), p = H("pre", {}, c); panel.append(p); return t => c.textContent = t; }
  };
}
// Little dots that run along a path to show current.
function flow(d, path, color = YELLOW) { const e = d.add("path", { d: path, class: "current", stroke: color }); return on => e.setAttribute("display", on ? "inline" : "none"); }
// A curve with a marker on it.
function chart(k, label, f, [x0, x1], [y0, y1], xName, yName, show) {
  const d = k.draw(560, 280, label), X = x => 70 + (x - x0) / (x1 - x0) * 450, Y = y => 220 - (y - y0) / (y1 - y0) * 180;
  d.line("M70 30V220H530", GREY, 3); let p = ""; for (let i = 0; i <= 90; i++) { const x = x0 + (x1 - x0) * i / 90; p += (i ? "L" : "M") + X(x).toFixed(1) + " " + Y(Math.min(y1, f(x))).toFixed(1); } d.line(p, BLUE);
  d.text(300, 262, xName, 15); d.text(70, 20, yName, 15, INK, "start"); const drop = d.line("", GREY, 2), m = d.dot(0, 0, 9, YELLOW);
  return x => { const y = Math.min(y1, f(x)); m.setAttribute("cx", X(x)); m.setAttribute("cy", Y(y)); drop.setAttribute("d", `M${X(x)} 220V${Y(y)}H70`); show(x, f(x)); };
}
const COLORS = ["black", "brown", "red", "orange", "yellow", "green", "blue", "violet", "grey", "white"];
const PAINT = ["#111", "#7a4a21", "#d92b21", "#f08a24", "#ffd21f", "#2c9a4b", "#2f6fe0", "#8a3fc4", "#8d95a3", "#fff"];
const BARS = ["1111110", "0110000", "1101101", "1111001", "0110011", "1011011", "1011111", "1110000", "1111111", "1111011"];

function pixels(k, cols, rows, size, start, done) {
  const d = k.draw(cols * size + 20, rows * size + 20, "Dots to switch on and off"), on = start.map(r => [...r].map(Number)), cells = [];
  const paint = () => { cells.forEach(([e, r, c]) => { e.setAttribute("fill", on[r][c] ? RED : "#dfe6f0"); e.setAttribute("aria-pressed", !!on[r][c]); }); done(on); };
  for (let r = 0; r < rows; r++) for (let c = 0; c < cols; c++) { const e = d.dot(10 + size * (c + .5), 10 + size * (r + .5), size * .42, "#fff", { stroke: "none" }); d.tap(e, `Row ${r + 1}, column ${c + 1}`, () => { on[r][c] ^= 1; paint(); }); cells.push([e, r, c]); }
  k.button("Clear", () => { on.forEach(r => r.fill(0)); paint(); }); k.button("Invert", () => { on.forEach(r => r.forEach((v, i) => r[i] = v ^ 1)); paint(); });
  return paint;
}

const MODELS = {
  breadboard(k) {
    const d = k.draw(560, 330, "A piece of breadboard"), all = []; d.box(10, 10, 540, 310, "#f3f4f6");
    d.line("M30 30H530", RED, 2); d.line("M30 88H530", BLUE, 2); d.box(10, 198, 540, 16, "#d5d9e0", { stroke: "none" });
    const hole = (x, y, group, words) => { const e = d.dot(x, y, 8, "#333b49", { stroke: "#fff" }); all.push([e, group]); d.tap(e, words, () => { const same = all.filter(a => a[1] === group); all.forEach(a => a[0].setAttribute("fill", a[1] === group ? YELLOW : "#333b49")); k.say(`${words}. It is joined to ${same.length - 1} other holes, shown in yellow.`); }); };
    for (let i = 0; i < 18; i++) { hole(40 + i * 28, 45, "plus", "A hole in the plus rail"); hole(40 + i * 28, 72, "minus", "A hole in the minus rail"); for (let r = 0; r < 5; r++) { hole(40 + i * 28, 108 + r * 19, "a" + i, `A hole in the top half, column ${i + 1}`); hole(40 + i * 28, 226 + r * 19, "b" + i, `A hole in the bottom half, column ${i + 1}`); } }
    k.say("Tap any hole to see which others are connected to it.");
  },
  resistor(k) {
    const d = k.draw(520, 150, "A resistor with colored stripes"), v = [2, 2, 1], band = []; d.line("M20 75H500", "#8d95a3", 8); d.box(110, 35, 300, 80, "#ecd9b0", { rx: 34 });
    [165, 215, 265, 350].forEach(x => band.push(d.add("rect", { x, y: 35, width: 24, height: 80, stroke: INK, "stroke-width": 1 }))); band[3].setAttribute("fill", "#c9a227");
    const go = () => { v.forEach((c, i) => band[i].setAttribute("fill", PAINT[c])); const r = (v[0] * 10 + v[1]) * 10 ** v[2]; const kit = { 220: "That's in the kit, for LEDs.", 1000: "That's in the kit.", 10000: "That's in the kit, for dividers.", 330: "", 5100: "" }[r] || ""; k.say(`${v[0]}, then ${v[1]}, then ${v[2]} zero${v[2] === 1 ? "" : "s"}: ${ohms(r)}. Gold means within 5%, so anywhere from ${ohms(r * .95)} to ${ohms(r * 1.05)}. ${kit}`); };
    ["First stripe", "Second stripe", "Third stripe (zeros)"].forEach((n, i) => k.choose(n, i === 2 ? COLORS.slice(0, 7) : COLORS, v[i], x => { v[i] = x; go(); })); go();
  },
  led(k) {
    const d = k.draw(560, 190, "5 volts shared between a resistor and an LED"); let vf = 2, mA = 10; d.text(20, 30, "How the 5 volts are shared", 16, INK, "start");
    const a = d.box(20, 50, 100, 50, BLUE), b = d.box(120, 50, 100, 50, RED), ta = d.text(0, 81, "", 16, "#fff"), tb = d.text(0, 81, "", 16, "#fff"), glow = d.dot(280, 148, 20, RED, { stroke: "none" });
    const go = () => { const r = (5 - vf) / mA * 1000, w = 520 * (5 - vf) / 5; a.setAttribute("width", w); b.setAttribute("x", 20 + w); b.setAttribute("width", 520 - w); ta.setAttribute("x", 20 + w / 2); tb.setAttribute("x", 20 + w + (520 - w) / 2); ta.textContent = `resistor ${(5 - vf).toFixed(1)} V`; tb.textContent = `LED ${vf.toFixed(1)} V`; glow.setAttribute("opacity", Math.min(1, .15 + mA / 24)); glow.setAttribute("r", 12 + mA);
      const real = [220, 330, 1000, 2000, 5100, 10000].find(x => x >= r * .95) || 10000; k.say(`For ${mA} mA you need ${(5 - vf).toFixed(1)} V ÷ ${mA / 1000} A = ${Math.round(r)} Ω. A common value that is safe: ${ohms(real)}, which gives ${((5 - vf) / real * 1000).toFixed(1)} mA.${mA > 20 ? " But that's more than an LED or a UNO pin should get." : ""}`); };
    k.pick("LED color", [["Red", [2, RED]], ["Green", [2.2, "#2c9a4b"]], ["Blue", [3, "#2f6fe0"]], ["White", [3, "#ffe9a8"]]], ([v, c]) => { vf = v; glow.setAttribute("fill", c); b.setAttribute("fill", c === "#ffe9a8" ? "#8a7a3a" : c); go(); }); k.slider("Current you want", 1, 30, 10, v => { mA = v; go(); }, v => v + " mA");
  },
  "rgb-led"(k) {
    const d = k.draw(420, 220, "Three lights mixing"), c = [255, 120, 0], s = [[170, 85, 0], [250, 85, 1], [210, 145, 2]].map(([x, y]) => d.dot(x, y, 62, "#000", { stroke: "none", style: "mix-blend-mode:screen" })); d.svg.prepend(d.box(0, 0, 420, 220, "#0c1220", { stroke: "none" })); d.svg.style.isolation = "isolate"; const mix = d.box(330, 80, 64, 64, "#000", { stroke: "#fff" });
    const go = () => { s.forEach((e, i) => { const q = [0, 0, 0]; q[i] = c[i]; e.setAttribute("fill", `rgb(${q})`); }); mix.setAttribute("fill", `rgb(${c})`); k.say(`color(${c.join(", ")}). Where the circles overlap, your eye adds the lights. The square shows all three together.`); };
    ["Red", "Green", "Blue"].forEach((n, i) => k.slider(n, 0, 255, c[i], v => { c[i] = v; go(); }));
  },
  "push-button"(k) {
    const d = k.draw(420, 260, "The four legs of a button"); d.line("M60 70H160M60 190H160M260 70H360M260 190H360", "#8d95a3", 8); d.line("M160 70H260", INK, 6); d.line("M160 190H260", INK, 6); const bridge = d.line("M210 70V190", RED, 10); d.box(130, 40, 160, 180, "none", { "stroke-dasharray": "6 5" });
    [["1", 45, 76], ["1", 375, 76], ["2", 45, 196], ["2", 375, 196]].forEach(([t, x, y]) => d.text(x, y, t, 20)); const cap = d.dot(210, 130, 34, "#e23a30");
    const set = v => { bridge.setAttribute("opacity", v ? 1 : 0); cap.setAttribute("r", v ? 29 : 34); k.say(v ? "Pressed: sides 1 and 2 are joined, so the pin is connected to ground and reads LOW." : "Not pressed: both legs marked 1 are joined, and both legs marked 2. But 1 and 2 don't touch."); }; let on = false; set(false);
    d.tap(cap, "Press or release the button", () => set(on = !on)); const b = k.button("Press it", () => { set(on = !on); b.textContent = on ? "Let go" : "Press it"; });
    k.button("Show the bounce", () => { k.say("Contact, gap, contact, gap, contact. All that takes a few thousandths of a second, and a fast program can count it as several presses."); if (still.matches) return; [1, 0, 1, 0, 1].forEach((v, i) => setTimeout(() => bridge.setAttribute("opacity", v), i * 400)); setTimeout(() => bridge.setAttribute("opacity", on ? 1 : 0), 2600); });
  },
  "rotary-encoder"(k) {
    const d = k.draw(560, 230, "A knob and the two signals it makes"); d.dot(100, 115, 70, "#b9c0cb"); const g = d.add("path", { d: "M100 115V60", stroke: INK, "stroke-width": 10, "stroke-linecap": "round" }); g.style.transformOrigin = "100px 115px";
    d.text(230, 72, "CLK", 16, BLUE); d.text(230, 162, "DT", 16, RED); const top = d.line("", BLUE, 4), low = d.line("", RED, 4); let count = 0, past = [];
    const draw = () => { g.style.transform = `rotate(${count * 18}deg)`; const wave = (base, lag) => { let p = `M260 ${base}`; past.forEach((w, i) => { const x = 265 + i * 47, first = (w > 0) === lag ? 0 : 9; p += `H${x + first}V${base + 40}H${x + first + 20}V${base}`; }); return p + "H545"; }; top.setAttribute("d", wave(50, true)); low.setAttribute("d", wave(140, false)); };
    const go = w => { count += w; past = [...past, w].slice(-6); draw(); k.say(`Count: ${count}. ${w > 0 ? "CLK (blue) dropped first, so it turned right." : "DT (red) dropped first, so it turned left."}`); };
    k.button("One click left", () => go(-1)); k.button("One click right", () => go(1)); k.button("Set the count to zero", () => { count = 0; past = []; draw(); k.say("Count: 0. The knob has no zero of its own. The program decides."); }); draw(); k.say("Click the knob round and watch which signal drops first.");
  },
  potentiometer(k) {
    const d = k.draw(420, 250, "Inside a potentiometer"), P = a => [210 + 85 * Math.cos(a), 130 + 85 * Math.sin(a)], arc = (a, b) => { const [x, y] = P(a), [q, r] = P(b); return `M${x} ${y}A85 85 0 ${b - a > Math.PI ? 1 : 0} 1 ${q} ${r}`; }, A = Math.PI * .75, B = Math.PI * 2.25;
    const l = d.line("", BLUE, 16), r = d.line("", RED, 16), w = d.line("", INK, 7); d.dot(210, 130, 12, INK); const tl = d.text(60, 120, "", 17, BLUE), tr = d.text(360, 120, "", 17, RED); d.text(135, 236, "ground", 15); d.text(288, 236, "5V", 15); d.text(210, 236, "middle", 15); d.line("M210 130V215", INK, 3);
    k.slider("Turn the knob", 0, 100, 35, v => { const m = A + (B - A) * Math.max(.002, Math.min(.998, v / 100)); l.setAttribute("d", arc(A, m)); r.setAttribute("d", arc(m, B)); const [x, y] = P(m); w.setAttribute("d", `M210 130L${x} ${y}`); tl.textContent = (v / 10).toFixed(1) + " kΩ"; tr.textContent = ((100 - v) / 10).toFixed(1) + " kΩ"; k.say(`The finger splits the 10 kΩ track into ${(v / 10).toFixed(1)} and ${((100 - v) / 10).toFixed(1)}. The middle leg sits at ${(v / 20).toFixed(2)} V, so analogRead gives about ${Math.round(v * 10.23)}.`); }, v => v + "%");
  },
  photoresistor(k) { const f = x => 60 / 10 ** (x / 45); const go = chart(k, "Resistance falls as light rises", f, [0, 100], [0, 60], "darker  to  brighter", "Resistance in kΩ", (x, y) => k.say(`About ${ohms(y * 1000)}. The biggest changes happen in the dark, and bright light barely moves it.`)); k.slider("Light", 0, 100, 30, go, v => v < 25 ? "candle" : v < 65 ? "room" : "sunshine"); },
  thermistor(k) { const f = c => 10 * Math.exp(3950 * (1 / (c + 273.15) - 1 / 298.15)); const go = chart(k, "Resistance falls as temperature rises", f, [0, 60], [0, 34], "Temperature in °C", "Resistance in kΩ", (c, y) => k.say(`At ${c} °C it is about ${ohms(y * 1000)}. One degree more takes off about ${ohms((f(c) - f(c + 1)) * 1000)}, which is ${(100 * (1 - f(c + 1) / f(c))).toFixed(1)}%.`)); k.slider("Temperature", 0, 60, 25, go, v => v + " °C"); },
  capacitor(k) {
    let r = 10, c = 100; const d = k.draw(560, 260, "A capacitor filling up"); d.line("M70 30V210H530", GREY, 3); d.line("M70 " + (210 - 180 * .632) + "H530", YELLOW, 3); d.text(522, 92, "63%", 15, INK, "end"); let p = ""; for (let i = 0; i <= 80; i++) p += (i ? "L" : "M") + (70 + i * 5.75) + " " + (210 - 180 * (1 - Math.exp(-i / 16))); d.line(p, BLUE); const ax = [0, 1, 2, 3, 4, 5].map(i => d.text(70 + i * 92, 236, "", 14)); d.text(70, 20, "Voltage", 15, INK, "start");
    const time = s => s >= 1 ? +s.toPrecision(2) + " s" : s >= .001 ? +(s * 1000).toPrecision(3) + " ms" : +(s * 1e6).toPrecision(3) + " µs";
    const go = () => { const t = r * 1000 * c * 1e-6; ax.forEach((e, i) => e.textContent = i ? time(i * t) : "0"); k.say(`${r} kΩ × ${c >= 1 ? c + " µF" : c * 1000 + " nF"} = ${time(t)}. After that time it is 63% full, and after ${time(5 * t)} it is full enough to call full.`); };
    k.slider("Resistor", 1, 100, 10, v => { r = v; go(); }, v => v + " kΩ"); k.pick("Capacitor", [["100 nF (marked 104)", .1], ["10 µF", 10], ["100 µF", 100]], v => { c = v; go(); }, 2);
  },
  diode(k) {
    const d = k.draw(520, 200, "A diode in a circuit"); d.line("M60 100V40H460V100M60 130V175H460V150", INK); d.line("M40 100H80M50 130H70", INK, 5); d.text(26, 94, "+", 22); const g = d.add("g", {}); g.innerHTML = `<rect x="185" y="20" width="110" height="40" fill="#f7fafd"/><path d="M185 40H295" stroke="${INK}" stroke-width="4"/><path d="M215 18L265 40L215 62Z" fill="${INK}"/><path d="M265 18V62" stroke="${INK}" stroke-width="6"/>`; g.style.transformOrigin = "240px 40px"; const lamp = d.dot(460, 125, 25, "#fff"); const run = flow(d, "M60 100V40H460V175H60V130"); let ok = true;
    const go = () => { g.style.transform = ok ? "" : "rotate(180deg)"; run(ok); lamp.setAttribute("fill", ok ? YELLOW : "#fff"); k.say(ok ? "The arrow points the way the current wants to go, so it passes. The diode keeps about 0.7 V for itself." : "Turned round, the diode blocks the current. The whole battery voltage sits across it and the lamp is dark."); }; go(); k.button("Turn the diode round", () => { ok = !ok; go(); });
  },
  transistor(k) {
    const d = k.draw(520, 270, "A small current controlling a large one"); d.line("M330 30V80M330 190V245", INK); d.box(295, 45, 70, 34, "#9aa3b2"); d.text(330, 68, "motor", 15); d.line("M330 36H262V90H330", INK, 3); d.add("path", { d: "M250 72H274L262 54Z", fill: INK }); d.line("M250 53H274", INK, 4); d.text(240, 68, "diode", 14, INK, "end"); d.dot(310, 135, 56, "none"); d.line("M285 100V170M285 120L330 80M285 150L330 190", INK, 5); d.line("M120 135H285", INK); d.box(170, 123, 70, 24, "#ecd9b0"); d.text(205, 112, "1 kΩ", 14); d.text(70, 141, "UNO pin", 16); d.text(375, 30, "+5V", 16, RED, "start"); d.text(345, 250, "ground", 15, INK, "start"); d.text(395, 115, "collector", 14, INK, "start"); d.text(395, 175, "emitter", 14, INK, "start"); d.text(262, 127, "base", 13);
    const small = flow(d, "M120 135H285L330 190V245"), big = flow(d, "M330 30V80L285 120V150L330 190V245", RED); k.slider("Voltage from the pin", 0, 5, 0, v => { const i = Math.max(0, v - .7), on = i > 0; small(on); big(on); k.say(on ? `${i.toFixed(1)} mA goes into the base. That lets through up to about ${Math.round(Math.min(500, i * 100))} mA, if the motor wants it. The diode beside the motor protects the transistor from the voltage kick when it switches off.` : "Below about 0.7 V the base does nothing. The switch is off and the motor is still."); }, v => v.toFixed(1) + " V", .1);
  },
  "74hc595"(k) {
    const d = k.draw(560, 250, "The two rows of memory in a shift register"), a = Array(8).fill(0), b = Array(8).fill(0), top = [], low = [], led = []; d.text(20, 25, "Row 1: bits move along here", 15, INK, "start"); d.text(20, 125, "Row 2: the latch, joined to the outputs", 15, INK, "start");
    for (let i = 0; i < 8; i++) { const x = 20 + i * 66; d.box(x, 38, 56, 46); top.push(d.text(x + 28, 69, "0", 22)); d.box(x, 138, 56, 46, "#f1f6fc"); low.push(d.text(x + 28, 169, "0", 22)); led.push(d.dot(x + 28, 214, 14, "#fff")); d.text(x + 28, 246, "Q" + i, 13); }
    const go = t => { a.forEach((v, i) => top[i].textContent = v); b.forEach((v, i) => { low[i].textContent = v; led[i].setAttribute("fill", v ? RED : "#fff"); }); k.say(t); };
    const push = v => { a.unshift(v); const out = a.pop(); go(`Clock pulse: a ${v} came in at Q0 and everything moved along one place. The last bit, ${out}, went out of Q7' to the next chip. The lights haven't changed.`); };
    k.button("Send a 1", () => push(1)); k.button("Send a 0", () => push(0)); k.button("Pulse the latch", () => { a.forEach((v, i) => b[i] = v); go("Latch: row 1 was copied to row 2, and all the lights changed at the same moment."); }); k.button("Clear (MR)", () => { a.fill(0); go("Row 1 is all zeros. The lights stay until you pulse the latch."); }); go("Send some bits, then pulse the latch.");
  },
  l293d(k) {
    const d = k.draw(460, 300, "An H-bridge"); d.line("M130 40H330M130 260H330", INK); d.text(230, 26, "+5V", 16, RED); d.text(230, 290, "ground", 15); d.line("M130 150H330", INK); d.dot(230, 150, 32, "#e3e8f0"); const fan = d.text(230, 157, "M", 20);
    const S = [["S1", 130, 95], ["S2", 330, 95], ["S3", 130, 205], ["S4", 330, 205]].map(([n, x, y]) => { d.line(`M${x} ${y < 150 ? 40 : 260}V${y < 150 ? 70 : 230}M${x} ${y < 150 ? 120 : 180}V150`, INK); d.text(x + (x < 200 ? -42 : 42), y + 6, n, 17); const e = d.line("", INK, 6); return { set: on => { e.setAttribute("d", on ? `M${x} ${y - 25}V${y + 25}` : `M${x} ${y + 25}L${x + 22} ${y - 18}`); e.setAttribute("stroke", on ? "#2c9a4b" : INK); } }; });
    const R = flow(d, "M130 40V150H330V260"), L = flow(d, "M330 40V150H130V260"); const go = (s, r, l, t) => { s.forEach((v, i) => S[i].set(v)); R(r); L(l); fan.textContent = r ? "↻" : l ? "↺" : "M"; k.say(t); };
    k.pick("IN1 and IN2", [["HIGH, LOW", 0], ["LOW, HIGH", 1], ["LOW, LOW", 2], ["HIGH, HIGH", 3]], m => [() => go([1, 0, 0, 1], 1, 0, "S1 and S4 are closed. Current crosses the motor from left to right, and it turns one way."), () => go([0, 1, 1, 0], 0, 1, "S2 and S3 are closed. Current crosses from right to left, and it turns the other way."), () => go([0, 0, 1, 1], 0, 0, "Both ends of the motor are at ground. It brakes, because a turning motor drives current through that loop and slows itself."), () => go([1, 1, 0, 0], 0, 0, "Both ends are at 5V. No difference means no current, so this brakes too. The chip never closes S1 and S3 together, because that would short the supply.")][m]());
  },
  "seven-segment"(k) {
    const d = k.draw(300, 300, "Seven bars to switch"), P = [[80, 30, 110, 22], [194, 46, 22, 88], [194, 156, 22, 88], [80, 238, 110, 22], [54, 156, 22, 88], [54, 46, 22, 88], [80, 134, 110, 22]], L = "ABCDEFG", on = [...BARS[4]].map(Number); d.svg.prepend(d.box(20, 5, 230, 285, "#1d222b")); const e = P.map(([x, y, w, h], i) => d.tap(d.add("rect", { x, y, width: w, height: h, rx: 10 }), "Bar " + L[i], () => { on[i] ^= 1; go(); })); P.forEach(([x, y, w, h], i) => d.text(x + w / 2, y + h / 2 + 5, L[i], 14, "#fff").setAttribute("pointer-events", "none"));
    const go = () => { e.forEach((b, i) => { b.setAttribute("fill", on[i] ? RED : "#474d59"); b.setAttribute("aria-pressed", !!on[i]); }); const n = BARS.indexOf(on.join("")); k.say(`The byte is B${on.join("")}0. ${n >= 0 ? "That's the digit " + n + "." : "That isn't a digit, but you could make it a letter."}`); }; go();
    k.slider("Or choose a digit", 0, 9, 4, v => { [...BARS[v]].forEach((b, i) => on[i] = +b); go(); });
  },
  "four-digit-display"(k) {
    const d = k.draw(540, 190, "Four digits taking turns"); d.box(5, 5, 530, 180, "#1d222b"); const t = [0, 1, 2, 3].map(i => d.add("text", { x: 75 + i * 130, y: 135, "font-size": 120, "text-anchor": "middle", "font-family": "Consolas,monospace", "font-weight": 700 }, "2027"[i])); let step = 0; const show = all => t.forEach((e, i) => e.setAttribute("fill", all || i === step % 4 ? RED : "#333a46"));
    const one = () => { show(false); k.say(`Digit ${step % 4 + 1} is listening, and the bars show ${"2027"[step % 4]}. The other three are off.`); }; one(); k.button("Next digit", () => { step++; one(); }); k.button("Do it 400 times a second", () => { show(true); k.say("Each digit is on for 2.5 ms and off for 7.5 ms. Your eye blends that into 2027, a little dimmer than if all were always on."); });
  },
  lcd1602(k) { const out = k.code; let code; const paint = pixels(k, 5, 8, 34, ["00100", "01010", "01010", "01010", "01110", "11111", "11111", "01110"], on => { if (!code) return; code("byte mine[8] = {\n" + on.map(r => "  B" + r.join("")).join(",\n") + "\n};\n// in setup():\nlcd.createChar(0, mine);\nlcd.write(byte(0));"); k.say("Each row is five bits. Draw your own character, then copy the code."); }); code = out(); paint(); },
  "led-matrix"(k) { let code; const paint = pixels(k, 8, 8, 36, ["00000000", "01100110", "11111111", "11111111", "11111111", "01111110", "00111100", "00011000"], on => { if (!code) return; code("byte picture[8] = {\n" + on.map(r => "  B" + r.join("")).join(",\n") + "\n};"); k.say(`${on.flat().filter(Boolean).length} of 64 lights are on. Each row is one byte.`); }); code = k.code(); paint(); },
  relay(k) {
    const d = k.draw(480, 260, "Inside a relay"); d.box(165, 138, 70, 80, "#c98a4b"); for (let y = 149; y < 214; y += 13) d.line(`M165 ${y}H235`, "#8a5424", 3); d.text(200, 242, "coil", 15); const arm = d.line("", INK, 9), run = flow(d, "M20 90H60L400 150H470"); d.line("M20 90H60M400 60H470M400 150H470", INK, 4); d.dot(60, 90, 8, INK); d.text(60, 70, "COM", 15); d.dot(400, 60, 8, INK); d.text(440, 48, "NC", 15); d.dot(400, 150, 8, INK); d.text(440, 178, "NO", 15); run(false); let on = false;
    const go = () => { arm.setAttribute("d", on ? "M60 90L394 144" : "M60 90L394 66"); k.say(on ? "The coil is a magnet now. It pulled the iron arm down, so COM touches NO. Anything wired through NO is on." : "No current in the coil. The spring holds the arm up, so COM touches NC."); }; go(); const b = k.button("Power the coil", () => { on = !on; b.textContent = on ? "Switch the coil off" : "Power the coil"; go(); });
  },
  "hc-sr04"(k) {
    const d = k.draw(600, 170, "A sound pulse going to a wall and back"); d.box(15, 45, 46, 80, BLUE); d.dot(61, 66, 14, "#cfd6e2"); d.dot(61, 104, 14, "#cfd6e2"); const wall = d.box(500, 25, 18, 120, "#8d95a3"), w = d.line("", RED, 5); let cm = 100, job;
    const X = () => 90 + cm / 300 * 470, wave = (x, back) => w.setAttribute("d", `M${x} 60Q${x + (back ? -22 : 22)} 85 ${x} 110`), t = () => cm * 2 / .0343; const rest = () => { cancelAnimationFrame(job); w.setAttribute("d", ""); wall.setAttribute("x", X()); k.say(`Wall at ${cm} cm. Predict the echo time, then send a pulse.`); };
    k.slider("Distance to the wall", 10, 300, 100, v => { cm = v; rest(); }, v => v + " cm"); k.button("Send a pulse", () => { rest(); const end = () => { w.setAttribute("d", ""); k.say(`Back after ${Math.round(t())} µs. ${Math.round(t())} × 0.0343 ÷ 2 = ${cm} cm. It's shown here about 200 times slower than real sound.`); }; if (still.matches) return end(); const s = performance.now(), T = t() / 1e6 * 2e5; const f = n => { const p = (n - s) / T; if (p >= 1) return end(); wave(p < .5 ? 80 + (X() - 90) * p * 2 : X() - 10 - (X() - 90) * (p - .5) * 2, p > .5); k.say(`${Math.max(0, Math.round(p * t()))} µs`); job = requestAnimationFrame(f); }; job = requestAnimationFrame(f); });
  },
  keypad(k) {
    const d = k.draw(420, 360, "Rows and columns under the keys"), keys = ["123A", "456B", "789C", "*0#D"], row = [], col = []; for (let i = 0; i < 4; i++) { row.push(d.line(`M20 ${60 + i * 80}H400`, GREY, 5)); col.push(d.line(`M${80 + i * 85} 20V345`, GREY, 5)); }
    let last; for (let r = 0; r < 4; r++) for (let c = 0; c < 4; c++) { const e = d.dot(80 + c * 85, 60 + r * 80, 27, "#fff"); d.text(80 + c * 85, 67 + r * 80, keys[r][c], 20).setAttribute("pointer-events", "none"); d.tap(e, "Key " + keys[r][c], () => { row.forEach((l, i) => l.setAttribute("stroke", i === r ? RED : GREY)); col.forEach((l, i) => l.setAttribute("stroke", i === c ? BLUE : GREY)); if (last) last.setAttribute("fill", "#fff"); last = e; e.setAttribute("fill", YELLOW); k.say(`Key ${keys[r][c]} joins row ${r + 1} (pin ${9 - r}) to column ${c + 1} (pin ${5 - c}). When the UNO pulls row ${r + 1} LOW, column ${c + 1} goes LOW too.`); }); }
    k.say("Press a key to see which two wires it joins.");
  },
  servo(k) {
    const d = k.draw(560, 250, "A servo following its pulse"); d.line("M30 120H300", GREY, 2); const pulse = d.line("", RED, 5); d.text(30, 160, "one pulse, sent every 20 ms", 14, INK, "start"); d.dot(430, 130, 70, "#e3e8f0"); const want = d.line("", YELLOW, 14), arm = d.line("", INK, 8), T = v => { const a = Math.PI * (1 + v / 180); return `M430 130L${430 + 85 * Math.cos(a)} ${130 + 85 * Math.sin(a)}`; }; d.text(430, 235, "yellow: asked for.  black: where it is", 14); let goal = 90, now = 90, busy = false;
    const step = () => { const e = goal - now; now = still.matches || Math.abs(e) < .5 ? goal : now + Math.sign(e) * Math.min(Math.abs(e), 1 + Math.abs(e) * .08); arm.setAttribute("d", T(now)); k.say(`Asked for ${goal}°, now at ${Math.round(now)}°. Error: ${Math.round(goal - now)}°. ${now === goal ? "No error, so the motor rests." : "The motor runs until the error is gone."}`); if (now !== goal) requestAnimationFrame(step); else busy = false; };
    k.slider("Angle you ask for", 0, 180, 90, v => { goal = v; const us = 544 + v / 180 * 1856, w = us / 2400 * 180; pulse.setAttribute("d", `M30 120H60V60H${60 + w}V120H300`); want.setAttribute("d", T(v)); if (!busy) { busy = true; step(); } }, v => v + "°");
  },
  stepper(k) {
    const d = k.draw(380, 300, "Four coils around a magnet"), pos = [[190, 35], [325, 150], [190, 265], [55, 150]], names = ["IN1", "IN2", "IN3", "IN4"]; const c = pos.map(([x, y], i) => { const e = d.box(x - 36, y - 24, 72, 48); d.text(x, y + 6, names[i], 16); return e; }); d.dot(190, 150, 70, "#e3e8f0"); const g = d.add("g", {}); g.innerHTML = `<path d="M178 150L190 92L202 150Z" fill="${RED}"/><path d="M178 150L190 208L202 150Z" fill="${BLUE}"/>`; g.style.transformOrigin = "190px 150px"; g.style.transition = still.matches ? "" : "transform .25s"; let n = 0;
    const go = () => { const i = (n % 4 + 4) % 4; c.forEach((e, j) => e.setAttribute("fill", j === i ? YELLOW : "#fff")); g.style.transform = `rotate(${n * 90}deg)`; k.say(`${names[i]} is on and pulls the magnet to it. ${n} step${Math.abs(n) === 1 ? "" : "s"} so far. In the real motor the steps are far smaller, because it has many poles and a set of gears.`); }; go();
    k.button("Step forward", () => { n++; go(); }); k.button("Step back", () => { n--; go(); });
  },
  "remote-control"(k) {
    const d = k.draw(760, 130, "The light flashes for one command"), w = d.line("", RED, 3), t = d.text(20, 120, "", 14, INK, "start"); k.slider("Command number", 0, 255, 69, v => { let x = 20, p = `M${x} 80`; const u = .012, on = us => { p += `V30H${x += us * u}`; }, off = us => { p += `V80H${x += us * u}`; }; on(9000); off(4500); const bits = [...v.toString(2).padStart(8, "0")].reverse(), all = [...bits, ...bits.map(b => 1 - b)]; all.forEach(b => { on(560); off(+b ? 1690 : 560); }); on(560); off(800); w.setAttribute("d", p); t.textContent = "long start, then 8 command bits, then the same 8 inverted"; k.say(`${v} in binary is ${v.toString(2).padStart(8, "0")}. It is sent last digit first. A short gap is 0 and a long gap is 1. The real message sends an address the same way first.`); });
  },
  multimeter(k) {
    const d = k.draw(560, 260, "Where the probes go"); d.line("M60 60H500V210H60Z", INK); d.box(40, 110, 40, 60, "#fff"); d.text(60, 146, "5V", 15); d.box(215, 45, 90, 30, "#ecd9b0"); d.text(260, 66, "resistor", 14); const lamp = d.dot(500, 135, 20, "#ffb3ad"); d.text(466, 141, "LED", 14, INK, "end"); const gap = d.box(365, 45, 70, 30, "#f7fafd", { stroke: "none" }), r = d.line("", RED, 6), b = d.line("", INK, 6), m = d.box(220, 115, 110, 70, YELLOW), t = d.text(275, 157, "", 18);
    k.pick("I want to measure", [["Voltage", 0], ["Current", 1], ["Resistance", 2], ["Connection", 3]], i => { gap.setAttribute("display", i ? "inline" : "none"); lamp.setAttribute("fill", i > 1 ? "#fff" : "#ffb3ad"); r.setAttribute("d", i === 1 ? "M300 115V95H365V60" : "M235 115V95H205V62"); b.setAttribute("d", i === 1 ? "M330 150H400L435 110V60" : "M315 115V62"); t.textContent = ["3.0 V", "13.6 mA", "219 Ω", "beep"][i];
      k.say(["Volts setting, circuit on. Touch one probe to each side of the part. You're comparing two points, so nothing is disconnected.", "Move the red probe to the mA socket. Open the circuit and put the meter in the gap, so all the current goes through it. Move the probe back when you finish.", "Ohms setting, power off. Disconnect one side of the part first, as here, or the rest of the circuit joins in.", "The beep setting, power off. A beep means there's a path with almost no resistance. It doesn't beep across a 220 Ω resistor."][i]); if (i === 3) { t.textContent = "no beep"; } });
  }
};
document.querySelectorAll("[data-model]").forEach(box => MODELS[box.dataset.model](kit(box)));

/* Tap a pin in the portrait to see its row in the table */
document.querySelectorAll(".portrait [data-row]").forEach(dot => {
  const rows = [...document.querySelectorAll("#pins tbody tr")], note = document.getElementById("pin-say");
  const go = () => { document.querySelectorAll(".portrait .picked").forEach(e => e.classList.remove("picked")); dot.classList.add("picked"); rows.forEach((r, i) => r.classList.toggle("lit", i === +dot.dataset.row)); const [a, b] = rows[dot.dataset.row].cells; note.textContent = `${dot.dataset.name}. ${b.textContent}${/[.!?]$/.test(b.textContent) ? "" : "."}`; };
  dot.addEventListener("click", go); dot.addEventListener("keydown", e => { if (e.key === "Enter" || e.key === " ") { e.preventDefault(); go(); } });
});

/* Component list: search by name or by looks */
const find = document.getElementById("find-part");
if (find) find.addEventListener("input", () => {
  const words = find.value.toLowerCase().split(/\s+/).filter(Boolean); let n = 0;
  document.querySelectorAll("[data-find]").forEach(c => { c.hidden = !words.every(w => c.dataset.find.includes(w)); n += !c.hidden; });
  document.querySelectorAll("[data-group]").forEach(s => s.hidden = !s.querySelector("[data-find]:not([hidden])"));
  document.getElementById("found").textContent = words.length ? (n ? `${n} part${n === 1 ? "" : "s"} match.` : "Nothing matches. Try one word, such as a color or a shape.") : "";
});
})();
