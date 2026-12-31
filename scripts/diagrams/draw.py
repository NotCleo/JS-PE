# Small SVG drawing layer with geometry checks: text on text, text out of its box, arrows through boxes or text.
import colorsys
import html
import os
import subprocess
import sys
from functools import lru_cache

from PIL import ImageFont

FONT = {"s": "Inter, 'Segoe UI', Helvetica, Arial, sans-serif", "m": "'DejaVu Sans Mono', Menlo, Consolas, monospace"}


@lru_cache(None)
def face(f, bold):
    name = {"s": "Inter", "m": "DejaVu Sans Mono"}[f] + (":bold" if bold else ":regular")
    path = subprocess.check_output(["fc-match", "-f", "%{file}", name], text=True)
    font = ImageFont.truetype(path, 100)
    if bold:
        try:
            font.set_variation_by_axes([14, 700])
        except (OSError, ValueError):
            pass
    return font


@lru_cache(None)
def width(s, size, f="s", bold=False):
    return face(f, bold).getlength(s) * size / 100


def wrap(s, size, w, f="s", bold=False):
    out, cur = [], ""
    for word in s.split(" "):
        t = (cur + " " + word).strip()
        if cur and width(t, size, f, bold) > w:
            out.append(cur)
            cur = word
        else:
            cur = t
    return out + [cur]


def hsl(h, s, l):
    r, g, b = colorsys.hls_to_rgb(h / 360, l / 100, s / 100)
    return "#%02x%02x%02x" % (round(r * 255), round(g * 255), round(b * 255))


THEMES = {
    "light": dict(bg="#ffffff", board="#f1f6f2", boardline="#b9cdbf", ink="#14181d", dim="#4b5560", panel="#f7f8fa",
                  line="#c9ced6", ctl="#1d5fd1", dat="#0b7f43", scl="#c25700", sda="#9222b8", ifetch="#5d6875",
                  irq="#cf1f2e", badge="#ffffff", v33="#c2281d", gnd="#2b3036"),
    "dark": dict(bg="#0e1116", board="#121b17", boardline="#33493d", ink="#eef1f5", dim="#aab4c0", panel="#171b22",
                 line="#3a424d", ctl="#74a8ff", dat="#4fd38a", scl="#ff9f47", sda="#dc8bff", ifetch="#a3afbd",
                 irq="#ff7a80", badge="#0e1116", v33="#ff8d80", gnd="#c3cad3"),
}


class Fig:
    def __init__(self, w, h, theme):
        self.w, self.h, self.theme, self.c = w, h, theme, THEMES[theme]
        self.back, self.mid, self.top = [], [], []
        self.texts, self.solid, self.segs, self.err = [], [], [], []
        self.back.append('<rect width="%d" height="%d" fill="%s"/>' % (w, h, self.c["bg"]))

    def col(self, c):
        return self.c.get(c, c)

    def hue(self, h, strong=False, sat=1.0):
        if self.theme == "light":
            return hsl(h, 70 * sat, 88 if strong else 94), hsl(h, 62 * sat, 38)
        return hsl(h, 38 * sat, 23 if strong else 16), hsl(h, 58 * sat, 62)

    def rect(self, x, y, w, h, fill="none", stroke="none", sw=1.0, r=0, dash=None, layer=None):
        (self.back if layer is None else layer).append(
            '<rect x="%g" y="%g" width="%g" height="%g" rx="%g" fill="%s" stroke="%s" stroke-width="%g"%s/>'
            % (x, y, w, h, r, self.col(fill), self.col(stroke), sw, ' stroke-dasharray="%s"' % dash if dash else ""))

    def box(self, x, y, w, h, hue, num=None, title=None, solid=True, sat=1.0, size=17, strong=False, sub=None, r=9, tw=None):
        fill, stroke = self.hue(hue, strong, sat)
        self.rect(x, y, w, h, fill, stroke, 2 if solid else 2.6, r)
        if solid:
            self.solid.append((x, y, w, h, title or num))
        tx = x + 12
        if num:
            bw = width(num, 14, "s", True) + 14
            self.rect(x + 8, y + 8, bw, 22, stroke, "none", 0, 5, layer=self.mid)
            self.text(x + 8 + bw / 2, y + 24, num, 14, True, color=self.c["badge"], anchor="middle")
            tx = x + 8 + bw + 9
        if title:
            self.text(tx, y + 25, title, size, True)
            if sub:
                self.text(tx + width(title, size, "s", True) + 12, y + 25, sub, 14, color="dim")
        return stroke

    def text(self, x, y, s, size=14, bold=False, f="s", color="ink", anchor="start", check=True, layer=None):
        w = width(s, size, f, bold)
        x0 = x - {"start": 0, "middle": w / 2, "end": w}[anchor]
        if check:
            self.texts.append((x0, y - size * 0.76, w, size * 0.96, s))
        (self.top if layer is None else layer).append(
            '<text x="%g" y="%g" font-family="%s" font-size="%g"%s fill="%s"%s xml:space="preserve">%s</text>'
            % (x, y, FONT[f], size, ' font-weight="700"' if bold else "", self.col(color),
               ' text-anchor="%s"' % anchor if anchor != "start" else "", html.escape(s, quote=False)))
        return w

    def lines(self, x, y, rows, size=14, lead=None, f="s", color="ink", bold=False):
        lead = lead or size * 1.36
        for k, s in enumerate(rows):
            if isinstance(s, tuple):
                self.text(x, y + k * lead, s[0], size, **{**dict(f=f, color=color, bold=bold), **s[1]})
            else:
                self.text(x, y + k * lead, s, size, bold, f, color)
        return y + len(rows) * lead

    def para(self, x, y, s, w, size=14, **kw):
        return self.lines(x, y, wrap(s, size, w, kw.get("f", "s"), kw.get("bold", False)), size, **kw)

    def path(self, pts, color, sw=2.0, dash=None, layer=None, cap="round"):
        d = "M" + " L".join("%g %g" % p for p in pts)
        (self.mid if layer is None else layer).append(
            '<path d="%s" fill="none" stroke="%s" stroke-width="%g" stroke-linejoin="round" stroke-linecap="%s"%s/>'
            % (d, self.col(color), sw, cap, ' stroke-dasharray="%s"' % dash if dash else ""))

    def arrow(self, pts, color, sw=2.6, dash=None, head=True, badge=None, at=None, check=True, size=10):
        for a, b in zip(pts, pts[1:]):
            if check:
                self.segs.append((a, b))
        (x0, y0), (x1, y1) = pts[-2], pts[-1]
        n = ((x1 - x0) ** 2 + (y1 - y0) ** 2) ** 0.5
        ux, uy = (x1 - x0) / n, (y1 - y0) / n
        body = pts[:-1] + [(x1 - ux * size * 0.9, y1 - uy * size * 0.9)] if head else pts
        self.path(body, color, sw, dash, cap="butt" if dash else "round")
        if head:
            bx, by, k = x1 - ux * size * 1.35, y1 - uy * size * 1.35, size * 0.62
            self.mid.append('<path d="M%g %g L%g %g L%g %g Z" fill="%s"/>'
                            % (x1, y1, bx - uy * k, by + ux * k, bx + uy * k, by - ux * k, self.col(color)))
        if badge:
            if at is None:
                at = ((pts[0][0] + pts[1][0]) / 2, (pts[0][1] + pts[1][1]) / 2)
            self.badge(at[0], at[1], badge, color)

    def badge(self, x, y, s, color, r=13.5, size=14):
        w = max(2 * r, width(s, size, "s", True) + 12)
        self.rect(x - w / 2, y - r, w, 2 * r, color, "bg", 1.5, r, layer=self.mid)
        self.text(x, y + size * 0.36, s, size, True, color="badge", anchor="middle", check=False)
        self.texts.append((x - w / 2, y - r, w, 2 * r, "[" + s + "]"))

    def check(self):
        def hit(a, b, m=0.0):
            return a[0] + m < b[0] + b[2] and b[0] + m < a[0] + a[2] and a[1] + m < b[1] + b[3] and b[1] + m < a[1] + a[3]
        T = self.texts
        for i, a in enumerate(T):
            if a[0] < 4 or a[1] < 2 or a[0] + a[2] > self.w - 4 or a[1] + a[3] > self.h - 2:
                self.err.append("off canvas: %r" % a[4])
            for b in T[i + 1:]:
                if hit(a, b, 1):
                    self.err.append("text on text: %r / %r" % (a[4], b[4]))
            for x, y, w, h, n in self.solid:
                if hit(a, (x, y, w, h), 1) and not (a[0] >= x + 3 and a[0] + a[2] <= x + w - 3 and a[1] >= y + 1 and a[1] + a[3] <= y + h - 1):
                    self.err.append("text crosses edge of %r: %r (by %.0f)" % (n, a[4], max(a[0] + a[2] - x - w, x - a[0], a[1] + a[3] - y - h, y - a[1])))
        for p, q in self.segs:
            s = (min(p[0], q[0]) - 1, min(p[1], q[1]) - 1, abs(p[0] - q[0]) + 2, abs(p[1] - q[1]) + 2)
            for t in T:
                if t[4][0] != "[" and hit(s, t):
                    self.err.append("arrow over text: %s %r" % ((p, q), t[4]))
            for x, y, w, h, n in self.solid:
                if hit(s, (x + 3, y + 3, w - 6, h - 6)):
                    self.err.append("arrow through box %r: %s" % (n, (p, q)))
        return self.err

    def svg(self):
        return ('<svg xmlns="http://www.w3.org/2000/svg" width="%d" height="%d" viewBox="0 0 %d %d">\n%s\n</svg>\n'
                % (self.w, self.h, self.w, self.h, "\n".join(self.back + self.mid + self.top)))


def main(figure, name):
    # writes <name>.light.svg and <name>.dark.svg; exit 1 if texts, boxes or arrows collide
    args = [a for a in sys.argv[1:] if a != "--png"]
    out = args[0] if args else os.path.join(os.path.dirname(os.path.abspath(__file__)), "../../diagrams/02_applications")
    bad = []
    for theme in ("light", "dark"):
        fig = figure(theme)
        bad += fig.check()
        path = "%s/%s.%s" % (out, name, theme)
        with open(path + ".svg", "w", encoding="utf-8") as f:
            f.write(fig.svg())
        if "--png" in sys.argv:
            import cairosvg
            cairosvg.svg2png(url=path + ".svg", write_to=path + ".png")
    print("\n".join(sorted(set(bad))) or name + ": geometry clean")
    sys.exit(bool(bad))
