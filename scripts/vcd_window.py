#!/usr/bin/env python3
# usage: vcd_window.py <in.vcd> <out.vcd>
# Power window of a VCD: times rebased so the first sample is 0, everything from $dumpoff on dropped
import sys

t0, last, hdr = None, 0, True
with open(sys.argv[1]) as f, open(sys.argv[2], "w") as o:
    for ln in f:
        if hdr:
            hdr = not ln.startswith("$enddefinitions")
        elif ln.startswith("#"):
            t = int(ln[1:])
            if t0 is None:
                t0 = t
            last = t - t0
            ln = "#%d\n" % last
        elif ln.startswith("$dumpoff"):
            break
        o.write(ln)
if not last:
    sys.exit("empty window")
print("%s: window %d time units" % (sys.argv[2], last))
