# host/jspe.py on the fake RP2350 (D468): reload while a stream is full, DMA ring wrap, bad images and arguments, bounded
# waits. Both link ports where it matters. Simulated, not a hardware test.
import json
import struct
import pytest
from harness import assemble_text
from jspe_iss import Chip
import fake_rp2
import test_pio_link as P
import test_uart_link as U
import eth

ECHO = """
.engine %d
.entry l
.code
.org %d
l:      @hrx  : pull R0
        @htx  : push R0
        jmp   l
"""
SPIN = """
.engine 0
.entry l
.code
l:      jmp   l
"""


def world(port):
    if port == "uart":
        c, w, k = U.world()
        k.sync()
    else:
        c, w, _, k = P.world()
    return c, w, k


def fill(c, w, k):
    # stream 0 selected and its RX FIFO nearly full: H_RDY = 1, nothing queued on the host side
    k.send(0, b"abc")
    w.run(20_000)
    assert c.uo >> 5 & 1 == 1 and k.port.txdone()


def echoes(w, k, e, data):
    k.send(e, data)
    for _ in range(200):
        w.run(200)
        k.poll()
    return k.recv(e) == data


@pytest.mark.parametrize("port", ["uart", "pio"])
def test_reload_while_its_stream_is_full(tmp_path, port):
    c, w, k = world(port)
    p = U.write_bin(tmp_path, assemble_text(ECHO % (0, 0)).bin_bytes())
    k.load(p)
    k.op(0x21)                                           # STOP: nothing empties the FIFO
    fill(c, w, k)
    k.load(p)
    w.run(200)                                           # PIO: the last byte may still be on the wire
    assert c.eng[0].run and echoes(w, k, 0, b"again") and not k.notes


@pytest.mark.parametrize("port", ["uart", "pio"])
def test_load_one_engine_while_another_stream_is_full(tmp_path, port):
    # engine 0 runs and never reads: H_RDY stays high through the whole load of engine 1
    c, w, k = world(port)
    k.load(U.write_bin(tmp_path, assemble_text(SPIN).bin_bytes()))
    fill(c, w, k)
    k.load(U.write_bin(tmp_path, assemble_text(ECHO % (1, 64)).bin_bytes(), "e1.bin"), keep=True)
    w.run(200)
    assert c.uo >> 5 & 1 == 1 and c.eng[0].run and c.eng[1].run and c.eng[0].ovr == 0
    k.op_noflow(1)                                       # SEL 1: CTS would hold it back as well
    assert echoes(w, k, 1, b"other") and not k.notes


def test_cts_is_back_on_after_load(tmp_path):
    c, w, k = world("uart")
    good = assemble_text(SPIN).bin_bytes()
    k.load(U.write_bin(tmp_path, good))
    assert k.port.u.flow == k.port.u.CTS
    i = good.index(b"\x05", 8)
    with pytest.raises(ValueError, match="clk"):         # the load fails after CTS went off
        k.load(U.write_bin(tmp_path, good[:6] + struct.pack("<H", struct.unpack_from("<H", good, 6)[0] + 1) + good[8:i]
                           + b"\x06" + struct.pack("<I", 1) + good[i:]))
    assert k.port.u.flow == k.port.u.CTS


@pytest.mark.parametrize("port", ["uart", "pio"])
def test_stop_and_reset_all_while_a_stream_is_full(tmp_path, port):
    # the end of host/scenario_board.py
    c, w, k = world(port)
    k.load(U.write_bin(tmp_path, assemble_text(SPIN).bin_bytes()))
    fill(c, w, k)
    k.op_noflow(0x2F, 0x1B, 0x5F)
    w.run(2_000)
    assert not c.eng[0].run and c.uo >> 5 & 1 == 0


@pytest.mark.parametrize("mode", [1, 0])
def test_dma_ring_goes_on_when_the_transfer_count_ends(mode):
    c, w, k = world("pio")
    d = k.port.dma
    assert d.mode == 1 and d.reload == k.port.N == 2 ** 28 - 1
    d._count = k.port.last = 10                          # 10 bytes before the end; a SYNC reply is 4
    d.mode = mode
    if mode == 0:                                        # normal mode: the channel stops, CHAIN_TO = itself or not
        k.sync()
        k.sync()
        with pytest.raises(OSError, match="no reply"):
            k.sync()
        return
    for i in range(6):
        k.sync()
        k.wrmem(3 * i, [i, 0x1B1B, 7])
        assert k.rdmem(3 * i, 3) == (i, 0x1B1B, 7)
    assert not k.notes and d._count > k.port.N - 200


def test_bad_images_are_refused_before_anything_is_sent(tmp_path):
    c, w, k = world("uart")
    good = assemble_text(ECHO % (0, 0)).bin_bytes()
    n = k.port.u.n
    for cut in range(5, len(good)):
        with pytest.raises(ValueError, match="truncated"):
            k.load(U.write_bin(tmp_path, good[:cut]))
    with pytest.raises(ValueError, match="trailing"):
        k.load(U.write_bin(tmp_path, good + b"\0"))
    assert k.port.u.n == n and not k.port.u.q
    k.load(U.write_bin(tmp_path, good))


@pytest.mark.parametrize("a, n", [(0, 0), (0, 257), (512, 1), (-1, 1)])
def test_memory_ranges(a, n):
    c, w, k = world("uart")
    with pytest.raises(ValueError, match="1-256 words"):
        k.rdmem(a, n)
    with pytest.raises(ValueError, match="1-256 words"):
        k.wrmem(a, [0] * n)


def test_a_late_reply_does_not_answer_the_next_command():
    c, w, k = world("uart")
    k.timeout_ms = -1                                    # gives up at once
    with pytest.raises(OSError, match="no reply"):
        k.rdreg(0x01)
    with pytest.raises(OSError, match="no reply"):
        k.rdmem(0, 4)
    k.timeout_ms = 2
    w.run(20_000)                                        # both replies are in the UART's buffer now
    k.wrmem(0, [5, 6])
    assert k.rdmem(0, 2) == (5, 6) and k.rdreg(0x08) == 0 and k.rd_len == 0
    k.reply = (0xC3, b"\1\2")
    k.sync()


@pytest.mark.parametrize("port, want", [("uart", 0), ("pio", 2)])       # LINK register: B = 16, B = 4
def test_a_reply_still_on_its_way_does_not_answer_the_next_command(port, want):
    c, w, k = world(port)
    k.wrreg(0x02, 0xE4)
    k.timeout_ms = -1
    with pytest.raises(OSError, match="no reply"):       # its reply is owed and has not arrived
        k.rdreg(0x02)
    k.timeout_ms = 2
    assert k.rdreg(0x01) == want and k.rdreg(0x02) == 0xE4


def test_a_lost_reply_is_waited_for_only_once():
    c, w, k = world("uart")
    k.timeout_ms = 1
    k.asked += 1                                         # a command whose reply never comes
    t = w.time.ticks_ms()
    assert k.rdreg(0x01) == 0 and w.time.ticks_diff(w.time.ticks_ms(), t) >= 1
    t = w.time.ticks_us()
    assert k.rdreg(0x01) == 0 and w.time.ticks_us() - t < 500


def test_scenario_board_ends_cleanly_when_the_stream_is_blocked(tmp_path, capsys):
    # the engine never reads: bytes stay queued in the host, the pads are released and a verdict is printed all the same
    c = Chip(direct=False)
    w, b, mods = fake_rp2.install_board(c, U.CLK, pl011=True)
    mods["jspe"].UartPort.drain_ms = 1                   # simulated ms
    (tmp_path / "s.bin").write_bytes(assemble_text(SPIN).bin_bytes())
    plan = {"name": "s", "clk_hz": U.CLK, "rp_ui": [3], "rp_uio": [], "timeout_us": 200, "expect": [],
            "steps": [{"t_us": 0, "send": [0, list(range(0x40, 0x50))]}]}
    (tmp_path / "s.json").write_text(json.dumps(plan))
    assert mods["scenario_board"].run(str(tmp_path / "s.json")) == "FAIL"
    assert capsys.readouterr().out.splitlines() == ["FAIL host data not taken: a stream stayed full", "FAIL s"]
    assert w.hold and b.pins.ui_in3.mode == fake_rp2.Pin.IN and c.eng[0].ovr == 0


def test_parser_drops_stream_bytes_without_a_stream():
    import jspe
    p = jspe.Parser()
    p.feed(b"xy\x1b\x1b" + b"\x1b\x02ab")
    assert p.rx == {2: bytearray(b"ab")} and p.dropped == 3


def test_waits_end_when_the_stream_is_blocked(tmp_path):
    c, w, k = world("uart")
    k.load(U.write_bin(tmp_path, assemble_text(SPIN).bin_bytes()))
    fill(c, w, k)
    with pytest.raises(OSError, match="do not leave"):
        k.set_rate(8)
    c, w, k = world("pio")
    k.load(U.write_bin(tmp_path, assemble_text(SPIN).bin_bytes()))
    k.send(0, b"12345678")
    k.port.drain_ms = 1
    with pytest.raises(OSError, match="does not drain"):
        k.port.brk()


def test_etx_send_refuses_a_frame_that_would_wrap_into_the_program():
    class Chip:
        ops = []
        wrmem = wrreg = lambda self, *a: self.ops.append(a)
    n = len(eth.mii_frame(bytes(100))) + 1 >> 1
    for fbuf in (512 - n + 1, -1):
        with pytest.raises(ValueError, match="does not fit"):
            eth.etx_send(Chip(), fbuf, bytes(100))
    assert not Chip.ops
    eth.etx_send(Chip(), 512 - n, bytes(100))
    assert sum(len(a[1]) for a in Chip.ops if isinstance(a[1], list)) == n
