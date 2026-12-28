# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# USB LS family (D261-D267, no RTL change), pads == ISS every clock (test_uart Bench), traffic over the host link at
# 16 clk per bit. F1 usb_ls.s CRC5 + RSTDET + PWR, F5 RSTDET + PWR (CRC-16 keys): reset on chip, control read,
# suspend, remote wake-up, resume. F2 RSTDET alone. F6 CRC5 alone. F3 usb_sniff.s. F4 usb_hc.s against the device
# model. Cycle-level: images are built for 48 MHz; the testbench clock period does not enter. Tick counts scaled (SC).

import random

import cocotb

import sigrok_hook as sg
from test_uart import Bench, GL, GL_SKIP, PROG                                # noqa: E402 (sets sys.path)
from test_ws2812 import nbench                                       # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
from models import (USB_J, USB_K, USB_PID, UsbHostLine, UsbDevModel, usb_token, usb_data,  # noqa: E402
                    usb_hc_words, usb_key5, usb_session as session, usb_traffic as traffic)
from usb_host import UsbHost, Rp2350, bus_state, req, DEV_DESC       # noqa: E402

BIT = 32
SC = dict(SUSPT=600, WAKEG=200, WAKET=150)                           # scaled: 19 200 / 6 400 / 4 800 clk
# GL (D274): F3 only; the other option builds are program coverage on the same RTL, run at RTL


class FBench(Bench):
    partner = None                                                   # t -> (D+, D-) on the wires

    def pads(self, t):
        c = self.chip
        ui = self.hl.level(c) << 3
        if self.partner is None:
            return 0x80 | ui, (~c.uio_oe | c.uio_out) & 0xFF
        st = self.partner(t)
        return 0x80 | ui, ((~c.uio_oe | c.uio_out) & 0xCF) | st[0] << 4 | st[1] << 5


async def usb_load(b, name, defs):
    img = Assembler([(PROG + "/%s.s" % name, open(PROG + "/%s.s" % name).read())],
                    {k: str(v) for k, v in defs.items()}).run()
    img.clk = None                                                   # cycle-level lockstep (see header)
    b.partner = lambda t: USB_J                                      # an idle bus while loading
    await b.load(img)
    await b.set_link(0)
    b.hl.got, b.pi, b.items = [], 0, []
    return img


def device(b, img, crc5, pins=False):
    b.host = UsbHost(full=None)
    b.rp = Rp2350(img, b.hl.send, lambda: len(b.hl.q), pins=pins, **({"key": usb_key5} if crc5 else {}))

    def partner(t):
        st, chip = bus_state(b.chip.uio_out, b.chip.uio_oe, b.host.drive(t))
        b.host.tick(t, st, chip)
        b.rp.tick(t, st, b.hl.got)
        return st
    b.partner = partner


def reset_and_read(h, out):
    yield from h.idle(20)
    yield from h.bus_reset()
    out.append((yield from h.control_read(0, req(0x80, 6, 0x0100, 0, 18))))
    yield from h.idle(20)


async def script(b, gen, what):
    b.host.gen, b.host.done, b.host.wake = gen, False, b.now
    await b.run(300_000, lambda: b.host.done, what)


def events(b):
    return [e for _, e in b.rp.power]


async def power_session(dut, seed, defs):
    # reset on chip, control read, suspend, remote wake-up, suspend, host resume, reset and read again
    b = await nbench(dut, seed, cls=FBench)
    img = await usb_load(b, "usb_ls", dict(defs, **SC))
    device(b, img, bool(defs.get("CRC5")))
    got = []
    t_sg, n0 = sg.now(), b.now
    await script(b, reset_and_read(b.host, got), "control read")
    sg.usb(sg.usb_host_log(b.host.log, n0 + b.host.reset_clk), t_sg, label="control read")
    assert got == [DEV_DESC] and events(b) == [4] and not b.host.clash and b.host.timeouts == 0
    await b.run(100_000, lambda: events(b)[-1] == 5, "suspend")
    await b.run(SC["WAKEG"] * BIT + 600)
    t0 = b.now
    b.send(1, [1])                                                   # remote wake-up request
    await b.run(20_000, lambda: events(b)[-1] == 7, "wake event")
    await b.run(SC["WAKET"] * BIT + 800)
    drive = sum(b.host.oe[t0:b.now])
    assert SC["WAKET"] * BIT - 40 <= drive <= SC["WAKET"] * BIT + 80, drive
    await b.run(100_000, lambda: events(b)[-1] == 5, "second suspend")
    line = b.host.line
    line.t = b.now + 200
    line._seg(10, USB_K)                                             # host resume K, then the LS EOP
    line.eop()
    await b.run(int(line.t) - b.now + 600)
    assert events(b) == [4, 5, 7, 5, 6], events(b)
    t_sg, n0 = sg.now(), b.now
    await script(b, reset_and_read(b.host, got), "second control read")
    sg.usb(sg.usb_host_log(b.host.log, n0 + b.host.reset_clk), t_sg, label="control read after resume")
    assert got == [DEV_DESC] * 2 and events(b) == [4, 5, 7, 5, 6, 4] and not b.host.clash
    assert b.rp.notes == [] and set(b.rp.ops) == {0x70} and b.chip.eng[0].ovr == 0 and b.chip.eng[1].ovr == 0
    cocotb.log.info("%s: 2 control reads, events %s, wake K %d clk, %d clk", defs, events(b), drive, b.now)


@cocotb.test(skip=GL_SKIP)
async def test_f1_device_all_options(dut):
    await power_session(dut, 901, dict(CRC5=1, RSTDET=1, PWR=1))


@cocotb.test(skip=GL_SKIP)
async def test_f5_device_power_crc16_keys(dut):
    await power_session(dut, 905, dict(RSTDET=1, PWR=1))


@cocotb.test(skip=GL_SKIP)
async def test_f6_device_crc5_only(dut):
    # the RP2350 stand-in reads the pins for the bus reset (no RSTDET)
    b = await nbench(dut, 906, cls=FBench)
    img = await usb_load(b, "usb_ls", dict(CRC5=1))
    device(b, img, True, pins=True)
    got = []
    t_sg, n0 = sg.now(), b.now
    await script(b, reset_and_read(b.host, got), "control read")
    sg.usb(sg.usb_host_log(b.host.log, n0 + b.host.reset_clk), t_sg, label="control read, address-word keys")
    assert got == [DEV_DESC] and not b.host.clash and b.host.timeouts == 0 and b.rp.resets == 1
    assert b.rp.notes == [] and b.chip.eng[1].ovr == 0
    cocotb.log.info("F6: control read with address-word keys, %d NAKs, %d clk", b.host.naks, b.now)


@cocotb.test(skip=GL_SKIP)
async def test_f2_device_reset_only(dut):
    b = await nbench(dut, 902, cls=FBench)
    img = await usb_load(b, "usb_ls", dict(RSTDET=1))
    device(b, img, False)
    got = []
    t_sg, n0 = sg.now(), b.now
    await script(b, reset_and_read(b.host, got), "control read")
    sg.usb(sg.usb_host_log(b.host.log, n0 + b.host.reset_clk), t_sg, label="control read, reset on chip")
    assert got == [DEV_DESC] and events(b) == [4] and not b.host.clash and b.host.timeouts == 0
    assert b.rp.notes == [] and b.chip.eng[1].ovr == 0
    cocotb.log.info("F2: reset on chip + control read, %d NAKs, %d clk", b.host.naks, b.now)


@cocotb.test()
async def test_f3_sniffer(dut):
    b = await nbench(dut, 903, cls=FBench)
    await usb_load(b, "usb_sniff", {})
    line = UsbHostLine(BIT)

    def partner(t):
        s = line.state(t)
        return s if s is not None else USB_J
    b.partner = partner
    r = random.Random(5)
    bad, bad_sent = usb_data("DATA1", [0x1B] * 8, bad_crc=True), 0xBB0E          # wrong on purpose, 0xBB0F is right
    pkts = session(r, 12) + [("se0", 100), ("se0", 900), bad,
                             usb_token("IN", 0x7F, 15), [USB_PID["ACK"]], "ka"]
    t_sg = sg.now()
    want = traffic(line, pkts, [r.choice((0, 2, 3, 6)) for _ in pkts], b.now + 600)
    await b.run(int(line.t) - b.now + 40 * BIT)
    exp = [("ev", v & 63) if v & 0x100 else v for v in want]
    await b.run(100_000, lambda: len(b.stream(0)) >= len(exp), "sniffer stream")
    assert b.stream(0) == exp and b.notes() == [] and b.chip.eng[0].ovr == 0
    assert b.chip.uio_oe == 0
    # one case per stretch between PRE packets (PRE belongs to full-speed segments; `usb_signalling` flips polarity)
    ends = iter(line.eop_ends[-sum(not isinstance(p, tuple) for p in pkts):])
    segs, t = [[t_sg, None, []]], None
    for p in pkts:
        t = t if isinstance(p, tuple) else next(ends)
        if p == [0x3C]:                                                # PRE
            segs[-1][1] = segs[-1][1] or t_sg
            segs.append([sg.at(b, t) + 100, None, []])
        elif isinstance(p, list):
            segs[-1][2] += sg.usb_lines(p, bad_crc=p is bad, sent=bad_sent)
            segs[-1][1] = sg.at(b, t) + 2000
    for k, (t0, t1, seen) in enumerate(x for x in segs if x[2]):
        sg.usb(seen, t0, t1=t1, label="sniffer bus, random traffic, part %d" % (k + 1))
    cocotb.log.info("F3: %d packets, %d stream items, %d clk", len(pkts), len(exp), b.now)


@cocotb.test(skip=GL_SKIP)
async def test_f4_host(dut):
    b = await nbench(dut, 904, cls=FBench)
    dev = UsbDevModel(BIT, 3.0)
    drove = []

    def partner(t):
        c = b.chip
        chip = bool(c.uio_oe & 0x30)
        st, _ = bus_state(c.uio_out, c.uio_oe, dev.state(t))
        dev.tick(t, st, chip)
        drove.append(chip)
        return st
    await usb_load(b, "usb_hc", dict(KAT=300, RSTLEN=60, RSMLEN=90))
    b.partner = partner
    t_sg = sg.now()

    async def e0(code, ev):
        n = b.stream(0).count(("ev", ev))
        b.send(0, [code])
        await b.run(100_000, lambda: b.stream(0).count(("ev", ev)) > n, "event %d" % ev)

    async def txn(tok, data=None, reply=None):
        await b.wrmem(465, usb_hc_words(tok, data))
        n = len(b.stream(1))
        dev.script = [reply] if reply else []
        b.send(0, [2 if data else 1])
        await b.run(100_000, lambda: any(isinstance(x, tuple) for x in b.stream(1)[n:]), "result")
        await b.run(900)
        return b.stream(1)[n:]

    await e0(3, 5)                                                   # bus reset
    assert max(x[3] for x in dev.bursts) >= 60 * BIT
    setup = req(0x80, 6, 0x0100, 0, 18)
    assert await txn(usb_token("SETUP", 0, 0), ("DATA0", setup), ("hs", "ACK")) == [USB_PID["ACK"], ("ev", 3)]
    assert dev.packets[-1][2] == usb_data("DATA0", setup)
    assert await txn(usb_token("IN", 0, 0), reply=("hs", "NAK")) == [USB_PID["NAK"], ("ev", 3)]
    pay = [0xFF] * 7 + [0x1B]
    r = await txn(usb_token("IN", 0x7F, 1), reply=("data", "DATA1", pay))
    assert r == usb_data("DATA1", pay) + [("ev", 1)] and dev.packets[-1][2] == [USB_PID["ACK"]]
    bad, bad_sent = usb_data("DATA0", [1], bad_crc=True), 0x7F80     # wrong on purpose, 0x7F81 is right
    r = await txn(usb_token("IN", 5, 1), reply=("data", "DATA0", [1], True))
    assert r == bad + [("ev", 2)] and len(dev.acks) == 1
    assert await txn(usb_token("OUT", 5, 0), ("DATA1", [])) == [("ev", 4)]
    n = len(dev.bursts)
    await b.run(300 * BIT * 2 + 600)                                 # two keep-alives
    assert len(dev.bursts) - n >= 2
    b.send(0, [4])                                                   # suspend
    await b.run(2000)
    n = len(dev.bursts)
    await b.run(300 * BIT * 2)
    assert len(dev.bursts) == n
    seen = sorted([(p[0], p[2]) for p in dev.packets] + [(p[0], p[2]) for p in dev.replies])
    assert [p for _, p in seen].count(bad) == 1
    sg.usb([x for _, p in seen for x in sg.usb_lines(p, bad_crc=p == bad, sent=bad_sent)], t_sg,
           label="chip as host, 5 transactions")
    await e0(5, 6)                                                   # resume
    assert max(x[2] for x in dev.bursts[n:]) >= 90 * BIT
    assert not dev.clash and b.notes() == [] and b.chip.eng[0].ovr == 0 and b.chip.eng[1].ovr == 0
    assert 2.0 <= dev.acks[0] <= 6.5
    cocotb.log.info("F4: 5 transactions, ACK %.2f bits, %d bursts, %d clk", dev.acks[0], len(dev.bursts), b.now)
