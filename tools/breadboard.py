"""Draws the build pictures of a step-by-step guide: one drawing, with each part tagged with the steps it is there for.

The board matches the kit's: number 1 on the left, row a at the bottom, rails "- +" at the top and "- +" at the bottom.
A guide (src/guides/*.json) lists what to draw under "board":
  {"kind": "wire", "id": "speed", "name": "blue wire", "from": "a27", "to": "uno.5", "color": "blue", "loose": [560, 440]}
Each end of a wire is its own step: "speed-1" puts the first end in "from", and "speed-2" puts the other end in "to".
Until then the other end lies at "loose". A motor wire has only step 2, because its first end is already joined.
Holes are row + number. "-23" and "+28" are holes in the bottom rails, "^+20" is one in the top rails.
A wire that must go around something has "via": two bend points.
"step" is where the piece first appears. "until" is the first step where it is gone again. "n" is the number on its badge.
"""
import html
import picture

P, ROWS = 20, {r: y for r, y in zip("jihgfedcba", (90, 110, 130, 150, 170, 226, 246, 266, 286, 306))}
RAILS = {"^-": 30, "^+": 50, "-": 346, "+": 366}
UNO, MOTOR = (170, 486), (770, 540)
INK = "#15264b"
COLORS = dict(red="#d92b21", black="#22262d", orange="#e8731a", green="#1c8f4d", blue="#2f6fe0", yellow="#d9a400", gray="#7d8696")
esc = html.escape
col = lambda c: 40 + int(c) * P
_uno = picture.make("uno")


def spot(name):
    if name.startswith("uno."):
        x, y = _uno["pins"][name[4:]]
        return UNO[0] + x, UNO[1] + y
    if name.startswith("motor."):
        return MOTOR[0], MOTOR[1] + (18 if name.endswith("red") else 42)
    for key in ("^-", "^+", "-", "+"):
        if name.startswith(key):
            return col(name[len(key):]), RAILS[key]
    return col(name[1:]), ROWS[name[0]]


def places(pieces):
    """What assets/check.js needs to judge a photo: the plan, and where each hole is in the drawing."""
    return dict(wires=[{k: w[k] for k in ("id", "name", "color", "from", "to", "also") if k in w} for w in pieces if w["kind"] == "wire"],
                rows=ROWS, rails=RAILS, uno={k: [round(v) for v in spot("uno." + k)] for k in _uno["pins"]})


def text(x, y, s, size=12, fill=INK, anchor="middle", extra=""):
    return picture.text(x, y, s, size, fill, anchor, extra)


def base():
    s = f'<path d="M24 10H790l-8 40 9 45-10 50 9 55-9 50 9 50-9 48 8 40H24a6 6 0 0 1-6-6V16a6 6 0 0 1 6-6Z" fill="#f6f5f0" stroke="{INK}" stroke-width="2"/>'
    s += '<rect x="19" y="189" width="764" height="18" fill="#dcdcd6"/>'
    for y, c in ((20, "#1f5fa8"), (61, "#d92b21"), (335, "#1f5fa8"), (377, "#d92b21")):
        s += f'<path d="M52 {y}H776" stroke="{c}" stroke-width="2.5"/>'
    dots = "".join(f"M{col(c)-3} {y-3}h6v6h-6z" for c in range(1, 37) for y in ROWS.values())
    dots += "".join(f"M{col(c)-3} {y-3}h6v6h-6z" for c in range(2, 37) if c % 6 for y in RAILS.values())
    s += f'<path d="{dots}" fill="#3a4150"/>'
    for r, y in ROWS.items():
        s += text(772, y + 4, r, 12, "#4b5b7a")
    for y in RAILS.values():
        s += text(772, y + 5, "−" if y in (30, 346) else "+", 17, "#1f5fa8" if y in (30, 346) else "#d92b21", extra='font-weight="700"')
    for c in range(5, 36, 5):
        s += text(col(c), 76, str(c), 12, "#4b5b7a") + text(col(c), 326, str(c), 12, "#4b5b7a")
    return s


def uno():
    return f'<g transform="translate({UNO[0]} {UNO[1]})">{_uno["svg"].replace("ARDUINO", "ELEGOO").replace(">UNO<", ">UNO R3<")}</g>'


def power():
    """Sahasra's ELEGOO module, drawn from her photo and ELEGOO's lesson 2.19: on both rows 5V is the end nearest the UNO."""
    def row(y):     # four pins; the white cap covers the two marked 5V
        pin = lambda k: f'<rect x="106" y="{y + 7 + 18 * k}" width="8" height="8" fill="#c79a3b"/>'
        return (f'<rect x="99" y="{y}" width="22" height="76" rx="3" fill="#aab3c0" stroke="#000"/>' + pin(0) + pin(1)
                + f'<rect x="96" y="{y + 38}" width="28" height="40" rx="4" fill="#fff" stroke="#5c6b85" stroke-width="2.5"/><path d="M110 {y + 47}v22" stroke="#aab3c0" stroke-width="5"/>'
                + text(91, y + 15, "3.3V", 11, "#cfd6e2", "end") + text(91, y + 36, "OFF", 11, "#cfd6e2", "end") + text(91, y + 64, "5V", 15, "#fff", "end", 'font-weight="700"'))
    pins = "".join(f'<rect x="129" y="{y-5}" width="10" height="10" fill="#c9ced6"/>' + text(150, y + 5, "−" if y in (30, 346) else "+", 15, "#fff", extra='font-weight="700"') for y in RAILS.values())
    chips = "".join(f'<rect x="58" y="{y}" width="34" height="24" fill="#111" stroke="#5c6b85"/><path d="M92 {y + 5}h12m-12 7h12m-12 7h12" stroke="#c9ced6" stroke-width="3"/>' for y in (112, 146))
    head = '<rect x="40" y="228" width="72" height="34" rx="2" fill="#e6e9ef"/>' + "".join(f'<rect x="{46 + 17 * i}" y="{y}" width="7" height="7" fill="#c79a3b"/>' for i in range(4) for y in (233, 249))
    return (f'<path d="M-66 14H146l14 12v38l-12 14v240l12 14v38l-14 14H-66z" fill="#22262d" stroke="{INK}" stroke-width="2"/>' + text(-22, 40, "ELEGOO", 14, "#fff", extra='font-weight="700"')
            + f'<rect x="-84" y="56" width="78" height="84" rx="3" fill="#b9c0cb" stroke="{INK}" stroke-width="2"/>' + text(-45, 103, "USB", 13)
            + '<circle cx="-44" cy="176" r="8" fill="#3f5a48" stroke="#8d95a3" stroke-width="1.5"/>' + text(-44, 203, "light", 12, "#fff") + text(56, 202, "Power module", 13, "#fff", extra='font-weight="700"')
            + f'<rect x="-68" y="216" width="50" height="50" rx="3" fill="#8d95a3" stroke="#000" stroke-width="2"/><rect x="-54" y="230" width="22" height="22" rx="2" fill="#fff" stroke="{INK}" stroke-width="1.5"/>' + text(9, 246, "on / off", 12, "#fff")
            + '<rect x="-84" y="278" width="90" height="64" rx="4" fill="#0e1013" stroke="#5c6b85" stroke-width="2"/>' + text(-40, 315, "9 V in", 13, "#fff") + chips + head + row(20) + row(288) + pins)


def plug():
    line = "M-190 440C-190 330-180 309-128 309"
    return (f'<path d="{line}" fill="none" stroke="#8d95a3" stroke-width="11"/><path d="{line}" fill="none" stroke="#fff" stroke-width="7"/><rect x="-136" y="294" width="56" height="30" rx="6" fill="#fff" stroke="{INK}" stroke-width="2"/>'
            + text(-150, 462, "9 V adapter", 14, extra='font-weight="700"') + '<circle cx="-44" cy="176" r="16" fill="#39e06a" opacity=".45"/><circle cx="-44" cy="176" r="8" fill="#39e06a"/>')


def usb():
    x, y = UNO
    return f'<path d="M-60 {y+150}C-20 {y+60} 40 {y+65} {x-30} {y+65}" fill="none" stroke="#5f8fcf" stroke-width="10"/><rect x="{x-46}" y="{y+45}" width="52" height="40" rx="4" fill="#5f8fcf" stroke="{INK}" stroke-width="2"/>' + text(-40, y + 176, "USB to computer", 14, extra='font-weight="700"')


def computer():
    t = lambda x, y, s, size=12, fill=INK, **k: text(x, y, s, size, fill, **k)
    return (f'<rect x="-200" y="672" width="222" height="124" rx="8" fill="#fff" stroke="{INK}" stroke-width="2.5"/><path d="M-200 692v-12a8 8 0 0 1 8-8H14a8 8 0 0 1 8 8v12z" fill="#17777c"/>' + t(-89, 687, "Arduino IDE", 12, "#fff", extra='font-weight="700"')
            + '<circle cx="-178" cy="710" r="10" fill="#17777c"/><path d="M-183 710l4 4 7-8" fill="none" stroke="#fff" stroke-width="2.5"/><circle cx="-145" cy="710" r="10" fill="#17777c"/><path d="M-151 710h10m-4-4l4 4-4 4" fill="none" stroke="#fff" stroke-width="2.5"/>'
            + f'<rect x="-116" y="700" width="126" height="20" rx="3" fill="#fff" stroke="{INK}"/>' + t(-53, 714, "Arduino UNO", 12)
            + '<rect x="-190" y="731" width="202" height="56" rx="3" fill="#eef3f8"/>' + t(-89, 764, "your code goes here", 13))


def monitor():
    return (f'<rect x="26" y="697" width="106" height="93" rx="4" fill="#fff" stroke="{INK}" stroke-width="2"/>' + text(79, 713, "Serial Monitor", 12, extra='font-weight="700"')
            + "".join(text(79, y, s, 13) for y, s in ((734, "80"), (752, "85"), (770, "90"))) + text(79, 785, "9600", 10))


def points(at, n, view, spots):
    """The number of one instruction, next to each place it talks about. assets/guide.js lights it up when the instruction is tapped."""
    r, out = max(9, min(24, view[2] * .025)), ""
    for x, y, w, h, side in spots:
        cx = x if "l" in side else x + w if "r" in side else x + w / 2
        cy = y if "t" in side else y + h if "b" in side else y + h / 2
        if side in "tb": cy += r * (.7 if side == "b" else -.7)
        if side in "lr": cx += r * (.7 if side == "r" else -.7)
        cx, cy = max(view[0] + r + 3, min(view[0] + view[2] - r - 3, cx)), max(view[1] + r + 3, min(view[1] + view[3] - r - 3, cy))
        out += (f'<rect class="halo" x="{x:.0f}" y="{y:.0f}" width="{w:.0f}" height="{h:.0f}" rx="{r * .6:.0f}" fill="#ffc928" fill-opacity=".28" stroke="#d92b21" stroke-width="{r * .32:.1f}"/>'
                f'<g class="dot"><circle cx="{cx:.0f}" cy="{cy:.0f}" r="{r:.1f}" fill="#ffc928" stroke="{INK}" stroke-width="{r * .17:.1f}"/>' + text(round(cx), round(cy + r * .42), str(n), round(r * 1.2), extra='font-weight="700"') + "</g>")
    return f'<g class="point" data-at="{at}" data-n="{n}">{out}</g>'


def wire_spots(name, view):
    """The two instructions of a wire step: 1 is the hole itself, 2 is how to find it."""
    (x, y), on_uno, rail = spot(name), name.startswith("uno."), name[0] in "^+-"
    side = ("r" if name.startswith("uno.GND") else "l") if on_uno else "l" if name[0] == "j" or (rail and x > 400) else "r"
    one = [[x - 15, y - 15, 30, 30, side]]
    if rail: return one, [[view[0] + 12, y - 11, view[2] - 24, 22, "bl"]]
    if on_uno: return one, [[x - 20, y + 19, 40, 24, "r"]]
    top = y < 200
    return one, [[x - 17, 58 if top else 314, 34, 28, "r"], [max(view[0], 26) + 3, y - 14, 62, 28, "l" if view[0] < 10 else "b"]]


def chip(c, label="L293D"):
    x0, x1 = col(c) - 9, col(c + 7) + 9
    legs = "".join(f'<rect x="{col(c+i)-3}" y="{y}" width="6" height="12" fill="#b9c0cb"/>' for i in range(8) for y in (166, 219))
    return (legs + f'<rect x="{x0}" y="177" width="{x1-x0}" height="43" rx="3" fill="#2b2f36" stroke="#000"/><path d="M{x0} 189a10 10 0 0 1 0 20z" fill="#ffc928"/>'
            + text((x0 + x1) / 2 + 4, 203, label, 14, "#fff", extra='font-weight="700"') + text(col(c) + 9, 216, "1", 10, "#ffc928") + text(col(c + 7), 216, "8", 10, "#fff") + text(col(c) + 9, 188, "16", 10, "#fff") + text(col(c + 7), 188, "9", 10, "#fff"))


def motor():
    x, y = MOTOR
    return (f'<rect x="{x}" y="{y}" width="70" height="60" rx="8" fill="#b9c0cb" stroke="{INK}" stroke-width="2"/>' + text(x + 36, y + 35, "motor", 13)
            + f'<rect x="{x+70}" y="{y+26}" width="26" height="7" fill="#8d95a3" stroke="{INK}"/>')


def fan():
    x, y = MOTOR[0] + 100, MOTOR[1] + 30
    blades = "".join(f'<ellipse cy="-24" rx="12" ry="23" transform="rotate({a})"/>' for a in (0, 120, 240))
    return f'<g transform="translate({x} {y})"><circle r="50" fill="#ffc928" opacity=".14"/><g class="fan" fill="#ffc928" stroke="{INK}" stroke-width="2">{blades}<circle r="9" fill="#f08a24"/></g></g>'


def wire(w):
    (ax, ay), (bx, by) = spot(w["from"]), spot(w["to"])
    c, short = COLORS[w["color"]], abs(ay - by) < 90 and abs(ax - bx) < 60
    if "via" in w:                  # two bend points, to go around something
        (px, py), (qx, qy) = w["via"]
        d, mid = f"M{ax:.0f} {ay}C{px} {py} {qx} {qy} {bx:.0f} {by}", (px, py)
    elif short:                     # a small hop, bowed sideways so it can be seen
        k = w.get("bow", 16)
        d, mid = f"M{ax:.0f} {ay}C{ax+k:.0f} {ay} {bx+k:.0f} {by} {bx:.0f} {by}", ((ax + bx) / 2 + k * .75, (ay + by) / 2)
    elif w["from"].startswith("motor."):
        d, mid = f"M{ax:.0f} {ay}C{ax-90:.0f} {ay:.0f} {bx:.0f} {ay-60:.0f} {bx:.0f} {by:.0f}", None
    else:
        my = (ay + by) / 2
        d, mid = f"M{ax:.0f} {ay:.0f}C{ax:.0f} {my:.0f} {bx:.0f} {my:.0f} {bx:.0f} {by:.0f}", ((ax + bx) / 2, my)
    if "t" in w:                    # slide the badge along the wire: 0 is the first end, 1 the other
        n, t = [float(v) for v in d[1:].replace("C", " ").split()], w["t"]
        mid = tuple((1-t)**3*n[i] + 3*(1-t)**2*t*n[i+2] + 3*(1-t)*t*t*n[i+4] + t**3*n[i+6] for i in (0, 1))
    ends = "".join(f'<circle cx="{x:.0f}" cy="{y:.0f}" r="5.5" fill="{c}" stroke="#fff" stroke-width="1.5"/>' for x, y in ((ax, ay), (bx, by)))
    s = f'<path d="{d}" class="edge" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/><path d="{d}" class="run" pathLength="1" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/>' + ends
    return s, mid


def short(name):
    """What to call a hole on the big tag."""
    if name.startswith("uno."): return "GND" if "GND" in name else "pin " + name[4:]
    return ("red line" if "+" in name else "blue line") if name[0] in "^+-" else name


def loose(w):
    """A wire with only its first end in place. The other end lies on the table."""
    (ax, ay), (bx, by) = spot(w["from"]), w["loose"]
    c, up = COLORS[w["color"]], -1 if by < ay else 1
    d = f"M{ax:.0f} {ay:.0f}C{ax:.0f} {ay + up * 50:.0f} {bx} {by - up * 70} {bx} {by}"
    return (f'<path d="{d}" class="edge" fill="none" stroke="#fff" stroke-width="10" stroke-linecap="round"/><path d="{d}" class="run" pathLength="1" fill="none" stroke="{c}" stroke-width="6" stroke-linecap="round"/>'
            f'<circle cx="{ax:.0f}" cy="{ay:.0f}" r="5.5" fill="{c}" stroke="#fff" stroke-width="1.5"/>'
            f'<path d="M{bx} {by}v{up * 38}" stroke="#8d95a3" stroke-width="3.5"/><rect x="{bx - 6}" y="{by if up > 0 else by - 26}" width="12" height="26" rx="2" fill="#22262d" stroke="#fff"/>')


def box(points, pad, least=(360, 280)):
    """A picture frame that holds all the points."""
    xs, ys = zip(*points)
    w, h = max(max(xs) - min(xs) + 2 * pad, least[0]), max(max(ys) - min(ys) + 2 * pad, least[1])
    return [round((min(xs) + max(xs) - w) / 2), round((min(ys) + max(ys) - h) / 2), round(w), round(h)]


def frame(w, end):
    a, b = spot(w["from"]), spot(w["to"])
    if end == 2 and w["to"].startswith("uno."): return [round(b[0]) - 140, round(b[1]) - 105, 260, 190]     # pins are tiny, so go close
    if end == 1: return box([a, w["loose"]], 90)
    return box([a, b] + ([w["loose"]] if w["from"].startswith("motor.") else []) + [(q[0] + 40, q[1]) for q in w.get("via", [])[1:]] + ([(b[0] + 135, b[1])] if w["to"][0] in "+-" else []), 95)


def target(name, view):
    """Shows exactly one hole: its number, its row or line, a ring around it and a big arrow with its name."""
    (x, y), on_uno, rail = spot(name), name.startswith("uno."), name[0] in "^+-"
    s, tag = "", lambda cx, cy, words, w, h=22, size=15: f'<rect x="{cx - w / 2:.0f}" y="{cy - h / 2:.0f}" width="{w}" height="{h}" rx="5" fill="#ffc928" stroke="{INK}" stroke-width="1.5"/>' + text(cx, cy + size * .36, words, size, extra='font-weight="700"')
    left = max(view[0], 26)
    if rail:
        s += f'<rect x="52" y="{y - 9}" width="724" height="18" fill="{"#d92b21" if "+" in name else "#1f5fa8"}" opacity=".25"/>'
    elif on_uno:
        pin = short(name).replace("pin ", "")
        s += tag(x, y + 31, ("~" if pin in "35" else "") + pin, 34 if pin == "GND" else 22, 18, 13)
    else:
        top = y < 200
        s += f'<rect x="{x - 9}" y="{80 if top else 216}" width="18" height="100" rx="4" fill="#ffc928" opacity=".5"/><rect x="{left}" y="{y - 9}" width="{772 - left}" height="18" fill="#ffc928" opacity=".32"/>'
        s += tag(x, 72 if top else 328, name[1:], 28) + tag(left + 34, y, "row " + name[0], 56)
    dx, dy = (-62, -50) if on_uno else (72, 58) if name[0] == "j" or (rail and x > 400) else (-72, -58)
    if name.startswith("uno.GND"): dx = -dx
    k = 17 / (dx * dx + dy * dy) ** .5
    hx, hy, words = x + dx * k, y + dy * k, short(name)
    a = __import__("math").degrees(__import__("math").atan2(-dy, -dx))
    s += f'<circle cx="{x:.0f}" cy="{y:.0f}" r="12" fill="none" stroke="#fff" stroke-width="7"/><circle class="aim" cx="{x:.0f}" cy="{y:.0f}" r="12" fill="none" stroke="#d92b21" stroke-width="4"/>'
    for c, w in (("#fff", 13), ("#d92b21", 7)):
        s += f'<path d="M{x + dx:.0f} {y + dy:.0f}L{x + dx * k * 1.7:.0f} {y + dy * k * 1.7:.0f}" stroke="{c}" stroke-width="{w}"/>'
    s += f'<path d="M0 0l-19-11v22z" transform="translate({hx:.1f} {hy:.1f}) rotate({a:.1f})" fill="#d92b21" stroke="#fff" stroke-width="1.5"/>'
    w = 22 + 12.5 * len(words)
    cx = x + dx + (w / 2 - 14) * (1 if dx > 0 else -1)
    return s + f'<rect x="{cx - w / 2:.0f}" y="{y + dy - 18:.0f}" width="{w:.0f}" height="36" rx="9" fill="#d92b21" stroke="#fff" stroke-width="2.5"/>' + text(cx, y + dy + 8, words, 22, "#fff", extra='font-weight="700"')


def label(name):
    (x, y), on_uno = spot(name), name.startswith("uno.")
    if name[0] in "^+-" or name.startswith("motor."): return ""
    s = name[4:].split(".")[0] if on_uno else name[1:]
    w, y = (32 if s == "GND" else 14 if len(s) == 1 else 19), y + (25 if on_uno else 20 if name[0] == "j" else -20)
    return f'<rect x="{x-w/2:.1f}" y="{y-10:.1f}" width="{w}" height="20" rx="4" fill="#ffc928" stroke="{INK}"/>' + text(x, y + 5, s, 13, extra='font-weight="700"')


def ring(x, y, w, h):
    return f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="12" fill="none" stroke="#d92b21" stroke-width="5" stroke-dasharray="12 8"/>'


def draw(pieces, steps, guide=()):
    out, badges = [], []
    order = {s: n for n, s in enumerate(steps)}
    for p in pieces:
        if "loose" in p:            # one end at a time
            two = order[p["id"] + "-2"]
            one = order[p["id"] + "-1"] if p["id"] + "-1" in order else order["motor-place"]
            out.append(f'<g class="piece" data-from="{one}" data-until="{two}" data-swap>{loose(p)}</g><g class="piece" data-from="{two}" data-until="99">{wire(p)[0]}</g>')
            if p["id"] + "-1" in order: badges.append(f'<g class="target" data-at="{one}">{target(p["from"], frame(p, 1))}</g>')
            badges.append(f'<g class="target" data-at="{two}">{target(p["to"], frame(p, 2))}</g>')
            continue
        kind, mid = p["kind"], p.get("at")
        if kind == "wire": s, mid = wire(p)
        elif kind == "chip": s = chip(p["col"])
        elif kind == "ring": s = ring(*p["box"])
        elif kind == "fan": s = fan()
        else: s = dict(board=base, uno=uno, power=power, plug=plug, usb=usb, motor=motor, computer=computer, monitor=monitor)[kind]()
        tag = f'data-from="{order[p["step"]]}" data-until="{order[p["until"]] if "until" in p else 99}"'
        out.append(f'<g class="piece" {tag}>{s}</g>')
        if p.get("n"):
            x, y = mid
            if kind == "wire":      # name both ends, so nobody has to count holes
                badges += [f'<g class="badge" data-at="{order[p["step"]]}">{label(p[e])}</g>' for e in ("from", "to")]
            badges.append(f'<g class="badge" data-at="{order[p["step"]]}"><circle cx="{x:.0f}" cy="{y:.0f}" r="13" fill="#ffc928" stroke="{INK}" stroke-width="2.5"/>' + text(x, y + 6, str(p["n"]), 16, extra='font-weight="700"') + "</g>")
    for at, s in enumerate(guide):
        if "view" not in s: continue
        for n, spots in enumerate(s["spots"], 1):
            here = [[UNO[0], UNO[1], _uno["w"], _uno["h"], "tl"] if q == "UNO" else q for q in spots if q == "UNO" or not isinstance(q, str)]
            if here: badges.append(points(at, n, s["view"], here))
    return f'<svg class="build" xmlns="http://www.w3.org/2000/svg" viewBox="-210 0 1140 800" role="img" aria-label="Picture of the build so far">{"".join(out + badges)}</svg>'


def which_red_line():
    """Two big pictures of one wire: the wrong red line, then the right one. Other wires are left out so it is easy to see."""
    def panel(good):
        c = "#1c8f4d" if good else "#d92b21"
        end = "+22" if good else "^+22"
        w = dict(color="red", to=end, **{"from": "j27"}, **(dict(via=[[440, 90], [480, 170]]) if good else dict(via=[[560, 76], [510, 100]])))
        x, y = spot(end)
        tag = lambda x, y, s, w, f="#ffc928", ink=INK: f'<rect x="{x}" y="{y}" width="{w}" height="30" rx="8" fill="{f}" stroke="{INK}" stroke-width="2"/>' + text(x + w / 2, y + 21, s, 17, ink, extra='font-weight="700"')
        mark = (f'<circle cx="{x}" cy="{y}" r="17" fill="none" stroke="{c}" stroke-width="5"/><circle cx="{x-42}" cy="{y}" r="17" fill="{c}"/>'
                + (f'<path d="M{x-50} {y}l6 7 11-14" fill="none" stroke="#fff" stroke-width="4.5"/>' if good else f'<path d="M{x-49} {y-7}l14 14m0-14l-14 14" stroke="#fff" stroke-width="4.5"/>'))
        glow = f'<path d="M52 {377 if good else 61}H776" stroke="{c}" stroke-width="12" opacity=".28"/>'
        words = "Right: the red line nearest the UNO" if good else "Wrong: the far red line"
        return (f'<figure><svg xmlns="http://www.w3.org/2000/svg" viewBox="372 -46 396 494" role="img" aria-label="{words}. The other end of the wire is in j27."><g>{base()}</g>'
                + glow + chip(27) + wire(w)[0] + mark + f'<circle cx="{col(27)}" cy="90" r="17" fill="none" stroke="#1c8f4d" stroke-width="5"/>' + tag(606, 75, "j27: stays here", 146)
                + text(570, -18, "Far side", 18, extra='font-weight="700"') + tag(440, 402, "UNO is on this side", 260, "#2f6fe0", "#fff")
                + f'</svg><figcaption><b style="color:{c}">{"✓" if good else "✗"} {words}</b></figcaption></figure>')
    return f'<div class="pair">{panel(False)}{panel(True)}</div>'
