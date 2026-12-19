// Builds sliders from a list of inputs and shows the answer in a sentence.
function calc(fields, answer) {
  const box = document.getElementById("calc"), values = {};
  const tidy = x => Number(x.toPrecision(3)).toLocaleString("en-US", { maximumFractionDigits: 6 });
  const out = document.createElement("p");
  out.className = "answer"; out.setAttribute("aria-live", "polite");
  const update = () => out.textContent = answer(values, tidy);
  for (const f of fields) {
    values[f.name] = f.start;
    const row = document.createElement("label"), slider = document.createElement("input"), exact = document.createElement("input");
    row.append(f.label + (f.unit ? ` (${f.unit})` : ""), slider, exact);
    slider.type = "range"; exact.type = "number";
    exact.setAttribute("aria-label", f.label + ", exact value");
    for (const el of [slider, exact]) {
      Object.assign(el, { min: f.min, max: f.max, step: f.step }); el.value = f.start;
      el.addEventListener("input", () => {
        const n = parseFloat(el.value);
        if (!(n >= f.min && n <= f.max)) return;
        values[f.name] = n; (el === slider ? exact : slider).value = n; update();
      });
    }
    box.append(row);
  }
  box.append(out); update();
}
