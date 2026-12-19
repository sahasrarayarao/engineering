"""Makes the 1200 x 630 preview picture that LinkedIn, X and others show for a project.

Run:  python tools/share_card.py let-it-glow
The project must be in src/projects.json. Needs Chrome or Edge.
"""
import html, json, pathlib, subprocess, sys, tempfile

ROOT = pathlib.Path(__file__).parent.parent
p = next(p for p in json.loads((ROOT / "src/projects.json").read_text(encoding="utf-8")) if p["id"] == sys.argv[1])
folder, esc = ROOT / "projects" / p["folder"], html.escape
browser = next(b for b in (r"C:\Program Files\Google\Chrome\Application\chrome.exe", r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
                           r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe") if pathlib.Path(b).exists())
card = f'''<!DOCTYPE html><meta charset="utf-8"><link rel="stylesheet" href="{(ROOT / "assets/style.css").as_uri()}">
<style>body{{width:1200px;height:630px;display:grid;grid-template-columns:540px 660px;overflow:hidden;background:#f7fafd}}
div{{padding:0 48px;align-self:center}}h1{{font-size:76px;margin:0 0 24px}}p{{font-size:32px;line-height:1.35;margin:0 0 28px}}b{{font-size:28px}}
img{{width:660px;height:630px;object-fit:cover;object-position:{p.get("photo_focus", "50% 50%")}}}</style>
<div><h1>{esc(p["title"])}</h1><p>{esc(p["about"])}</p><b>Built by Sahasra Rayarao</b></div><img src="{(folder / p["photo"]).as_uri()}">'''
with tempfile.TemporaryDirectory(ignore_cleanup_errors=True) as tmp:
    page = pathlib.Path(tmp, "card.html")
    page.write_text(card, encoding="utf-8")
    subprocess.run([browser, "--headless=new", "--disable-gpu", "--hide-scrollbars", "--allow-file-access-from-files", f"--user-data-dir={tmp}/profile",
                    "--virtual-time-budget=8000", "--window-size=1200,630", f"--screenshot={folder / 'share.png'}", page.as_uri()], check=True, capture_output=True)
print(folder / "share.png")
