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
    us = hz / 1e6
    t2, t3 = (xl.OW_OD if od else xl.OW_STD)[1:3]
    t1 = (xl.OW_OD if od else xl.OW_STD)[0]
    nominal = (t3 + t2 - t1) * us                  # fall to next fall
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


def test_onewire_dev_size():
    assert len(prog("onewire_dev").words) == 25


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
