# fpga/tools/cleo_pc.py against the simulator: assemble, load with read-back, start, send (pytest)
import argparse, os, sys, types
import pytest

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "fpga", "tools"), os.path.join(ROOT, "sw")]
import cleo_pc                                                  # noqa: E402
from jspe_iss import Chip, HostLink                             # noqa: E402


class IssSerial:
    # what cleo_pc needs of serial.Serial; every write or read runs the chip
    def __init__(self):
        self.c, self.h, self.uo = Chip(direct=False), HostLink(16), []

    def run(self, n):
        for _ in range(n):
            self.c.step(0x80 | self.h.level(self.c) << 3, (~self.c.uio_oe | self.c.uio_out) & 0xFF)
            self.h.sample(self.c)
            self.uo.append(self.c.uo & 1)

    def write(self, b):
        self.h.send(b)

    def flush(self):
        while not self.h.idle():
            self.run(50)

    in_waiting = 0

    def read(self, n):
        self.flush()
        self.run(400)
        d, self.h.got = bytes(self.h.got), []
        return d


def args(**k):
    return argparse.Namespace(**dict(dict(D=[], send=None, listen=0), **k))


def test_load_and_send(capsys):
    s = IssSerial()
    k = cleo_pc.PcLink(s, 50_000_000)
    cleo_pc.run(k, args(cmd="load", files=[os.path.join(ROOT, "docs/spec/programs/uart_tx.s")], send="0:55"))
    assert "link ok" in capsys.readouterr().out
    s.flush()
    s.run(1200)
    u = s.uo[len(s.uo) - 1200 - 200:]
    k0 = u.index(0)
    assert [u[k0 + 25 + 50 * i] for i in range(10)] == [0, 1, 0, 1, 0, 1, 0, 1, 0, 1]      # 0x55 at 1 Mbaud


PROGS = os.path.join(ROOT, "docs/spec/programs")


@pytest.mark.parametrize("clk", [50_000_000, 40_000_000])
def test_clk_hz_follows_clk(clk):
    uart = [os.path.join(PROGS, "uart_tx.s")]
    assert cleo_pc.build(uart, [], clk).clk == clk
    assert cleo_pc.build(uart, ["BAUD=115200"], clk).clk == clk
    assert cleo_pc.build(uart, ["CLK_HZ=48000000"], clk).clk == 48_000_000            # -D wins
    assert cleo_pc.build(uart, ["uart_tx.s:CLK_HZ=48000000"], clk).clk == 48_000_000
    assert cleo_pc.build([os.path.join(PROGS, "pwm.s")], ["PERIOD=50000"], clk).clk is None      # no CLK_HZ in it


def test_load_at_40_mhz(capsys):
    cleo_pc.run(cleo_pc.PcLink(IssSerial(), 40_000_000), args(cmd="load", files=[os.path.join(PROGS, "uart_tx.s")]))
    assert "loaded, read back and started" in capsys.readouterr().out


def test_show_decodes_notices(capsys):
    s = IssSerial()
    k = cleo_pc.PcLink(s, 50_000_000)
    s.write(b"\x1b\x7f")                    # undefined operation: link error notice
    cleo_pc.run(k, args(cmd="listen", listen=0.2))
    assert "0x8c (link error)" in capsys.readouterr().out


@pytest.mark.parametrize("cmd, said", [
    (["sync"], "no link to the chip (no reply c4)"), (["load", "nofile.bin"], "file not found: nofile.bin"),
    (["load", os.path.join(PROGS, "uart_tx.s"), "-D", "NOPE=1"], "cleo_pc: -D NOPE matches no .equ"),
    (["load", os.path.join(PROGS, "uart_tx.s"), "-D", "BAUD"], "cleo_pc: -D BAUD: write it as NAME=VALUE"),
    (["load", os.path.join(ROOT, "fpga/tools/cleo_pc.py"), "-D", "X=1"], "cleo_pc: "),
    (["send", "0", "zz"], "cleo_pc: ")])
def test_errors_are_one_line(monkeypatch, cmd, said):
    # a port that never answers; "load" then gets a chip that only answers sync
    class Dead:
        in_waiting = 0

        def __init__(self, *a, **k):
            pass

        def write(self, b):
            pass

        def read(self, n):
            return b"\x1b\xc4\x10\x4a" if cmd[0] == "load" else b""

        def flush(self):
            pass

        reset_input_buffer = flush

    monkeypatch.setitem(sys.modules, "serial", types.SimpleNamespace(Serial=Dead, SerialException=OSError))
    monkeypatch.setattr(sys, "argv", ["cleo_pc.py"] + cmd)
    monkeypatch.setattr(cleo_pc.PcLink, "timeout_ms", 50)
    with pytest.raises(SystemExit) as e:
        cleo_pc.main()
    assert str(e.value).startswith(said) and "\n" not in str(e.value)


def test_status_and_stop(capsys):
    s = IssSerial()
    k = cleo_pc.PcLink(s, 50_000_000)
    cleo_pc.run(k, args(cmd="status"))
    out = capsys.readouterr().out
    assert out.count("stopped") == 4 and "link: 16 clk per bit" in out and "engines 0 1 2 3 (0xe4)" in out
    assert "feeder: off" in out and "Ethernet receiver: off, 0 frames dropped" in out
    cleo_pc.run(k, args(cmd="load", files=[os.path.join(PROGS, "uart_tx.s")]))
    capsys.readouterr()
    cleo_pc.run(k, args(cmd="status"))
    out = capsys.readouterr().out
    assert "engine 0: PC" in out and "running, waiting" in out and out.count("stopped") == 3
    cleo_pc.run(k, args(cmd="stop"))
    assert capsys.readouterr().out == "engines 0-3 stopped and reset\n"
    assert not any(e.run for e in s.c.eng)


def test_status_decodes_every_flag(capsys):
    class Regs:
        def rdreg(self, r):
            return {1: 2, 2: 0x1B, 3: 0x81, 5: 0x0AF0, 8: 0x1 << 9 | 5, 9: 0xFD << 8 | 0xFF, 12: 5, 14: 300, 32: 1, 35: 0x107}.get(r, 0)
    cleo_pc.status(Regs())
    assert capsys.readouterr().out.splitlines() == [
        "link: 4 clk per bit", "engine 0: PC 5, running",
        "engine 1: PC 511, stopped, waiting, overrun, trap, halted, data to read by the engine, data for the PC",
        "engine 2: PC 0, stopped", "engine 3: PC 0, stopped", "memory slots 0-3: engines 3 2 1 0 (0x1b)",
        "signals G7-G0: 10000001", "inputs: ui_in 11110000, uio 00001010", "feeder: on, engine 2, 300 bytes left",
        "Ethernet receiver: on, 7 frames dropped, data lost"]


@pytest.mark.parametrize("files, D", [(["a.bin", "b.s"], []), (["b.s", "a.bin"], []), (["a.bin"], ["X=1"])])
def test_bin_alone(files, D):
    with pytest.raises(ValueError, match="without -D"):
        cleo_pc.run(cleo_pc.PcLink(IssSerial(), 50_000_000), args(cmd="load", files=files, D=D))


@pytest.mark.parametrize("send", ["4865", "4:48", "0:", ":48", "0x1:48", "0:zz"])
def test_bad_send_stops_before_the_load(send):
    k = cleo_pc.PcLink(IssSerial(), 50_000_000)
    k.load = lambda path: pytest.fail("loaded")
    with pytest.raises(ValueError, match="0-3|hex"):
        cleo_pc.run(k, args(cmd="load", files=[os.path.join(PROGS, "uart_tx.s")], send=send))


def test_no_temp_files_left(monkeypatch, tmp_path):
    monkeypatch.setattr(cleo_pc.tempfile, "tempdir", str(tmp_path))
    k = cleo_pc.PcLink(IssSerial(), 50_000_000)
    seen = []

    def fail(path):
        seen.append(os.path.exists(path))
        raise OSError("load read-back")
    k.load = fail
    with pytest.raises(OSError):
        cleo_pc.run(k, args(cmd="load", files=[os.path.join(PROGS, "uart_tx.s")]))
    assert seen == [True] and not list(tmp_path.iterdir())
