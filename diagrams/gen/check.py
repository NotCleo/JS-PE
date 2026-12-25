# Checks the committed diagrams, standard library only: every step of a table in DIAGRAMS.md has its badge on the drawing
# and the other way round, every drawing exists in both themes and is listed, every drawn pin is in the pin table of docs/INTERFACING.md.
# usage: check.py [--regen]; --regen also draws everything into a temporary directory and compares it with the committed
# SVGs (needs Pillow, schemdraw and the Inter font). A _registry.json or _parts.json left in diagrams/ is never read.
import glob
import json
import os
import re
import subprocess
import sys
import tempfile
from collections import Counter

import external

GEN = os.path.dirname(os.path.abspath(__file__))
DIAGRAMS = os.path.dirname(GEN)
# drawing badges have cx with one decimal; step-list badges an integer cx
BADGE = re.compile(r'<circle cx="([\d.]+)" cy="[\d.]+" r="1[02]" fill="#D85A30"/><text [^>]*>([^<]+)</text>')
UNLISTED = {"layout", "isa"}  # layout map, Pmod headers, instruction formats: shown elsewhere


def steps_of(md):
    # {folder/name: [step numbers]} of the numbered diagrams of DIAGRAMS.md
    got = {}
    for sec in re.split(r"(?m)^### ", md.split("\n## External parts and wiring", 1)[0])[1:]:
        m = re.search(r'src="([\w/]+)\.light\.svg"', sec)
        if m:
            got[m.group(1)] = [n for n in re.findall(r"(?m)^\| ([^|]+?) \| ", sec.split("\n### ", 1)[0].split("\nSources:", 1)[0])
                               if n not in ("Step", "i")]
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
    md = open(f"{top}/DIAGRAMS.md").read()
    steps, bad = steps_of(md), []
    parts = re.findall(r"\]\(([\w/]+)\.light\.svg\) \|", md.split("\n## External parts and wiring", 1)[1])
    for name in list(steps) + parts:
        gone = [th for th in ("light", "dark") if not os.path.exists(f"{top}/{name}.{th}.svg")]
        bad += [f"{name}.{th}.svg: missing" for th in gone]
        if name in steps and "light" not in gone:
            bad += badge_errors(name, steps[name], open(f"{top}/{name}.light.svg").read())
    have = {os.path.relpath(p, top)[:-10] for p in glob.glob(f"{top}/**/*.light.svg", recursive=True)}
    have = {n for n in have if n.split("/")[0] not in UNLISTED | {"build"}}
    bad += [f"{n}: not listed in DIAGRAMS.md" for n in sorted(have - set(steps) - set(parts))]
    return steps, parts, bad


def regen(steps, parts):
    # draw into a temporary directory; every SVG and every step list equals the committed one
    bad = []
    with tempfile.TemporaryDirectory(prefix="cleo-dg-") as out:
        subprocess.run([sys.executable, os.path.join(GEN, "run.py"), out], check=True)
        reg = json.load(open(f"{out}/_registry.json"))
        new = {f"{r['folder']}/{r['name']}": [str(n) for _, items in r["steps"] or [] for n, _, _ in items if n != "i"] for r in reg}
        plist = {f"{r['folder']}/{r['name']}" for r in json.load(open(f"{out}/_parts.json"))}
        bad += [f"{n}: step list of DIAGRAMS.md differs from the generator" for n in sorted(set(new) | set(steps)) if new.get(n) != steps.get(n)]
        bad += [f"{n}: in only one of DIAGRAMS.md and the generator" for n in sorted(plist ^ set(parts))]
        for p in sorted(glob.glob(f"{out}/**/*.svg", recursive=True)):
            f = os.path.relpath(p, out)
            if not os.path.exists(f"{DIAGRAMS}/{f}") or open(f"{DIAGRAMS}/{f}").read() != open(p).read():
                bad.append(f"{f}: committed SVG differs from the generator")
    return bad


if __name__ == "__main__":
    steps, parts, bad = committed()
    bad += external.check(os.path.dirname(DIAGRAMS))
    if "--regen" in sys.argv[1:]:
        bad += regen(steps, parts)
    print("\n".join(bad + [f"diagrams: {len(steps)} numbered, {len(parts)} schematics, wiring guides and plots, {len(bad)} findings"]))
    sys.exit(1 if bad else 0)
