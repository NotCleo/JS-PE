# maple (pool row 14: SEGA Maple bus): docs/spec/programs/maple.s against a bus and device model written from the public
# bus description, not from the program (criteria 1 and 2 of docs/06_flexibility_trial.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT
from trial_maple_model import Bus, device, info_words, xor

sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl                                             # noqa: E402

INFO = [28, 0x20, 0x00, 0x05] + info_words()
REQ = tl.maple_request(tl.MAPLE_DEVICE_INFO)


def items(c, e=0):
    return [("ev", v & 63) if v & 0x100 else v for _, v in c.host_out[e]]


def clean(c):
    assert not any(g.ovr or g.trap or g.halted for g in c.eng)


def transfer(bus, req=REQ, phase=0, n=60000, c=None, events=1, **defs):
    if c is None:
        c = boot(prog("maple", **defs), phase)
    c.host_in[0] += req

    def inputs(t, ch):
        a, b = bus.step(ch.cycle + 1, (ch.uio_oe >> 6 & 1, ch.uio_oe >> 7 & 1), (ch.uio_out >> 6 & 1, ch.uio_out >> 7 & 1))
        return 0x08, 0x3F | a << 6 | b << 7
    simulate(c, n, inputs, until=lambda ch: sum(isinstance(x, tuple) for x in items(ch)) >= events)
    simulate(c, 200, inputs)
    return c


@pytest.mark.parametrize("phase", range(4))
def test_device_info(phase):
    bus = Bus(device)
    c = transfer(bus, phase=phase)
    assert bus.frames == [REQ] and not bus.viol, bus.viol
    assert {b - a for a, b in zip(bus.clocks, bus.clocks[1:])} == {50}               # 1 Mbit/s, no stretched bit
    assert tl.maple_reply(items(c)) == (0, INFO)
    assert tl.maple_word(INFO, 0) == 0x01000000
    assert c.uio_oe >> 6 == 0                                         # released
    clean(c)


@pytest.mark.parametrize("seed", range(8))
def test_reply_rate_hold_and_jitter(seed):
    r = random.Random(seed)
    bus = Bus(device, delay=r.randrange(100, 4000), bit=50 * r.uniform(0.9, 1.1), hold=r.choice([0.3, 0.5, 0.7]), r=r, jitter=2)
    c = transfer(bus, phase=seed % 4)
    assert tl.maple_reply(items(c)) == (0, INFO)
    clean(c)


def test_two_transfers_and_a_frame_with_data():
    data = [0x1B, 0x00, 0xFF, 0x55, 0x80, 0x01, 0x7E, 0xAA]
    ack = [0, 0x20, 0x00, 0x07]
    bus = Bus(lambda f: device(f) or ack + [xor(ack)])
    c = transfer(bus, tl.maple_request(0x0E, data=data))
    assert bus.frames == [[2, 0x00, 0x20, 0x0E] + data] and not bus.viol, bus.viol
    assert tl.maple_reply(items(c)) == (0, ack)
    n = len(items(c))
    transfer(bus, c=c, events=2)
    assert bus.frames[1] == REQ and tl.maple_reply(items(c)[n:]) == (0, INFO)
    clean(c)


@pytest.mark.parametrize("seed", range(6))
def test_random_short_frames(seed):
    # few distinct byte values: the running checksum is often 0 in the middle of a frame
    r = random.Random(100 + seed)
    f = [[n, 0x20, 0x00] + [r.choice([0, 0, 0x20, 0x1B]) for _ in range(4 * n + 1)] for n in (0, 1, 2, 0, 3)]
    q = [tl.maple_request(r.getrandbits(8), data=[r.choice([0, 1, 0xFF]) for _ in range(4 * r.randrange(4))]) for _ in f]
    bus, c, k = Bus(), None, 0
    for i, (a, b) in enumerate(zip(q, f)):
        bus.reply = lambda _, b=b: b + [xor(b)]
        c = transfer(bus, a, phase=seed % 4, c=c, events=i + 1)
        assert tl.maple_reply(items(c)[k:]) == (0, b)
        k = len(items(c))
    assert bus.frames == q and not bus.viol, bus.viol
    clean(c)


def test_late_host_holds_the_clock():
    bus = Bus(device)
    c = boot(prog("maple"))
    c.host_in[0] += REQ[:2]
    transfer(bus, [], c=c, n=3000)
    transfer(bus, REQ[2:], c=c)
    assert bus.frames == [REQ] and not bus.viol and max(b - a for a, b in zip(bus.clocks, bus.clocks[1:])) > 1000
    assert tl.maple_reply(items(c)) == (0, INFO)
    clean(c)


@pytest.mark.parametrize("phase", range(4))
def test_rate_limits(phase):
    # the fastest rates tried: a reply at 22 clk per bit (2.3 Mbit/s), a request at HALF = 12 (2.1 Mbit/s)
    c = transfer(Bus(device, bit=22.0), phase=phase)
    assert tl.maple_reply(items(c)) == (0, INFO)
    clean(c)
    bus = Bus(device)
    c = transfer(bus, phase=phase, HALF=12)
    assert bus.frames == [REQ] and not bus.viol and {b - a for a, b in zip(bus.clocks, bus.clocks[1:])} == {24}, bus.viol
    clean(c)


def test_no_device_then_one():
    bus = Bus(None)
    c = transfer(bus, TMO=3000)
    assert items(c) == [("ev", 2)] and bus.frames == [REQ]
    bus.reply = device
    transfer(bus, c=c, events=2)
    assert tl.maple_reply(items(c)[1:]) == (0, INFO)
    clean(c)


def bad_sum(f):
    d = device(f)
    d[40] ^= 0x10
    return d


@pytest.mark.parametrize("reply,kw,ev", [
    (bad_sum, {}, 1),
    (lambda f: device(f)[:60], {}, 2),                                # stops early: its end pattern is inside the frame
    (device, {"pulses": 1}, 3), (device, {"pulses": 2}, 3), (device, {"pulses": 3}, 3), (device, {"pulses": 5}, 3),
    (device, {"pulses": 6}, 3), (device, {"pulses": 8}, 3), (device, {"end": 1}, 2), (device, {"end": 3}, 3), (device, {"end": 4}, 3),
    (lambda f: device(f) + [0xFF], {}, 3)])                           # a byte too many instead of the end pattern
def test_damaged_reply_is_reported_and_the_next_is_right(reply, kw, ev):
    bus = Bus(reply, **kw)
    c = transfer(bus, n=80000, TMO=3000)
    assert [x for x in items(c) if isinstance(x, tuple)] == [("ev", ev)], items(c)[-3:]
    n = len(items(c))
    bus.reply, bus.kw = device, {}
    simulate(c, 3000, lambda t, ch: (0x08, 0x3F | sum(v << 6 + i for i, v in enumerate(bus.step(ch.cycle + 1, (0, 0), (0, 0))))))
    transfer(bus, c=c, events=2)
    assert tl.maple_reply(items(c)[n:]) == (0, INFO)
    clean(c)
