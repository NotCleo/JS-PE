# joybus (demo of a new protocol, docs/05_demo_new_protocol.md): docs/spec/programs/joybus_dev.s against a console model and
# a reference decoder, both written from the bus description, not from the program.
import random
import pytest
from harness import prog, boot, simulate, deadline_delays
from trial_joybus_model import Console
import trial_joybus_ref as ref

IDENT = [0x05, 0x00, 0x02]
SENT, IDENTIFIED, UNKNOWN, BROKEN = 1, 2, 3, 4


def ev(n):
    return 0x100 | n


class Rig:
    def __init__(self, phase=0, us=50, low=0, **console):       # low: us the line is already low when the program starts
        self.img = prog("joybus_dev", CLK_HZ=us * 1000000)
        self.c = boot(self.img, phase=phase)
        self.con = Console(clk=us, **console)
        self.clk = us
        if low:
            self.con.hold(0, low)
        self.run(20)

    def run(self, us):
        def inputs(t, ch):
            v = self.con.step(ch.cycle + 1, ch.uio_oe >> 7 & 1 and not ch.uio_out >> 7 & 1)
            return 0x08, 0x7F | v << 7
        simulate(self.c, int(us * self.clk), inputs)

    def report(self, *data):
        self.c.host_in[0] += data
        self.run(12)

    def ask(self, cmd, us=None, bits=None, stop=True):
        # one command, then us of bus time (default: the reply and a pause); returns the reply the console read
        us = us or (165 if cmd == 0x01 else 130)
        t = self.c.cycle + 5
        end = self.con.send(t, [cmd], bits, stop)
        self.run((end - t) / self.clk + us)
        return self.con.reply(end)

    def events(self):
        return [v for _, v in self.c.host_out[0]]

    def clean(self):
        assert not any(e.ovr or e.trap or e.halted for e in self.c.eng)
        assert self.con.contention == 0


@pytest.mark.parametrize("phase", range(4))
def test_identify_and_state(phase):
    r = Rig(phase)
    assert r.ask(0x00) == IDENT
    assert r.ask(0x01) == [0, 0, 0, 0]                        # no report from the host yet
    r.report(0x90, 0x01, 0x50, 0xB0)
    assert r.ask(0x01) == [0x90, 0x01, 0x50, 0xB0]
    assert r.ask(0x01) == [0x90, 0x01, 0x50, 0xB0]            # repeated until the next report
    r.report(0xFF, 0x00, 0x80, 0x7F)
    assert r.ask(0xFF) == IDENT
    assert r.ask(0x01) == [0xFF, 0x00, 0x80, 0x7F]
    assert r.events() == [ev(e) for e in (IDENTIFIED, SENT, SENT, SENT, IDENTIFIED, SENT)]
    f = ref.decode(r.con.us())
    assert [(x.command, x.reply) for x in f] == [
        (0x00, IDENT), (0x01, [0] * 4), (0x01, [0x90, 0x01, 0x50, 0xB0]), (0x01, [0x90, 0x01, 0x50, 0xB0]),
        (0xFF, IDENT), (0x01, [0xFF, 0x00, 0x80, 0x7F])]
    assert all(3.9 <= x.delay <= 4.2 for x in f), [x.delay for x in f]
    r.clean()


@pytest.mark.parametrize("us", [40, 50, 85])
def test_wire_timing(us):
    # every cell of the reply is exactly 4 us, lows exactly 1 us, 3 us and 2 us (stop bit)
    r = Rig(us=us)
    r.report(0xA5, 0x3C, 0x00, 0xFF)
    assert r.ask(0x01) == [0xA5, 0x3C, 0x00, 0xFF]
    p = ref.pulses(r.con.changes)[9:]
    assert {c for _, _, c in p[:-1]} == {4 * us}
    assert {w for _, w, _ in p[:-1]} == {us, 3 * us} and p[-1][1] == 2 * us
    r.clean()


@pytest.mark.parametrize("seed", range(6))
def test_console_tolerance(seed):
    # console cells from 3.2 to 5 us with 0.1 us of jitter; the reference is not used: it allows only 3.5 to 4.5
    rnd = random.Random(seed)
    r = Rig(seed % 4, cell=(3.2, 3.6, 4.0, 4.4, 4.8, 5.0)[seed], jitter=0.1, seed=seed)
    for _ in range(2):
        rep = [rnd.randrange(256) for _ in range(4)]
        r.report(*rep)
        assert r.ask(0x01) == rep
        assert r.ask(rnd.choice([0x00, 0xFF])) == IDENT
    r.clean()


@pytest.mark.parametrize("cmd", [0x02, 0x03, 0x41, 0x7F, 0x80, 0xFE])
def test_unknown_command_gets_no_reply(cmd):
    r = Rig()
    assert r.ask(cmd, us=60) is None
    assert r.ask(0x00) == IDENT
    assert r.events() == [cmd, ev(UNKNOWN), ev(IDENTIFIED)]
    assert [x.reply for x in ref.decode(r.con.us())] == [None, IDENT]
    r.clean()


def test_long_unknown_command_is_one_unknown_command_or_a_broken_frame():
    # 0x03 with 12 more bytes: its ninth bit is not a stop bit when it is 0; nothing is ever answered
    r = Rig()
    for second, want in ((0x00, [ev(BROKEN)]), (0x80, [0x03, ev(UNKNOWN)])):
        n = len(r.events())
        t = r.c.cycle + 5
        end = r.con.send(t, [0x03, second] + [0x01] * 11)
        r.run((end - t) / 50 + 60)
        assert r.con.reply(end) is None and r.events()[n:] == want
    assert r.ask(0x00) == IDENT
    r.clean()


@pytest.mark.parametrize("cell", [2.0, 9.0, 14.0])
def test_wrong_bit_timing_gets_no_reply(cell):
    r = Rig(cell=cell)
    assert r.ask(0x01, us=80) is None
    r.con.cell = 4.0
    assert r.ask(0x00) == IDENT
    assert ev(BROKEN) in r.events() and r.events()[-1] == ev(IDENTIFIED)
    r.clean()


@pytest.mark.parametrize("bits", [1, 4, 7, 8])
def test_cut_off_command(bits):
    r = Rig()
    assert r.ask(0x01, us=60, bits=bits, stop=False) is None
    assert r.events() == [ev(BROKEN)]
    late = (r.c.host_out[0][0][0] - r.con.falls[bits - 1][0]) / 50
    assert 12 <= late < 13, late                              # given up 12 us after the last fall
    assert r.ask(0x00) == IDENT
    r.clean()


def test_line_held_low():
    # 1 ms low: one event, no reply; a report sent meanwhile is in the first answer after the release
    r = Rig()
    t = r.con.hold(r.c.cycle + 5, 1000)
    r.run(500)
    r.report(1, 2, 3, 4)
    r.run(495)
    assert r.events() == [ev(BROKEN)] and r.con.reply(0) is None
    r.run(10)
    assert t < r.c.cycle and r.ask(0x01) == [1, 2, 3, 4]
    r.clean()


def test_line_low_when_the_program_starts():
    r = Rig(low=100)
    r.report(1, 2, 3, 4)
    r.run(80)
    assert r.con.lv == 1 and r.events() == [] and r.con.reply(0) is None
    assert r.ask(0x01) == [1, 2, 3, 4]
    r.clean()


@pytest.mark.parametrize("after", [101, 102.5])               # us after the command: in our stop bit, just after it
def test_line_pulled_low_at_the_end_of_a_reply(after):
    r = Rig()
    t = r.c.cycle + 5
    end = r.con.send(t, [0x00])
    r.con.hold(end + after * 50, 200)
    r.run(33 + 200)
    r.report(1, 2, 3, 4)
    r.run(100)
    assert r.con.lv == 1 and r.ask(0x01) == [1, 2, 3, 4]
    assert not any(e.ovr or e.trap or e.halted for e in r.c.eng)


@pytest.mark.parametrize("seed", range(3))
def test_host_bytes_at_any_moment_never_tear_a_report_or_cost_a_frame(seed):
    # a new report every poll, its bytes at random times, also right around the first fall of a command; commands
    # that start with a 1 are the hard case: their first low is only 1 us long
    rnd = random.Random(seed)
    r = Rig(seed)
    given, whole, last = [[0] * 4], [0], 0                    # whole: clock of each report's last byte
    feed = []

    def inputs(t, ch):
        while feed and feed[0][0] <= ch.cycle:
            r.c.host_in[0].append(feed.pop(0)[1])
        v = r.con.step(ch.cycle + 1, ch.uio_oe >> 7 & 1 and not ch.uio_out >> 7 & 1)
        return 0x08, 0x7F | v << 7
    for k in range(12):
        rep = [k + 1, rnd.randrange(256), rnd.randrange(256), (k + 1) ^ 0xFF]
        given.append(rep)
        t = r.c.cycle + 400
        gap = rnd.choice([160, 170, 400, 2000])                # a byte takes 160 clk on the host link
        first = t - rnd.randrange(-20, 3 * gap)
        feed += [(first + i * gap, v) for i, v in enumerate(rep)]
        whole.append(first + 3 * gap)
        cmd = rnd.choice([0x01, 0x01, 0xFF])
        end = r.con.send(t, [cmd])
        simulate(r.c, int(end - r.c.cycle) + 7600, inputs)
        got = r.con.reply(end)
        if cmd == 0xFF:
            assert got == IDENT, k
        else:
            assert got in given and given.index(got) >= last, (k, got)
            last = given.index(got)
            assert last >= max(i for i, w in enumerate(whole) if w < t), k     # never older than the frame's start
    assert last >= 8
    r.clean()


@pytest.mark.parametrize("start", [-70, -65])
def test_first_fall_around_a_host_byte(start):
    # the fourth byte of a report is the longest way through idle
    r = Rig()
    for d in range(start, 30, 10):
        r.report(1, 2, 3)
        t = r.c.cycle + 100
        end = r.con.send(t, [0xFF])

        def inputs(_, ch):
            if ch.cycle == t + d:
                r.c.host_in[0].append(4)
            v = r.con.step(ch.cycle + 1, ch.uio_oe >> 7 & 1 and not ch.uio_out >> 7 & 1)
            return 0x08, 0x7F | v << 7
        simulate(r.c, 7900, inputs)
        assert r.con.reply(end) == IDENT, d
    r.clean()


def test_full_host_fifo_never_blocks_the_bus():
    r = Rig()
    r.c.tx_block = [True] * 4                                 # the host reads nothing
    for _ in range(5):
        assert r.ask(0x00) == IDENT
    assert r.ask(0x01) == [0] * 4
    assert r.ask(0x02, us=40) is None
    r.c.tx_block = [False] * 4
    r.run(5)
    assert r.events() == [ev(IDENTIFIED)] * 4                 # the FIFO holds four, the others are left out
    r.clean()


def test_deadlines_hold_in_the_simulator():
    r = Rig()
    r.report(1, 2, 3, 4)
    for cmd in (0x00, 0x01, 0xFF, 0x02):
        r.ask(cmd)
    for d in (0, 10, 20, 30):                                 # the fourth byte of a report just before a first fall
        r.report(1, 2, 3)
        r.c.host_in[0].append(4)
        r.con.send(r.c.cycle + d, [0x02])
        r.run(60)
    seen = 0
    for d in r.img.deadlines:
        got = deadline_delays(r.c, d)
        seen += len(got) > 0
        assert all(x <= d["bound"] for x in got), (d["line"], got[:5])
    assert seen == len(r.img.deadlines)


def test_host_example(tmp_path, monkeypatch):
    # host/examples/joybus.py with load() / send() / recv() on a simulated board; a console polls all the time
    from test_host_examples import run_example
    con, asked = Console(clk=48), []

    def wire(w):
        def pins(c, ui, uio):
            t = c.cycle + 1
            if c.eng[0].run and (not asked or t > asked[-1][1] + 160 * 48):
                cmd = (0x00, 0x01, 0x01, 0x02)[len(asked) % 4]
                asked.append((cmd, con.send(t + 48 * 10, [cmd])))
            return ui, uio & 0x7F | con.step(t, c.uio_oe >> 7 & 1 and not c.uio_out >> 7 & 1) << 7
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "joybus", 48_000_000, "joybus_dev", "joybus",
                          {"CLK_HZ": "48000000"}, wire, edit=[("MS = 2 ", "MS = 1 ")])
    ends = [e for _, e in asked] + [float("inf")]
    got = [(cmd, con.reply(a, b)) for (cmd, a), b in zip(asked, ends[1:])][:-1]
    states = [bytes(r) for cmd, r in got if cmd == 0x01]
    assert [r for k, r in enumerate(states) if states.index(r) == k][-2:] == [b"\xA0\0\x50\xB0", b"\x10\x01\xFF\x01"], got
    assert all(r == IDENT for cmd, r in got if cmd == 0x00) and all(r is None for cmd, r in got if cmd == 0x02)
    assert g["seen"].count(BROKEN) == 0 and g["seen"].count(SENT) >= 3 and set(g["unknown"]) == {2}
    assert not g["link"].notes and con.contention == 0
