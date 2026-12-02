#!/usr/bin/env python3
# Verilator coverage files -> points per RTL module (src/*.v) and type, hit / total. A point is identified by file,
# line, column, type and comment, so the four engine instances count once (hit in any). usage: cov_summary.py <dat...>
import collections
import re
import sys

TYPES = ("line", "branch", "expr", "toggle")


def points(path):
    d = open(path, encoding="latin-1").read()
    for m in re.finditer(r"C '([^']*)' (\d+)", d):
        kv = dict(x.split("\x02", 1) for x in m.group(1).split("\x01") if "\x02" in x)
        f = kv.get("f", "").rsplit("/", 1)[-1]
        if not re.match(r"(jspe_\w+|tt_um_\w+)\.v$", f):
            continue
        typ = kv.get("page", "").split("/")[0].replace("v_", "")
        yield (f[:-2], typ, kv.get("l"), kv.get("n"), kv.get("o")), int(m.group(2))


def main():
    hit = collections.defaultdict(int)
    for p in sys.argv[1:]:
        for k, n in points(p):
            hit[k] = max(hit[k], n)
    tab = collections.defaultdict(lambda: [0, 0])
    for (mod, typ, *_), n in hit.items():
        tab[(mod, typ)][0] += n > 0
        tab[(mod, typ)][1] += 1
    mods = sorted({m for m, _ in tab})
    print("module " + " ".join("%s_hit %s_total" % (t, t) for t in TYPES))
    for m in mods:
        print(m + " " + " ".join("%d %d" % tuple(tab.get((m, t), (0, 0))) for t in TYPES))
    print("Total " + " ".join("%d %d" % (sum(tab[(m, t)][0] for m in mods if (m, t) in tab),
                                          sum(tab[(m, t)][1] for m in mods if (m, t) in tab)) for t in TYPES))


if __name__ == "__main__":
    main()
