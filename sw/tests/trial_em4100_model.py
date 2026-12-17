# em4100 (pool row 5): partner models written from the EM4100 data sheet frame (em4100_design.md), not from the
# program: a tag signal with jitter and duty-cycle error, and a decoder of the tag pad by pulse widths.
import bisect


def frame_bits(ident):
    # data sheet memory map: nine header bits, ten rows D00..D93 each with an even parity bit, PC0..PC3, S0
    bits = "1" * 9
    cols = [0, 0, 0, 0]
    for digit in "%010X" % ident:
        row = "{:04b}".format(int(digit, 16))
        bits += row + str(row.count("1") % 2)
        cols = [c + int(x) for c, x in zip(cols, row)]
    return [int(x) for x in bits] + [c % 2 for c in cols] + [0]


class TagSignal:
    # edges of a Manchester line, 1 = low then high; jitter: +- clk on every edge; skew: every rising edge this much later
    def __init__(self, bits, bit, t0, r=None, jitter=0, skew=0, idle=0):
        self.ed, lv, self.idle = [], idle, idle
        for k, b in enumerate(bits):
            for t, v in ((k * bit, 1 - b), (k * bit + bit / 2, b)):
                if v != lv:
                    j = r.uniform(-jitter, jitter) if jitter else 0
                    self.ed.append((t0 + t + j + (skew if v else 0), v))
                    lv = v
        self.t = [e[0] for e in self.ed]
        self.end = t0 + len(bits) * bit

    def level(self, t):
        k = bisect.bisect_right(self.t, t) - 1
        return self.idle if k < 0 else self.ed[k][1]


def decode(edges, bit):
    # edges [(t, level)] of a line that idles low -> list of (time, bit). Cells are found from the pulse widths: the
    # first rising edge is the middle of a 1 (a frame starts with ones), then every edge is half a bit or one bit on
    out, mid = [], edges[0][0]
    assert edges[0][1] == 1
    out.append((mid, 1))
    for (t0, _), (t, v) in zip(edges, edges[1:]):
        n = (t - t0) / (bit / 2)
        if abs(n - round(n)) > 0.01 or round(n) not in (1, 2):
            break
        if abs(t - mid - bit) < 0.02 * bit:
            mid = t
            out.append((t, v))
    return out


def parse(bits):
    # bit list that starts with a frame -> IDs; every parity checked
    ids = []
    while len(bits) >= 64:
        f, bits = bits[:64], bits[64:]
        assert f[:9] == [1] * 9 and f[63] == 0, f
        rows = [f[9 + 5 * k:14 + 5 * k] for k in range(11)]
        assert all(sum(r) % 2 == 0 for r in rows[:10]), rows
        assert all(sum(r[c] for r in rows) % 2 == 0 for c in range(4)), rows
        ids.append(int("".join("%X" % int("".join(map(str, r[:4])), 2) for r in rows[:10]), 16))
    return ids
