#!/usr/bin/env python3
# What every program needs and which programs fit on the chip together: the tables of docs/09_budgets.md and docs/budget_pairs.csv,
# from the assembler and scripts/fit.py. usage: budgets.py [--check] [-j N]
import glob, itertools, os, sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
os.chdir(ROOT)
sys.path.insert(0, "scripts")
import doc_lint  # noqa: E402
import fit  # noqa: E402
import mdblock  # noqa: E402
from jspe_asm import AsmError, slot_gap  # noqa: E402

DOC, CSV = "docs/09_budgets.md", "docs/budget_pairs.csv"
# options that change what a program needs, as rows of their own: file -> options
VARIANTS = [("can2b.s", {"SLOTS": "0"}), ("eth_tx.s", {"FBUF_N": "200"}), ("i2s.s", {"DUPLEX": "1"})]
ONE_WAY = {"spi_mon.s"}                              # its pull only marks a lost byte: the host sends nothing
WORDS = {"words": "memory", "wiring": "listens", "CRC unit": "CRC"}


def items():
    mine = {f for n in doc_lint.own() if n != "joybus" for f in doc_lint.own_files(n)}  # a reader's own programs: not in the tables
    base = [(os.path.basename(p), {}) for p in sorted(glob.glob("docs/spec/programs/*.s")) if p not in mine]
    return [x for b in base for x in [b] + [v for v in VARIANTS if v[0] == b[0]]]


def name(it):
    return " ".join([it[0][:-2]] + ["%s=%s" % x for x in it[1].items()])


def path(it):
    return os.path.join(fit.PROG, it[0])


def kind(a, b):
    # the hardest reason why two programs do not fit together, or None
    if a[0] == b[0]:
        return "same"
    defs = {"%s:%s" % (f, k): v for f, d in (a, b) for k, v in d.items()}
    bad = fit.fit([path(a), path(b)], defs, brief=True)[1]
    return min((k for k, _ in bad), key=list(fit.KINDS).index) if bad else None


def row(i):
    # one program against every larger one: the smaller one moves, so its builds serve the whole row
    its = items()
    size = [len(u.words) + len(u.data) for u in (fit.use(path(it), it[1]) for it in its)]
    return [(i, j, kind(its[i], its[j])) for j in range(len(its)) if (size[j], j) > (size[i], i)]


def pairs(jobs):
    its = items()
    for it in its:                                   # the builds that most pairs need, once for all workers
        u = fit.use(path(it), it[1])
        for d in fit.engine_sets(path(it), False):
            try:
                fit.use(path(it), dict(it[1], **{k: v for k, v in d.items() if v != str(u.equ[k])}))
            except AsmError:
                pass
    with Pool(jobs) as p:
        out = {(i, j): k for r in p.imap_unordered(row, range(len(its)), 1) for i, j, k in r}
    return {**out, **{(j, i): k for (i, j), k in out.items()}}


def clock(u):
    if u.clk is None:
        names = fit.image_rules.IN_CLOCKS.get(u.file)
        return "any" if not names else "50; else %s" % ", ".join(names)
    ok = []
    for c in (20, 40, 48, 50, 60):
        if c * 1000000 in fit.ONLY_CLK.get(u.file, [c * 1000000]):
            try:
                fit.use(u.path, dict(u.defs, CLK_HZ=str(c * 1000000)))
                ok.append(c)
            except AsmError:
                pass
    return "%d to %d" % (ok[0], ok[-1]) if len(ok) > 2 else " or ".join(map(str, ok)) if len(ok) > 1 else "%d only" % ok[0]


def share(u):
    n = [sum(u.map >> 2 * s & 3 == e for s in range(4)) for e in u.engines]
    return ("%d x " % len(n) if len(n) > 1 else "") + "%d/4" % n[0] + (" (%s)" % fit.mapname(u.map) if u.own is not None else "")


def pads(u):
    ps = fit.pads(u)
    ins = [p[:-3] for p in ps if p.endswith(" in")]
    return "; ".join(filter(None, [", ".join(p for p in ps if not p.endswith(" in")), "in " + ", ".join(ins) if ins else ""])) or "none"


def order(u):
    # when to load it, if the programs go in one by one while others run (docs/08_demo_hotswap.md): the chip refuses a slot map while
    # an engine runs, and every image sets the input filters and switches the feeder off
    first, last = u.own is not None, bool(u.filt) or u.file in fit.FEEDER
    return "; **one image**" if first and last else "; **load first**" if first else "; **load last**" if last else ""


def together(i, its, ps):
    others = [j for j in range(len(its)) if not its[j][1] and its[j][0] != its[i][0]]
    no = [ps[i, j] for j in others if ps[i, j]]
    ks = sorted(set(no), key=lambda k: (-no.count(k), k))
    return "%d of %d" % (len(others) - len(no), len(others)) + ("; " + ", ".join("%s %d" % (WORDS.get(k, k), no.count(k)) for k in ks) if ks else "")


def tables(ps):
    its = items()
    us = [fit.use(path(it), it[1]) for it in its]
    a = ["| Program | Engines | Pads | SRAM words | Slot share | Clock (MHz) | Tightest deadline margin (clk) | Can share the chip with |",
         "|---|---|---|---|---|---|---|---|"]
    b = ["| Program | Host FIFOs | Parts that exist once |", "|---|---|---|"]
    for i, (it, u) in enumerate(zip(its, us)):
        a.append("| `%s` | %d | %s | %d%s | %s | %s | %s | %s |" % (
            name(it), len(u.engines), pads(u), len(u.words), " + %d" % len(u.data) if u.data else "", share(u),
            clock(u), "%d of %d" % u.margin if u.margin else "none stated", together(i, its, ps) + (order(u) if any(
                ps[i, j] is None for j in range(len(its)) if j != i) else "")))
        fin, fout = u.file not in ONE_WAY and any(x["fin"] for x in u.use.values()), any(x["fout"] for x in u.use.values())
        one = (["CRC unit"] if u.lfsr else []) + (["memory feeder"] if u.file in fit.FEEDER else [])
        flags = sorted(u.sets | (u.reads if len(u.reads) < 8 else set()))
        one += ["signal flags %s" % ", ".join("G%d" % f for f in flags)] if flags else []
        one += ["input filter on %s" % ", ".join(sorted(u.filt))] if u.filt else []
        b.append("| `%s` | %s | %s |" % (name(it), {(1, 1): "both", (1, 0): "to the engine", (0, 1): "from the engine"}.get((fin, fout), "none"),
                                       "; ".join(one) or "none"))
    n = [k for (i, j), k in ps.items() if i < j and not its[i][1] and not its[j][1]]
    ks = [k for k in fit.KINDS if k in n]
    c = ["| Result for a pair | Letter in the file | Pairs |", "|---|---|---|", "| fits | `.` | %d |" % n.count(None)]
    c += ["| %s | `%s` | %d |" % (MEANS[k], fit.KINDS[k], n.count(k)) for k in ks]
    csv = [",".join(["program"] + [name(x) for x in its])]
    csv += [",".join([name(it)] + ["-" if i == j or ps[i, j] == "same" else fit.KINDS[ps[i, j]] if ps[i, j] else "." for j in range(len(its))])
            for i, it in enumerate(its)]
    return {"budgets": a, "shared": b, "pairs": c}, "\n".join(csv) + "\n"


MEANS = {"engines": "more than four engines", "slots": "an engine gets no memory slot, or too few", "clock": "no common clock without a new time constant",
         "words": "memory: more words than there are, or two at a fixed place", "deadline": "a `.deadline` is missed",
         "CRC unit": "both use the CRC unit", "feeder": "both use the memory feeder", "flags": "both use the same signal flag",
         "pads": "both drive the same pad", "wiring": "one listens to a pad that the other uses (`--wired` allows it)", "build": "does not assemble"}


def main(argv):
    jobs = int(argv[argv.index("-j") + 1]) if "-j" in argv else min(8, os.cpu_count() or 1)
    blocks, csv = tables(pairs(jobs))
    blocks = {k: "\n".join(mdblock.fit([mdblock.nb(x) for x in v])) for k, v in blocks.items()}
    old_csv = open(CSV).read() if os.path.exists(CSV) else ""
    if "--check" in argv:
        stale = [k for k, v in blocks.items() if mdblock.get(DOC, k) != v]
        if stale or csv != old_csv:
            print("%s is stale: run ./cleo.sh budgets and commit the result" % ("%s, table %s," % (DOC, stale[0]) if stale else CSV))
            return 1
        print("budgets: %d rows, up to date" % (blocks["budgets"].count("\n") - 1))
        return 0
    for k, v in blocks.items():
        mdblock.put(DOC, k, v)
    open(CSV, "w").write(csv)
    print("budgets: %d rows written" % (blocks["budgets"].count("\n") - 1))
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
