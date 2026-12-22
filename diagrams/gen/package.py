import json, os, subprocess
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
reg = json.load(open(f"{OUT}/_registry.json"))
names = {"01_concepts": "Concepts", "02_applications": "Applications", "03_protocols": "Protocols", "04_verification": "Verification"}
md = ["# Cleo diagrams", "",
      "Numbered flow diagrams (UML calls this a *communication diagram*: blocks, arrows, and numbered messages on the arrows). "
      "Every diagram comes in a light and a dark SVG; the `<picture>` snippets below pick the one that matches the reader's GitHub theme. "
      "PNG copies at 2x are rendered into `build/png/` (not committed). Regenerate from the repository root with "
      "`python3 diagrams/gen/run.py diagrams && python3 diagrams/gen/package.py diagrams` (needs Pillow, the Inter font and rsvg-convert); `python3 diagrams/gen/check.py diagrams` checks that every step in a list has its badge on the drawing and the other way round (in a fresh clone, without `_registry.json`, it first regenerates every diagram into a temporary directory).", ""]


def index_table():
    # the program index lives in PLAN.md, one source for both files
    t = open(f"{OUT}/PLAN.md").read().split("## Index:", 1)[1].split("\n## ", 1)[0]
    lines = t.splitlines()
    rows = [l for l in lines if l.startswith("|")]
    out = []
    for l in rows:
        c = l.rstrip().rstrip("|").rsplit("|", 1)
        n = c[1].strip()
        if os.path.exists(f"{OUT}/03_protocols/{n}.light.svg"):
            l = f"{c[0]}| [{n}](03_protocols/{n}.light.svg) |"
        out.append(l)
    return ["### Program index", "", lines[2].strip(), ""] + out + [""]


for folder in names:
    entries = [x for x in reg if x["folder"] == folder]
    if not entries:
        continue
    md += [f"## {names[folder]}", ""]
    for r in entries:
        b = f"{folder}/{r['name']}"
        md += [f"### {r['title']}", "", "<picture>",
               f'  <source media="(prefers-color-scheme: dark)" srcset="{b}.dark.svg">',
               f'  <img alt="{r["title"]}" src="{b}.light.svg">', "</picture>", ""]
        md += [f"- {x}" for x in r.get("bullets") or []] + ([""] if r.get("bullets") else [])
        md += ["<details><summary>Steps as a table</summary>", ""]
        for head, items in r["steps"] or []:
            if head:
                md += [f"**{head}**", ""]
            md += ["| Step | Where | What happens |", "|---|---|---|"]
            for n, where, txt in items:
                cell = lambda v: str(v).replace("|", "\\|")  # a literal | would split the table row
                md.append(f"| {n} | {cell(where)} | {cell(txt)} |")
            md.append("")
        md += ["</details>", ""]
        if r.get("sources"):
            md += [f"Sources: {r['sources']}", ""]
    if folder == "03_protocols":
        md += index_table()
open(f"{OUT}/DIAGRAMS.md", "w").write("\n".join(md))
for folder in names:
    if not os.path.isdir(f"{OUT}/{folder}"):
        continue
    for f in sorted(os.listdir(f"{OUT}/{folder}")):
        if f.endswith(".svg"):
            os.makedirs(f"{OUT}/build/png/{folder}", exist_ok=True)
            subprocess.run([os.environ.get("RSVG", "rsvg-convert"), "-z", "2", f"{OUT}/{folder}/{f}", "-o", f"{OUT}/build/png/{folder}/{f[:-4]}.png"], check=True)


print(len(reg), "diagrams")
