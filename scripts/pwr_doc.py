#!/usr/bin/env python3
# usage: pwr_doc.py <run id>: docs/scenarios/power.csv + workloads.yaml -> the "Per scenario" part of docs/17_power.md
import csv, os, sys

import cycles, power_scn, scn_load
from mdblock import fit_tables

ROOT, RUN = power_scn.ROOT, sys.argv[1]
DOC = os.path.join(ROOT, "docs", "17_power.md")
A, B = "<!-- per scenario: written by scripts/pwr_doc.py -->\n", "<!-- end of per scenario -->\n"
rows = {r["id"]: r for r in scn_load.rows()}
pw = {r["workload"]: r for r in csv.DictReader(open(os.path.join(cycles.SCN, "power.csv")))}
win = {r["id"]: r["clocks"] for r in csv.DictReader(open(os.path.join(cycles.SCN, "activity.csv")))}
loads = power_scn.workloads()
main = {k: v for k, v in loads.items() if "stands_in" not in v and v.get("window") != "load"}
mw = lambda n, c: "%.2f mW" % float(pw[n][c])
n = sum(1 + len(v["members"]) for v in main.values())
at50 = [float(pw[k]["typ"]) for k in main if rows[k]["clock"] == "50 MHz"]
lo, hi = (f((float(pw[k]["typ"]), k) for k in main if rows[k]["clock"] == "50 MHz") for f in (min, max))
o = ["## Per scenario", "",
     "- Gate level, [power run %s](https://github.com/NotCleo/JS-PE/actions/runs/%s): %d scenario workloads (+%d load workload, %d check runs) stand for the %d scenarios of [timing 5](15_timing.md#5-cycle-counts-per-scenario) that have a recorded run.\n- At 50 MHz the typical corner lies between %.2f mW (`%s`) and %.2f mW (`%s`)."
     % (RUN, RUN, len(main), sum(v.get("window") == "load" for v in loads.values()), sum("stands_in" in v for v in loads.values()), n, lo[0], lo[1], hi[0], hi[1]), ""]
fam = {}
for k in main:
    fam.setdefault(rows[k]["family"], []).append(k)
for f, ks in fam.items():
    clocks = {rows[k]["clock"] for k in ks}
    base = "50 MHz" if "50 MHz" in clocks else sorted(clocks)[0]
    o += ["### " + f, "", "Clock %s%s." % (base, "" if clocks == {base} else " unless the row says otherwise"), "",
          "| Workload | Slow | Typical | Fast |", "|---|---|---|---|"]
    for k in ks:
        c = rows[k]["clock"]
        o.append("| `%s`%s | %s | %s | %s |" % (k, "" if c == base else " (%s)" % c, mw(k, "slow"), mw(k, "typ"), mw(k, "fast")))
    o.append("")
o += ["### What each workload stands for", "",
      "Scenarios with similar activity share a workload: pad edges, instructions and memory reads within 200 per 10 000 clocks, or within 25 % of the workload's value where that is more; host bytes count as 5; same clock ([activity.csv](scenarios/activity.csv), measured on the ISS).", "",
      "| Workload | Also stands for |", "|---|---|"]
o += ["| `%s` | %s |" % (k, ", ".join("`%s`" % m for m in v["members"]) or "itself only") for k, v in main.items()]
o += ["", "What the sharing costs: the eight scenarios farthest from their workload were run as well.", "",
      "| Scenario | Own run, typical | Its workload, typical | Difference |", "|---|---|---|---|"]
diff = []
for k, v in loads.items():
    if "stands_in" in v:
        a, b = float(pw[k]["typ"]), float(pw[v["stands_in"]]["typ"])
        diff.append(abs(a - b) / a * 100)
        o.append("| `%s` | %.2f mW | %.2f mW (`%s`) | %+.1f %% |" % (v["scenario"], a, b, v["stands_in"], (b - a) / a * 100))
o += ["", "Largest difference: %.1f %%." % max(diff), ""]
s = open(DOC).read()
open(DOC, "w").write(s[:s.index(A) + len(A)] + "\n" + fit_tables("\n".join(o)) + "\n" + s[s.index(B):])
print(len(main), "workloads,", n, "scenarios, largest difference %.1f %%" % max(diff))
