#!/usr/bin/env python3
# usage: ... | sdf_log.py <log>   (make sdf, D454): drops the per-entry SDF lines (over 100 MB), counts them, and fails on
# an SDF error, an annotation that is too small, a timing violation, an X captured by a register, or a missing summary
import re
import sys

n = {"wires": 0, "delays": 0, "errors": 0}
summary = None
with open(sys.argv[1], "w") as o:
    for ln in sys.stdin:
        if "SDF INFO" in ln:
            n["wires"] += "Created a vpiInterModPath" in ln
            n["delays"] += "Putting delay" in ln
            continue
        n["errors"] += "SDF ERROR" in ln or "Could not find" in ln
        if ln.startswith("TCHK summary"):
            summary = ln.strip()
        o.write(ln)
    line = "SDF: %d wires annotated, %d wire delay values, %d errors" % (n["wires"], n["delays"], n["errors"])
    o.write(line + "\n")
print(line)
print(summary or "no TCHK summary")
ok = not n["errors"] and n["wires"] > 40000 and n["delays"] > 90000 and summary and re.match(r"TCHK summary: 0 violations, 0 at the first clock edge, 0 X captured after 150 ns;", summary)
sys.exit(not ok)
