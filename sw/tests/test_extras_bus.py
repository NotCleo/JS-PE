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
    assert len(prog("dali").words) == 54 and len(prog("dali_gear").words) == 58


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


@pytest.mark.parametrize("at", [8, 45, 60])
def test_dali_master_bus_held_low_after_the_send_began(at):
    # `at` TE after the frame starts: inside it, in the answer window, inside the answer
    c = boot(prog("dali", **DD), 1, trace=False)
    run(c, 50, lambda t, ch: (0x48, 0xFF))
    s = DaliSlave([("raw", 12, dali_edges(0xA5, 8, 0, 1.0))], TE)
    c.host_in[0] += xl.dali_forward(0x01, 0x02)
    t0 = None
    while t0 is None or c.cycle < t0 + 400 * TE:
        bus = s.feed(c.cycle + 1, c)
        if t0 is None and not c.uo >> 6 & 1:
            t0 = c.cycle
        low = t0 is not None and c.cycle > t0 + at * TE
        c.step(0x08 | (bus and not low) << 6, 0xFF)
    assert xl.dali_answer(entries(c, 0)) == ("stuck", None) and len(entries(c, 0)) == 1, entries(c, 0)
    s2 = DaliSlave([(0x3C, 9, 1.0)], TE)
    c.host_in[0] += xl.dali_forward(0x03, 0x04)
    for _ in range(int(0.045 * DHZ)):
        c.step(0x08 | s2.feed(c.cycle + 1, c) << 6, 0xFF)
    assert xl.dali_answer(entries(c, 0)[1:]) == ("reply", 0x3C), entries(c, 0)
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


@pytest.mark.parametrize("delay", [45, 55, 70])
def test_dali_gear_reply_to_one_frame_is_never_the_answer_to_the_next(delay):
    # the host answers frame 0 only while frame 1 is arriving: nothing may be sent for either
    frames = [(10, 0x01, 0xA0, 1.0), (90, 0x03, 0x90, 1.0), (170, 0x05, 0x91, 1.0)]
    c, t0, tx = gear_run(frames, {0: (delay, 0xC4), 2: (1, 0x5A)}, 1)
    assert xl.dali_commands(entries(c, 1)) == [(a, d) for _, a, d, _ in frames]
    sent = dali_frames([x for x in tx if x[0] > t0], TE)
    assert [(s[0], s[1]) for s in sent] == [(0x5A, 8)], sent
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


# ---------------- cec_init.s / cec_fol.s at a 500 kHz clock, prescale 1
from extras_models import CecInit, CecWatch, drives_low              # noqa: E402

CHZ = 500000
CD = {"CLK_HZ": CHZ, "PRE": 0}
MSC = CHZ / 1000.0


def test_cec_sizes():
    assert len(prog("cec_init").words) == 73 and len(prog("cec_fol").words) == 50


def cec_send(messages, model, ph=0, intruder=None, stuck=None, ms_run=None):
    # messages: [(blocks, retry)]; model: CecWatch; intruder(t) -> True: another device pulls
    c = boot(prog("cec_init", **CD), ph, trace=False)
    run(c, 20, lambda t, ch: (0x08, 0xFF))
    for blocks, retry in messages:
        c.host_in[0] += xl.cec_message(blocks, retry)
    nbits = sum(12 + 10 * len(b) for b, _ in messages) * 2.4 + 20 * len(messages)
    t_end = c.cycle + int((ms_run or nbits) * MSC)
    pull = False
    while c.cycle < t_end:
        t = c.cycle + 1
        line = not (drives_low(c, 4) or pull or (intruder and intruder(t, model)) or (stuck and stuck(t)))
        pull = model.step(t, int(line))
        line = line and not pull
        c.step(0x08, 0xFF if line else 0xEF)
    return c


@pytest.mark.parametrize("ph", [0, 2])
def test_cec_initiator_timing_ack_and_broadcast(ph):
    m = CecWatch(MSC, addr=4)
    msgs = [([0x04, 0x36], False), ([0x0F, 0x85, 0x00], False), ([0x05, 0x8F], False), ([0x04, 0x44, 0x41], True)]
    c = cec_send(msgs, m, ph)
    assert [[b[0] for b in x] for x in m.msgs] == [[0x04, 0x36], [0x0F, 0x85, 0x00], [0x05], [0x04, 0x44, 0x41]]
    assert [[b[1] for b in x] for x in m.msgs] == [[0, 1], [0, 0, 1], [0], [0, 0, 1]]
    ev = entries(c, 0)
    assert xl.cec_status(ev) == ["ok", "ok", "ok", "ok", "ok", "nack", "ok", "ok", "ok"], ev
    assert all(3.69 <= s <= 3.73 for s in m.starts)
    assert all(0.58 <= w <= 0.63 or 1.48 <= w <= 1.53 for w in m.lows)
    inner = [p for p in m.periods if p < 6]
    assert all(2.39 <= p <= 2.54 or 4.49 <= p <= 4.56 for p in inner), sorted(set(round(p, 3) for p in inner))
    clean(c)


def test_cec_initiator_gaps_between_messages():
    m = CecWatch(MSC, addr=4)
    falls, v = [], [1]
    orig = m.step

    def step(t, line):
        if v[0] and not line:
            falls.append(t)
        v[0] = line
        return orig(t, line)
    m.step = step
    c = cec_send([([0x04], False), ([0x04], False), ([0x04], True)], m, 3)
    gaps = [(b - a) / MSC for a, b in zip(falls, falls[1:]) if b - a > 6 * MSC]
    assert len(gaps) == 2 and 16.8 + 2.4 <= gaps[0] <= 16.8 + 2.8 and 7.2 + 2.4 <= gaps[1] <= 7.2 + 2.8, gaps
    clean(c)


def test_cec_initiator_arbitration_lost_and_rest_dropped():
    m = CecWatch(MSC, addr=0)

    def intruder(t, mod):
        # a second initiator with a lower address wins in the third bit of the first message
        return len(mod.msgs) == 1 and len(mod.bits) == 2 and mod.fall is not None and t - mod.fall < 1.5 * MSC
    c = cec_send([([0x40, 0x04, 0x01], False), ([0x40], False)], m, 0, intruder)
    assert xl.cec_status(entries(c, 0)) == ["lost", "ok"], entries(c, 0)
    clean(c)


def test_cec_initiator_stuck_bus_and_nack_drops_rest():
    m = CecWatch(MSC, addr=4, nack_block=0)
    c = cec_send([([0x04, 0x11, 0x22], False)], m, 2)
    assert xl.cec_status(entries(c, 0)) == ["nack"] and len(m.msgs[0]) == 1
    c = cec_send([([0x04, 0x11], False)], CecWatch(MSC, addr=4), 2, stuck=lambda t: True, ms_run=300)
    assert xl.cec_status(entries(c, 0)) == ["stuck"]
    assert not drives_low(c, 4)
    clean(c)


@pytest.mark.parametrize("how", ["bytes", "half", "events"])
def test_cec_initiator_drops_a_message_whose_next_block_is_late(how):
    # no block ever follows after a stretched gap: not enough host bytes, half a block, or an unread event
    m = CecWatch(MSC, addr=4)
    c = boot(prog("cec_init", **CD), 1, trace=False)
    run(c, 20, lambda t, ch: (0x08, 0xFF))
    msg = xl.cec_message([0x04, 0x11, 0x22, 0x33, 0x44, 0x55])
    cut = {"bytes": 2, "half": 3, "events": len(msg)}[how]
    c.host_in[0] += msg[:cut]
    falls, v, pull = [], 1, False
    t0, back = c.cycle, c.cycle + int(200 * MSC)
    sent = False
    while c.cycle < back + int(110 * MSC):
        t = c.cycle + 1
        if t >= back and not sent:
            sent = True
            n_before = len(falls)
            c.host_in[0] += msg[cut:] + xl.cec_message([0x04, 0x36])
        c.tx_block[0] = how == "events" and t < back
        line = not (drives_low(c, 4) or pull)
        pull = m.step(t, int(line))
        line = line and not pull
        if v and not line:
            falls.append(t)
        v = line
        c.step(0x08, 0xFF if line else 0xEF)
    n = 5 if how == "events" else 1
    assert xl.cec_status(entries(c, 0)) == ["ok"] * n + ["late"] + ["ok"] * 2, entries(c, 0)
    assert [[b[0] for b in x] for x in m.msgs] == [[0x04, 0x11, 0x22, 0x33, 0x44][:n], [0x04, 0x36]], m.msgs
    gaps = [(b - a) / MSC for a, b in zip(falls, falls[1:])]
    assert not [g for g in gaps if 2.75 < g < 4.4 or 4.6 < g < 16.8], gaps               # no block resumes inside a message
    clean(c)


def test_cec_broadcast_rejected():
    c = cec_send([([0x0F, 0x36], False)], CecWatch(MSC, addr=4, reject=True), 1)
    assert xl.cec_status(entries(c, 0)) == ["nack"]


def cec_fol_run(drivers, ph=0, until=None, block=None, **defs):
    c = boot(prog("cec_fol", **dict(CD, **defs)), ph, trace=False)
    run(c, 20, lambda t, ch: (0x08, 0xFF))
    changes, v = [], 1
    e = 1
    t_end = c.cycle + int(until * MSC)
    while c.cycle < t_end:
        t = c.cycle + 1
        mine = not drives_low(c, 7)
        if mine != v:
            changes.append((t, int(mine)))
            v = mine
        line = mine and not any(d.low(t) for d in drivers)
        c.tx_block[e] = bool(block and block(t))
        c.step(0x08, 0xFF if line else 0x7F)
    return c, changes


@pytest.mark.parametrize("ph,start,low,period", [(0, (3.7, 4.5), (1.5, 0.6), 2.4), (1, (3.5, 4.3), (1.3, 0.4), 2.05),
                                                 (3, (3.9, 4.7), (1.7, 0.8), 2.75)])
def test_cec_follower_tolerances_and_ack(ph, start, low, period):
    kw = dict(start=start, low=low, period=period)
    a = CecInit([0x04, 0x36], 3 * MSC, MSC, **kw)
    b = CecInit([0x05, 0x44, 0x41], a.end + 8 * MSC, MSC, **kw)       # another follower
    d = CecInit([0x4F, 0x85, 0x10], b.end + 8 * MSC, MSC, **kw)       # broadcast
    e = CecInit([0x14, 0x9F], d.end + 8 * MSC, MSC, gap=0.5, **kw)
    c, ch = cec_fol_run([a, b, d, e], ph, (e.end / MSC) + 5)
    got = xl.cec_receive(entries(c, 1))
    assert got == [([0x04, 0x36], "ok"), ([0x05, 0x44, 0x41], "ok"), ([0x4F, 0x85, 0x10], "ok"),
                   ([0x14, 0x9F], "ok")], got
    assert a.acked(ch) == [True, True] and b.acked(ch) == [False] * 3
    assert d.acked(ch) == [False] * 3 and e.acked(ch) == [True, True]
    clean(c, e=1)


def test_cec_follower_short_low_broken_message_and_full_host():
    glitch = CecInit([], 3 * MSC, MSC, start=(3.0, 3.4))
    cut = CecInit([0x04, 0x99, 0x01], 12 * MSC, MSC)
    cut.lows = cut.lows[:16]                                          # the initiator dies inside block 2
    ok = CecInit([0x04, 0x36], cut.end + 8 * MSC, MSC)
    c, ch = cec_fol_run([glitch, cut, ok], 2, ok.end / MSC + 5)
    got = xl.cec_receive(entries(c, 1))
    assert got == [([0x04], "broken"), ([0x04, 0x36], "ok")], got
    assert ok.acked(ch) == [True, True]
    m = CecInit([0x04, 1, 2, 3, 4, 5], 3 * MSC, MSC)
    c, ch = cec_fol_run([m], 0, m.end / MSC + 5, block=lambda t: True)
    a = m.acked(ch)
    assert a[0] and not a[-1] and c.eng[1].ovr == 1, a                # nothing is acknowledged that is not kept


@pytest.mark.parametrize("where", [1.5, 3.2])
def test_cec_follower_ignores_a_message_that_began_with_a_full_host(where):
    first = CecInit([0x04, 0x11, 0x22], 3 * MSC, MSC)                  # fills the FIFO nobody reads
    late = CecInit([0x04, 0x40, 0x04, 0x44], first.end + 8 * MSC, MSC)
    ok = CecInit([0x04, 0x36], late.end + 8 * MSC, MSC)
    free = late.lows[0][0] + (4.5 + where * 24.0) * MSC                # the host returns inside block `where`
    c, ch = cec_fol_run([first, late, ok], 1, ok.end / MSC + 5, block=lambda t: t < free)
    mine = [(t, v) for t, v in ch if late.lows[0][0] <= t < late.end]
    assert mine == [], mine                                            # never drives into the running message
    got = xl.cec_receive(entries(c, 1))
    assert got == [([0x04, 0x36], "ok")] and ok.acked(ch) == [True, True], (got, entries(c, 1))


def test_cec_follower_never_takes_a_later_block_for_a_lost_header():
    first = CecInit([0x05], 3 * MSC, MSC)                              # evt + 2 bytes stay in the FIFO
    m = CecInit([0x05, 0x11, 0x04, 0x14], first.end + 8 * MSC, MSC)    # not ours; its evt takes the last place
    free = m.lows[0][0] + (4.5 + 2 * 24.0 - 3) * MSC                   # the host returns before block 3 ends
    ok = CecInit([0x04, 0x36], m.end + 8 * MSC, MSC)
    c, ch = cec_fol_run([first, m, ok], 0, ok.end / MSC + 5, block=lambda t: t < free)
    assert m.acked(ch) == [False] * 4, m.acked(ch)
    assert xl.cec_receive(entries(c, 1))[-1] == ([0x04, 0x36], "ok") and ok.acked(ch) == [True, True]


@pytest.mark.parametrize("hz,pre", [(CHZ, 0), pytest.param(xl.HZ, 1, marks=pytest.mark.slow)])
def test_cec_initiator_and_follower_on_one_wire(hz, pre):
    img = assemble([os.path.join(PROG, n + ".s") for n in ("cec_init", "cec_fol")],
                   {"cec_init.s:CLK_HZ": str(hz), "cec_init.s:PRE": str(pre), "cec_fol.s:CLK_HZ": str(hz),
                    "cec_fol.s:PRE": str(pre)})
    c = boot(img, 1, trace=False)
    msgs = [([0x04, 0x44, 0x41], False)] if hz != CHZ else [([0x04, 0x44, 0x41], False), ([0x05, 0x36], False)]

    def wire(t, ch):
        low = drives_low(ch, 4) or drives_low(ch, 7)
        return 0x08, 0x6F if low else 0xFF
    run(c, 20, wire)
    for blocks, retry in msgs:
        c.host_in[0] += xl.cec_message(blocks, retry)
    run(c, int((20 + 90 * len(msgs)) * hz / 1000), wire)
    heard = [(msgs[0][0], "ok"), ([0x05], "broken")][:len(msgs)]      # nobody acknowledges 5: aborted
    assert xl.cec_receive(entries(c, 1)) == heard, entries(c, 1)
    want = ["ok"] * 3 + (["nack"] if len(msgs) > 1 else [])
    assert xl.cec_status(entries(c, 0)) == want, entries(c, 0)
    clean(c)
    clean(c, e=1)


# ---------------- sent_rx.s / sent_tx.s
from extras_models import sent_ref_crc, sent_edges, sent_pulses      # noqa: E402


def test_sent_sizes_and_crc_reference():
    assert len(prog("sent_rx").words) == 77 and len(prog("sent_tx").words) == 58
    r = random.Random(7)
    for _ in range(200):
        d = [r.randrange(16) for _ in range(r.randint(1, 6))]
        assert xl.sent_crc(d) == sent_ref_crc(d)


def sent_frame(r, nib=6, crc_xor=0):
    s, d = r.randrange(16), [r.randrange(16) for _ in range(nib)]
    return s, d, [s] + d + [sent_ref_crc(d) ^ crc_xor]


def sent_rx(frames, tick, ph=0, jitter=0.0, seed=0, hz=xl.HZ, **defs):
    c = boot(prog("sent_rx", TICK_NS=int(tick * 1000), CLK_HZ=hz, **defs), ph, trace=False)
    run(c, 30, lambda t, ch: (0x48, 0xFF))
    edges, end = sent_edges(frames, c.cycle + 200.3, tick, random.Random(seed), jitter, us=hz / 1e6)
    w = Wave(edges, 1)
    run(c, int(end - c.cycle) + int(60 * tick * hz / 1e6), lambda t, ch: (0x08 | w(t) << 6, 0xFF))
    return c


@pytest.mark.parametrize("factor,ph", [(1.0, 0), (1.2, 1), (0.8, 2)])
def test_sent_rx_tick_tolerance_pause_and_jitter(factor, ph):
    r = random.Random(ph)
    fr = [sent_frame(r) for _ in range(4)]
    fr += [(v, [v] * 6, [v] * 7 + [sent_ref_crc([v] * 6)]) for v in (0, 15)]            # shortest and longest
    wave = [(f[2], (None, 12, 130, 300)[k % 4], factor) for k, f in enumerate(fr)]
    c = sent_rx(wave, 3.0, ph, jitter=0.1, seed=ph)
    got = xl.sent_frames(entries(c, 0))
    assert got == [(s, d, "ok") for s, d, _ in fr], got
    clean(c)


@pytest.mark.parametrize("nib,tick", [(1, 3.0), (3, 12.0), pytest.param(6, 90.0, marks=pytest.mark.slow)])
def test_sent_rx_lengths_and_ticks(nib, tick):
    r = random.Random(nib)
    fr = [sent_frame(r, nib) for _ in range(2)]
    c = sent_rx([(f[2], 20, 1.0) for f in fr], tick, 3, NIB=nib)
    assert xl.sent_frames(entries(c, 0)) == [(s, d, "ok") for s, d, _ in fr]
    clean(c)


def test_sent_rx_bad_crc_bad_pulse_missing_nibble_and_recovery():
    r = random.Random(11)
    a, b, d, e = sent_frame(r), sent_frame(r, crc_xor=5), sent_frame(r), sent_frame(r)
    wave = [(a[2], 20, 1.0), (b[2], 20, 1.0), (d[2][:4] + [25] + d[2][5:], 20, 1.0), (e[2][:6], None, 1.0),
            (a[2], 20, 1.0), (e[2], 20, 1.0)]
    c = sent_rx(wave, 3.0, 1)
    got = xl.sent_frames(entries(c, 0))
    assert [g[2] for g in got] == ["ok", "crc", "pulse", "pulse", "ok", "ok"], got
    assert got[-2] == (a[0], a[1], "ok") and got[-1] == (e[0], e[1], "ok")  # the long pulse was the next sync
    clean(c)


@pytest.mark.parametrize("long", [32, 40, 56, 67, 70, 250, 440])
def test_sent_rx_long_pulse_inside_a_frame_is_rejected(long):
    # a pulse of `long` ticks where a nibble belongs: 8 * length wraps 16 bits from 55 ticks on
    r = random.Random(long)
    a, b = sent_frame(r), sent_frame(r)
    bad = a[2][:3] + [long - 12] + a[2][4:]
    c = sent_rx([(bad, 20, 1.0), (b[2], 20, 1.0), (a[2], 20, 1.0)], 3.0, 1)
    got = xl.sent_frames(entries(c, 0))
    assert got[0] == (a[0], a[1][:2], "pulse"), got                    # no nibble made of the long pulse
    assert [g for g in got if g[2] == "ok"] == got[-2:] == [(b[0], b[1], "ok"), (a[0], a[1], "ok")], got
    clean(c)


@pytest.mark.parametrize("pause", [42, 56, 70])
def test_sent_rx_pause_in_sync_range_costs_one_event_no_frame(pause):
    r = random.Random(pause)
    fr = [sent_frame(r) for _ in range(3)]
    c = sent_rx([(f[2], pause, 1.0) for f in fr], 3.0, 2)
    got = xl.sent_frames(entries(c, 0))
    assert [g for g in got if g[2] == "ok"] == [(s, d, "ok") for s, d, _ in fr], got
    assert [g[1] for g in got if g[2] != "ok"] == [[]] * (len(got) - 3) and len(got) <= 6, got
    clean(c)


@pytest.mark.parametrize("stall", [35000, 50000])
def test_sent_rx_late_host_flags_the_frame_and_recovers(stall):
    r = random.Random(stall)
    fr = [sent_frame(r) for _ in range(6)]
    c = boot(prog("sent_rx"), 1, trace=False)
    run(c, 30, lambda t, ch: (0x48, 0xFF))
    edges, end = sent_edges([(f[2], 20, 1.0) for f in fr], c.cycle + 200.3, 3.0)
    w, t0 = Wave(edges, 1), c.cycle + 30000
    for _ in range(int(end - c.cycle) + 10000):
        c.tx_block[0] = t0 <= c.cycle < t0 + stall                    # the host takes nothing
        c.step(0x08 | w(c.cycle + 1 - 1e-6) << 6, 0xFF)
    got, want = xl.sent_frames(entries(c, 0)), [(s, d, "ok") for s, d, _ in fr]
    assert all(g in want for g in got if g[2] == "ok"), got          # nothing wrong reported good
    assert got[0] == want[0] and got[-2:] == want[-2:] and any(g[2] != "ok" for g in got), got
    clean(c)


@pytest.mark.parametrize("tick,nib,ph", [(3.0, 6, 0), (3.0, 1, 3), (10.0, 4, 1)])
def test_sent_tx_timing_and_crc(tick, nib, ph):
    r = random.Random(ph)
    hz = 50000000 if tick == 3.0 else 10000000
    c = boot(prog("sent_tx", TICK_NS=int(tick * 1000), CLK_HZ=hz, NIB=nib), ph, trace=False)
    run(c, 30, lambda t, ch: (0x08, 0xFF))
    assert c.uo >> 6 & 1
    start = len(uo_changes(c, 6))
    T = tick * hz / 1e6
    fr = [sent_frame(r, nib) for _ in range(3)]
    for s, d, _ in fr:
        c.host_in[0] += xl.sent_bytes(s, d)
        run(c, int((56 + 27 * (nib + 2) + 60) * T), lambda t, ch: (0x08, 0xFF))
    p = sent_pulses(uo_changes(c, 6)[start:])
    per = nib + 4                                                     # sync, status, data, CRC, pause
    assert len(p) == 3 * per - 1
    for k, (s, d, n) in enumerate(fr):
        got = p[per * k:per * k + per - 1]
        assert all(abs(x[0] / T - round(x[0] / T)) <= 1.5 / T and abs(x[1] - 5 * T) <= 2 for x in got), got
        assert [round(x[0] / T) for x in got] == [56] + [12 + v for v in n]
    assert all(p[per * k + per - 1][0] >= 12 * T - 2 for k in range(2))
    clean(c)


@pytest.mark.parametrize("have", [1, 4, 6])
def test_sent_tx_late_byte_spoils_the_crc_and_reports(have):
    # a byte missing when its pulse is due: the frame must not read as good
    r = random.Random(have)
    c = boot(prog("sent_tx"), 1, trace=False)
    run(c, 30, lambda t, ch: (0x08, 0xFF))
    start, T = len(uo_changes(c, 6)), 150
    (s, d, n), (s2, d2, n2) = sent_frame(r), sent_frame(r)
    idle = lambda t, ch: (0x08, 0xFF)
    c.host_in[0] += xl.sent_bytes(s, d)[:have]
    run(c, 330 * T, idle)                                             # far longer than any pulse
    c.host_in[0] += xl.sent_bytes(s, d)[have:]
    run(c, 300 * T, idle)
    c.host_in[0] += xl.sent_bytes(s2, d2)
    run(c, 300 * T, idle)
    p = sent_pulses(uo_changes(c, 6)[start:])
    v = [round(x[0] / T) - 12 for x in p]
    assert v[8] == sent_ref_crc(d) ^ 1 and v[11:19] == n2, v          # frame 1 CRC wrong, frame 2 right
    assert v[have] > 27, v                                            # the stretched pulse
    assert entries(c, 0) == [("ev", 1)]
    clean(c)


def test_sent_tx_waveform_into_sent_rx():
    # two chips: both programs need the shared LFSR
    c = boot(prog("sent_tx"), 2, trace=False)
    run(c, 30, lambda t, ch: (0x08, 0xFF))
    start = len(uo_changes(c, 6))
    r = random.Random(3)
    fr = [sent_frame(r) for _ in range(3)]
    t0 = c.cycle
    for s, d, _ in fr:
        c.host_in[0] += xl.sent_bytes(s, d)
    run(c, 3 * 270 * 150 + 3000, lambda t, ch: (0x08, 0xFF))
    ch = uo_changes(c, 6)[start:]
    rx = boot(prog("sent_rx"), 1, trace=False)
    w = Wave([(t - t0 + rx.cycle + 100.4, v) for t, v in ch], 1)
    run(rx, ch[-1][0] - t0 + 3000, lambda t, _: (0x08 | w(t) << 6, 0xFF))
    got = xl.sent_frames(entries(rx, 0))
    assert got == [(s, d, "ok") for s, d, _ in fr], got
    clean(rx)


# ---------------- wiegand_tx.s / wiegand_rx.s at a 1 MHz clock, prescale 1 step = 1 clk
from extras_models import wiegand_edges, wiegand_pulses              # noqa: E402

WHZ = 1000000
WD = {"CLK_HZ": WHZ, "PRE": 0}


def test_wiegand_sizes_and_parity():
    assert len(prog("wiegand_tx").words) == 19 and len(prog("wiegand_rx").words) == 45
    w = xl.wiegand_26(0x5A, 0x1234)
    assert len(w) == 26 and sum(w[:13]) % 2 == 0 and sum(w[13:]) % 2 == 1
    assert xl.wiegand_parse(w) == {"bits": 26, "facility": 0x5A, "card": 0x1234, "parity_ok": True}
    w = xl.wiegand_34(0xBEEF, 1)
    w[5] ^= 1
    assert xl.wiegand_parse(w)["parity_ok"] is False


@pytest.mark.parametrize("nbits,ph", [(26, 0), (34, 1), (8, 2), (1, 3)])
def test_wiegand_tx_pulses(nbits, ph):
    r = random.Random(nbits)
    c = boot(prog("wiegand_tx", **WD), ph, trace=False)
    run(c, 30, lambda t, ch: (0x08, 0xFF))
    assert c.uo >> 6 & 3 == 3
    n6, n7 = len(uo_changes(c, 6)), len(uo_changes(c, 7))
    frames = [[r.randrange(2) for _ in range(nbits)] for _ in range(2)]
    for f in frames:
        c.host_in[0] += xl.wiegand_stream(f)
    run(c, (nbits + 5) * 2000 * 2 + 2000, lambda t, ch: (0x08, 0xFF))
    p = wiegand_pulses(uo_changes(c, 6)[n6:], uo_changes(c, 7)[n7:])
    assert [x[1] for x in p] == frames[0] + frames[1]
    assert all(49 <= x[2] <= 52 for x in p), p[:5]
    gaps = [b[0] - a[0] for a, b in zip(p, p[1:])]
    inner = gaps[:nbits - 1] + gaps[nbits:]
    assert all(abs(g - 2000) <= 1 for g in inner) and (nbits == 0 or gaps[nbits - 1] >= 8000)
    assert entries(c, 0) == [("ev", 1)] * 2
    clean(c)


def wg_rx(waves, ph=0, until=None, block=None):
    # waves: (d0 changes, d1 changes)
    c = boot(prog("wiegand_rx", **WD), ph, trace=False)
    run(c, 30, lambda t, ch: (0x68, 0xFF))
    w0, w1 = Wave(sorted(waves[0]), 1), Wave(sorted(waves[1]), 1)

    def line(t, ch):
        ch.tx_block[0] = bool(block and block(t))
        return 0x08 | w0(t) << 5 | w1(t) << 6, 0xFF
    run(c, until, line)
    return c


def wg_frames(specs, t0=500.4):
    d0, d1, t = [], [], t0
    for bits, kw in specs:
        a, b, t = wiegand_edges(bits, t, us=1.0, **kw)
        d0, d1, t = d0 + a, d1 + b, t + 12000
    return (d0, d1), int(t)


@pytest.mark.parametrize("ph,pulse,spacing", [(0, 50.0, 2000.0), (1, 20.0, 200.0), (2, 100.0, 4000.0), (3, 12.0, 64.0)])
def test_wiegand_rx_lengths_and_timings(ph, pulse, spacing):
    r = random.Random(ph)
    frames = [xl.wiegand_26(7, 4660), [r.randrange(2) for _ in range(34)], [1] * 8, [0], [r.randrange(2) for _ in range(75)]]
    kw = dict(pulse=pulse, spacing=spacing)
    waves, end = wg_frames([(f, kw) for f in frames])
    c = wg_rx(waves, ph, end + 200)
    assert xl.wiegand_receive(entries(c, 0)) == [(f, "ok") for f in frames]
    clean(c)


def test_wiegand_rx_both_low_stuck_and_recovery():
    good = xl.wiegand_26(1, 2)
    waves, end = wg_frames([(good, {}), (good, {}), (good, {})])
    t1 = 500 + 2000 * 26 + 12000
    both = ([(t1 - 6000, 0), (t1 - 5900, 1)], [(t1 - 6000, 0), (t1 - 5900, 1)])
    c = wg_rx((waves[0] + both[0], waves[1] + both[1]), 1, end + 200)
    got = xl.wiegand_receive(entries(c, 0))
    assert got == [(good, "ok"), ([], "both"), (good, "ok"), (good, "ok")], got
    d0 = [(1000, 0), (30000, 1)]                                      # D0 shorted for 29 ms
    a, b, t = wiegand_edges(good, 50000.3, us=1.0)
    c = wg_rx((d0 + a, b), 2, int(t) + 8000)
    assert xl.wiegand_receive(entries(c, 0)) == [([], "stuck"), (good, "ok")], entries(c, 0)
    clean(c)


@pytest.mark.parametrize("free,kept", [(90000, False), (60000, False), (57000, True)])
def test_wiegand_rx_late_report_never_joins_the_next_frame(free, kept):
    # the host reads nothing from inside frame a until `free`: that report waits; frame b is on the lines 64.5 ms on
    a, b, d = xl.wiegand_26(1, 2), xl.wiegand_26(3, 4), xl.wiegand_26(5, 6)
    waves, end = wg_frames([(a, {}), (b, {}), (d, {})])
    c = wg_rx(waves, 1, end + 200, block=lambda t: 1000 <= t < free)
    got = xl.wiegand_receive(entries(c, 0))
    assert got == [(a, "ok"), ([], "lost")] + [(b, "ok")] * kept + [(d, "ok")], got
    clean(c)


def test_wiegand_tx_into_wiegand_rx():
    img = assemble([os.path.join(PROG, n + ".s") for n in ("wiegand_tx", "wiegand_rx")],
                   {"wiegand_tx.s:CLK_HZ": str(WHZ), "wiegand_tx.s:PRE": "0", "wiegand_rx.s:CLK_HZ": str(WHZ),
                    "wiegand_rx.s:PRE": "0", "wiegand_rx.s:ENG": "1", "wiegand_rx.s:ORG": "64"})
    c = boot(img, 2, trace=False)

    def wire(t, ch):
        v = (ch.uo >> 6 & 3) if ch.eng[0].run and ch.cycle > 40 else 3
        return 0x08 | v << 5, 0xFF
    f = xl.wiegand_34(321, 54321)
    run(c, 100, wire)
    c.host_in[0] += xl.wiegand_stream(f)
    got = []
    for _ in range(34 * 2000 + 12000):
        c.step(*wire(c.cycle, c))
    got = xl.wiegand_receive(entries(c, 1))
    assert got == [(f, "ok")] and xl.wiegand_parse(got[0][0])["card"] == 54321, got
    clean(c)
    clean(c, e=1)


@pytest.mark.slow
def test_wiegand_default_builds_50mhz():
    # both programs as shipped (2 ms interval, 50 us pulses, 5 ms end, prescale 16), wired on one chip
    img = assemble([os.path.join(PROG, n + ".s") for n in ("wiegand_tx", "wiegand_rx")],
                   {"wiegand_rx.s:ENG": "1", "wiegand_rx.s:ORG": "64"})
    c = boot(img, 1, trace=False)

    def wire(t, ch):
        v = (ch.uo >> 6 & 3) if ch.eng[0].run and ch.cycle > 40 else 3
        return 0x08 | v << 5, 0xFF
    run(c, 100, wire)
    f = [1, 0, 1, 1, 0, 0, 1, 0, 1]                                    # 9 bits: one data byte and a remainder
    c.host_in[0] += xl.wiegand_stream(f)
    run(c, 9 * 100000 + 450000, wire)
    assert xl.wiegand_receive(entries(c, 1)) == [(f, "ok")], entries(c, 1)
    p = wiegand_pulses(uo_changes(c, 6), uo_changes(c, 7))
    assert [x[1] for x in p] == f and all(abs(w - 2500) <= 20 for _, _, w in p), p[:3]
    assert all(abs(b[0] - a[0] - 100000) <= 20 for a, b in zip(p, p[1:]))
    clean(c)
    clean(c, e=1)


# ---------------- i2s.s
from extras_models import I2sWire                                    # noqa: E402


def i2s_run(samples, adc=(), ph=0, half=16, frac=71, duplex=0, late=None, extra=2000, slots=None, block=None, td=0):
    defs = {"HALF": half, "FRAC": frac, "DUPLEX": duplex}
    if slots is None:
        img = prog("i2s", **defs)
    else:
        from test_sweep import build
        img = build("i2s", slots, dict(defs, ENG=0))
    c = boot(img, ph, trace=False)
    run(c, 30, lambda t, ch: (0x08, 0xFF))
    w = I2sWire(adc, td=td)
    stream = xl.i2s_pack(samples)
    if late is None:
        c.host_in[0] += stream
    sdin = [0]
    n = int(len(samples) * 16 * 2 * (half + frac / 256.0)) + extra

    def line(t, ch):
        ch.tx_block[0] = bool(block and block(t))
        sdin[0] = w.feed(t, ch)
        return 0x08 | sdin[0] << 6, 0xFF
    k = 0
    for i in range(n):
        if late is not None and stream and i >= late(k):
            c.host_in[0] += stream[:4]
            del stream[:4]
            k += 1
        c.step(*line(c.cycle + 1, c))
    return c, w


def test_i2s_sizes():
    assert len(prog("i2s").words) == 27 and len(prog("i2s", DUPLEX=1).words) == 31


@pytest.mark.parametrize("half,frac,ph", [(16, 71, 0), (17, 184, 1), (40, 0, 2)])
def test_i2s_tx_standard_format_and_rate(half, frac, ph):
    r = random.Random(half)
    s = [0x8001, 0x7FFE] + [r.getrandbits(16) for _ in range(30)]
    c, w = i2s_run(s, ph=ph, half=half, frac=frac)
    got = w.words()
    assert [x[0] for x in got[:32]] == [0, 1] * 16
    assert [x[1] for x in got[:31]] == s[:31]                        # the last LSB waits for a next sample
    per = 2 * (half + frac / 256.0)
    p = [b - a for a, b in zip(w.rises[:512], w.rises[1:512])]
    assert all(abs(x - per) <= 1.01 for x in p), (sorted(set(p)), w.rises[:4])
    assert abs((w.rises[480] - w.rises[0]) / 480 - per) < 0.01       # sample rate: no stretch at word changes
    high = [f - a for a, f in zip(w.rises, w.falls[1:500])]
    low = [b - f for f, b in zip(w.falls[1:500], w.rises[1:])]
    assert min(high) >= half - 1 and min(low) >= 9, (min(high), min(low))   # a late fall at a word change
    clean(c)


def test_i2s_underrun_is_silence_and_resumes():
    s = [0x1111, 0x2222, 0x3333, 0x4445, 0x5555, 0x6666]             # an odd last right word: its LSB moves
    frame = 64 * 20
    c, w = i2s_run(s, ph=1, half=20, frac=0, late=lambda k: (0, frame * 1 // 2, frame * 6)[k], extra=6 * frame)
    got = [x[1] for x in w.words()]
    want = [0x1111, 0x2222, 0x3333, 0x4444]
    k = got.index(0x5555) if 0x5555 in got else None
    assert k is not None and k % 2 == 0 and got[k + 1] == 0x6666, got
    assert got[:4] == want and set(got[4:k - 1]) == {0} and got[k - 1] == 1, got[:14]
    assert all(b - a == 40 for a, b in zip(w.rises, w.rises[1:]))     # BCLK never stops
    assert c.eng[0].ovr == 0


@pytest.mark.parametrize("stall", [1100, 1700, 6000])
def test_i2s_duplex_host_not_reading_stretches_and_keeps_channels(stall):
    r = random.Random(stall)
    s = [r.getrandbits(16) for _ in range(20)]
    adc = [r.getrandbits(16) for _ in range(20)]
    c, w = i2s_run(s, adc, 1, 16, 0, 1, extra=stall + 3000, block=lambda t: 3000 <= t < 3000 + stall)
    assert [x[1] for x in w.words()[:18]] == s[:18]
    rx = xl.i2s_unpack(entries(c, 0))
    assert rx[:18] == adc[:18] or rx[1:19] == adc[:18], (rx[:20], adc)
    assert min(b - a for a, b in zip(w.falls[1:], w.rises[1:])) >= 4     # the header's figure after a stretch


@pytest.mark.parametrize("half,frac,slots,td", [(16, 71, 0x44, 8), (20, 0, None, 5)])
def test_i2s_duplex_codec_output_delay(half, frac, slots, td):
    # SDIN td clk after the BCLK fall: 48 kHz needs two memory slots (D645; the default map reads td = 1 wrong)
    r = random.Random(td)
    adc = [r.getrandbits(16) for _ in range(16)]
    c, w = i2s_run([0x1234] * 16, adc, 1, half, frac, 1, slots=slots, td=td)
    rx = xl.i2s_unpack(entries(c, 0))
    assert rx[:14] == adc[:14] or rx[1:15] == adc[:14], (rx[:4], adc[:4])
    clean(c)


@pytest.mark.parametrize("half,ph", [(16, 0), (24, 3)])
def test_i2s_duplex(half, ph):
    r = random.Random(ph)
    s = [r.getrandbits(16) for _ in range(16)]
    adc = [r.getrandbits(16) for _ in range(16)]
    c, w = i2s_run(s, adc, ph, half, 0, 1)
    assert [x[1] for x in w.words()[:14]] == s[:14]
    rx = xl.i2s_unpack(entries(c, 0))
    assert rx[:14] == adc[:14] or rx[1:15] == adc[:14], (rx[:4], adc[:4])
    clean(c)


@pytest.mark.parametrize("duplex,slots,half", [(0, None, 12), (1, None, 16), (0, 0, 7), (1, 0, 9)])
def test_i2s_shortest_half_period(duplex, slots, half):
    # header: the shortest half period without a stretched BCLK at a word change
    for h, ok in ((half, True), (half - 1, False)):
        c, w = i2s_run([0xA5A5] * 12, half=h, frac=0, duplex=duplex, slots=slots, extra=0)
        p = {b - a for a, b in zip(w.rises[1:300], w.rises[2:301])}
        assert (p == {2 * h}) == ok, (h, p)
