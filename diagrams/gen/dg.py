from PIL import ImageFont
from xml.sax.saxutils import escape

import os
import sys


def _fonts():
    # Inter from INTER_DIR, the system or ~/.local/share/fonts; else DejaVu Sans (text widths, so layouts, differ)
    home = os.path.expanduser("~/.local/share/fonts/")
    for d in (os.environ.get("INTER_DIR"), "/usr/share/fonts/opentype/inter/", home + "inter/", home):
        if d and os.path.isfile(os.path.join(d, "Inter-Regular.otf")) and os.path.isfile(os.path.join(d, "Inter-Medium.otf")):
            return os.path.join(d, "Inter-Regular.otf"), os.path.join(d, "Inter-Medium.otf")
    dv = "/usr/share/fonts/truetype/dejavu/"
    print("dg.py: warning: Inter not found (INTER_DIR, /usr/share/fonts/opentype/inter/, ~/.local/share/fonts/); "
          "using DejaVu Sans, so the text widths differ from the committed drawings", file=sys.stderr)
    return dv + "DejaVuSans.ttf", dv + "DejaVuSans-Bold.ttf"


FONT_REGULAR, FONT_BOLD = _fonts()
_F = {}
WARN = []


def font(size, bold):
    k = (size, bold)
    if k not in _F:
        _F[k] = ImageFont.truetype(FONT_BOLD if bold else FONT_REGULAR, size)
    return _F[k]


def tw(text, size=13, bold=False):
    return font(size, bold).getlength(text)


def wrap(text, width, size=12, bold=False):
    out, line = [], ""
    for w in text.split(" "):
        t = (line + " " + w).strip()
        if tw(t, size, bold) <= width or not line:
            line = t
        else:
            out.append(line)
            line = w
    if line:
        out.append(line)
    return out


THEMES = {
    "light": dict(
        bg="#FFFFFF", text="#1F1E1D", sub="#5F5E5A", muted="#888780", frame="#B4B2A9",
        badge="#D85A30", badge_t="#FFFFFF", head="#5F5E5A",
        roles={
            "cleo": ("#E6F1FB", "#185FA5", "#0C447C", "#185FA5"),
            "host": ("#F1EFE8", "#888780", "#2C2C2A", "#5F5E5A"),
            "dev": ("#F1EFE8", "#888780", "#2C2C2A", "#5F5E5A"),
            "ext": ("#FAECE7", "#D85A30", "#712B13", "#993C1D"),
            "test": ("#EEEDFE", "#534AB7", "#3C3489", "#534AB7"),
            "mem": ("#FAEEDA", "#BA7517", "#633806", "#854F0B"),
            "hip": ("#E1F5EE", "#0F6E56", "#085041", "#0F6E56"),
            "ghost": ("none", "#B4B2A9", "#888780", "#888780"),
            "chip": ("#F7F6F2", "#B4B2A9", "#444441", "#5F5E5A"),
            "board": ("none", "#B4B2A9", "#444441", "#5F5E5A"),
            "hostbox": ("#EAF3DE", "#639922", "#27500A", "#3B6D11"),
        },
        paths={"out": "#534AB7", "ret": "#0F6E56", "ctl": "#BA7517", "line": "#888780", "mem": "#D4537E"},
    ),
    "dark": dict(
        bg="#1F1E1D", text="#F1EFE8", sub="#B4B2A9", muted="#888780", frame="#5F5E5A",
        badge="#D85A30", badge_t="#FFFFFF", head="#B4B2A9",
        roles={
            "cleo": ("#0C447C", "#378ADD", "#E6F1FB", "#B5D4F4"),
            "host": ("#2C2C2A", "#5F5E5A", "#F1EFE8", "#B4B2A9"),
            "dev": ("#2C2C2A", "#5F5E5A", "#F1EFE8", "#B4B2A9"),
            "ext": ("#4A1B0C", "#D85A30", "#FAECE7", "#F0997B"),
            "test": ("#3C3489", "#7F77DD", "#EEEDFE", "#CECBF6"),
            "mem": ("#633806", "#BA7517", "#FAEEDA", "#FAC775"),
            "hip": ("#085041", "#1D9E75", "#E1F5EE", "#9FE1CB"),
            "ghost": ("none", "#5F5E5A", "#888780", "#888780"),
            "chip": ("#2A2A28", "#5F5E5A", "#D3D1C7", "#B4B2A9"),
            "board": ("none", "#5F5E5A", "#D3D1C7", "#B4B2A9"),
            "hostbox": ("#173404", "#639922", "#EAF3DE", "#C0DD97"),
        },
        paths={"out": "#7F77DD", "ret": "#1D9E75", "ctl": "#EF9F27", "line": "#888780", "mem": "#ED93B1"},
    ),
}
DASH = {"ctl": "6 4", "line": "4 3"}


class D:
    def __init__(self, width, title, desc=""):
        self.W = width
        self.title = title
        self.desc = desc
        self.items = []  # (z, fn(theme)->str)
        self.maxy = 0

    def _y(self, y):
        self.maxy = max(self.maxy, y)

    def add(self, fn, z=1):
        self.items.append((z, fn))

    def box(self, x, y, w, h, title, subs=(), role="dev", dashed=False, rx=10, tsize=14, ssize=12,
            align="middle", title_dy=None, opacity=1.0):
        self._y(y + h)
        lines = [(title, tsize, True)] + [(s, ssize, False) for s in subs]
        lh = [s + 6 for _, s, _ in lines]
        total = sum(lh) - 6
        cy = y + h / 2 - total / 2 if title_dy is None else y + title_dy - tsize / 2
        tx = x + w / 2 if align == "middle" else x + 14
        for t, s, b in lines:
            lim = w - 16
            if tw(t, s, b) > lim + 0.5:
                WARN.append(f"overflow {t!r} {tw(t, s, b):.0f}>{lim}")

        def f(th):
            fill, stroke, tc, sc = th["roles"][role]
            da = ' stroke-dasharray="5 4"' if dashed else ""
            o = f'<g opacity="{opacity}"><rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.2"{da}/>'
            yy = cy
            for i, (t, s, b) in enumerate(lines):
                yy += s / 2
                col = tc if b else sc
                o += (f'<text x="{tx}" y="{yy:.1f}" text-anchor="{"middle" if align == "middle" else "start"}" '
                      f'dominant-baseline="central" font-size="{s}" font-weight="{500 if b else 400}" fill="{col}">{escape(t)}</text>')
                yy += s / 2 + 6
            return o + "</g>"
        self.add(f, 1)
        return (x, y, w, h)

    def container(self, x, y, w, h, label, role="chip", dashed=True, sub=None):
        self._y(y + h)

        def f(th):
            fill, stroke, tc, sc = th["roles"][role]
            da = ' stroke-dasharray="6 5"' if dashed else ""
            o = f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="16" fill="{fill}" stroke="{stroke}" stroke-width="1.2"{da}/>'
            o += f'<text x="{x + 16}" y="{y + 22}" font-size="13" font-weight="500" fill="{tc}">{escape(label)}</text>'
            if sub:
                o += f'<text x="{x + 16 + tw(label, 13, True) + 10}" y="{y + 22}" font-size="12" fill="{sc}">{escape(sub)}</text>'
            return o
        self.add(f, 0)

    def text(self, x, y, t, size=12, anchor="start", bold=False, color="sub"):
        self._y(y + 4)

        def f(th):
            return (f'<text x="{x}" y="{y}" text-anchor="{anchor}" dominant-baseline="central" font-size="{size}" '
                    f'font-weight="{500 if bold else 400}" fill="{th[color]}">{escape(t)}</text>')
        self.add(f, 3)

    def arrow(self, pts, kind="out", both=False, head=True, badges=(), width=1.6, opacity=1.0):
        """badges: list of (n, seg, side, frac) side in up/down/left/right"""
        for p in pts:
            self._y(p[1])
        d = "M" + " L".join(f"{a} {b}" for a, b in pts)

        def f(th):
            c = th["paths"][kind]
            da = f' stroke-dasharray="{DASH[kind]}"' if kind in DASH else ""
            me = f' marker-end="url(#m-{kind})"' if head else ""
            ms = f' marker-start="url(#m-{kind})"' if both else ""
            return f'<path d="{d}" fill="none" stroke="{c}" stroke-width="{width}" opacity="{opacity}"{da}{me}{ms}/>'
        self.add(f, 2)
        for b in badges:
            n, seg = b[0], b[1]
            side = b[2] if len(b) > 2 else None
            frac = b[3] if len(b) > 3 else 0.5
            (x1, y1), (x2, y2) = pts[seg], pts[seg + 1]
            mx, my = x1 + (x2 - x1) * frac, y1 + (y2 - y1) * frac
            horiz = abs(y2 - y1) < abs(x2 - x1)
            side = side or ("up" if horiz else "left")
            off = 15
            dx, dy = {"up": (0, -off), "down": (0, off), "left": (-off, 0), "right": (off, 0), "on": (0, 0)}[side]
            self.badge(mx + dx, my + dy, n)

    def badge(self, x, y, n):
        self._y(y + 11)
        s = str(n)

        def f(th):
            r = 10 if len(s) < 3 else 12
            return (f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{th["badge"]}"/>'
                    f'<text x="{x:.1f}" y="{y + 0.5:.1f}" text-anchor="middle" dominant-baseline="central" '
                    f'font-size="{11 if len(s) < 2 else 10}" font-weight="600" fill="{th["badge_t"]}">{s}</text>')
        self.add(f, 4)

    def legend(self, y, items, x=30, gap=34):
        """items: (kind, label) kind in paths or role:<name> or badge"""
        cx = x
        for kind, lab in items:
            def f(th, cx=cx, kind=kind, lab=lab):
                if kind.startswith("role:"):
                    fill, stroke, _, _ = th["roles"][kind[5:]]
                    da = ' stroke-dasharray="4 3"' if kind[5:] in ("ext", "ghost") else ""
                    g = f'<rect x="{cx}" y="{y - 7}" width="22" height="14" rx="3" fill="{fill}" stroke="{stroke}"{da}/>'
                elif kind == "badge":
                    g = f'<circle cx="{cx + 11}" cy="{y}" r="8" fill="{th["badge"]}"/>'
                else:
                    c = th["paths"][kind]
                    da = f' stroke-dasharray="{DASH[kind]}"' if kind in DASH else ""
                    g = f'<line x1="{cx}" y1="{y}" x2="{cx + 22}" y2="{y}" stroke="{c}" stroke-width="2"{da}/>'
                return g + f'<text x="{cx + 30}" y="{y}" dominant-baseline="central" font-size="12" fill="{th["sub"]}">{escape(lab)}</text>'
            self.add(f, 3)
            cx += 30 + tw(lab, 12) + gap
        if cx - gap > self.W - 10:
            WARN.append(f"legend too wide {cx}")
        self._y(y + 10)

    def steps(self, y, groups, x=30, col1=200):
        """groups: list of (heading or None, [(n, where, text)])"""
        width = self.W - 2 * x
        tx = x + 36 + col1
        textw = width - 36 - col1
        rows = []
        cy = y
        for head, items in groups:
            if head:
                rows.append(("h", cy + 9, head))
                cy += 26
            for n, where, txt in items:
                lines = wrap(txt, textw, 12.5)
                wl = wrap(where, col1 - 10, 12.5, True)
                nl = max(len(lines), len(wl))
                rows.append(("r", cy, n, wl, lines))
                cy += nl * 18 + 10
        end = cy

        def f(th):
            o = f'<line x1="{x}" y1="{y - 14}" x2="{x + width}" y2="{y - 14}" stroke="{th["frame"]}" stroke-width="0.8"/>'
            for r in rows:
                if r[0] == "h":
                    o += f'<text x="{x}" y="{r[1]}" dominant-baseline="central" font-size="12" font-weight="600" fill="{th["head"]}" letter-spacing="0.4">{escape(r[2].upper())}</text>'
                    continue
                _, ry, n, wl, lines = r
                s = str(n)
                o += (f'<circle cx="{x + 11}" cy="{ry + 9}" r="{10 if len(s) < 3 else 12}" fill="{th["badge"]}"/>'
                      f'<text x="{x + 11}" y="{ry + 9.5}" text-anchor="middle" dominant-baseline="central" font-size="{11 if len(s) < 2 else 10}" font-weight="600" fill="{th["badge_t"]}">{escape(s)}</text>')
                for i, l in enumerate(wl):
                    o += f'<text x="{x + 36}" y="{ry + 9 + i * 18}" dominant-baseline="central" font-size="12.5" font-weight="500" fill="{th["text"]}">{escape(l)}</text>'
                for i, l in enumerate(lines):
                    o += f'<text x="{tx}" y="{ry + 9 + i * 18}" dominant-baseline="central" font-size="12.5" fill="{th["sub"]}">{escape(l)}</text>'
            return o
        self.add(f, 3)
        self._y(end)
        self.step_groups = groups
        return end

    def render(self, theme, pad=24):
        th = THEMES[theme]
        H = int(self.maxy + pad)
        marks = "".join(
            f'<marker id="m-{k}" viewBox="0 0 10 10" refX="8.5" refY="5" markerWidth="7" markerHeight="7" orient="auto-start-reverse">'
            f'<path d="M1.5 1.5L8.5 5L1.5 8.5" fill="none" stroke="{c}" stroke-width="1.6" stroke-linecap="round" stroke-linejoin="round"/></marker>'
            for k, c in th["paths"].items())
        body = "".join(fn(th) for z, fn in sorted(self.items, key=lambda t: t[0]))
        return (f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.W}" height="{H}" viewBox="0 0 {self.W} {H}" '
                f'role="img" font-family="Inter, \'Segoe UI\', Helvetica, Arial, sans-serif">'
                f'<title>{escape(self.title)}</title><desc>{escape(self.desc or self.title)}</desc>'
                f'<defs>{marks}</defs><rect width="100%" height="100%" fill="{th["bg"]}" rx="12"/>{body}</svg>')
