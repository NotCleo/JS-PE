# SPDX-License-Identifier: Apache-2.0
# Replays an ILA capture in the reference simulator (sw/jspe_iss.py): the recorded inputs go in, and Cleo's 24 output bits
# must be equal in every clock from the reset to the last sample.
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
sys.path.append(os.path.join(ROOT, "sw"))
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
        s = [x for x in map(fields, read(path)) if not x[2]]
    except (ValueError, IndexError) as e:
        return path, False, "cannot be read: %s" % e
    if not s:
        return path, False, "no samples"
    # a demo that was cut short is followed by the next one in the same buffer: only the first counts
    cut = next((i for i in range(1, len(s)) if s[i][0] <= s[i - 1][0]), len(s))
    s = s[:cut]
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
                return path, False, "clock %d (%d after the reset): %s; simulator %02x %02x %02x, capture %02x %02x %02x" \
                    % ((c, c - t0, " ".join(d)) + exp + out)
            if lead:
                lead -= 1
                chip.ff1, chip.ff2 = ui | uio << 8, chip.ff1
            else:
                chip.step(ui, uio)
            n += 1
            if n == limit:
                return done(path, s, i, resets, n)
    return done(path, s, len(s), resets, n)


def done(path, s, i, resets, n):
    part = "the first %d of %d samples" % (i, len(s)) if i < len(s) else "%d samples" % len(s)
    return path, True, "demo %d, %s, %d resets: all 24 outputs equal in %d clocks (%.2f ms)" % (s[0][1], part, resets, n, n / 50e3)


LEAD = 2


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
            print("%s %s: %s" % ("PASS" if ok else "FAIL", path, msg), flush=True)
            bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
