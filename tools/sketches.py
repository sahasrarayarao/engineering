"""Compiles the sample code of every component and step-by-step guide for the UNO. GitHub runs this after each change (.github/workflows/samples.yml).

python tools/sketches.py out        writes one sketch folder for each sample into out/
python tools/sketches.py out build  also compiles them, which needs arduino-cli
"""
import json, os, pathlib, re, subprocess, sys

ROOT, OUT = pathlib.Path(__file__).parent.parent, pathlib.Path(sys.argv[1])
names = []
for block in re.split(r"^= ", (ROOT / "src/components.txt").read_text(encoding="utf-8"), flags=re.M)[1:]:
    code = "".join(line[4:] + "\n" for line in block.splitlines() if line.startswith("    "))
    if code:
        name = block.split("|")[0].strip()
        (OUT / name).mkdir(parents=True, exist_ok=True)
        (OUT / name / f"{name}.ino").write_text(code, encoding="utf-8", newline="\n")
        names.append(name)
for f in sorted((ROOT / "src/guides").glob("*.ino")):
    (OUT / f.stem).mkdir(parents=True, exist_ok=True)
    (OUT / f.name.replace(".ino", "") / f.name).write_text(f.read_text(encoding="utf-8"), encoding="utf-8", newline="\n")
    names.append(f.stem)
print(len(names), "sketches")

if sys.argv[2:] == ["build"]:
    rows, failed = [], []
    for name in names:
        run = subprocess.run(["arduino-cli", "compile", "--fqbn", "arduino:avr:uno", "--warnings", "default", "--json", str(OUT / name)], capture_output=True, text=True)
        try: reply = json.loads(run.stdout)
        except ValueError: reply = {}
        size = {s["name"]: s for s in (reply.get("builder_result") or {}).get("executable_sections_size") or []}
        used = " | ".join(f'{size[k]["size"]} of {size[k]["max_size"]}' if k in size else "" for k in ("text", "data"))
        notes = (reply.get("compiler_err") or run.stderr or "").strip()
        rows.append(f"| {name} | {'failed' if run.returncode else 'compiles'} | {used} |")
        print(rows[-1])
        if notes: print(notes)
        if run.returncode: failed.append(name)
    total = f"{len(names) - len(failed)} of {len(names)} samples compile for the UNO"
    print(total, *failed)
    if os.environ.get("GITHUB_STEP_SUMMARY"):
        with open(os.environ["GITHUB_STEP_SUMMARY"], "a", encoding="utf-8") as f:
            f.write(f"## {total}\n\n| Sample | Result | Program bytes | Memory bytes |\n|---|---|---|---|\n" + "\n".join(rows) + "\n")
    sys.exit(bool(failed) or not names)
