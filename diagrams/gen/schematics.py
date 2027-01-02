# External circuit of every row of parts.py, drawn with schemdraw in the colours of dg.py (light and dark SVG).
import os
import re
import sys

import schemdraw
import schemdraw.elements as elm
import schemdraw.logic as logic

import dg
from parts import ROWS

schemdraw.use("svg")
FONT = "Inter, 'Segoe UI', Helvetica, Arial, sans-serif"
CW, MW, FW, SLOT = 3.9, 4.0, 3.9, 2.1      # widths of Cleo, middle block and partner, room per part on a line
FOOT = "Schematic only, not built. All pads are 3.3 V."


class S:
    def __init__(self, theme):
        self.t = dg.THEMES[theme]
        self.d = schemdraw.Drawing(show=False)
        self.d.config(color=self.t["text"], lw=1.5, fontsize=11, font=FONT, inches_per_unit=0.5, unit=1.5)
        self.lo = self.hi = 0

    def box(self, x, top, bot, w, title, subs, role, supply=None, gnd=True, hdr=True):
        fill, stroke, tc, sc = self.t["roles"][role]
        self.d += elm.Rect(corner1=(0, 0), corner2=(w, top - bot), fill=fill, lw=1.4).theta(0).at((x, bot)).color(stroke).zorder(0)
        self.text(x + w / 2, top - 0.42, title, 12, tc)
        for i, s in enumerate(subs):
            self.text(x + w / 2, top - 0.9 - 0.42 * i, s, 10, sc)
        if supply:
            self.d += elm.Line().at((x + 0.6, top)).up().length(0.25)
            self.d += elm.Vdd().theta(0).at((x + 0.6, top + 0.25)).label(supply, fontsize=10)
        if gnd:
            self.d += elm.Line().at((x + 0.6, bot)).down().length(0.2)
            self.d += elm.Ground().theta(0).at((x + 0.6, bot - 0.2))
        self.hi, self.lo = max(self.hi, top + 0.9), min(self.lo, bot - 0.8)

    def text(self, x, y, s, size=11, color=None, ha="center"):
        self.d += elm.Label().theta(0).at((x, y - 0.15)).label(s, loc="center", fontsize=size, color=color or self.t["text"], halign=ha, valign="center")

    def wire(self, x1, y1, x2, y2=None):
        y2 = y1 if y2 is None else y2
        if (x1, y1) != (x2, y2):
            self.d += elm.Line().at((x1, y1)).to((x2, y2))

    def res(self, x1, y1, x2, y2, val, side="top", kind=elm.Resistor):
        e = kind().at((x1, y1)).to((x2, y2))
        self.d += e
        if x1 == x2:
            self.text(x1 + 0.45, (y1 + y2) / 2, val, 10, ha="left")
        else:
            self.text((x1 + x2) / 2, y1 + 0.42, val, 10)

    def dot(self, x, y):
        self.d += elm.Dot(radius=0.06).at((x, y))

    def pull(self, x, y, val, up, rail="3.3 V"):
        s = 1 if up else -1
        self.dot(x, y)
        self.res(x, y, x, y + 1.25 * s, val)
        if up:
            self.d += elm.Vdd().theta(0).at((x, y + 1.25)).label(rail, fontsize=10)
        else:
            self.d += elm.Ground().theta(0).at((x, y - 1.25))

    def svg(self, w, note):
        # one frame for every drawing: own viewBox in units of 36 px, background and footer
        raw = self.d.get_imagedata("svg").decode()
        vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
        body = raw[raw.index(">", raw.index("<svg")) + 1:raw.rindex("</svg>")]
        W, y0 = vb[2] + 48, vb[1] - 20
        foot = [note, FOOT] if note else [FOOT]
        W = max(W, max(dg.tw(f, 12) for f in foot) + 48)
        H = vb[3] + 40 + 20 * len(foot)
        t = "".join('<text x="%.0f" y="%.0f" font-size="12" fill="%s">%s</text>' % (vb[0] + vb[2] / 2 - W / 2 + 24, vb[1] + vb[3] + 22 + 20 * i, self.t["sub"], f)
                    for i, f in enumerate(foot))
        x0 = vb[0] + vb[2] / 2 - W / 2
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%.0f" height="%.0f" viewBox="%.1f %.1f %.1f %.1f" role="img" font-family="%s">'
                '<title>%s</title><rect x="%.1f" y="%.1f" width="100%%" height="100%%" fill="%s" rx="12"/>%s%s</svg>'
                % (W, H, x0, y0, W, H, FONT.replace('"', "'"), self.title, x0, y0, self.t["bg"], body, t))


def symbol(d, x, y, kind, label, w=54):
    # one schemdraw part, w px wide and centred on a horizontal wire of a numbered drawing (dg.D); it covers the wire below it
    def f(th):
        s = schemdraw.Drawing(show=False)
        s.config(color=th["text"], lw=1.6, inches_per_unit=0.5, unit=1.5)
        s += kind().right()
        raw = s.get_imagedata("svg").decode()
        vb = [float(v) for v in re.search(r'viewBox="([^"]+)"', raw).group(1).split()]
        h = w * vb[3] / vb[2]
        body = raw[raw.index(">", raw.index("<svg")) + 1:raw.rindex("</svg>")]
        return ('<rect x="%.1f" y="%.1f" width="%.1f" height="%.1f" fill="%s"/><svg x="%.1f" y="%.1f" width="%.1f" height="%.1f" viewBox="%s">%s</svg>'
                % (x - w / 2 + 2, y - 4, w - 4, 8, th["bg"], x - w / 2, y - h / 2, w, h, " ".join("%.2f" % v for v in vb), body))
    d.add(f, 3)
    d.text(x, y + 22, label, 12, anchor="middle", color="text")


def layout(r):
    # y of each line: room for pull-ups above, pull-downs below, block headers and supplies
    ys, y = [], 0
    blocks = r["mid"] + r["far"]
    for i, (_, _, items, _) in enumerate(r["lines"]):
        kinds = {k[0] for k in items}
        gap = 0.95
        if i:
            prev = {k[0] for k in r["lines"][i - 1][2]}
            gap = max(gap, 2.4 if "pu" in kinds else 0, 2.35 if "pd" in prev else 2.75 if "cg" in prev else 0, 1.75 if "x" in prev else 0)
            for title, subs, sup, a, b in blocks:
                if a == i:
                    gap = max(gap, 1.35 + 0.42 * len(subs) + 0.6 + 1.9)
        y -= gap if i else 0
        ys.append(y)
    return ys


def draw(r, theme):
    s = S(theme)
    s.title = r["proto"].replace("`", "")
    L, ys = r["lines"], layout(r)
    left, right = [], []
    for pin, sig, items, end in L:
        k = next((i for i, it in enumerate(items) if it[0] == "m"), None)
        left.append(items if k is None else items[:k])
        right.append([] if k is None else items[k + 1:])
    n1 = max(max(len(a) for a in left), 0)
    x_mid = CW + 0.9 + SLOT * n1 + 0.5
    has_mid = bool(r["mid"])
    n2 = max(len(a) for a in right)
    x_far = x_mid + MW + 0.9 + SLOT * n2 + 0.5 if has_mid else x_mid
    if has_mid and not r["far"]:
        x_far = x_mid + MW

    def items_on(row_items, x, y, i, x_end):
        cx = x
        for it in row_items:
            a = cx + 0.45 + 0.35
            if it[0] in ("pu", "pd"):
                s.wire(cx, y, a)
                s.pull(a, y, it[1], it[0] == "pu")
                cx = a
                nxt = cx + SLOT - 0.8
                s.wire(cx, y, nxt)
                cx = nxt
            elif it[0] == "cg":
                s.wire(cx, y, a)
                s.dot(a, y)
                s.res(a, y, a, y - 1.25, it[1], kind=elm.Capacitor)
                s.d += elm.Ground().theta(0).at((a, y - 1.25))
                s.wire(a, y, cx + SLOT)
                cx += SLOT
            elif it[0] == "r":
                s.wire(cx, y, cx + 0.3)
                s.res(cx + 0.3, y, cx + 1.8, y, it[1])
                cx += SLOT
                s.wire(cx - 0.3, y, cx)
            elif it[0] == "x":
                a = cx + 0.5
                s.wire(cx, y, a)
                s.dot(a, y)
                s.dot(a, ys[i + 1]) if L[i + 1][3] or right[i] else None
                s.res(a, y, a, ys[i + 1], it[1])
                cx += SLOT
                s.wire(a, y, cx)
        s.wire(cx, y, x_end)
        return cx

    bot = min(ys) - 0.7
    s.box(0, 2.0, bot, CW, "Cleo", ["Tiny Tapeout board"], "cleo", "3.3 V")
    for title, subs, sup, a, b in r["mid"]:
        s.box(x_mid, ys[a] + 0.95 + 0.42 * len(subs) + 0.25, ys[b] - 0.6, MW, title, subs, "ext", sup)
    for k, (title, subs, sup, a, b) in enumerate(r["far"]):
        s.box(x_far, ys[a] + 0.95 + 0.42 * len(subs) + 0.25, ys[b] - 0.6, FW, title, subs, "dev", sup, k not in r["nognd"])
    if r["oe"]:
        b = ys[r["mid"][0][4]] - 0.6
        s.text(x_mid + 2.0, b + 0.25, r["oe"], 10.5, s.t["roles"]["ext"][3])
        s.wire(x_mid + 2.0, b, x_mid + 2.0, b - 0.2)
        s.d += elm.Ground().theta(0).at((x_mid + 2.0, b - 0.2))
    cl, fg = s.t["roles"]["cleo"][3], s.t["roles"]["dev"][2]
    for i, (pin, sig, items, end) in enumerate(L):
        y = ys[i]
        m = next((it for it in items if it[0] == "m"), None)
        if pin:
            s.text(CW - 0.15, y, pin + "  " + sig, 10.5, cl, "right")
            if m:
                items_on(left[i], CW, y, i, x_mid)
            elif end:
                items_on(left[i], CW, y, i, x_far)
            else:                                   # ends at the cross part of the line above
                s.wire(CW, y, CW + 0.5)
        if m:
            if m[1]:
                s.text(x_mid + 0.15, y, m[1], 10.5, s.t["roles"]["ext"][3], "left")
            if m[2]:
                s.text(x_mid + MW - 0.15, y, m[2], 10.5, s.t["roles"]["ext"][3], "right")
                if end:
                    items_on(right[i], x_mid + MW, y, i, x_far)
        if end:
            s.text(x_far + 0.15, y, end, 10.5, fg, "left")
    if r["cap"]:
        x = x_far + FW + 0.9
        s.d += elm.Vdd().theta(0).at((x, 0.7)).label("5 V", fontsize=10)
        s.res(x, 0.7, x, -0.8, r["cap"], kind=elm.Capacitor)
        s.d += elm.Ground().theta(0).at((x, -0.8))
    return s.svg(0, r["note"])


def infrared(r, theme):
    # discrete transistor driver: base and LED resistor values are not stated anywhere, so they are only named
    s = S(theme)
    s.title = r["proto"]
    cl = s.t["roles"]["cleo"][3]
    s.box(0, 2.0, -4.6, CW, "Cleo", ["Tiny Tapeout board"], "cleo", "3.3 V")
    s.text(CW - 0.15, 0, "uo_out[6]  TX", 10.5, cl, "right")
    s.text(CW - 0.15, -3.9, "ui_in[6]  RX", 10.5, cl, "right")
    s.wire(CW, 0, CW + 0.6)
    s.res(CW + 0.6, 0, CW + 2.4, 0, "R base")
    q = elm.BjtNpn(circle=True).theta(0).at((CW + 2.6, 0)).anchor("base")
    s.wire(CW + 2.4, 0, CW + 2.6)
    s.d += q
    x, yc = q.collector.x, q.collector.y
    s.d += elm.Ground().theta(0).at(q.emitter)
    s.res(x, yc, x, yc + 1.4, "R LED")
    led = elm.LED().at((x, yc + 2.9)).to((x, yc + 1.4))
    s.d += led
    s.text(x + 0.85, yc + 2.15, "IR LED", 10, ha="left")
    s.d += elm.Vdd().theta(0).at((x, yc + 2.9)).label("3.3 V", fontsize=10)
    s.text(x + 0.75, 0, "NPN", 10, ha="left")
    xf = x + 3.6
    s.box(xf, -2.3, -4.6, FW, "IR receiver", ["36 to 40 kHz"], "dev", "3.3 V")
    s.text(xf + 0.15, -3.9, "OUT", 10.5, s.t["roles"]["dev"][2], "left")
    s.wire(CW, -3.9, xf)
    return s.svg(0, "uo_out[6] = 1 lights the LED; the pad cannot drive it directly")


def ps2(r, theme):
    # one MOSFET per line, the gate at 3.3 V: source on the pad side, drain on the 5 V side
    s = S(theme)
    s.title = r["proto"]
    cl, dev = s.t["roles"]["cleo"][3], s.t["roles"]["dev"][2]
    ys, xf = (0, -4.0), 14.2
    s.box(0, 2.0, -4.9, CW, "Cleo", ["Tiny Tapeout board"], "cleo", "3.3 V")
    s.box(xf, 2.0, -4.9, FW, "Keyboard or mouse", ["PS/2 socket"], "dev", "5 V")
    for (pin, sig, _, end), y, n in zip(r["lines"], ys, "12"):
        s.text(CW - 0.15, y, pin + "  " + sig, 10.5, cl, "right")
        s.text(xf + 0.15, y, end, 10.5, dev, "left")
        q = elm.NFet().theta(90).flip().at((8.2, y)).anchor("source")   # the channel lies on the wire, the gate points up
        s.d += q
        a, b = q.source.x, q.drain.x
        s.wire(CW, y, a)
        s.wire(b, y, xf)
        s.pull(6.0, y, "10 kΩ", True)
        s.pull(12.0, y, "10 kΩ", True, "5 V")
        s.wire(q.gate.x, q.gate.y, q.gate.x, y + 1.6)
        s.d += elm.Vdd().theta(0).at((q.gate.x, y + 1.6)).label("3.3 V", fontsize=10)
        s.text((a + b) / 2, y - 0.5, "Q%s BSS138" % n, 10)
        s.text(a - 0.12, y - 0.3, "S", 9, s.t["sub"])
        s.text(b + 0.12, y - 0.3, "D", 9, s.t["sub"])
    return s.svg(0, r["note"])


def ethernet(r, theme):
    # docs/18_wiring.md sections 8.1 and 2: same nets and values
    s = S(theme)
    s.title = "10BASE-T Pmod: line driver, magnetics and comparator"
    cl, ex = s.t["roles"]["cleo"][3], s.t["roles"]["ext"][3]
    s.box(0, 2.0, -12.2, CW, "Cleo", ["Tiny Tapeout board"], "cleo", "3.3 V")
    XB, XJ = 8.4, 19.2
    s.box(XB, 1.35, -4.6, 3.4, "U1 line driver", ["SN74LVC125A"], "ext", "3.3 V")
    s.box(XJ, 2.0, -12.2, 4.2, "J1 RJ45", ["with magnetics, 1CT:1CT"], "dev", None, False)
    for k, (y, pin, sig, td, rj) in enumerate([(-0.6, "uio[0]", "TXP", "TD +", "1"), (-3.6, "uio[1]", "TXN", "TD −", "2")]):
        s.text(CW - 0.15, y, pin + "  " + sig, 10.5, cl, "right")
        s.pull(CW + 0.8, y, "1 kΩ", False)
        b = logic.Schmitt().right().scale(0.8).at((CW + 2.0, y)).anchor("in1")
        s.d += b
        s.wire(CW, y, CW + 2.0)
        s.wire(b.out.x, y, XB)
        s.text((CW + 2.0 + b.out.x) / 2, y + 0.75, "U%d 1G17" % (4 + k), 10)
        s.text(XB + 0.15, y, "1A, 2A" if k == 0 else "3A, 4A", 10.5, ex, "left")
        s.text(XB + 3.25, y + 0.6, "1Y" if k == 0 else "3Y", 10.5, ex, "right")
        s.text(XB + 3.25, y - 0.6, "2Y" if k == 0 else "4Y", 10.5, ex, "right")
        x = XB + 3.4
        for dy in (0.6, -0.6):
            s.wire(x, y + dy, x + 0.4)
            s.res(x + 0.4, y + dy, x + 2.2, y + dy, "15 Ω")
            s.wire(x + 2.2, y + dy, x + 2.6)
        s.wire(x + 2.6, y + 0.6, x + 2.6, y - 0.6)
        s.dot(x + 2.6, y)
        s.res(x + 2.6, y, x + 4.2, y, "1 µF", kind=elm.Capacitor)
        s.wire(x + 4.2, y, XJ)
        s.text(XJ + 0.15, y, td, 10.5, s.t["roles"]["dev"][2], "left")
        s.text(XJ + 4.05, y, "RJ45 " + rj, 10.5, s.t["roles"]["dev"][2], "right")
    # receive, from the jack on the right to uio[2]
    yp, yn, ym = -7.2, -10.4, -8.8
    dev = s.t["roles"]["dev"][2]
    for y, a, b in ((yp, "RD +", "3"), (yn, "RD −", "6")):
        s.text(XJ + 0.15, y, a, 10.5, dev, "left")
        s.text(XJ + 4.05, y, "RJ45 " + b, 10.5, dev, "right")
    s.text(XJ + 0.15, ym, "RX CT", 10.5, dev, "left")
    xt = XJ - 1.6
    s.wire(XJ, yp, xt)
    s.wire(XJ, yn, xt)
    s.dot(xt, yp)
    s.dot(xt, yn)
    s.res(xt, yp, xt, ym, "49.9 Ω")
    s.res(xt, ym, xt, yn, "49.9 Ω")
    s.dot(xt, ym)
    s.wire(XJ, ym, xt - 1.5)
    s.text(xt - 1.6, ym, "1.65 V bias", 10, ha="right")
    op = elm.Opamp(leads=False).left().at((XB + 2.6, (yp + yn) / 2)).anchor("center").scale(1.25)
    s.d += op
    in1, in2 = op.in1, op.in2                       # in1 = minus, in2 = plus
    hi, lo = (in2, in1) if in2.y > in1.y else (in1, in2)
    xs = XB + 5.0
    s.res(xt - 0.6, yp, xs, yp, "1 kΩ")
    s.res(xt - 0.6, yn, xs, yn, "1 kΩ")
    s.wire(xt, yp, xt - 0.6)
    s.wire(xt, yn, xt - 0.6)
    s.wire(xs, yp, xs - 0.6)
    s.wire(xs - 0.6, yp, xs - 0.6, hi.y)
    s.wire(xs - 0.6, hi.y, hi.x)
    s.wire(xs, yn, xs - 0.6)
    s.wire(xs - 0.6, yn, xs - 0.6, lo.y)
    s.wire(xs - 0.6, lo.y, lo.x)
    o = op.out
    s.wire(o.x, o.y, o.x - 0.6)
    s.dot(o.x - 0.6, o.y)
    s.wire(o.x - 0.6, o.y, o.x - 0.6, yp + 0.0)
    s.res(o.x - 0.6, yp, xs - 0.6, yp, "13 kΩ")
    s.dot(xs - 0.6, yp)
    s.res(o.x - 0.6, o.y, o.x - 2.4, o.y, "33 Ω")
    s.wire(o.x - 2.4, o.y, CW)
    s.text(CW - 0.15, o.y, "uio[2]  RXD", 10.5, cl, "right")
    s.text(XB + 1.2, o.y - 1.1, "U2 TLV3501", 10.5, ex)
    # window offset on the minus input
    s.dot(xs - 0.6, yn)
    s.wire(xs - 0.6, yn, xs - 0.6, yn - 0.6)
    s.res(xs - 0.6, yn - 0.6, xs - 0.6, yn - 2.0, "41.2 kΩ")
    s.d += elm.Ground().theta(0).at((xs - 0.6, yn - 2.0))
    s.wire(xs - 0.6, yn - 0.6, xs - 1.0)
    s.dot(xs - 0.6, yn - 0.6)
    s.res(xs - 1.0, yn - 0.6, xs - 3.0, yn - 0.6, "5.11 kΩ")
    s.wire(xs - 3.0, yn - 0.6, xs - 3.4)
    s.d += elm.Vdd().theta(0).at((xs - 3.4, yn - 0.6)).label("3.3 V", fontsize=10)
    return s.svg(0, "U4 and U5 are SN74LVC1G17 Schmitt buffers. Not drawn: U3 (ESD), the 1.65 V divider (2 x 1 kΩ, 1 µF), decoupling and the TX centre-tap capacitor (100 nF). Idle: the program releases uio[0] and uio[1], both pulled low.")


SPECIAL = {"ir": infrared, "ps2": ps2, "eth": ethernet}


def build(out):
    os.makedirs(os.path.join(out, "06_schematics"), exist_ok=True)
    for r in ROWS:
        for th in ("light", "dark"):
            with open(os.path.join(out, "06_schematics", "%s_schematic.%s.svg" % (r["key"], th)), "w") as f:
                f.write(SPECIAL.get(r["key"], draw)(r, th))
    return ROWS


if __name__ == "__main__":
    print(len(build(sys.argv[1])), "schematics")
