# What a reader types, run as printed, and its output compared with the page (D602, D665); `make check` runs it.
# - docs/03_isa.md section 14: its programs and benches equal template/first/, and each bench gives the output on the page
# - template/README.md, "First program in 15 minutes": each sh block whose output follows in a text block
# - the line of the listing that the guide and the write-up quote for the template of a new protocol
# - README.md shows template/first/general.s as it is
# usage: tutorial_check.py [--no-setup]    --no-setup: leave out the commands that cleo.sh refuses without ./cleo.sh setup (exit status 2)
import os
import re
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("host", "sw", "sw/tests")]
import jspe_asm                                                     # noqa: E402
import scenario                                                     # noqa: E402

os.chdir(ROOT)
ISA, GUIDE, FIRST = "docs/03_isa.md", "template/README.md", "template/first"
bad, left = [], []


def read(p):
    with open(p, encoding="utf-8") as f:
        return f.read()


text = read(ISA)
files = dict(re.findall(r"<!-- tutorial: (\S+) -->\n```\w+\n(.*?)\n```", text, re.S))
for name, body in files.items():
    if not os.path.exists(f"{FIRST}/{name}") or read(f"{FIRST}/{name}") != body + "\n":
        bad.append(f"{ISA} 14, {name}: differs from {FIRST}/{name}")
for name in sorted(n for n in os.listdir(FIRST) if n.endswith(".yaml")):
    try:
        ok, out = scenario.run(f"{FIRST}/{name}")
    except scenario.Conflict as x:
        ok, out = False, "\n".join(x.msgs)
    if not ok or name in files and out not in text:
        bad.append("%s/%s: %s" % (FIRST, name, "the page shows another result than" if ok else "fails"))
        print(out)

with tempfile.TemporaryDirectory() as d:                            # the template becomes the program "demo" of the guide
    with open(f"{d}/demo.s", "w", encoding="utf-8") as f:
        f.write(read("sw/trial/template/prog.s").replace("@ID@", "demo"))
    want = next(x for x in jspe_asm.assemble([f"{d}/demo.s"]).lst_text().split("\n") if x.startswith("deadline "))
for p in (GUIDE, "docs/01_writeup.md"):
    if want not in read(p):
        bad.append(f"{p}: the listing of the template says: {want}")

if "```text\n" + read(FIRST + "/general.s") + "```" not in read("README.md"):
    bad.append("README.md: the general template differs from %s/general.s" % FIRST)

part = read(GUIDE).split("## First program in 15 minutes\n", 1)[1].split("\n## ", 1)[0]
steps = re.findall(r"```sh\n([^`]*?)\n```\n\n```text\n(.*?)\n```", part, re.S)


def step(s):
    cmd, out = s[0].replace("build/tutorial/", FIRST + "/"), s[1].split("\n")
    if "scenario" in cmd:                                           # its RTL run is in docs.yaml and in the system tests
        cmd, out = cmd + " BACKEND=iss", [x for x in out if not x.startswith("PASS: ")]
    r = subprocess.run(cmd, shell=True, capture_output=True, text=True)
    if r.returncode == 2 and "--no-setup" in sys.argv:
        left.append(s[0])
        return []
    return ["%s: %s: not in its output: %s" % (GUIDE, s[0], x) for x in out if x not in r.stdout.split("\n")]


with ThreadPoolExecutor(4) as pool:
    bad += [x for r in pool.map(step, steps) for x in r]
print("\n".join(bad + ["left out, not set up: " + x for x in left] + ["tutorial: %d files, %d commands with their output, %d problems" % (len(files), len(steps) - len(left), len(bad))]))
sys.exit(bool(bad) or len(files) != 6 or len(steps) < 6)
