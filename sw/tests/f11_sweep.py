# Traffic for the family 11 programs in the sweeps: T6 stress (test_sweep.py) and T5 scenarios (test_bounds.py), as
# extras_sweep.py. Every guard, error paths included.
from extras_sweep import drive, le
from harness import boot
from f11_models import Hx711, HxMaster


def run_hx711(img, ph, r):
    c = boot(img, ph)                                    # 1 MHz clock build
    m = Hx711([r.randrange(1 << 24) for _ in range(12)], us=1.0, t2=0.0, conv=100.0, settle=300.0)
    drive(c, 5000, m.inputs, 0, [(0, [1, 2]), (2500, [3, 0]), (3800, [1])], [(100, 900)])
    m.stuck = True
    drive(c, 1500, m.inputs, 0, [(0, [1])], [(0, 900)])
    m.stuck, m.present, m.dout = False, False, 1
    drive(c, 3000, m.inputs, 0, [(0, [2, 9])], [(1900, 2300)])
    return c


def run_hx711_dev(img, ph, r):
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    t = c.cycle
    m = HxMaster([25, 27, "down", 26, 9, 25, 25, "down", 26], us=1.0, hi=10, lo=10, hold=90.0, gap=90.0, t0=t + 100)
    host = [(0, [r.randrange(256) for _ in range(3)])] + [(700 * k, [r.randrange(256) for _ in range(3)])
                                                         for k in range(1, 9)]
    drive(c, 8000, m.inputs, e, host, [(500, 900), (1500, 2100)])
    t1 = c.cycle

    def tail(tt, ch):                                    # a power-down right behind the clocks of a frame
        k = tt - t1
        sck = 400 <= k < 900 and int(k - 400) % 20 < 10 or 900 <= k < 1100
        return 0x08 | int(sck) << 5, 0xFF
    drive(c, 1400, tail, e, [(0, [1, 2, 3])])
    return c


RUNS = {"hx711": run_hx711, "hx711_dev": run_hx711_dev}


def run_tm1637(img, ph, r):
    from f11_models import Tm1637
    c = boot(img, ph)                                    # Q = 12
    m = Tm1637(key=r.randrange(256), us=1.0, resp=2.0, nack_at=None)
    drive(c, 3000, m.inputs, 0, [(0, [2, 0xC0, 0x5A]), (900, [0x81, 0x42]), (1900, [1])], [(1500, 2400)])
    drive(c, 800, m.inputs, 0, [(0, [0x88])])
    m.present = False
    drive(c, 2000, m.inputs, 0, [(0, [3, 1, 2, 3]), (900, [1, 7]), (1400, [2, 8]), (1700, [9])], [(0, 1800)])
    m.stuck = True
    drive(c, 1500, m.inputs, 0, [(0, [3, 1]), (300, [2, 3]), (900, [1, 5])], [(0, 700)])
    return c


RUNS["tm1637"] = run_tm1637


def run_stepdir(img, ph, r):
    c = boot(img, ph)                                    # PRE 0, 1 us pulses
    host = [(0, [1] + le(4, 70)), (800, [0] + le(0, 64)), (1100, [1] + le(30, 100))]

    def f(t, ch):
        return 0x08 | (2500 < t % 6000 < 3100) << 6, 0xFF
    drive(c, 5000, f, 0, host, [(1400, 1900), (2500, 3500)])
    return drive(c, 3000, None, 0, [(0, [0] + le(3, 80))])


RUNS["stepdir"] = run_stepdir


def run_ssi(img, ph, r):
    from f11_models import SsiSlave
    c = boot(img, ph)                                    # HALF = 18
    drive(c, 20, lambda t, ch: (0x48, 0xFF))

    def slave(**kw):
        m = SsiSlave([r.randrange(2) for _ in range(60)], us=1.0, td=2.0, tm=100.0, **kw)
        return m.inputs

    def frame(m):
        return SsiSlave(m, us=1.0, td=2.0, tm=100.0).inputs
    bits = [r.randrange(2) for _ in range(20)]
    drive(c, 3500, frame(bits), 0, [(0, [20])], [(0, 2600)])
    drive(c, 5000, frame([r.randrange(2) for _ in range(40)]), 0, [(0, [40])])
    drive(c, 4000, SsiSlave([0] + bits, biss=True, us=1.0, td=2.0, tm=100.0, ack=5).inputs, 0, [(0, [0x80 | 21])])
    drive(c, 1500, slave(present=False), 0, [(0, [0x80 | 12])], [(0, 700)])
    drive(c, 9500, slave(biss=True, never_start=True), 0, [(0, [0x80 | 12])], [(8000, 8700)])
    drive(c, 1500, slave(present=False), 0, [(0, [12])], [(0, 900)])
    drive(c, 5000, SsiSlave(bits[:12], us=1.0, td=2.0, tm=3700.0).inputs, 0, [(0, [12])], [(3000, 4000)])
    drive(c, 800, slave(forced=0), 0, [(0, [12])], [(0, 400)])
    return c


def run_ssi_enc(img, ph, r):
    from f11_models import SsiMaster
    c = boot(img, ph)                                    # 1 MHz build: TM = 20 clk
    e = sorted(img.engines)[0]
    m = SsiMaster([12, 30, 8, 8], half=8, t0=c.cycle + 100, gap=250.0)
    host = [(0, [0xA5, 0x50]), (350, [r.randrange(256) for _ in range(4)]), (1000, [0x3C]), (1500, [0x81])]
    return drive(c, 3000, m.inputs, e, host, [(300, 900)])


RUNS.update(ssi=run_ssi, ssi_enc=run_ssi_enc)
