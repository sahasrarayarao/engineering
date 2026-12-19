"""Draws the picture view: real-looking parts (wokwi-elements, MIT) joined by automatically routed wires."""
import heapq, html, json, math, pathlib, re

ART = json.loads((pathlib.Path(__file__).parent / "parts.json").read_text(encoding="utf-8"))
G = 7.2            # routing grid: half of the header pin spacing after scaling
K = 1.5            # how much the artwork is enlarged
INK, BOARD = "#15264b", "#1f5fa8"
esc = html.escape
FONT = 'font-family="Atkinson Hyperlegible,Verdana,sans-serif"'


def text(x, y, s, size=13, fill="#fff", anchor="middle", extra=""):
    return f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" text-anchor="{anchor}" {FONT} {extra}>{esc(s)}</text>'


def board(title, pins, w, h, side="left", color="#1f5fa8", sub="", art=""):
    """A module with one row of labelled pins."""
    P = {}
    s = f'<rect width="{w}" height="{h}" rx="7" fill="{color}" stroke="{INK}" stroke-width="2"/>' + art
    if title:
        s += text(w / 2 + 22, h / 2 + (0 if sub else 5), title, 16, extra='font-weight="700"')
    if sub:
        s += text(w / 2 + 22, h / 2 + 18, sub, 12)
    n = len(pins)
    for i, p in enumerate(pins):
        pitch = 21.6 if side in ("left", "right") else 36
        if side in ("left", "right"):
            x, y = (0 if side == "left" else w), h / 2 + (i - (n - 1) / 2) * pitch
            s += text(x + (9 if side == "left" else -9), y + 4, p, 12, anchor="start" if side == "left" else "end")
        else:
            x, y = w / 2 + (i - (n - 1) / 2) * pitch, (0 if side == "top" else h)
            s += text(x, y + (17 if side == "top" else -9), p, 11)
        s += f'<circle cx="{x}" cy="{y}" r="4" fill="#e8c24a" stroke="{INK}"/>'
        P[p] = (x, y)
    return dict(w=w, h=h, pins=P, svg=s)


def chip(name, labels):
    """A 16-pin chip. Pin 1 is bottom left, beside the notch, as on a breadboard."""
    pitch, w, h = 36, 8 * 36, 104
    s = f'<rect y="6" width="{w}" height="{h-12}" rx="4" fill="#2b2f36"/><path d="M0 {h/2-11}a11 11 0 0 1 0 22z" fill="#8d95a3"/>' + text(w / 2, h / 2 + 6, name, 17, extra='font-weight="700"')
    P = {}
    for i, l in enumerate(labels):
        bottom = i < 8
        x = pitch / 2 + (i if bottom else 15 - i) * pitch
        y = h if bottom else 0
        s += f'<rect x="{x-4}" y="{h-8 if bottom else 0}" width="8" height="8" fill="#b9c0cb"/>'
        s += text(x, h - 14 if bottom else 22, l.split("#")[0], 10.5)
        P[l] = (x, y)
    return dict(w=w, h=h, pins=P, svg=s)


def rail(label, color, n, gap=43.2):
    w = (n - 1) * gap + 28.8
    s = f'<rect width="{w:.1f}" height="21.6" rx="5" fill="#fff" stroke="{color}" stroke-width="3"/>' + text(8, 15, label, 12, color, "start", 'font-weight="700"')
    P = {}
    for i in range(n):
        x = 14.4 + i * gap
        P[f"t{i+1}"], P[f"b{i+1}"] = (x, 0), (x, 21.6)
        s += f'<circle cx="{x:.1f}" cy="0" r="3.4" fill="{color}"/><circle cx="{x:.1f}" cy="21.6" r="3.4" fill="{color}"/>'
    return dict(w=w, h=21.6, pins=P, svg=s)


def lead(body, color, label, w=57.6, h=50.4):
    """A small part with two legs at the bottom."""
    a, b = (w / 2 - 14.4, h + 22), (w / 2 + 14.4, h + 22)
    s = f'<path d="M{a[0]} {h-6}V{a[1]}M{b[0]} {h-6}V{b[1]}" stroke="#8d95a3" stroke-width="3"/>' + body + (text(w / 2, -7, label, 12, INK) if label else "")
    return dict(w=w, h=h + 22, pins={"1": a, "2": b}, svg=s)


def wokwi(key, k=K, rename=None, only=None):
    a = ART[key]
    svg = a["svg"]
    uid = f"{key}-"
    svg = re.sub(r'id="([^"]+)"', lambda m: f'id="{uid}{m[1]}"', svg)
    svg = re.sub(r'url\(["\']?#([^)"\']+)["\']?\)', lambda m: f"url(#{uid}{m[1]})", svg)
    svg = re.sub(r'href="#([^"]+)"', lambda m: f'href="#{uid}{m[1]}"', svg)
    head = re.search(r"<svg[^>]*>", svg)[0]
    keep = " ".join(re.findall(r'(?:font-family|font-size|text-anchor|style|fill-rule|clip-rule)="[^"]*"', head))
    svg = svg.replace(head, f'<svg width="{a["w"]*k:.1f}" height="{a["h"]*k:.1f}" viewBox="{a["viewBox"]}" {keep} overflow="visible">', 1)
    svg = re.sub(r'\s(?:tabindex|role|aria-[a-z]+|focusable)="[^"]*"', "", svg)
    # the rules that the original component keeps in its own stylesheet
    def css(tag, rule): return re.sub(rf"<{tag}(?=[\s>])", f'<{tag} style="{rule}"', svg)
    if key == "uno": svg = css("text", "font-size:2px;font-family:monospace")
    if key == "keypad": svg = css("text", "fill:#dfe2e5")
    if key == "pot": svg = css("text", "font-size:1px;fill:#fff").replace('id="pot-rotating"', 'id="pot-rotating" class="knob" style="transform-origin:10px 8px"')
    if key == "servo": svg = svg.replace('transform="translate(91.467 59.773) rotate(0) translate(-91.467 -59.773)"', 'class="horn" style="transform-origin:91.467px 59.773px"')
    if key == "remote": svg = re.sub(r'<use(?=[^>]*class="([^"]*)")', lambda m: '<use fill="' + ("#e6252e" if "red" in m[1] else "#121115" if "black" in m[1] else "#fff") + '"', svg); svg = re.sub(r'<use(?![^>]*fill=)', '<use fill="#fff"', svg)
    if key == "button": svg = svg.replace('class="button-active-circle"', 'class="button-active-circle" opacity="0"')
    pins = {(rename or {}).get(n, n): (x * k, y * k) for n, (x, y) in a["pins"].items() if not only or n in only}
    return dict(w=a["w"] * k, h=a["h"] * k, pins=pins, svg=svg)


SR = ["Q1", "Q2", "Q3", "Q4", "Q5", "Q6", "Q7", "GND", "Q7'", "MR", "SHCP", "STCP", "OE", "DS", "Q0", "VCC"]
HB = ["EN1", "IN1", "OUT1", "GND#1", "GND#2", "OUT2", "IN2", "VS", "EN2", "IN3", "OUT3", "GND#3", "GND#4", "OUT4", "IN4", "VSS"]
grid = "".join(f'<circle cx="{22+i*15}" cy="{22+j*15}" r="6" class="dot" fill="{"#ff5a4d" if (i,j) in {(2,2),(5,2),(1,4),(6,4),(2,5),(5,5),(3,6),(4,6)} else "#5b2a2a"}"/>' for i in range(8) for j in range(8))


def make(kind, label=""):
    if kind == "uno":
        u = wokwi("uno"); u["pins"]["USB"] = (0, 64.8); return u
    if kind == "laptop":
        return dict(w=230, h=170, pins={"USB": (230, 110)}, svg=f'<rect x="22" width="186" height="122" rx="8" fill="#2b2f36"/><rect x="32" y="10" width="166" height="102" fill="#e9f1fa"/>' + text(44, 36, "Serial Monitor", 13, INK, "start") + text(44, 62, "> on", 14, BOARD, "start") + text(44, 84, "Light is on", 14, INK, "start") + f'<path d="M0 130H230L212 150H18Z" fill="#9aa3b2" stroke="{INK}" stroke-width="2"/>')
    if kind in ("led-red", "led-green"): return wokwi(kind)
    if kind in ("led-yellow", "led-blue"):
        p = wokwi("led-red"); p["svg"] = p["svg"].replace('fill="red"', f'fill="{"#ffc400" if kind == "led-yellow" else "#2f6fe0"}"').replace("led-red-", kind + "-"); return p
    if kind == "encoder":
        return board("", ["CLK", "DT", "SW", "+", "GND"], 220, 150, "left", "#2b2f36", art=f'<g class="shaft" style="transform-origin:140px 75px"><circle cx="140" cy="75" r="46" fill="#b9c0cb" stroke="{INK}" stroke-width="2"/><circle cx="140" cy="75" r="26" fill="#e6e9ef" stroke="{INK}" stroke-width="2"/><path d="M140 75V51" stroke="{INK}" stroke-width="6" stroke-linecap="round"/></g>')
    if kind == "shield":
        s = f'<path d="M0 0H330L342 14V216L330 230H0Z" fill="#1f5fa8" stroke="{INK}" stroke-width="2"/><rect x="110" y="50" width="190" height="120" rx="5" fill="#f3f4f6" stroke="{INK}"/><rect x="112" y="106" width="186" height="8" fill="#d5d9e0"/>'
        for x in range(17): s += f'<rect x="{50 + x * 16}" y="10" width="13" height="13" fill="#14171c"/><rect x="{50 + x * 16}" y="207" width="13" height="13" fill="#14171c"/>' + "".join(f'<circle cx="{121 + x * 10.5:.1f}" cy="{y}" r="2.2" fill="#333b49"/>' for y in (*range(60, 106, 10), *range(120, 166, 10)))
        return dict(w=342, h=230, pins={}, svg=s + f'<rect x="28" y="60" width="32" height="32" rx="4" fill="#e6e9ef" stroke="{INK}"/><circle cx="44" cy="76" r="9" fill="#d92b21"/><rect x="36" y="130" width="16" height="10" fill="#ffc928"/><rect x="36" y="150" width="16" height="10" fill="#8fd6a3"/>')
    if kind == "battery":
        return dict(w=330, h=190, pins={}, svg=f'<path d="M66 22C66 -8 170 0 190 60S250 150 282 150" fill="none" stroke="#d92b21" stroke-width="5"/><path d="M110 22C120 0 165 20 180 74S240 162 282 158" fill="none" stroke="#22262d" stroke-width="5"/><rect x="50" y="12" width="76" height="20" rx="5" fill="#22262d"/><rect x="30" y="30" width="116" height="156" rx="8" fill="#1f5fa8" stroke="{INK}" stroke-width="2"/><rect x="30" y="30" width="116" height="40" rx="8" fill="#ffc928" stroke="{INK}" stroke-width="2"/>' + text(58, 58, "+", 24) + text(118, 58, "−", 24) + text(88, 135, "9 V", 34, "#fff", extra='font-weight="700"') + '<rect x="278" y="142" width="32" height="24" rx="5" fill="#22262d"/><rect x="308" y="146" width="20" height="16" fill="#b9c0cb"/>')
    if kind in ("r220", "r1k", "r10k"): return wokwi(kind)
    if kind == "rx": return dict(w=88.8, h=20, pins={"1": (0, 10), "2": (88.8, 10)}, svg=f'<path d="M0 10H88.8" stroke="#8d95a3" stroke-width="3"/><rect x="18" width="53" height="20" rx="9" fill="#ecd9b0" stroke="{INK}" stroke-width="2"/>' + text(44.4, 15, "?", 14, INK, extra='font-weight="700"'))
    if kind == "button": return wokwi("button", 1.5)
    if kind == "buzzer": return wokwi("buzzer", 1.5, {"1": "-", "2": "+"})
    if kind == "servo": return wokwi("servo", 1.5, {"PWM": "signal", "V+": "5V"})
    if kind == "sonar": return wokwi("sonar")
    if kind == "keypad": return wokwi("keypad", 1.5)
    if kind == "lcd": return wokwi("lcd")
    if kind == "rgb": return wokwi("rgb")
    if kind == "seg1": return wokwi("seg1", 2.25)
    if kind == "ir": return wokwi("ir", 1.5, {"DAT": "signal"})
    if kind == "rtc": return wokwi("rtc", 1.5, {"5V": "VCC"})
    if kind == "mpu": return wokwi("mpu")
    if kind == "pir": return wokwi("pir")
    if kind == "joystick": return board("", ["GND", "+5V", "VRx", "VRy", "SW"], 200, 150, "left", "#2b2f36", art='<circle cx="128" cy="75" r="56" fill="#4a505b"/><circle cx="128" cy="75" r="38" fill="#14171c"/><circle cx="118" cy="64" r="14" fill="#3a3f49"/>')
    if kind == "pot": return wokwi("pot", 1.5, {"GND": "1", "SIG": "wiper", "VCC": "3"})
    if kind == "mic": return wokwi("mic", 1.5, {"AOUT": "AO", "DOUT": "DO"})
    if kind == "remote": return wokwi("remote", .7)
    if kind == "74hc595": return chip("74HC595", SR)
    if kind == "l293d": return chip("L293D", HB)
    if kind == "tilt": return lead('<rect x="11" y="0" width="36" height="50" rx="8" fill="#c9a227" stroke="#15264b" stroke-width="2"/><circle cx="29" cy="36" r="8" fill="#e6e9ef" stroke="#15264b"/>', "", "tilt switch")
    if kind == "ldr": return lead('<circle cx="29" cy="26" r="24" fill="#f2dcc0" stroke="#15264b" stroke-width="2"/><path d="M14 16h30v7H14v7h30v7H14" fill="none" stroke="#c2452d" stroke-width="3"/>', "", "photoresistor")
    if kind == "ntc": return lead('<circle cx="29" cy="34" r="14" fill="#2f5d46" stroke="#15264b" stroke-width="2"/>', "", "thermistor")
    if kind == "cap": return lead('<rect x="9" y="0" width="40" height="50" rx="5" fill="#1d2a4d" stroke="#15264b" stroke-width="2"/><rect x="38" y="2" width="9" height="46" fill="#b9c0cb"/>', "", label or "capacitor")
    if kind == "motor":
        s = f'<g transform="translate(60 46)"><g class="fan" fill="#ffc928" stroke="{INK}" stroke-width="2"><ellipse cy="-26" rx="13" ry="24"/><ellipse cy="-26" rx="13" ry="24" transform="rotate(120)"/><ellipse cy="-26" rx="13" ry="24" transform="rotate(240)"/></g><circle r="10" fill="#f08a24" stroke="{INK}" stroke-width="2"/></g><rect x="30" y="84" width="60" height="50" rx="6" fill="#9aa3b2" stroke="{INK}" stroke-width="2"/>' + text(60, 114, "motor", 13, INK)
        return dict(w=120, h=144, pins={"1": (45.6, 144), "2": (74.4, 144)}, svg=s + f'<path d="M45.6 134v10M74.4 134v10" stroke="#8d95a3" stroke-width="4"/>')
    if kind == "relay":
        s = f'<rect y="6" width="144" height="100" rx="5" fill="#2f80ed" stroke="{INK}" stroke-width="2"/>' + text(72, 62, "5 V relay", 16, extra='font-weight="700"')
        P = {"coil 1": (21.6, 0), "COM": (72, 0), "coil 2": (122.4, 0), "NO": (28.8, 112), "NC": (115.2, 112)}
        for n, (x, y) in P.items():
            s += f'<rect x="{x-4}" y="{0 if y == 0 else 104}" width="8" height="8" fill="#b9c0cb"/>' + text(x, 24 if y == 0 else 96, n, 11)
        return dict(w=144, h=112, pins=P, svg=s)
    if kind == "stepper":
        return board("28BYJ-48", ["plug"], 170, 150, "left", "#66738a", "stepper motor", f'<g class="shaft" style="transform-origin:107px 36px"><circle cx="107" cy="36" r="24" fill="#e6c34a" stroke="{INK}" stroke-width="2"/><path d="M107 36V16" stroke="{INK}" stroke-width="5" stroke-linecap="round"/></g>')
    if kind == "uln2003":
        b = board("ULN2003", ["IN1", "IN2", "IN3", "IN4", "−", "+"], 250, 158, "left", "#1b7a4b", "driver board")
        b["svg"] += f'<circle cx="250" cy="79" r="4" fill="#fff" stroke="{INK}"/>' + text(241, 83, "motor", 12, anchor="end"); b["pins"]["motor"] = (250, 79); return b
    if kind == "power":
        return board("Power module", ["5V", "GND"], 200, 86, label or "left", "#2b2f36", "9 V adapter in")
    if kind == "dht": return board("DHT11", ["data", "+", "−"], 210, 96, "left", "#2b6fb3", "temperature, humidity")
    if kind == "water": return board("", ["S", "+", "−"], 250, 86, "left", "#c2452d", art='<path d="M70 14H238M70 24H238M70 34H238M70 44H238M70 54H238M70 64H238M70 74H238" stroke="#f3d98b" stroke-width="4"/>')
    if kind == "matrix": return board("", ["VCC", "GND", "DIN", "CS", "CLK"], 260, 150, "left", "#1f5fa8", art=f'<g transform="translate(104 4)"><rect width="148" height="142" rx="4" fill="#2b1414"/>{grid}</g>')
    if kind == "rc522": return board("RC522", ["3.3V", "RST", "GND", "MISO", "MOSI", "SCK", "SDA"], 260, 180, "left", "#1f5fa8", "card reader", '<path d="M76 20H246V160H76Z M86 30H236V150H86Z" fill="none" stroke="#a9cdf2" stroke-width="3"/>')
    if kind == "seg4":
        art = "".join(f'<g transform="translate({40+i*62} 40) skewX(-5)" stroke="#ff5a4d" stroke-width="7" stroke-linecap="round">' + "".join(f'<path class="seg" d="{q}"/>' for q in ("M5 0H31", "M36 5V30", "M36 40V65", "M5 70H31", "M0 40V65", "M0 5V30", "M5 35H31")) + "</g>" for i in range(4))
        P = {}; s = f'<rect y="6" width="300" height="152" rx="5" fill="#2b2f36"/>' + art
        for row, y in ((["DIG1", "A", "F", "DIG2", "DIG3", "B"], 0), (["E", "D", "DP", "C", "G", "DIG4"], 164)):
            for i, n in enumerate(row):
                x = 42 + i * 43.2; P[n] = (x, y)
                s += f'<rect x="{x-4}" y="{0 if y == 0 else 156}" width="8" height="8" fill="#b9c0cb"/>' + text(x, 20 if y == 0 else 152, n, 10.5)
        return dict(w=300, h=164, pins=P, svg=s)
    if kind == "breadboard":
        s = f'<rect width="400" height="210" rx="6" fill="#f3f4f6" stroke="{INK}" stroke-width="2"/><path d="M14 16H386M14 162H386" stroke="#d92b21" stroke-width="2"/><path d="M14 48H386M14 194H386" stroke="#1f5fa8" stroke-width="2"/><rect x="2" y="101" width="396" height="8" fill="#d5d9e0"/>'
        for x in range(24): s += "".join(f'<circle cx="{20 + x * 15.6:.1f}" cy="{y}" r="2.6" fill="#333b49"/>' for y in (26, 38, 172, 184, *range(58, 98, 9), *range(116, 156, 9)))
        return dict(w=400, h=210, pins={}, svg=s)
    if kind == "jumpers":
        s = "".join(f'<path d="M30 {30 + i * 34}C110 {0 + i * 34} 190 {70 + i * 34} 270 {36 + i * 34}" fill="none" stroke="{c}" stroke-width="7"/><rect x="14" y="{24 + i * 34}" width="28" height="12" rx="2" fill="#222"/><path d="M0 {30 + i * 34}H14" stroke="#8d95a3" stroke-width="4"/><rect x="262" y="{30 + i * 34}" width="28" height="12" rx="2" fill="#222"/>' + (f'<path d="M290 {36 + i * 34}H304" stroke="#8d95a3" stroke-width="4"/>' if i < 2 else "") for i, c in enumerate(["#d92b21", "#15264b", "#1c8f4d", "#e8a21a"]))
        return dict(w=304, h=170, pins={}, svg=s)
    if kind == "diode":
        return dict(w=260, h=60, pins={"anode": (0, 30), "cathode": (260, 30)}, svg='<path d="M0 30H260" stroke="#8d95a3" stroke-width="6"/><rect x="70" width="120" height="60" rx="7" fill="#22262d"/><rect x="160" width="16" height="60" fill="#d5d9e0"/>' + text(113, 35, "1N4007", 14))
    if kind == "transistor":
        return dict(w=110, h=180, pins={}, svg='<path d="M27 88V180M55 88V180M83 88V180" stroke="#8d95a3" stroke-width="6"/><path d="M5 92V40Q5 0 55 0T105 40V92Z" fill="#22262d"/><path d="M12 88V42H98V88Z" fill="#343a44"/>' + text(55, 62, "PN2222", 15) + text(55, 80, "flat side", 11))
    if kind == "adapter":
        return dict(w=330, h=150, pins={"barrel": (330, 124)}, svg='<path d="M108 80C180 80 150 124 250 124" fill="none" stroke="#22262d" stroke-width="8"/><rect x="18" y="20" width="96" height="120" rx="12" fill="#22262d"/><path d="M0 60H18M0 100H18" stroke="#b9c0cb" stroke-width="9"/><rect x="246" y="112" width="50" height="24" rx="5" fill="#22262d"/><rect x="296" y="115" width="34" height="18" fill="#b9c0cb"/>' + text(66, 76, "9 V", 22) + text(66, 98, "DC", 13))
    if kind == "meter":
        dial = "".join(f'<path d="M80 172L{80 + 46 * math.cos(a * math.pi / 6):.1f} {172 + 46 * math.sin(a * math.pi / 6):.1f}" stroke="#fff" stroke-width="2"/>' for a in range(12))
        return dict(w=300, h=280, pins={"black probe": (286, 60), "red probe": (286, 160)}, svg=f'<path d="M60 250C90 300 210 270 220 200S230 60 250 60" fill="none" stroke="{INK}" stroke-width="5"/><path d="M110 250C130 290 180 280 200 230S220 160 250 160" fill="none" stroke="#d92b21" stroke-width="5"/><rect x="246" y="54" width="34" height="12" rx="4" fill="{INK}"/><rect x="246" y="154" width="34" height="12" rx="4" fill="#d92b21"/><path d="M280 60H292M280 160H292" stroke="#8d95a3" stroke-width="3"/><rect width="160" height="270" rx="16" fill="#ffc928" stroke="{INK}" stroke-width="3"/><rect x="18" y="20" width="124" height="66" rx="4" fill="#dfe8dc" stroke="{INK}" stroke-width="2"/>' + text(134, 66, "3.00", 34, INK, "end") + f'{dial}<circle cx="80" cy="172" r="33" fill="{INK}"/><path d="M80 172V144" stroke="#fff" stroke-width="5"/><circle cx="60" cy="246" r="9" fill="{INK}"/><circle cx="110" cy="246" r="9" fill="#d92b21"/>')
    m = re.fullmatch(r"rail(\+|-)(\d+)(?:x([\d.]+))?", kind)
    return rail("+5V" if m[1] == "+" and not label else (label or "GND"), "#d92b21" if m[1] == "+" else INK, int(m[2]), float(m[3] or 43.2))


def place(name, kind, x, y, rot=0, label=""):
    p = make(kind, label)
    w, h = p["w"], p["h"]
    turn = {0: lambda a, b: (a, b), 90: lambda a, b: (h - b, a), 180: lambda a, b: (w - a, h - b), 270: lambda a, b: (b, w - a)}[rot]
    W, H = (w, h) if rot % 180 == 0 else (h, w)
    pins = {n: turn(a, b) for n, (a, b) in p["pins"].items()}
    # put the first pin on the routing grid
    fx, fy = next(iter(pins.values())) if pins else (0, 0)
    x, y = round((x + fx) / G) * G - fx, round((y + fy) / G) * G - fy
    move = {0: "", 90: f" translate({h:.1f} 0) rotate(90)", 180: f" translate({w:.1f} {h:.1f}) rotate(180)", 270: f" translate(0 {w:.1f}) rotate(270)"}[rot]
    return dict(box=(x, y, x + W, y + H), pins={n: (x + a, y + b) for n, (a, b) in pins.items()},
                kind=kind, svg=f'<g class="part" data-part="{name}" data-kind="{kind}"><g transform="translate({x:.1f} {y:.1f}){move}"><g class="art">{p["svg"]}</g></g></g>')


COLORS = ["#e8731a", "#1c8f4d", "#2f6fe0", "#8a3fc4", "#b58a00", "#0c9aa6", "#8b4a1e", "#e0509b", "#5c6b85"]


def route(parts, wires):
    boxes = [p["box"] for p in parts.values()]
    x0, y0 = min(b[0] for b in boxes) - 130, min(b[1] for b in boxes) - 130
    x1, y1 = max(b[2] for b in boxes) + 130, max(b[3] for b in boxes) + 130
    cell = lambda x, y: (round(x / G), round(y / G))
    lo, hi = cell(x0, y0), cell(x1, y1)
    blocked = set()
    for a, b, c, d in boxes:
        for i in range(math.floor(a / G), math.ceil(c / G) + 1):
            for j in range(math.floor(b / G), math.ceil(d / G) + 1):
                blocked.add((i, j))

    def leave(part, pin):
        x, y = parts[part]["pins"][pin]; a, b, c, d = parts[part]["box"]
        side = min(((x - a, (-1, 0)), (c - x, (1, 0)), (y - b, (0, -1)), (d - y, (0, 1))), key=lambda t: t[0])[1]
        i, j = cell(x, y)
        while (i, j) in blocked:
            i, j = i + side[0], j + side[1]
        return (x, y), (i, j), side

    ends = [(leave(*a), leave(*b)) for a, b in wires]
    reserved = {}
    for n, (a, b) in enumerate(ends):
        for e in (a, b):
            reserved.setdefault(e[1], set()).add(n)
    used = {}                       # cell -> {wire: set of axes}
    order = sorted(range(len(wires)), key=lambda n: abs(ends[n][0][1][0] - ends[n][1][1][0]) + abs(ends[n][0][1][1] - ends[n][1][1][1]))
    paths = [None] * len(wires)
    for n in order:
        (p, s, sd), (q, t, td) = ends[n]
        heap, best, came = [(0, 0, s, sd)], {(s, sd): 0}, {}
        goal = None
        while heap:
            _, cost, c, d = heapq.heappop(heap)
            if cost > best.get((c, d), 1e9): continue
            if c == t: goal = (c, d); break
            for nd in ((1, 0), (-1, 0), (0, 1), (0, -1)):
                if nd == (-d[0], -d[1]): continue
                m = (c[0] + nd[0], c[1] + nd[1])
                if m in blocked or not (lo[0] <= m[0] <= hi[0] and lo[1] <= m[1] <= hi[1]): continue
                if reserved.get(m, {n}) - {n} and m != t: continue
                axis = 0 if nd[0] else 1
                here = used.get(m, {}); step = 1
                if any(axis in ax or len(ax) > 1 for ax in here.values()): continue
                if any(axis in ax for ax in used.get(c, {}).values()) : continue
                if here: step += 9
                for side in ((nd[1], nd[0]), (-nd[1], -nd[0])):
                    if any(axis in ax for ax in used.get((m[0] + side[0], m[1] + side[1]), {}).values()): step += .9
                    if (m[0] + side[0], m[1] + side[1]) in blocked: step += .6
                if nd != d:
                    step += 4
                    if used.get(c): continue        # never bend on top of another wire
                nc = cost + step
                if nc < best.get((m, nd), 1e9):
                    best[(m, nd)] = nc; came[(m, nd)] = (c, d)
                    heapq.heappush(heap, (nc + abs(m[0] - t[0]) + abs(m[1] - t[1]), nc, m, nd))
        if goal is None: raise RuntimeError(f"no route for {wires[n]}")
        cells = [goal[0]]; dirs = []
        while goal in came:
            dirs.append(goal[1]); goal = came[goal]; cells.append(goal[0])
        cells.reverse(); dirs.reverse()
        for i, c in enumerate(cells):
            ax = used.setdefault(c, {}).setdefault(n, set())
            for d in dirs[max(0, i - 1):i + 1]: ax.add(0 if d[0] else 1)
            if not dirs: ax.add(0 if sd[0] else 1)
        pts = [p] + [(i * G, j * G) for i, j in cells] + [q]
        # square off the short jogs next to the pins
        if abs(pts[0][0] - pts[1][0]) > .1 and abs(pts[0][1] - pts[1][1]) > .1: pts[1] = (pts[1][0], pts[1][1])
        out = [pts[0]]
        for i in range(1, len(pts) - 1):
            a, b, c = out[-1], pts[i], pts[i + 1]
            if abs((b[0] - a[0]) * (c[1] - b[1]) - (b[1] - a[1]) * (c[0] - b[0])) > .5: out.append(b)
        paths[n] = out + [pts[-1]]
    return paths


def draw(name, spec, wires, colors):
    parts = {k: place(k, *v) for k, v in spec.items()}
    for a, b in wires:
        for part, pin in (a, b):
            assert pin in parts[part]["pins"], f"{name}: {part} has no pin {pin}; it has {list(parts[part]['pins'])}"
    paths = route(parts, wires)
    xs = [x for p in parts.values() for x in (p["box"][0], p["box"][2])] + [x for p in paths for x, _ in p]
    ys = [y for p in parts.values() for y in (p["box"][1] - 14, p["box"][3])] + [y for p in paths for _, y in p]
    x, y, w, h = min(xs) - 14, min(ys) - 12, max(xs) - min(xs) + 28, max(ys) - min(ys) + 26
    out = []
    for n, (p, c) in enumerate(zip(paths, colors)):
        d = "M" + "L".join(f"{a:.1f} {b:.1f}" for a, b in p)
        out.append(f'<g class="w" data-a="{".".join(wires[n][0])}" data-b="{".".join(wires[n][1])}"><path d="{d}" stroke="#fff" stroke-width="8"/><path d="{d}" stroke="{c}" stroke-width="4"/>'
                   f'<circle cx="{p[0][0]:.1f}" cy="{p[0][1]:.1f}" r="4.5" fill="{c}"/><circle cx="{p[-1][0]:.1f}" cy="{p[-1][1]:.1f}" r="4.5" fill="{c}"/></g>')
    used = sorted({e for w in wires for e in w})
    dots = "".join(f'<circle class="pin" data-pin="{a}.{b}" cx="{parts[a]["pins"][b][0]:.1f}" cy="{parts[a]["pins"][b][1]:.1f}" r="6"/>' for a, b in used)
    return (f'<svg class="picture" xmlns="http://www.w3.org/2000/svg" viewBox="{x:.0f} {y:.0f} {w:.0f} {h:.0f}" role="img" aria-label="Picture of the wiring. The same connections are listed below.">'
            + '<g class="parts">' + "".join(p["svg"] for p in parts.values()) + '</g><g class="wires" fill="none" stroke-linejoin="round" stroke-linecap="round">' + "".join(out) + "</g><g class=\"pins\">" + dots + "</g></svg>")
