# DALI, CEC, SENT, Wiegand and I2S programs on the ISS against reference models (extras_design.md)
import os
import random
import sys
import pytest
from harness import prog, boot, ROOT, PROG, assemble
from extras_models import uo_changes, Wave, dali_edges, dali_frames, DaliSlave
from test_extras_wire import entries, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import extras_layers as xl                                            # noqa: E402


def run(c, n, line):
    for _ in range(n):
        c.step(*line(c.cycle + 1 - 1e-6, c))


# ---------------- dali.s / dali_gear.s at a 500 kHz clock, prescale 1 (TE = 208 clk)
DHZ = 500000
DD = {"CLK_HZ": DHZ, "PRE": 0}
TE = DHZ * 416.667e-6


def test_dali_sizes():
    assert len(prog("dali").words) == 51 and len(prog("dali_gear").words) == 58


def dali_master(frames, replies, ph=0, per=0.025, stuck=None):
    c = boot(prog("dali", **DD), ph, trace=False)
    run(c, 50, lambda t, ch: (0x48, 0xFF))
    assert c.uo >> 6 & 1                                              # bus released once init ran
    s = DaliSlave(replies, TE)
    got = []
    for k, (a, d) in enumerate(frames):
        n = len(c.host_out[0])
        c.host_in[0] += xl.dali_forward(a, d)
        t_end = c.cycle + int(0.045 * DHZ)
        while c.cycle < t_end:
            bus = s.feed(c.cycle + 1, c)
            if stuck and stuck[0] == k:
                bus = 0
            c.step(0x08 | bus << 6, 0xFF)
        got.append(xl.dali_answer(entries(c, 0)[n:]))
    return c, s, got


@pytest.mark.parametrize("ph,seed", [(0, 1), (2, 2)])
def test_dali_master_frames_and_replies(ph, seed):
    r = random.Random(seed)
    frames = [(0xFF, 0x00), (0x03, 0xA0), (r.randrange(256), r.randrange(256))]
    replies = [(0xFF, 7, 1.0), (r.randrange(256), 22, 1.1 if seed == 1 else 0.9), (0x00, 12 + seed, 0.94)]
    c, s, got = dali_master(frames, replies, ph)
    sent = dali_frames(s.seen, TE)
    assert [(f[0], f[1]) for f in sent] == [(a << 8 | d, 16) for a, d in frames]
    assert all(f[4] <= 6 for f in sent)                               # edges on the TE grid, +-12 us
    assert got == [("reply", x[0]) for x in replies], got
    clean(c)


def test_dali_master_no_answer_violations_and_stuck():
    cut = dali_edges(0xA5, 8, 0, 1.0)[:7]
    raw = [(t, v) for t, v in cut] + [(cut[-1][0] + 0.6, 1)]
    short = [(t, v) for t, v in dali_edges(0x3C, 8, 0, 1.0)]
    extra = dali_edges(0x1234, 16, 0, 1.0)                            # 16 bits where 8 belong (collision)
    frames = [(1, 2), (3, 4), (5, 6), (7, 8), (9, 10)]
    replies = [None, ("raw", 12, raw), ("raw", 12, extra), (0x5A, 9, 1.0)]
    c, s, got = dali_master(frames, replies, 1, stuck=(3, True))
    assert got == [("none", None), ("violation", None), ("violation", None), ("stuck", None), ("reply", 0x5A)], got
    assert len(dali_frames(s.seen, TE)) == 4                          # nothing sent into a stuck bus
    clean(c)


def gear_run(frames, replies, ph=0, extra=()):
    # frames: [(t start in TE, address, data, te factor)]; replies: {frame index: (delay TE after the push, byte)}
    c = boot(prog("dali_gear", **DD), ph, trace=False)
    run(c, 50, lambda t, ch: (0x28, 0xFF))
    t0 = c.cycle + 100
    edges = []
    for t, a, d, f in frames:
        edges += dali_edges(a << 8 | d, 16, t0 + t * TE, TE * f)
    for t, ch in extra:
        edges += [(t0 + t * TE + dt * TE, v) for dt, v in ch]
    w = Wave(sorted(edges), 1)
    e, seen, todo = 1, 0, []
    end = t0 + (max(f[0] for f in frames) + 80) * TE
    while c.cycle < end:
        if len(entries(c, e)) > seen:
            new = entries(c, e)[seen:]
            seen = len(entries(c, e))
            if isinstance(new[-1], int) and seen and new[-1:] and len([x for x in entries(c, e) if isinstance(x, int)]) % 2 == 0:
                k = len([x for x in entries(c, e) if isinstance(x, int)]) // 2 - 1
                if k in replies:
                    todo.append((c.cycle + replies[k][0] * TE, replies[k][1]))
        while todo and c.cycle >= todo[0][0]:
            c.host_in[e] += [todo.pop(0)[1]]
        c.step(0x08 | (w(c.cycle + 1) & c.uo >> 7 & 1 if c.eng[e].run else 1) << 5, 0xFF)
    return c, t0, uo_changes(c, 7)


@pytest.mark.parametrize("ph,f", [(0, 1.0), (1, 1.1), (3, 0.9)])
def test_dali_gear_receive_and_answer_windows(ph, f):
    frames = [(10, 0xFF, 0x20, f), (90, 0x05, 0x90, f), (170, 0xA3, 0x11, f), (250, 0x01, 0x02, f)]
    c, t0, tx = gear_run(frames, {0: (0.5, 0xC4), 1: (13, 0x3B), 2: (30, 0x77), 3: (1, 0x01)}, ph)
    assert xl.dali_commands(entries(c, 1)) == [(a, d) for _, a, d, _ in frames]
    sent = dali_frames([x for x in tx if x[0] > t0], TE)
    assert [(s[0], s[1]) for s in sent] == [(0xC4, 8), (0x3B, 8), (0x01, 8)], sent      # the 30 TE one: too late
    for s, k in zip(sent, (0, 1, 3)):
        stop_end = t0 + (frames[k][0] + 34 * f + 4 * f) * TE
        d = (s[2] - stop_end) / TE
        want = 9.5 if k != 1 else 16.5
        assert abs(d - want) <= 0.7 + 3 * abs(f - 1) and 7 <= d <= 22, (k, d)
    clean(c, e=1)


def test_dali_gear_broken_frame_one_event_then_good():
    bad = dali_edges(0xBEEF, 16, 0, 1.0)[:11]
    bad.append((bad[-1][0] + 0.7, 1))
    low = [(0, 0), (30, 1)]                                           # bus held low (power fail / short)
    c, t0, tx = gear_run([(60, 0x12, 0x34, 1.0), (220, 0x56, 0x78, 1.0)], {}, 2, extra=[(5, bad), (150, low)])
    assert entries(c, 1) == [("ev", 3), 0x34, 0x12, ("ev", 3), 0x78, 0x56], entries(c, 1)
    assert [x for x in tx if x[0] > t0] == []
    clean(c, e=1)


@pytest.mark.parametrize("hz,pre", [(DHZ, 0), pytest.param(xl.HZ, 1, marks=pytest.mark.slow)])
def test_dali_master_and_gear_on_one_bus(hz, pre):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("dali", "dali_gear")],
                   {"dali.s:CLK_HZ": str(hz), "dali.s:PRE": str(pre), "dali_gear.s:CLK_HZ": str(hz),
                    "dali_gear.s:PRE": str(pre)})
    c = boot(img, 3, trace=False)

    def wire(t, ch):
        bus = (ch.uo >> 6 & ch.uo >> 7 & 1) if ch.eng[1].run else 1
        return 0x08 | bus << 5 | bus << 6, 0xFF
    run(c, 200, wire)
    c.host_in[0] += xl.dali_forward(xl.dali_short(5, True), 0x90)
    sent = False
    for _ in range(int(0.05 * hz)):
        c.step(*wire(c.cycle, c))
        if not sent and len(entries(c, 1)) == 2:
            c.host_in[1] += [0xE7]
            sent = True
    assert xl.dali_commands(entries(c, 1)) == [(0x0B, 0x90)]
    assert xl.dali_answer(entries(c, 0)) == ("reply", 0xE7)
    clean(c)
    clean(c, e=1)
