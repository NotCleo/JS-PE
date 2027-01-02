#!/usr/bin/env python3
# Work folder of one drawn protocol from sw/trial/template (docs/06_flexibility_trial.md run checklist).
# usage: new_protocol.py <pool id> | --dry <other id> [--ref] [--root DIR] [--now ISO]
# A pool id is refused before the draw instant (D421). --dry: any id outside the pool (template check, UART decoder;
# --ref: checked by a reference decoder like rows 16-25).
import argparse
import datetime
import os
import re
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from draw import POOL, GENESIS, PERIOD, ROUND                           # noqa: E402

DRAW = datetime.datetime.fromtimestamp(GENESIS + (ROUND - 1) * PERIOD, datetime.timezone.utc)
ROW = re.compile(r"^\| (\d+) \| `(\w+)` \| (.*?) \| (.*?) \| (.*?) \|$", re.M)
# template file (.py.txt: a placeholder is not valid Python) -> destination under the root; the reference decoder only for rows checked without sigrok
FILES = [("prog.s", "docs/spec/programs/{id}.s", 1), ("design.md", "docs/spec/programs/{id}_design.md", 1),
         ("iss.py.txt", "sw/tests/test_trial_{id}.py", 1), ("rtl.py.txt", "test/test_trial_{id}.py", 1),
         ("ref.py.txt", "sw/tests/trial_{id}_ref.py", 0)]


def pool_row(root, pid):
    for n, i, proto, req, chk in ROW.findall(open(os.path.join(root, "docs", "06_flexibility_trial.md")).read()):
        if i == pid:
            m = re.match(r"sigrok `(\w+)`", chk)
            return dict(ROW=n, PROTO=proto, REQUIRED=req, CHECKED=chk, DECODER=m.group(1) if m else "")
    sys.exit("%s is not in the pool table" % pid)


def refuse_before_draw(pid, now):
    if pid in POOL and now < DRAW:
        sys.exit("%s is a pool protocol: nothing is written before the draw (%s UTC, D421)" % (pid, DRAW.strftime("%Y-%m-%d %H:%M")))


def keep(text, sigrok):
    # lines marked #@sigrok or #@ref stay (marker removed) for their kind of row, the others go
    out = []
    for line in text.split("\n"):
        m = re.match(r"^(\s*)#@(sigrok|ref) ?(.*)$", line)
        if not m:
            out.append(line)
        elif (m.group(2) == "sigrok") == sigrok:
            out.append(m.group(1) + m.group(3))
    return "\n".join(out)


def make(root, pid, dry, now, ref=False):
    refuse_before_draw(pid, now)
    if dry:
        if pid in POOL:
            sys.exit("--dry takes an id outside the pool")
        v = dict(ROW="0", PROTO="template check", REQUIRED="-", CHECKED="reference decoder" if ref else "sigrok `uart`",
                 DECODER="" if ref else "uart")
    else:
        v = pool_row(root, pid)
    sigrok = bool(v["DECODER"])
    v.update(ID=pid, SEED=str(1000 + int(v["ROW"])),
             CHECK5=("sigrok-cli on the RTL pads (`sigrok_case` in the RTL test), `make sigrok M=test_trial_%s`" % pid) if sigrok
             else "reference decoder sw/tests/trial_%s_ref.py on the RTL pad levels" % pid)
    todo = [(os.path.join(HERE, "template", t), os.path.join(root, d.format(id=pid)))
            for t, d, always in FILES if always or not sigrok]
    for _, dst in todo:
        if os.path.exists(dst):
            sys.exit("exists: " + dst)
    for src, dst in todo:
        text = keep(open(src).read(), sigrok)
        for k, x in v.items():
            text = text.replace("@%s@" % k, x)
        left = re.findall(r"@[A-Z0-9]+@", text)
        assert not left, (src, left)
        with open(dst, "w") as f:
            f.write(text)
        print("wrote", os.path.relpath(dst, root))
    mk = os.path.join(root, "test", "Makefile")
    s = open(mk).read()
    # in front: the trial modules must be imported before the others (comment in test/Makefile)
    s, n = re.subn(r"^(COCOTB_TEST_MODULES = )", r"\1test_trial_%s," % pid, s, count=1, flags=re.M)
    assert n == 1, "COCOTB_TEST_MODULES not found in test/Makefile"
    open(mk, "w").write(s)
    print("added test_trial_%s to COCOTB_TEST_MODULES" % pid)
    return sigrok


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("pid", nargs="?")
    ap.add_argument("--dry")
    ap.add_argument("--ref", action="store_true")
    ap.add_argument("--root", default=os.path.dirname(os.path.dirname(HERE)))
    ap.add_argument("--now")
    a = ap.parse_args(argv)
    pid = a.dry or a.pid
    if not pid or (a.dry and a.pid):
        sys.exit(__doc__.split("\n")[1])
    now = datetime.datetime.fromisoformat(a.now) if a.now else datetime.datetime.now(datetime.timezone.utc)
    sigrok = make(a.root, pid, bool(a.dry), now, a.ref)
    print("""next, from the repo root (checklist order):
  JSPE_LINT=error python3 -m pytest sw/tests/test_trial_%(i)s.py
  make -C test COCOTB_TEST_MODULES=test_trial_%(i)s && python3 -m cocotb_tools.check_results test/results.xml
  make gl-all M=test_trial_%(i)s        (netlist first: make gl-fetch RUN=<GDS run of this src/>)""" % dict(i=pid)
          + ("\n  make sigrok M=test_trial_%s" % pid if sigrok else ""))


if __name__ == "__main__":
    main(sys.argv[1:])
