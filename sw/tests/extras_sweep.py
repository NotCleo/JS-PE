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
    h = DhtHost([t + 60, t + 7000, t + 7900, t + 15000], 7, 1.0)
    h.pulses[2] = (t + 7900, t + 8200)                               # a short low: ignored
    drive(c, 22000, h.inputs, e, [(0, [r.randrange(256) for _ in range(5)]), (6000, [0, 0xFF, 0x5A, 1, 2]),
                                  (14000, [3, 4, 5, 6, 7])])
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


RUNS = {"apa102": run_apa102, "dshot": run_dshot, "onewire": run_onewire, "onewire_dev": run_onewire_dev, "dht": run_dht, "dht_dev": run_dht_dev}


def run(name, img, ph, r):
    return RUNS[name](img, ph, r)
