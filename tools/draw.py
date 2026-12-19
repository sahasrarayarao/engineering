"""Draws every diagram into diagrams/. Run:  python tools/draw.py   (needs: pip install schemdraw)"""
import json, pathlib, re, sys
sys.path.insert(0, str(pathlib.Path(__file__).parent))
import circuits, picture, schematic

OUT = pathlib.Path(__file__).parent.parent / "diagrams"
OUT.mkdir(exist_ok=True)
SAY = {"A": "long leg", "C": "short leg"}


def words(end, spec):
    part, pin = end.split(".", 1)
    kind = spec[part][0]
    if pin == "USB": return "your computer's USB port" if part == "computer" else "the UNO's USB port"
    if part == "uno": return "the UNO's USB port" if pin == "USB" else "UNO " + ("GND" if pin.startswith("GND") else f"pin {pin}" if pin[0].isdigit() and "V" not in pin else pin)
    name = part.replace("_", " ")
    if kind.startswith("rail"): return "the +5V rail" if "+" in kind else "the GND rail"
    if kind.startswith("led"): return f"{name} {SAY[pin]}"
    if kind in ("r220", "r1k", "r10k", "rx", "tilt", "ntc", "ldr", "motor"): return f"{name}, leg {pin}"
    if kind == "button": return name + (", one leg" if pin.startswith("2") else ", the leg diagonally across")
    if kind == "rgb": return name + " " + {"R": "red leg", "G": "green leg", "B": "blue leg", "COM": "longest leg"}[pin]
    return f"{name} {pin.split('#')[0].replace('COM.1', 'common pin')}"


def color(wire, n):
    a, b = wire
    low = lambda e: "GND" in e[1] or e[0].endswith("ground") or e[1] == "−"
    high = lambda e: e[0] == "plus" or e[1] in ("5V", "3.3V", "VCC", "+5V") or (e[1] == "+" and e[0] != "buzzer")
    if low(a) or low(b): return "#15264b"
    if high(a) or high(b): return "#d92b21"
    return picture.COLORS[n % len(picture.COLORS)]


failed = False
captions, only = {}, set(sys.argv[1:])
for name, c in circuits.make().items():
    wires = [tuple(tuple(e.strip().split(".", 1)) for e in w.split(" > ")) for w in c["wires"]]
    say = lambda e: words(e, c["parts"])
    captions[name] = dict(parts={k: v[0] for k, v in (c["parts"] or {}).items()}, pins={e: say(e) for w in c["wires"] for e in w.split(" > ")}, wires=[f"{words(w.split(' > ')[0], c['parts'])} to {words(w.split(' > ')[1], c['parts'])}" for w in c["wires"]])
    if only and name not in only: continue
    if c["parts"]:
        n, colors = 0, []
        for w in wires:
            colors.append(color(w, n)); n += colors[-1] in picture.COLORS
        try: (OUT / f"{name}-picture.svg").write_text(picture.draw(name, c["parts"], wires, colors), encoding="utf-8", newline="\n")
        except RuntimeError as e: print("FAILED", name, e); failed = True
    for key, end in (("schematic", ""), ("second", "-2"), ("third", "-3")):
        if c.get(key): (OUT / f"{name}-schematic{end}.svg").write_text(schematic.draw(c[key]), encoding="utf-8", newline="\n")
    print(name, len(wires), flush=True)
(OUT / "wires.json").write_text(json.dumps(captions, ensure_ascii=False, indent=1), encoding="utf-8", newline="\n")
sys.exit(failed)
