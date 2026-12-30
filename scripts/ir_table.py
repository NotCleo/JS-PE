#!/usr/bin/env python3
# usage: ir_table.py <dir>: worst drop per net and at one cell, for each way to feed the tile (ir_drop.sh)
# fails if the flow's own figures do not come back, or if a net drops more than 5 % (docs/spec/verif_plan.md 9)
import csv
import os
import re
import sys

D = sys.argv[1]
VDD, LIMIT = 1.2, 0.05
CASE = {"flow": "every stripe node ideal (the flow's own check)", "edge": "stripes fed at one die edge only",
        "harness": "TopMetal1 straps as on the chip"}


def drops(case, net):
    # cell -> worst drop in mV over its supply terminals
    out, worst = {}, 0
    with open(os.path.join(D, "%s_%s.csv" % (case, net))) as f:
        for r in csv.DictReader(f):
            mv = abs(float(r["Voltage"]) - (VDD if net == "VPWR" else 0)) * 1000
            worst = max(worst, mv)
            out[r["Instance"]] = max(out.get(r["Instance"], 0), mv)
    return out, worst


def flow_figures():
    txt = open(os.path.join(D, "flow_irdrop.rpt")).read()
    return [float(v) * 1000 for v in re.findall(r"Worstcase IR drop: (\S+) V", txt)]


bad = []
print("| Tile fed by | VPWR | VGND | both at one cell | of 1.2 V |\n|---|---|---|---|---|")
for case, text in CASE.items():
    p, vp = drops(case, "VPWR")
    g, vg = drops(case, "VGND")
    both = max(v + g.get(i, 0) for i, v in p.items())
    print("| %s | %.3f mV | %.3f mV | %.3f mV | %.2f %% |" % (text, vp, vg, both, both / 12))
    if case == "flow" and any(abs(a - b) > 0.01 * b for a, b in zip(sorted((vp, vg)), sorted(flow_figures()))):
        bad.append("the flow's figures %s did not come back" % flow_figures())
    if max(vp, vg) > LIMIT * VDD * 1000:
        bad.append("%s: over %d %%" % (case, LIMIT * 100))
if len(flow_figures()) != 2:
    bad.append("no flow figures")
print("\n".join(bad))
sys.exit(bool(bad))
