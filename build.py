"""Builds the idea, concept, project and dictionary pages from the text files in src/.

Edit src/ideas.txt, src/concepts.txt or src/notes.txt, then run:  python build.py
Progress is not stored here. It comes live from the Google Sheet (see assets/progress.js).
"""
import html, json, pathlib, re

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
        else:
            key, value = line.split(":", 1)
            out[-1][key.strip()] = value.strip()
    return out


ideas = blocks("ideas.txt", ["id", "level", "guide", "title"])
concepts = blocks("concepts.txt", ["id", "title"])
by_concept = {c["id"]: c for c in concepts}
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
            out += [esc(text[pos:m.start()]), f'<a class="term" href="{self.root}/dictionary.html#{note["slug"]}" '
                    f'data-note="{esc(note["meaning"])}" data-more="{more}">{esc(m[0])}</a>']
            pos = m.end()
        return "".join(out) + esc(text[pos:])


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
<a href="{root}/index.html">Engineering</a><a href="{root}/ideas/index.html">Ideas</a><a href="{root}/projects/index.html">Projects</a><a href="{root}/concepts/index.html">Concepts</a><a href="{root}/dictionary.html">Dictionary</a><a href="https://www.sahasrarayarao.com/art/">Art</a></div></header>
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
    parts = "".join(f"<li>{t(p.strip())}</li>" for p in i["parts"].split(";"))
    pins = [p.split(">", 1) for p in i["pins"].split(";") if ">" in p]
    if pins:
        wiring = "<table><thead><tr><th>UNO pin</th><th>Connects to</th></tr></thead><tbody>" + "".join(
            f"<tr><td>{esc(a.strip())}</td><td>{t(b.strip())}</td></tr>" for a, b in pins) + "</tbody></table>"
    else:
        wiring = f"<p>{esc(i['pins'][:1].upper() + i['pins'][1:] + '.') if i['pins'] else 'No wiring. Plug in the USB cable.'}</p>"
    source = ("<p>This one is not in the kit's guides. Design it yourself.</p>" if i["guide"] == "own" else
              f"<p>The wiring diagram and program are in lesson {i['guide']} of the <a href=\"{KIT}\">ELEGOO kit download</a> (500 MB).</p>")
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
{wiring}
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
    page(f"ideas/{i['id']}.html", f"{i['title']}: electronics idea", i["ask"], body, "..")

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

entries = "".join(f'<dt id="{n["slug"]}">{esc(n["names"][0])}</dt><dd>{esc(n["meaning"])}' +
                  (f' <a href="concepts/{n["concept"]}.html">{esc(by_concept[n["concept"]]["title"])}</a>' if n["concept"] else "") + "</dd>\n"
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
<li><h3><a href="concepts/index.html">Concepts</a></h3><p>{len(concepts)} ideas explained with everyday comparisons and sliders.</p></li>
<li><h3><a href="dictionary.html">Dictionary</a></h3><p>{len(notes)} technical terms in plain words.</p></li>
</ul></div>''', ".", ("led",))
print(f"{len(ideas)} ideas, {len(concepts)} concepts, {len(notes)} terms")
