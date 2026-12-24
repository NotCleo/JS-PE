import json, os, re, sys
from collections import Counter

# registry steps vs badges drawn in each SVG (drawing badges have cx with one decimal; step-list badges an integer cx)
OUT = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
BADGE = re.compile(r'<circle cx="([\d.]+)" cy="[\d.]+" r="1[02]" fill="#D85A30"/><text [^>]*>([^<]+)</text>')
if not os.path.exists(f"{OUT}/_registry.json"):
    # fresh clone: the registry is not committed, so generate everything into a temp dir and check that
    import subprocess, tempfile
    REPO = OUT
    OUT = tempfile.mkdtemp(prefix="cleo-dg-")
    subprocess.run([sys.executable, os.path.join(os.path.dirname(os.path.abspath(__file__)), "run.py"), OUT], check=True)
else:
    REPO = None
bad = 0
reg = json.load(open(f"{OUT}/_registry.json"))
for r in reg:
    if REPO:
        for th in ("light", "dark"):
            f = f"{r['folder']}/{r['name']}.{th}.svg"
            if not os.path.exists(f"{REPO}/{f}") or open(f"{REPO}/{f}").read() != open(f"{OUT}/{f}").read():
                bad += 1
                print(f"{f}: committed SVG differs from the generator")
    svg = open(f"{OUT}/{r['folder']}/{r['name']}.light.svg").read()
    drawn = Counter(t for cx, t in BADGE.findall(svg) if "." in cx)
    listed = Counter(str(n) for _, items in r["steps"] or [] for n, _, _ in items if n != "i")
    msg = []
    if set(listed) - set(drawn):
        msg.append("not drawn: " + ", ".join(sorted(set(listed) - set(drawn), key=lambda s: (len(s), s))))
    if set(drawn) - set(listed):
        msg.append("not in the step list: " + ", ".join(sorted(set(drawn) - set(listed), key=lambda s: (len(s), s))))
    dup = [n for n, c in listed.items() if c > 1]
    if dup:
        msg.append("listed twice: " + ", ".join(dup))
    if msg:
        bad += 1
        print(f"{r['folder']}/{r['name']}: " + "; ".join(msg))
import external
for r in json.load(open(f"{OUT}/_parts.json")):
    for th in ("light", "dark"):
        f = f"{r['folder']}/{r['name']}.{th}.svg"
        if not os.path.exists(f"{REPO or OUT}/{f}"):
            bad += 1
            print(f"{f}: missing")
        elif REPO and r["folder"] != "schematics/spice" and open(f"{REPO}/{f}").read() != open(f"{OUT}/{f}").read():
            bad += 1
            print(f"{f}: committed SVG differs from the generator")
pins = external.check(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", ".."))
bad += len(pins)
print("\n".join(pins) or "every drawn pin is in the README pin table")
print(f"{len(reg)} diagrams, {bad} with step / badge mismatches")
sys.exit(1 if bad else 0)
