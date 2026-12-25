# Runs the three extra SPICE questions with ngspice and plots one result each (light and dark SVG).
# python3 diagrams/gen/spice.py diagrams   (NGSPICE = path of ngspice; needs matplotlib)
import os
import subprocess
import sys
import tempfile

import matplotlib
matplotlib.use("Agg")
import matplotlib.font_manager
import matplotlib.pyplot as plt

import dg

OUT = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
SER = {"light": ("#2A78D6", "#1BAF7A", "#EDA100"), "dark": ("#3987E5", "#199E70", "#C98500")}
FOOT = "ngspice simulation; extra, not required by the competition"
for font in (dg.FONT_REGULAR, dg.FONT_BOLD):
    matplotlib.font_manager.fontManager.addfont(font)
plt.rcParams.update({"font.family": ["Inter", "DejaVu Sans"], "font.size": 10, "svg.fonttype": "path", "svg.hashsalt": "cleo"})


def run(name):
    with tempfile.TemporaryDirectory() as d:
        subprocess.run([os.environ.get("NGSPICE", "ngspice"), "-b", os.path.join(OUT, "06_schematics", "spice", name + ".cir")], cwd=d, check=True, capture_output=True)
        rows = []
        for l in open(os.path.join(d, name + ".txt")):
            try:
                rows.append([float(v) for v in l.split()])
            except ValueError:
                pass
    return list(zip(*rows))


def frame(th, title, xl, yl):
    t = dg.THEMES[th]
    f, ax = plt.subplots(figsize=(7.2, 4.1), facecolor=t["bg"])
    ax.set_facecolor(t["bg"])
    for s in ("top", "right"):
        ax.spines[s].set_visible(False)
    for s in ("left", "bottom"):
        ax.spines[s].set_color(t["frame"])
    ax.tick_params(colors=t["sub"], length=0)
    ax.grid(axis="y", color=t["frame"], alpha=0.35, lw=0.7)
    ax.set_axisbelow(True)
    ax.set_xlabel(xl, color=t["sub"])
    ax.set_ylabel(yl, color=t["sub"])
    ax.set_title(title, color=t["text"], loc="left", fontsize=12, fontweight="medium", pad=12)
    f.text(0.012, 0.015, FOOT, color=t["sub"], fontsize=8.5)
    return f, ax, t


def save(f, name, th):
    f.tight_layout(rect=(0, 0.04, 1, 1))
    f.savefig(os.path.join(OUT, "06_schematics", "spice", "%s.%s.svg" % (name, th)), metadata={"Date": None})
    plt.close(f)


def limit(ax, t, y, s, x):
    ax.axhline(y, color=t["sub"], lw=1.2, ls=(0, (5, 4)))
    ax.annotate(s, (x, y), xytext=(0, 4), textcoords="offset points", color=t["text"], fontsize=9.5)


i2c, eth, ws = run("i2c_rise"), run("eth_tx"), run("ws2812_level")
for th in ("light", "dark"):
    c = SER[th]
    f, ax, t = frame(th, "I2C rise time against bus capacitance", "Bus capacitance (pF)", "Rise time, 30 % to 70 % (ns)")
    for y, col, s in ((i2c[1], c[0], "4.7 kΩ"), (i2c[2], c[1], "2.2 kΩ")):
        ax.plot(i2c[0], y, color=col, lw=2, marker="o", ms=5, mec=t["bg"], mew=1)
        ax.annotate(s, (i2c[0][-1], y[-1]), xytext=(8, -3), textcoords="offset points", color=t["text"])
    limit(ax, t, 1000, "limit at 100 kHz: 1000 ns", 22)
    limit(ax, t, 300, "limit at 400 kHz: 300 ns", 255)
    ax.set_xlim(0, 450)
    ax.set_ylim(0, 1700)
    save(f, "i2c_rise", th)

    f, ax, t = frame(th, "10BASE-T transmit level on 100 Ω", "Time (ns)", "Differential voltage at the RJ45 (V)")
    x = [(v - eth[0][0]) * 1e9 for v in eth[0]]
    for a in (1, -1):
        ax.axhspan(2.2 * a, 2.8 * a, color=t["muted"], alpha=0.28, lw=0)
    ax.annotate("allowed peak: 2.2 to 2.8 V", (302, 2.42), color=t["text"], fontsize=9.5)
    for y, col, s in ((eth[3], c[1], "high corner"), (eth[1], c[0], "typical"), (eth[2], c[2], "low corner")):
        k = min(range(len(x)), key=lambda i: abs(x[i] - 130))
        ax.plot(x, y, color=col, lw=2, label="%s, %.2f V" % (s, abs(y[k])))
    ax.legend(loc="center right", frameon=False, labelcolor=t["text"], fontsize=9.5)
    ax.set_xlim(0, 440)
    ax.set_xticks(range(0, 301, 50))
    ax.set_ylim(-3.4, 3.4)
    save(f, "eth_tx", th)

    f, ax, t = frame(th, "WS2812 data level at the strip", "Time (ns)", "Voltage at DIN (V)")
    x = [v * 1e9 for v in ws[0]]
    for y, col, s in ((ws[2], c[1], "74AHCT1G125 and 330 Ω"), (ws[1], c[0], "pad straight to DIN")):
        ax.plot(x, y, color=col, lw=2)
        k = min(range(len(x)), key=lambda i: abs(x[i] - 330))
        ax.annotate(s, (330, y[k]), xytext=(0, 6 if y is ws[2] else -14), textcoords="offset points", color=t["text"], ha="center", fontsize=9.5)
    limit(ax, t, 3.5, "needed for a 1: 0.7 × 5 V = 3.5 V", 640)
    ax.set_xlim(0, 1000)
    ax.set_ylim(0, 5.8)
    save(f, "ws2812_level", th)
print("3 plots")
