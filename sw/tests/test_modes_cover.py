# P12 mode coverage: rows of PROTOCOLS with no test of their own before (docs/10_verification.md section 10.4).
import os

import pytest

from harness import PROG, boot
from jspe_asm import Assembler, MEMSZ
from models import I2cControllerModel, I2cLine, I2cMonitor
from test_i2c import SCL, SDA, low


def tgt_image(filt, **defs):
    f = os.path.join(PROG, "i2c_tgt.s")
    srcs = [(f, open(f).read())] + ([("filt.s", ".filter uio%d, uio%d\n" % (SCL, SDA))] if filt else [])
    return Assembler(srcs, {k: str(v) for k, v in defs.items()}, MEMSZ).run()


def spiked_write(img, period, rise=15):
    # 1-clk inversion of SCL, then of SDA, every `period` clk at the chip's pad input only
    c = boot(img, 0)
    m = I2cControllerModel([("S",), ("W", 0x84), ("W", 0x5A), ("W", 0xC3), ("P",)], 60, 65)
    ls, ld = I2cLine(rise), I2cLine(rise)
    mon = I2cMonitor()
    for _ in range(40000):
        t = c.cycle
        scl = ls.update(t, low(c, SCL) or not m.scl_rel)
        sda = ld.update(t, low(c, SDA) or not m.sda_rel)
        pscl, psda = scl, sda
        if t % period == 17:
            pscl ^= 1
        elif t % period == period // 2 + 17:
            psda ^= 1
        c.step(0x08, pscl << SCL | psda << SDA)
        m.step(t, scl, sda)
        mon.step(t, scl, sda)
        if m.done() and t > 200:
            break
    return c, m


@pytest.mark.parametrize("period", [10**9, 97, 131])
def test_i2c_spike_filter_suppresses_short_spikes(period):
    c, m = spiked_write(tgt_image(True), period)
    assert m.acks == [0, 0, 0]
    assert c.host_bytes(0) == [0x84, 0x5A, 0xC3]
    assert c.eng[0].ovr == 0


def test_i2c_spikes_break_the_transfer_without_the_filter():
    c, m = spiked_write(tgt_image(False), 97)
    assert not (m.acks == [0, 0, 0] and c.host_bytes(0) == [0x84, 0x5A, 0xC3])
