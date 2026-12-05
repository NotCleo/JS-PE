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


RUNS = {"onewire": run_onewire, "onewire_dev": run_onewire_dev}


def run(name, img, ph, r):
    return RUNS[name](img, ph, r)
