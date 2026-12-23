# docs/scenarios/CYCLES.csv + LOADING.csv -> docs/CYCLES.md (cycles.py doc)
import collections, csv, os, re, subprocess
import scn_load

ROOT = scn_load.ROOT
SCN = os.path.join(ROOT, "docs", "scenarios")
STAGE = [("sync", "SYNC and ID reply, 16 clocks per bit"), ("rate", "Link speed change and new SYNC"),
         ("stop", "RST, feeder off and filters or slot map before the memory"), ("write", "Program memory write (WRMEM)"),
         ("read", "Memory read-back (RDMEM)"), ("config", "Register writes after the memory"),
         ("init", "Init words sent to the engines (EXEC)"), ("pads_on", "Pad registers"), ("run", "RUN command"),
         ("total", "Total, first start bit to the end of RUN")]


def rows(name):
    return list(csv.DictReader(open(os.path.join(SCN, name))))


def num(x):
    v = float(x)
    s = ("%d" % v) if v == int(v) else ("%.1f" % v)
    return "{:,}".format(int(v)).replace(",", " ") if v == int(v) else s


def time(c, f):
    ns = float(c) / f * 1e9
    for lim, div, unit in ((1e3, 1, "ns"), (1e6, 1e3, "µs"), (1e9, 1e6, "ms")):
        if ns < lim:
            return "%s %s" % (("%.4g" % (ns / div)), unit)
    return "%.4g s" % (ns / 1e9)


def rng(a, b, f):
    return num(a) if float(a) == float(b) else "%s to %s" % (num(a), num(b))


def trng(a, b, f):
    if float(a) == float(b):
        return time(a, f)
    x, y = time(a, f), time(b, f)
    return "%s to %s" % (x[:x.rfind(" ")] if x.split()[-1] == y.split()[-1] else x, y)


def slug(h):
    return re.sub(r"[^\w\- ]", "", h.lower()).replace(" ", "-")


def write():
    scn = scn_load.rows()
    cyc, load = collections.defaultdict(list), collections.defaultdict(dict)
    for r in rows("CYCLES.csv"):
        cyc[r["id"]].append(r)
    for r in rows("LOADING.csv"):
        load[r["id"]][r["clk_per_bit"]] = r
    fams = list(dict.fromkeys(r["family"] for r in scn))
    head = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], cwd=ROOT, text=True).strip()
    o = ["# Cycle counts per scenario (simulation)", ""]
    a = o.append
    a("Exact clock counts of the instruction-set simulator (ISS), which the RTL tests compare with the RTL at every "
      "clock. One row per measure of every scenario in [scenarios/SCENARIOS.csv](scenarios/SCENARIOS.csv) "
      "(%d scenarios, %d measures). No number is estimated and none comes from hardware." % (
          len(scn), sum(len(v) for v in cyc.values())))
    a("")
    a("- Measured at commit `%s`: `python3 scripts/cycles.py record -j 8 && python3 scripts/cycles.py measure -j 8 && "
      "python3 scripts/cycles.py doc`. Raw values: [scenarios/CYCLES.csv](scenarios/CYCLES.csv), "
      "[scenarios/LOADING.csv](scenarios/LOADING.csv); the test behind each scenario: "
      "[scenarios/RUNS.yaml](scenarios/RUNS.yaml). Method: [spec/cycles_design.md](spec/cycles_design.md)." % head)
    a("- Time = cycles / clock of the scenario (50 MHz unless the table says otherwise).")
    a('- "310 to 312" = least and most in the run. The FIFO is the chip\'s 4-byte host FIFO: latencies to or from it do '
      "not include the byte on the host link (160, 80 or 40 clocks at 16, 8 or 4 clocks per bit).")
    a('- "In the run" = the partner model sets this value (clock of an external controller, spacing of its frames); '
      "it shows what the chip was fed, not a limit.")
    a('- One value = every sample of the run equal; the number of samples is in CYCLES.csv. A range is what this run '
      "showed, not a proven limit; proven limits are in the header of each program.")
    a("")
    a("**Contents:** [Start-up and loading](#start-up-and-loading) · " + " · ".join("[%s](#%s)" % (f, slug(f)) for f in fams[2:])
      + " · [Load time of every program](#load-time-of-every-program)")
    a("")
    a("## Start-up and loading")
    a("")
    a("| Stage | Counted | Where |")
    a("|---|---|---|")
    a("| RP2350 boot, MicroPython start, Tiny Tapeout design select, clock and reset set-up by the demo board | outside the chip, not counted | host |")
    a("| rst_n release to idle link, SYNC, link speed, load, RUN | yes, below | chip and host link |")
    a("| Gaps between commands that a real host adds | no: the model sends without gaps | host |")
    for f in fams[:2]:
        table(a, f, [r for r in scn if r["family"] == f and r["id"] in cyc], cyc)
    a("")
    a("### Check against the RTL")
    a("")
    a("Five scenarios on the RTL (`make cycles-rtl`), the image loaded over the host link: pads equal to the ISS on every "
      "clock, and the same measures from both. Clocks; [scenarios/RTL_CYCLES.csv](scenarios/RTL_CYCLES.csv).")
    a("")
    a("| Scenario | Measure | RTL | ISS |")
    a("|---|---|---|---|")
    last = None
    for r in rows("RTL_CYCLES.csv"):
        if r["iss_least"]:
            a("| %s | %s | %s | %s |" % ("" if r["id"] == last else "`%s`" % r["id"], r["measure"], rng(r["rtl_least"], r["rtl_most"], 1),
                                         rng(r["iss_least"], r["iss_most"], 1)))
            last = r["id"]
    a("")
    a("### Loading, stage by stage")
    a("")
    a("Every byte on the wire, escapes included, clocks at 16, 8 and 4 clocks per bit.")
    for i, name in (("chip-load-smallest", "fewest bytes"), ("chip-load-uart", "typical, two engines"), ("chip-load-spi", ""),
                    ("chip-load-i2c", ""), ("chip-load-largest", "most bytes")):
        d, r = load[i], next(x for x in scn if x["id"] == i)
        a("")
        a("**%s** %s: %s words, %s bytes on the wire%s" % (
            r["program"].replace(" ", " + "), "(%s)" % name if name else "", d["16"]["words"], num(d["16"]["bytes"]),
            ", 48 MHz" if r["clock"].startswith("48") else ""))
        a("")
        a("| Stage | 16 | 8 | 4 |")
        a("|---|---|---|---|")
        for k, label in STAGE:
            if any(int(d[B][k]) for B in d):
                a("| %s | %s | %s | %s |" % ((label,) + tuple(num(d[B][k]) for B in ("16", "8", "4"))))
        fz = float(r["clock"].split()[0]) * 1e6
        a("| Total as time | %s | %s | %s |" % tuple(time(d[B]["total"], fz) for B in ("16", "8", "4")))
    a("")
    a("### RUN to the first pad change")
    a("")
    a("Engines run %s clocks after the end of the RUN frame. Most programs then wait for the host or the partner: no pad "
      "changes in the 3 000 clocks after RUN; from the host byte on, see \"Host byte in the FIFO to ...\" in the tables "
      "below. These programs drive a pad without being asked, clocks after the end of RUN at 16, 8 and 4 clocks per bit:" %
      rng(min(int(v["running"]) for d in load.values() for v in d.values()),
          max(int(v["running"]) for d in load.values() for v in d.values()), 1))
    a("")
    a("| Program | 16 | 8 | 4 |")
    a("|---|---|---|---|")
    seen = set()
    for r in scn:
        d = load.get(r["id"])
        if d and d["16"]["first_edge"] and r["program"] not in seen:
            seen.add(r["program"])
            a("| %s | %s | %s | %s |" % ((r["program"].replace(" ", " + "),) + tuple(num(d[B]["first_edge"]) for B in ("16", "8", "4"))))
    for f in fams[2:]:
        a("")
        a("## " + f)
        table(a, None, [r for r in scn if r["family"] == f and r["id"] in cyc], cyc)
    a("")
    a("## Load time of every program")
    a("")
    a("SYNC to the end of RUN with read-back of every memory word, in clocks. Scenarios with the same image share a row.")
    for f in fams[2:]:
        seen, body = {}, []
        for r in scn:
            if r["family"] == f and r["id"] in load:
                d = load[r["id"]]
                k = (r["program"], tuple(sorted((B, tuple(sorted((x, y) for x, y in v.items() if x != "id"))) for B, v in d.items())))
                if k in seen:
                    seen[k][0].append(r["id"])
                else:
                    seen[k] = [[r["id"]], d]
                    body.append(seen[k])
        if body:
            o += ["", "**%s**" % f, "", "| Scenario (bytes on the wire) | 16 | 8 | 4 |", "|---|---|---|---|"]
            for ids, d in body:
                a("| %s (%s) | %s | %s | %s |" % ((", ".join("`%s`" % i for i in ids), num(d["16"]["bytes"]))
                                                 + tuple(num(d[B]["total"]) for B in ("16", "8", "4"))))
    open(os.path.join(ROOT, "docs", "CYCLES.md"), "w").write("\n".join(o) + "\n")
    print("docs/CYCLES.md:", len(o), "lines")


def table(a, title, rs, cyc):
    for clk in dict.fromkeys(r["clock"] for r in rs):
        a("")
        if title:
            a("### " + title)
            a("")
        if clk != "50 MHz":
            a("Clock %s:" % clk)
            a("")
        a("| Scenario | Measure | Cycles | Time |")
        a("|---|---|---|---|")
        for r in rs:
            if r["clock"] != clk:
                continue
            f = float(clk.split()[0]) * 1e6
            for k, m in enumerate(cyc[r["id"]]):
                name = "`%s`%s" % (r["id"], " " + r["options"].replace("[", "(").replace("]", ")") if r["options"] else "") if not k else ""
                pads = "Pad changes" in m["measure"] or m["measure"].startswith("UART bytes sent")
                a("| %s | %s | %s | %s |" % (name, m["measure"], rng(m["least"], m["most"], f),
                                             "" if pads else trng(m["least"], m["most"], f)))
