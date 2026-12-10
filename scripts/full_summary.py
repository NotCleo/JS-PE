#!/usr/bin/env python3
# Counts only, for .github/workflows/full.yaml. usage: full_summary.py line <kind> <shard> <log> | merge <dir>
import glob
import json
import re
import sys


def parse(log):
    t = open(log, errors="replace").read()
    m = re.findall(r"PASS: PASS (\d+), FAIL (\d+), SKIP (\d+) of", t) or re.findall(r"(?:PASS|FAIL|NONE RUN): PASS (\d+), FAIL (\d+), SKIP (\d+)", t)
    if m:
        p, f, s = map(int, m[-1])
    else:
        c = {k: 0 for k in ("passed", "failed", "skipped", "error", "errors")}
        for n, k in re.findall(r"(\d+) (passed|failed|skipped|errors?)\b", t.splitlines()[-1] if t.strip() else ""):
            c[k] = int(n)
        p, f, s = c["passed"], c["failed"] + c["error"] + c["errors"], c["skipped"]
    clk = sum(int(x) for x in re.findall(r"random system: \d+ seeds, (\d+) clk", t)) + sum(int(x) for x in re.findall(r"random: (\d+) clk in lockstep", t))
    return {"pass": p, "fail": f, "skip": s, "clk": clk}


if sys.argv[1] == "line":
    kind, shard, log = sys.argv[2:5]
    r = dict(kind=kind, shard=shard, **parse(log))
    print(json.dumps(r))
elif sys.argv[1] == "merge":
    rows = [json.loads(l) for f in sorted(glob.glob(sys.argv[2] + "/**/*.json", recursive=True)) for l in open(f) if l.strip()]
    kinds = sorted({r["kind"] for r in rows})
    print("| job | shards | pass | fail | skip | clocks |\n|---|---|---|---|---|---|")
    for k in kinds:
        rs = [r for r in rows if r["kind"] == k]
        print(f"| {k} | {len(rs)} | {sum(r['pass'] for r in rs)} | {sum(r['fail'] for r in rs)} | {sum(r['skip'] for r in rs)} | {sum(r['clk'] for r in rs) or ''} |")
    sys.exit(1 if any(r["fail"] for r in rows if r["kind"] != "gl-x") else 0)
