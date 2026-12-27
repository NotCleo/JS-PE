# Wiring guides: Tiny Tapeout demo board, breadboard and partner in an isometric drawing of our own, one per row of
# parts.py plus the two uses the competition describes. Board outline and header positions: tt-demo-pcb at babd080
# (85 x 85 mm, J14 INPUT, J15 BIDIR, J16 OUTPUT); pins 1-6 are the upper row, pin 1 on the right seen from the front.
import math
import os
import sys
from xml.sax.saxutils import escape

import dg
from parts import ROWS, USES, pmod

C30, K = math.cos(math.radians(30)), 3.3                 # px per mm
PIN1 = {"INPUT": 25.7, "BIDIR": 48.56, "OUTPUT": 71.42}  # x of Pmod pin 1, mm from the left board edge
P = 2.54
BBY = 122                                                # back edge of the breadboard
SIG = ["#2F6FDE", "#1E9E5A", "#8A4FD0", "#0FA3B1", "#D4537E", "#7A8B00", "#5B6BC0", "#00796B"]
RED, BLK, AUX = "#D32F2F", "#222222", "#EF7D00"
RAIL_P, RAIL_N = BBY + 4, BBY + 4 + P
ROW0 = RAIL_N + 2 * P                                    # y of terminal row 0 (rows 0..4)
AUX_P, AUX_N = ROW0 + 6 * P, ROW0 + 7 * P
BBD = AUX_N + 4 - BBY


def iso(x, y, z=0):
    return (x - y) * C30 * K, ((x + y) / 2 - z) * K


def pin_xyz(head, pin):
    col, low = (pin - 1) % 6, pin > 6
    return PIN1[head] - P * col, 88.5, 1.6 + (3.0 if low else 3.0 + P)


class Pic:
    def __init__(self, theme):
        self.th, self.o, self.b = dg.THEMES[theme], [], [1e9, 1e9, -1e9, -1e9]
        self.dark = theme == "dark"

    def see(self, x, y):
        b = self.b
        self.b = [min(b[0], x), min(b[1], y), max(b[2], x), max(b[3], y)]

    def poly(self, pts, fill, stroke="none", w=0.8):
        q = [iso(*p) for p in pts]
        for p in q:
            self.see(*p)
        self.o.append('<polygon points="%s" fill="%s" stroke="%s" stroke-width="%s" stroke-linejoin="round"/>'
                      % (" ".join("%.1f,%.1f" % p for p in q), fill, stroke, w))

    def box(self, x, y, z, dx, dy, dz, top, front, side, stroke="none"):
        X, Y, Z = x + dx, y + dy, z + dz
        self.poly([(x, Y, z), (X, Y, z), (X, Y, Z), (x, Y, Z)], front, stroke)
        self.poly([(X, y, z), (X, Y, z), (X, Y, Z), (X, y, Z)], side, stroke)
        self.poly([(x, y, Z), (X, y, Z), (X, Y, Z), (x, Y, Z)], top, stroke)

    def top_text(self, x, y, z, s, size, color, anchor="middle", weight=500):
        px, py = iso(x, y, z)
        self.o.append('<text transform="matrix(%.4f %.4f %.4f %.4f %.1f %.1f)" y="%.1f" text-anchor="%s" font-size="%.1f" '
                      'font-weight="%d" fill="%s">%s</text>' % (C30, 0.5, -C30, 0.5, px, py, 0.35 * size, anchor, size, weight, color, escape(s)))

    def label(self, x, y, s, size=11.5, anchor="start"):
        # flat text with a halo, for part values
        self.see(x, y)
        self.o.append('<text x="%.1f" y="%.1f" font-size="%s" font-weight="500" text-anchor="%s" fill="%s" stroke="%s" '
                      'stroke-width="3.5" paint-order="stroke" stroke-linejoin="round">%s</text>' % (x, y + 0.35 * size, size, anchor, self.th["text"], self.th["bg"], escape(s)))

    def wire(self, a, b, color, lift=16, out=0, w=2.6):
        # a, b: 3D ends; out: how far the wire leaves a socket straight ahead before it rises
        p1 = (a[0], a[1] + out, a[2] + (2 if out else lift))
        p2 = (b[0], b[1] - (6 if out else 0), b[2] + lift)
        q = [iso(*p) for p in (a, p1, p2, b)]
        for p in q[::3]:
            self.see(*p)
        d = "M%.1f %.1f C%.1f %.1f %.1f %.1f %.1f %.1f" % tuple(v for p in q for v in p)
        edge = "#000000" if not self.dark else "#F1EFE8"
        self.o.append('<path d="%s" fill="none" stroke="%s" stroke-opacity="0.45" stroke-width="%.1f" stroke-linecap="round"/>'
                      '<path d="%s" fill="none" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>' % (d, edge, w + 1.4, d, color, w))

    def part(self, a, b, val, kind="r", lab=1):
        # axial part between two holes: leads up, body lying at the top
        z = 7.5
        A, B = (a[0], a[1], z), (b[0], b[1], z)
        mix = lambda t: tuple(A[i] + (B[i] - A[i]) * t for i in range(3))
        q = [iso(*p) for p in (a, A, B, b)]
        self.o.append('<path d="M%.1f %.1f L%.1f %.1f L%.1f %.1f L%.1f %.1f" fill="none" stroke="#9A9A94" stroke-width="1.6" stroke-linejoin="round"/>'
                      % tuple(v for p in q for v in p))
        m, n = iso(*mix(0.2)), iso(*mix(0.8))
        body = "#D9B382" if kind == "r" else "#3E5C9A"
        w = 8 if kind == "r" else 13
        self.o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="#6B4E2A" stroke-width="%.1f" stroke-linecap="round"/>'
                      '<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f" stroke-linecap="round"/>'
                      % (m + n + (w + 1.4,) + m + n + (body, w)))
        if kind == "r":
            for t, c in ((0.32, "#7A3B10"), (0.46, "#1F1E1D"), (0.6, "#B3541E")):
                u, v = iso(*mix(t)), iso(*mix(t + 0.03))
                self.o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="%.1f"/>' % (u + v + (c, w)))
        return iso(*mix(0.5)), val


def board(p, used):
    pcb, edge = ("#1F4E46", "#0D2B26")
    p.box(0, 0, 0, 85, 85, 1.6, pcb, "#173B35", "#12302B", edge)
    p.box(6, 21, 1.6, 6, 16, 4, "#C6403A", "#8E2B26", "#7A2420")                       # DIP switches, left
    p.box(71, -1.5, 1.6, 9, 8, 3.2, "#C9C9C4", "#9A9A94", "#83837D")                  # USB-C
    p.box(37, 45, 1.6, 12, 12, 1.2, "#2B2B2A", "#1A1A19", "#111110")                  # RP2350
    p.top_text(43, 51, 2.8, "RP2350", 8.5, "#E8E6DF")
    p.box(68, 52, 1.6, 13, 18, 6, "#20201F", "#141413", "#0E0E0D")                    # display
    p.top_text(74.5, 61, 7.6, "8.", 34, "#E4574F", weight=600)
    p.box(18, 13, 5.5, 46, 26, 1.4, "#2F3E78", "#222E5C", "#1B254C", "#141B38")       # breakout board
    p.box(33, 18, 6.9, 15, 15, 1.6, "#1C1C1B", "#111110", "#0B0B0A")
    p.top_text(40.5, 25.5, 8.5, "Cleo", 15, "#FFFFFF", weight=600)
    p.top_text(24.5, 35, 6.9, "breakout", 8, "#C9D2F5")
    p.top_text(11, 61, 1.6, "Tiny Tapeout", 9, "#BFE0D8")
    p.top_text(11, 66, 1.6, "demo board", 9, "#BFE0D8")
    for h, bus in (("INPUT", "ui_in"), ("BIDIR", "uio"), ("OUTPUT", "uo_out")):
        x1 = PIN1[h] + P * 0.8
        x0 = PIN1[h] - P * 5.8
        on = h in used
        p.box(x0, 78, 1.6, x1 - x0, 10.5, 8, "#3A3A38" if on else "#6D6C68", "#1F1F1E" if on else "#55544F", "#161615" if on else "#494843", "#0C0C0B")
        p.top_text((x0 + x1) / 2, 81.3, 9.6, h, 10, "#FFFFFF" if on else "#D8D6CF", weight=600)
        p.top_text((x0 + x1) / 2, 85.3, 9.6, bus, 9, "#F0D77A" if on else "#C9C6BC")
        for k in range(1, 13):
            a = pin_xyz(h, k)
            p.poly([(a[0] - 0.75, a[1], a[2] - 0.75), (a[0] + 0.75, a[1], a[2] - 0.75), (a[0] + 0.75, a[1], a[2] + 0.75), (a[0] - 0.75, a[1], a[2] + 0.75)], "#C9A227" if on else "#8D8A7E")


def breadboard(p, x0, n, aux):
    w = n * P + 6
    p.box(x0 - 3 - P / 2, BBY, 0, w, BBD, 5, "#F4F2EA", "#D9D6CA", "#C8C5B8", "#A9A698")
    for y, c in ((RAIL_P - 1.7, RED), (RAIL_N + 1.7, BLK)) + (((AUX_P - 1.7, AUX), (AUX_N + 1.7, BLK)) if aux else ()):
        a, b = iso(x0 - 2, y, 5), iso(x0 + n * P - 1, y, 5)
        p.o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-width="1.6"/>' % (a + b + (c,)))
    ys = [RAIL_P, RAIL_N] + [ROW0 + P * i for i in range(5)] + [AUX_P, AUX_N]
    dots = "".join("M%.1f %.1fh.01" % iso(x0 + P * i, y, 5) for y in ys for i in range(n))
    p.o.append('<path d="%s" stroke="#7D7A6E" stroke-width="2.6" stroke-linecap="round" fill="none"/>' % dots)


def module(p, x0, x1, title, pins):
    # small carrier flat on the back rows; pins: [(x, name)]
    p.box(x0, ROW0 - 1.4, 5, x1 - x0, 1.55 * P + 1.0, 3, "#B4482A", "#8A3219", "#752A14", "#4A1B0C")


def partner(p, x0, x1, y, title, subs, pins):
    d = max(24, 15 + max(dg.tw(name, 9.5, True) for _, name in pins) / K) + 4 * len(subs)
    p.box(x0, y, 0, x1 - x0, d, 7, "#DAD6C8" if not p.dark else "#8F8C80", "#B5B1A1" if not p.dark else "#6E6B60", "#A19D8D" if not p.dark else "#5F5C52", "#6E6B60")
    p.box(x0 + 1, y + 1, 7, x1 - x0 - 2, 5, 2.2, "#2E7D5B", "#1F5A41", "#184835")
    for x, name in pins:
        a = iso(x, y + 3.4, 9.2)
        p.o.append('<circle cx="%.1f" cy="%.1f" r="3" fill="#E8E6DF" stroke="#333" stroke-width="0.7"/>' % a)
        px, py = iso(x, y + 7.6, 7)
        # pin names run away from the terminal, along y
        p.o.append('<text transform="matrix(%.4f %.4f %.4f %.4f %.1f %.1f)" y="3.3" text-anchor="end" font-size="9.5" '
                   'font-weight="600" fill="#1F1E1D">%s</text>' % (C30, -0.5, C30, 0.5, px, py, escape(name)))
    cx = (x0 + x1) / 2
    p.top_text(cx, y + d - 4.5 - 4 * len(subs), 7, title, 11.5, "#1F1E1D", weight=600)
    for i, s in enumerate(subs):
        p.top_text(cx, y + d - 4 * len(subs) + 0.2 + 4 * i, 7, s, 9.5, "#3D3C38", weight=400)
    return d


def uses_v3(r):
    return any(b[2] == "3.3 V" for b in r["mid"] + r["far"]) or any(it[0] == "pu" for l in r["lines"] for it in l[2])


def draw(r, theme):
    p = Pic(theme)
    L = r["lines"]
    heads = {pmod(l[0])[0] for l in L if l[0]}
    pw = "BIDIR" if "BIDIR" in heads else sorted(heads)[0]
    color = {i: SIG[k % len(SIG)] for k, i in enumerate(i for i, l in enumerate(L))}
    sup = [b[2] for b in r["mid"] + r["far"] if b[2] and b[2] != "3.3 V"]
    aux = sup[0] if sup else None
    px = lambda i: pin_xyz(*pmod(L[i][0]))[0] if L[i][0] else 999

    # columns: x index per (line, segment); modules take consecutive pins, everything else is sorted by header position
    col, c, mods, fars = {}, 0, [], []
    split = lambda i: next((k for k, it in enumerate(L[i][2]) if it[0] == "m"), None)
    nseg = lambda items: sum(it[0] == "r" for it in items)
    order = sorted(range(len(r["far"])), key=lambda f: sum(px(i) if px(i) < 999 else 50 for i in range(r["far"][f][3], r["far"][f][4] + 1)) / (r["far"][f][4] - r["far"][f][3] + 1))
    if r["mid"]:
        for title, subs, s, a, b in sorted(r["mid"], key=lambda m: min(px(i) for i in range(m[3], m[4] + 1))):
            c0 = c
            pins = []
            for i in sorted((i for i in range(a, b + 1) if L[i][2][split(i)][1]), key=px):
                col[i, 0] = c
                pins.append((c, L[i][2][split(i)][1]))
                c += 3
            vcc = c if s else None
            c += 2 if s else 0
            gnd = c
            c += 3 + (2 if r["oe"] else 0)
            for i in range(a, b + 1):
                if L[i][2][split(i)][2]:
                    col[i, 1] = c
                    pins.append((c, L[i][2][split(i)][2]))
                    c += 3
            mods.append((title, s, c0, c - 3, vcc, gnd, pins))
            for i in range(a, b + 1):
                for k in range(nseg(L[i][2][split(i) + 1:])):
                    c += 3
                    col[i, 2 + k] = c
                    c += 1
            c += 3
        for i in range(len(L)):
            if split(i) is None:                       # a line that passes the middle block by
                col[i, 0] = c
                c += 5
    else:
        for f in order:
            _, _, _, a, b = r["far"][f]
            rest = [i for i in range(len(L)) if f == order[-1] and L[i][3] is None]
            for i in sorted(list(range(a, b + 1)) + rest, key=px):
                col[i, 0] = c
                for k in range(nseg(L[i][2])):
                    c += 5
                    col[i, k + 1] = c
                c += 4
            c += 2
    n = max(c + 6, 26)
    mean = sum(px(i) for i in range(len(L)) if L[i][0]) / sum(1 for l in L if l[0])
    x0 = mean - (c - 3) * P / 2
    X = lambda k: x0 + P * k
    hole = lambda k, row: (X(k), ROW0 + P * row, 5)
    p_far = AUX_N + 4 + 30

    board(p, heads)
    lo = -4
    breadboard(p, X(lo), n + 4, aux)
    p.right = iso(X(n) + 6, BBY)[0]
    vals = []

    # supply wires first: they stay at the back
    g, v = pin_xyz(pw, 5), pin_xyz(pw, 6)
    if uses_v3(r):
        p.wire(v, (X(lo + 1), RAIL_P, 5), RED, 12, 12)
    p.wire(g, (X(lo + 2), RAIL_N, 5), BLK, 12, 12)
    if aux:
        # GND joins the front rail; the extra supply stands left of the breadboard
        p.wire((X(lo + 1), RAIL_N, 5), (X(lo + 1), AUX_N, 5), BLK, 14)

    for title, s, c0, c1, vcc, gnd, pins in mods:
        module(p, X(c0) - 2, X(c1) + 2, title, pins)
        if s:
            if s == "3.3 V":
                p.wire((X(vcc), RAIL_P, 5), hole(vcc, 2), RED, 7)
            else:
                p.wire(hole(vcc, 2), (X(vcc), AUX_P, 5), AUX, 9)
        for k in (gnd, gnd + 2) if r["oe"] else (gnd,):
            p.wire((X(k), RAIL_N, 5), hole(k, 2), BLK, 6)

    # signals from the Pmod headers
    for i, (pin, sig, items, end) in enumerate(L):
        if pin:
            p.wire(pin_xyz(*pmod(pin)), hole(col[i, 0], 2), color[i], 17, 14)

    # parts
    for i, (pin, sig, items, end) in enumerate(L):
        seg = 0
        for it in items:
            if it[0] == "m":
                seg = 1
                continue
            if (i, seg) not in col:
                continue
            at = col[i, seg]
            if it[0] == "pu":
                vals.append(p.part(hole(at, 3), (X(at) + P, RAIL_P, 5), it[1]))
            elif it[0] == "pd":
                vals.append(p.part(hole(at, 3), (X(at) + P, RAIL_N, 5), it[1]))
            elif it[0] == "pu5":
                vals.append(p.part(hole(at, 3), (X(at) + P, AUX_P, 5), it[1]))
            elif it[0] == "cg":
                vals.append(p.part(hole(at, 3), (X(at) + P, RAIL_N, 5), it[1], "c"))
            elif it[0] == "r":
                seg += 1
                vals.append(p.part(hole(at, 4), hole(col[i, seg], 4), it[1]))
            elif it[0] == "x":
                j = i + 1
                seg2 = max(s for (l, s) in col if l == j)
                vals.append(p.part(hole(at, 3), hole(col[j, seg2 if seg else 0], 3), it[1]))
    if r["cap"]:
        vals.append(p.part((X(n - 2), AUX_P, 5), (X(n - 2) + 0.01, AUX_N + 0.8, 5), r["cap"], "c"))

    # partners in front of the breadboard
    end_col = lambda i: max(s for (l, s) in col if l == i)
    ymax = p_far
    if r["far"]:
        prev = -1e9
        for f in order:
            title, subs, s, a, b = r["far"][f]
            idx = sorted((i for i in range(a, b + 1) if L[i][3]), key=lambda i: col[i, end_col(i)])
            xs = [X(col[i, end_col(i)]) for i in idx]
            extra = ([s] if s else []) + ([] if f in r["nognd"] else ["GND"])
            step = 6.5
            t = []
            for x in xs:
                t.append(max(x, (t[-1] + step) if t else prev + 9))
            ex = []
            for e in extra:
                ex.append(max(t[-1], ex[-1] if ex else -1e9) + step)
            wide = max(dg.tw(title, 11.5, True), max([dg.tw(z, 9.5) for z in subs] or [0])) / K + 6
            a0, a1 = t[0] - 4, max((ex or t)[-1] + 4, t[0] - 4 + wide)
            d = partner(p, a0, a1, p_far, title, subs, list(zip(t, [L[i][3] for i in idx])) + list(zip(ex, extra)))
            ymax = max(ymax, p_far + d)
            term = lambda x: (x, p_far + 3.4, 9.2)
            for e, x in list(zip(extra, ex)):
                src = min(max(round((x - x0) / P), lo + 3), n - 3)
                if e == "GND":
                    p.wire((X(src), AUX_N if aux else RAIL_N, 5), term(x), BLK, 14)
                elif e == "3.3 V":
                    p.wire((X(src), RAIL_P, 5), term(x), RED, 16)
                else:
                    p.wire((X(src), AUX_P, 5), term(x), AUX, 14)
            for i, x in zip(idx, t):
                k = end_col(i)
                p.wire(hole(col[i, k], 4), term(x), color[i], 13)
            prev = a1
    if aux:
        ax = X(lo) - 34
        p.box(ax, AUX_P - 10, 0, 20, 20, 12, "#F2D7B8", "#D9A766", "#C28F4F", "#8A5A1E")
        p.top_text(ax + 10, AUX_P - 2, 12, aux, 12, "#5A3300", weight=600)
        p.top_text(ax + 10, AUX_P + 4, 12, "supply", 10, "#5A3300", weight=400)
        p.wire((ax + 18, AUX_P - 4, 12), (X(lo), AUX_P, 5), AUX, 10)
        p.wire((ax + 18, AUX_P + 4, 12), (X(lo), AUX_N, 5), BLK, 10)
    for (x, y), v in vals:
        p.label(x + 9, y - 11, v)
    for title, s, c0, c1, vcc, gnd, pins in mods:
        a, b = iso(X(c1) + 1.5, ROW0 - 1, 8), iso(X(c1) + 15, BBY - 5, 8)
        p.o.append('<path d="M%.1f %.1fL%.1f %.1fh8" fill="none" stroke="#B4482A" stroke-width="1.3"/><circle cx="%.1f" cy="%.1f" r="2.4" fill="#B4482A"/>' % (a + b + a))
        p.label(b[0] + 12, b[1], title, 12)
    return finish(p, r, color, aux, pw)


def ethernet(r, theme):
    # the Pmod plugs straight into the BIDIR header
    p = Pic(theme)
    board(p, {"BIDIR"})
    x0, x1 = PIN1["BIDIR"] - 5.8 * P - 2, PIN1["BIDIR"] + 0.8 * P + 2
    p.box(x0 + 2, 88.5, 3.2, x1 - x0 - 4, 5, 5.4, "#2B2B2A", "#1F1F1E", "#161615")
    p.box(x0, 93.5, 5, x1 - x0, 50, 1.6, "#B4482A", "#8A3219", "#752A14", "#4A1B0C")
    for t, y, w, d in (("line driver", 97, 12, 8), ("comparator", 109, 12, 8)):
        p.box(x0 + 3, y, 6.6, w, d, 1.8, "#1C1C1B", "#111110", "#0B0B0A")
        p.top_text(x0 + 3 + w / 2, y + d / 2, 8.4, t, 7, "#FFFFFF")
    p.box(x0 + 2, 122, 6.6, 16, 22, 13, "#C9C9C4", "#9A9A94", "#83837D", "#6A6A64")
    p.top_text(x0 + 10, 133, 19.6, "RJ45", 11, "#1F1E1D", weight=600)
    p.poly([(x0 + 5, 144, 8.5), (x0 + 15, 144, 8.5), (x0 + 15, 144, 16), (x0 + 5, 144, 16)], "#222222")
    p.wire((x0 + 10, 144, 12), (x0 + 30, 190, 0), "#5B6BC0", 0, 14, 7)
    p.label(iso(x0 + 30, 190, 0)[0] + 12, iso(x0 + 30, 190, 0)[1], "network cable to a PC or switch")
    a = iso(x1 + 6, 142, 6)
    p.label(a[0] + 10, a[1], "10BASE-T Pmod: designed, not built")
    return finish(p, r, {i: SIG[i] for i in range(3)}, None, "BIDIR", True)


def finish(p, r, color, aux, pw, plug=False):
    # connection list right of the drawing's lower half, frame, caption
    th = p.th
    x0, y0, x1, y1 = p.b
    L = r["lines"]

    def words(i, its):
        o = []
        for k, v in ((it[0], it[1]) for it in its if it[0] in ("pu", "pu5", "pd", "cg", "r", "x")):
            v = v if v[0].isdigit() or v[0] == "R" else (v if k == "r" else "a " + v)
            nxt = L[i + 1][3] or L[i + 1][0] if k == "x" else ""
            o.append({"pu": v + " to 3.3 V", "pu5": v + " to 5 V", "cg": v + " to GND", "pd": v + " to GND", "r": v + " in series", "x": v + " to " + nxt}[k])
        return "".join(", " + t for t in o)

    rows, bus = [], []
    for i, (pin, sig, its, end) in enumerate(L):
        k = next((k for k, it in enumerate(its) if it[0] == "m"), None)
        block = next((b[0] for b in r["mid"] if b[3] <= i <= b[4]), "")
        if k is None:
            t = (end or "") + words(i, its)
            t = t[2:] if t.startswith(", ") else t
            up = next((it[1] for it in L[i - 1][2] if it[0] == "x"), None) if i and not t else None
            t = "%s to %s" % (up, L[i - 1][3]) if up else t
        else:
            a, b = its[k][1:3]
            j = next((j for j in (i, i - 1) if j >= 0 and any(it[0] == "x" for it in L[j][2])), None)
            if j is not None:                            # a part across two wires behind the block: one row for the pair
                if j == i:
                    pair = [next(it for it in L[n][2] if it[0] == "m")[2] for n in (i, i + 1)]
                    v = next(it[1] for it in its if it[0] == "x")
                    bus = [((color[i], color[i + 1]), "Bus", "", "", "%s to %s, %s to %s; %s from %s to %s" % (pair[0], end, pair[1], L[i + 1][3], v, *pair))]
                b, its = None, its[:k + 1]
            t = "; ".join(x for x in ("%s of the %s%s" % (a, block, words(i, its[:k])) if a else "",
                                      "%s%s to %s%s" % (b, "" if a else " of the " + block, end, words(i, its[k + 1:])) if b and end else "") if x)
        h = "%s pin %d" % pmod(pin) if pin else ""
        rows.append((color[i], h, pin or "", sig, t))
    rows += bus
    if plug or uses_v3(r):
        rows.append((RED, "%s pin 6" % pw, "3.3 V", "", "Pmod plug" if plug else "red rail"))
    rows += [(BLK, "%s pin 5" % pw, "GND", "", "Pmod plug" if plug else "black rail, every ground")]
    if r["oe"]:
        rows.append((BLK, "", "GND", "", "%s of the %s to GND" % (r["oe"], r["mid"][0][0])))
    if aux:
        rows.append((AUX, "", aux, "", "from its own supply, front rail"))
    w = [22, 104, 74, 62]
    tw = max(dg.tw(t[4], 12) for t in rows)
    W0 = sum(w) + tw + 14
    # under the board on the right the drawing leaves a free corner; start the list there
    lx = max(iso(85, 85)[0] - 40, iso(60, 100)[0] + 30, getattr(p, "right", 0) + 14)
    ly = max(y1 - 24 * len(rows) - 6, iso(100, 118)[1])
    for k, (c, a, b, s, t) in enumerate(rows):
        y = ly + 24 * k
        c1, c2 = c if isinstance(c, tuple) else (c, c)
        for x1_, x2_, cc, ww, op in ((lx, lx + 13, th["text"], 5.4, 0.5), (lx, lx + 13, c1, 4, 1), (lx + 7, lx + 13, c2, 4, 1)):
            p.o.append('<line x1="%.1f" y1="%.1f" x2="%.1f" y2="%.1f" stroke="%s" stroke-opacity="%s" stroke-width="%s" stroke-linecap="round"/>' % (x1_, y, x2_, y, cc, op, ww))
        cx = lx + w[0]
        for v, dx, bold in ((a, w[1], 0), (b, w[2], 1), (s, w[3], 0), (t, 0, 0)):
            p.o.append('<text x="%.1f" y="%.1f" font-size="12" font-weight="%d" fill="%s">%s</text>'
                       % (cx, y + 4.2, 600 if bold else 400, th["text" if bold else "sub"], escape(v)))
            cx += dx
    x1, y1 = max(x1, lx + W0), max(y1, ly + 24 * len(rows))
    cap = ["Wiring guide; not built. The RP2350 on the board loads the program over the host link: ui_in[3], uo_out[4] and uo_out[5] stay free. DIP switches: all off."]
    if r["note"]:
        cap.insert(0, r["note"] + ".")
    W, H = max(x1 - x0, max(dg.tw(c, 12) for c in cap)) + 48, y1 - y0 + 40 + 20 * len(cap)
    ttl = r["proto"].replace("`", "")
    t = "".join('<text x="%.1f" y="%.1f" font-size="12" fill="%s">%s</text>' % (x0, y1 + 24 + 20 * i, th["sub"], escape(c)) for i, c in enumerate(cap))
    return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="%.1f %.1f %.1f %.1f" role="img" '
            'font-family="Inter, \'Segoe UI\', Helvetica, Arial, sans-serif"><title>%s</title><rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s" rx="12"/>%s%s</svg>'
            % (W, H, x0 - 24, y0 - 20, W, H, "Wiring guide: " + escape(ttl), x0 - 24, y0 - 20, W, H, th["bg"], "".join(p.o), t))


def build(out):
    os.makedirs(os.path.join(out, "07_wiring"), exist_ok=True)
    for r in USES + ROWS:
        for th in ("light", "dark"):
            with open(os.path.join(out, "07_wiring", "%s_wiring.%s.svg" % (r["key"], th)), "w") as f:
                f.write((ethernet if r["key"] == "eth" else draw)(r, th))
    return USES + ROWS


if __name__ == "__main__":
    print(len(build(sys.argv[1])), "wiring guides")
