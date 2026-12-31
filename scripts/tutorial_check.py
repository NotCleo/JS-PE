# The three programs of docs/04_isa.md section 14, run on the simulator exactly as printed there (D602); `make check` runs it.
# usage: tutorial_check.py
import os
import re
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, d) for d in ("host", "sw", "sw/tests")]
import scenario                                                     # noqa: E402

text = open(os.path.join(ROOT, "docs", "04_isa.md"), encoding="utf-8").read()
files = dict(re.findall(r"<!-- tutorial: (\S+) -->\n```\w+\n(.*?)\n```", text, re.S))
bad = []
with tempfile.TemporaryDirectory() as d:
    for name, body in files.items():
        with open(os.path.join(d, name), "w") as f:
            f.write(body + "\n")
    for name in (n for n in files if n.endswith(".yaml")):
        try:
            ok, out = scenario.run(os.path.join(d, name))
        except scenario.Conflict as x:
            ok, out = False, "\n".join(x.msgs)
        if not ok or out not in text:
            bad.append("%s: %s" % (name, "the page shows another result than" if ok else "fails"))
            print(out)
for b in bad:
    print("docs/04_isa.md 14,", b)
print("tutorial: %d files, %d problems" % (len(files), len(bad)))
sys.exit(bool(bad) or len(files) != 6)
