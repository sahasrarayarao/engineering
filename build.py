"""Builds the idea, component, concept, project and dictionary pages from the text files in src/.

Edit a file in src/, then run:  python build.py
The wiring pictures are in diagrams/. To change one, edit tools/circuits.py and run:  python tools/draw.py
Progress is not stored here. It comes live from the Google Sheet (see assets/progress.js).
"""
import html, json, pathlib, re, sys

sys.path.insert(0, str(pathlib.Path(__file__).parent / "tools"))
import picture

ROOT = pathlib.Path(__file__).parent
SHEET = "https://docs.google.com/spreadsheets/d/1e1aH-qq_ESuJkd9uaeWCQbaR0iv05I4WpANnTMfriVQ/edit"
KIT = "https://elegoo-downloads.oss-us-west-1.aliyuncs.com/tutorials/STEM%20Kits/ELEGOO%20The%20Most%20Complete%20Starter%20Kit%20for%20UNO%20V1.0.2021.05.13.zip"
LEVELS = {1: "Light, sound and switches", 2: "Sense the world", 3: "Numbers, screens and angles",
          4: "Motors, displays and signals", 5: "Smarter parts, joined together", 6: "Questions of her own"}
esc = html.escape


def blocks(name, head):
    out = []
    for line in (ROOT / "src" / name).read_text(encoding="utf-8").splitlines():
        if not line.strip() or line.startswith("#"):
            continue
        if line.startswith("= "):
            out.append(dict(zip(head, [p.strip() for p in line[2:].split("|")])))
        elif line.startswith("    "):
            out[-1]["code"] += line[4:] + "\n"
        else:
            key, value = line.split(":", 1)
            out[-1][key.strip()] = value.strip()
    return out


ideas = blocks("ideas.txt", ["id", "level", "guide", "title"])
concepts = blocks("concepts.txt", ["id", "title"])
components = blocks("components.txt", ["id", "title", "group", "art"])
split = lambda text: [x.strip() for x in text.split(";") if x.strip()]
by_component = {c["id"]: c for c in components}
by_art = {c["art"]: c["id"] for c in components if c["art"]}
by_art.update({"led-green": "led", "r1k": "resistor", "r10k": "resistor", "buzzer": ""})
for c in components:
    c["names"], c["concepts"] = split(c["names"]), split(c["concepts"])
wiring = json.loads((ROOT / "diagrams/wires.json").read_text(encoding="utf-8"))
by_concept = {c["id"]: c for c in concepts}
for c in components:
    for u in c["concepts"]:
        assert u in by_concept, f"{c['id']} uses unknown concept {u}"
for i in ideas:
    i["uses"] = [u.strip() for u in i["uses"].split(";")]
    for u in i["uses"]:
        assert u in by_concept, f"{i['id']} uses unknown concept {u}"

notes = []
for line in (ROOT / "src/notes.txt").read_text(encoding="utf-8").splitlines():
    if line.strip() and not line.startswith("#"):
        names, concept, meaning = [p.strip() for p in line.split("|", 2)]
        names = [n.strip() for n in names.split(";")]
        assert not concept or concept in by_concept, f"{names[0]}: unknown concept {concept}"
        notes.append(dict(names=names, concept=concept, meaning=meaning,
                          slug=re.sub(r"[^a-z0-9]+", "-", names[0].lower()).strip("-")))
# Every component is a dictionary word too.
known = {n.lower(): note for note in notes for n in note["names"]}
for c in components:
    found = [known[n.lower()] for n in c["names"] if n.lower() in known]
    for note in found:
        note.setdefault("component", c["id"])
    fresh = [n for n in c["names"] if n.lower() not in known]
    if not found:
        notes.append(dict(names=fresh, concept=c["concepts"][0], meaning=c["one"], slug=c["id"], component=c["id"]))
    else:
        found[0]["names"] = found[0]["names"] + fresh
spelling = {n: note for note in notes for n in note["names"]}
# Short capital names such as LOW or CS must match exactly; ordinary words match in any case.
exact = {n for n in spelling if re.search(r"[A-Z]{2}|µ|_", n) or n in ("mA", "Hz")}
pattern = re.compile(r"(?<![\w-])(" + "|".join(
    (re.escape(n) if n in exact else f"(?i:{re.escape(n)})") for n in sorted(spelling, key=len, reverse=True)) + r")(?![\w-])")
lower = {n.lower(): note for n, note in spelling.items() if n not in exact}


class Text:
    """Escapes text and links the first mention of each technical word on a page."""
    def __init__(self, root):
        self.root, self.seen = root, set()

    def __call__(self, text):
        out, pos = [], 0
        for m in pattern.finditer(text):
            note = spelling.get(m[0]) or lower.get(m[0].lower())
            if not note or note["slug"] in self.seen:
                continue
            self.seen.add(note["slug"])
            more = f"{self.root}/concepts/{note['concept']}.html" if note["concept"] else ""
            part = f"{self.root}/components/{note['component']}.html" if note.get("component") else ""
            out += [esc(text[pos:m.start()]), f'<a class="term" href="{self.root}/dictionary.html#{note["slug"]}" '
                    f'data-note="{esc(note["meaning"])}" data-more="{more}" data-part="{part}">{esc(m[0])}</a>']
            pos = m.end()
        return "".join(out) + esc(text[pos:])


def link_parts(text, root):
    """Links the name of each component straight to its page."""
    out, pos = [], 0
    for m in part_pattern.finditer(text):
        out += [esc(text[pos:m.start()]), f'<a href="{root}/components/{part_names[m[0].lower()]}.html">{esc(m[0])}</a>']
        pos = m.end()
    return "".join(out) + esc(text[pos:])


part_names = {n.lower(): c["id"] for c in components for n in c["names"]}
part_names.update({"button": "push-button", "motor": "dc-motor", "ultrasonic sensor": "hc-sr04", "usb cable": "uno", "card and key tag": "rc522", "red led": "led", "coin battery": "ds1307"})
part_pattern = re.compile(r"(?<![\w-])(" + "|".join(re.escape(n) for n in sorted(part_names, key=len, reverse=True)) + r")(?![\w-])", re.I)
for i in ideas:
    i["components"] = list(dict.fromkeys(part_names[m[0].lower()] for m in part_pattern.finditer(i["parts"])))
    if "uno" not in i["components"]:
        i["components"].insert(0, "uno")
    if "same circuit" in i["parts"]:
        i["components"] += next(x["components"] for x in ideas if x["id"] == "shift")[1:]


def svg(name):
    return (ROOT / "diagrams" / f"{name}.svg").read_text(encoding="utf-8")


def bench(i):
    """The touchable wiring picture, the list of wires and the schematic."""
    w, out = wiring[i["id"]], ""
    if (ROOT / "diagrams" / f"{i['id']}-picture.svg").exists():
        # The active and passive buzzers look the same, so the idea decides which page to open.
        buzz = i["id"] if "buzzer" in i["id"] else ""
        parts = {}
        for key, kind in w["parts"].items():
            c = by_art.get(kind) or (buzz if kind == "buzzer" else "jumper-wires" if kind == "laptop" else "breadboard" if kind.startswith("rail") else "resistor")
            name = key.replace("_", " ")
            title = by_component[c]["title"]
            if kind.startswith("rail"):
                parts[key] = dict(title="The +5V rail" if "+" in kind else "The GND rail", about="Every hole along it is connected, so use any hole you like.", page=c)
            elif kind == "laptop":
                parts[key] = dict(title="Your computer", about="The USB cable carries power to the UNO and text both ways.", page="")
            elif kind == "rx":
                parts[key] = dict(title="The mystery part", about="You don't know its value. Finding it is the project.", page=c)
            else:
                parts[key] = dict(title=title if kind not in ("r220", "r1k", "r10k") else {"r220": "220 Ω resistor", "r1k": "1 kΩ resistor", "r10k": "10 kΩ resistor"}[kind], about=by_component[c]["one"], page=c)
        data = json.dumps(dict(wires=w["wires"], parts=parts, pins=w["pins"]), ensure_ascii=False).replace("</", "<\\/")
        steps = "".join(f'<li><button type="button" data-wire="{n}">{esc(s)}</button></li>' for n, s in enumerate(w["wires"]))
        out = f'''<div class="lab" data-bench="{i["id"]}"><div class="view">{svg(i["id"] + "-picture")}</div>
<details><summary>All {len(w["wires"])} wires, in order</summary><ol class="steps">{steps}</ol></details>
<script type="application/json">{data}</script></div>
'''
    sch = [n for n in ("", "-2") if (ROOT / "diagrams" / f"{i['id']}-schematic{n}.svg").exists()]
    if sch:
        intro = ("The plan as blocks. Which parts and pins go in each block is your design." if not out else
                 "The same circuit as engineers draw it. Every ground symbol is the same point, and so is every +5V.")
        out += f'<h2>{"The plan" if not w["wires"] else "The schematic"}</h2><p>{intro}</p>' + "".join(f'<div class="paper">{svg(i["id"] + "-schematic" + n)}</div>' for n in sch)
    return out


def page(path, title, desc, body, root, scripts=()):
    tags = "".join(f'<script src="{root}/assets/{s}.js"></script>\n' for s in ("notes", "progress", *scripts))
    (ROOT / path).write_text(f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{root}/assets/style.css">
</head>
<body data-root="{root}">
<header><div class="wrap"><a class="brand" href="https://www.sahasrarayarao.com/">Sahasra Rayarao</a>
<a href="{root}/index.html">Engineering</a><a href="{root}/ideas/index.html">Ideas</a><a href="{root}/projects/index.html">Projects</a><a href="{root}/components/index.html">Components</a><a href="{root}/concepts/index.html">Concepts</a><a href="{root}/dictionary.html">Dictionary</a><a href="https://www.sahasrarayarao.com/art/">Art</a></div></header>
<main>
{body.strip()}
</main>
<footer><div class="wrap">Sahasra Rayarao's engineering notebook. The starter notes were drafted with AI help. Measurements and results are her own. Everything here runs on 9 volts or less.</div></footer>
{tags}</body>
</html>
''', encoding="utf-8", newline="\n")


def rows(items, root):
    return "".join(f'<li data-idea="{i["id"]}"><h3><a href="{root}/ideas/{i["id"]}.html">{esc(i["title"])}</a></h3><p>{esc(i["ask"])}</p></li>\n' for i in items)


# One page for each idea
for n, i in enumerate(ideas):
    t = Text("..")
    before = f'<a href="{ideas[n-1]["id"]}.html">Previous: {esc(ideas[n-1]["title"])}</a>' if n else ""
    after = f'<a href="{ideas[n+1]["id"]}.html">Next: {esc(ideas[n+1]["title"])}</a>' if n + 1 < len(ideas) else ""
    how, ask = t(i["how"]), esc(i["ask"])
    parts = "".join(f"<li>{link_parts(p.strip(), '..')}</li>" for p in i["parts"].split(";"))
    pins = [p.split(">", 1) for p in i["pins"].split(";") if ">" in p]
    if pins:
        pin_table = "<table><thead><tr><th>UNO pin</th><th>Connects to</th></tr></thead><tbody>" + "".join(
            f"<tr><td>{esc(a.strip())}</td><td>{t(b.strip())}</td></tr>" for a, b in pins) + "</tbody></table>"
    else:
        pin_table = f"<p>{esc(i['pins'][:1].upper() + i['pins'][1:] + '.') if i['pins'] else 'No wiring. Plug in the USB cable.'}</p>"
    source = ("<p>This one is not in the kit's guides. Design it yourself.</p>" if i["guide"] == "own" else
              f"<p>The example program is in lesson {i['guide']} of the <a href=\"{KIT}\">ELEGOO kit download</a> (500 MB).</p>")
    body = f'''<div class="wrap"><div class="text">
<p class="crumb"><a href="index.html">Ideas</a>, number {n+1} of {len(ideas)}</p>
<h1 class="page">{esc(i["title"])}</h1>
<p class="ask">{ask}</p>
<div class="result" data-result="{i["id"]}" hidden></div>
<h2>How it works</h2>
<p>{how}</p>
<h2>What you need</h2>
<ul>{parts}</ul>
<h2>Wiring</h2>
</div>
{bench(i)}
<div class="text">
<h2>Pins used</h2>
{pin_table}
{source}
{f'<p class="safe">{t(i["careful"])}</p>' if i.get("careful") else ""}
<h2>Do the experiment</h2>
<dl class="steps"><dt>Predict</dt><dd>{t(i["predict"])}</dd><dt>Build and measure</dt><dd>{t(i["measure"])}</dd><dt>You're done when</dt><dd>{t(i["done"])}</dd><dt>Go further</dt><dd>{t(i["twist"])}</dd></dl>
{f'<p><a href="../{i["writeup"]}">Open the full lab page</a></p>' if i.get("writeup") else ""}
<h2>Ideas behind it</h2>
<ul>{"".join(f'<li><a href="../concepts/{u}.html">{esc(by_concept[u]["title"])}</a>: {esc(by_concept[u]["gist"])}</li>' for u in i["uses"])}</ul>
<p class="mark" data-mark="{i["id"]}"><a href="{SHEET}#gid=0&amp;range=C{n+2}">Sahasra: mark this as done</a></p>
<nav class="pager">{before}{after}</nav>
</div></div>'''
    page(f"ideas/{i['id']}.html", f"{i['title']}: electronics idea", i["ask"], body, "..", ("sims", "bench") if "data-bench" in body else ())

page("ideas/index.html", "Ideas: 36 electronics experiments", "Electronics experiments from simplest to hardest.", f'''<div class="wrap">
<h1 class="page">Ideas</h1>
<p class="text">{len(ideas)} things to build, from the simplest to the hardest. The first {sum(i["guide"] != "own" for i in ideas)} follow the ELEGOO UNO R3 kit. When one is done, it moves to <a href="../projects/index.html">Projects</a>.</p>
<p class="count" data-count></p>
''' + "".join(f'<section data-level><h2>{k}. {esc(name)}</h2>\n<ul class="list">\n{rows([i for i in ideas if int(i["level"]) == k], "..")}</ul></section>\n' for k, name in LEVELS.items()) + "</div>", "..")

page("projects/index.html", "Projects Sahasra has finished", "Finished electronics projects with measurements.", f'''<div class="wrap">
<h1 class="page">Projects</h1>
<p class="text">Built, measured and explained by Sahasra.</p>
<p class="count" data-count></p>
<ul class="list" data-finished></ul>
<p class="todo text" data-none>Nothing finished yet. Start with <a href="../ideas/led.html">Change a light with one resistor</a>.</p>
</div>''', "..")

# One page for each concept
for c in concepts:
    t = Text("..")
    paras = "".join(f"<p>{t(p.strip())}</p>" for p in c["idea"].split("|"))
    tool = script = ""
    if c.get("calc"):
        fields = []
        for item in c["calc"].split(";"):
            p = [x.strip() for x in item.split(",")]
            fields.append(dict(name=p[0], label=p[1], min=float(p[2]), max=float(p[3]), step=float(p[4]), start=float(p[5]), unit=p[6]))
        tool = '<h2>Try it</h2>\n<div class="calc" id="calc"></div>'
        script = f'<script src="../assets/calc.js"></script>\n<script>calc({json.dumps(fields, ensure_ascii=False)}, (v, f) => {c["out"]});</script>'
    used = [i for i in ideas if c["id"] in i["uses"]]
    page(f"concepts/{c['id']}.html", f"{c['title']}, in plain words", c["gist"], f'''<div class="wrap"><div class="text">
<p class="crumb"><a href="index.html">Concepts</a></p>
<h1 class="page">{esc(c["title"])}</h1>
<p class="ask">{esc(c["gist"])}</p>
{paras}
<p class="formula">{esc(c["formula"])}</p>
{tool}
<h2>Where the comparison breaks down</h2>
<p>{t(c["breaks"])}</p>
<h2>Watch out</h2>
<p class="safe">{t(c["trap"])}</p>
<h2>Parts that use it</h2>
<ul>{"".join(f'<li><a href="../components/{p["id"]}.html">{esc(p["title"])}</a></li>' for p in components if c["id"] in p["concepts"])}</ul>
<h2>See it working</h2>
<ul>{"".join(f'<li><a href="../ideas/{i["id"]}.html">{esc(i["title"])}</a></li>' for i in used)}</ul>
</div></div>
{script}''', "..")

page("concepts/index.html", "Concepts: electronics in plain words", "The ideas behind the experiments, in plain words.", f'''<div class="wrap">
<h1 class="page">Concepts</h1>
<p class="text">The ideas behind the experiments. Each page has an everyday comparison, the one formula that matters and, where it helps, sliders to play with.</p>
<ul class="list">
{"".join(f'<li><h3><a href="{c["id"]}.html">{esc(c["title"])}</a></h3><p>{esc(c["gist"])}</p></li>' for c in concepts)}
</ul></div>''', "..")

# One page for each component
def table(text, head):
    return f"<div class='scroll'><table><thead><tr><th>{head[0]}</th><th>{head[1]}</th></tr></thead><tbody>" + "".join(
        "<tr><td>{}</td><td>{}</td></tr>".format(*(esc(x.strip()) for x in row.split(">", 1))) for row in split(text)) + "</tbody></table></div>"


(ROOT / "components").mkdir(exist_ok=True)
ART_BOX = {}
def drawing(c):
    """The part's drawing, plus a dot on each pin that the connections table explains."""
    p = picture.make(c["art"])
    rows, dots = [], []
    for row in split(c["pins"]):
        s = re.sub(r"\b([A-Z]?)(\d+) to \1(\d+)", lambda m: " ".join(m[1] + str(x) for x in range(int(m[2]), int(m[3]) + 1)), row)
        rows.append([{x.lower() for x in re.findall(r"[\w.'+−]+", side.replace(".", " ") if "." not in s else side)} for side in s.split(">", 1)])
    for name, (x, y) in p["pins"].items():
        key = re.sub(r"#\d|\.\d$", "", name).lower()
        key = {"com": "common", "v0": "vo", "sig": "wiper", "dat": "dat"}.get(key, key) if c["id"] != "relay" else key
        hit = next((n for side in (0, 1) for n, r in enumerate(rows) if key in r[side] or set(key.split()) <= r[side]), None)
        if hit is not None:
            dots.append((name, x, y, hit))
    return p, dots


def card(c):
    p = picture.make(c["art"])
    words = esc(" ".join([c["title"], *c["names"], c["one"], c["spot"], c["group"]]).lower())
    return (f'<li data-find="{words}"><a href="{c["id"]}.html"><span class="thumb"><svg viewBox="-12 -20 {p["w"] + 24:.0f} {p["h"] + 40:.0f}" aria-hidden="true">{p["svg"]}</svg></span>'
            f'<strong>{esc(c["title"])}</strong></a><p>{esc(c["one"])}</p></li>')


def portrait(c):
    p, dots = drawing(c)
    marks = "".join(f'<circle class="spot" data-row="{n}" data-name="{esc(re.sub(r"#.*|[.][0-9]$", "", name))}" cx="{x:.1f}" cy="{y:.1f}" r="7" tabindex="0" role="button" aria-label="Pin {esc(name)}"/>' for name, x, y, n in dots)
    shape = f'<svg viewBox="-14 -26 {p["w"] + 28:.0f} {p["h"] + 52:.0f}" style="max-width:{min(max(p["w"] + 28, 200), 620):.0f}px" role="{"group" if dots else "img"}" aria-label="Drawing of the {esc(c["title"])}">{p["svg"]}{marks}</svg>'
    return f'<div class="portrait">{shape}</div>' + ('<p class="say" id="pin-say" role="status">Tap a pin to see what it\'s for.</p>' if dots else "")


MODELS = set(re.findall(r'^  "?([\w-]+)"?\(k\) \{', (ROOT / "assets/explore.js").read_text(encoding="utf-8"), re.M))
SIMS = set(re.findall(r'^  "?([\w-]+)"?\(a\) \{', (ROOT / "assets/sims.js").read_text(encoding="utf-8"), re.M))
assert MODELS <= set(by_component), MODELS - set(by_component)
def play(c, used):
    out = f'<h2>Play with it</h2>\n<div class="lab model" data-model="{c["id"]}"></div>' if c["id"] in MODELS else ""
    tries = [i for i in used if i["id"] in SIMS]
    if tries and c["id"] not in ("uno", "breadboard", "jumper-wires"):
        out += ("" if out else "<h2>Play with it</h2>") + f'<p><a href="../ideas/{tries[0]["id"]}.html#try">Try it in a circuit: {esc(tries[0]["title"])}</a></p>'
    return out


groups = list(dict.fromkeys(c["group"] for c in components))
ordered = [c for g in groups for c in components if c["group"] == g]
for n, c in enumerate(ordered):
    t = Text("..")
    t.seen |= {note["slug"] for note in notes if note.get("component") == c["id"]}
    paras = lambda text: "".join(f"<p>{t(p.strip())}</p>" for p in text.split("|"))
    used = [i for i in ideas if c["id"] in i["components"]]
    if c["id"] == "uno":
        used_list = f'<p>Every one of the <a href="../ideas/index.html">{len(ideas)} ideas</a>.</p>'
    elif used:
        used_list = "<ul>" + "".join(f'<li><a href="../ideas/{i["id"]}.html">{esc(i["title"])}</a></li>' for i in used) + "</ul>"
    else:
        used_list = "<p>No idea uses it by itself yet. It works inside other parts, or you can add it to a project of your own.</p>"
    before = f'<a href="{ordered[n-1]["id"]}.html">Previous: {esc(ordered[n-1]["title"])}</a>' if n else ""
    after = f'<a href="{ordered[n+1]["id"]}.html">Next: {esc(ordered[n+1]["title"])}</a>' if n + 1 < len(ordered) else ""
    page(f"components/{c['id']}.html", f"{c['title']}: what it is and how to use it", c["one"], f'''<div class="wrap"><div class="text">
<p class="crumb"><a href="index.html">Components</a>, {esc(c["group"].lower())}</p>
<h1 class="page">{esc(c["title"])}</h1>
<p class="ask">{esc(c["one"])}</p>
{portrait(c)}
{paras(c["what"])}
{play(c, used)}
<h2>How to recognize it</h2>
{paras(c["spot"])}
<h2>What's inside</h2>
{paras(c["inside"])}
<h2>Its connections</h2>
<div id="pins">{table(c["pins"], ("Leg or pin", "What it's for"))}</div>
<h2>Numbers to know</h2>
{table(c["numbers"], ("What", "Typical value"))}
<p class="small">These are typical values. The datasheet for your exact part always wins.</p>
<h2>How to wire it</h2>
{paras(c["wire"])}
{f'<h2>Code to start with</h2><pre><code>{esc(c["code"].strip(chr(10)))}</code></pre>' if c.get("code") else ""}
<h2>Is it working?</h2>
{paras(c["check"])}
<h2>Common mistakes</h2>
<ul>{"".join(f"<li>{t(m if m.endswith('.') else m + '.')}</li>" for m in split(c["mistakes"]))}</ul>
<h2>In the real world</h2>
{paras(c["world"])}
<h2>Try this</h2>
{paras(c["try"])}
<h2>Ideas that use it</h2>
{used_list}
<h2>Concepts behind it</h2>
<ul>{"".join(f'<li><a href="../concepts/{u}.html">{esc(by_concept[u]["title"])}</a>: {esc(by_concept[u]["gist"])}</li>' for u in c["concepts"])}</ul>
<nav class="pager">{before}{after}</nav>
</div></div>''', "..", ("explore",))

page("components/index.html", "Components: every part explained", "Every electronic part in the kit, explained in detail.", f'''<div class="wrap">
<h1 class="page">Components</h1>
<p class="text">{len(components)} parts explained: what each one does, what's inside, how to wire it, how to test it, and the mistakes everyone makes once.</p>
<p><label for="find-part">Found a part you don't know? Type its name, or what it looks like, such as "blue" or "dome".</label> <input type="search" id="find-part"></p>
<p class="count" id="found" role="status"></p>
''' + "".join(f'<section data-group><h2>{esc(g)}</h2><ul class="shelf">' + "".join(card(c) for c in components if c["group"] == g) + "</ul></section>\n" for g in groups) + '<p class="small">Many part drawings come from the open source <a href="https://github.com/wokwi/wokwi-elements">wokwi-elements</a> (<a href="../tools/LICENSE-wokwi-elements.txt">MIT license</a>). The schematics are drawn with <a href="https://github.com/cdelker/schemdraw">schemdraw</a>.</p></div>', "..", ("explore",))

entries = "".join(f'<dt id="{n["slug"]}">{esc(n["names"][0])}</dt><dd>{esc(n["meaning"])}' +
                  (f' <a href="concepts/{n["concept"]}.html">{esc(by_concept[n["concept"]]["title"])}</a>' if n["concept"] else "") +
                  (f' <a href="components/{n["component"]}.html">About the part</a>' if n.get("component") else "") + "</dd>\n"
                  for n in sorted(notes, key=lambda n: n["names"][0].lower()))
page("dictionary.html", "Plain-words dictionary of electronics", f"{len(notes)} electronics terms in plain words.", f'''<div class="wrap"><div class="text">
<h1 class="page">Plain-words dictionary</h1>
<p>{len(notes)} terms. On every other page, hover over or tap a dotted word to see its meaning.</p>
<p><label>Find a term <input type="search" id="find"></label></p>
<dl id="terms">
{entries}</dl><p id="nothing" hidden>No term matches. Try a shorter word.</p></div></div>''', ".")

page("index.html", "Sahasra Rayarao: electrical engineering", "Simple, hands-on electrical engineering: ideas, finished projects and plain-words concepts.", f'''<section class="bench"><div class="wrap">
<div><h1>See what electricity is doing</h1>
<p>Change the resistor and watch the light. Then build the same circuit with three parts and check whether the numbers were right.</p>
<p><a href="ideas/led.html">Build this circuit</a></p></div>
<div class="circuit" data-circuit><p>Turn on JavaScript to use the circuit.</p></div>
</div></section>
<div class="wrap">
<h2>Next to build</h2>
<p class="count" data-count></p>
<ul class="list" data-next="3">
{rows(ideas, ".")}</ul>
<p><a href="ideas/index.html">See all {len(ideas)} ideas</a></p>
<div data-has-finished hidden><h2>Finished projects</h2><ul class="list" data-finished="3"></ul><p><a href="projects/index.html">See all finished projects</a></p></div>
<h2>Understand it</h2>
<ul class="list">
<li><h3><a href="components/index.html">Components</a></h3><p>{len(components)} parts explained in detail: what's inside, how to wire them and how to test them.</p></li>
<li><h3><a href="concepts/index.html">Concepts</a></h3><p>{len(concepts)} ideas explained with everyday comparisons and sliders.</p></li>
<li><h3><a href="dictionary.html">Dictionary</a></h3><p>{len(notes)} technical terms in plain words.</p></li>
</ul></div>''', ".", ("led",))
print(f"{len(ideas)} ideas, {len(components)} components, {len(concepts)} concepts, {len(notes)} terms")
