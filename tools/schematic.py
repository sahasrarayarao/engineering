"""Draws the schematic view with schemdraw (MIT). Every wire is a straight line from left to right."""
import re
import schemdraw
import schemdraw.elements as elm

schemdraw.use("svg")
schemdraw.svgconfig.text = "text"
INK, BOARD, RED = "#15264b", "#1f5fa8", "#d92b21"
PARTS = {"R": elm.Resistor, "LED": elm.LED, "SW": elm.Button, "TILT": elm.Switch, "BUZ": elm.Speaker, "C": elm.Capacitor, "M": elm.Motor, "NTC": elm.Thermistor, "LDR": elm.Photoresistor}


def part(spec):
    kind, _, label = spec.partition(":")
    return PARTS[kind], label


def height(link):
    e = " ".join(link[1])
    return 6.2 if "div" in e else 4.2 if link[0] == "@pot" else 1.75 if link[1] else 1.0


def end(d, sym, x, y, left):
    """Ground or supply symbol at the end of a wire."""
    if sym == "@gnd": d.add(elm.Ground().at((x, y)).color(INK))
    else: d.add(elm.Label().at((x + (-.32 if left else .32), y - .13)).label(sym[1:], loc="center", halign="right" if left else "left", fontsize=13, color=RED)); d.add(elm.Dot(open=True).at((x, y)).color(RED))


def draw(spec):
    """spec: box name, list of links, box name, list of links, ... A link is (left pin, parts in between, right pin).
    A pin that starts with @ is a symbol (@gnd, @+5V) instead of a pin."""
    names, stages = spec[::2], spec[1::2]
    d = schemdraw.Drawing(show=False)
    d.config(fontsize=13, font="Atkinson Hyperlegible, Verdana, sans-serif", color=INK, lw=2, unit=2.6)
    tops, total = [], []
    for links in stages:
        y, ys = 0, []
        for l in links:
            ys.append(y - height(l) / 2); y -= height(l)
        tops.append(ys); total.append(-y)
    # centre short stages against tall ones
    H = max(total)
    for k, ys in enumerate(tops):
        shift = (H - total[k]) / 2
        tops[k] = [y - shift for y in ys]
    x = 0
    for k, name in enumerate(names):
        pins_l = [(l[2], y) for l, y in zip(stages[k - 1], tops[k - 1]) if l[2] and not l[2].startswith("@")] if k else []
        pins_r = [(l[0], y) for l, y in zip(stages[k], tops[k]) if l[0] and not l[0].startswith("@")] if k < len(stages) else []
        if name:
            wl = max([len(p) for p, _ in pins_l] or [0]) * .22; wr = max([len(p) for p, _ in pins_r] or [0]) * .22
            lines = name.split("\n")
            w = max(wl + wr + max(len(t) for t in lines) * .27 + .9, 2.6)
            ys = [y for _, y in pins_l + pins_r]
            a, b = max(ys) + .75, min(ys) - .75
            d.add(elm.Rect(corner1=(x, b), corner2=(x + w, a), fill="#f1f6fc").theta(0).at((0, 0)).color(BOARD))
            cx = x + (w + wl - wr) / 2
            for i, t in enumerate(lines):
                d.add(elm.Label().at((cx, (a + b) / 2 - .15 + (len(lines) - 1) * .25 - i * .5)).label(t, loc="center", halign="center", fontsize=15, color=BOARD))
            for p, y in pins_l: d.add(elm.Label().at((x + .15, y - .13)).label(p, loc="center", halign="left", fontsize=12))
            for p, y in pins_r: d.add(elm.Label().at((x + w - .15, y - .13)).label(p, loc="center", halign="right", fontsize=12))
            x += w
        if k == len(stages): break
        links, ys = stages[k], tops[k]
        gap = max([len(l[1]) * 3.0 + .8 if l[1] and "div" not in l[1][0] else 5.2 if l[1] else 3.2 for l in links])
        if any(l[0] == "@pot" for l in links): gap = max(gap, 4.2)
        for (a, parts, b), y in zip(links, ys):
            x1 = x + gap
            if a == "@pot":
                px = x1 - 1.9
                p = d.add(elm.Potentiometer().at((px, y + 1.3)).down().length(2.6)); d.add(elm.Label().at((px - .4, y - .13)).label("10 kΩ", loc="center", halign="right", fontsize=12))
                d.add(elm.Line().at(p.tap).to((x1, p.tap[1])) if abs(p.tap[1] - y) < .01 else elm.Wire("-|").at(p.tap).to((x1, y)))
                end(d, "@+5V", px, y + 1.3, True); end(d, "@gnd", px, y - 1.3, True); continue
            if parts and parts[0].startswith("div"):
                up, low = parts[0][4:].split("|")
                nx = x + 1.6
                d.add(elm.Line().at((x, y)).to((nx, y))); d.add(elm.Dot().at((nx, y)))
                for s, p, q in ((up, (nx, y + 2.4), (nx, y)), (low, (nx, y), (nx, y - 2.4))):
                    E, label = part(s)
                    d.add(E().at(p).to(q)); d.add(elm.Label().at((nx + .5, (p[1] + q[1]) / 2 - .13)).label(label, loc="center", halign="left", fontsize=12))
                end(d, "@+5V", nx, y + 2.4, False); end(d, "@gnd", nx, y - 2.4, False); continue
            s, e = x, x1
            if a and a.startswith("@"): s = x1 - 1.3 if not parts else x + .5; end(d, a, s, y, True)
            if b.startswith("@"): e = x + 1.3 if not parts else x1 - .2; end(d, b, e, y, False)
            if not parts:
                d.add(elm.Line().at((s, y)).to((e, y)))
            else:
                step = (e - s) / len(parts); at = s
                for q in parts:
                    E, label = part(q)
                    if E is elm.Speaker:
                        d.add(elm.Line().at((at, y)).to((at + step / 2 - .55, y))); d.add(elm.Line().at((at + step / 2 + .55, y)).to((at + step, y)))
                        d.add(elm.Rect(corner1=(at + step / 2 - .55, y - .4), corner2=(at + step / 2 + .55, y + .4), fill="#fff").theta(0).at((0, 0)).color(INK))
                        d.add(elm.Label().at((at + step / 2, y - .13)).label("buzz", loc="center", halign="center", fontsize=12))
                        d.add(elm.Label().at((at + step / 2, y + .6)).label(label, loc="center", halign="center", fontsize=12))
                    else:
                        o = E().at((at, y)).to((at + step, y))
                        o.label(label, loc="bottom" if E is elm.LED else "top", fontsize=12); d.add(o)
                    at += step
        x += gap
    svg = d.get_imagedata("svg").decode("utf-8")
    svg = svg[svg.index("<svg"):]
    w, h = re.search(r'width="([\d.]+)pt"', svg), re.search(r'height="([\d.]+)pt"', svg)
    head = re.search(r"<svg[^>]*>", svg)[0]
    box = re.search(r'viewBox="[^"]*"', head)[0]
    return svg.replace(head, f'<svg class="schematic" xmlns="http://www.w3.org/2000/svg" {box} width="{float(w[1]) * 1.15:.0f}" role="img" aria-label="Schematic of the same circuit">', 1)
