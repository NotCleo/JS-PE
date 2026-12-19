# Traffic for the family 11 programs in the sweeps: T6 stress (test_sweep.py) and T5 scenarios (test_bounds.py), as
# extras_sweep.py. Every guard, error paths included.
import os
import sys

from extras_sweep import drive, le
from harness import ROOT, boot
from f11_models import Hx711, HxMaster

sys.path.insert(0, os.path.join(ROOT, "host"))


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
    drive(c, 3000, None, 0, [(0, [2] + le(3, 80))])
    drive(c, 3000, lambda t, ch: (0x48, 0xFF), 0, [(0, [3] + le(3, 80))], [(0, 2500)])      # stopped, latched
    return drive(c, 4000, None, 0, [(0, [1] + le(2, 90) + [2] + le(3, 80))], [(200, 900)])  # refused, re-armed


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


def run_swim(img, ph, r):
    from f11_models import SwimDevice
    c = boot(img, ph)                                    # H1US = 20, TOUS = 40
    d = SwimDevice(hs=bool(img.defs.get("HS")), entered=True, mem={k: r.randrange(256) for k in range(8)}, ack_delay=r.choice((0.0, 2.0)),
                   gap=r.choice((0.0, 3.0)))

    def rec(frames, nr=0):
        return [len(frames)] + frames + [nr]

    def run(n, host, block=(), **kw):
        for k, v in kw.items():
            setattr(d, k, v)
        drive(c, n, d.inputs, 0, host, block)

    def fresh():
        d.script = d._program()
        d.want, d.got = next(d.script), []
    run(12000, [(0, rec([0])), (1500, [6, 2, 1, 0]), (3000, [0, 0, 7]), (4000, [0])], [(0, 1400)])
    run(9000, [(0, rec([1, 3, 0, 0, 0], 3))], [(0, 7500)], nack=1)
    run(9000, [(0, rec([2, 2, 0, 0, 1, 5, 6]))], nack=9)
    run(500, [], nack=0)
    fresh()
    run(12000, [(0, rec([1, 2, 0, 0, 0], 2))], [(0, 8000)], badpar=2)
    run(14000, [(0, rec([1, 2, 0, 0, 0], 2))], [(5000, 12000)], badpar=9)
    run(500, [], badpar=0)
    fresh()
    run(9000, [(0, rec([1, 1, 0, 0, 0], 1))], [(5000, 7000)], badhdr=1)
    fresh()
    run(5000, [(0, rec([2, 1, 0, 0, 0, 9]))], [(0, 4000)], mute=True)
    run(5000, [(0, [0, 8])], [(0, 4500)])                # entry, no sync pulse
    t1 = c.cycle

    def sync(t, ch):
        low = ch.uio_oe >> 4 & 1 and not ch.uio_out >> 4 & 1
        return 0x08, 0xEF if low or 9700 < t - t1 < 10500 else 0xFF
    drive(c, 14000, sync, 0, [(0, [0, 8])], [(9000, 12000)])
    drive(c, 14000, None, 0, [])                          # the second entry ends without a sync pulse
    t2 = c.cycle

    def sync2(t, ch):
        low = ch.uio_oe >> 4 & 1 and not ch.uio_out >> 4 & 1
        return 0x08, 0xEF if low or 1400 < t - t2 < 2200 else 0xFF
    drive(c, 4000, sync2, 0, [(0, [0, 0])])               # communication reset, answered
    return c


RUNS["swim"] = run_swim


def t5_swim(hs):
    # test_bounds: every .deadline path (a command, a reply with an ACK and a NACK) in a short in-contract run
    def run(img, ph, r):
        from f11_models import SwimDevice
        c = boot(img, ph)
        d = SwimDevice(hs=hs, entered=True, mem={0: r.randrange(256), 1: 0x5A}, ack_delay=r.choice((0.0, 2.0)))
        d.badpar = 1
        return drive(c, 6000 if hs else 12000, d.inputs, 0, [(0, [5, 1, 2, 0, 0, 0, 2])])
    return run


RUNS.update(swim_t5=t5_swim(False), swim_hs_t5=t5_swim(True))


def run_sd_spi(img, ph, r):
    from f11_models import SdCard
    import f11_layers as fl
    c = boot(img, ph)                                    # BIT = 8, WAITN = 20, BUSYN = 2
    card = SdCard(blocks={0: bytes(r.randrange(256) for _ in range(512))}, nac=r.choice((0, 2)), ncr=r.choice((0, 3)))
    card.idle, card.powerclk = False, 80

    def run(n, recs, block=(), **kw):
        for k, v in kw.items():
            setattr(card, k, v)
        drive(c, n, card.inputs, 0, [(100 * k, v) for k, v in enumerate(recs)], block)
    keep = lambda i, a=0: fl.sd_cmd(i, a, 0, True)       # noqa: E731
    run(2500, [fl.sd_speed(8), fl.sd_clocks(2), fl.sd_cmd(58, 0, 4)], [(0, 1500)])
    run(3000, [keep(9), fl.sd_read(16)], [(500, 2000)])
    run(3000, [keep(9), fl.sd_read(16)], bad_crc=True)
    run(1500, [keep(9), fl.sd_read(16)], [(300, 900)], bad_crc=False, err_token=8)
    run(5000, [keep(9), fl.sd_read(16)], [(300, 3900)], err_token=None, no_token=True)
    card.blen = 16                                       # short blocks: the program takes any n
    run(5000, [keep(24, 3), fl.sd_write(bytes(r.randrange(256) for _ in range(16)))], no_token=False, busy=3)
    run(5000, [keep(24, 4), fl.sd_write(bytes(16))], [(2500, 3900)], reject=0xED)
    run(14000, [keep(24, 5), fl.sd_write(bytes(16))], [(2500, 12000)], reject=None, busy=2000)
    run(1500, [fl.sd_cmd(58, 0, 4)], [(0, 1000)], busy=0)
    run(3000, [fl.sd_cmd(58, 0, 4), fl.sd_cmd(55)], [(0, 2500)], dead=True)
    return c


RUNS["sd_spi"] = run_sd_spi


def j1850_run(img, ph, r, vpw, us):
    # two engines (TX, RX), a partner node and every host record; forced levels for the error paths
    from f11_models import VpwNode, PwmNode, msb_bits, j1850_crc
    import f11_layers as fl
    c = boot(img, ph)
    etx = [e for e in img.engines if img.engines[e]["pads"]][0]
    erx = 1 - etx
    n = (VpwNode if vpw else PwmNode)(us)
    st = {"force": None, "dead": False}

    def run(d, tx=(), block=False):
        c.host_in[etx] += list(tx)
        c.tx_block[etx] = c.tx_block[erx] = block
        for _ in range(int(d * us)):
            t = c.cycle
            nd = n.drive(t)
            act = c.uo >> 6 & 1 or nd == 0
            if st["force"] and st["force"](t / us):
                act = 1
            n.observe(t, 0 if act else 1)
            c.step(0x08 | (0 if st["dead"] else int(bool(act))) << 6, 0xFF)
        c.tx_block[etx] = c.tx_block[erx] = False

    def force(*spans):
        t0 = c.cycle / us
        st["force"] = lambda x: any(a <= x - t0 < b for a, b in spans)

    def frame(d, bad=0):
        return d + [j1850_crc(d) ^ bad]
    k = 1.0 if vpw else 0.25                              # PWM symbols are about a quarter as long
    d = [r.getrandbits(8), 0x6A]
    run(600 * k)
    run(5000 * k, fl.j1850_frame(d))
    run(1500 * k, fl.J_BREAK)
    n.send(frame(d), c.cycle)
    run(5000 * k)
    n.send(frame(d, 1), c.cycle)                          # bad CRC, a response asked for it
    run(1200 * k)
    run(5000 * k, fl.j1850_response([0x10]))
    for long_nb in (False, True):
        n.send(frame(d), c.cycle)
        run(1200 * k)
        run(5000 * k, fl.j1850_response([0x10], long_nb=long_nb))
    run(300 * k, fl.j1850_frame(d))                       # the node answers our frame
    if vpw:
        n.respond([0x21], nb=128.0)
    else:
        n.respond([0x21])
    run(6000 * k)
    if vpw:
        n.join = 0.0
    n.send([0x00, 0x00], c.cycle if vpw else c.cycle + 5)  # arbitration: all zeros wins
    run(6000 * k, fl.j1850_frame([0xFF, 0xFF]))
    n.sym = n.bits = None
    n.out, n.join, n.pending = 0, None, None
    run(1500 * k)
    run(4000 * k, fl.j1850_frame(d)[:2])                  # late byte, then the rest is dropped
    run(3000 * k, fl.j1850_frame(d)[2:])
    st["dead"] = True                                     # own drive not seen
    run(1500 * k, fl.j1850_frame(d))
    st["dead"] = False
    run(1500 * k)
    run(2500 * k, block=True, tx=fl.j1850_frame(d))
    force((0, 12), (600 * k, 600 * k + 4))                # spikes
    run(2000 * k)
    force((0, 400))                                       # break from outside
    run(2000 * k)
    force((0, 200 * k), (264 * k, 330 * k), (900 * k, 1300 * k))    # cut frame, then a long pulse
    run(2500 * k)
    force((0, 200 * k), (264 * k, 300 * k), (330 * k, 800 * k))
    run(2500 * k)
    st["force"] = None
    n.send(frame(d), c.cycle)
    run(200 * k)
    run(7000 * k, fl.j1850_frame(d))                      # queued behind a running frame
    return c


RUNS["j1850_vpw"] = lambda img, ph, r: j1850_run(img, ph, r, True, 3.125)
RUNS["j1850_pwm"] = lambda img, ph, r: j1850_run(img, ph, r, False, 8.0)
