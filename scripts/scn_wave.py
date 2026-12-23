# Measures over one recording of scn_rec.py (docs/spec/cycles_design.md 5). Time base: clock edge T; an input is sampled
# at T, an output changes at T. A measure returns (least, most, samples) in clocks, or None without a sample.
import bisect, pickle


class Rec:
    def __init__(self, path):
        self.r = pickle.load(open(path, "rb")) if isinstance(path, str) else path
        self.t = [p[0] + 1 for p in self.r["pads"]]
        self.run, self.end = (self.r.get("t_run") or 0) + 1, self.r["end"]
        self.memo = {}

    def value(self, p, s):
        # uoN, uiN, uioN = level on the pad (the chip's when it drives), oeN = the chip drives uio N, a leading ! inverts
        if s[0] == "!":
            return 1 - self.value(p, s[1:])
        if s.startswith("uio"):
            b = int(s[3:])
            return p[4 if p[5] >> b & 1 else 2] >> b & 1
        k = {"ui": 1, "uo": 3, "oe": 5}[s[:2]]
        return p[k] >> int(s[2:]) & 1

    def wave(self, s):
        # [(T, level)] changes, the first entry = the level at the start
        if s not in self.memo:
            out = []
            for t, p in zip(self.t, self.r["pads"]):
                v = self.value(p, s)
                if not out or out[-1][1] != v:
                    out.append((t, v))
            self.memo[s] = out
        return self.memo[s]

    def edges(self, s, pol="b", t0=None):
        t0 = self.run if t0 is None else t0
        return [t for t, v in self.wave(s)[1:] if t >= t0 and (pol == "b" or v == (pol == "r"))]

    def active(self, s):
        # edges of a line that idles high, from its first fall (not the rise when the pad is switched on)
        f = self.edges(s, "f")
        return [t for t in self.edges(s) if f and t >= f[0]]

    def at(self, s, t):
        w = self.wave(s)
        return w[max(0, bisect.bisect_right(w, (t, 2)) - 1)][1]

    def host(self, way, e=None, evt=None):
        # bytes at the host side of a FIFO: way "in" (host to chip) or "out"; evt True: events only, False: data only
        return [t + 1 for t, w, g, v in self.r["host"] if w == way and (e is None or g == e)
                and (evt is None or bool(v & 0x100) == evt) and t + 1 >= self.run]

    def vals(self, way, e):
        return [(t + 1, v) for t, w, g, v in self.r["host"] if w == way and g == e]


def span(v):
    v = list(v)
    return (min(v), max(v), len(v)) if v else None


def steps(ts, top=None):
    return [b - a for a, b in zip(ts, ts[1:]) if top is None or b - a <= top]


def period(ts, slack=1.6):
    # intervals of a clock that also pauses: those up to slack x the shortest
    d = steps(ts)
    return span(x for x in d if x <= slack * min(d)) if d else None


def lat(src, dst, top=None):
    # each source event to the first destination event after it and before the next source
    out = []
    for k, t in enumerate(src):
        j = bisect.bisect_right(dst, t)
        if j < len(dst) and (k + 1 == len(src) or dst[j] <= src[k + 1]) and (top is None or dst[j] - t <= top):
            out.append(dst[j] - t)
    return span(out)


def bursts(ts, gap):
    # groups of events closer than gap: [(first, last)]
    out = []
    for t in ts:
        if out and t - out[-1][1] <= gap:
            out[-1][1] = t
        else:
            out.append([t, t])
    return [tuple(b) for b in out]


def lens(bs):
    return span(b - a for a, b in bs if b > a)       # a single edge (pad switched on) is no burst


def gaps(bs):
    bs = [b for b in bs if b[1] > b[0]]
    return span(c - b for (_, b), (c, _) in zip(bs, bs[1:]))


def since(dst, src, top=None, same=False):
    # each destination event to the last source event before it (same: or on the same clock)
    out = []
    for t in dst:
        j = (bisect.bisect_right if same else bisect.bisect_left)(src, t)
        if j and (top is None or t - src[j - 1] <= top):
            out.append(t - src[j - 1])
    return span(out)


def pulses(w, v, top=None):
    # widths of the level v in a wave
    return span(b - a for (a, x), (b, _) in zip(w[1:], w[2:]) if x == v and (top is None or b - a <= top))


def frames(falls, length):
    # frame starts: a falling edge at least `length` after the last start
    out = []
    for t in falls:
        if not out or t >= out[-1] + length:
            out.append(t)
    return out


def fresh(src, busy, quiet):
    # source events with no `busy` event in the `quiet` clocks before them: the engine was idle
    return [t for t in src if not any(t - quiet < b <= t for b in busy)]


def chunks(ts, n, wins):
    # spacing of every n-th event inside each window (a, b): word to word
    out = []
    for a, b in wins:
        x = [t for t in ts if a <= t <= b][::n]
        out += steps(x)
    return span(out)


def windows(w, v=0):
    # [(start, end)] of the level v
    return [(a, b) for (a, x), (b, _) in zip(w[1:], w[2:]) if x == v]
