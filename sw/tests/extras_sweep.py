# Traffic for the extras programs in the sweeps: T6 stress (test_sweep.py) and T5 scenarios (test_bounds.py). Each
# function runs one image on the ISS with traffic reaching every guard, error paths included.
import random
from harness import boot


def drive(c, n, line=None, e=0, host=(), block=()):
    # n clk; line(t, chip) -> (ui, uio); host = [(cycle offset, bytes)]; block = [(from, to)] offsets: host not reading
    t0 = c.cycle
    host = sorted(host)
    for k in range(n):
        while host and host[0][0] <= k:
            c.host_in[e] += host.pop(0)[1]
        c.tx_block[e] = any(a <= k < b for a, b in block)
        ui, uio = line(c.cycle + 1 - 1e-6, c) if line else (0x08, 0xFF)
        c.step(ui, uio)
    c.tx_block[e] = False
    return c


def le(*v):
    return [b for x in v for b in (x & 255, x >> 8 & 255)]


def pulls(r, bit, c, p, hold=(5, 60)):
    # open-drain partner on uio[bit]: pulls low now and then with probability p per clk
    st = {"until": 0}

    def low(t):
        if t >= st["until"] and r.random() < p:
            st["until"] = t + r.randint(*hold)
        return t < st["until"]
    return low


def od_line(bit, low, other=0xFF):
    def f(t, c):
        v = 0 if (c.uio_oe >> bit & 1 and not c.uio_out >> bit & 1) or (low and low(t)) else 1
        return 0x08, other & ~(1 << bit) | v << bit
    return f


def run_onewire(img, ph, r):
    c = boot(img, ph)
    t = [0x0A] + le(60, 90, 30, 150)
    host = [(0, t)]
    for k in range(6):
        cmd = [[0] + le(40, 60), [0x08, r.randrange(256)], [0x03, 5], [0x09], [0] + le(70, 40), [0x01, 1]]
        host.append((50 + 20 * k, cmd[k]))
    host.append((9000, [0] + le(40, 60)))
    host.append((11000, [0] + le(40, 60)))
    mode = r.randrange(3)
    low = pulls(r, 4, c, 0.01 if mode else 0.0, (20, 120))
    stuck = (8900, 9600)
    t0 = c.cycle

    def line(t, ch):
        k = t - t0
        l = low(t) or stuck[0] < k < stuck[1] or 10900 < k < 11600
        return od_line(4, lambda _: l)(t, ch)
    drive(c, 14000, line, 0, host, [(2000, 4000)])
    # a clean reset with presence, one without
    t1 = c.cycle

    def pres(t, ch):
        k = t - t1
        return od_line(4, lambda _: 210 < k < 260)(t, ch)
    drive(c, 1200, pres, 0, [(0, [0] + le(40, 60))])
    drive(c, 1200, od_line(4, None), 0, [(0, [0] + le(40, 60))])
    return c


def run_onewire_dev(img, ph, r):
    from extras_models import OwMaster
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    ops = ["reset", ("w", r.randrange(256)), ("r", 2), "reset", ("w", 0)]
    m = OwMaster(ops, 7, False, t0=c.cycle + 100, us=1.0, rstl=480.0, msp=70.0, rsth=480.0)
    host = [(1100, [0xA5, 0x5A]), (200, [0x0F])]
    drive(c, int(m.end - c.cycle) + 100, m.inputs, e, host, [(int(m.end - c.cycle) - 900, 10 ** 6)])
    drive(c, 600, m.inputs, e)
    return c


def run_dht(img, ph, r):
    from extras_models import DhtSensor
    c = boot(img, ph)
    data = [r.randrange(256) for _ in range(5)]
    for k, kw in enumerate((dict(), dict(respond=False), dict(nbits=r.randrange(40)), dict(th0=17.0, th1=60.0, low=20.0))):
        s = DhtSensor(data, us=1.0, **kw)
        drive(c, 7000, s.inputs, 0, [(0, [k])], [(10, 6500)] if k == 3 else [])
    drive(c, 600, lambda t, ch: (0x08, 0xEF), 0, [(0, [9])])         # stuck low
    return c


def run_dht_dev(img, ph, r):
    from extras_models import DhtHost
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    t = c.cycle
    h = DhtHost([t + 60, t + 7000, t + 7900, t + 15000, t + 22500], 7, 1.0)
    h.pulses[2] = (t + 7900, t + 8200)                               # a short low: ignored
    drive(c, 32000, h.inputs, e, [(0, [r.randrange(256) for _ in range(5)]), (6000, [0, 0xFF, 0x5A, 1, 2]),
                                  (14000, [3, 4, 5, 6, 7]), (22000, [8, 9, 10]), (26500, [11]), (27100, [12])])
                                                         # the last read: a short frame, then its rest, late
    return c


def run_dshot(img, ph, r):
    c = boot(img, ph)
    host = [(0, [r.randrange(256), r.randrange(256)]), (50, le(0x82C0, 0xFFF0)), (2000, [3]), (4000, [9])]
    return drive(c, 9000, None, 0, host)


def run_apa102(img, ph, r):
    c = boot(img, ph)
    one = [r.randrange(256) for _ in range(4)]
    host = [(0, [0, 0]), (1500, [2, 0] + one + one), (4000, [40, 0])] + [(4100 + 90 * k, one) for k in range(40)]
    return drive(c, 14000, None, 0, host)


def pin_wave(c, bit, segs, other=0x08):
    # ui_in[bit] follows [(clk, level)] from now; -> line function and total length
    t, ed = c.cycle, []
    for n, v in segs:
        ed.append((t, v))
        t += n

    def f(tt, ch):
        lv = 0
        for a, v in ed:
            if tt >= a:
                lv = v
        return other & ~(1 << bit) | lv << bit, 0xFF
    return f, t - c.cycle


def run_ir_tx(img, ph, r):
    c = boot(img, ph)
    host = [(0, le(2, 1)), (900, le(3, 0)), (1800, le(1, 2)), (1810, le(1, 1))]
    return drive(c, 6000, None, 0, host)


def run_ir_rx(img, ph, r):
    c = boot(img, ph)
    segs = [(100, 1)]
    for k in range(40):                                  # SIL = 2400 clk at 200 kHz: frames, a stuck mark, silences
        segs += [(r.randint(8, 80), 0), (r.randint(8, 80), 1)]
        if k % 9 == 8:
            segs.append((2700, 1))
    segs += [(2700, 0), (100, 1), (30, 0), (2700, 1)]
    f, n = pin_wave(c, 6, segs)
    return drive(c, n + 100, f, 0, (), [(300, 1500), (n - 2900, n - 1200)])


def run_pwm(img, ph, r):
    c = boot(img, ph)
    host = [(100 + 400 * k, le(v)) for k, v in enumerate((500, 0, 0, 1000, 2000, 250, r.randrange(1001), 8, 0, 990))]
    host += [(4300, [7]), (4600, [0])]
    return drive(c, 9000, None, 0, host)


def run_ppm(img, ph, r):
    c = boot(img, ph)
    host = [(0, le(3, 2, 40)), (2000, [5]), (2600, [0])]
    return drive(c, 6000, None, 0, host)


def run_quad(img, ph, r):
    c = boot(img, ph)
    seq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    t, k, ed = c.cycle, 0, []
    for _ in range(400):
        k += r.choice((1, 1, 1, -1))
        if r.random() < 0.02:
            k += 1                                       # both inputs at once
        ed.append((t, seq[k % 4]))
        t += r.choice((8, 24, 40))

    def f(tt, ch):
        v = (0, 0)
        for a, x in ed:
            if tt >= a:
                v = x
        return 0x08 | v[0] << 5 | v[1] << 6, 0xFF
    return drive(c, t - c.cycle, f, 0, [(300 * j, [j]) for j in range(1, 25)], [(2000, 2600)])


def run_quad_gen(img, ph, r):
    c = boot(img, ph)
    host = [(0, [2]), (1500, [0x83]), (3500, [0, 1, 0x81])]
    return drive(c, 8000, None, 0, host)


def run_hcsr04(img, ph, r):
    c = boot(img, ph)                                    # 200 kHz clock, prescale 1: 80 us steps
    segs = [(20, 0)]
    for k in range(30):                                  # echoes around each trigger, some missing or too long
        segs += [(r.randint(5, 60), 0), (r.choice((0, 3, 20, 200, 700)), 1), (r.randint(30, 150), 0)]
    segs += [(900, 0), (9600, 1), (900, 0), (9600, 1), (900, 0)]       # longer than ECHOMAX
    f, n = pin_wave(c, 6, segs)
    return drive(c, n, f, 0, [(150 * k, [k]) for k in range(60)], [(2000, 2300)])


def run_hcsr04_dev(img, ph, r):
    c = boot(img, ph)
    segs = [(20, 0)]
    for k in range(40):
        segs += [(r.choice((1, 3, 6, 30)), 1), (r.randint(20, 400), 0)]
    f, n = pin_wave(c, 5, segs)
    return drive(c, n + 300, f, 0, [(0, le(3)), (900, le(0)), (1500, le(40)), (3000, le(1))])


DTE = 187500 * 416.667e-6                                 # DALI at 187.5 kHz: TE = 78 clk


def run_dali(img, ph, r):
    from extras_models import DaliSlave, dali_edges
    c = boot(img, ph)
    cut = dali_edges(0xA5, 8, 0, 1.0)[:7]
    replies = [None, (0x5A, 9, 1.0), ("raw", 12, cut + [(cut[-1][0] + 0.6, 1)]),
               ("raw", 12, dali_edges(0x1234, 16, 0, 1.0)), ("raw", 12, [(0, 0), (40, 1)]),
               ("raw", 8, [(0, 0), (1.0, 1)]), (r.randrange(256), 7, 1.08), ("raw", 10, [(0, 0), (6, 1)])]
    s = DaliSlave(replies, DTE)
    stuck = (62000, 66000)

    def f(t, ch):
        bus = s.feed(t, ch)
        if stuck[0] <= t < stuck[1]:
            bus = 0
        return 0x08 | bus << 6, 0xFF
    host = [(100 + 8000 * k, [r.randrange(256), r.randrange(256)]) for k in range(10)]
    return drive(c, 82000, f, 0, host, [(15000, 19000)])


def run_dali_gear(img, ph, r):
    from extras_models import dali_edges, Wave
    c = boot(img, ph)
    t, ed = c.cycle + 300, []
    for k in range(14):
        kind = (0, 0, 1, 0, 2, 0, 3, 0)[k % 8]
        if kind == 0:
            ed += dali_edges(r.getrandbits(16), 16, t, DTE * r.choice((0.92, 1.0, 1.08)))
        elif kind == 1:
            ed += dali_edges(r.getrandbits(8), r.choice((8, 20)), t, DTE)
        elif kind == 2:
            ed += [(t, 0), (t + r.randint(3, 40) * DTE, 1)]
        else:
            part = dali_edges(0xBEEF, 16, t, DTE)[:r.randint(3, 12)]
            ed += part + [(part[-1][0] + 0.7 * DTE, 1)]
        t = ed[-1][0] + r.choice((8, 24, 40)) * DTE
    w = Wave(ed, 1)

    def f(tt, ch):
        return 0x08 | (w(tt) & (ch.uo >> 7 & 1)) << 5, 0xFF
    host = [(r.randrange(100, 60000), [r.randrange(256)]) for k in range(30)]
    return drive(c, int(t - c.cycle) + 3000, f, 0, host, [(9000, 15000)])


def run_cec_init(img, ph, r, total=62000):
    from extras_models import CecWatch, drives_low
    c = boot(img, ph)                                    # 60 kHz clock: 60 steps per ms
    m = CecWatch(60.0, addr=4, nack_block=r.choice((None, 1)))
    st = {"pull": False, "burst": 0}

    def f(t, ch):
        if t > 14000 and r.random() < 0.0006:
            st["burst"] = t + r.randint(5, 1500)         # another device holds the line
        line = not (drives_low(ch, 4) or st["pull"] or t < st["burst"] or 16000 <= t < 36000)
        st["pull"] = m.step(t, int(line))
        return 0x08, 0xFF if line and not st["pull"] else 0xEF
    host = []
    for k in range(40):
        head = r.choice((0x04, 0x0F, 0x05))
        blocks = [head] + [r.getrandbits(8) for _ in range(r.randrange(3))]
        w = []
        for n, d in enumerate(blocks):
            v = d << 2 | (n == len(blocks) - 1) << 1 | (head & 15 == 15) | ((0x8000 if r.random() < 0.9 else 0) if n == 0 else 0)
            w += le(v | (0x4000 if n == 0 and k % 3 == 0 else 0))
        host.append((100 + 1500 * k, w))
    return drive(c, total, f, 0, host, [(8000, 11000)])


def run_cec_fol(img, ph, r):
    from extras_models import CecInit, drives_low, Wave
    c = boot(img, ph)
    ms, t, ds = 60.0, c.cycle + 100.0, []
    for k in range(10):
        d = CecInit([r.choice((0x04, 0x0F, 0x15))] + [r.getrandbits(8) for _ in range(r.randrange(3))], t, ms,
                    gap=r.choice((0.0, 0.3)))
        if k % 4 == 1:
            d.lows = d.lows[:r.randint(1, len(d.lows) - 1)]
        if k % 5 == 2:
            d.lows = [(t, t + 2.0 * ms)] + d.lows        # a short low before the start bit
        ds.append(d)
        t = d.lows[-1][1] + r.choice((5.0, 8.0)) * ms

    w = Wave([x for d in ds for a, b in d.lows for x in ((a, 0), (b, 1))], 1)

    def f(tt, ch):
        line = w(tt) and not drives_low(ch, 7)
        return 0x08, 0xFF if line else 0x7F
    return drive(c, int(t - c.cycle), f, 0, (), [(3000, 9000)])


def run_sent_rx(img, ph, r):
    from extras_models import sent_edges, sent_ref_crc, Wave
    c = boot(img, ph)                                    # 8 MHz: 24 clk per tick
    frames = []
    for k in range(14):
        d = [r.randrange(16) for _ in range(6)]
        n = [r.randrange(16)] + d + [sent_ref_crc(d) ^ (3 if k % 5 == 1 else 0)]
        if k % 6 == 2:
            n[r.randrange(8)] = r.choice((20, 40, 44))   # a long nibble, or one that looks like a sync
        if k % 7 == 3:
            n = n[:r.randrange(1, 7)]
        frames.append((n, r.choice((None, 12, 60, 200)), r.choice((0.9, 1.0, 1.1))))
    ed, end = sent_edges(frames, c.cycle + 50.5, 3.0, r, 0.1, us=8.0)
    w = Wave(ed, 1)
    return drive(c, int(end - c.cycle) + 300, lambda t, ch: (0x08 | w(t) << 6, 0xFF), 0, (), [(4000, 7000)])


def run_sent_tx(img, ph, r):
    c = boot(img, ph)                                    # TICK 2 us: 100 clk
    host = [(100, [r.randrange(16) for _ in range(7)]), (200, [r.randrange(16) for _ in range(4)]),
            (42000, [r.randrange(16) for _ in range(10)]), (72000, [r.randrange(16) for _ in range(14)])]
    return drive(c, 104000, None, 0, host)


def run_wiegand_tx(img, ph, r):
    c = boot(img, ph)                                    # 1 MHz, interval 100 us
    host = [(100, [0, 26, 1, 2, 3, 64]), (6000, [8, 0xA5, 1, 0x80]), (9000, [34]), (10500, [1, 2]),
            (13000, [3, 4, 5]), (17000, [9, 0xFF, 0x80])]
    return drive(c, 22000, None, 0, host, [(2500, 4500)])


def run_wiegand_rx(img, ph, r):
    from extras_models import Wave
    c = boot(img, ph)                                    # 1 MHz, END_US 400
    t, d = c.cycle + 100, [[], []]
    for k in range(16):
        n = r.choice((1, 7, 8, 9, 26))
        for i in range(n):
            b, w = r.randrange(2), r.choice((10, 30, 60))
            d[b] += [(t, 0), (t + w, 1)]
            t += w + r.choice((60, 90, 150))
        if k % 5 == 2:                                   # both lines
            d[0] += [(t, 0), (t + 30, 1)]
            d[1] += [(t, 0), (t + 30, 1)]
            t += 100
        if k % 4 == 3:                                   # one line stuck
            b = r.randrange(2)
            d[b] += [(t, 0), (t + 900, 1)]
            t += 950
        t += r.choice((200, 600, 900))
    w0, w1 = Wave(sorted(d[0]), 1), Wave(sorted(d[1]), 1)
    return drive(c, int(t - c.cycle) + 600, lambda tt, ch: (0x08 | w0(tt) << 5 | w1(tt) << 6, 0xFF), 0, (),
                 [(2000, 4000), (6000, 16000)])          # the long window: end-of-frame reports find the FIFO full


def run_i2s(img, ph, r):
    c = boot(img, ph)
    st = {"sd": 0}

    def f(t, ch):
        if r.random() < 0.05:
            st["sd"] ^= 1
        return 0x08 | st["sd"] << 6, 0xFF
    host = [(100 + 700 * k, [r.getrandbits(8) for _ in range(r.choice((2, 4, 4, 4, 6)))]) for k in range(14)]
    host += [(12000 + 1500 * k, [r.getrandbits(8) for _ in range(4)]) for k in range(4)]
    return drive(c, 19000, f, 0, host, [(3000, 5000)])


RUNS = {"i2s": run_i2s, "wiegand_tx": run_wiegand_tx, "wiegand_rx": run_wiegand_rx, "sent_rx": run_sent_rx, "sent_tx": run_sent_tx, "cec_init": run_cec_init, "cec_fol": run_cec_fol, "dali": run_dali, "dali_gear": run_dali_gear, "hcsr04": run_hcsr04, "hcsr04_dev": run_hcsr04_dev, "ir_tx": run_ir_tx, "ir_rx": run_ir_rx, "pwm": run_pwm, "ppm": run_ppm, "quad": run_quad,
        "quad_gen": run_quad_gen, "apa102": run_apa102, "dshot": run_dshot, "onewire": run_onewire, "onewire_dev": run_onewire_dev, "dht": run_dht, "dht_dev": run_dht_dev}


def run(name, img, ph, r):
    return RUNS[name](img, ph, r)
