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

# short tables for readers, written by hand from the tables below, the program headers and docs/ARCHITECTURE.md 6
SUMMARY = """## Summary

**Per instruction class and path** ([ARCHITECTURE section 6](ARCHITECTURE.md#6-cycle-timing), [ISA_REFERENCE section 10](ISA_REFERENCE.md#10-worked-timing-example))

| Path | Clocks |
|---|---|
| pad edge → pin action on a pad | 3–4 clk + pad (70–90 ns at 50 MHz) |
| the same with the input filter | 5–6 clk + pad |
| pad edge → shift → pin in follow mode | 4–5 clk + pad |
| timer event → pad | cycle-exact, no jitter |
| any instruction, fire to done | 1 clk (`ld` 2–5, `st` 1–4) |
| next instruction after a fire: prefetched / fetch needed (default map) / solo map | 1 / 2–5 / 2 clk |
| unguarded straight-line code | 1 instruction per slot period: 4 clk default, 2 clk solo |
| unconditional `jmp` in the prefetch buffer | 0 clk (folded) |

**Fastest rate per protocol**, at 50 MHz unless noted, all from simulation (ISS, RTL, gate level). Clocks per bit are given only where the program header or a decision states them ([PROGRAMS_BY_PROTOCOL](PROGRAMS_BY_PROTOCOL.md), [CAPABILITY](CAPABILITY.md)).

| Protocol (program) | Clocks per bit | Fastest rate | Note |
|---|---|---|---|
| UART TX ([uart_tx.s](spec/programs/uart_tx.s)) | ≥ 11 | 4.5 Mbaud | 1 Mbaud tested at RTL and gate level |
| UART RX ([uart_rx.s](spec/programs/uart_rx.s)) | - | 3.3 Mbaud 8N1 | 2.6 with parity or 9 bits |
| SPI controller ([spi_ctrl.s](spec/programs/spi_ctrl.s)) | - | 6.25 MHz SCK | 8.3 MHz write-only |
| SPI target ([spi_tgt.s](spec/programs/spi_tgt.s)) | - | 4 MHz | 4.44 MHz passes on the RTL |
| I2C controller ([i2c_ctrl.s](spec/programs/i2c_ctrl.s)) | 60 (D096) | 0.83 MHz | Fm+ timing table met; 100 and 400 kHz to the standard |
| I2C target ([i2c_tgt.s](spec/programs/i2c_tgt.s)) | - | 400 kHz | 1 MHz marginal |
| CAN 2.0A/B ([can2b.s](spec/programs/can2b.s)) | - | 1 Mbit/s | 500 kbit/s with a transceiver's loop delay |
| USB 2.0 low speed ([usb_ls.s](spec/programs/usb_ls.s)) | 32 at 48 MHz (D126) | 1.5 Mbit/s | rate fixed by USB LS |
| 10BASE-T ([eth_tx.s](spec/programs/eth_tx.s), RX block) | 4 at 40 MHz | 10 Mbit/s | RX samples on both edges |
| Manchester ([manchester.s](spec/programs/manchester.s)) | - | 2.27 TX / 2.78 RX Mbit/s | |
| SWO, Manchester ([swo_man.s](spec/programs/swo_man.s)) | ≥ 12 | 4.17 Mbit/s | |
| JTAG probe / SWD probe | - | 6.25 / 8.3 MHz | targets 1.39 MHz / 781 kHz |
| SPI monitor ([spi_mon.s](spec/programs/spi_mon.s)) | - | 12.5 MHz SCK | simulation only |
| Bridge UART → SPI ([bridge_uart_spi.s](spec/programs/bridge_uart_spi.s)) | 14 (UBIT) | 3.57 Mbaud in | no host in the data path |

**Start-up and loading**, link model without gaps between commands:

| Stage | Clocks | Time at 50 MHz |
|---|---|---|
| Reset release to a link that accepts the first start bit (RTL) | 0 | 0 |
| `SYNC` and ID reply, 16 clocks per bit | 948 | 18.96 µs |
| Change to 4 clocks per bit, `SYNC` again | 1 060 | 21.2 µs |
| UART TX + RX image: write, read back, set up, run at 4 clocks per bit | 7 800 | 156 µs |
| Total for that image | 9 808 | 196.2 µs |
| Total for the longest load (USB low speed, 278 words, 48 MHz) | 60 728 | 1.265 ms |

**One line per core protocol**, in clocks, 50 MHz unless noted ("to" = least and most in the run; SPI target and I2C target rates are the partner's):

| Protocol, mode | Unit on the wire | Latency in the chip |
|---|---|---|
| UART TX, 8N1, 1 Mbaud ([uart_tx.s](spec/programs/uart_tx.s)) | bit 50, frame 500 | host byte to start bit 50 |
| UART RX, 8N1, 1 Mbaud ([uart_rx.s](spec/programs/uart_rx.s)) | bit 50, frame 500 | start bit to host byte 429 |
| SPI controller, mode 0, 6.25 MHz ([spi_ctrl.s](spec/programs/spi_ctrl.s)) | SCK 8, word to word 94 to 96 | host byte to CS 20, CS to first SCK edge 32 |
| SPI target, mode 0, 1 MHz ([spi_tgt.s](spec/programs/spi_tgt.s)) | SCK 50 | SCK edge to MISO 4 to 7, CS to MISO driven 3 |
| I2C controller, 400 kHz ([i2c_ctrl.s](spec/programs/i2c_ctrl.s)) | byte with ACK 1 168 to 1 212 | last SCL edge to host byte 8 to 12 |
| I2C target, 400 kHz ([i2c_tgt.s](spec/programs/i2c_tgt.s)) | SCL 93 to 126 | SCL fall to SDA 16 to 21, stretch 37 to 42 |
| CAN 2.0A, 500 kbit/s ([can2b.s](spec/programs/can2b.s)) | bit 99 to 101 | host byte to start of frame 14 |
| USB low-speed device, 48 MHz ([usb_ls.s](spec/programs/usb_ls.s)) | bit 32 | end of the host's packet to the reply 87 to 105 |
| 10BASE-T transmit, 40 MHz ([eth_tx.s](spec/programs/eth_tx.s)) | bit 4 (half bit 2) | end pulse (TP_IDL) 32 to 36 |
| 10BASE-T receive, 40 MHz (hardwired block) | bit 4 | start delimiter to 2 bytes in memory 64 to 65, last bit to status 5 to 6 |
"""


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
    a("**Contents:** [Summary](#summary) · [Start-up and loading](#start-up-and-loading) · " + " · ".join("[%s](#%s)" % (f, slug(f)) for f in fams[2:])
      + " · [Load time of every program](#load-time-of-every-program)")
    a("")
    o += SUMMARY.split("\n")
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
