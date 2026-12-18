# Traffic for the family 12 programs in the sweeps: T6 stress (test_sweep.py) and T5 scenarios (test_bounds.py), as
# f11_sweep.py. Every guard, error paths included.
import os
import sys

from extras_sweep import drive
from harness import ROOT, boot
from f12_models import IrigLine, Psi5Line, psi5_wire, DsLine, spw_wire, DmanLine, BmcLine, ltc_bits_ref, SpdifLine, spdif_slots

sys.path.insert(0, os.path.join(ROOT, "host"))


def line_for(c, m, n, e, **kw):
    drive(c, int(m.end - c.cycle) + n, m.inputs, e, **kw)


def run_irig_tx(img, ph, r):
    c = boot(img, ph)                                    # ELEM_US 20
    e = sorted(img.engines)[0]

    def pps(t, ch):
        return 0x08 | (t % 900 < 100) << 7, 0xFF
    drive(c, 5000, pps, e, [(0, [8, 2]), (1900, [5])], [(2000, 4500)])
    drive(c, 3000, pps, e, [(0, [2, 5, 8])])
    return c


def run_irig_rx(img, ph, r):
    c = boot(img, ph)                                    # ELEM_US 20: 1000 clk per element
    e = sorted(img.engines)[0]
    el = 1000.0
    good = [800] + [200 if i % 10 else 800 for i in range(1, 9)] + [500, 800, 800] + [200, 800]
    drive(c, 50)
    line_for(c, IrigLine(good, el, t0=c.cycle + 200), 100, e, block=[(2000, 4500)])
    line_for(c, IrigLine([800, 800] + [200] * 7, el, t0=c.cycle + 200), 100, e)
    line_for(c, IrigLine([50, 200, (200, 700), 200, (980, 1000), 200, (200, 1500), 200], el, t0=c.cycle + 200), 2600, e)
    frame = [800, 800] + [800 if i % 10 == 9 else 200 for i in range(1, 100)]
    line_for(c, IrigLine(frame + [800, 200, 200], el, t0=c.cycle + 200), 2600, e)
    line_for(c, IrigLine(frame[:-1] + [200, 200, 200], el, t0=c.cycle + 200), 2600, e)
    return c


def run_psi5_tx(img, ph, r):
    c = boot(img, ph)                                    # HALF 20
    e = sorted(img.engines)[0]

    def sync(t, ch):
        return 0x08 | (t % 1500 < 100) << 6, 0xFF
    host = [(k * 900, [r.randrange(256) for _ in range(4)]) for k in range(5)]
    drive(c, 8000, sync, e, host, [(1500, 5000)])
    return c


def run_psi5_rx(img, ph, r):
    c = boot(img, ph)                                    # BIT 40
    e = sorted(img.engines)[0]
    n = 16 if len(img.words) == 31 else 11              # the two swept builds

    def wire():
        return psi5_wire(r.getrandbits(n - 1), n - 1)
    drive(c, 200, lambda t, ch: (0x48, 0xFF), e)        # not idle: the quiet loop repeats
    for frames, kw, block in (([wire(), wire()], {}, [(0, 900)]), ([wire() + [1]], {}, []),
                              ([wire() + [0]], {}, []), ([wire()], {"cut": (0, 9)}, []),
                              ([[0, 1] + wire()[2:]], {}, []), ([wire()], {}, [(200, 1200)])):
        line_for(c, Psi5Line(frames, 40.0, t0=c.cycle + 120, **kw), 200, e, block=block)
    assert {0x101, 0x102} <= {v for _, v in c.host_out[e]}, "good and bad frames both reached"
    return c


def run_spw_tx(img, ph, r):
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    burst = [0] + [r.randrange(256) for _ in range(11)]
    drive(c, 2500, None, e, [(0, burst[:6]), (100, burst[6:]), (900, [0, 1]), (1500, [0, 2, 3])], [(0, 1200)])
    return c


def run_spw_rx(img, ph, r):
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    for bit, block in ((3.0, []), (5.0, [(100, 900)])):
        m = DsLine(spw_wire(["NULL"] * 2 + [r.randrange(256) for _ in range(12)] + ["NULL"]), bit, c.cycle + 40)
        line_for(c, m, 60, e, block=block)
    return c


def run_qspi_smp(img, ph, r):
    c = boot(img, ph)                                    # RDG by hand; SCK uio3, CS uio0
    for k, (T, block) in enumerate(((60, 0), (24, 900), (40, 0))):
        t0 = c.cycle

        def f(t, ch):
            x = t - t0
            ch.sig = ch.sig | 4 if 60 < x < 2200 else ch.sig & ~12
            for e in sorted(img.engines):
                ch.tx_block[e] = e == 1 + k and 100 < x < 100 + block
            sck = int(100 < x < 2200 and x % T < T // 2)
            cs = int(not 40 < x < 2300)
            return 0x08, 0xFF & ~0x09 | sck << 3 | cs | r.getrandbits(1) << 1
        drive(c, 2400, f, sorted(img.engines)[0])
        for e in img.engines:
            c.tx_block[e] = False
    return c


def run_dman_tx(img, ph, r):
    c = boot(img, ph)                                    # BAUD 3125000: HALF 8
    e = sorted(img.engines)[0]
    host = [(0, [r.randrange(256) for _ in range(5)]), (1200, [0x00]), (1290, [0xFF, 0x0F]),
            (2600, [r.randrange(256) for _ in range(3)])]
    drive(c, 4000, None, e, host, [(300, 500)])
    assert sum(v == 0x101 for _, v in c.host_out[e]) >= 3, "frames sent"
    return c


def run_dman_rx(img, ph, r):
    c = boot(img, ph)                                    # BAUD 1250000: BIT 40
    e = sorted(img.engines)[0]

    def data(n):
        return [r.randrange(256) for _ in range(n)]
    drive(c, 200, lambda t, ch: (0x08 | (int(t) // 30 & 1) << 6, 0xFF), e)  # never quiet: the quiet wait repeats
    for frames, kw, block in (([data(3), data(1)], {"gap": 1.6}, [(0, 600)]), ([data(2)], {"drop": (0, 4)}, []),
                              ([data(2)], {"drop": (0, 9)}, []), ([[]], {"level": 1}, []),
                              ([data(4)], {"jitter": lambda k: r.uniform(-9, 9)}, [(300, 900)])):
        line_for(c, DmanLine(frames, 40.0, t0=c.cycle + 120, **kw), 200, e, block=block)
    assert {0x101, 0x102} <= {v for _, v in c.host_out[e]}, "good and bad frames both reached"
    return c


def run_ltc_tx(img, ph, r):
    c = boot(img, ph)                                    # HALF 8
    e = sorted(img.engines)[0]
    host = [(0, [r.randrange(256) for _ in range(10)]), (2000, [0x00, 0xFF]), (2300, [r.randrange(256) for _ in range(3)])]
    drive(c, 3200, None, e, host, [(100, 400)])
    assert sum(v == 0x101 for _, v in c.host_out[e]) >= 2, "streams ended"
    return c


def run_ltc_rx(img, ph, r):
    c = boot(img, ph)                                    # BIT 50
    e = sorted(img.engines)[0]

    def frame():
        return ltc_bits_ref(r.randrange(24), r.randrange(60), r.randrange(60), r.randrange(30), user=r.getrandbits(32))
    bits = frame() + frame() + frame()
    bad = list(bits)
    bad[150] ^= 1                                        # a sync bit: the frame is broken off
    for b, kw, block in ((bits, {}, [(0, 6000)]), (bad, {}, []), (bits, {"gaps": {120: 300}}, []),
                         (bits, {"jitter": lambda k: r.uniform(-5, 5)}, [(2000, 2600)])):
        line_for(c, BmcLine(b, 50.0, t0=c.cycle + 100, **kw), 200, e, block=block)
    assert {0x101, 0x102} <= {v for _, v in c.host_out[e]}, "frames and losses both reached"
    return c


def run_spdif_rx(img, ph, r):
    c = boot(img, ph)                                    # UI 10
    e = sorted(img.engines)[0]

    def subs(n, first=0):
        return [("W" if k % 2 else ("B" if (first + k) % 384 == 0 else "M"), spdif_slots(r.getrandbits(24)))
                for k in range(n)]
    for s, kw, block in ((subs(6), {}, [(0, 900)]), (subs(5, 2), {"cut": (2, 21), "gap": 300.0}, []),
                         (subs(4), {"level": 1, "jitter": lambda k: r.uniform(-1, 1)}, [(400, 1400)])):
        line_for(c, SpdifLine(s, 10.0, t0=c.cycle + 100, **kw), 300, e, block=block)
    drive(c, 300, lambda t, ch: (0x08 | (int(t) // 7 & 1) << 6, 0xFF), e)       # edges, no preambles
    assert 0x102 in {v for _, v in c.host_out[e]}, "lock lost reached"
    return c


RUNS = {"irig_tx": run_irig_tx, "irig_rx": run_irig_rx, "psi5_tx": run_psi5_tx, "psi5_rx": run_psi5_rx,
        "spw_tx": run_spw_tx, "spw_rx": run_spw_rx, "qspi_smp": run_qspi_smp,
        "dman_tx": run_dman_tx, "dman_rx": run_dman_rx, "ltc_tx": run_ltc_tx, "ltc_rx": run_ltc_rx,
        "spdif_rx": run_spdif_rx}
