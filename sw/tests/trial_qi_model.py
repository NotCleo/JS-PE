# qi (pool row 4): partner models written from the Qi 1.x low-power specification, part 1, "Communications interface"
# (bit, byte and packet encoding; qi_design.md), not from the program: a packet signal and a decoder by pulse widths.
import bisect


def packet_bits(payload, preamble=11):
    # payload = header + message; every byte: start 0, b0..b7, odd parity, stop 1; checksum = XOR of the payload
    chk = 0
    for v in payload:
        chk ^= v
    bits = [1] * preamble
    for v in payload + [chk]:
        d = [v >> i & 1 for i in range(8)]
        bits += [0] + d + [1 - sum(d) % 2, 1]
    return bits


class Signal:
    # line levels of bit streams sent one after the other; a bit starts with an edge, a 1 has another one in its middle
    def __init__(self, level=0):
        self.t, self.v, self.lv, self.end = [], [], level, 0.0
        self.first = level

    def edge(self, t):
        self.lv ^= 1
        self.t.append(t)
        self.v.append(self.lv)

    def add(self, bits, bit, t0, r=None, jitter=0, close=True, drop_edge=()):
        n = 0
        for k, b in enumerate(bits):
            for at in (k, k + 0.5)[:1 + b]:
                if n not in drop_edge:
                    self.edge(t0 + at * bit + (r.uniform(-jitter, jitter) if jitter else 0))
                n += 1
        self.end = t0 + len(bits) * bit
        if close:
            self.edge(self.end)
        return self

    def level(self, t):
        k = bisect.bisect_right(self.t, t) - 1
        return self.first if k < 0 else self.v[k]


def decode(times, bit, tol=0.04):
    # edge times -> packets (payload without the checksum, checked); widths must be 1/2 or 1 bit within `tol`
    groups, cur = [], []
    for t in times:
        if cur and t - cur[-1] > 1.5 * bit:
            groups.append(cur)
            cur = []
        cur.append(t)
    groups.append(cur)
    out = []
    for g in groups:
        w = [(b - a) / bit for a, b in zip(g, g[1:])]
        bits, k = [], 0
        while k < len(w):
            if abs(w[k] - 1) < tol:
                bits.append(0)
                k += 1
            else:
                assert k + 1 < len(w) and abs(w[k] - 0.5) < tol and abs(w[k + 1] - 0.5) < tol, (k, w[k:k + 2])
                bits.append(1)
                k += 2
        if not bits:
            continue                                                  # the lone edge back to the idle level
        n = bits.index(0)
        assert 11 <= n <= 25, "preamble of %d bits" % n
        bits, data = bits[n:], []
        assert len(bits) % 11 == 0, len(bits)
        for i in range(0, len(bits), 11):
            c = bits[i:i + 11]
            assert c[0] == 0 and c[10] == 1 and sum(c[1:10]) % 2 == 1, c
            data.append(sum(b << j for j, b in enumerate(c[1:9])))
        x = 0
        for v in data:
            x ^= v
        assert x == 0 and len(data) >= 3, data
        out.append(data[:-1])
    return out
