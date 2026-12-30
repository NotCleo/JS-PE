# Functional coverage of the ISS (docs/spec/verif_plan.md 10): which instruction cases the tests reach.
# With JSPE_COVER=<folder> conftest.py calls start(): Engine.step runs with its trace on and every clock is sorted into bins.
#   make cover-iss                                     runs the suite and writes the report
#   python3 sw/tests/iss_cover.py <folder> [--check]   report from a run; --check: only fail on an empty bin without a reason
import collections
import glob
import json
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [os.path.join(ROOT, "sw")]
from isa_def import ISA                                                        # noqa: E402
from jspe_asm import decode, sext7                                           # noqa: E402

EN = ISA["enums"]
GUARD = {v: k for k, v in EN["guard"].items()}
LOOP = {v: k for k, v in EN["loop"].items()}
MODE = {v: k for k, v in EN["mem_mode"].items()}
ACT_A = {v: k for k, v in EN["act_a"].items()}
ACT_B = {v: k for k, v in EN["act_b"].items()}
CREG = {c["index"]: c for c in ISA["cregs"]}
EVENT = ["rise_p0", "rise_p1", "rise_p2", "rise_p3", "fall_p0", "fall_p1", "fall_p2", "fall_p3", "tick", "tock"]
EV_OF = {EN["guard"][name]: k for k, name in enumerate(EVENT)}
JUMPS = [i["name"] for i in ISA["instructions"] if i["format"] == "JF" and i["name"] != "jmp"] + ["jlo", "jhi"]

# undefined words, by the hole of the encoding they are in
HOLES = [("JF: `true` inverted, C080", 0xC080, 0xC0FF), ("JF: conditions 13 to 15, CD00", 0xCD00, 0xCFFF), ("GM: D600", 0xD600, 0xD7FF),
         ("GM: D870", 0xD870, 0xD87F), ("GM: DA00", 0xDA00, 0xDA7F), ("GM: DAC0", 0xDAC0, 0xDBFF), ("RX: ALU operation 3, F0C0", 0xF0C0, 0xF0FF),
         ("RX: ALU operations 13 to 15, F340", 0xF340, 0xF3FF), ("RX: ld or st with bit 0 set, F801", 0xF800, 0xF9FF),
         ("RX: wcfg SIG, FAA8", 0xFAA8, 0xFAAF), ("RX: FC00", 0xFC00, 0xFFFF)]


def hole(w):
    return next(n for n, lo, hi in HOLES if lo <= w <= hi)


def model():
    # group -> its bins, in the order of the report
    m = collections.OrderedDict()
    ins = ISA["instructions"]
    guards = [g for g in GUARD.values() if g != "never"]
    m["instruction"] = [i["name"] for i in ins]
    m["guard on format"] = ["%s @%s" % (f, g) for f in ("E", "JP", "GM") for g in GUARD.values()]
    m["guard x instruction x mode"] = ["%s @%s" % (x, g) for x in ["pin " + v for v in LOOP.values()] + [i["name"] for i in ins if i["format"] in ("JP", "GM")]
                                       for g in guards]
    m["mode of an unguarded instruction"] = (["%s %s" % (n, v) for n in ("ld", "st") for v in MODE.values()]
                                             + ["wcfg " + c["name"] for c in CREG.values() if c.get("writable", True)]
                                             + ["rcfg " + c["name"] for c in CREG.values() if c.get("readable", True)])
    m["pin action"] = (["A p%d %s" % (p, a) for p in range(4) for v, a in ACT_A.items() if v]
                       + ["B p%d %s" % (p, a) for p in range(2) for v, a in ACT_B.items() if v] + ["shin", "shin and out", "no action"])
    m["conditional jump"] = ["%s %s" % (j, t) for j in JUMPS for t in ("taken", "not taken")]
    m["next instruction (arch.md 4.2)"] = (
        ["successor in PF", "successor arrives", "successor not there yet", "two in a row not prefetched", "taken jump", "call", "ret",
         "watcher", "loop, same instruction", "loop, pair partner"] + ["%s granted after %d clk" % (n, k) for n in ("ld", "st") for k in range(4)]
        + ["%s %s" % (n, t) for n in ("jmp", "jmpa") for t in ("folded", "executed")])
    m["micro-loop (arch.md 4.4)"] = ["rep, no end", "head, no end, first pass", "head, no end, pair held", "tail, no end, pair held",
                                     "tail, no end, entered at the tail", "rep, end", "tail, end", "head, end, pair held", "head, end, first pass"]
    m["event"] = ["%s %s" % (e, c) for e in EVENT for c in ("seen live", "latched", "used from the flag", "doubled", "overrun")]
    m["watcher"] = ["cell %d %s" % (k, a) for k in (0, 1) for a in ("abort", "call")] + ["both cells in one clock"]
    m["undefined word"] = [h[0] for h in HOLES]
    m["FIFO"] = (["%s %s" % (f, s) for f in ("RX", "TX") for s in ("empty", "full")]
                 + [n + " on a full TX FIFO" for n in ("push", "pushh", "evt")] + [n + " on an empty RX FIFO" for n in ("pull", "pullh")])
    m["auto-transfer"] = ["%s %s" % (a, b) for a in ("apush", "apull", "both") for b in ("possible", "blocked")]
    return m


# bins no test can reach, with the reason
REASON = {}

NEXT, HITS = "next instruction (arch.md 4.2)", set()             # HITS: the bins of the running test
tests, first = collections.Counter(), {}                         # bin -> number of tests that reach it, the first of them


def folded(was):
    # (name, target) of an unconditional jump that waits in PF
    ins, fl = decode(was["PF"]) if was["pfv"] and was["PF"] is not None else (None, None)
    if ins is None or ins["name"] not in ("jmp", "jmpa"):
        return None, None
    return ins["name"], (was["FP"] + 1 + sext7(fl["rel"])) & 511 if ins["name"] == "jmp" else fl["addr"]


def fired(g, was, fire, armed):
    # the instruction that fired in this clock
    hit = HITS.add
    _, pc, late, name, lend = fire
    ins, fl = decode(was["IR"])
    fmt, gd, xm = ins["format"], fl.get("g", 0), was["xm"]
    hit(("instruction", name))
    redirect = name in ("call", "ret", "jmp", "jmpa")
    if fmt in ("E", "JP", "GM"):
        hit(("guard on format", "%s @%s" % (fmt, GUARD[gd])))
        mode = name if fmt != "E" else "pin " + LOOP[0 if xm else fl["rr"]]
        hit(("guard x instruction x mode", "%s @%s" % (mode, GUARD[gd])))
        if gd in EV_OF:
            k = EV_OF[gd]
            hit(("event", EVENT[k] + (" used from the flag" if late else " seen live")))
            if was["D"][k]:
                hit(("event", EVENT[k] + " overrun"))
    if fmt == "E":
        if fl["aa"]:
            hit(("pin action", "A p%d %s" % (fl["pa"], ACT_A[fl["aa"]])))
        if fl["ab"]:
            hit(("pin action", "B p%d %s" % (fl["pb"], ACT_B[fl["ab"]])))
        if fl["s"]:
            hit(("pin action", "shin and out" if fl["aa"] == 5 else "shin"))
        elif not fl["aa"] and not fl["ab"]:
            hit(("pin action", "no action"))
    if fmt in ("JF", "JP") and name != "jmp":
        to = (pc + 1 + sext7(fl["rel"])) & 511
        redirect = not g.irv and g.PC == to
        if to not in (was["FP"], folded(was)[1], pc):            # else both ways end at the same address
            hit(("conditional jump", name + (" taken" if redirect else " not taken")))
    if name in ("ld", "st"):
        hit(("mode of an unguarded instruction", "%s %s" % (name, MODE[fl["mode"]])))
    elif name in ("wcfg", "rcfg") and fl["creg"] in CREG:
        hit(("mode of an unguarded instruction", "%s %s" % (name, CREG[fl["creg"]]["name"])))
    if xm:
        return                                                   # a word of the host: no successor, no loop
    if redirect and name in ("call", "ret", "jmp", "jmpa"):
        hit((NEXT, name + (" executed" if name in ("jmp", "jmpa") else "")))
    elif redirect and fmt in ("JF", "JP"):
        hit((NEXT, "taken jump"))
    rr = LOOP[fl["rr"]] if fmt == "E" else "none"
    if rr != "none":
        held = was["hrv"]
        hit(("micro-loop (arch.md 4.4)", rr + (", end" if lend else ", no end") + (
            "" if rr == "rep" or rr == "tail" and lend else
            (", pair held" if held else ", first pass" if rr == "head" else ", entered at the tail"))))
        if not lend and rr == "rep":
            hit((NEXT, "loop, same instruction"))
        elif not lend and held:
            hit((NEXT, "loop, pair partner"))
    if name not in ("ld", "st") and not redirect and (rr == "none" or lend):
        after(g, was, armed)


def after(g, was, armed):
    # the successor of an instruction that has just completed
    if armed:
        HITS.add((NEXT, "successor in PF" if was["pfv"] else "successor arrives"))
        g.cover_wait = False
    elif not g.irv and g.run and g.PC == was["FP"]:
        HITS.add((NEXT, "successor not there yet"))
        if getattr(g, "cover_wait", False):
            HITS.add((NEXT, "two in a row not prefetched"))
        g.cover_wait = True


def clock(g, env, was, fires, armed, watched):
    # one clock of an active engine: `was` = its state before, g = after it
    hit, e = HITS.add, g.idx
    F, D, F1, D1 = was["F"], was["D"], g.F, g.D
    for q, name in ((env.rx[e], "RX"), (env.tx[e], "TX")):
        if not q.q or len(q.q) >= q.depth:
            hit(("FIFO", name + (" full" if q.q else " empty")))
    if F1 != F or D1 != D:
        for k in range(10):
            if F1[k] and not F[k]:
                hit(("event", EVENT[k] + " latched"))
            if D1[k] and not D[k]:
                hit(("event", EVENT[k] + " doubled"))
    if g.trap and not was["trap"]:
        hit(("undefined word", hole(was["IR"])))
    if watched:
        cfg, new = was["cfg"], [was["wen"] >> k & 1 and g.wprev[k] and not was["wprev"][k] and was["cfg"][5 + k] >> 12 & 3 in (1, 2) for k in (0, 1)]
        k = 0 if new[0] else 1
        hit(("watcher", "cell %d %s" % (k, "call" if cfg[5 + k] >> 12 & 3 == 2 else "abort")))
        hit((NEXT, "watcher"))
        if all(new):
            hit(("watcher", "both cells in one clock"))
    if fires:
        fired(g, was, fires[-1], armed)
        ins = decode(was["IR"])[0]
        name, cfg = ins["name"], was["cfg"]
        if name in ("push", "pushh", "evt") and env.tx[e].full():
            hit(("FIFO", name + " on a full TX FIFO"))
        elif name in ("pull", "pullh") and env.rx[e].empty():
            hit(("FIFO", name + " on an empty RX FIFO"))
        elif name == "pin" and cfg[0] >> 9 & 3:
            fl, wl = decode(was["IR"])[1], cfg[0] & 15
            if (fl["s"] or fl["aa"] == 5) and (was["N"] == 1 or was["N"] == 0 and wl == 0):
                hit(("auto-transfer", ("", "apush", "apull", "both")[cfg[0] >> 9 & 3] + (
                    " possible" if e in env.tx_push or env.rx_pop.get(e) else " blocked")))
        if name in ("ld", "st"):
            g.cover_mem = env.cycle
    elif was["irv"] and decode(was["IR"])[1] and decode(was["IR"])[1].get("g") == 7 and g.waiting:
        hit(("guard on format", decode(was["IR"])[0]["format"] + " @never"))
    mo, mw = g.memop, was["memop"]
    if (mo and mo["granted"] and not (mw and mw["granted"])) or e == env.owner and env.mem_write is not None and (mw or fires) and mo is None:
        kind = (mo or mw or {"kind": "st"})["kind"]
        wait = env.cycle - g.cover_mem
        if wait < 4:                                             # longer only when a test changes the slot map under a running engine
            hit((NEXT, "%s granted after %d clk" % (kind, wait)))
    name, to = folded(was)
    if name and not watched and not g.pfv and not was["xm"] and was["flight"] is None and (g.FP == to or not g.irv and g.PC == to):
        hit((NEXT, name + " folded"))


def start():
    import jspe_iss
    step = jspe_iss.Engine.step

    def covered(self, env):
        if not (self.run or self.xm):
            return step(self, env)
        was, on = dict(self.__dict__), self.trace                # lists of the state are replaced in a clock, never changed
        n = [len(x) for x in (self.fires, self.arms, self.redirs)]
        self.trace = True
        try:
            step(self, env)
        finally:
            self.trace = on
            new = [x[k:] for x, k in zip((self.fires, self.arms, self.redirs), n)]
            if not on:
                for x, k in zip((self.fires, self.arms, self.redirs), n):
                    del x[k:]
        if "rst" not in env.pulses.get(self.idx, {}):
            clock(self, env, was, new[0], new[1], bool(new[2]))
        return None
    jspe_iss.Engine.step = covered


def end_of_test(name):
    for b in HITS:
        tests[b] += 1
        first.setdefault(b, name)
    HITS.clear()


def save(folder, worker):
    os.makedirs(folder, exist_ok=True)
    with open(os.path.join(folder, "cover_%s.json" % worker), "w") as f:
        json.dump([[g, b, n, first[g, b]] for (g, b), n in sorted(tests.items())], f, indent=0)


def load(folder):
    n, ex = collections.Counter(), {}
    for p in sorted(glob.glob(os.path.join(folder, "**", "cover_*.json"), recursive=True)):
        for g, b, k, t in json.load(open(p)):
            n[g, b] += k
            ex[g, b] = min(t, ex.get((g, b), t))
    return n, ex


def main():
    n, ex = load(sys.argv[1])
    m = model()
    extra = set(n) - {(g, b) for g, bins in m.items() for b in bins}
    if not n or extra:
        sys.exit("ISS coverage: " + ("no record in " + sys.argv[1] if not n else "bins that the model does not have: %s" % sorted(extra)))
    empty = [(g, b) for g, bins in m.items() for b in bins if not n[g, b]]
    for g, bins in m.items():
        print("%-34s %4d of %4d" % (g, sum(n[g, b] > 0 for b in bins), len(bins)))
    print("%-34s %4d of %4d" % ("all", sum(map(len, m.values())) - len(empty), sum(map(len, m.values()))))
    for x in empty:
        print("empty: %s: %s%s" % (x + (" (%s)" % REASON[x] if x in REASON else "",)))
    stale = [x for x in REASON if x not in empty]
    if "--check" in sys.argv and ([x for x in empty if x not in REASON] or stale):
        sys.exit("ISS coverage: empty bins without a reason, or a reason for a bin that is reached: %s" % stale)


if __name__ == "__main__":
    main()
