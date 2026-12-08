#!/usr/bin/env python3
# Margin (shmoo) sweeps on the ISS (docs/spec/margin_design.md). usage: margin.py [-j N] -> docs/MARGIN.md + SVGs
import argparse
import bisect
import functools
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests")]
from harness import PROG, boot, changes, simulate                 # noqa: E402
from jspe_asm import assemble_text, is_guarded                    # noqa: E402
from models import SpiController, UartSender, can_bits, can_stuff  # noqa: E402
from test_can2b import rx_expect, rx_stream                       # noqa: E402
from test_first import Seq, uio_spi                               # noqa: E402

DATA = [0x55, 0xAA, 0x00, 0xFF, 0x55]
OFFSETS = [k / 2 for k in range(-16, 17)]                         # sender bit-period error, %
BITS = {50: range(1, 50), 16: range(1, 16)}                       # BIT -> sample points swept
SAMPLE = "li    R0, #BIT - BIT / 2"
SPI_T, SPI_LEAD = range(6, 27), range(2, 17)                      # SCK period and CS lead swept, clk
SPI_MISO = 10                                                     # MISO pad changes <= 10 clk after the 8th edge
CAN_BIT, CAN_SJW = 100, 12                                        # 500 kbit/s; resync jump width, clk
CAN_OFFSETS = [k / 4 for k in range(-16, 17)]                     # sender bit-period error, %
CAN_S = range(8, 87, 3)                                           # sample point, clk (= %) after the bit start
CAN_FINE = [k / 20 for k in range(-60, 61)]
CAN_FRAMES = [(False, 0x123, [0x00, 0xFF, 0xA5]), (False, 0x7C1, [0x07, 0xC1, 0xF0, 0x7C, 0x1F]),
              (True, 0x1FFFFFFF, [0xFF] * 8)]


@functools.lru_cache(maxsize=None)
def uart_image(bit, s):
    path = os.path.join(PROG, "uart_rx.s")
    src = open(path).read()
    assert src.count(SAMPLE) == 1, "uart_rx.s changed: sample point line not found"
    return assemble_text(src.replace(SAMPLE, "li    R0, #BIT - %d" % s), {"BIT": str(bit)}, name=path)


def uart_point(bit, s, err):
    img = uart_image(bit, s)
    for phase in range(4):
        for frac in (0.02, 0.98):                                 # start edge just after / just before a clock edge
            c = boot(img, phase, trace=False)
            line = UartSender(bit * (1 + err / 100), DATA, t0=c.cycle + 40 + frac)
            simulate(c, int(line.end) + 3 * bit, lambda t, ch: (line.level(t) << 7 | 8, 0))
            if [v for _, v in c.host_out[1]] != DATA or c.eng[1].ovr:
                return False
    return True


def uart_bounds(bit):
    # (b0, A): first sample guard armed <= b0 clk after the start edge; start guard armed A clk after the stop sample
    img = uart_image(bit, bit // 2)
    return img.bounds[min(img.bounds)], img.deadlines[0]["bound"]


def derived(bit, err):
    # (lowest, highest) sample point from the sampling inequality alone
    e = err / 100
    return 9 * bit * e, bit * (1 + (10 * e if e < 0 else e)) - 1


def predicted(bit, s, err, b0, a):
    lo, hi = derived(bit, err)
    return max(lo, b0) - 1e-9 <= s <= min(hi, bit * (1 + err / 10) - a) + 1e-9


def tolerance(points):
    # ends of the unbroken run of passing errors around 0 in {err: bool}
    if not points.get(0.0):
        return None
    out = []
    for side in (sorted((k for k in points if k < 0), reverse=True), sorted(k for k in points if k > 0)):
        end = 0.0
        for k in side:
            if not points[k]:
                break
            end = k
        out.append(end)
    return tuple(out)


def outline(region, xs, ys, step, px, py, cw, ch, style):
    cells = {(i, y) for i, x in enumerate(xs) for y in ys if (x, y) in region}
    edge = []
    for i, y in cells:
        x0, y0 = px(i) - cw / 2, py(y) - ch / 2
        for nb, seg in (((i - 1, y), "M%g %g v%g" % (x0, y0, ch)), ((i + 1, y), "M%g %g v%g" % (x0 + cw, y0, ch)),
                        ((i, y + step), "M%g %g h%g" % (x0, y0, cw)),
                        ((i, y - step), "M%g %g h%g" % (x0, y0 + ch, cw))):
            if nb not in cells:
                edge.append(seg)
    return '<path d="%s" %s fill="none"/>' % (" ".join(sorted(edge)), style)


def svg(title, xs, ys, grid, inside, blue, blue_text, xlabel, ylabel, xtick, ytick, ref=None, ref_text="",
        inside_text="predicted pass region"):
    # grid {(x, y): pass}; inside: predicted points; blue: polylines in (column index, y value) coordinates
    cw, ch, step = 18, max(9, 360 // len(ys)), ys[1] - ys[0]
    left, top, w, h = 62, 78, cw * len(xs), ch * len(ys)
    width, height = max(left + w, 640) + 24, top + h + 52

    def px(i):
        return left + i * cw + cw / 2

    def py(v):
        return top + (ys[-1] - v) / step * ch + ch / 2

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'font-family="system-ui, sans-serif" font-size="11" fill="#191919">' % (width, height, width, height),
           '<rect width="100%%" height="100%%" fill="#ffffff"/>' % (),
           '<text x="12" y="20" font-size="14" font-weight="600">%s</text>' % title,
           '<rect x="12" y="34" width="10" height="10" fill="#0aac23"/><text x="26" y="43">pass</text>',
           '<path d="M64 36 l6 6 m0 -6 l-6 6" stroke="#dc3c3d" stroke-width="1.5"/><text x="76" y="43">fail</text>',
           '<path d="M112 39 h20" stroke="#191919" stroke-width="2"/><text x="136" y="43">%s</text>' % inside_text,
           '<path d="M268 39 h20" stroke="#257de0" stroke-width="2" stroke-dasharray="5 3"/>'
           '<text x="292" y="43">%s</text>' % blue_text]
    if ref is not None:
        out.append('<path d="M12 59 h20" stroke="#666666" stroke-width="1" stroke-dasharray="2 3"/>'
                   '<text x="36" y="63">%s</text>' % ref_text)
    for i, x in enumerate(xs):
        for y in ys:
            ok = grid[(x, y)]
            tip = "<title>x = %g, y = %d: %s</title>" % (x, y, "pass" if ok else "fail")
            if ok:
                out.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="#0aac23">%s</rect>' % (
                    px(i) - cw / 2 + 1, py(y) - ch / 2 + 0.5, cw - 2, ch - 1, tip))
            else:
                cx, cy, r = px(i), py(y), min(ch, 8) / 2 - 1
                out.append('<path d="M%.1f %.1f l%.1f %.1f m0 %.1f l%.1f %.1f" stroke="#dc3c3d" stroke-width="1.2" '
                           'fill="none">%s</path>' % (cx - r, cy - r, 2 * r, 2 * r, -2 * r, -2 * r, 2 * r, tip))
    out.append(outline(inside, xs, ys, step, px, py, cw, ch, 'stroke="#191919" stroke-width="2"'))
    for line in blue:
        out.append('<polyline points="%s" stroke="#257de0" stroke-width="2" stroke-dasharray="5 3" fill="none"/>' %
                   " ".join("%g,%g" % (px(i), py(v)) for i, v in line))
    if ref is not None:
        out.append('<path d="M%g %g h%g" stroke="#666666" stroke-width="1" stroke-dasharray="2 3"/>' % (left, py(ref), w))
    out.append('<path d="M%d %d v%d h%d" stroke="#666666" fill="none"/>' % (left, top, h, w))
    for i, x in list(enumerate(xs))[::xtick]:
        out.append('<text x="%g" y="%d" text-anchor="middle" fill="#666666">%g</text>' % (px(i), top + h + 16, x))
    for y in [v for v in ys if v % ytick == 0]:
        out.append('<text x="%d" y="%g" text-anchor="end" fill="#666666">%d</text>' % (left - 8, py(y) + 4, y))
    out.append('<text x="%g" y="%d" text-anchor="middle">%s</text>' % (left + w / 2, top + h + 38, xlabel))
    out.append('<text transform="translate(18 %g) rotate(-90)" text-anchor="middle">%s</text>' % (top + h / 2, ylabel))
    return "\n".join(out + ["</svg>"]) + "\n"


def uart_svg(bit, grid, b0, a):
    ys, n = list(BITS[bit]), len(OFFSETS)
    upper = [(i, bit * (1 + e / 10) - a + 0.5) for i, e in enumerate(OFFSETS)]
    blue = [[(-0.5, b0 - 0.5), (n - 0.5, b0 - 0.5)], [(i, v) for i, v in upper if ys[0] <= v <= ys[-1] + 0.5]]
    return svg("uart_rx.s margin, BIT = %d clk (%.3g Mbaud at 50 MHz)" % (bit, 50 / bit), OFFSETS, ys, grid,
               {(e, s) for e, s in grid if predicted(bit, s, e, b0, a)}, blue,
               "assembler bounds (s &gt;= %d; start guard %d clk after stop sample)" % (b0, a),
               "sender bit-period error, % (positive = slow sender)", "sample point s, clk after the start edge", 4,
               max(1, bit // 10), bit // 2, "shipped sample point s = %d" % (bit // 2))


@functools.lru_cache(maxsize=None)
def spi_image():
    return assemble_text(open(os.path.join(PROG, "spi_tgt.s")).read(), {}, name=os.path.join(PROG, "spi_tgt.s"))


def spi_point(period, lead):
    img = spi_image()
    table = [img.words[img.label("table") + k] for k in range(8)]
    for phase in range(4):
        for frac in (0.02, 0.98):
            c = boot(img, phase, trace=False)
            ctrls, t = [], c.cycle + 60
            for cmd in (0, 1, 3):
                x = SpiController(period, 0, [cmd, 0, 0, 0], phase=frac, t0=t, cs_setup=lead)
                ctrls.append(x)
                t = x.cs_hi + 60 - frac
            simulate(c, int(ctrls[-1].cs_hi) + 40, uio_spi(Seq(ctrls)))
            miso = changes(c, lambda uo, out, oe: (out >> 2) & (oe >> 2) & 1)
            if [x.sample(miso) for x in ctrls] != [[0] + table[k:k + 3] for k in (0, 1, 3)]:
                return False
    return True


def spi_bounds():
    # (HOLD, sampler): the CS-low tick delay and the largest .deadline of the sampler re-arm
    d = [x["bound"] for x in spi_image().deadlines]
    return d[0], max(d[1:])


def spi_derived(period, lead):
    hold = spi_bounds()[0]
    return lead >= hold + 2 and period >= SPI_MISO


def spi_predicted(period, lead):
    return spi_derived(period, lead) and period >= spi_bounds()[1]


def spi_section(res):
    hold, sampler = spi_bounds()
    xs, ys = list(SPI_T), list(SPI_LEAD)
    grid = {(t, y): res[("spi", t, y)] for t in xs for y in ys}
    inside = {p for p in grid if spi_predicted(*p)}
    bad = [p for p in inside if not grid[p]]
    same = sum(grid[p] == spi_derived(*p) for p in grid)
    i = xs.index(sampler)
    blue = [[(i - 0.5, hold + 1.5), (i - 0.5, ys[-1] + 0.5)], [(-0.5, hold + 1.5), (len(xs) - 0.5, hold + 1.5)]]
    with open(os.path.join(ROOT, "docs", "images", "margin_spi_tgt.svg"), "w") as f:
        f.write(svg("spi_tgt.s margin, SPI mode 0, default slot map", xs, ys, grid, inside, blue,
                    "assembler bounds (tick %d clk after CS; sampler armed &lt;= %d clk)" % (hold, sampler),
                    "SCK period, clk (50 MHz: 10 clk = 5 MHz)", "CS fall to first sampling edge, clk", 2, 2))
    text = ["", "## SPI target (spi_tgt.s, mode 0)", "", "![spi_tgt margin](images/margin_spi_tgt.svg)", "",
            "A point passes only if the three register reads return the table bytes for all 4 slot phases and both "
            "edge extremes. ISS pad levels: pad and wire delays are not included.", "",
            "| boundary | CS lead (clk) | SCK period (clk) |", "|---|---|---|",
            "| derived: tick after CS low, MISO latency | >= %d | >= %d |" % (hold + 2, SPI_MISO),
            "| predicted: with the sampler never late (assembler) | >= %d | >= %d |" % (hold + 2, sampler),
            "| measured | >= %d | >= %d |" % (min(y for (t, y), v in grid.items() if v),
                                              min(t for (t, y), v in grid.items() if v)), "",
            "The derived boundary equals the measurement at %d of %d points. Between %d and %d clk the sampler is armed "
            "late and still samples inside the data window." % (same, len(grid), SPI_MISO, sampler - 1)]
    return text, [("spi",) + p for p in bad]


def can_wire(ext, ident, data):
    # (bits SOF..intermission, number of bits before the CRC delimiter)
    body = can_stuff(can_bits(ident, data, ext=ext))
    return body + [1, 0, 1] + [1] * 10, len(body)                 # delimiter, ACK by another node, EOF, IFS


@functools.lru_cache(maxsize=None)
def can_image(s):
    path = os.path.join(PROG, "can2b.s")
    defs = {"BIT": CAN_BIT, "SJW": CAN_SJW, "LISTEN": 1, "SPP": s}
    return assemble_text(open(path).read(), {k: str(v) for k, v in defs.items()}, name=path)


def can_line(t0, period):
    wires = [can_wire(*f)[0] for f in CAN_FRAMES]
    starts, t = [], t0
    for w in wires:
        starts.append((t, w))
        t += len(w) * period

    def level(x):
        for a, w in reversed(starts):
            if x >= a:
                k = int((x - a) / period)
                return w[k] if k < len(w) else 1
        return 1

    return level, t


def can_point(s, err):
    img = can_image(s)
    want = [v for ext, ident, data in CAN_FRAMES for v in rx_expect(ident, data, ext=ext)]
    for phase in (0, 1):                                          # slot map 1,0,1,0: two distinct phases
        for frac in (0.02, 0.98):
            c = boot(img, phase, trace=False)
            level, end = can_line(c.cycle + 14 * CAN_BIT + frac, CAN_BIT * (1 + err / 100))
            simulate(c, int(end) - c.cycle + 3 * CAN_BIT, lambda t, ch: (8, level(t) << 4))
            if rx_stream(c) != want or c.eng[1].ovr:
                return False
    return True


def can_derived(s, err, rearm=None):
    # ideal sampler: hard sync at SOF, jump <= SJW on recessive->dominant edges up to the CRC; every checked
    # sample reads its own bit value. rearm[f][i]: clk after sample i of frame f until edges are watched again
    # (an earlier edge is seen late): the part of the program's timing that this model can include
    period = CAN_BIT * (1 + err / 100)
    for f, (ext, ident, data) in enumerate(CAN_FRAMES):
        bits, body = can_wire(ext, ident, data)
        for delta in (0.0, 0.999):
            d = s + delta                                         # sample time after the true start of bit i
            for i in range(len(bits) - 1):
                if i:
                    last, d = d, d + CAN_BIT - period
                    if i < body and bits[i - 1] and not bits[i]:
                        seen = d - (max(0, last + rearm[f][i - 1] - period) if rearm else 0)
                        d -= max(-CAN_SJW, min(CAN_SJW, seen - s - delta))
                j = i + int(d // period)
                if i != body + 1 and (bits[j] if 0 <= j < len(bits) else 1) != bits[i]:   # ACK slot not checked
                    return False
    return True


@functools.lru_cache(maxsize=None)
def can_rearm():
    # clk from each data / stuff sample to the next guard being armed, from one run at the nominal rate (SPP 50)
    img = can_image(50)
    c = boot(img, 0, trace=True)
    level, end = can_line(c.cycle + 14 * CAN_BIT + 0.02, CAN_BIT)
    simulate(c, int(end) - c.cycle, lambda t, ch: (8, level(t) << 4))
    arms = [cy for cy, pc, ir in c.eng[1].arms if is_guarded(ir)]
    samples = (img.label("dsmp"), img.label("ssmp"))
    d = [arms[bisect.bisect_right(arms, cy)] - cy for cy, pc, *_ in c.eng[1].fires if pc in samples]
    out, k = [], 0
    for f in CAN_FRAMES:
        body = can_wire(*f)[1]
        out.append([0] + d[k:k + body - 1])                       # index 0 = SOF (dominant: no edge follows)
        k += body - 1
    assert k == len(d), "can2b.s changed: %d samples, %d bits" % (len(d), k)
    return out


def can_bound():
    # the assembler's bound from the SOF edge to the arming of the first sample's guard
    img = can_image(70)
    return img.bounds[next(a for a in sorted(img.words) if "@fall p0" in img.src[a][2])]


def can_section(res):
    b0 = can_bound()
    xs, ys = CAN_OFFSETS, list(CAN_S)
    grid = {(e, s): res[("can", s, e)] for s in ys for e in xs}
    ideal = {p for p in grid if can_derived(p[1], p[0])}
    beyond = [p for p, v in grid.items() if v and p not in ideal]
    r = can_rearm()
    fit = sum(v == can_derived(s, e, r) for (e, s), v in grid.items())
    arm = sorted(v for f in r for v in f[1:])
    with open(os.path.join(ROOT, "docs", "images", "margin_can_rx.svg"), "w") as f:
        f.write(svg("can2b.s receive margin, 500 kbit/s, SJW = %d clk" % CAN_SJW, xs, ys, grid, ideal,
                    [[(-0.5, b0), (len(xs) - 0.5, b0)]], "assembler bound (s &gt;= %d at SOF)" % b0,
                    "sender bit-period error, % (positive = slow sender)", "sample point, % of the bit", 4, 5,
                    70, "default sample point 70 %", inside_text="theoretical boundary"))
    ranges = [("theoretical", tolerance({e: can_derived(70, e) for e in CAN_FINE})),
              ("measured", tolerance({e: res[("can", 70, e)] for e in CAN_FINE}))]
    safe = [s for s in ys if all(grid[(e, s)] for e in xs if abs(e) <= 1)]
    text = ["", "## CAN receiver (can2b.s, SJW resynchronisation)", "", "![can2b margin](images/margin_can_rx.svg)", "",
            "Listen-only build, BIT %d clk, SJW %d clk. A point passes only if three frames (%d bits with long runs "
            "and stuff bits) are received with good events for 2 slot phases and both edge extremes. The sender is "
            "open loop with its own bit period; ISS pad levels, no transceiver or wire delay." %
            (CAN_BIT, CAN_SJW, sum(len(can_wire(*f)[0]) for f in CAN_FRAMES)), "",
            "**Unlike UART and SPI, there is no proven pass region here, and the chip does not reach the theoretical "
            "boundary.**", "",
            "| at sample point 70 % (0.05 % steps) | sender error range |", "|---|---|"]
    text += ["| %s | %+.2f .. %+.2f %% |" % ((k,) + v) for k, v in ranges]
    text += ["", "| grid (%d points) | count |" % len(grid), "|---|---|",
             "| inside the theoretical boundary | %d |" % len(ideal), "| of them passing | %d |" % sum(grid.values()),
             "| passing outside it | %d |" % len(beyond), "",
             "- Sample points that pass every swept error within +-1 %%: %s %%." % span_step(safe, 3),
             "- Theoretical boundary: hard sync at the start of frame, jumps of at most SJW on recessive-to-dominant "
             "edges up to the CRC, none after it, no processing time.",
             "- Assembler: only the start-of-frame sample is proven (s >= %d). Paths that return from the receive "
             "subroutine have no static bound, so it guarantees nothing about the rest of the frame." % b0,
             "- Late sample points: the receiver watches for the next edge %d..%d clk after a sample (median %d; the "
             "long ones follow the header fields). An edge that comes sooner is seen late. The boundary with this "
             "added agrees with the measurement at %d of %d points." % (arm[0], arm[-1], arm[len(arm) // 2], fit,
                                                                       len(grid)),
             "- Early sample points: restarting the bit timer after an edge takes longer than the time left to the "
             "new sample point, and a bit is lost (seen in the ISS trace at 14 %, -1 %).",
             "- The frames matter: can2b.s passes +-1.75 % on all-00, all-FF and all-AA frames (its tests), but less "
             "on the mixed frames used here.",
             "- Receiver margin against one sender only: error flags and the transmit side are not swept."]
    return text, [("can",) + p for p in beyond]


def span_step(v, step):
    # [26,29,32,50] with step 3 -> "26-32, 50"
    out, i = [], 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[j] + step:
            j += 1
        out.append("%d" % v[i] if i == j else "%d-%d" % (v[i], v[j]))
        i = j + 1
    return ", ".join(out) or "none"


def run(task):
    point = {"spi": spi_point, "can": can_point}.get(task[0])
    return task, point(*task[1:]) if point else uart_point(*task)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=8)
    a = ap.parse_args(argv)
    fine = [k / 10 for k in range(-80, 81)]
    tasks = {(bit, s, e) for bit, ys in BITS.items() for s in ys for e in OFFSETS}
    tasks |= {(bit, bit // 2, e) for bit in BITS for e in fine}
    tasks |= {("spi", t, y) for t in SPI_T for y in SPI_LEAD}
    tasks |= {("can", s, e) for s in CAN_S for e in CAN_OFFSETS}
    tasks |= {("can", 70, e) for e in CAN_FINE}
    with Pool(min(a.j, 12)) as pool:
        res = dict(pool.map(run, sorted(tasks, key=str), chunksize=4))
    doc = ["# Timing margin", "",
           "Generated by `make margin` on the ISS; method and derivation: [margin_design.md](spec/margin_design.md). "
           "A point passes only if all of %s arrive for all 4 slot phases and both start-edge extremes." %
           " ".join("%02X" % v for v in DATA), "", "## UART receiver (uart_rx.s, 8N1)", ""]
    broken = []
    summary = ["| BIT (clk) | Mbaud | sample point | predicted error range | measured (0.1 % steps) | predicted points "
               "| of them failing | passing beyond prediction |", "|---|---|---|---|---|---|---|---|"]
    tables = []
    for bit, ys in BITS.items():
        b0, arm = uart_bounds(bit)
        grid = {(e, s): res[(bit, s, e)] for s in ys for e in OFFSETS}
        with open(os.path.join(ROOT, "docs", "images", "margin_uart_rx_bit%d.svg" % bit), "w") as f:
            f.write(uart_svg(bit, grid, b0, arm))
        inside = [(e, s) for e, s in grid if predicted(bit, s, e, b0, arm)]
        bad = [p for p in inside if not grid[p]]
        broken += [(bit,) + p for p in bad]
        mid = bit // 2
        pred = [e for e in fine if predicted(bit, mid, e, b0, arm)]
        meas = tolerance({e: res[(bit, mid, e)] for e in fine})
        summary.append("| %d | %.3g | %d | %+.1f .. %+.1f %% | %+.1f .. %+.1f %% | %d | %d | %d |" % (
            bit, 50 / bit, mid, min(pred), max(pred), meas[0], meas[1], len(inside), len(bad),
            sum(v for p, v in grid.items() if p not in inside)))
        exact = sum([s for s in ys if derived(bit, e)[0] - 1e-9 <= s <= derived(bit, e)[1] + 1e-9]
                    == [s for s in ys if grid[(e, s)]] for e in OFFSETS)
        tables += ["", "### BIT = %d" % bit, "", "![uart_rx margin, BIT %d](images/margin_uart_rx_bit%d.svg)" % (bit, bit),
                   "", "Assembler: first sample guard armed <= %d clk after the start edge; start guard armed %d clk after "
                   "the stop sample." % (b0, arm), "",
                   "The sampling inequality alone (without the assembler's s >= %d) equals the measured passing set in "
                   "%d of %d error columns. Points also pass below s = %d: the assembler credits instruction prefetch "
                   "only where `.assume armed` states a minimum wait (ISA.md 10), and the start-edge guard states "
                   "none, so its bound is conservative." %
                   (b0, exact, len(OFFSETS), b0), "",
                   "| error % | predicted s | measured passing s |", "|---|---|---|"]
        for e in OFFSETS[::2]:
            p = [s for s in ys if predicted(bit, s, e, b0, arm)]
            m = [s for s in ys if grid[(e, s)]]
            tables.append("| %+g | %s | %s |" % (e, span(p), span(m)))
    spi, spi_bad = spi_section(res)
    can, can_bad = can_section(res)
    doc += summary + tables + spi + can
    broken += spi_bad + can_bad
    with open(os.path.join(ROOT, "docs", "MARGIN.md"), "w") as f:
        f.write("\n".join(doc) + "\n")
    print("margin: %d points, %d outside their bound" % (len(tasks), len(broken)))
    for p in broken[:20]:
        print("  predicted but failing (CAN: passing beyond theory):", p)
    return 1 if broken else 0


def span(v):
    # [3,4,5,9] -> "3-5, 9"
    out, i = [], 0
    while i < len(v):
        j = i
        while j + 1 < len(v) and v[j + 1] == v[j] + 1:
            j += 1
        out.append("%d" % v[i] if i == j else "%d-%d" % (v[i], v[j]))
        i = j + 1
    return ", ".join(out) or "none"


if __name__ == "__main__":
    sys.exit(main())
