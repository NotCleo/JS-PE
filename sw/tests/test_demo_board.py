# host/examples/tt_demoboard/cleo_uart_echo.py in CPython: fake RP2350 (fake_rp2.py: clk_peri, PL011 divider, UART0 partner
# on ui_in[1] / uo_out[0]), the chip in the ISS. docs/DEMO_BOARD.md. Not a hardware test.
import pytest
from test_host_examples import run_example, fake_rp2

NAME = "tt_demoboard/cleo_uart_echo"


def echo(tmp_path, monkeypatch, clk, *edit, ratio=2):
    return run_example(tmp_path, monkeypatch, NAME, clk, "uart_tx uart_rx", "uart",
                       {"CLK_HZ": str(clk), "BAUD": "500000", "uart_rx.s:RXPIN": "1"},
                       edit=[("CLK = 50_000_000 ", "CLK = %d " % clk), *edit], ratio=ratio)


# ratio: system clock / clk as the firmware picks it (_get_best_rp2040_freq)
@pytest.mark.parametrize("clk, ratio", [(50_000_000, 2), (48_000_000, 2), (40_000_000, 2), (25_000_000, 4)])
def test_uart_echo_script(tmp_path, monkeypatch, capsys, clk, ratio):
    _, g, img = echo(tmp_path, monkeypatch, clk, ratio=ratio)
    assert capsys.readouterr().out.splitlines() == [
        "SYNC ok, ID 0x4A10",
        "MEM   8 words at 0x000 ok",
        "MEM   8 words at 0x010 ok",
        "loaded uart.bin - engines 0 and 1 running",
        "partner got: b'hello Cleo\\n' ok",
        "host got:    b'echo me \\x1b back\\n' ok",
        "echo back:   b'echo me \\x1b back\\n' ok",
        "events [] notices []"]
    assert img.clk == clk and len(img.words) == 16


def test_warm_reload_with_the_selected_stream_full(tmp_path, monkeypatch):
    # H_RDY = 1 holds back a UART with CTS, the STOP and RST of a new load too (HOSTIF 1)
    chip, g, _ = echo(tmp_path, monkeypatch, 50_000_000, ("code, ms=200", "code, ms=5"))
    g["op"](0x21)                                          # STOP engine 0: nothing drains its RX FIFO
    g["send"](0, b"abc")
    fake_rp2.World.cur.run(20_000)
    assert chip.uo >> 5 & 1 == 1 and g["link"].txdone()    # H_RDY = 1, nothing queued
    g["load"](str(tmp_path / "uart.bin"))
    assert g["link"].txdone() and chip.eng[0].run and chip.eng[1].run and g["link"].flow == fake_rp2.UART.CTS
    fake_rp2.World.cur.run(20_000)
    g["partner"].read()
    g["send"](0, b"again\n")
    assert g["partner_read"](6) == b"again\n" and not g["rx"].notes


def test_reload_raises_when_queued_data_cannot_drain(tmp_path, monkeypatch):
    chip, g, _ = echo(tmp_path, monkeypatch, 50_000_000, ("DRAIN_MS = 200", "DRAIN_MS = 1"))
    g["op"](0x21)
    g["send"](0, bytes(range(0x40, 0x50)))
    with pytest.raises(OSError, match="does not drain"):
        g["load"](str(tmp_path / "uart.bin"))
    assert g["link"].flow == fake_rp2.UART.CTS and chip.eng[0].ovr == 0
