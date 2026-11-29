# jspe_feed block test: random register writes, link traffic, grants and FIFO levels, every clock against the ISS Feed.
import os
import random
from types import SimpleNamespace

import cocotb
from cocotb.clock import Clock
from cocotb.triggers import FallingEdge, RisingEdge, Timer

from jspe_iss import Feed

SEED = int(os.environ.get("JSPE_SEED", "1"))
NCLK = int(os.environ.get("JSPE_CLK", "40000"))
REGS = (0x0C, 0x0D, 0x0E)


class Full:
    def __init__(self, b):
        self.b = b

    def full(self):
        return self.b


def val(dut, name, n):
    try:
        return int(getattr(dut, name).value)
    except ValueError:
        raise AssertionError("clk %d: %s is %s" % (n, name, getattr(dut, name).value)) from None


async def run(dut, seed, nclk, p_we, p_full):
    r = random.Random(seed)
    mem = [r.randrange(65536) for _ in range(512)]
    chip = SimpleNamespace(rx=[Full(False)] * 4, cycle=0)
    m = Feed(chip)
    cov = dict(bytes=0, done=0, bad=0, pause=0, grants=0)
    for s in ("we", "wdata", "l_req", "gnt", "mem_rdata", "rx_full", "l_wr"):
        getattr(dut, s).value = 0
    dut.rst_n.value = 0
    await RisingEdge(dut.clk)
    await RisingEdge(dut.clk)
    await FallingEdge(dut.clk)
    dut.rst_n.value = 1
    rdata_next = None
    for n in range(nclk):
        we = 0
        if r.random() < p_we:
            k = r.randrange(3)
            we = 1 << k
            v = (r.randrange(128) | 1) if k == 0 and r.random() < 0.7 else r.randrange(65536)
            if k == 2 and r.random() < 0.8:
                v = r.randrange(40)
            dut.wdata.value = v
            m.we = {REGS[k]: v}
        else:
            dut.wdata.value = r.randrange(65536)
            m.we = {}
        dut.we.value = we
        l_req, gnt, l_wr = r.random() < 0.3, r.random() < 0.6, r.random() < 0.1
        full = [r.random() < p_full for _ in range(4)]
        dut.l_req.value, dut.gnt.value, dut.l_wr.value = int(l_req), int(gnt), int(l_wr)
        dut.rx_full.value = sum(b << i for i, b in enumerate(full))
        dut.mem_rdata.value = rdata_next if rdata_next is not None else r.randrange(65536)
        await Timer(1, unit="ns")
        chip.rx = [Full(b) for b in full]
        bad = int(bool(we & 6) and m.busy())
        exp = dict(req=int(m.req(l_req)), cfg=m.cfg(), ptr=m.ptr, len=m.len, bad=bad)
        take = m.req(l_req) and gnt
        rd_addr = m.ptr
        env = SimpleNamespace(rx_wr={0: 0} if l_wr else {}, mem=mem, sig_set=0)
        m.step(env, take)
        wr = 0 if l_wr or not env.rx_wr else 1 << m_eng(env)
        exp.update(wr=wr, set=env.sig_set)
        for k, v in exp.items():
            got = val(dut, k, n)
            assert got == v, "clk %d: %s = %#x, model %#x" % (n, k, got, v)
        if wr:
            b = env.rx_wr[m_eng(env)]
            assert val(dut, "wbyte", n) == b, "clk %d: wbyte %#x, model %#x" % (n, val(dut, "wbyte", n), b)
            cov["bytes"] += 1
        cov["done"] += int(bool(env.sig_set))
        cov["bad"] += bad
        cov["pause"] += int(we == 1 and not (dut.wdata.value.to_unsigned() & 1) and exp["len"] != 0)
        cov["grants"] += int(take)
        rdata_next = mem[rd_addr] if take else None
        await FallingEdge(dut.clk)
    return cov


def m_eng(env):
    return next(iter(env.rx_wr))


@cocotb.test()
async def test_feed_random(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    cov = await run(dut, SEED, NCLK, 0.02, 0.2)
    dut._log.info("coverage %s", cov)
    assert all(v > 20 for v in cov.values()), cov


@cocotb.test()
async def test_feed_busy_fifo(dut):
    cocotb.start_soon(Clock(dut.clk, 20, unit="ns").start())
    cov = await run(dut, SEED + 7, NCLK // 2, 0.005, 0.7)
    dut._log.info("coverage %s", cov)
    assert cov["bytes"] > 100 and cov["done"] > 5, cov
