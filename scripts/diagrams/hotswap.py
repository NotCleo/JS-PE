#!/usr/bin/env python3
# Timeline of the hot-swap demo (docs/08_demo_hotswap.md), drawn from a run of the demo on the simulator (about 20 s): when each
# program was loaded, started and stopped, and every change of its pads. usage: hotswap.py [folder]
import os
import sys
import tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "sw", "tests"))
import hotswap as H                                                                                      # noqa: E402

W, HT, X0, X1, TOP, ROW = 1200, 520, 150, 1176, 96, 84
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
PADS = {0: "uo_out[0]", 1: "uio[0..3], then [7]", 2: "uio[5], uio[6]"}
STEP = ["UART in", "SPI in", "I2C in", "UART goes on", "Joybus replaces SPI"]                        # the numbered steps of the demo
LABEL = {"uart": "UART sender", "spi": "SPI target", "i2c": "I2C sensor", "joybus": "Joybus pad"}
THEMES = {"light": dict(bg="#ffffff", ink="#14181d", dim="#4b5560", lane="#f3f5f8", line="#c9ced6", load="#9aa3af", mark="#14181d",
                        uart=("#dbe8ff", "#1d5fd1"), spi=("#d9f2e3", "#0b7f43"), i2c=("#ffe6d1", "#b34f00"), joybus=("#f0dcf7", "#8a1fa8")),
          "dark": dict(bg="#0e1116", ink="#eef1f5", dim="#aab4c0", lane="#171b22", line="#3a424d", load="#7d8895", mark="#eef1f5",
                       uart=("#1b2c4d", "#74a8ff"), spi=("#143524", "#4fd38a"), i2c=("#432a14", "#ff9f47"), joybus=("#38204a", "#dc8bff"))}


def draw(rig, c):
    out, end = [], rig.c.cycle
    x = lambda t: X0 + (X1 - X0) * t / end                                                               # noqa: E731
    y = lambda e: TOP + 40 + ROW * e                                                                     # noqa: E731

    def rect(a, b, w, h, fill, stroke="none", r=0, extra=""):
        out.append('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" rx="%g" fill="%s" stroke="%s"%s/>' % (a, b, w, h, r, fill, stroke, extra))

    def text(a, b, s, size=14, color="ink", anchor="start", bold=False):
        out.append('<text x="%.1f" y="%.1f" font-family="%s" font-size="%g" fill="%s" text-anchor="%s"%s>%s</text>'
                   % (a, b, FONT, size, c.get(color, color), anchor, ' font-weight="700"' if bold else "", s))

    rect(0, 0, W, HT, c["bg"])
    out.append('<defs><pattern id="h" width="7" height="7" patternUnits="userSpaceOnUse" patternTransform="rotate(45)">'
               '<rect width="3" height="7" fill="%s"/></pattern></defs>' % c["load"])
    text(24, 32, "Programs change while the other engines run", 20, bold=True)
    text(24, 54, "One run on the simulator at 50 MHz. The fine lines are the real edges on the pads of each program.", 14, "dim")
    # step numbers over the action, their lines behind the bars
    at = [m[2] for m in rig.marks if m[0] == "load"][:3] + [[m[2] for m in rig.marks if m[:2] == ("start", 0)][1]] + \
         [[m[2] for m in rig.marks if m[:2] == ("stop", 1)][0]]
    for i, t in enumerate(at, 1):
        out.append('<path d="M%.1f %dV%d" stroke="%s" stroke-dasharray="4 4"/>' % (x(t), TOP + 8, y(3) + 58, c["dim"]))
        out.append('<circle cx="%.1f" cy="%d" r="13" fill="%s"/>' % (x(t), TOP - 6, c["ink"]))
        text(x(t), TOP - 1, str(i), 14, c["bg"], "middle", True)
        text(x(t) + (-18 if i in (1, 4) else 18), TOP - 1, STEP[i - 1], 13, "ink", "end" if i in (1, 4) else "start")
    for e in range(4):
        rect(X0, y(e), X1 - X0, 58, c["lane"], r=6, extra=' opacity="0.8"')
        text(24, y(e) + 18, "Engine %d" % e, 16, bold=True)
        text(24, y(e) + 36, "free" if e == 3 else "words " + {0: "0 to 7", 1: "8 to 98", 2: "104 to 159"}[e], 13, "dim")
        text(24, y(e) + 53, PADS.get(e, ""), 12, "dim")
    for n, (_, e, _) in H.PROGS.items():
        fill, edge = c[n]
        a, stop = rig.t0[n], rig.t0[n] + rig.length[n]
        on = [t for k, m, t, _ in rig.marks if m == e and k == "start" and a <= t < stop]
        off = [t for k, m, t, _ in rig.marks if m == e and k == "stop" and a < t <= stop] + [stop]
        for s, t in zip(on, off):
            rect(x(s), y(e), x(t) - x(s), 58, fill, edge, 4)
        at = sorted({round(x(a + t), 1) for t, _ in rig.trace[n][1:]})
        out.append('<path d="%s" stroke="%s" stroke-width="0.7"/>' % ("".join("M%g %gv22" % (v, y(e) + 31) for v in at), edge))
        text(x(on[0]) + 24, y(e) + 21, LABEL[n], 14, edge, bold=True)
        for s in on[1:]:
            text(x(s) + 24, y(e) + 21, "goes on", 14, edge, bold=True)
        for s, t in zip(off, on[1:]):
            text((x(s) + x(t)) / 2, y(e) + 34, "stopped", 13, "dim", "middle")
    for k, e, a, b in sorted(rig.marks, key=lambda m: m[0] != "load"):
        if k == "load":
            rect(x(a), y(e), x(b) - x(a), 58, "url(#h)", c["load"], 4)
        else:
            m, s = x(a), y(e) + 9
            d = "M%.1f %.1fl11 6.5l-11 6.5z" % (m + 6, s) if k == "start" else "M%.1f %.1fh11v11h-11z" % (m + 3, s + 1)
            out.append('<path d="%s" fill="%s"/>' % (d, c["mark"]))
    for ms in range(0, int(end / 50000) + 1):
        out.append('<path d="M%.1f %dv6" stroke="%s"/>' % (x(ms * 50000), y(3) + 60, c["dim"]))
        text(x(ms * 50000), y(3) + 82, "%d ms" % ms if ms else "0", 13, "dim", "middle")
    ly, lx = HT - 18, X0
    rect(lx, ly - 13, 26, 16, "url(#h)", c["load"], 3)
    text(lx + 34, ly, "load over the host link", 13, "dim")
    out.append('<path d="M%d %dl11 6.5l-11 6.5z" fill="%s"/>' % (lx + 210, ly - 11, c["mark"]))
    text(lx + 228, ly, "start", 13, "dim")
    out.append('<path d="M%d %dh11v11h-11z" fill="%s"/>' % (lx + 290, ly - 10, c["mark"]))
    text(lx + 308, ly, "stop", 13, "dim")
    out.append('<path d="M%d %dv16m4 -16v16m7 -16v16" stroke="%s" stroke-width="0.9"/>' % (lx + 372, ly - 13, c["ink"]))
    text(lx + 392, ly, "one line = one edge on a pin", 13, "dim")
    out.append('<path d="M%d %dv18" stroke="%s" stroke-dasharray="4 4"/>' % (lx + 596, ly - 14, c["dim"]))
    text(lx + 606, ly, "moment of a step, 1 to 5", 13, "dim")
    text(lx + 790, ly, "empty: nothing loaded", 13, "dim")
    return '<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n%s\n</svg>\n' % (W, HT, W, HT, "\n".join(out))


if __name__ == "__main__":
    folder = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ROOT, "diagrams", "02_applications")
    seen = H.iss(H.hot, H.write_images(tempfile.mkdtemp()))
    H.good(seen)
    for theme, colours in THEMES.items():
        with open(os.path.join(folder, "hotswap.%s.svg" % theme), "w", encoding="utf-8") as f:
            f.write(draw(seen, colours))
