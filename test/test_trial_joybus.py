# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Joybus controller (docs/10_demo_new_protocol.md) on the RTL against the console model of sw/tests: the Bench compares every
# pad with the simulator on every clock, and the reference decoder reads the line as the RTL and the console made it.
import cocotb

from test_uart import Bench, img_of, GL                              # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from trial_joybus_model import Console                               # noqa: E402
import trial_joybus_ref as ref                                       # noqa: E402

IDENT = [0x05, 0x00, 0x02]
SENT, IDENTIFIED, UNKNOWN, BROKEN = (("ev", k) for k in (1, 2, 3, 4))


class JoyBench(Bench):
    con = None

    def pads(self, t):
        ui, uio = super().pads(t)
        if self.con is None:
            return ui, uio
        oe, out = int(self.dut.uio_oe.value), int(self.dut.uio_out.value)
        return ui, uio & 0x7F | self.con.step(t + 1, oe >> 7 & 1 and not out >> 7 & 1) << 7

    async def ask(self, cmd, us=None, **kw):
        end = self.con.send(self.now + 5, [cmd], **kw)
        await self.run(int(end - self.now) + 50 * (us or (165 if cmd == 0x01 else 130)))
        return self.con.reply(end)


async def start(dut, seed):
    b = await nbench(dut, seed, cls=JoyBench)
    await b.load(img_of(["joybus_dev"]))
    b.con = Console(50)
    await b.run(100)
    return b


def clean(b):
    assert b.notes() == [] and not b.chip.eng[0].ovr and not b.con.contention


@cocotb.test()
async def test_joybus_console_session(dut):
    b = await start(dut, 1000)
    rep = [0xA0, 0x01, 0x50, 0xB0]
    assert await b.ask(0x00) == IDENT
    b.send(0, rep)
    await b.run(1200)
    assert await b.ask(0x01) == rep
    want = [(0x00, IDENT), (0x01, rep)]
    ev = [IDENTIFIED, SENT]
    if not GL:
        assert await b.ask(0x03, us=60) is None                      # unknown command: no reply
        b.send(0, [0x00, 0xFF, 0x80, 0x7F])
        assert await b.ask(0xFF) == IDENT                            # a report arrives during this frame
        assert await b.ask(0x01) == [0x00, 0xFF, 0x80, 0x7F]
        want += [(0x03, None), (0xFF, IDENT), (0x01, [0x00, 0xFF, 0x80, 0x7F])]
        ev += [0x03, UNKNOWN, IDENTIFIED, SENT]
    f = ref.decode(b.con.us())
    assert [(x.command, x.reply) for x in f] == want, f
    assert b.stream(0) == ev, b.stream(0)
    clean(b)


@cocotb.test(skip=GL)
async def test_joybus_bad_frames(dut):
    b = await start(dut, 1001)
    assert await b.ask(0x01, us=60, bits=5, stop=False) is None      # cut off
    b.con.cell = 9.0                                                 # bits more than twice too long
    assert await b.ask(0x01, us=60) is None
    b.con.cell = 4.0
    b.con.hold(b.now + 5, 100)                                       # line held low
    await b.run(105 * 50)
    assert await b.ask(0x00) == IDENT
    assert b.stream(0) == [BROKEN] * 3 + [IDENTIFIED], b.stream(0)
    clean(b)
