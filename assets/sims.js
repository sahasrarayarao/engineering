// What each circuit does when you touch it. Used by bench.js. The numbers come from the formulas on the concept pages.
const DIGITS = ["1111110", "0110000", "1101101", "1111001", "0110011", "1011011", "1011111", "1110000", "1111111", "1111011"];
const lines7 = n => [...DIGITS[n]].map(Number);
const ntc = c => 10000 * Math.exp(3950 * (1 / (c + 273.15) - 1 / 298.15));
const reading = (top, bottom) => Math.round(1023 * bottom / (top + bottom));
const ohms = r => r >= 1000 ? +(r / 1000).toFixed(1) + " kΩ" : Math.round(r) + " Ω";
const eight = (a, on) => { for (let k = 0; k < 8; k++) a.glow("LED_" + k, a.RED, on[k] ? 1 : 0); };

function stepper(a) {
  let steps = 0, goal = 0;
  const show = () => { a.turn("stepper", "shaft", steps * 360 / 2048); a.say(`${Math.round(steps)} steps from the start, which is ${(steps * 360 / 2048).toFixed(1)}°.`); };
  a.frame(dt => { const d = goal - steps; if (d) { steps += Math.sign(d) * Math.min(Math.abs(d), a.still.matches ? Infinity : 340 * dt); show(); } });
  a.say("2048 steps make one full turn.");
  return n => goal += n;
}

window.SIMS = {
  led(a) {
    a.pick("Resistor", [["220 Ω", 220], ["1 kΩ", 1000], ["10 kΩ", 10000]], r => {
      const mA = 3000 / r; a.glow("LED", a.RED, Math.pow(mA / 13.7, .45)); a.bubble("resistor", ohms(r));
      a.say(`The LED keeps about 2 V, so the resistor gets 3 V. 3 V ÷ ${r} Ω = ${mA.toFixed(1)} mA.`);
    });
  },
  serial(a) {
    const set = on => { a.boardLight(on); a.say(on ? "The UNO read “on” and switched its light on." : "The UNO read “off” and switched its light off."); };
    a.button("Type “on”", () => set(true)); a.button("Type “off”", () => set(false)); a.say("Send a word to the board.");
  },
  buttons(a) {
    const down = (n, v) => a.part(n).querySelector(".button-active-circle")?.setAttribute("opacity", v);
    a.hold("button_A", "Press button A", () => { down("button_A", 1); a.glow("LED", a.RED, 1); a.say("Pin 9 is connected to ground, so it reads LOW. The program turns the LED on."); },
      () => { down("button_A", 0); a.say("Pin 9 is HIGH again. The LED stays on, because the program only reacts to LOW."); });
    a.hold("button_B", "Press button B", () => { down("button_B", 1); a.glow("LED", a.RED, 0); a.say("Pin 8 reads LOW. The program turns the LED off."); }, () => down("button_B", 0));
    a.say("Press the buttons in the picture.");
  },
  tilt(a) {
    a.slider("Tilt", 0, 180, 0, v => {
      const closed = v < 75; a.tilt("tilt_switch", v); a.boardLight(closed);
      a.say(closed ? "The ball rests on both contacts. The switch is closed and pin 2 reads LOW." : "The ball rolled away. The switch is open and pin 2 reads HIGH.");
    }, v => v + "°");
  },
  "active-buzzer"(a) {
    let off = () => {};
    a.hold("buzzer", "Hold to switch pin 12 on", () => { off = a.tone(2300); a.say("Pin 12 is HIGH. The buzzer makes its own tone."); }, () => { off(); a.say("Pin 12 is LOW. Silence."); });
    a.say("Hold the buzzer. This makes a sound.");
  },
  "passive-buzzer"(a) {
    for (const [n, f] of [["C", 523], ["D", 587], ["E", 659], ["F", 698], ["G", 784], ["A", 880], ["B", 988], ["High C", 1047]])
      a.button(n, () => { a.tone(f, 300); a.say(`Pin 8 makes ${f} waves a second. Each on or off part lasts ${Math.round(5e5 / f)} µs.`); });
    a.say("Play it. This makes a sound.");
  },
  rgb(a) {
    const c = [255, 60, 120];
    ["Red", "Green", "Blue"].forEach((n, i) => a.slider(n, 0, 255, c[i], v => { c[i] = v; a.glow("RGB_LED", `rgb(${c})`, Math.max(...c) / 255); a.say(`analogWrite values: red ${c[0]}, green ${c[1]}, blue ${c[2]}.`); }));
  },
  water(a) {
    const w = a.add("sensor", "rect", { y: 4, height: 78, fill: "#4aa3ff", opacity: .55, "pointer-events": "none" });
    a.slider("Water depth", 0, 40, 10, v => {
      const x = v / 40 * 176; w.setAttribute("x", 244 - x); w.setAttribute("width", x);
      a.say(`A0 reads about ${v ? Math.round(620 * Math.pow(v / 40, .45)) : 0}. Twice the depth doesn't give twice the number. Your sensor will have its own curve.`);
    }, v => v + " mm");
  },
  "sound-sensor"(a) {
    a.slider("Loudness", 0, 100, 20, v => {
      const loud = v > 60; a.boardLight(loud);
      a.say(`AO swings by about ${Math.round(v * 2.4)} counts. DO says ${loud ? "louder" : "quieter"} than the level set by the module's screw.`);
    }, v => v < 25 ? "whisper" : v < 60 ? "talking" : v < 85 ? "shouting" : "drum");
  },
  joystick(a) {
    const stick = a.add("joystick", "circle", { r: 34, fill: "#3a3f49", stroke: "#9aa3b2", "stroke-width": 3 }), fit = v => Math.max(-1, Math.min(1, v));
    let x = 0, y = 0;
    const go = back => {
      const read = v => Math.round(511.5 + fit(v) * 511.5); stick.setAttribute("cx", 128 + fit(x) * 22); stick.setAttribute("cy", 75 + fit(y) * 22);
      a.say(`VRx reads ${read(x)} and VRy reads ${read(y)}.${back ? " You let go, so springs brought it back to the middle." : ""}`);
    };
    a.drag("joystick", (p, q, back) => { x = p; y = q; go(back); });
    a.slider("Left and right", -100, 100, 0, v => { x = v / 100; go(); }, v => v + "%"); a.slider("Up and down", -100, 100, 0, v => { y = v / 100; go(); }, v => v + "%");
    a.say("Drag the stick, or use the sliders.");
  },
  motion(a) {
    let left = 0; const go = () => { left = 3; a.glow("LED", a.RED, 1); a.say("Something warm moved. OUT went HIGH and the LED came on."); };
    a.tap("motion_sensor", go); a.button("Walk past", go);
    a.every(250, () => { if (left > 0 && (left -= .25) <= 0) { a.glow("LED", a.RED, 0); a.say("Nothing moved for a while, so OUT went LOW."); } });
    a.say("Tap the white dome to wave at it.");
  },
  ultrasonic(a) {
    a.slider("Distance", 2, 300, 50, cm => { const t = Math.round(cm * 2 / .0343); a.bubble("sensor", cm + " cm"); a.say(`The echo comes back after ${t} µs. Half of ${t} × 0.0343 cm is ${cm} cm.`); }, v => v + " cm");
  },
  dht(a) {
    let t = 22, h = 45; const go = () => a.bubble("weather_sensor", `${t} °C  ${h}%`);
    a.slider("Temperature", 0, 50, 22, v => { t = v; go(); }, v => v + " °C"); a.slider("Humidity", 20, 90, 45, v => { h = v; go(); }, v => v + "%");
    a.say("The sensor sends 40 bits each time: humidity, temperature, and a checksum to catch mistakes.");
  },
  servo(a) {
    a.slider("Angle", 0, 180, 90, v => { a.turn("servo", "horn", v - 90); a.say(`The pulse on pin 9 lasts ${Math.round(544 + v / 180 * 1856)} µs, 50 times a second. Its length sets the angle.`); }, v => v + "°");
  },
  keypad(a) {
    const rows = ["123A", "456B", "789C", "*0#D"], r = [9, 8, 7, 6], c = [5, 4, 3, 2];
    a.tap("keypad", e => {
      const k = e.target.closest("[data-key-name]"); if (!k) return;
      const key = k.dataset.keyName, i = rows.findIndex(s => s.includes(key)), j = rows[i].indexOf(key);
      a.say(`You pressed ${key}. It joins row pin ${r[i]} to column pin ${c[j]}, and no other key does that.`);
      k.style.opacity = .5; setTimeout(() => k.style.opacity = "", 180);
    });
    a.say("Press the keys in the picture.");
  },
  lcd(a) {
    let contrast = 1; const words = a.field("Your words", { type: "text", maxLength: 16, value: "Hello, Sahasra!" });
    const go = () => { a.screen(words.value, "16 letters wide", contrast); a.say(contrast < .2 ? "Blank? The contrast is too low. Nothing is broken." : "Each letter goes out in two halves over four wires."); };
    words.oninput = go; a.slider("Contrast knob", 0, 100, 80, v => { contrast = v / 100; a.turn("knob", "knob", v * 2.7 - 135); go(); }, v => v + "%");
  },
  thermometer(a) {
    a.slider("Warm it up", 0, 50, 22, t => {
      const r = ntc(t), n = reading(r, 10000); a.screen(`Temp      ${t.toFixed(1)} C`, `Reading   ${n}`);
      a.say(`At ${t} °C the thermistor is about ${ohms(r)}, so A0 reads ${n}. Hotter means less resistance and a higher number.`);
    }, v => v + " °C");
  },
  shift(a) {
    const b = Array(8).fill(0);
    const go = () => { eight(a, b); const n = b.reduce((sum, v, i) => sum + (v << i), 0); a.say(`The byte is ${n.toString(2).padStart(8, "0")}, which is ${n}. Three pins control all eight lights.`); };
    b.forEach((_, i) => a.tap("LED_" + i, () => { b[i] ^= 1; go(); }));
    a.button("All on", () => { b.fill(1); go(); }); a.button("Every other one", () => { b.forEach((_, i) => b[i] = i % 2); go(); }); a.button("All off", () => { b.fill(0); go(); });
    go(); a.say("Tap the lights to switch them.");
  },
  "serial-lights"(a) {
    const b = Array(8).fill(0);
    for (let i = 0; i < 8; i++) a.button("Type " + i, () => { b[i] = 1; eight(a, b); a.say(`You typed ${i}. The program set bit ${i} and sent the byte again.`); });
    a.button("Type x", () => { b.fill(0); eight(a, b); a.say("x clears every light."); }); a.say("Type into the pretend Serial Monitor.");
  },
  photocell(a) {
    a.slider("Light in the room", 0, 100, 40, v => {
      const r = 200000 / Math.pow(10, v / 30), n = reading(r, 1000), k = Math.min(8, Math.floor(n / 57)); eight(a, Array.from({ length: 8 }, (_, i) => i < k));
      a.say(`The photoresistor is about ${ohms(r)}. A0 reads ${n}, so ${k} light${k === 1 ? " is" : "s are"} on.`);
    }, v => v < 30 ? "dark" : v < 70 ? "room" : "torch");
  },
  "seven-segment"(a) {
    a.slider("Digit", 0, 9, 4, n => { a.seven("digit", lines7(n)); a.say(`${n} needs the byte ${DIGITS[n]}0: one bit for each line A to G, and one for the dot.`); });
    a.restore(() => a.seven("digit", lines7(4)));
  },
  motor(a) {
    let v = 120, way = 1, angle = 0;
    const go = () => a.say(v < 60 ? "Too little power to start. Real motors stall here too." : `Pin 5 is on ${Math.round(v / 2.55)}% of the time. IN1 is ${way > 0 ? "HIGH and IN2 is LOW" : "LOW and IN2 is HIGH"}.`);
    a.slider("Speed", 0, 255, 120, x => { v = x; go(); }); a.button("Change direction", () => { way = -way; go(); });
    a.frame(t => { if (v >= 60 && !a.still.matches) a.turn("motor", "fan", angle += way * v * 2.2 * t); });
  },
  relay(a) {
    let on = false, angle = 0;
    a.button("Switch the coil on", b => {
      on = !on; b.textContent = on ? "Switch the coil off" : "Switch the coil on"; a.tone(90, 25);
      a.say(on ? "Click. The coil pulled the contact from NC to NO, which closed the motor's circuit." : "Click. A spring pulled the contact back, and the motor stopped.");
    });
    a.frame(t => { if (on && !a.still.matches) a.turn("motor", "fan", angle += 420 * t); }); a.say("The coil and the motor are separate circuits.");
  },
  stepper(a) { const go = stepper(a); a.button("1 step", () => go(1)); a.button("512 steps", () => go(512)); a.button("One full turn", () => go(2048)); a.button("Back one turn", () => go(-2048)); },
  "four-digits"(a) {
    const p = [...a.part("display").querySelectorAll(".seg")], show = (k, all) => p.forEach((e, i) => { const d = Math.floor(i / 7); e.setAttribute("stroke", lines7(d + 1)[i % 7] && (all || d === k) ? a.RED : "#4a4f58"); });
    const words = ["One digit at a time. Only one is ever on.", "At 15 rounds a second you would see flicker. It isn't shown here, because flashing is uncomfortable.", "At 40 rounds a second it is almost steady.", "At 100 rounds a second your eye sees 1234, though only one digit is on at any moment."];
    let speed = 0, k = 0;
    a.slider("Switching speed", 0, 3, 0, v => { speed = v; if (v) show(0, true); a.say(words[v]); }, v => ["slow", "faster", "fast", "very fast"][v]);
    a.every(700, () => { if (!speed) show(k = (k + 1) % 4); }); a.restore(() => p.forEach(e => e.removeAttribute("stroke")));
  },
  matrix(a) {
    const dots = [...a.part("lights").querySelectorAll(".dot")], old = dots.map(e => e.getAttribute("fill")), on = old.map(c => c === "#ff5a4d");
    a.tap("lights", e => {
      const i = dots.indexOf(e.target); if (i < 0) return; on[i] = !on[i]; dots[i].setAttribute("fill", on[i] ? "#ff5a4d" : "#5b2a2a");
      a.say(`Row ${i % 8 + 1} is now B${Array.from({ length: 8 }, (_, x) => +on[x * 8 + i % 8]).join("")}. Eight rows like that make the whole picture.`);
    });
    a.button("Clear", () => { on.fill(false); dots.forEach(e => e.setAttribute("fill", "#5b2a2a")); }); a.restore(() => dots.forEach((e, i) => e.setAttribute("fill", old[i]))); a.say("Tap the dots to draw.");
  },
  clock(a) {
    let power = true; const go = () => a.bubble("clock", new Date().toLocaleTimeString()); go(); a.every(1000, go);
    a.button("Unplug the UNO", b => {
      power = !power; b.textContent = power ? "Unplug the UNO" : "Plug the UNO in"; a.part("uno").style.opacity = power ? "" : .3;
      a.say(power ? "The UNO asks the clock for the time and gets the right answer." : "The UNO is off, but the coin battery keeps the clock counting.");
    });
    a.restore(() => a.part("uno").style.opacity = ""); a.say("The clock chip counts on its own.");
  },
  infrared(a) {
    a.tap("remote", e => { const b = e.target.closest("[data-btn]"); if (!b) return; a.boardLight(true); setTimeout(() => a.boardLight(false), 250); a.say(`You pressed “${b.dataset.btn}”. An invisible light flashed a code, and the receiver passed its 32 bits to pin 2.`); });
    a.say("Press the remote's buttons.");
  },
  gyro(a) {
    a.slider("Tilt the sensor", -90, 90, 0, v => { const r = v * Math.PI / 180; a.tilt("motion_sensor", v); a.say(`Gravity is shared between two directions: X feels ${Math.sin(r).toFixed(2)} g and Z feels ${Math.cos(r).toFixed(2)} g.`); }, v => v + "°");
  },
  rfid(a) {
    const card = [a.add("card_reader", "rect", { x: 96, y: 44, width: 140, height: 92, rx: 10, fill: "#fff", stroke: "#15264b", "stroke-width": 3 }), a.add("card_reader", "text", { x: 166, y: 96, "text-anchor": "middle", "font-size": 18, fill: "#15264b" })];
    card[1].textContent = "card"; let on = false; const draw = () => card.forEach(e => e.setAttribute("display", on ? "inline" : "none"));
    const go = () => { on = !on; draw(); a.say(on ? "The reader's field powered the card, and it answered with its ID: 3A 7F 10 C4 (made up)." : "No card near. The reader keeps asking."); };
    draw(); a.tap("card_reader", go); a.button("Bring the card, or take it away", go); a.say("The card has no battery.");
  },
  "remote-stepper"(a) {
    const go = stepper(a); a.tap("remote", e => { const b = e.target.closest("[data-btn]")?.dataset.btn; if (b === "plus") go(2048); if (b === "minus") go(-2048); });
    a.button("Volume up", () => go(2048)); a.button("Volume down", () => go(-2048));
  },
  "part-meter"(a) {
    const list = [470, 1000, 2200, 4700, 10000, 22000, 47000, 100000]; let r, n;
    const fresh = () => { r = list[Math.floor(Math.random() * list.length)]; n = reading(10000, r); a.bubble("mystery_part", "?"); a.say(`A0 reads ${n} out of 1023. The known resistor is 10 kΩ. What is the mystery part?`); };
    const answer = a.field("Your answer in Ω", { type: "number", min: 1 });
    a.button("Check", () => {
      if (!+answer.value) return a.say(`Type a number of ohms first. A0 reads ${n}.`);
      if (Math.abs(answer.value / r - 1) < .06) { a.bubble("mystery_part", ohms(r)); a.say("Yes. You just did what a multimeter does."); } else a.say(`Not yet. Try 10000 × ${n} ÷ (1023 − ${n}).`);
    });
    a.button("New mystery part", () => { answer.value = ""; fresh(); }); fresh();
  },
  "two-thermometers"(a) {
    let room = 22, x = 22, y = 22; a.slider("Room temperature", 10, 40, 22, v => room = v, v => v + " °C");
    const go = () => { x += (room - x) * .12; y += (room - y) * .025; a.bubble("thermistor", x.toFixed(1) + " °C"); a.bubble("weather_sensor", Math.round(y) + " °C"); }; go(); a.every(250, go);
    a.say("Change the room quickly. Which one catches up first? Which one shows more detail?");
  },
  "sound-ruler"(a) {
    let cm = 100, t = 35;
    const go = () => { const us = cm * 2 / (331.3 + .606 * t) * 1e4; a.bubble("distance_sensor", cm + " cm away"); a.bubble("weather_sensor", t + " °C");
      a.say(`The echo takes ${Math.round(us)} µs. Assuming 343 m/s gives ${(us * .0343 / 2).toFixed(1)} cm. Using the temperature gives ${cm.toFixed(1)} cm.`); };
    a.slider("Distance", 10, 300, 100, v => { cm = v; go(); }, v => v + " cm"); a.slider("Air temperature", -10, 45, 35, v => { t = v; go(); }, v => v + " °C");
  },
  "steady-hand"(a) {
    let on = true, v = 20;
    const go = () => { a.tilt("motion_sensor", v); a.turn("servo", "horn", on ? -v : 0); a.say(on ? `The base leans ${v}°, so the servo turns ${-v}° and the platform stays level.` : `The base leans ${v}° and nothing corrects it.`); };
    a.slider("Tilt the base", -45, 45, 20, x => { v = x; go(); }, x => x + "°"); a.button("Switch the correction off", b => { on = !on; b.textContent = on ? "Switch the correction off" : "Switch the correction on"; go(); });
  }
};
