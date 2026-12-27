# Draws one plot per circuit (light and dark SVG) from the data of spice.py. Needs matplotlib.
import os
import re
import textwrap

import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager
import matplotlib.pyplot as plt

import dg

SER = {"light": ("#2A78D6", "#1BAF7A", "#EDA100"), "dark": ("#3987E5", "#199E70", "#C98500")}
UNIT = {"ns": 1e9, "us": 1e6, "ms": 1e3}
W, H = 7.6, 4.2
for font in (dg.FONT_REGULAR, dg.FONT_BOLD):
    matplotlib.font_manager.fontManager.addfont(font)
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 10, "svg.fonttype": "path", "svg.hashsalt": "cleo"})


def thin(x, y, w, h, tol=0.12):
    # keeps the points that move the line by more than tol pixels (Ramer, Douglas, Peucker)
    px, py = (x - x[0]) / w * 500, y / h * 280
    keep, todo = {0, len(x) - 1}, [(0, len(x) - 1)]
    while todo:
        a, b = todo.pop()
        if b - a < 2:
            continue
        dx, dy = px[b] - px[a], py[b] - py[a]
        d = np.abs(dx * (py[a + 1:b] - py[a]) - dy * (px[a + 1:b] - px[a])) / max(np.hypot(dx, dy), 1e-9)
        k = int(d.argmax())
        if d[k] > tol:
            keep.add(a + 1 + k)
            todo += [(a, a + 1 + k), (a + 1 + k, b)]
    i = sorted(keep)
    return x[i], y[i]


def curves(c, got, pad=None):
    # [(label, x, y)], in the units of the axes; pad: the corner of the pad, typical if not given
    yt, unit, (x0, x1), (y0, y1), lines, _ = c["plot"]
    out, (vals, data) = [], got
    pad = pad or (c["pads"] or [None])[0]
    key = lambda s: "+".join(v for v in (pad, s) if v) or None
    for vec, label, step in lines:
        if unit == "sweep":
            x = np.array([float(s[:-1]) for s in c["step"][1]])
            out.append((label, x, np.array([vals[vec, key(s)] for s in c["step"][1]]) * 1e9))
            continue
        d = np.array(data[key(step)])
        x, y = d[:, 0], d[:, 1 + c["vec"].index(vec)]
        m = (x >= x0) & (x <= x1)
        x, y = thin(x[m] - (x0 if x0 >= 1e-6 and x1 - x0 < x0 else 0), y[m], x1 - x0, y1 - y0)
        out.append((label, x * UNIT[unit], y))
    return out


def one(c, got, folder, th):
    yt, unit, (x0, x1), (y0, y1), _, limits = c["plot"]
    t = dg.THEMES[th]
    f, ax = plt.subplots(figsize=(W, H), facecolor=t["bg"])
    f.subplots_adjust(left=0.085, right=0.80, top=0.82, bottom=0.17)
    ax.set_facecolor(t["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(t["frame"])
    ax.tick_params(colors=t["sub"], length=0)
    ax.grid(axis="y", color=t["frame"], alpha=0.35, lw=0.7)
    ax.set_axisbelow(True)
    for i, (label, x, y) in enumerate(curves(c, got)):
        ax.plot(x, y, color=SER[th][i], lw=2, label=label, marker="o" if unit == "sweep" else None, ms=5, mec=t["bg"], mew=1, solid_joinstyle="round",
                ls=(0, (4, 3)) if i and c["name"] == "psi5" else "-")  # the two curves of psi5 lie on each other
    if c["pads"] and unit != "sweep":
        slow = [(i, x, y) for i, ((_, xt, yt_), (_, x, y)) in enumerate(zip(curves(c, got), curves(c, got, c["pads"][1])))
                if np.max(np.abs(np.interp(x, xt, yt_) - y)) > 0.02 * (y1 - y0)]
        for i, x, y in slow:
            ax.plot(x, y, color=SER[th][i], lw=1.4, ls=(0, (3, 2)), solid_joinstyle="round")
        if slow:
            ax.plot([], [], color=t["sub"], lw=1.4, ls=(0, (3, 2)), label="dashed: slow pad")
    if unit == "sweep":
        ax.set_xlim(x0, x1)
        ax.set_xlabel("Bus capacitance (pF)", color=t["sub"])
    else:
        z = x0 if x0 >= 1e-6 and x1 - x0 < x0 else 0
        ax.set_xlim((x0 - z) * UNIT[unit], (x1 - z) * UNIT[unit])
        ax.set_xlabel("Time (%s)" % unit.replace("us", "µs"), color=t["sub"])
    ax.set_ylim(y0, y1)
    ax.set_ylabel(yt, color=t["sub"])
    # labels of the limits stand right of the axes, moved apart when they are close
    place, last = [], None
    for v, s in sorted(limits, reverse=True):
        lines = textwrap.wrap(re.sub(r"(\d) (?=[VmM%])", "\\1\u00a0", s), 20)
        h = 0.052 * len(lines)
        y = (v - y0) / (y1 - y0)
        if last is not None and y + h / 2 > last:
            y = last - h / 2
        last = y - h / 2 - 0.012
        place.append((v, y, "\n".join(lines)))
    for v, y, s in place:
        ax.axhline(v, color=t["sub"], lw=1.2, ls=(0, (5, 4)))
        ax.text(1.015, y, s, transform=ax.transAxes, va="center", color=t["text"], fontsize=9, linespacing=1.15)
    ax.legend(loc="lower left", bbox_to_anchor=(-0.012, 1.0), ncols=3, frameon=False, labelcolor=t["text"], fontsize=9.5, handlelength=1.4, columnspacing=1.6, borderaxespad=0.2)
    f.text(0.012, 0.945, c["title"], color=t["text"], fontsize=12, fontweight="medium")
    f.text(0.012, 0.02, "ngspice simulation with generic models, nothing was built", color=t["sub"], fontsize=8.5)
    f.savefig(os.path.join(folder, "%s.%s.svg" % (c["name"], th)), metadata={"Date": None})
    plt.close(f)


def draw(cs, got, folder):
    os.makedirs(folder, exist_ok=True)
    for c in cs:
        for th in ("light", "dark"):
            one(c, got[c["name"]], folder, th)
    print("%d plots in two themes" % len(cs))
