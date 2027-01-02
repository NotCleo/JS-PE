# Results -> pages. usage: report.py <results folder> [--check] | report.py --pages
#   without --check: takes the runs into results.json and writes the tables of docs/11_driver_bench.md and runs.md
#   --check (CI): the runs in the folder must end as the ones in results.json did
#   --pages: only writes the pages from results.json
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, "scripts")]
from mdblock import nb, put                                                    # noqa: E402
import verdicts                                                                # noqa: E402

KEEP = ("first", "second", "part", "part2", "changed", "good", "wire", "wire2", "log", "state", "clk", "exit", "bit_s")
NOISE = ("audit", "pdev(0)", "devid(", "Device attached", "SetAddress Request", "device strings", "stop threads", "release socket",
         "disconnect device", "unlink->seqnum", "urb->status", "kauditd")         # vhci-hcd's own chatter
DOC, RUNS = os.path.join(ROOT, "docs/11_driver_bench.md"), os.path.join(HERE, "runs.md")


def load(folder):
    new = {}
    vm = os.path.join(folder, "results_vm.json")
    runs = json.load(open(vm)) if os.path.exists(vm) else []
    for f in sorted(glob.glob(folder + "/ocd_*.json")):
        runs.append(json.load(open(f)))
    for r in runs:
        assert "bench_error" not in r, r
        new.setdefault(r["id"], []).append({k: r[k] for k in KEEP if k in r})
    return new


def outcome(r):
    # what has to be the same in every run: errors and values, not times
    pair = [(r[k]["error"], r[k]["value"]) if k in r else None for k in ("first", "second")]
    return json.dumps([pair, r.get("part"), r.get("part2"), r.get("changed")])


def kind(i, r):
    # rows whose extent depends on the timing (how many bytes a late edge hits): errors, and whether something was damaged or lost
    if i in ("at24/stretch-long", "at24/stretch-25ms", "rtc-ds1307/stretch-long", "usbhid-mouse/fast"):
        return json.dumps([r["first"]["error"], r["second"]["error"], r["first"]["value"] == r.get("good"), bool(r.get("changed")),
                           "SYN_DROPPED" in str(r["first"]["value"])])
    return outcome(r)


def secs(x):
    return "%.0f s" % x if x >= 10 else "%.1f s" % x if x >= 1 else "%.0f ms" % (1000 * x)


def took(runs):
    if "clk" in runs[0]:
        return "%.1f ms*" % (runs[0]["clk"] * 20e-6)
    t = sorted(r["first"]["s"] for r in runs)
    a, b = secs(t[0]), secs(t[-1])
    return a if a == b else "%s to %s" % (a, b)


def resets(r):
    return sum("reset low-speed" in x for x in r.get("log") or [])


def cell(s):
    return s.replace("|", "\\|").replace("\n", " ")


def tables(res):
    out, last, rows = [], None, verdicts.rows()
    assert set(rows) == set(res), "rows without a result or a verdict: %s" % sorted(set(rows) ^ set(res))
    for i, (drv, fault, where, wire) in rows.items():
        if drv != last:
            out += ["", "### %s" % drv, "", verdicts.ABOUT[drv], "",
                    "| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |", "|---|---|---|---|---|---|"]
            last = drv
        did, rec, layer = verdicts.SAID[i]
        did = did.replace("{resets}", " and ".join(str(n) for n in sorted({resets(r) for r in res[i]})) + " resets")
        same = len({outcome(r) for r in res[i]}) == 1
        out.append("| " + " | ".join(cell(x) for x in (
            "%s (%s)" % (fault, where) if where != "-" else fault, wire,
            did + ("" if same else " *The runs differ, see [runs](../tools/driver_bench/runs.md).*"), rec, took(res[i]), layer)) + " |")
    return "\n".join(out).strip("\n")


def pages(res):
    put(DOC, "driver_bench", tables(res))
    out = ["# driver bench: what each run recorded", "",
           "[Bench](README.md) · [Results in short](../../docs/11_driver_bench.md)", "",
           "- Written by `report.py` from [results.json](results.json); do not edit.",
           "- First try: the operation while the fault is there. Second try: the same operation after the fault is gone.",
           "- Wire: S start, P stop, A acknowledge, N no acknowledge, bytes in hex; for USB one item per request.", ""]
    for i, (drv, fault, where, wire) in verdicts.rows().items():
        out += ["## %s: %s" % (i, fault if fault != "-" else "no fault"), ""]
        seen = []
        for k, r in enumerate(res[i], 1):
            o = outcome(r) + r.get("wire", "")               # a fault that was not made shows here
            if o in seen:
                out += ["Run %d: the same result as run %d%s." % (k, seen.index(o) + 1, ", " + secs(r["first"]["s"]) if "s" in r["first"] else ""), ""]
                seen.append(o)
                continue
            seen.append(o)
            out += ["Run %d" % k, "", "```text"]
            for n in ("first", "second"):
                if n in r:
                    out.append("%-7s %s%s" % (n, r[n]["error"] or "value %s" % r[n]["value"], ", " + secs(r[n]["s"]) if "s" in r[n] else ""))
            if "clk" in r:
                out.append("%-7s %d clk on the pads, OpenOCD's exit code %s" % ("time", r["clk"], r["exit"]))
            for n in ("part", "part2", "changed", "wire", "wire2"):
                if r.get(n):
                    v = "; ".join(r[n]) if isinstance(r[n], list) else str(r[n])
                    out.append("%-7s %s" % (n, v if len(v) < 600 else v[:600] + " ..."))
            if resets(r):
                out.append("%-7s %d" % ("resets", resets(r)))
            log = []
            for x in r.get("log") or []:
                if not any(n in x for n in NOISE) and (not log or x.split(" ", 1)[-1] != log[-1].split(" ", 1)[-1]):
                    log.append(x)
            out += ["log     " + x for x in log[:14]] + (["log     ... %d more lines" % (len(log) - 14)] if len(log) > 14 else [])
            out += ["```", ""]
    with open(RUNS, "w", encoding="utf-8") as f:
        f.write("\n".join(nb(x) if x.startswith("|") else x for x in out).rstrip("\n") + "\n")


def main():
    store = os.path.join(HERE, "results.json")
    res = json.load(open(store)) if os.path.exists(store) else {}
    if "--pages" in sys.argv:
        return pages(res)
    new = load(sys.argv[1])
    if "--check" in sys.argv:
        bad = 0
        for i, runs in new.items():
            want = {kind(i, r) for r in res.get(i, [])}
            for r in runs:
                ok = kind(i, r) in want
                bad += not ok
                print("%-28s %s  %s%s" % (i, "as recorded" if ok else "DIFFERENT", outcome(r)[:200], "" if ok else "\n   recorded: %s" % want))
        if bad or not new:
            sys.exit("driver bench: %d of %d rows end differently" % (bad, len(new)))
        return None
    res.update(new)
    with open(store, "w") as f:
        json.dump(res, f, indent=1, ensure_ascii=False)
    print("results.json: %d rows, %d of them new" % (len(res), len(new)))
    return pages(res)


if __name__ == "__main__":
    main()
