# tdm (pool row 15): bus partner for tdm.s, written from the TDM / DSP-mode-A wire format (tdm_design.md), not from the
# program: a receiver that decodes the BCLK / FS / SD pads, and a master that drives them with its own clock.
import bisect

SLOTS, BITS = 8, 16


class Sink:
    # samples (bclk, fs, sd) levels once per clk; step() returns nothing, frames() decodes
    def __init__(self):
        self.prev = None
        self.rises, self.falls, self.viol = [], [], []
        self.sd_t = self.fs_t = -10 ** 9

    def step(self, t, bclk, fs, sd):
        if self.prev is not None:
            pb, pf, ps = self.prev
            if fs != pf:
                self.fs_t = t
            if sd != ps:
                self.sd_t = t
            if bclk and not pb:
                self.rises.append((t, fs, sd, t - max(self.sd_t, self.fs_t)))
            if pb and not bclk:
                self.falls.append(t)
            if bclk and pb and (fs != pf or sd != ps):
                self.viol.append((t, "FS or SD changed while BCLK is high"))
        self.prev = (bclk, fs, sd)

    def frames(self):
        # a frame starts one BCLK after FS is first sampled high; returns complete frames of 8 samples
        out, pf, start = [], 0, None
        r = self.rises
        for k, (t, fs, sd, _) in enumerate(r):
            if fs and not pf:
                if start is not None:
                    assert k + 1 - start == SLOTS * BITS, "frame of %d bits at %d" % (k + 1 - start, t)
                    b = [x[2] for x in r[start:k + 1]]
                    out.append([int("".join(map(str, b[16 * s:16 * s + 16])), 2) for s in range(SLOTS)])
                start = k + 1
            pf = fs
        return out

    def setup(self):
        return min(x[3] for x in self.rises)

    def halves(self):
        # the rise before the first falling edge is the pad being enabled by the loader
        ev = sorted([x[0] for x in self.rises if x[0] > self.falls[0]] + self.falls)
        return [b - a for a, b in zip(ev, ev[1:])]


class Master:
    # edge list of a bus master: frames of 8 samples, MSB first, FS `fslen` bits long starting one bit before slot 1;
    # drop = {frame index: bits left out at its end} makes short frames
    def __init__(self, frames, half, t0, fslen=1, drop={}):
        bits, fs = [0], [1]
        for n, f in enumerate(frames):
            b = [s >> (15 - i) & 1 for s in f for i in range(16)]
            b = b[:len(b) - drop.get(n, 0)]
            bits += b
            fs += [0] * (len(b) - 1) + [1]
        for k in [i for i, v in enumerate(fs) if v]:
            for j in range(1, fslen):
                if k + j < len(fs):
                    fs[k + j] = 1
        self.t = [t0 + 2 * half * k for k in range(len(bits))]           # falling edge = start of a bit
        self.bits, self.fs, self.half, self.t0 = bits, fs, half, t0
        self.end = t0 + 2 * half * len(bits)

    def level(self, t):
        # (bclk, fs, sd) at time t; BCLK idles high
        k = bisect.bisect_right(self.t, t) - 1
        if k < 0:
            return 1, 0, 0
        if t >= self.end:
            return 1, self.fs[-1], self.bits[-1]
        return int(t >= self.t[k] + self.half), self.fs[k], self.bits[k]
