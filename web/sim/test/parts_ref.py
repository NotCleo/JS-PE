# What the Python models of sw/tests and tools/driver_bench do with random traffic, for parts.mjs: the parts of the page must do the same
# in every clock. usage: parts_ref.py <out.json>
import json, os, random, sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "..")
sys.path[:0] = [os.path.join(ROOT, d) for d in ("sw", "sw/tests", "host", "tools/driver_bench")]
import jspe
from cleo_i2c import Lm75
from models import I2cControllerModel, I2cMonitor, I2cTargetModel, Ps2DeviceModel, Ps2HostModel, UartSender, uart_decode, ws2812_decode
from spi_models import Master, bits_of, words_of


class Sensor(I2cTargetModel):  # Lm75 behind the target model, joined as cleo_i2c.py joins it to i2c_tgt.s
    def __init__(self, addr):
        super().__init__(addr)
        self.dev, self.got = Lm75(), []

    def received(self, b):
        self.got.append(b)
        return True

    def stop(self):
        if self.got:
            self.dev.write(self.got)
        self.got = []

    def load(self):
        if self.phase == "ack":  # the first byte after the address
            self.stop()
            self.dev.start_read()
        self.tx = [self.dev.next()]
        super().load()


def changes(levels):
    out = []
    for t, v in enumerate(levels):
        if not out or out[-1][1] != v:
            out.append((t, v))
    return out


def uart(r):
    bit, n = r.choice([r.uniform(8, 60), 50e6 / 115200, 16]), r.randint(1, 12)
    chars = [r.getrandbits(8) for _ in range(n)]
    tx = UartSender(bit, chars, t0=10 - 1e-6)  # an edge that falls on a clock stays there, whatever the rounding
    end = int(tx.end) + 40
    lv = [tx.level(t) for t in range(end)]
    bad = [k for k in range(n) if r.random() < .1]
    rx = UartSender(bit, chars, t0=r.uniform(20, 90), gap=r.choice([0, r.uniform(0, 3 * bit)]), bad_stop=bad)
    line = changes([rx.level(t) for t in range(int(rx.end) + int(12 * bit))])
    return dict(bit=bit, chars=chars, levels=changes(lv), line=line, decoded=[[c, ok] for c, ok in decoded(line, bit)])


def decoded(line, bit):
    return [(x[1], x[3]) for x in uart_decode(line, bit)]


def i2c(r):
    m, t = Sensor(0x48), 0
    temp = r.randrange(-55000, 125001, 125)
    m.dev.set(temp)
    script = []
    for _ in range(12):
        a = 0x48 if r.random() < .85 else r.randrange(128)
        reg, k = r.randrange(4), r.randint(1, 4)
        script += [("S",), ("W", a << 1), ("W", reg)]
        if r.random() < .4:
            script += [("W", r.getrandbits(8)) for _ in range(r.randint(0, 3))]
        else:
            script += [("S",), ("W", a << 1 | 1)] + [("R", 0)] * (k - 1) + [("R", 1)]
        script.append(("P",))
    c = I2cControllerModel(script, thigh=r.randint(8, 20), tlow=r.randint(10, 30), tsu=5)
    bus, low = [], []
    scl = sda = 1
    for t in range(60000):
        c.step(t, scl, sda)
        m.step(t, scl, sda)
        bus.append(scl | sda << 1)
        low.append(0 if m.sda_rel else 1)
        scl, sda = c.scl_rel & m.scl_rel, c.sda_rel & m.sda_rel
        if c.done():
            break
    for t in range(len(bus), len(bus) + 4000):  # then noise: any two levels at any time
        if r.random() < .2:
            scl, sda = r.getrandbits(1), r.getrandbits(1)
        m.step(t, scl, sda & m.sda_rel)
        bus.append(scl | (sda & m.sda_rel) << 1)
        low.append(0 if m.sda_rel else 1)
    mon, inside, seen = I2cMonitor(), False, []
    for t, v in enumerate(bus):
        mon.step(t, v & 1, v >> 1)
    for e in mon.summary():  # bytes between START and STOP only
        if e != "P" or inside:
            seen += [e] if e in ("S", "P") or inside else []
        inside = e == "S" or inside and e != "P"
    return dict(seen=seen, temp=temp, bus=changes(bus), low=changes(low), clocks=len(bus), regs=m.dev.regs, log=len(m.dev.log))


def spi(r):  # lines: bit 0 CS, 1 SCK, 2 MOSI, 3 MISO
    mode, T = r.randrange(4), r.choice([8, 20, 33.3])
    lv, sent = [], [[], []]
    for _ in range(4):
        n = r.randint(1, 5)
        a, b = ([r.getrandbits(8) for _ in range(n)] for _ in range(2))
        cut = r.choice([None, None, r.randrange(1, 8 * n)])
        m, s = (Master(T, mode, bits_of(x, 8), 30.0, cut=cut) for x in (a, b))
        end = int(30 + (8 * n + 6) * T)
        lv += [m.cs(t) | m.sck(t) << 1 | m.mosi(t) << 2 | s.mosi(t) << 3 for t in range(end)]
        for x, w in zip(sent, (a, b)):
            x += words_of(bits_of(w, 8)[:cut], 8)
    return dict(mode=mode, line=changes(lv), sent=sent)


def ps2(r):  # bit 0 CLK, bit 1 DATA: device and host models on one open-drain bus
    half = r.randint(20, 40)
    dev = Ps2DeviceModel(half, [(r.getrandbits(8), {"bad_parity": r.random() < .2}) for _ in range(8)], idle=3 * half)
    host = Ps2HostModel([x for _ in range(4) for x in (("wait", r.randint(30, 60) * half), ("send", r.getrandbits(8)))], half, inh=5 * half)
    lv, clk, dat = [], 1, 1
    for t in range(500 * half):
        lv.append(clk | dat << 1)
        a, b = dev.step(t, clk, dat), host.step(t, clk, dat)
        clk, dat = int(not (a[0] or b[0])), int(not (a[1] or b[1]))
    if any(len(x) == 10 for x in host.aborted):  # the host pulled CLK low in place of the last pulse: on the wire a whole frame
        return ps2(r)
    return dict(half=half, line=changes(lv), dev=[[v, p, s and e] for v, s, p, e in host.frames], cmd=[list(x) for x in dev.got])


def ws(r):
    t, line = 20, [(0, 0)]
    for _ in range(24 * r.randint(1, 6)):
        hi = r.choice([15, 20, 22, 40, 45])
        line += [(t, 1), (t + hi, 0)]
        t += 62
    return dict(line=line, bytes=ws2812_decode(line, 30)[0])


def link(r):
    b = []
    for _ in range(300):
        k = r.randrange(8)
        b += [r.getrandbits(8) or 1] if k < 3 else [0x1B, r.randrange(4)] if k < 5 else [0x1B, 0x40 | r.randrange(64)] if k == 5 else \
            [0x1B, 0xC3 + r.randrange(2), r.getrandbits(8), r.getrandbits(8)] if k == 6 else [0x1B, r.choice([0x1B, 0x80, 0x85, 0x8C])]
    p = jspe.Parser()
    p.feed(bytes(b))
    return dict(bytes=b, rx={str(e): list(v) for e, v in p.rx.items()}, events=[list(x[:2]) for x in p.events], notes=p.notes, replies=p.replies)


r = random.Random(1)
json.dump(dict(uart=[uart(r) for _ in range(60)], i2c=[i2c(r) for _ in range(20)], link=[link(r) for _ in range(40)],
               spi=[spi(r) for _ in range(40)], ps2=[ps2(r) for _ in range(20)], ws=[ws(r) for _ in range(20)]), open(sys.argv[1], "w"))
