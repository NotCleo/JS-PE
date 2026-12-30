# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# A slow host on the RTL, one case per flexibility-trial program. The reply to a long RDMEM holds H_TX (hostif.md 7), so
# the bytes of the engines wait in their 4-entry TX FIFOs, as they do behind a host that does not read. A late host leaves
# the input stream empty in the middle of a message. Pads == ISS every clock (Bench); a passing test is lockstep.
import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from test_uart import ESC                                            # noqa: E402
import trial_layers as tl                                            # noqa: E402

HELD = {}


def hold(b, words):
    # queue an RDMEM: H_TX is busy for about 10 x 4 x (2 x words + 2) clk
    b.rd_len = 2 * words
    b.hl.send(bytes([ESC, 0x71, 0, 0, words - 1]))


def waiting(b, e):
    # most entries seen at once in the TX FIFO of engine e
    n = HELD.get(e, 0)
    HELD[e] = max(n, len(b.chip.tx[e].q))
    return False


async def held_reads(b, e, words, until, limit=200000):
    # one RDMEM after another until the condition holds: the host reads engine bytes only between two replies
    HELD.clear()
    t0 = b.now
    while not until():
        assert b.now - t0 < limit, b.stream(e)
        hold(b, words)
        while not b.replies:
            await b.run(40)
            waiting(b, e)
            b.parse()
        b.replies.clear()
    return HELD[e]


@cocotb.test()
async def test_lpc_host_stops_reading(dut):
    # results of five reads: after two the TX FIFO is full, the next bus cycle waits, none loses its data or its error
    from trial_lpc_model import Peripheral
    p = Peripheral(syncs=lambda k, a: [10] if a == 0x037F else [0] if a < 0x0380 else [5, 0])
    p.regs = {0x037F: 0x3C, 0x0379: 0xA7, 0x037A: 0x11}

    def wire(t, c):
        ck, fr = c.uio_out >> 4 & 1, c.uio_out >> 5 & 1
        return 0xE0, 0xC0 | fr << 5 | ck << 4 | p.step(t, ck, fr, c.uio_oe & 15, c.uio_out & 15)
    b = await start(dut, 1313, img(("lpc", {})), wire, idle=0xE0)
    seq = [0x0379, 0x037A, 0x037F, 0x037F, 0x0379]
    hold(b, 256)
    b.send(0, [v for a in seq for v in tl.lpc_read(a)])
    await b.run(15000)
    assert not b.replies and len(p.cycles) < 5 and b.chip.tx[0].full(), "the host was not slow"
    await b.reply(0xC1)
    got = await expect(b, 0, 12)                                      # an error adds an event
    assert tl.lpc_results(got, "r" * 5) == [("ok", 0xA7), ("ok", 0x11), ("error", 0x3C), ("error", 0x3C), ("ok", 0xA7)], got
    assert [x[1] for x in p.cycles] == seq and not p.viol, p.viol
    clean(b)


@cocotb.test()
async def test_maple_host_reads_late(dut):
    # the 30 bytes of a Device Status reply come every 400 clk; the host reads them only between replies of 1360 clk
    from trial_maple_model import Bus, device, info_words
    bus = Bus(device, delay=1500)

    def wire(t, c):
        x, y = bus.step(t, (c.uio_oe >> 6 & 1, c.uio_oe >> 7 & 1), (c.uio_out >> 6 & 1, c.uio_out >> 7 & 1))
        return 0xE0, 0x3F | x << 6 | y << 7
    b = await start(dut, 1314, img(("maple", {})), wire)
    req, info = tl.maple_request(tl.MAPLE_DEVICE_INFO), [28, 0x20, 0x00, 0x05] + info_words()
    b.send(0, req)
    n = await held_reads(b, 0, 16, lambda: len(b.stream(0)) >= len(info) + 2)
    assert tl.maple_reply(b.stream(0)) == (0, info), b.stream(0)
    assert bus.frames == [req] and not bus.viol and n >= 3, (bus.viol, n)
    clean(b)


@cocotb.test()
async def test_tdm_host_reads_late(dut):
    # receiver at 1.024 MHz, a byte every 391 clk; the host reads only between replies of 1360 clk
    from trial_tdm_model import Master
    fr = [[0x8001, 0x7FFE, 0x0000, 0xFFFF, 0x1B1B, 0xAAAA, 0x5555, 0x0001],
          [0x1234, 0xFEDC, 0x1B00, 0x001B, 0x8000, 0x7FFF, 0xC3A5, 0x3C5A]]
    b = await start(dut, 1315, img(("tdm", {})), idle=0x90)
    m = Master(fr, 24.414, b.now + 100.3)

    def wire(t, c):
        k, f, d = m.level(t - 1e-6)
        return 0x80 | k << 4 | f << 5 | d << 6, 0xFF
    b.wire = wire
    n = await held_reads(b, 1, 16, lambda: len(b.stream(1)) >= 34)
    assert tl.tdm_frames(b.stream(1)) == (fr, 0) and n >= 3, (b.stream(1), n)
    clean(b)


@cocotb.test()
async def test_em4100_late_and_slow_host(dut):
    # tag: the second half of the ID comes 20 000 clk late, the line stays low and whole frames follow; reader (bit time
    # 400 clk, a byte every 4000 clk): the host does not read for 13 000 clk at a time
    ident, edges, lv = 0x1B34C0FF7E, [], [0]

    def wire(t, c):
        v = c.uo >> 6 & 1
        if v != lv[0]:
            lv[0] = v
            edges.append(t)
        return 0xC0 | v << 5, 0xFF
    b = await start(dut, 1305, img(("em4100", {"BIT": 400})), wire, idle=0xC0)
    fr = tl.em_frame(ident)
    b.send(0, fr[:4])
    await b.run(20000)
    assert not edges
    b.send(0, fr[4:])
    n = await held_reads(b, 1, 160, lambda: len(b.stream(1)) >= 12, limit=400000)
    assert tl.em_ids(b.stream(1)[:12]) == ([ident] * 2, 0) and n >= 3, (b.stream(1), n)
    clean(b)


@cocotb.test()
async def test_qi_host_reads_late(dut):
    # sender pad to receiver input, bit time 400 clk, a byte every 4400 clk; the host does not read for 13 000 clk at a time
    sent = [tl.qi_signal_strength(0xB4), tl.qi_identification(0x0042, 0x1B2CFF3D), tl.qi_configuration(0, 10, count=1)]
    b = await start(dut, 1304, img(("qi", {"BIT": 400})), lambda t, c: (0xC0 | (c.uo >> 6 & 1) << 5, 0xFF), idle=0xC0)
    b.send(0, [v for p in sent for v in p])
    n = await held_reads(b, 1, 160, lambda: len(b.stream(1)) >= 22, limit=400000)
    assert tl.qi_packets(b.stream(1)) == ([p[1:-1] for p in sent], 0) and n >= 2, (b.stream(1), n)
    clean(b)
