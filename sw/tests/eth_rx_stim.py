# 10BASE-T RX kit: line stimulus, golden frames, reference decoder (docs/spec/eth_rx_kit.md). Times in ns.
# No harness import (a cocotb run must not put sw/tests ahead of test/ on sys.path).
import bisect
import collections
import random
import zlib
from collections import namedtuple

BIT = 100.0
NLP_PERIOD = 16e6
IFG = 9600.0

Expected = namedtuple("Expected", "data length crc_ok align runt trunc")
RxFrame = namedtuple("RxFrame", "data length crc_ok align runt trunc dribble t_start t_end")


def fcs(data):
    return zlib.crc32(data).to_bytes(4, "little")


def fcs_ok(frame):
    return len(frame) >= 4 and fcs(frame[:-4]) == frame[-4:]


def result(frame, dribble=0, max_len=None):
    ok = fcs_ok(frame)
    trunc = max_len is not None and len(frame) > max_len
    return Expected(frame[:max_len] if trunc else frame, len(frame), ok, bool(dribble) and not ok, len(frame) < 64, trunc)


# --- golden frames (all include the FCS) ---

MAC_A = bytes.fromhex("020000000001")
MAC_B = bytes.fromhex("020000000002")
IP_A = bytes([192, 168, 1, 10])
IP_B = bytes([192, 168, 1, 20])
BCAST = b"\xff" * 6


def eth_frame(dst, src, etype, payload, pad=True):
    body = dst + src + etype.to_bytes(2, "big") + payload
    if pad:
        body = body.ljust(60, b"\0")
    return body + fcs(body)


def arp(op, sha, spa, tha, tpa, dst):
    p = bytes.fromhex("000108000604") + op.to_bytes(2, "big") + sha + spa + tha + tpa
    return eth_frame(dst, sha, 0x0806, p)


def arp_request():
    return arp(1, MAC_A, IP_A, bytes(6), IP_B, BCAST)


def arp_reply():
    return arp(2, MAC_B, IP_B, MAC_A, IP_A, MAC_A)


def inet_sum(b):
    s = sum(int.from_bytes(b[i:i + 2].ljust(2, b"\0"), "big") for i in range(0, len(b), 2))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return 0xFFFF - s


def udp_frame(payload=b"cleo 10BASE-T", sport=4000, dport=5000):
    ulen = 8 + len(payload)
    ip = bytearray(bytes.fromhex("4500") + (20 + ulen).to_bytes(2, "big") + bytes.fromhex("000100004011") + bytes(2)
                   + IP_A + IP_B)
    ip[10:12] = inet_sum(ip).to_bytes(2, "big")
    udp = sport.to_bytes(2, "big") + dport.to_bytes(2, "big") + ulen.to_bytes(2, "big")
    pseudo = IP_A + IP_B + b"\0\x11" + ulen.to_bytes(2, "big")
    ck = inet_sum(pseudo + udp + bytes(2) + payload) or 0xFFFF
    return eth_frame(MAC_B, MAC_A, 0x0800, bytes(ip) + udp + ck.to_bytes(2, "big") + payload)


def sized_frame(n, seed=1):
    # exactly n bytes incl. FCS, local experimental ethertype, random payload; n < 64 gives a runt with a good FCS
    r = random.Random(seed)
    body = (MAC_B + MAC_A + b"\x88\xb5" + bytes(r.randrange(256) for _ in range(max(n - 18, 0))))[:n - 4]
    return body + fcs(body)


def corrupt(frame, bit=None):
    b = bytearray(frame)
    k = 8 * len(b) // 2 if bit is None else bit
    b[k // 8] ^= 1 << (k % 8)
    return bytes(b)


def golden():
    # name -> (frame, dribble bits)
    return {
        "arp_request": (arp_request(), 0),
        "arp_reply": (arp_reply(), 0),
        "udp": (udp_frame(), 0),
        "min64": (sized_frame(64), 0),
        "max1518": (sized_frame(1518), 0),
        "long2100": (sized_frame(2100), 0),
        "bad_crc": (corrupt(sized_frame(64, 2)), 0),
        "runt32": (sized_frame(32), 0),
        "dribble1": (sized_frame(64, 3), 1),
        "dribble7": (sized_frame(64, 4), 7),
        "misaligned": (corrupt(sized_frame(64, 5)), 4),
    }


# --- line ---

class Wave:
    # RXD as transitions [(t_ns, level)]; level 0 before the first
    def __init__(self, edges, end):
        self.edges, self.end = edges, end
        self.times = [t for t, _ in edges]

    def level(self, t):
        i = bisect.bisect_right(self.times, t)
        return self.edges[i - 1][1] if i else 0

    def samples(self, step, phase=0.0):
        # level at phase + k * step up to the end (step = clk period, or half of it for both edges)
        out, i, cur, k, n = [], 0, 0, 0, len(self.edges)
        while phase + k * step <= self.end:
            t = phase + k * step
            while i < n and self.times[i] <= t:
                cur = self.edges[i][1]
                i += 1
            out.append(cur)
            k += 1
        return out


def from_samples(s, step, phase=0.0):
    edges, cur = [], 0
    for k, x in enumerate(s):
        if x != cur:
            edges.append((phase + k * step, x))
            cur = x
    return Wave(edges, phase + len(s) * step)


class Line:
    # ppm: TX clock error (+ = slow). jitter: each edge moved by up to +-jitter ns, pattern "uniform" or "alt".
    # dcd: duty-cycle distortion, rising edges dcd / 2 ns late and falling edges dcd / 2 ns early
    def __init__(self, ppm=0.0, jitter=0.0, pattern="uniform", seed=0, start=2000.0, max_len=None, dcd=0.0):
        self.k = 1 + ppm * 1e-6
        self.dcd = dcd
        self.jitter, self.pattern, self.max_len = jitter, pattern, max_len
        self.rnd = random.Random(seed)
        self.t = start
        self.edges, self.glitches, self.expected, self.spans = [], [], [], []
        self.n = 0

    def _edge(self, t, level):
        j = 0.0
        if self.jitter:
            j = self.rnd.uniform(-self.jitter, self.jitter) if self.pattern == "uniform" else \
                (self.jitter if self.n % 2 else -self.jitter)
        self.n += 1
        self.edges.append((t + j + (self.dcd / 2 if level else -self.dcd / 2), level))

    def _drive(self, halves):
        # halves: (level, duration); the line returns to 0 after the last
        cur = 0
        for lv, d in halves:
            if lv != cur:
                self._edge(self.t, lv)
                cur = lv
            self.t += d * self.k
        if cur:
            self._edge(self.t, 0)

    def frame(self, data, dribble=0, pre_bits=64, tp_idl=300.0, gap=IFG, expect=True):
        # pre_bits: preamble + SFD bits sent (64 = all; fewer = leading bits lost); returns (t_start, t_end)
        bits = ([1, 0] * 31 + [1, 1])[64 - pre_bits:]
        bits += [x >> i & 1 for x in data for i in range(8)]
        bits += [self.rnd.randrange(2) for _ in range(dribble)]
        halves = [(lv, BIT / 2) for b in bits for lv in (1 - b, b)]
        t0 = self.t
        self._drive(halves + [(1, tp_idl)])
        span = (t0, self.t)
        self.spans.append(span)
        if expect:
            self.expected.append(result(data, dribble, self.max_len))
        self.t += gap
        return span

    def nlp(self, width=100.0, gap=IFG):
        self._drive([(1, width)])
        self.t += gap

    def idle(self, ns, nlp_every=None):
        end = self.t + ns
        while nlp_every and self.t + nlp_every < end:
            self.t += nlp_every
            self._drive([(1, 100.0)])
        self.t = max(self.t, end)

    def glitch(self, at, width):
        # RXD inverted during [at, at + width)
        self.glitches.append((at, at + width))
        self.t = max(self.t, at + width)

    def wave(self, tail=2000.0):
        base = Wave(sorted(self.edges), 0)
        flips = sorted(x for g in self.glitches for x in g)
        edges, cur = [], 0
        for t in sorted(set(base.times) | set(flips)):
            v = base.level(t) ^ (bisect.bisect_right(flips, t) & 1 if flips else 0)
            if v != cur:
                edges.append((t, v))
                cur = v
        return Wave(edges, max(self.t, edges[-1][0] if edges else 0) + tail)


def golden_line(names=None, gap=IFG, nlp=True, **kw):
    # the golden frames in order, an NLP in every gap
    g = golden()
    line = Line(**kw)
    for name in names or g:
        if nlp:
            line.nlp(gap=gap)
        data, dribble = g[name]
        line.frame(data, dribble, gap=gap)
    return line


# --- reference decoder ---

def deglitch(edges, min_pulse):
    out = []
    for t, v in edges:
        if out and t - out[-1][0] < min_pulse:
            out.pop()
        elif not out or out[-1][1] != v:
            out.append((t, v))
    return out


def decode(wave, max_len=None, min_pulse=15.0, min_run=16, window=32):
    # list of RxFrame. Bit clock = mean phase of the last `window` edges on the half-bit grid (boundary edges too, so
    # one-sided jitter does not bias it). Carrier: min_run edges one bit apart with alternating level; then an edge
    # < 3/4 bit after the last mid-bit point is a bit boundary, up to 3/2 bit it is the next bit, later: end
    half = BIT / 2
    frames, phase = [], collections.deque(maxlen=window)
    run, h, locked, bits, prev, last, t0 = 0, 0, False, None, 0, None, 0.0

    def grid():
        return sum(phase) / len(phase) + h * half

    def close():
        if bits is not None and len(bits) >= 8:
            data = bytes(sum(bits[i + k] << k for k in range(8)) for i in range(0, len(bits) // 8 * 8, 8))
            frames.append(RxFrame(*result(data, len(bits) % 8, max_len), len(bits) % 8, t0, grid()))

    for t, v in deglitch(wave.edges, min_pulse):
        if locked:
            dt = t - grid()
            if dt < 0.75 * BIT:
                phase.append(t - (h + 1) * half)
                continue
            if dt <= 1.5 * BIT:
                h += 2
                phase.append(t - h * half)
                if bits is not None:
                    bits.append(v)
                elif v == 1 and prev == 1:
                    bits = []
                elif v == 0 and prev == 0:
                    locked, last = False, None
                prev = v
                continue
            close()
            locked, bits, last = False, None, None
        if last is not None and 0.7 * BIT <= t - last[0] <= 1.35 * BIT and v != last[1]:
            run, h = run + 1, h + 2
        else:
            run, h, t0 = 1, 0, t
            phase.clear()
        phase.append(t - h * half)
        last = (t, v)
        if run >= min_run:
            locked, prev = True, v
    if locked:
        close()
    return frames


def status_word(e, len_bits=11):
    # receiver status word (RX block spec, eth_rx.md 4): L saturates at 2^len_bits - 1
    n = min(e.length, (1 << len_bits) - 1)
    return 0x8000 | e.runt << 14 | e.trunc << 13 | e.align << 12 | e.crc_ok << 11 | n


def pairs(wave, clk_ns=25.0, phase=0.0):
    # per clock (falling-edge sample, rising-edge sample) at phase + k * clk_ns + clk_ns / 2 and + clk_ns
    s = wave.samples(clk_ns / 2, phase)
    return [(s[2 * k + 1], s[2 * k + 2]) for k in range((len(s) - 1) // 2)]


def ring_expect(expected, ns, freed=None):
    # RX slot ring of ns slots, host frees: freed[i] = slots freed before frame i opens its slot (default none);
    # -> (frames stored in order, RXDROP count). A frame without a free slot is dropped whole (eth_rx.md 4)
    free, kept, drops = ns, [], 0
    for i, e in enumerate(expected):
        free = min(ns, free + (freed[i] if freed else 0))
        if free:
            free -= 1
            kept.append(e)
        else:
            drops += 1
    return kept, drops


def check_lossy(got, line):
    # glitched line: frames overlapping a glitch may be missing or rejected, never accepted with wrong bytes;
    # every frame clear of the glitches arrives intact and in order; short bad-CRC fragments are tolerated
    out, hit = [], [any(a < g1 and g0 < b for g0, g1 in line.glitches) for a, b in line.spans]
    good = {bytes(e.data) for e in line.expected}
    for g in got:
        if g.crc_ok and bytes(g.data) not in good:
            out.append("accepted wrong bytes: %d B %s.." % (len(g.data), bytes(g.data)[:8].hex()))
    want = [e for e, h in zip(line.expected, hit) if not h]
    seq = [g for g in got if g.crc_ok]
    it = iter(seq)
    for e in want:
        if not any(bytes(g.data) == bytes(e.data) for g in it):
            out.append("missing clean frame %d B %s.." % (len(e.data), bytes(e.data)[:8].hex()))
    return out


def check(got, expected, fields=Expected._fields):
    # mismatches between received frames (any objects with those attributes) and Line.expected; [] = pass
    out = []
    if len(got) != len(expected):
        out.append("frame count %d, expected %d" % (len(got), len(expected)))
    for i, (g, e) in enumerate(zip(got, expected)):
        for f in fields:
            if getattr(g, f) != getattr(e, f):
                a, b = getattr(g, f), getattr(e, f)
                if f == "data":
                    a, b = "%d B %s.." % (len(a), a[:8].hex()), "%d B %s.." % (len(b), b[:8].hex())
                out.append("frame %d %s: %s, expected %s" % (i, f, a, b))
    return out
