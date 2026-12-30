#!/usr/bin/env python3
# Prints the window around the longest low phase of SCL as a waveform and an edge log, one column per event.
# usage: show.py <repro_i2c.json> <set> <hold ms>   |   show.py <edges_*.txt of the bench (EDGES=1 run.sh vm ...)>
import json
import sys


def load():
    if len(sys.argv) == 2:
        rows = [x.split(None, 7) for x in open(sys.argv[1]) if " ms  scl " in x]
        return [(float(r[0]), int(r[3]), int(r[5]), (r[6] + " " + r[7]).strip()) for r in rows]
    x = next(x for x in json.load(open(sys.argv[1])) if x["set"] == sys.argv[2] and x["hold"] == int(sys.argv[3]))
    ev = [e.split(" ", 6) for e in x["edges"]]
    return [((int(e[0]) - int(ev[0][0])) / 1e6, int(e[1]), int(e[2]), e[6]) for e in ev]


def main():
    ev = [e for e in load() if "reads SCL" not in e[3]]
    low, start = [], None
    for k, e in enumerate(ev):
        if not e[1] and start is None:
            start = k
        elif e[1] and start is not None:
            low.append((e[0] - ev[start][0], start, k))
            start = None
    _, a, b = max(low)
    part = ev[max(0, a - 2):b + 7]
    out = {"SCL": "", "SDA": ""}
    for i, name in enumerate(out, 1):
        prev = part[0][i]
        for e in part:
            out[name] += ("/" if e[i] > prev else "\\" if e[i] < prev else "-_"[not e[i]]) + "_-"[e[i]] * 3
            prev = e[i]
    print("event %s" % "".join("%-4d" % k for k in range(1, len(part) + 1)))
    for name in out:
        print("%-5s %s" % (name, out[name]))
    for k, e in enumerate(part, 1):
        print("%4d %10.3f ms  SCL %d SDA %d  %s" % (k, *e))


main()
