# I-34: host/jspe.py's hardware-UART path and host/scenario_board.py in CPython: fake machine.UART (8N1, CTS on H_RDY)
# and ttboard DemoBoard (sw/tests/fake_rp2.py) clocked with the ISS chip at sys = 2 x clk. Emulated only, not hardware.
import glob
import json
import os
import struct
import pytest
from harness import PROG, assemble, assemble_text
from jspe_iss import Chip
import fake_rp2

ESC = 0x1B
CLK = 48_000_000
LOOP = {"CLK_HZ": "48000000", "BAUD": "1000000"}
ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))


def world(ui=lambda c: 0x80, clk=CLK):
    c = Chip(direct=False)
    w, b, mods = fake_rp2.install_board(c, clk, ui=ui)
    b.reset_project(False)
    w.run(200)
    jspe = mods["jspe"]
    kw = dict(baudrate=clk // 16, tx=fake_rp2.Pin(20), rx=fake_rp2.Pin(37), cts=fake_rp2.Pin(38),
              flow=fake_rp2.UART.CTS, rxbuf=8192)
    k = jspe.Link(1, clk, **kw)
    k.timeout_ms = 2                                     # simulated ms
    return c, w, k


def write_bin(tmp_path, data, name="img.bin"):
    p = os.path.join(str(tmp_path), name)
    with open(p, "wb") as f:
        f.write(data)
    return p


def loop_img():
    return assemble([os.path.join(PROG, n + ".s") for n in ("uart_tx", "uart_rx")], LOOP)


@pytest.mark.parametrize("B", [16, 8, 4])
def test_uart_sync_set_rate_load_loopback(tmp_path, B):
    # uart_tx (E0) looped to uart_rx (E1) at 1 Mbaud: H_RDY (CTS) holds the host's UART when the stream is full
    c, w, k = world(ui=lambda c: (c.uo & 1) << 7)
    k.sync()
    if B != 16:
        k.set_rate(B)
    assert k.rdreg(0x01) == {16: 0, 8: 1, 4: 2}[B] and c.link.bit_time() == B
    k.load(write_bin(tmp_path, loop_img().bin_bytes()))
    held = []
    w.on_clk = lambda c: held.append(c.link.h_rdy) if not held or held[-1] != c.link.h_rdy else None
    data = bytes([ESC, 0x00, 0xFF] + [(37 * i) & 0xFF for i in range(40)] + [ESC, ESC])
    k.send(0, data)
    for _ in range(4000):
        k.poll()
        if len(k.rx.get(1, b"")) >= len(data):
            break
    assert bytes(k.rx.get(1, b"")) == data and not k.notes
    assert c.eng[0].ovr == 0 and c.eng[1].ovr == 0 and 1 in held


def test_uart_queued_data_then_noflow(tmp_path):
    # D258: data queued behind CTS (uart_tx at 1 Mbaud drains slower than the link) goes out first, still under
    # flow control, then the no-flow command: no byte dropped, no OVR, the command answered
    c, w, k = world(ui=lambda c: (c.uo & 1) << 7)
    k.sync()
    k.load(write_bin(tmp_path, loop_img().bin_bytes()))
    data = bytes([(29 * i + 3) & 0xFF for i in range(60)])
    k.send(0, data)
    assert k.port.u.q                                    # still queued behind CTS
    k.op_noflow(0x74)                                    # SYNC without flow control
    assert k.wait_reply(0xC4) == bytes([0x10, 0x4A])
    for _ in range(4000):
        k.poll()
        if len(k.rx.get(1, b"")) >= len(data):
            break
    assert bytes(k.rx.get(1, b"")) == data and not k.notes
    assert c.eng[0].ovr == 0 and c.eng[1].ovr == 0


def test_uart_noflow_blocked_stream_raises_keeps_data(tmp_path):
    # echo engine stopped: the queued data can never drain under CTS; cmd_noflow raises, drops nothing, no OVR
    c, w, k = world()
    k.sync()
    k.load(write_bin(tmp_path, assemble_text("""
.engine 0
.entry l
.code
l:      @hrx  : pull R0
        @htx  : push R0
        jmp   l
""").bin_bytes()))
    k.op(0x20 | 1)
    data = bytes(range(0x40, 0x48))
    k.send(0, data)
    w.run(20000)
    n = len(c.rx[0].q)
    assert (c.uo >> 5) & 1 == 1 and 3 <= n <= 4 and len(k.port.u.q) == len(data) - n
    k.port.drain_ms = 1                                  # simulated ms
    with pytest.raises(OSError, match="does not drain"):
        k.op_noflow(0x31)
    assert len(k.port.u.q) == len(data) - n and c.eng[0].ovr == 0 and not c.eng[0].run


def test_uart_load_returns_after_run(tmp_path):
    # D258: load() returns only once RUN is on the wire: the engines already run, nothing is left queued
    c, w, k = world()
    k.sync()
    k.load(write_bin(tmp_path, loop_img().bin_bytes()))
    assert not k.port.u.q and c.eng[0].run and c.eng[1].run


def records(img):
    d = img.bin_bytes()
    return d[:8], d[8:]


def test_uart_load_rejects_bad_images(tmp_path):
    c, w, k = world()
    k.sync()
    good = loop_img().bin_bytes()
    with pytest.raises(ValueError, match="version 1"):
        k.load(write_bin(tmp_path, b"JSPX" + good[4:]))
    with pytest.raises(ValueError, match="record type"):
        k.load(write_bin(tmp_path, good[:6] + struct.pack("<H", 1) + b"\x09"))
    k.sync()


def test_uart_load_rejects_wrong_clk(tmp_path):
    c, w, k = world()
    k.sync()
    img = assemble([os.path.join(PROG, n + ".s") for n in ("uart_tx", "uart_rx")], dict(LOOP, CLK_HZ="50000000"))
    assert img.clk == 50_000_000
    with pytest.raises(ValueError, match="assembled for clk 50000000"):
        k.load(write_bin(tmp_path, img.bin_bytes()))


def test_uart_load_rejects_corrupted_transfer(tmp_path):
    # one WRMEM data byte flipped on the wire: the read-back compare refuses the image
    c, w, k = world()
    k.sync()
    sent = []

    def flip(i, b):
        sent.append(b)
        return b ^ 0x10 if len(sent) == 40 else b         # inside the first WRMEM's words
    k.port.u.corrupt = flip
    with pytest.raises(OSError, match="load read-back"):
        k.load(write_bin(tmp_path, loop_img().bin_bytes()))


# ---------------- host/scenario_board.py on all scenarios ----------------
SCENARIOS = sorted(os.path.basename(p)[:-5] for p in glob.glob(os.path.join(ROOT, "scenarios", "*.yaml")))
SLOW = {"usb_enum"}                                       # 62.5 ms of chip time


def scenario_world(tmp_path, name):
    # the plan of one scenario, a board with the chip, and the partner models on its pins (r.t0 = clk of RUN starts them)
    import scenario as S
    src = os.path.join(ROOT, "scenarios", name + ".yaml")
    scn = S.load(src)
    img, _ = S.check(scn)
    S.run(src, backend="board", out_dir=str(tmp_path))
    plan = json.load(open(os.path.join(str(tmp_path), name + ".json")))
    c = Chip(direct=False)
    w, b, mods = fake_rp2.install_board(c, int(plan["clk_hz"]), pl011=True)

    # the devices the board leaves to an operator are the ISS backend's partner models; square = the board's PWM;
    # usb_host needs the RP2350 SETUP stand-in on the host link, which scenario_board.py does not run (usb_enum: skips)
    stim = [st for st in scn.get("stimulus", []) or []
            if st.get("partner", {}).get("model") not in ("square", "usb_host")]

    class Partners(S.Run):
        def _fire(self, st):
            if "partner" in st:
                S.Run._fire(self, {"partner": st["partner"]})

    r = Partners(dict(scn, stimulus=stim), img, c)
    r.stim = [st for st in r.stim if "partner" in st]
    r.fired = [False] * len(r.stim)
    r.t0 = 1 << 62                                        # no partner starts before the board's t0 (set after load)

    def pins(c, ui, uio):
        pui, puio = r.inputs()
        return b.rp_levels(pui & ~8 | ui & 8, puio)
    w.pins = pins
    return plan, c, w, b, mods, r


def board_run(tmp_path, name, capsys):
    plan, c, w, b, mods, r = scenario_world(tmp_path, name)
    jspe = mods["jspe"]
    load = jspe.Link.load

    def load_and_start_clock(self, path):
        load(self, path)
        assert any(e.run for e in c.eng) and not self.port.u.q   # D258: scenario time starts after RUN
        r.t0 = c.cycle                                    # partner time 0 = RUN on the wire, as in the ISS backend
    jspe.Link.load = load_and_start_clock
    capsys.readouterr()
    try:
        word = mods["scenario_board"].run(os.path.join(str(tmp_path), name + ".json"))
    finally:
        jspe.Link.load = load
    assert w.uart.div == 32                               # link bit = 16 clk exactly, also at 50 MHz (D465)
    out = capsys.readouterr().out
    return word, out, plan


@pytest.mark.parametrize("name", [pytest.param(n, marks=pytest.mark.slow) if n in SLOW else n for n in SCENARIOS])
def test_scenario_board_all(tmp_path, capsys, name):
    word, out, plan = board_run(tmp_path, name, capsys)
    lines = out.splitlines()
    judged = [l for l in lines if l.split(" ", 1)[0] in ("PASS", "FAIL", "SKIP") and l != "PASS " + name]
    assert not [l for l in lines if l.startswith("FAIL")], out
    assert len(judged) == len(plan["expect"])
    assert sum(l.startswith("PASS") for l in judged) == sum("skip" not in x for x in plan["expect"]), out
    partial = any("skip" in x for x in plan["expect"]) or any("operator" in s for s in plan["steps"])
    assert word == ("INCOMPLETE" if partial else "PASS"), out


def test_scenario_board_fails_without_partner(tmp_path, capsys):
    # uart_echo with the partner left unattached: its stream expect must fail on the board runner
    import scenario as S
    real = S.Run._fire

    def no_partner(self, st):
        if "partner" not in st:
            real(self, st)
    S.Run._fire = no_partner
    try:
        word, out, _ = board_run(tmp_path, "uart_echo", capsys)
    finally:
        S.Run._fire = real
    assert word == "FAIL" and "FAIL stream E1" in out, out


def test_send_rejects_an_engine_that_is_not_0_to_3():
    # ESC 0x04 is an error and keeps the old stream, ESC 0x2F is STOP for all engines: no byte may go out
    _, _, k = world()
    out = []
    k.op, k.port.data = lambda *b: out.append(b), out.append
    for e in (4, 0x2F, -1, None):
        with pytest.raises(ValueError, match="engine 0-3"):
            k.send(e, b"x")
    assert not out
