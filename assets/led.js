// Draws the LED circuit and works out its current: I = (5 V - LED voltage) / R
const LED_VOLTS = 2; // typical red LED; measure yours and change this
const CHOICES = {
  "220":   { name: "220 Ω",  bands: ["#d92b21", "#d92b21", "#7a4a21", "#c9a227"], glow: 1,   speed: "4s" },
  "1000":  { name: "1 kΩ",   bands: ["#7a4a21", "#111111", "#d92b21", "#c9a227"], glow: .55, speed: "12s" },
  "10000": { name: "10 kΩ",  bands: ["#7a4a21", "#111111", "#f08a24", "#c9a227"], glow: .16, speed: "40s" },
  "none":  { name: "No resistor" }
};
document.querySelectorAll("[data-circuit]").forEach(box => {
  const loop = "M70 150V50H430V230H70V150";
  box.innerHTML = `
  <svg viewBox="0 0 500 280" role="img" aria-label="A loop from a 5 volt supply, through a resistor and a red LED, and back to ground">
    <path class="wire" d="${loop}"/><path class="flow" d="${loop}"/>
    <rect x="25" y="105" width="90" height="80" rx="6" fill="#1f5fa8"/>
    <text x="70" y="142" text-anchor="middle" fill="#fff" font-size="20" font-weight="700">5 V</text>
    <text x="70" y="166" text-anchor="middle" fill="#fff" font-size="15">UNO</text>
    <g class="res"><rect x="180" y="30" width="130" height="40" rx="17" fill="#ecd9b0" stroke="#15264b" stroke-width="3"/>
      ${[202, 224, 246, 280].map(x => `<rect class="band" x="${x}" y="32" width="11" height="36"/>`).join("")}</g>
    <circle class="glow" cx="430" cy="140" r="62" fill="#ff4a3d"/>
    <path class="bulb" d="M404 162V136a26 26 0 0 1 52 0V162Z" fill="#d92b21" stroke="#15264b" stroke-width="3"/>
    <path d="M397 162h66v9h-66z" fill="#15264b"/>
  </svg>
  <fieldset><legend>Choose a resistor</legend>${Object.entries(CHOICES).map(([ohms, c], i) =>
    `<label><input type="radio" name="resistor" value="${ohms}"${i ? "" : " checked"}><span>${c.name}</span></label>`).join("")}</fieldset>
  <p class="readout" aria-live="polite"></p>`;
  const $ = s => box.querySelector(s);
  const show = ohms => {
    const c = CHOICES[ohms], safe = ohms !== "none";
    box.classList.toggle("dead", !safe);
    $(".res").style.display = safe ? "" : "none";
    $(".bulb").setAttribute("fill", safe ? "#d92b21" : "#4a4a4a");
    $(".glow").style.opacity = safe ? c.glow * .6 : 0;
    if (!safe) {
      $(".readout").textContent = "The LED burned out. With no resistor, almost nothing limits the current. Try this one only on screen.";
      return;
    }
    box.querySelectorAll(".band").forEach((b, i) => b.setAttribute("fill", c.bands[i]));
    box.style.setProperty("--t", c.speed);
    const mA = (5 - LED_VOLTS) / ohms * 1000;
    $(".readout").textContent = `About ${mA < 10 ? +mA.toFixed(1) : mA.toFixed(1)} mA flows: (5 V − ${LED_VOLTS} V) ÷ ${c.name}. More resistance means less current and a dimmer light.`;
  };
  box.addEventListener("change", e => show(e.target.value));
  show("220");
});
