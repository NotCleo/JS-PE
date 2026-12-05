# 1-Wire and DHT22 programs on the ISS against reference models (extras_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, ROOT, assemble, PROG
from extras_models import OwBus, OwDevice, rom_code, maxim_crc8, US

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                            # noqa: E402


def entries(c, e, start=0):
    return [(xl.EV, v & 63) if v & 0x100 else v for _, v in c.host_out[e][start:]]


HZ = 10000000                # most bus tests run a 10 MHz clock (the host sends the timing): 5x fewer ISS cycles
U = HZ / 1e6


class Io:
    # synchronous host: send bytes, run until n further reply items
    def __init__(self, c, inputs, e=0, gap=0):
        self.c, self.inputs, self.e, self.k, self.gap = c, inputs, e, 0, gap

    def run(self, n):
        for _ in range(n):
            self.c.step(*self.inputs(self.c.cycle + 1 - 1e-6, self.c))

    def __call__(self, cmds, n, limit=2000000):
        self.run(self.gap)
        self.c.host_in[self.e] += cmds
        t0 = self.c.cycle
        while len(self.c.host_out[self.e]) < self.k + n or (not n and self.c.host_in[self.e]):
            assert self.c.cycle - t0 < limit, "no reply (%d of %d)" % (len(self.c.host_out[self.e]) - self.k, n)
            self.run(64)
        self.run(64)
        got = entries(self.c, self.e)[self.k:self.k + n]
        self.k += n
        return got


def ow(devs, ph=0, stuck=None, hz=HZ, od=False, **defs):
    c = boot(prog("onewire", **defs), ph, trace=False)
    bus = OwBus(devs, 4, stuck, us=hz / 1e6)
    io = Io(c, bus.inputs)
    if hz != xl.HZ or od:
        io(xl.ow_timing(od, hz), 0)
    return c, bus, io


def clean(c, bus=None, e=0):
    assert c.eng[e].ovr == 0 and c.eng[e].trap == 0 and not c.eng[e].halted
    if bus:
        assert not bus.viol, bus.viol[:4]


ROMS = [rom_code(0x28, 0x0000041A2B3C), rom_code(0x28, 0x0000041A2B3D), rom_code(0x10, 0x800000000001),
        rom_code(0x26, 0x123456789ABC)]


def test_onewire_size_and_crc():
    assert len(prog("onewire").words) == 56
    assert maxim_crc8([0x02, 0x1C, 0xB8, 0x01, 0, 0, 0]) == 0xA2 == xl.crc8_maxim([0x02, 0x1C, 0xB8, 0x01, 0, 0, 0])


def rom_and_pad(od, ph, hz):
    pad = [0x91, 0x01, 0x4B, 0x46, 0x7F, 0xFF, 0x0F, 0x10]
    d = OwDevice(ROMS[0], pad)
    c, bus, io = ow([d], ph, hz=hz)
    if od:                                      # Overdrive Skip ROM at standard speed, then switch
        assert io(xl.ow_reset(False, hz), 1) == [(xl.EV, 1)]
        io(xl.ow_write([0x3C]), 1)
        io(xl.ow_timing(True, hz), 0)
    assert io(xl.ow_reset(od, hz), 1) == [(xl.EV, xl.OW_PRESENCE)]
    assert io(xl.ow_write([0x33]), 1) == [0x33]
    io(xl.ow_crc(), 1)
    rom = io(xl.ow_read(8), 8)
    assert rom == ROMS[0] and io(xl.ow_crc(), 1) == [0]
    assert io(xl.ow_write([0xBE]), 1) == [0xBE]
    io(xl.ow_crc(), 1)
    got = io(xl.ow_read(9), 9)
    assert got == d.scratch and io(xl.ow_crc(), 1) == [0]
    assert bus.od == od and len(bus.slots) >= 8 * 19
    t = [s[0] for s in bus.slots[-8:]]
    tm = xl.ow_timing(od, hz)
    nominal = tm[1] + 256 * tm[2] + tm[3] + 256 * tm[4]         # V1 + V2 = fall to next fall
    assert nominal <= max(b - a for a, b in zip(t, t[1:])) <= nominal + 16, (t, nominal)
    clean(c, bus)


@pytest.mark.parametrize("od", [False, True])
def test_onewire_read_rom_and_scratchpad(od):
    rom_and_pad(od, 3 if od else 1, HZ)


@pytest.mark.slow
@pytest.mark.parametrize("od", [False, True])
def test_onewire_read_rom_at_50mhz(od):
    rom_and_pad(od, 0 if od else 2, xl.HZ)


@pytest.mark.parametrize("od", [pytest.param(False, marks=pytest.mark.slow), True])
def test_onewire_search_rom(od):
    devs = [OwDevice(r) for r in ROMS]
    c, bus, io = ow(devs, 1)
    if od:
        assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, 1)]
        io(xl.ow_write([0x3C]), 1)
        io(xl.ow_timing(True, HZ), 0)
    roms = xl.ow_search(io, od, hz=HZ)
    assert sorted(roms) == sorted(ROMS)
    # Match ROM then one device answers alone
    io(xl.ow_reset(od, HZ), 1)
    io(xl.ow_write([0x55] + roms[2]), 9)
    assert [d.state for d in devs].count("fn") == 1
    clean(c, bus)


@pytest.mark.parametrize("n", [1, pytest.param(2, marks=pytest.mark.slow), pytest.param(6, marks=pytest.mark.slow)])
def test_onewire_search_random_sets(n):
    r = random.Random(5 + n)
    if True:
        roms = [rom_code(r.randrange(256), r.getrandbits(48)) for _ in range(n)]
        c, bus, io = ow([OwDevice(x) for x in roms], n & 3)
        assert sorted(xl.ow_search(io, hz=HZ)) == sorted(roms)
        clean(c, bus)


@pytest.mark.parametrize("pdh,pdl", [(15.0, 60.0), (60.0, 60.0), (15.0, 240.0)])
def test_onewire_presence_extremes(pdh, pdl):
    c, bus, io = ow([OwDevice(ROMS[0], pdh=(pdh, 3.0), pdl=(pdl, 12.0))])
    assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, xl.OW_PRESENCE)]
    clean(c, bus)


@pytest.mark.parametrize("pdh,pdl", [(2.0, 8.0), (6.0, 24.0)])
def test_onewire_presence_extremes_overdrive(pdh, pdl):
    d = OwDevice(ROMS[0], pdh=(30.0, pdh), pdl=(120.0, pdl))
    c, bus, io = ow([d], od=True)
    d.od = bus.od = True
    assert io(xl.ow_reset(True, HZ), 1) == [(xl.EV, xl.OW_PRESENCE)]
    clean(c, bus)


def test_onewire_no_presence_and_stuck_low():
    c, bus, io = ow([])
    assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, xl.OW_NONE)]
    assert io(xl.ow_read(2), 2) == [0xFF, 0xFF]                       # nobody there: all ones
    with_none = xl.ow_search(io, hz=HZ)
    assert with_none == []
    clean(c, bus)
    c, bus, io = ow([OwDevice(ROMS[0])], stuck=0)
    assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, xl.OW_STUCK)] and not bus.resets
    c, bus, io = ow([], stuck=100 * U)                               # goes low during the pulse and stays
    assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, xl.OW_STUCK)]
    assert io(xl.ow_reset(False, HZ), 1) == [(xl.EV, xl.OW_STUCK)]             # and the program is still alive


def test_onewire_bad_crc_detected():
    c, bus, io = ow([OwDevice(ROMS[0], [1, 2, 3, 4, 5, 6, 7, 8], bad_crc=True)])
    io(xl.ow_reset(False, HZ), 1)
    io(xl.ow_write([0xCC, 0xBE]), 2)
    io(xl.ow_crc(), 1)
    got = io(xl.ow_read(9), 9)
    assert io(xl.ow_crc(), 1) != [0] and xl.crc8_maxim(got) != 0
    clean(c, bus)


def test_onewire_short_words_and_late_host():
    c, bus, io = ow([OwDevice(ROMS[0])])
    io(xl.ow_reset(False, HZ), 1)
    assert io([0x03, 0x05], 1) == [5]
    c.tx_block[0] = True                        # host not reading: replies wait, nothing is lost
    c.host_in[0] += xl.ow_read(7)
    io.run(16000)
    c.tx_block[0] = False
    io.run(40000)
    assert len(c.host_out[0]) == 2 + 7 and c.eng[0].ovr == 0


@pytest.mark.slow
def test_onewire_search_two_devices_standard():
    roms = ROMS[:2]
    c, bus, io = ow([OwDevice(x) for x in roms], 2)
    assert sorted(xl.ow_search(io, hz=HZ)) == sorted(roms)
    clean(c, bus)


# ---------------- onewire_dev.s
from extras_models import OwMaster                                    # noqa: E402


def dev_run(ops, tx, ph=0, od=False, **tm):
    hz = HZ
    c = boot(prog("onewire_dev", CLK_HZ=hz, OD=int(od)), ph, trace=False)
    m = OwMaster(ops, 7, od, t0=c.cycle + 400, us=hz / 1e6, **tm)
    queued = False
    while c.cycle < m.end + 200:
        c.step(*m.inputs(c.cycle + 1 - 1e-6, c))
        if not queued and c.host_out[1]:                # the reply is queued after evt 1
            queued = True
            c.host_in[1] += tx
    return c, m


@pytest.mark.parametrize("od", [False, True])
def test_onewire_dev_abandoned_read_leaves_nothing_behind(od):
    # 9 reply bytes queued, the master reads 2 and resets: the next command and reply are untouched
    hz = xl.HZ if od else HZ                                          # the drain is in clk: overdrive at 50 MHz
    c = boot(prog("onewire_dev", CLK_HZ=hz, OD=int(od)), 1, trace=False)
    ops = ["reset", ("w", 0xBE), ("r", 2), "reset", ("w", 0x33), ("r", 2)]
    m = OwMaster(ops, 7, od, t0=c.cycle + 400, us=hz / 1e6)
    first, second = [0xFF, 1, 2, 3, 4, 5, 6, 7, 8, 9], [0xFF, 0xA5, 0x3C]
    replies, n = [first, second], 0
    while c.cycle < m.end + 200:
        c.step(*m.inputs(c.cycle + 1 - 1e-6, c))
        if replies and [x for x in c.host_out[1] if x[1] & 0x100][n:]:
            n += 1
            c.host_in[1] += replies.pop(0)
    assert [m.got[i] for i in range(6)] == [0xBE, 1, 2, 0x33, 0xA5, 0x3C], m.got
    assert entries(c, 1) == [(xl.EV, 1), 0xBE, 1, 2, (xl.EV, 1), 0x33, 0xA5, 0x3C]
    clean(c, e=1)


def test_onewire_dev_size():
    assert len(prog("onewire_dev").words) == 30


@pytest.mark.parametrize("od", [False, True])
def test_onewire_dev_read_rom(od):
    rom = ROMS[1]
    c, m = dev_run(["reset", ("w", 0x33), ("r", 8), "reset", ("w", 0xA5), ("w", 0x00)], [0xFF] + rom, 1, od)
    assert m.presence == [True, True]
    assert [m.got[i] for i in range(1, 9)] == rom
    assert entries(c, 1) == [(xl.EV, 1), 0x33] + rom + [(xl.EV, 1), 0xA5, 0x00]
    clean(c, e=1)


@pytest.mark.parametrize("tm", [dict(w1=1.0, w0=60.0), dict(w1=15.0, w0=120.0, slot=125.0)])
def test_onewire_dev_master_extremes(tm):
    c, m = dev_run(["reset", ("w", 0x5A), ("w", 0xFF), ("w", 0x00)], [], 2, **tm)
    assert entries(c, 1) == [(xl.EV, 1), 0x5A, 0xFF, 0x00]
    clean(c, e=1)


def test_onewire_dev_short_low_is_no_reset():
    c, m = dev_run([("w", 0x00), "reset", ("w", 0x12)], [], 3, rstl=200.0)
    assert m.presence == [False] and (xl.EV, 1) not in entries(c, 1)


@pytest.mark.slow
def test_onewire_master_against_device():
    img = assemble([os.path.join(PROG, n + ".s") for n in ("onewire", "onewire_dev")], {"onewire_dev.s:ENG": "1"})
    c = boot(img, 1, trace=False)

    def wire(t, ch):
        v = 0 if ch.uio_oe & 0x90 else 1
        return 0x08, 0xFF & ~0x90 | v << 4 | v << 7
    io = Io(c, wire)
    rom = ROMS[3]
    assert io(xl.ow_reset(), 1) == [(xl.EV, xl.OW_PRESENCE)]
    c.host_in[1] += [0xFF] + rom
    assert io(xl.ow_write([0x33]), 1) == [0x33]
    io(xl.ow_crc(), 1)
    assert io(xl.ow_read(8), 8) == rom and io(xl.ow_crc(), 1) == [0]
    assert entries(c, 1) == [(xl.EV, 1), 0x33] + rom
    clean(c)


# ---------------- dht.s / dht_dev.s
from extras_models import DhtSensor, DhtHost                          # noqa: E402

DHZ = 5000000
DU = DHZ / 1e6


def dht_read(sensor, ph=0, hz=DHZ, n=6, stuck=False, extra=0):
    c = boot(prog("dht", CLK_HZ=hz), ph, trace=False)
    sensor.us = hz / 1e6
    io = Io(c, (lambda t, ch: (0x08, 0xEF)) if stuck else sensor.inputs)
    got = io([0x00], 1 if n == 1 else n, limit=int(hz * 0.02))
    io.run(extra)
    return c, io, got


def test_dht_sizes():
    assert len(prog("dht").words) == 45 and len(prog("dht_dev").words) == 43


@pytest.mark.parametrize("hum,temp,ph,tm", [(65.2, 35.1, 0, {}), (3.4, -10.5, 1, dict(tgo=20.0, th0=22.0, th1=68.0,
                                             low=48.0, resp=75.0)),
                                            (99.9, 80.0, 2, dict(tgo=40.0, th0=30.0, th1=75.0, low=55.0, resp=85.0))])
def test_dht_read(hum, temp, ph, tm):
    d = DhtSensor(xl.dht_frame(hum, temp), **tm)
    c, io, got = dht_read(d, ph)
    assert xl.dht_parse(got) == (hum, temp) and 1000 <= d.starts[0] <= 1150
    clean(c)


@pytest.mark.slow
def test_dht_read_50mhz():
    d = DhtSensor([0xAA, 0x55, 0x00, 0xFF, 0xFE])
    c, io, got = dht_read(d, 3, xl.HZ)
    assert got == [0xAA, 0x55, 0x00, 0xFF, 0xFE, (xl.EV, 1)]
    clean(c)


def test_dht_bad_checksum():
    c, io, got = dht_read(DhtSensor([1, 2, 3, 4, 11]))
    with pytest.raises(ValueError, match="checksum"):
        xl.dht_parse(got)


@pytest.mark.parametrize("kw,ev", [(dict(respond=False), 2), (dict(nbits=0), 3), (dict(nbits=17), 3),
                                   (dict(nbits=39), 3)])
def test_dht_timeouts(kw, ev):
    d = DhtSensor([1, 2, 3, 4, 10], **kw)
    c, io, got = dht_read(d, 1, n=1)
    assert got == [(xl.EV, ev)]
    d.respond, d.nbits = True, 40                       # the next read works
    assert io([0], 6, limit=100000) == [1, 2, 3, 4, 10, (xl.EV, 1)]
    clean(c)


def test_dht_stuck_low_and_late_host():
    c, io, got = dht_read(DhtSensor([0] * 5), n=1, stuck=True)
    assert got == [(xl.EV, xl.DHT_STUCK)]
    d = DhtSensor([9, 8, 7, 6, 30])
    c = boot(prog("dht", CLK_HZ=DHZ), 2, trace=False)
    d.us = DU
    io = Io(c, d.inputs)
    c.tx_block[0] = True
    c.host_in[0] += [0]
    io.run(40000)
    c.tx_block[0] = False
    assert io([], 6) == [9, 8, 7, 6, 30, (xl.EV, 1)]
    clean(c)


def dev_dht(frames, times, ph=0, hz=DHZ, run_us=7000, **kw):
    c = boot(prog("dht_dev", CLK_HZ=hz), ph, trace=False)
    h = DhtHost([c.cycle + t * hz / 1e6 for t in times], 7, hz / 1e6, **kw)
    c.host_in[1] += frames
    while c.cycle < h.pulses[-1][1] + run_us * hz / 1e6:
        c.step(*h.inputs(c.cycle + 1 - 1e-6, c))
    return c, h


@pytest.mark.parametrize("ph,start", [(0, 1100.0), (3, 10000.0)])
def test_dht_dev_answers(ph, start):
    a, b = xl.dht_frame(55.5, -1.2), [0xFF, 0x00, 0xAA, 0x55, 0x33]
    c, h = dev_dht(a + b, [100, 8000 + start], ph, start=start)
    for k, f in enumerate((a, b)):
        gap, rl, rh, highs, lows, tail = h.decode(k)
        assert 20 <= gap <= 40 and 78 <= rl <= 83 and 78 <= rh <= 83 and 48 <= tail <= 55
        assert all(48 <= x <= 55 for x in lows) and all(22 <= x <= 30 or 68 <= x <= 75 for x in highs)
        v = [sum((x > 48) << (7 - i) for i, x in enumerate(highs[j:j + 8])) for j in range(0, 40, 8)]
        assert v == f
    clean(c, e=1)


def test_dht_dev_ignores_short_low_and_waits_for_data():
    c, h = dev_dht([1, 2, 3, 4, 10], [100], start=500.0, run_us=2000)
    assert len(h.edges) == 2                            # only the host's own pulse
    c, h = dev_dht([], [100], run_us=2000)
    assert len(h.edges) == 2


@pytest.mark.parametrize("sent,late", [(1, 0), (3, 0), (4, 0), (3, 300)])
def test_dht_dev_short_frame_releases_the_line_and_keeps_alignment(sent, late):
    c = boot(prog("dht_dev", CLK_HZ=DHZ), 1, trace=False)
    h = DhtHost([c.cycle + t * DHZ / 1e6 for t in (100, 20000)], 7, DHZ / 1e6)
    c.host_in[1] += [0x11, 0x22, 0x33, 0x44, 0x55][:sent]
    ev, k0 = None, c.cycle
    while c.cycle < k0 + 28000 * DHZ / 1e6:
        c.step(*h.inputs(c.cycle + 1 - 1e-6, c))
        if late and c.cycle == k0 + int((1100 + 100 * 8 * (sent + 1) + late) * DHZ / 1e6):
            c.host_in[1] += [0x44, 0x55]                          # the rest, shortly after the abort
        if ev is None and entries(c, 1):
            ev = c.cycle
            assert not c.uio_oe & 0x80                            # released before the report
            c.host_in[1] += [0xA1, 0xB2, 0xC3, 0xD4, 0xE5]        # a full frame after the event
    assert entries(c, 1) == [(xl.EV, 1)] and ev < k0 + 9000 * DHZ / 1e6, (entries(c, 1), ev)
    gap, rl, rh, highs, lows, tail = h.decode(1)
    assert [sum((x > 48) << (7 - i) for i, x in enumerate(highs[j:j + 8])) for j in range(0, 40, 8)] == [
        0xA1, 0xB2, 0xC3, 0xD4, 0xE5]
    clean(c, e=1)


@pytest.mark.parametrize("hz", [DHZ])
def test_dht_reader_against_sensor_emulator(hz):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("dht", "dht_dev")],
                   {"dht.s:CLK_HZ": str(hz), "dht_dev.s:CLK_HZ": str(hz), "dht_dev.s:ENG": "1"})
    c = boot(img, 1, trace=False)

    def wire(t, ch):
        v = 0 if ch.uio_oe & 0x90 else 1
        return 0x08, 0xFF & ~0x90 | v << 4 | v << 7
    c.host_in[1] += xl.dht_frame(41.7, 22.3)
    io = Io(c, wire)
    io.run(100)                                         # the sensor's data is queued before the start pulse
    assert xl.dht_parse(io([0], 6)) == (41.7, 22.3)
    clean(c)
    clean(c, e=1)
