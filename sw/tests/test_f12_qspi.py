# Quad SPI flash read (spi_hd.s DUAL=1 + qspi_smp.s) on the ISS against a W25Q-style flash model (f12_design.md).
import os
import random
import sys
import pytest
from harness import boot, simulate, assemble, ROOT, PROG, prog
from f12_models import QspiFlash
from test_f11_sensor import clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402


def image(**kw):
    d = dict(fl.QSPI_HD, **kw)
    return assemble([os.path.join(PROG, n + ".s") for n in ("spi_hd", "qspi_smp")], {k: str(v) for k, v in d.items()})


MEM = [random.Random(9).randrange(256) for _ in range(4096)]


def data(c):
    return fl.qspi_join(*[[b for _, b in c.host_out[e]] for e in (1, 0, 2, 3)])


def run(reads, ph=0, tv=0.3, qe=True, block=(), **kw):
    c = boot(image(**kw), ph, trace=False)
    m = QspiFlash(MEM, tv)
    for cmd in fl.QSPI_QE_ON if qe else ():
        c.host_in[0] += cmd
        simulate(c, 600, m.inputs)
    want = 0
    for addr, n in reads:
        c.host_in[0] += fl.qspi_cmd(addr, n)
        want += (n + 3) // 4

        def f(t, ch):
            for e, a, b in block:
                ch.tx_block[e] = a <= t < b
            return m.inputs(t, ch)
        assert simulate(c, 400000, f, until=lambda ch: all(len(ch.host_out[e]) >= want for e in range(4))), want
        simulate(c, 200, f)
    return c, m


def test_qspi_words():
    assert len(prog("qspi_smp").words) == 23 and len(prog("spi_hd", DUAL=1).words) == 62


@pytest.mark.parametrize("bit,smp,ph,tv", [(8, 6, 0, 0.3), (8, 6, 1, 1.0), (6, 5, 2, 0.3), (6, 5, 3, 1.0),
                                           (20, 12, 1, 0.3)])
def test_qspi_read(bit, smp, ph, tv):
    c, m = run([(0x000100, 16), (0x000FF0, 7), (0x000000, 64)], ph, tv, BIT=bit, SMP=smp)
    got = data(c)
    assert got[:16] == MEM[0x100:0x110] and got[16:23] == MEM[0xFF0:0xFF7] and got[24:] == MEM[:64]
    assert m.sr2 == 2 and m.cmds[:3] == [0x50, 0x31, 0x6B]
    assert [len(c.host_out[e]) for e in range(4)] == [22] * 4
    clean(c)


def test_qspi_without_qe_reads_nothing():
    c, m = run([(0x100, 8)], qe=False)
    assert m.reads == [] and data(c) != MEM[0x100:0x108]
    clean(c)


@pytest.mark.parametrize("e", [0, 1, 2, 3])
def test_qspi_slow_host_loses_nothing(e):
    c, m = run([(0x200, 128)], ph=e, block=((e, 3000, 40000),))
    assert data(c) == MEM[0x200:0x280]
    clean(c)


def test_qspi_longest_read():
    c, _ = run([(0x400, 1020)])
    assert data(c) == MEM[0x400:0x400 + 1020]
    clean(c)
    with pytest.raises(ValueError):
        fl.qspi_cmd(0, 1024)


def test_qspi_rate():
    c, _ = run([(0, 256)], BIT=8, SMP=6)
    t = [x for x, _ in c.host_out[3]]
    clk = (t[-1] - t[0]) / (len(t) - 1) / 4                             # clk per data byte, host always ready
    assert clk == 28.0, clk
