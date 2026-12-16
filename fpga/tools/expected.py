#!/usr/bin/env python3
# What a logic analyzer on JD should show for each ROM image: wrapper simulation -> sigrok-cli decoders (the ones PulseView
# uses) -> fpga/handover/expected/*.svg and a text summary. Needs .venv, iverilog, sigrok-cli.
import os, subprocess, sys

HERE = os.path.dirname(os.path.abspath(__file__))
FPGA = os.path.dirname(HERE)
OUT = os.path.join(FPGA, "handover", "expected")
TMP = os.path.join(FPGA, "build", "expected")
STEP = 40                                   # ns per sample: 25 MHz, a common USB analyzer runs at 24 MHz
NAMES = ["D0 H_RX", "D1 H_TX", "D2 H_RDY", "D3 running"]
CASES = [  # test, title, names of D4..D7, sigrok decoder, annotation filter, window (us) before / after the trigger edge
    ("rom0_uart_echo", "Image 0, UART echo at 115200: start of the greeting", ["D4 RXD", "D5 TXD", "D6", "D7"],
     "uart:rx=D4:tx=D5:baudrate=115200", "uart=rx-data:tx-data", 5, (40, 380)),
    ("rom1_spi", "Image 1, SPI at 1 MHz: 'Cleo' (MOSI-MISO jumper fitted)", ["D4 CS", "D5 MOSI", "D6 MISO", "D7 SCK"],
     "spi:clk=D7:mosi=D5:miso=D6:cs=D4", "spi=mosi-data:miso-data", 4, (3, 47)),
    ("rom2_i2c", "Image 2, I2C at 100 kHz: write 'Hi' to 0x42 (both jumpers fitted)", ["D4 SDA", "D5 SCL", "D6 target SDA", "D7 target SCL"],
     "i2c:scl=D5:sda=D4", "i2c", 4, (15, 315)),
    ("rom3_pwm", "Image 3, PWM at 1 kHz", ["D4 PWM", "D5", "D6", "D7"], "pwm:data=D4", "pwm=duty-cycle:period", 4, (200, 2300)),
]


def samples(vcd):
    t, ev, ids = 0, [], None
    for l in open(vcd):
        l = l.strip()
        if l.startswith("$var") and " jd " in l:
            ids = l.split()[3]
        elif l.startswith("#"):
            t = int(l[1:])
        elif l.startswith("b") and l.split()[1] == ids:
            b = l.split()[0][1:].replace("x", "0").replace("z", "0").rjust(8, "0")
            ev.append((t // 1000, int(b, 2)))        # ps -> ns
    return ev, t // 1000


def small_vcd(ev, end, t0, path):
    with open(path, "w") as f:
        f.write("$timescale %d ns $end\n$scope module jd $end\n" % STEP)
        f.writelines("$var wire 1 %s D%d $end\n" % (chr(97 + i), i) for i in range(8))
        f.write("$upscope $end\n$enddefinitions $end\n")
        last = None
        for t, v in ev:
            f.write("#%d\n" % (max(0, t - t0) // STEP))
            f.writelines("%d%s\n" % (v >> i & 1, chr(97 + i)) for i in range(8) if last is None or (v ^ last) >> i & 1)
            last = v
        f.write("#%d\n" % ((end - t0) // STEP))


def svg(ev, t0, t1, names, title, path):
    W, H, L = 1000, 30, 130
    x = lambda t: L + (min(max(t, t0), t1) - t0) * (W - L - 10) / (t1 - t0)
    o = ['<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="sans-serif" font-size="13">' % (W, 8 * H + 60),
         '<rect width="100%" height="100%" fill="#fff"/>', '<text x="10" y="20" font-weight="bold">%s</text>' % title]
    for i in range(8):
        y = 38 + i * H
        if i >= 4 and " " not in names[i]:
            continue
        o.append('<text x="10" y="%d">%s</text>' % (y + 16, names[i]))
        cur = [v for t, v in ev if t <= t0][-1] >> i & 1
        d = "M%.1f %d" % (x(t0), y + 20 - 16 * cur)
        for t, v in ev:
            b = v >> i & 1
            if t0 < t <= t1 and b != cur:
                d += "H%.1fV%d" % (x(t), y + 20 - 16 * b)
                cur = b
        o.append('<path d="%sH%.1f" fill="none" stroke="#1d4ed8" stroke-width="1.3"/>' % (d, x(t1)))
    span = (t1 - t0) / 1000
    o.append('<text x="%d" y="%d" fill="#555">%.0f us across; from the wrapper simulation, not a measurement</text></svg>' % (L, 8 * H + 52, span))
    open(path, "w").write("\n".join(o) + "\n")


def main():
    os.makedirs(OUT, exist_ok=True)
    os.makedirs(TMP, exist_ok=True)
    text = []
    for test, title, names, dec, ann, trig, (pre, post) in CASES:
        vcd = os.path.join(TMP, test + ".vcd")
        if "--keep" not in sys.argv:
            subprocess.run(["make", "-s", "-C", os.path.join(FPGA, "sim"), "COCOTB_TEST_FILTER=" + test, "COCOTB_PLUSARGS=+jd=" + vcd],
                           check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        ev, end = samples(vcd)
        run = [t for (t, v), (_, u) in zip(ev[1:], ev) if v >> 3 & 1 and not u >> 3 & 1][-1]      # the I2C test runs twice: the last run has the wires
        bit = 5 if test == "rom0_uart_echo" else trig
        te = [t for (t, v), (_, u) in zip(ev[1:], ev) if t > run and (v ^ u) >> bit & 1 and (test == "rom3_pwm" or not v >> bit & 1)][0]
        sm = os.path.join(TMP, test + "_jd.vcd")
        small_vcd(ev, end, run - 100000, sm)
        r = subprocess.run(["sigrok-cli", "-i", sm, "-I", "vcd", "-P", dec, "-A", ann], capture_output=True, text=True)
        lines = r.stdout.split("\n")
        assert r.returncode == 0 and len(lines) > 4, r.stderr
        text.append("%s\n  %s\n%s\n" % (title, dec, "\n".join("    " + l for l in lines[:40] if l)))
        svg(ev, te - pre * 1000, te + post * 1000, NAMES + names, title, os.path.join(OUT, test + ".svg"))
        if test == "rom0_uart_echo":            # the simulation's millisecond is half as long (sim/tb.v MS50)
            first = [t for (t, v), (_, u) in zip(ev[1:], ev) if u & 1 and not v & 1][0]
            svg(ev, first - 400000, run + 900000, NAMES + [""] * 4, "After BTN0: the program is loaded (D0, D1), then D3 goes high and stays high. The pauses are longer on a board",
                os.path.join(OUT, "load.svg"))
    open(os.path.join(TMP, "decoded.txt"), "w").write("\n".join(text))
    print("\n".join(text))


if __name__ == "__main__":
    main()
