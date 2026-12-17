# host/examples/tt_demoboard/cleo_uart_echo.py in CPython: fake RP2350 (fake_rp2.py: clk_peri, PL011 divider, UART0 partner
# on ui_in[1] / uo_out[0]), the chip in the ISS. docs/DEMO_BOARD.md. Not a hardware test.
import pytest
from test_host_examples import run_example

NAME = "tt_demoboard/cleo_uart_echo"


def echo(tmp_path, monkeypatch, clk, *edit):
    return run_example(tmp_path, monkeypatch, NAME, clk, "uart_tx uart_rx", "uart",
                       {"CLK_HZ": str(clk), "BAUD": "500000", "uart_rx.s:RXPIN": "1"},
                       edit=[("CLK = 50_000_000 ", "CLK = %d " % clk), *edit])


@pytest.mark.parametrize("clk", [50_000_000, 48_000_000, 40_000_000])
def test_uart_echo_script(tmp_path, monkeypatch, capsys, clk):
    _, g, img = echo(tmp_path, monkeypatch, clk)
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
