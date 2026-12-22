"""Builds the idea, component, concept, project and dictionary pages from the text files in src/.

Edit a file in src/, then run:  python build.py
The wiring pictures are in diagrams/. To change one, edit tools/circuits.py and run:  python tools/draw.py
Progress is not stored here. It comes live from the Google Sheet (see assets/progress.js).
"""
import html, json, pathlib, re, sys
from urllib.parse import quote

sys.path.insert(0, str(pathlib.Path(__file__).parent / "tools"))
import breadboard, picture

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
for n, i in enumerate(ideas):
    i["row"] = n + 2            # its row in the Google Sheet
ideas.sort(key=lambda i: int(i["level"]))
HARD = ["easy", "medium", "hard"]
world = blocks("world.txt", ["title", "group", "hard"])
for w in world:
    w["parts"], w["idea"] = split(w["parts"]), split(w["idea"])
    assert w["hard"] in HARD and w["link"].startswith("https://"), w["title"]
    for x in w["parts"]: assert x in by_component, f"{w['title']}: unknown part {x}"
    for x in w["idea"]: assert any(i["id"] == x for i in ideas), f"{w['title']}: unknown idea {x}"
world.sort(key=lambda w: HARD.index(w["hard"]))
by_art = {c["art"]: c["id"] for c in components if c["art"]}
by_art.update({"led-green": "led", "led-yellow": "led", "led-blue": "led", "r1k": "resistor", "r10k": "resistor", "buzzer": ""})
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
        buzz = next((c for c in i["components"] if "buzzer" in c), "")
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
    sch = [n for n in ("", "-2", "-3") if (ROOT / "diagrams" / f"{i['id']}-schematic{n}.svg").exists()]
    if sch:
        intro = ("The plan as blocks. Which parts and pins go in each block is your design." if not out else
                 "The same circuit as engineers draw it. Every ground symbol is the same point, and so is every +5V.")
        out += f'<h2>{"The plan" if not w["wires"] else "The schematic"}</h2><p>{intro}</p>' + "".join(f'<div class="paper">{svg(i["id"] + "-schematic" + n)}</div>' for n in sch)
    return out


def page(path, title, desc, body, root, scripts=(), head=""):
    tags = "".join(f'<script src="{root}/assets/{s}.js"></script>\n' for s in ("notes", "progress", *scripts))
    (ROOT / path).write_text(f'''<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="stylesheet" href="{root}/assets/style.css">
{head}</head>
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


def built(items):
    """A short list of things other people built, each linked to its source."""
    return "<ul>" + "".join(f'<li><a href="{w["link"]}">{esc(w["title"])}</a> by {esc(re.sub("^A (?=student)", "a ", w["who"]).replace("Students at", "students at"))} ({w["hard"]}). {esc(w["what"])}</li>' for w in items) + "</ul>"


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
    lessons = i["guide"].split()[1:]
    source = ("<p>This one is not in the kit's guides. Design it yourself.</p>" if i["guide"] == "own" else
              f"<p>There is no finished program for this one. Lessons {' and '.join(lessons)} of the <a href=\"{KIT}\">ELEGOO kit download</a> (500 MB) show how to use {'the other parts' if i['id'] == 'lock' else 'each part'}. Joining them is your job.</p>" if lessons else
              f"<p>The example program is in lesson {i['guide']} of the <a href=\"{KIT}\">ELEGOO kit download</a> (500 MB).</p>")
    theirs = [w for w in world if i["id"] in w["idea"]]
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
{f'<p><a href="../{i["writeup"]}">{"See Sahasra's finished build" if i["id"] == "rgb" else "Open the full lab page"}</a></p>' if i.get("writeup") else ""}
{"<h2>People have built things like this</h2>" + built(theirs) if theirs else ""}
<h2>Ideas behind it</h2>
<ul>{"".join(f'<li><a href="../concepts/{u}.html">{esc(by_concept[u]["title"])}</a>: {esc(by_concept[u]["gist"])}</li>' for u in i["uses"])}</ul>
<p class="mark" data-mark="{i["id"]}"><a href="{SHEET}#gid=0&amp;range=C{i["row"]}">Sahasra: mark this as done</a></p>
<nav class="pager">{before}{after}</nav>
</div></div>'''
    page(f"ideas/{i['id']}.html", f"{i['title']}: electronics idea", i["ask"], body, "..", ("sims", "bench") if "data-bench" in body else ())

page("ideas/index.html", f"Ideas: {len(ideas)} electronics experiments", "Electronics experiments from simplest to hardest.", f'''<div class="wrap">
<h1 class="page">Ideas</h1>
<p class="text">{len(ideas)} things to build, from the simplest to the hardest. {sum(i["guide"][0].isdigit() for i in ideas)} follow the lessons of the ELEGOO UNO R3 kit, and the rest use the same parts. When one is done, it moves to <a href="../projects/index.html">Projects</a>.</p>
<p class="text"><a href="world.html">See {len(world)} things people around the world have built with parts like these</a></p>
<p class="count" data-count></p>
''' + "".join(f'<section data-level><h2>{k}. {esc(name)}</h2>\n<ul class="list">\n{rows([i for i in ideas if int(i["level"]) == k], "..")}</ul></section>\n' for k, name in LEVELS.items()) + "</div>", "..")

def build_card(w):
    kit = not w["extra"]
    ours = [next(i for i in ideas if i["id"] == x) for x in w["idea"]]
    return f'''<li{"" if kit else " data-extra"}><h4><a href="{w["link"]}">{esc(w["title"])}</a></h4>
<p>{esc(w["what"])}</p>
<p class="small">{esc(w["who"])}{". " + esc(w["where"]) if w.get("where") else ""}</p>
<p class="small">{"The kit is enough." if kit else "Also needs " + esc(w["extra"]) + "."} Uses: {", ".join(f'<a href="../components/{x}.html">{esc(by_component[x]["title"])}</a>' for x in w["parts"])}</p>
<p class="small">Start with: {", ".join(f'<a href="{i["id"]}.html">{esc(i["title"])}</a>' for i in ours)}</p></li>
'''


interests = list(dict.fromkeys(w["group"] for w in blocks("world.txt", ["title", "group", "hard"])))
slug = lambda text: re.sub(r"[^a-z]+", "-", text.lower())
page("ideas/world.html", "Built around the world with Arduino starter kits", f"{len(world)} real projects built with starter kit parts, from easy to hard.", f'''<div class="wrap">
<p class="crumb"><a href="index.html">Ideas</a></p>
<h1 class="page">Built around the world</h1>
<p class="text">{len(world)} real things that people made with this kit or with parts like the ones in it. Pick something you find interesting, then read from easy to hard. Every title opens the builder's own page or an article about it.</p>
<p class="text">Go to: {", ".join(f'<a href="#{slug(g)}">{esc(g)}</a>' for g in interests)}, <a href="#people">where to meet other builders</a></p>
<p><label class="only"><input type="checkbox" id="kit-only"> Show only what the kit is enough for</label></p>
<p class="count" id="built-count" role="status">{len(world)} builds, {sum(not w["extra"] for w in world)} of them with nothing extra</p>
''' + "".join(f'<section data-interest id="{slug(g)}"><h2>{esc(g)}</h2><div class="rise">' + "".join(
    f'<div data-hard><h3>{h.capitalize()}</h3><ul class="built">' + "".join(build_card(w) for w in world if w["group"] == g and w["hard"] == h) + "</ul></div>" for h in HARD) + "</div></section>\n" for g in interests) + '''<section id="people" class="text"><h2>Where to meet other builders</h2>
<ul>
<li><a href="https://github.com/adamstirtan/arduino-course">A course for this very kit</a> by Adam Stirtan, written as a story. Each part teaches one hardware idea and needs nothing extra.</li>
<li><a href="https://github.com/rmorenojr/ElegooTutorial">Better programs for the kit's lessons</a> by Ricardo Moreno Jr., with extra material and a video series.</li>
<li><a href="https://forum.arduino.cc/t/elegoo-most-complete-starter-kit-project-ideas/1332841">Arduino Forum</a>: people there answer beginners, and this thread is about what to build with this kit.</li>
<li><a href="https://projecthub.arduino.cc/">Arduino Project Hub</a> and <a href="https://www.instructables.com/circuits/arduino/projects/">Instructables</a>: thousands of builds with steps and code. They're also good places to publish your own.</li>
<li><a href="https://sscs.ieee.org/education/sscs-arduino-contest/">IEEE SSCS Arduino Contest</a>: open to high school and undergraduate students worldwide, in teams of up to three. The 2026 deadline was August 1, so check the page for the next one.</li>
</ul>
<h2>Before you build one</h2>
<p>We matched each build to the kit by reading its parts list, and have built only one so far: <a href="../projects/let-it-glow.html">Let it glow</a>. Some use a screen with four pins. The kit's screen does the same job with more wires. If you use someone's code, check its license and say whose it is.</p>
</section></div>
''', "..", ("world",))

# Builds with a step-by-step page
guides = [json.loads(f.read_text(encoding="utf-8")) for f in sorted((ROOT / "src/guides").glob("*.json"))]

# Finished builds that have a page of their own, newest first. These do not depend on the progress sheet.
SITE = "https://www.sahasrarayarao.com/engineering"
projects = json.loads((ROOT / "src/projects.json").read_text(encoding="utf-8"))


def finished(root, cover=False):
    out = ""
    for p in projects:
        link = f'{root}/projects/{p["id"]}.html'
        w, h = p["photo_size"]
        img = f'<a href="{link}"><img class="cover" src="{root}/projects/{p["folder"]}/{p["photo"]}" width="{w}" height="{h}" alt="{esc(p["photo_alt"])}"></a>\n' if cover else ""
        out += f'''{img}<ul class="list"><li><h3><a href="{link}">{esc(p["title"])}</a></h3><div><p>Finished {p["date"]}. {esc(p["about"])} See the video and photos, then build your own.</p></div></li></ul>\n'''
    return out.rstrip("\n")


def preview(p):
    """Tags that make LinkedIn, X, WhatsApp and others show a picture with the link."""
    tags = dict(type="article", site_name="Sahasra Rayarao", title=f'{p["title"]}, built by Sahasra Rayarao', description=p["about"] + " See the video, then build your own.",
                url=f'{SITE}/projects/{p["id"]}.html', image=f'{SITE}/projects/{p["folder"]}/share.png')
    tags.update({"image:width": 1200, "image:height": 630, "image:alt": p["photo_alt"]})
    return "".join(f'<meta property="og:{k}" content="{esc(str(v))}">\n' for k, v in tags.items()) + '<meta name="twitter:card" content="summary_large_image">\n'


# A share kit for each finished project: ready-made posts, share buttons and files to download
for p in projects:
    url, files = f'{SITE}/projects/{p["id"]}.html', p["folder"]
    long, short = f'{p["long"]}\n{url}\n\n{p["tags"]}', f'{p["short"]}\n{url}\n\n{p["tags"]}'
    assert len(short) - len(url) + 23 <= 280, f'The short post for {p["id"]} is too long for X'
    links = [("X (Twitter)", f"https://twitter.com/intent/tweet?text={quote(short, safe='')}"), ("WhatsApp", f"https://wa.me/?text={quote(short, safe='')}"),
             ("Facebook", f"https://www.facebook.com/sharer/sharer.php?u={quote(url, safe='')}"),
             ("Email", f"mailto:?subject={quote('I built this: ' + p['title'], safe='')}&body={quote(short, safe='')}")]
    page(f'projects/{p["id"]}-share.html', f'Share {p["title"]}', "Ready-made posts, pictures and buttons for sharing this project.", f'''<div class="wrap"><div class="text">
<p class="crumb"><a href="index.html">Projects</a>, <a href="{p["id"]}.html">{esc(p["title"])}</a></p>
<h1 class="page">Share {esc(p["title"])}</h1>
<p>Pick a place to share. Nothing is posted until you press Post or Send there. The posts are written in Sahasra's voice.</p>
<h2>LinkedIn</h2>
<p>LinkedIn doesn't let a website fill in your post, so copy it first, then paste it in.</p>
<pre class="post" id="long">{esc(long)}</pre>
<div class="lab"><div class="tabs"><button type="button" data-copy="long">1. Copy the post</button><a class="button" href="https://www.linkedin.com/sharing/share-offsite/?url={quote(url, safe='')}" target="_blank" rel="noopener">2. Open LinkedIn</a></div></div>
<h2>X, WhatsApp, Facebook and email</h2>
<pre class="post" id="short">{esc(short)}</pre>
<div class="lab"><div class="tabs">{"".join(f'<a class="button" href="{esc(h)}"' + ('' if h.startswith('mailto') else ' target="_blank" rel="noopener"') + f'>{n}</a>' for n, h in links)}<button type="button" data-copy="short">Copy the post</button><button type="button" id="phone" hidden>More apps</button></div></div>
<p class="small">X, WhatsApp and email open with the post filled in. Facebook adds only the link, so copy the post first.</p>
<h2>Instagram and anywhere else</h2>
<p>Download the picture or video, then add it to your post.</p>
<img class="card" src="{files}/share.png" width="1200" height="630" alt="Preview picture: {esc(p["photo_alt"])}">
<div class="lab"><div class="tabs"><a class="button" href="{files}/share.png" download="{p["id"]}.png">Download the picture</a><a class="button" href="{files}/{p["video"]}" download="{p["id"]}.mp4">Download the video</a><button type="button" data-copy="url">Copy the link</button></div></div>
<p id="url">{url}</p>
<p id="said" class="count" role="status"></p>
</div></div>
<script>
const said = document.getElementById("said");
document.querySelectorAll("[data-copy]").forEach(b => b.onclick = async () => {{
  const from = document.getElementById(b.dataset.copy), was = b.textContent;
  try {{ await navigator.clipboard.writeText(from.textContent); said.textContent = b.textContent = "Copied"; setTimeout(() => b.textContent = was, 2000); }}
  catch {{ getSelection().selectAllChildren(from); said.textContent = "Selected. Press Ctrl+C to copy."; }}
}});
if (navigator.share) {{
  const b = document.getElementById("phone"); b.hidden = false;
  b.onclick = () => navigator.share({{ text: document.getElementById("short").textContent }}).catch(() => {{}});
}}
</script>''', "..", head=preview(p) + '<meta name="robots" content="noindex">\n')

page("projects/index.html", "Projects Sahasra has finished", "Finished electronics projects with photos, video and steps to follow.", f'''<div class="wrap">
<h1 class="page">Projects</h1>
<p class="text">Built, measured and explained by Sahasra.</p>
<h2>Building now</h2>
<ul class="list">{"".join(f'<li><h3><a href="{g["page"]}.html">{esc(g["title"])}</a></h3><div><p>{esc(g["ask"])}</p></div></li>' for g in guides)}</ul>
<h2>Finished</h2>
{finished("..", cover=True)}
<h2>Finished from the ideas list</h2>
<p class="count" data-count></p>
<ul class="list" data-finished></ul>
<p class="todo text" data-none>None ticked off yet. Next up: use the same circuit to <a href="../ideas/rgb.html">mix five named colors</a>.</p>
</div>''', "..")

# Let it glow: the photos, video and code are in projects/2026-12-19/
t, glow = Text(".."), "2026-12-19"
code = esc((ROOT / "projects" / glow / "let-it-glow.txt").read_text(encoding="utf-8").strip())
shot = lambda name, w, h, alt, words: f'<figure><a href="{glow}/{name}"><img src="{glow}/{name}" width="{w}" height="{h}" loading="lazy" alt="{esc(alt)}"></a><figcaption>{esc(words)}</figcaption></figure>'
page("projects/let-it-glow.html", "Let it glow: Sahasra's first completed project", "Build one light that turns red, green and blue, with photos, a video, wiring steps and code.", f'''<div class="wrap"><div class="text">
<p class="crumb"><a href="index.html">Projects</a>, number 1</p>
<h1 class="page">Let it glow</h1>
<p class="ask">One light that turns red, then green, then blue, over and over.</p>
<p><b>Finished December 19, 2026.</b> This is Sahasra's first completed project. It is an easy one to start with, and you can build it too by following the steps below.</p>
<p><a href="let-it-glow-share.html">Share this project</a></p>
<h2>Proof that it works</h2>
</div>
<div class="proof">
<figure class="wide"><video controls playsinline preload="metadata" poster="{glow}/three-colors.jpg" width="1280" height="720" aria-label="Video of the light turning red, green and blue"><source src="{glow}/three-colors.mp4" type="video/mp4"><a href="{glow}/three-colors.mp4">Watch the video</a></video><figcaption>Red, green and blue, one second each (5 seconds, no sound).</figcaption></figure>
<figure class="wide"><a href="{glow}/finished-red.jpg"><img src="{glow}/finished-red.jpg" width="1600" height="1205" loading="lazy" alt="The finished project with the LED glowing red and all four wires in place"></a><figcaption>The finished project, caught on red.</figcaption></figure>
<figure><video controls playsinline preload="metadata" poster="{glow}/glow-green.jpg" width="720" height="1280" aria-label="Video of the finished light changing color"><source src="{glow}/let-it-glow.mp4" type="video/mp4"><a href="{glow}/let-it-glow.mp4">Watch the video</a></video><figcaption>A closer look around the build (10 seconds, no sound).</figcaption></figure>
{shot("glow-red.jpg", 720, 1280, "The LED glowing red", "Red. A still from the video.")}
{shot("glow-green.jpg", 720, 1280, "The LED glowing green", "Green. A still from the video.")}
{shot("glow-blue.jpg", 720, 1280, "The LED glowing blue at the right edge of the picture", "Blue, at the right edge. A still from the video.")}
</div>
<div class="text">
<h2>What you need</h2>
<ul><li>{t("UNO R3 board and its USB cable")}</li><li>{t("RGB LED")} (the clear one with four legs)</li><li>{t("three 220 Ω resistors")}</li><li>{t("breadboard")}</li><li>{t("4 jumper wires")}: red, green, blue and black</li><li>A computer with the free <a href="https://www.arduino.cc/en/software">Arduino IDE</a></li></ul>
<h2>Build it, step by step</h2>
<p class="safe">Unplug the USB cable before you touch the wires. Plug it back in only when everything is in place.</p>
<p>A breadboard has numbers along its edge. The five holes a to e that share a number are joined inside, and so are f to j. The gap in the middle separates the two halves. These steps use numbers 46 to 49, like the photos.</p>
<ol class="do">
<li><b>Find the longest leg of the LED.</b> That is the ground leg, and it is second in the row.</li>
<li><b>Push the LED into row a.</b> The order is red in 49, the longest leg in 48, green in 47 and blue in 46.</li>
<li><b>Add the three resistors.</b> Each one crosses the middle gap and stays on its own number: 49 to 49, 47 to 47 and 46 to 46. Number 48 gets no resistor. Don't let the bare metal legs touch each other.</li>
<li><b>Add the black wire.</b> It goes from e48, next to the LED, to <b>GND</b> on the UNO, beside pin 13.</li>
<li><b>Add the three colored wires.</b> They go in row j, on the far side of the gap. Push every wire all the way in.</li>
</ol>
<table><thead><tr><th>Wire</th><th>Breadboard</th><th>UNO pin</th></tr></thead><tbody><tr><td>Red</td><td>j49</td><td>6</td></tr><tr><td>Green</td><td>j47</td><td>5</td></tr><tr><td>Blue</td><td>j46</td><td>3</td></tr><tr><td>Black</td><td>e48</td><td>GND</td></tr></tbody></table>
<h2>Check yours against the photos</h2>
<p>Tap a photo to see it bigger.</p>
</div>
<div class="proof">
{shot("let-it-glow-1.jpeg", 576, 1024, "The whole circuit from above: LED, three resistors and four wires to the UNO", "The whole circuit from above.")}
{shot("let-it-glow-2.jpeg", 576, 1024, "The circuit from the side, with the resistors crossing the middle gap", "From the side. The resistors cross the gap.")}
<figure class="wide"><a href="{glow}/uno-pins.jpg"><img src="{glow}/uno-pins.jpg" width="1600" height="1205" loading="lazy" alt="Close-up of the UNO: black wire in GND, red in 6, green in 5, blue in 3"></a><figcaption>The UNO end: black in GND, red in 6, green in 5, blue in 3.</figcaption></figure>
</div>
<div class="text"><h2>The wiring picture</h2>
<p>This drawing shows the same circuit with different wire colors. Its ground wire goes to another GND hole, which works just as well: all the GND holes on the UNO are joined. The drawn resistors have four stripes, and the kit's have five. Both are 220 Ω.</p></div>
{bench(next(i for i in ideas if i["id"] == "rgb"))}
<div class="text">
<h2>Load the code</h2>
<ol class="do">
<li>Plug the UNO into your computer and open the Arduino IDE.</li>
<li>Choose <b>File</b>, then <b>New Sketch</b>. Delete everything in the window.</li>
<li>Copy the code below and paste it in.</li>
<li>Under <b>Tools</b>, set the board to <b>Arduino Uno</b> and the port to the one that says Arduino Uno.</li>
<li>Click the <b>arrow button (Upload)</b>, not the check mark. Wait for "Done uploading".</li>
</ol>
<div class="lab"><button type="button" id="copy">Copy the code</button> <span id="copied" role="status"></span></div>
<pre id="code">{code}</pre>
<p><a href="{glow}/let-it-glow.txt">Open the code as a text file</a></p>
<p><b>You should see</b> red, green and blue, one second each, again and again.</p>
<h2>What went wrong the first time</h2>
<p>The wires were in, but the light stayed dark. The UNO was still running <a href="{glow}/code.txt">Blink</a>, the example used to test a new board. Blink only controls the small orange light on the UNO itself. It never switches on pins 3, 5 or 6, where the RGB LED is connected. With the right code uploaded, the light worked.</p>
<p>The lesson: check the code as well as the wires.</p>
<h2>If yours stays dark</h2>
<ul>
<li><b>Is the right code on the board?</b> Upload it again and wait for "Done uploading".</li>
<li><b>Is the black wire in GND?</b> AREF is right beside it and easy to hit by mistake.</li>
<li><b>Is the longest leg in number 48,</b> with the black wire?</li>
<li><b>Are the resistors 220 Ω?</b> The stripes are red, red, black, black, brown.</li>
<li><b>Only one color missing?</b> Check that color's wire and resistor.</li>
</ul>
<h2>How it works</h2>
<p>{t("Three LEDs sit in one case. PWM switches each one on and off so fast that your eye sees a brightness between off and full. Mix the three brightnesses and you get a color.")}</p>
<p>In the code, <code>showColor(255, 0, 0)</code> means full red, no green and no blue. Each number can be anything from 0 to 255.</p>
<h2>Make it yours</h2>
<p>Change the numbers and upload again. Can you find orange? Then try to <a href="../ideas/rgb.html">mix five named colors</a>.</p>
<h2>Credits</h2>
<p>Built by Sahasra, following <a href="https://github.com/marydavis/let-it-glow">Let it glow</a> by marydavis and the ELEGOO UNO R3 kit. The code and these instructions were written with AI help.</p>
</div></div>
<script>
document.getElementById("copy").onclick = async () => {{
  const code = document.getElementById("code"), say = document.getElementById("copied");
  try {{ await navigator.clipboard.writeText(code.textContent); say.textContent = "Copied."; }}
  catch {{ getSelection().selectAllChildren(code); say.textContent = "Selected. Press Ctrl+C to copy."; }}
}};
</script>''', "..", ("sims", "bench"), preview(next(p for p in projects if p["id"] == "let-it-glow")))

# Step-by-step guides: one step at a time, with Sahasra's progress kept in the Google Sheet (see backend/SETUP.md)


def photos(s):
    """Sahasra's own photos for a step. Each entry in the guide is [file in projects/, what it shows, caption]."""
    if not s.get("photos"): return ""
    from PIL import Image
    out = ""
    for f, alt, words in s["photos"]:
        w, h = Image.open(ROOT / "projects" / f).size
        out += f'<figure><a href="{f}"><img src="{f}" width="{w}" height="{h}" loading="lazy" alt="{esc(alt)}"></a><figcaption>{esc(words)}</figcaption></figure>'
    return f'<h3>From Sahasra\'s table</h3><div class="proof">{out}</div>'


def ends(g):
    """Turns each {"wire": "speed"} in a guide's steps into two steps, one for each end: one end, one hole, one step."""
    wires, out = {w["id"]: w for w in g["board"] if w["kind"] == "wire"}, []
    where = lambda h: "hole " + h if h[0] in "abcdefghij" else hole(h).replace("UNO ", "") + (" on the UNO" if h.startswith("uno.") else "")
    the = lambda h: "" if h.startswith("uno.") or h[0] in "abcdefghij" else "the "
    def find(h):
        if h.startswith("uno.GND"): return "Look for <b>GND</b> next to pin 13. Don't use AREF, which is right beside it."
        if h.startswith("uno."): return f"Look for the number <b>{h[4:]}</b> printed on the UNO." + (" It has a wavy line in front: <b>~" + h[4:] + "</b>." if h[4:] in "35" else "")
        if h[0] in "+-": return f"Any hole in this line works. In the picture we use the one below number {h[1:]}."
        return f"Find number <b>{h[1:]}</b>. Then find <b>row {h[0]}</b>, the row {'nearest to you' if h[0] == 'a' else 'farthest from you, on the other side of the chip'}."
    for s in g["steps"]:
        if "wire" not in s: out.append(s); continue
        w = wires[s["wire"]]; name = w["name"]; Name = name[0].upper() + name[1:]; a, b = w["from"], w["to"]
        both = {k: s[k] for k in ("why", "learn", "clip") if k in s}
        if not a.startswith("motor."):
            out.append(dict(id=w["id"] + "-1", title=f"{Name}: {where(a)}", view=breadboard.frame(w, 1), spots=breadboard.wire_spots(a, breadboard.frame(w, 1)), do=[f"Take the <b>{name}</b>. Push <b>one end</b> into {the(a)}<b>{where(a)}</b>.", find(a)],
                            check=f"One end is in {the(a)}{where(a)}. The other end is still loose.", **both, **s.get("first", {})))
        out.append(dict(id=w["id"] + "-2", title=f"{Name}: {where(b)}", view=breadboard.frame(w, 2), spots=breadboard.wire_spots(b, breadboard.frame(w, 2)), do=[(f"Push the <b>{name}</b>" if a.startswith("motor.") else f"Take the <b>loose end</b> of the {name}. Push it") + f" into {the(b)}<b>{where(b)}</b>.", find(b)],
                        check=f"The {name} is in {where(b)}." if a.startswith("motor.") else f"The {name} goes from {the(a)}{where(a)} to {the(b)}{where(b)}.", **both, **s.get("second", {})))
    return {**g, "steps": out}


def which_red_line():
    """The big picture for the one wire people put in the wrong red line, and Sahasra's own photo of it."""
    f = "2026-12-22/far-side-wire.jpg"
    spot = lambda x, y, c: f'<circle cx="{x}" cy="{y}" r="42" fill="none" stroke="#fff" stroke-width="15"/><circle cx="{x}" cy="{y}" r="42" fill="none" stroke="{c}" stroke-width="9"/>'
    note = lambda x, y, w, s, c: f'<rect x="{x}" y="{y}" width="{w}" height="64" rx="12" fill="{c}" stroke="#fff" stroke-width="4"/><text x="{x + w / 2}" y="{y + 45}" text-anchor="middle" font-size="38" font-weight="700" fill="#fff">{s}</text>'
    return f'''<h3 class="which">Which red line?</h3>
<p>There are two red lines. Use the one <b>nearest the UNO</b>. Only this wire is drawn here, so it's easy to see.</p>
{breadboard.which_red_line()}
<h3>Already in the wrong line?</h3>
<ol><li>Switch the module off.</li><li>Pull out only the end in the far red line.</li><li>Push that end into the red line nearest the UNO. The other end stays in <b>j27</b>.</li></ol>
<figure class="marked"><svg viewBox="0 0 1480 740" role="img" aria-label="Sahasra's board. One end of the red wire is in the far red line and has to move. The other end is in j27 and stays."><image href="{f}" width="1480" height="740"/>{spot(952, 226, "#d92b21")}{spot(1010, 328, "#1c8f4d")}<path d="M915 262C850 350 820 480 820 610" fill="none" stroke="#fff" stroke-width="22"/><path d="M790 596h60l-30 48z" fill="#d92b21" stroke="#fff" stroke-width="8"/><path d="M915 262C850 350 820 480 820 612" fill="none" stroke="#d92b21" stroke-width="12"/>{note(770, 60, 330, "Move this end", "#d92b21")}{note(1072, 300, 390, "This end stays: j27", "#1c8f4d")}{note(560, 654, 520, "to the red line on this side", "#d92b21")}</svg><figcaption>Sahasra's board. The other red line is at the bottom, just outside the photo.</figcaption></figure>'''


def point(words, spots):
    """An instruction as a button: tap it and its number lights up in the picture, or on the page."""
    lit = ", ".join(q for q in spots if isinstance(q, str) and q != "UNO")
    return f'<button type="button" aria-pressed="false" data-point{f""" data-lit="{esc(lit)}" """ if lit else ""}>{words}</button>'


def guide(g):
    g = ends(g)
    ids = [s["id"] for s in g["steps"]]
    assert len(set(ids)) == len(ids), f"{g['id']}: two steps share an id"
    idea = next(i for i in ideas if i["id"] == g["id"])
    clip = lambda s: f'https://www.youtube.com/watch?v={g["video"]}&t={s["clip"][0]}s'
    out = ""
    for n, s in enumerate(g["steps"], 1):
        if s.get("picture") == "parts":
            show = '<ul class="find-parts">' + "".join(
                f'<li><button type="button" aria-pressed="false" data-got="{p}"{" data-chip" if "L293D" in name else ""}><svg viewBox="-12 -20 {a["w"] + 24:.0f} {a["h"] + 40:.0f}" aria-hidden="true">{a["svg"]}</svg><span>{esc(name)}</span></button></li>'
                for p, name in s["parts"] for a in [picture.make(by_component[p]["art"])]) + "</ul>"
        elif s.get("bench"):
            show = ""
        else:
            show = f'<div class="stage" data-view="{" ".join(map(str, s["view"]))}"{f""" data-spin="{s['spin']}" """ if s.get("spin") else ""}></div>'
        code = ""
        if s.get("code"):
            ino = (ROOT / "src/guides" / f'{s["code"]}.ino').read_text(encoding="utf-8").strip()
            code = f'<div class="code"><button type="button" data-copy>Copy the code</button> <span role="status"></span><pre><code>{esc(ino)}</code></pre></div>'
        wires = '<ol class="wires">' + "".join(f"<li><label><input type='checkbox'> <span>{x}</span></label></li>" for x in [
            f"<b>{hole(w['from'])}</b> to <b>{hole(w['to'])}</b>" for w in g["board"] if w["kind"] == "wire"]) + "</ol>" if s.get("wires") else ""
        lab = "<div data-practice><h3>Practice on the screen</h3><p>The same circuit, spread out so you can see every wire.</p>" + re.sub(r"<details>.*?</details>", "", bench(idea).split("<h2>")[0], flags=re.S) + "</div>" if s.get("bench") else ""
        out += f'''<section class="step" id="{s["id"]}" data-step="{s["id"]}" aria-labelledby="t-{s["id"]}">
<h2 id="t-{s["id"]}" tabindex="-1"><span class="num">{n}</span> <span class="hl">{esc(s["title"])}</span></h2>
{f'<p class="safe">{s["warn"]}</p>' if s.get("warn") else ""}
<div class="side">{show}<ol class="do">{"".join(f"<li>{point(d, q)}</li>" for d, q in zip(s["do"], s["spots"], strict=True))}</ol></div>
{code}{wires}{lab}{which_red_line() if s.get("figure") == "which-red-line" else ""}
<p class="goal"><b>Done when:</b> {s["check"]}</p>
{photos(s)}
<div class="own" data-own></div>
<div class="more">
{f'<details><summary>It is not working</summary><ul>{"".join(f"<li>{x}</li>" for x in s["stuck"])}</ul></details>' if s.get("stuck") else ""}
<details><summary>Why do we do this?</summary><p>{s["why"]}</p>{f'<div class="lab model" data-model="{s["model"]}"></div>' if s.get("model") else ""}<p><a href="../{s["learn"][0]}">{esc(s["learn"][1])}</a></p></details>
{f'<p><a href="{esc(clip(s))}">Video at {s["clip"][0] // 60}:{s["clip"][0] % 60:02d}: {esc(s["clip"][1][0].lower() + s["clip"][1][1:])}</a></p>' if s.get("clip") else ""}
</div>
</section>
'''
        for link in [s["learn"][0]]:
            assert link.startswith(("ideas/", "concepts/", "components/")), link
    data = json.dumps(dict(id=g["id"], result=[s["id"] for s in g["steps"] if s.get("result")], **breadboard.places(g["board"])), ensure_ascii=False)
    page(f"projects/{g['page']}.html", f"{g['title']}: build it step by step", g["ask"], f'''<div class="wrap guide" data-guide="{esc(data)}">
<p class="crumb"><a href="index.html">Projects</a></p>
<h1 class="page">{esc(g["title"])}</h1>
<p class="ask text">{esc(g["ask"])}</p>
<nav class="trail" aria-label="Steps"><ol>{"".join(f'<li><a href="#{s["id"]}" title="{esc(s["title"])}" aria-label="Step {n}: {esc(s["title"])}">{n}</a></li>' for n, s in enumerate(g["steps"], 1))}</ol><p data-trail role="status">{len(ids)} small steps. Do one, press Done, and the next one opens.</p></nav>
<div id="drawing">{breadboard.draw(g["board"], ids, g["steps"])}</div>
{out}
<section class="step" id="finished" data-end hidden><h2 tabindex="-1"><span class="hl">You built it!</span></h2><p class="ask">Every step is done. Put your phone down and enjoy the breeze.</p><div data-album></div>
<p><a href="../ideas/index.html">Pick the next idea</a></p></section>
<p class="small">Made with help from <a href="https://www.youtube.com/watch?v={g["video"]}">{esc(g["credit"])}</a>. The steps, pictures and code here are our own, drafted with AI help. <a href="../ideas/{g["id"]}.html">See the experiment page</a> for the schematic.</p>
</div>''', "..", ("sims", "bench", "explore", "check", "guide"))


def hole(name):
    if name.startswith("uno."): return "UNO " + ("GND" if "GND" in name else "pin " + name[4:])
    if name.startswith("motor."): return "the motor's " + ("red wire" if name.endswith("red") else "black wire")
    if name.startswith("^"): return ("red" if "+" in name else "blue") + " line farthest from the UNO"
    return ("red" if name[0] == "+" else "blue") + " line nearest the UNO" if name[0] in "+-" else name


for g in guides:
    guide(g)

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
    theirs = [w for w in world if c["id"] in w["parts"]]
    people = (f'<p>Nearly everything in <a href="../ideas/world.html">Built around the world</a>.</p>' if c["id"] in ("uno", "breadboard", "jumper-wires", "resistor") else built(theirs) if theirs else "")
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
{"<h2>What people have built with it</h2>" + people if people else ""}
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
<h2>Finished projects</h2>
{finished(".")}
<ul class="list" data-finished="3"></ul><p><a href="projects/index.html">See all finished projects</a></p>
<h2>Understand it</h2>
<ul class="list">
<li><h3><a href="ideas/world.html">Built around the world</a></h3><p>{len(world)} real projects by people everywhere, grouped by interest, from easy to hard.</p></li>
<li><h3><a href="components/index.html">Components</a></h3><p>{len(components)} parts explained in detail: what's inside, how to wire them and how to test them.</p></li>
<li><h3><a href="concepts/index.html">Concepts</a></h3><p>{len(concepts)} ideas explained with everyday comparisons and sliders.</p></li>
<li><h3><a href="dictionary.html">Dictionary</a></h3><p>{len(notes)} technical terms in plain words.</p></li>
</ul></div>''', ".", ("led",))
print(f"{len(ideas)} ideas, {len(components)} components, {len(concepts)} concepts, {len(notes)} terms")
