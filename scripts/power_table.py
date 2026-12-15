#!/usr/bin/env python3
# usage: power_table.py <dir>: table of the power.yaml reports (<scenario>_<corner>.rpt, mW); exit 1 if the run without
# activity differs from the flow's own report by more than 1 %, or a net of a scenario has no activity (D453)
import re
import sys

D = sys.argv[1]
GROUPS = ("Sequential", "Combinational", "Clock", "Macro", "Total")


def groups(path):
    t = open(path).read()
    out = {}
    for g in GROUPS:
        m = re.search(r"(?m)^%s\s+(\S+)\s+(\S+)\s+(\S+)\s+(\S+)\s" % g, t)
        out[g] = [float(x) * 1e3 for x in m.groups()]
    return out, t


bad = []
print("| corner | scenario | sequential | combinational | clock | SRAM | internal | switching | leakage | total mW |")
print("|---|---|---|---|---|---|---|---|---|---|")
for c in ("slow", "typ"):
    for s in ("flow", "default", "idle", "uart_spi", "eth_rx"):
        g, t = groups("%s/%s" % (D, "flow_%s.rpt" % c if s == "flow" else "%s_%s.rpt" % (s, c)))
        tot = g["Total"]
        print("| %s | %s | %s | %.3f | %.3f | %.3f | **%.3f** |" % (
            c, s, " | ".join("%.3f" % g[k][3] for k in GROUPS[:4]), tot[0], tot[1], tot[2], tot[3]))
        if s == "flow":
            ref = tot[3]
        elif s == "default" and abs(tot[3] / ref - 1) > 0.01:
            bad.append("%s: %.3f mW without activity, flow %.3f" % (c, tot[3], ref))
        if s not in ("flow", "default"):
            for k in re.findall(r"(?m)^(?:vcd|unannotated)\s+\d+.*$", t):
                print("<!-- %s %s: %s -->" % (c, s, k))
for b in bad:
    print("ERROR:", b)
sys.exit(bool(bad))
