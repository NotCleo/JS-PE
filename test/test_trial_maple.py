# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# maple (pool row 14: SEGA Maple bus) on the RTL: the same kinds of traffic as sw/tests/test_trial_maple.py, fewer cases, 1 Mbit/s; the Bench
# compares every pad with the ISS on every clock, so a passing test is lockstep. GATES=yes runs the same traffic.
import cocotb

from test_extras import img, start, expect, clean                    # noqa: E402 (sets sys.path)
from trial_maple_model import Bus, device, info_words, xor           # noqa: E402
import trial_layers as tl                                            # noqa: E402
import sigrok_hook as sg                                             # noqa: E402

REQ = tl.maple_request(tl.MAPLE_DEVICE_INFO)
INFO = [28, 0x20, 0x00, 0x05] + info_words()
# every field and every error class; bits are left out. `maple_bus` files its frame errors under `source`
ANN = ("maple_bus=start:end:start-with-crc:occupancy:reset:size:source:dest:command:data:checksum:frame-error:"
       "checksum-error:size-error")


def sg_text(frame, checksum=None):
    # annotations of one frame in wire order
    out = ["Start pattern", "Size: %02X" % frame[0], "SrcAP: %02X" % frame[1], "DstAP: %02X" % frame[2],
           "Cmd: %02X" % frame[3]] + ["Data: %02X" % v for v in frame[4:]]
    if checksum is not None:
        out.append("Cksum error")
    return out + ["Cksum: %02X" % (xor(frame) if checksum is None else checksum), "End pattern"]


def sigrok_case(text, t0, label):
    sg.case("Maple bus", "maple_bus:sdcka=@uio6:sdckb=@uio7", ANN, text, t0, parse="text", label=label)


def wiring(bus):
    def wire(t, c):
        a, b = bus.step(t, (c.uio_oe >> 6 & 1, c.uio_oe >> 7 & 1), (c.uio_out >> 6 & 1, c.uio_out >> 7 & 1))
        return 0xE0, 0x3F | a << 6 | b << 7
    return wire


@cocotb.test()
async def test_maple_device_info(dut):
    # Device Info request and the 28-word Device Status reply
    bus = Bus(device, delay=1500)
    b = await start(dut, 1014, img(("maple", {})), wiring(bus))
    b.send(0, REQ)
    got = await expect(b, 0, len(INFO) + 2)
    assert bus.frames == [REQ] and not bus.viol, bus.viol
    assert {y - x for x, y in zip(bus.clocks, bus.clocks[1:])} == {50}
    assert tl.maple_reply(got) == (0, INFO), got
    sigrok_case(sg_text(REQ) + sg_text(INFO), b.t_sg, "Device Info request and reply, 1 Mbit/s")
    clean(b)


@cocotb.test()
async def test_maple_errors(dut):
    # a reply with a wrong checksum byte, an empty acknowledge, then no device at all
    ack = [0, 0x20, 0x00, 0x07]
    bad = ack + [xor(ack) ^ 0x40]
    bus = Bus(lambda f: bad, delay=700, bit=47.3)
    b = await start(dut, 1114, img(("maple", {"TMO": 3000})), wiring(bus))
    b.send(0, REQ)
    got = list(await expect(b, 0, 6))
    assert tl.maple_reply(got) == (1, ack), got
    bus.reply = lambda f: ack + [xor(ack)]
    data = [0x1B, 0x00, 0xFF, 0xA5]
    b.send(0, tl.maple_request(0x09, data=data))
    got = list(await expect(b, 0, 12))[6:]
    assert tl.maple_reply(got) == (0, ack), got
    bus.reply = None
    b.send(0, REQ)
    assert (await expect(b, 0, 13))[12:] == [("ev", 2)]
    full = tl.maple_request(0x09, data=data)
    assert bus.frames == [REQ, full, REQ] and not bus.viol, bus.viol
    sigrok_case(sg_text(REQ) + sg_text(ack, bad[4]) + sg_text(full) + sg_text(ack) + sg_text(REQ), b.t_sg,
                "wrong checksum, frame with data and acknowledge, no device")
    clean(b)


@cocotb.test()
async def test_maple_patterns_and_late_host(dut):
    # replies cut off, with 6 start pulses and with 3 end pulses; then a request whose second half comes late
    ack = [0, 0x20, 0x00, 0x07]
    full = ack + [xor(ack)]
    bus = Bus(lambda f: full[:3], delay=700, end=2)
    b = await start(dut, 1214, img(("maple", {"TMO": 2000})), wiring(bus))
    n = 0
    for data, kw, ev in ((full[:3], {}, 2), (full, {"pulses": 6}, 3), (full, {"end": 3}, 3)):
        bus.reply, bus.kw = (lambda f, d=data: d), kw
        b.send(0, REQ)
        await b.run(60000, lambda: any(isinstance(x, tuple) for x in b.stream(0)[n:]), "event")
        got = b.stream(0)
        assert got[-1] == ("ev", ev), got[n:]
        n = len(got)
        await b.run(1500)                                             # the model's frame is over
    bus.reply, bus.kw = (lambda f: full), {}
    b.send(0, REQ[:2])
    await b.run(4000)
    b.send(0, REQ[2:])
    got = list(await expect(b, 0, n + 6))[n:]
    assert tl.maple_reply(got) == (0, ack), got
    assert bus.frames == [REQ] * 4 and not bus.viol and max(y - x for x, y in zip(bus.clocks[-32:], bus.clocks[-31:])) > 2000
    clean(b)
