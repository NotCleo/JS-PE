# Joybus reference decoder, written from the bus description (joybus_dev_design.md), in its own file and without any
# project code. Input: the level changes of the data line as (time in us, level). Output: one Frame per command.
# As a program it reads a recording of the pads: trial_joybus_ref.py <file.vcd> [--svg <picture>] [--expect <hex>, ...]
import re
import sys
from collections import namedtuple

Frame = namedtuple("Frame", "t command reply delay")         # delay: rise of the console's stop bit -> first reply fall, us
REPLY = {0x00: 3, 0xFF: 3, 0x01: 4}                          # bytes answered to each command
GAP = 20.0                                                   # us without a fall: the bus is idle again


class BusError(Exception):
    pass


def pulses(changes):
    # [(time of the fall, low time, time to the next fall)] of a line that starts high
    falls = [(t, r) for (t, v), (r, _) in zip(changes, changes[1:]) if v == 0]
    if changes and changes[-1][1] == 0:
        raise BusError("line left low at %.2f us" % changes[-1][0])
    nxt = [t for t, _ in falls[1:]] + [float("inf")]
    return [(t, r - t, n - t) for (t, r), n in zip(falls, nxt)]


def bit(p):
    t, low, cell = p
    if not 3.5 <= cell <= 4.5:
        raise BusError("bit cell of %.2f us at %.2f us" % (cell, t))
    if 0.7 <= low <= 1.3:
        return 1
    if 2.7 <= low <= 3.3:
        return 0
    raise BusError("low for %.2f us at %.2f us" % (low, t))


def number(ps):
    v = 0
    for p in ps:
        v = v << 1 | bit(p)
    return v


def decode(changes):
    groups, cur = [], []
    for p in pulses(changes):
        cur.append(p)
        if p[2] > GAP:
            groups.append(cur)
            cur = []
    out = []
    for g in groups:
        if len(g) < 9:
            raise BusError("%d pulses at %.2f us" % (len(g), g[0][0]))
        cmd = number(g[:8])
        stop, rest = g[8], g[9:]
        if not 0.7 <= stop[1] <= 1.3:
            raise BusError("console stop bit low for %.2f us" % stop[1])
        if not rest:
            out.append(Frame(g[0][0], cmd, None, None))
            continue
        n = REPLY.get(cmd)
        if n is None or len(rest) != 8 * n + 1:
            raise BusError("%d reply pulses after command 0x%02X" % (len(rest), cmd))
        if not 0.7 <= rest[-1][1] <= 2.3:
            raise BusError("device stop bit low for %.2f us" % rest[-1][1])
        out.append(Frame(g[0][0], cmd, [number(rest[8 * k:8 * k + 8]) for k in range(n)], stop[2] - stop[1]))
    return out


def read_vcd(path, pad=7):
    # level of the open-drain line uio[pad]: low when the chip drives a 0 or when the other side does
    unit, names, now, val, out = 1.0, {}, 0, {}, []
    for ln in open(path):
        ln = ln.strip()
        m = re.match(r"\$timescale\s+(\d+)\s*(ps|ns|us)|^(\d+)\s*(ps|ns|us)$", ln)
        if m:
            unit = int(m[1] or m[3]) * {"ps": 1e-6, "ns": 1e-3, "us": 1.0}[m[2] or m[4]]
        elif ln.startswith("$var"):
            f = ln.split()
            names[f[3]] = f[4]
        elif ln.startswith("#") or not ln:
            _line(out, now * unit, val, pad)
            now = int(ln[1:] or now)
        elif ln[0] in "bB":
            bits, ident = ln[1:].split()
            val[names.get(ident)] = bits.rjust(8, bits[0] if bits[0] in "xz" else "0")
    _line(out, now * unit, val, pad)
    return out


def _line(out, t, val, pad):
    b = [val.get(n, "x" * 8)[7 - pad] for n in ("uio_oe", "uio_out", "uio_in")]
    v = int(not (b[0] == "1" and b[1] == "0" or b[2] == "0"))
    if (out[-1][1] if out else 1) != v:
        out.append((t, v))


def svg(changes, frames, path, width=1120):
    # one strip per frame: the line, each bit's value under its cell, and who drives it
    ink, dim, con, dev = "#1f2937", "#6b7280", "#b45309", "#1d4ed8"
    ps, out, y = pulses(changes), [], 30
    for f in frames:
        g = [p for p in ps if f.t <= p[0] < f.t + 200]
        g = g[:9 + (8 * len(f.reply) + 1 if f.reply else 0)]
        t0, k = f.t - 4, (width - 20) / 180.0
        x = lambda t: 10 + (t - t0) * k
        what = " ".join("%02X" % b for b in f.reply) if f.reply else "no reply"
        out.append('<text x="10" y="%d" fill="%s">command %02X: %s</text>' % (y, ink, f.command, what))
        for i, (t, low, _) in enumerate(g):
            end = g[i + 1][0] if i + 1 < len(g) else t + low + 3
            c = con if i < 9 else dev
            pts = [(t, 14), (t, 38), (t + low, 38), (t + low, 14), (end, 14)]
            out.append('<polyline points="%s" fill="none" stroke="%s" stroke-width="1.4"/>' % (
                " ".join("%.1f,%.1f" % (x(a), y + b) for a, b in pts), c))
            label = "s" if i == 8 or i == len(g) - 1 else str(int(low < 2))
            out.append('<text x="%.1f" y="%d" fill="%s" font-size="9" text-anchor="middle">%s</text>' % (
                x(t + 2), y + 51, dim, label))
        y += 78
    out.append('<text x="10" y="%d" fill="%s">console</text><text x="80" y="%d" fill="%s">Cleo</text>'
               '<text x="125" y="%d" fill="%s">s = stop bit; one bit is 4 us</text>' % (y, con, y, dev, y, dim))
    with open(path, "w") as fh:
        fh.write('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 %d %d" font-family="sans-serif" font-size="13">\n'
                 '<rect width="100%%" height="100%%" fill="#ffffff"/>\n%s\n</svg>\n' % (width, y + 14, "\n".join(out)))


def main(argv):
    ch = read_vcd(argv[0])
    frames = decode(ch)
    for f in frames:
        print("%9.2f us  command %02X  %s" % (f.t, f.command, "no reply" if f.reply is None else "reply %s after %.2f us" % (
            " ".join("%02X" % b for b in f.reply), f.delay)))
    if "--svg" in argv:
        svg(ch, frames, argv[argv.index("--svg") + 1])
    if "--expect" in argv:
        want = [w.strip().upper() for w in argv[argv.index("--expect") + 1].split(",")]
        got = ["%02X:" % f.command + "".join("%02X" % b for b in f.reply or []) for f in frames]
        print("PASS" if got == want else "FAIL: want %s" % ", ".join(want))
        return int(got != want)
    return 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
