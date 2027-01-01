# SPDX-License-Identifier: Apache-2.0
# Replays an ILA capture in the reference simulator (sw/jspe_iss.py): the recorded inputs go in, and Cleo's 24 output bits
# must be equal in every clock from the reset to the last sample. Says "not used" for a Cleo that stays in reset.
# A recording that begins in the middle of a demo (D8) cannot be replayed, because Cleo's state is not known there: its I2S
# frames are decoded and compared with the tone.
# usage: check_ila.py <capture.csv | capture.hex> ... [-j jobs] [-n clocks]; exit code 1 if one differs
# -n: stop after so many clocks of Cleo, default 2,000,000 (about 2 minutes); 0: the whole capture
# Sample, 80 bits: {clock[31:0], demo[3:0], 0, 0, fill, rst_n, uio_oe, uio_out, uo_out, uio_in, ui_in}
# About 15,000 clocks per second and job.
import csv
import os
import re
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path += [os.path.join(ROOT, d) for d in ("sw", "host", os.path.join("fpga", "tools"))]
from jspe_iss import Chip                                        # noqa: E402

NAMES = ["uo_out[%d]" % k for k in range(8)] + ["uio_out[%d]" % k for k in range(8)] + ["uio_oe[%d]" % k for k in range(8)]


COLS = [("ui_in", 0), ("uio_in", 8), ("uo_out", 16), ("uio_out", 24), ("uio_oe", 32), ("rst_n", 40), ("fill", 41), ("demo", 44),
        ("time", 48)]


def read(path):
    # a Vivado CSV (write_hw_ila_data -csv_file), one column per name, or one hex word per line
    if not path.endswith(".csv"):
        return [int(x, 16) for x in open(path).read().split()]
    rows = list(csv.reader(open(path)))
    if not rows:
        raise ValueError("the file is empty")
    radix = rows[1] if len(rows) > 1 and "RADIX" in rows[1][0].upper() else ["HEX"] * len(rows[0])
    use = []
    for name, sh in COLS + [("valid", -1)]:
        c = [i for i, h in enumerate(rows[0]) if re.search(r"\b[ab]_%s(\[[\d:]+\])?$" % name, h.strip())]
        if len(c) != 1:
            raise ValueError("no column %s" % name)
        base = {"HEX": 16, "UNSIGNED": 10, "BINARY": 2}.get(radix[c[0]].upper().replace("RADIX - ", "").strip())
        if not base:
            raise ValueError("column %s: number format %s" % (name, radix[c[0]]))
        use.append((c[0], base, sh))
    vi, vb, _ = use.pop()
    return [sum(int(r[i], b) << sh for i, b, sh in use) for r in rows[1:]
            if len(r) == len(rows[0]) and "RADIX" not in r[0].upper() and int(r[vi], vb)]


def fields(w):
    # clock, demo, fill, rst_n, (uo, uio_out, uio_oe), ui, uio_in
    return (w >> 48, w >> 44 & 15, w >> 41 & 1, w >> 40 & 1, (w >> 16 & 255, w >> 24 & 255, w >> 32 & 255), w & 255,
            w >> 8 & 255)


def check(job):
    path, limit = job
    try:
        raw = list(map(fields, read(path)))
    except (ValueError, IndexError) as e:
        return path, BAD, "cannot be read: %s" % e
    s = [x for x in raw if not x[2]]
    if not s:
        return path, BAD, "no samples"
    # a demo that was cut short is followed by the next one in the same buffer: only the first counts
    cut = next((i for i in range(1, len(s)) if s[i][0] <= s[i - 1][0]), len(s))
    whole = cut < len(s) or raw[-1][2]                           # samples of the time after the demo follow
    s = s[:cut]
    if not any(x[3] for x in s):
        return path, UNUSED, "demo %d: this Cleo stays in reset" % s[0][1]
    if raw[0][0] >= WINDOW:
        return (path,) + window(s)
    chip, n, resets, lead, t0 = None, 0, 0, 0, 0
    for i, (t, demo, _, rst, out, ui, uio) in enumerate(s):
        if not rst:
            chip = None
            continue
        if chip is None:
            # rst_n passes two flops in Cleo, whose pin synchronisers run on; the simulator starts after them
            resets, chip, lead, t0 = resets + 1, Chip(direct=False), LEAD, t
            chip.ff1 = chip.ff2 = ui | uio << 8
            chip.fhist = [ui | uio << 8] * 2
        for c in range(t, s[i + 1][0] if i + 1 < len(s) else t + 1):
            exp = (chip.uo, chip.uio_out, chip.uio_oe)
            if exp != out:
                d = [NAMES[b] for b in range(24) if (exp[b // 8] ^ out[b // 8]) >> (b % 8) & 1]
                return path, BAD, "clock %d (%d after the reset): %s; simulator %02x %02x %02x, capture %02x %02x %02x" \
                    % ((c, c - t0, " ".join(d)) + exp + out)
            if lead:
                lead -= 1
                chip.ff1, chip.ff2 = ui | uio << 8, chip.ff1
            else:
                chip.step(ui, uio)
            n += 1
            if n == limit:
                return done(path, s, i, resets, n, whole)
    return done(path, s, len(s), resets, n, whole)


def done(path, s, i, resets, n, whole):
    part = "the first %d of %d samples" % (i, len(s)) if i < len(s) else "%d samples" % len(s)
    cover = "the whole demo" if whole and i == len(s) else "the first %.1f ms of the demo" % (s[min(i, len(s) - 1)][0] / 50e3)
    return path, GOOD, "demo %d, %s, %d resets: all 24 outputs equal in %d clocks (%.2f ms); covers %s" % (
        s[0][1], part, resets, n, n / 50e3, cover)


def window(s):
    # I2S as the codec reads it: uo_out[6] BCLK, [7] LRCLK, [3] data, 16 bits from one BCLK after a change of LRCLK
    from demos import TONE
    half, k, w, ws, last, rise, gaps = [], 99, 0, None, None, None, set()
    for t, _, _, _, (uo, _, _), _, _ in s:
        if last == 0 and uo & 64:
            gaps.add(t - rise if rise else None)
            rise, lr = t, uo >> 7
            if k < 16:
                w, k = (w << 1 | uo >> 3 & 1) & 0xFFFF, k + 1
                if k == 16:
                    half.append((ws, w - (w >> 15 << 16)))
            if lr != ws:
                k, ws, w = 0 if ws is not None else 99, lr, 0
        last = uo & 64
    gaps.discard(None)
    half = half[half and half[0][0]:]                            # from a left sample on
    pairs = [(a[1], b[1]) for a, b in zip(half[::2], half[1::2])]
    part = "demo %d, %.1f ms from %.1f ms on" % (s[0][1], (s[-1][0] - s[0][0]) / 50e3, s[0][0] / 50e3)
    if len(pairs) < 48 or not any(all(p == (TONE[(i + j) % 48],) * 2 for i, p in enumerate(pairs)) for j in range(48)):
        return BAD, "%s: %d I2S frames are not the tone" % (part, len(pairs))
    if len(gaps) != 1:
        return BAD, "%s: BCLK periods of %s clocks" % (part, sorted(gaps))
    return GOOD, "%s: %d I2S frames decoded, every sample is that of the tone; not replayed in the simulator" % (part, len(pairs))


LEAD = 2
WINDOW = 1 << 18                                                 # clocks: the unit of `win` in cleo_fpga_rec.v
GOOD, BAD, UNUSED = "PASS", "FAIL", "not used"


def main(argv):
    opt = {"-j": 4, "-n": 2000000}
    for o in opt:
        if o in argv:
            k = argv.index(o)
            opt[o] = int(argv[k + 1])
            del argv[k:k + 2]
    if not argv:
        print("usage: check_ila.py [-j jobs] [-n clocks] <capture.csv> ...")
        return 2
    bad = 0
    with ProcessPoolExecutor(opt["-j"]) as ex:
        for path, ok, msg in ex.map(check, [(p, opt["-n"]) for p in argv]):
            print("%s %s: %s" % (ok, path, msg), flush=True)
            bad += ok == BAD
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
