# Checks the committed diagrams, standard library only: every step of a table in README.md has its badge on the drawing
# and the other way round, every drawing exists in both themes and is in the table of its folder, every drawn pin is in the pin table of
# docs/18_wiring.md, and no table cell can break between a number and its unit.
# usage: check.py [--regen | --templates]; --regen also draws everything into a temporary directory and compares it with the committed
# files, --templates runs every script of diagrams/template/ (both need Pillow, schemdraw and a font: Inter or DejaVu Sans).
import glob
import os
import re
import subprocess
import sys
import tempfile
import xml.dom.minidom
from collections import Counter

GEN = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS = os.path.dirname(GEN)
KINDS = ["application", "concept", "protocol", "schematic", "software", "verification", "wiring"]  # scripts of diagrams/template/
# drawing badges have cx with one decimal; step-list badges an integer cx
BADGE = re.compile(r'<circle cx="([\d.]+)" cy="[\d.]+" r="1[02]" fill="#D85A30"/><text [^>]*>([^<]+)</text>')
UNIT = re.compile(r"(?<![\w.])(\d[\d.,/]*) (?=(?:[mkMµ]?V|[mµ]?A|[mµ]?W|[kM]?Ω|[kMG]?Hz|[mnpµ]?s|[npµ]F|[mµ]m|[kM]?baud|[kM]bit/s|[kM]B(?:/s)?|"
                  r"bits?|bytes?|words?|clk|clocks?|min|h|%)(?![\w/]))")


def nb(t):
    # no-break space (U+00A0) between a number and its unit
    return UNIT.sub("\\1\u00a0", t)


def steps_of(md):
    # {folder/name: [step numbers]} of the numbered diagrams of README.md
    got = {}
    for sec in re.split(r"(?m)^### ", md.split("\n## Steps of the numbered diagrams\n", 1)[1])[1:]:
        m = re.search(r'src="([\w/]+)\.light\.svg"', sec)
        got[m.group(1)] = [n for n in re.findall(r"(?m)^\| ([^|]+?) \| ", sec.split("\nSources:", 1)[0]) if n not in ("Step", "i")]
    return got


def badge_errors(name, listed, svg):
    drawn = Counter(t for cx, t in BADGE.findall(svg) if "." in cx)
    listed = Counter(listed)
    key = lambda s: (len(s), s)
    bad = []
    for what, ns in (("not drawn", set(listed) - set(drawn)), ("not in the step list", set(drawn) - set(listed)),
                     ("listed twice", {n for n, c in listed.items() if c > 1})):
        if ns:
            bad.append(f"{name}: {what}: " + ", ".join(sorted(ns, key=key)))
    return bad


def committed(top=DIAGRAMS):
    md = open(f"{top}/README.md", encoding="utf-8").read()
    steps, bad, listed = steps_of(md), [], []
    for folder, body in re.findall(r"(?ms)^## (\d\d_\w+)\n(.*?)(?=^## )", md):
        listed += [f for f in re.findall(r"\]\(([\w/]+\.(?:light\.svg|dark\.svg|png))\)", body) if f.startswith(folder + "/")]
    have = {os.path.relpath(p, top) for x in ("svg", "png") for p in glob.glob(f"{top}/[0-9][0-9]_*/**/*.{x}", recursive=True)}
    bad += [f"{f}: missing" for f in sorted(set(listed) - have)] + [f"{f}: not in the table of its folder in README.md" for f in sorted(have - set(listed))]
    bad += [f"{f}: listed twice" for f, c in Counter(listed).items() if c > 1]
    for name in steps:
        if f"{name}.light.svg" in have:
            bad += badge_errors(name, steps[name], open(f"{top}/{name}.light.svg", encoding="utf-8").read())
        else:
            bad.append(f"{name}: steps in README.md, no drawing")
    bad += [f"README.md:{n}: a cell can break between a number and its unit" for n, l in enumerate(md.splitlines(), 1) if l.startswith("|") and UNIT.search(l)]
    return steps, {f.split(".")[0] for f in listed} - set(steps), bad


def regen():
    # draw into a temporary directory: README.md and every SVG equal the committed ones
    bad = []
    with tempfile.TemporaryDirectory(prefix="cleo-dg-") as out:
        subprocess.run([sys.executable, os.path.join(GEN, "run.py"), out], check=True)
        for p in sorted(glob.glob(f"{out}/**/*.svg", recursive=True)) + [f"{out}/README.md"]:
            f = os.path.relpath(p, out)
            if not os.path.exists(f"{DIAGRAMS}/{f}") or open(f"{DIAGRAMS}/{f}").read() != open(p).read():
                bad.append(f"{f}: differs from the generator")
    return bad


def templates():
    # every script of diagrams/template/ runs and writes a light and a dark SVG with the same badges as its step list
    src = f"{DIAGRAMS}/template"
    have = sorted(os.path.basename(p)[:-3] for p in glob.glob(f"{src}/*.py"))
    bad = [f"template/{k}.py: not in KINDS of check.py, or missing" for k in sorted(set(have) ^ set(KINDS))]
    with tempfile.TemporaryDirectory(prefix="cleo-dg-") as out:
        for k in have:
            r = subprocess.run([sys.executable, f"{src}/{k}.py", out], capture_output=True, text=True)
            if r.returncode:
                bad.append(f"template/{k}.py: exit {r.returncode}: {(r.stdout + r.stderr).strip()[-300:]}")
            for th in ("light", "dark"):
                p = f"{out}/{k}.{th}.svg"
                if not os.path.exists(p):
                    bad.append(f"template/{k}.py: no {th} SVG")
                    continue
                svg = open(p, encoding="utf-8").read()
                xml.dom.minidom.parseString(svg.encode())
                listed = [t for cx, t in BADGE.findall(svg) if "." not in cx and t != "i"]
                bad += badge_errors(f"template/{k}.py ({th})", listed, svg) + ([] if listed else [f"template/{k}.py ({th}): no steps"])
    print(f"template scripts: {len(have)}, {len(bad)} findings")
    return bad


if __name__ == "__main__":
    import external
    if "--templates" in sys.argv[1:]:
        bad = templates()
        print("\n".join(bad))
        sys.exit(1 if bad else 0)
    steps, other, bad = committed()
    bad += external.check(os.path.dirname(DIAGRAMS))
    if "--regen" in sys.argv[1:]:
        bad += regen()
    print("\n".join(bad + [f"diagrams: {len(steps)} numbered, {len(other)} other drawings, {len(bad)} findings"]))
    sys.exit(1 if bad else 0)
