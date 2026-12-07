#!/usr/bin/env python3
# Margin (shmoo) sweeps on the ISS (docs/spec/margin_design.md). usage: margin.py [-j N] -> docs/MARGIN.md + SVGs
import argparse
import functools
import os
import sys
from multiprocessing import Pool

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests")]
from harness import PROG, boot, simulate                          # noqa: E402
from jspe_asm import assemble_text                                # noqa: E402
from models import UartSender                                     # noqa: E402

DATA = [0x55, 0xAA, 0x00, 0xFF, 0x55]
OFFSETS = [k / 2 for k in range(-16, 17)]                         # sender bit-period error, %
BITS = {50: range(1, 50), 16: range(1, 16)}                       # BIT -> sample points swept
SAMPLE = "li    R0, #BIT - BIT / 2"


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


def svg(bit, grid, b0, a):
    ys = list(BITS[bit])
    cw, ch = 18, max(9, 360 // len(ys))
    left, top, w, h = 62, 78, cw * len(OFFSETS), ch * len(ys)
    width, height = left + w + 24, top + h + 52

    def px(err):
        return left + (err - OFFSETS[0]) * 2 * cw + cw / 2

    def py(s):
        return top + (ys[-1] - s) * ch + ch / 2

    out = ['<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d" '
           'font-family="system-ui, sans-serif" font-size="11" fill="#191919">' % (width, height, width, height),
           '<rect width="100%" height="100%" fill="#ffffff"/>',
           '<text x="12" y="20" font-size="14" font-weight="600">uart_rx.s margin, BIT = %d clk (%.3g Mbaud at 50 MHz)'
           '</text>' % (bit, 50 / bit),
           '<rect x="12" y="34" width="10" height="10" fill="#0aac23"/><text x="26" y="43">pass</text>',
           '<path d="M64 36 l6 6 m0 -6 l-6 6" stroke="#dc3c3d" stroke-width="1.5"/><text x="76" y="43">fail</text>',
           '<path d="M112 39 h20" stroke="#191919" stroke-width="2"/><text x="136" y="43">predicted pass region</text>',
           '<path d="M268 39 h20" stroke="#257de0" stroke-width="2" stroke-dasharray="5 3"/>'
           '<text x="292" y="43">assembler bounds (s &gt;= %d; start guard %d clk after stop sample)</text>' % (b0, a),
           '<path d="M12 59 h20" stroke="#666666" stroke-width="1" stroke-dasharray="2 3"/>'
           '<text x="36" y="63">shipped sample point s = %d</text>' % (bit // 2)]
    for (err, s), ok in grid.items():
        x, y = px(err) - cw / 2, py(s) - ch / 2
        tip = "<title>error %+.1f %%, s = %d: %s</title>" % (err, s, "pass" if ok else "fail")
        if ok:
            out.append('<rect x="%.1f" y="%.1f" width="%d" height="%d" fill="#0aac23">%s</rect>' % (
                x + 1, y + 0.5, cw - 2, ch - 1, tip))
        else:
            cx, cy, r = px(err), py(s), min(ch, 8) / 2 - 1
            out.append('<path d="M%.1f %.1f l%.1f %.1f m0 %.1f l%.1f %.1f" stroke="#dc3c3d" stroke-width="1.2" '
                       'fill="none">%s</path>' % (cx - r, cy - r, 2 * r, 2 * r, -2 * r, -2 * r, 2 * r, tip))
    inside = {(err, s) for err, s in grid if predicted(bit, s, err, b0, a)}
    edge = []
    for err, s in inside:
        x0, y0 = px(err) - cw / 2, py(s) - ch / 2
        for nb, seg in (((err - 0.5, s), "M%g %g v%g" % (x0, y0, ch)), ((err + 0.5, s), "M%g %g v%g" % (x0 + cw, y0, ch)),
                        ((err, s + 1), "M%g %g h%g" % (x0, y0, cw)), ((err, s - 1), "M%g %g h%g" % (x0, y0 + ch, cw))):
            if nb not in inside:
                edge.append(seg)
    out.append('<path d="%s" stroke="#191919" stroke-width="2" fill="none"/>' % " ".join(sorted(edge)))
    blue = 'stroke="#257de0" stroke-width="2" stroke-dasharray="5 3" fill="none"'
    out.append('<path d="M%g %g h%g" %s/>' % (left, py(b0) + ch / 2, w, blue))
    upper = [(err, bit * (1 + err / 10) - a) for err in OFFSETS]
    upper = [(err, s) for err, s in upper if ys[0] <= s <= ys[-1]]
    out.append('<polyline points="%s" %s/>' % (" ".join("%g,%g" % (px(e), py(s) - ch / 2) for e, s in upper), blue))
    out.append('<path d="M%g %g h%g" stroke="#666666" stroke-width="1" stroke-dasharray="2 3"/>' % (
        left, py(bit // 2), w))
    out.append('<path d="M%d %d v%d h%d" stroke="#666666" fill="none"/>' % (left, top, h, w))
    for err in OFFSETS[::4]:
        out.append('<text x="%g" y="%d" text-anchor="middle" fill="#666666">%+g</text>' % (px(err), top + h + 16, err))
    for s in [v for v in ys if v % max(1, bit // 10) == 0]:
        out.append('<text x="%d" y="%g" text-anchor="end" fill="#666666">%d</text>' % (left - 8, py(s) + 4, s))
    out.append('<text x="%g" y="%d" text-anchor="middle">sender bit-period error, %% (positive = slow sender)</text>' % (
        left + w / 2, top + h + 38))
    out.append('<text transform="translate(18 %g) rotate(-90)" text-anchor="middle">sample point s, clk after the start '
               'edge</text>' % (top + h / 2))
    return "\n".join(out + ["</svg>"]) + "\n"


def run(task):
    return task, uart_point(*task)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("-j", type=int, default=8)
    a = ap.parse_args(argv)
    fine = [k / 10 for k in range(-80, 81)]
    tasks = {(bit, s, e) for bit, ys in BITS.items() for s in ys for e in OFFSETS}
    tasks |= {(bit, bit // 2, e) for bit in BITS for e in fine}
    with Pool(min(a.j, 12)) as pool:
        res = dict(pool.map(run, sorted(tasks), chunksize=4))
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
            f.write(svg(bit, grid, b0, arm))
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
                   "%d of %d error columns. The points passing below s = %d are the margin of that bound: it is the "
                   "worst case over fetch states, which this program does not reach here." %
                   (b0, exact, len(OFFSETS), b0), "",
                   "| error % | predicted s | measured passing s |", "|---|---|---|"]
        for e in OFFSETS[::2]:
            p = [s for s in ys if predicted(bit, s, e, b0, arm)]
            m = [s for s in ys if grid[(e, s)]]
            tables.append("| %+g | %s | %s |" % (e, span(p), span(m)))
    doc += summary + tables
    with open(os.path.join(ROOT, "docs", "MARGIN.md"), "w") as f:
        f.write("\n".join(doc) + "\n")
    print("margin: %d points, %d predicted-but-failing" % (len(tasks), len(broken)))
    for p in broken[:20]:
        print("  BIT %d error %+.1f s %d" % (p[0], p[1], p[2]))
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
