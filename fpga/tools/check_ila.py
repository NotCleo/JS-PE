# SPDX-License-Identifier: Apache-2.0
# Replays an ILA capture in the reference simulator (sw/jspe_iss.py): the recorded inputs go in, and Cleo's 24 output bits
# must be equal in every clock from the reset to the last sample.
# usage: check_ila.py <capture.csv | capture.hex> ... [-j jobs]; exit code 1 if one differs
# Sample, 80 bits: {clock[31:0], demo[3:0], 0, 0, fill, rst_n, uio_oe, uio_out, uo_out, uio_in, ui_in}
# About 15,000 clocks per second and job.
import csv
import os
import sys
from concurrent.futures import ProcessPoolExecutor

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.append(os.path.join(ROOT, "sw"))
from jspe_iss import Chip                                        # noqa: E402

NAMES = ["uo_out[%d]" % k for k in range(8)] + ["uio_out[%d]" % k for k in range(8)] + ["uio_oe[%d]" % k for k in range(8)]


def read(path):
    # a Vivado CSV (write_hw_ila_data -csv_file) or one hex word per line
    if path.endswith(".csv"):
        rows = list(csv.reader(open(path)))
        head = rows[0]
        col = [i for i, h in enumerate(head) if "ila_data" in h]
        if len(col) != 1:
            raise SystemExit("%s: no ila_data column" % path)
        val = [i for i, h in enumerate(head) if "ila_valid" in h]
        radix = rows[1][col[0]].upper() if len(rows) > 1 and "RADIX" in rows[1][0].upper() else "HEX"
        if "HEX" not in radix:
            raise SystemExit("%s: export ila_data in hexadecimal" % path)
        return [int(r[col[0]], 16) for r in rows[1:] if len(r) > col[0] and "RADIX" not in r[0].upper()
                and (not val or int(r[val[0]], 16))]
    return [int(x, 16) for x in open(path).read().split()]


def fields(w):
    # clock, demo, fill, rst_n, (uo, uio_out, uio_oe), ui, uio_in
    return (w >> 48, w >> 44 & 15, w >> 41 & 1, w >> 40 & 1, (w >> 16 & 255, w >> 24 & 255, w >> 32 & 255), w & 255,
            w >> 8 & 255)


def check(path):
    s = [x for x in map(fields, read(path)) if not x[2]]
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
    return path, True, "demo %d, %d samples, %d resets: all 24 outputs equal in %d clocks (%.2f ms)" % (
        s[0][1], len(s), resets, n, n / 50e3)


LEAD = 2


def main(argv):
    jobs = 4
    if "-j" in argv:
        k = argv.index("-j")
        jobs = int(argv[k + 1])
        del argv[k:k + 2]
    if not argv:
        print("usage: check_ila.py [-j jobs] <capture.csv> ...")
        return 2
    bad = 0
    with ProcessPoolExecutor(jobs) as ex:
        for path, ok, msg in ex.map(check, argv):
            print("%s %s: %s" % ("PASS" if ok else "FAIL", path, msg), flush=True)
            bad += not ok
    return 1 if bad else 0


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
