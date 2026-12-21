import json, os, subprocess
import sys
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
reg = json.load(open(f"{OUT}/_registry.json"))
names = {"01_concepts": "Concepts", "02_use_cases": "Use cases", "03_protocols": "Protocols"}
md = ["# Cleo diagrams", "",
      "Numbered flow diagrams (UML calls this a *communication diagram*: blocks, arrows, and numbered messages on the arrows). "
      "Every diagram comes in a light and a dark SVG; the `<picture>` snippets below pick the one that matches the reader's GitHub theme. "
      "PNG copies at 2x are rendered into `build/png/` (not committed). Regenerate from the repository root with "
      "`python3 diagrams/gen/run.py diagrams && python3 diagrams/gen/package.py diagrams` (needs Pillow, the Inter font and rsvg-convert).", ""]
for folder in names:
    md += [f"## {names[folder]}", ""]
    for r in [x for x in reg if x["folder"] == folder]:
        b = f"{folder}/{r['name']}"
        md += [f"### {r['title']}", "", "<picture>",
               f'  <source media="(prefers-color-scheme: dark)" srcset="{b}.dark.svg">',
               f'  <img alt="{r["title"]}" src="{b}.light.svg">', "</picture>", ""]
        md += ["<details><summary>Steps as a table</summary>", ""]
        for head, items in r["steps"] or []:
            if head:
                md += [f"**{head}**", ""]
            md += ["| Step | Where | What happens |", "|---|---|---|"]
            for n, where, txt in items:
                md.append(f"| {n} | {where} | {txt} |")
            md.append("")
        md += ["</details>", ""]
open(f"{OUT}/DIAGRAMS.md", "w").write("\n".join(md))
for folder in names:
    for f in sorted(os.listdir(f"{OUT}/{folder}")):
        if f.endswith(".svg"):
            os.makedirs(f"{OUT}/build/png/{folder}", exist_ok=True)
            subprocess.run([os.environ.get("RSVG", "rsvg-convert"), "-z", "2", f"{OUT}/{folder}/{f}", "-o", f"{OUT}/build/png/{folder}/{f[:-4]}.png"], check=True)


print(len(reg), "diagrams")
