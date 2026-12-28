# host/examples/can.py and eth_arp.py run unchanged in CPython: fake rp2 / machine / ttboard (fake_rp2.py), the chip in
# the ISS behind the UART host link. uart.py, manchester.py and bridge.py likewise. CAN frames are also decoded by the independent node of models.py.
import glob
import os
import re
import runpy
import sys
import pytest
from harness import ROOT, PROG, assemble
from jspe_iss import Chip
from models import CanNode
import fake_rp2


def run_example(tmp_path, monkeypatch, name, clk, prog, out, defs, wire=None, edit=(), ratio=2):
    # edit: (old, new) settings changed in a copy of the script
    img = assemble([os.path.join(PROG, p + ".s") for p in prog.split()], defs)
    (tmp_path / (out + ".bin")).write_bytes(img.bin_bytes())
    chip = Chip(direct=False)
    for e in chip.eng:
        e.trace = False
    saved = dict(sys.modules)
    try:
        w, _, _ = fake_rp2.install_board(chip, clk, pl011=True, ratio=ratio)
        if wire:
            wire(w)
        monkeypatch.setitem(sys.modules, "time", w.time)
        monkeypatch.chdir(tmp_path)
        path = os.path.join(ROOT, "host", "examples", name + ".py")
        if edit:
            src = open(path).read()
            for old, new in edit:
                assert src.count(old) == 1, old
                src = src.replace(old, new)
            path = str(tmp_path / "script.py")
            open(path, "w").write(src)
        g = runpy.run_path(path)
    finally:
        monkeypatch.undo()
        for m in ("rp2", "machine", "uctypes", "ttboard", "ttboard.demoboard", "ttboard.mode", "jspe", "eth"):
            sys.modules.pop(m, None)
            if m in saved:
                sys.modules[m] = saved[m]
    assert w.uart.div == 16 * ratio, "link bit is not exactly 16 clk"          # clk_peri and PL011 divider (D465)
    return chip, g, img


@pytest.mark.parametrize("prog", ["can", "can2b"])     # can2b.s has the same host interface for 11-bit frames
def test_can_example(tmp_path, monkeypatch, prog):
    node = CanNode(192, ack=False, flags=False)        # listens only: the ACKs come from the example and the chip
    dom = []

    def wire(w):
        def pins(c, ui, uio):
            chip_dom = c.uio_oe >> 4 & 1 and not c.uio_out >> 4 & 1
            pio_dom = any(s.sm.dirs.get(29) for s in w.sms.values())
            bus = 0 if chip_dom or pio_dom else 1
            node.observe(c.cycle, bus)
            w.ext[29] = bus
            if chip_dom:
                dom.append(c.cycle)
            return ui, uio & ~0x10 | bus << 4
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "can", 48_000_000, prog, "can", {"BIT": "192"}, wire)
    assert g["sent"] and g["received"] and g["ok"]
    assert node.frames == [(g["TX_ID"], list(g["TX_DATA"]), 0), (g["RX_ID"], list(g["RX_DATA"]), 0)], node.errors
    assert not node.errors and not g["link"].notes and dom


def test_eth_arp_example(tmp_path, monkeypatch):
    chip, g, img = run_example(tmp_path, monkeypatch, "eth_arp", 40_000_000, "eth_tx", "eth",
                               {"CLK_HZ": "40000000", "FBUF_N": "262"})
    assert (img.symbol("FBUF"), img.symbol("FBUF") + img.symbol("FBUF_N")) == (g["FBUF"], g["RXB"])
    assert g["RXB"] + g["SW"] * g["NS"] == img.symbol("MEM_DATA")
    assert g["ok"] and g["frame"] == g["request"].ljust(60, b"\0")
    assert not g["link"].notes and chip.erx.und == 0


def test_uart_example(tmp_path, monkeypatch, capsys):
    def wire(w):
        def pins(c, ui, uio):
            w.ext[33] = c.uo & 1                               # uo_out[0] -> GPIO33
            s = w.sms.get(0)
            return ui & ~0x80 | (s.sm.levels.get(24, 1) if s else 1) << 7, uio
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "uart", 48_000_000, "uart_tx uart_rx", "uart",
                          {"CLK_HZ": "48000000"}, wire)
    assert bytes(g["got"]) == g["msg"] and g["back"] == g["reply"], capsys.readouterr().out
    assert not g["link"].notes and not g["link"].events


def test_manchester_example(tmp_path, monkeypatch, capsys):
    def wire(w):
        def pins(c, ui, uio):
            w.ext[36] = c.uo >> 3 & 1                          # uo_out[3] -> GPIO36, relay -> GPIO21 -> ui_in[4]
            s = w.sms.get(0)
            return ui & ~0x10 | (s.sm.levels.get(21, 0) if s else 0) << 4, uio
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "manchester", 48_000_000, "manchester", "manchester",
                          {"BIT": "48"}, wire, edit=[("(1, 16, 200)", "(1, 16)")])     # 200 bytes: > 1 min, also ok
    out = capsys.readouterr().out
    assert out.count(" bytes: ok end-of-frame events 1") == 2 and "MISMATCH" not in out, out
    assert not g["link"].notes


def test_manchester_jumper_releases_ui_in4(tmp_path, monkeypatch, capsys):
    def wire(w):
        fake_rp2.Pin.calls.clear()

        def pins(c, ui, uio):
            w.ext[36] = c.uo >> 3 & 1
            return ui & ~0x10 | (c.uo >> 3 & 1) << 4, uio       # jumper uo_out[3] -> ui_in[4]
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "manchester", 48_000_000, "manchester", "manchester",
                          {"BIT": "48"}, wire, edit=[("(1, 16, 200)", "(1, 16)"), ("RELAY = True", "RELAY = False")])
    calls = fake_rp2.Pin.calls
    rel = [i for i, c in enumerate(calls) if c[0] == 21 and c[1] == (fake_rp2.Pin.IN,) and c[2] == {"pull": None}]
    rst = calls.index(("reset", False))
    assert rel and rel[0] < rst, "GPIO21 is not an input without pull before reset is released"
    assert not any(c[0] == 21 and fake_rp2.Pin.OUT in c[1] for c in calls)
    assert capsys.readouterr().out.count(" bytes: ok end-of-frame events 1") == 2


class SoftI2C:
    # bit-banged controller on an open-drain bus, quarter-bit steps, waits for a stretched SCL
    def __init__(self, scl, sda, freq, timeout):
        self.w, self.scl, self.sda, self.bus = fake_rp2.World.cur, 1, 1, (1, 1)
        self.w.i2c, self.q = self, self.w.sys_hz // freq // 4

    def set(self, scl, sda):
        self.scl, self.sda = scl, sda
        self.w.run(self.q)
        while scl and not self.bus[0]:
            self.w.run(8)

    def bit(self, b):
        self.set(0, self.sda)
        self.set(0, b)
        self.set(1, b)
        v = self.bus[1]
        self.set(1, b)
        return v

    def xfer(self, addr_rw, data):
        self.set(1, 1)
        self.set(1, 0)
        ok = True
        for b in bytes([addr_rw]) + bytes(data):
            for i in range(7, -1, -1):
                self.bit(b >> i & 1)
            ok = ok and not self.bit(1)
            if not ok:
                break
        self.set(0, self.sda)
        self.set(0, 0)
        self.set(1, 0)
        self.set(1, 1)
        if not ok:
            raise OSError(5)

    def writeto(self, addr, data):
        self.xfer(addr << 1, data)

    def readfrom(self, addr, n):
        self.xfer(addr << 1 | 1, b"")


def test_bridge_i2c_uart_example(tmp_path, monkeypatch, capsys):
    def wire(w):
        w.i2c = None
        sys.modules["machine"].SoftI2C = SoftI2C

        def pins(c, ui, uio):
            w.ext[33] = c.uo & 1
            low = c.uio_oe & ~c.uio_out
            m = w.i2c
            scl, sda = (int(not low >> n & 1 and (v if m else 1)) for n, v in
                        ((6, m and m.scl), (5, m and m.sda)))
            if m:
                m.bus = (scl, sda)
            return ui, uio & ~0x60 | scl << 6 | sda << 5
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "bridge", 48_000_000, "bridge_i2c_uart", "bridge", {"UBIT": "48"}, wire)
    out = capsys.readouterr().out
    assert bytes(g["got"]) == g["msg"] and "read NACKed: ok" in out, out
    assert "(must be empty): b'' b''" in out and not g["link"].notes and not g["link"].events


def test_bridge_uart_spi_example(tmp_path, monkeypatch, capsys):
    bits, sck = [], [0]

    def wire(w):
        sys.modules["machine"].SoftI2C = SoftI2C
        fake_rp2.Pin.calls.clear()

        def pins(c, ui, uio):
            s = w.sms.get(0)
            k = c.uio_out >> 3 & 1
            if k and not sck[0] and not c.uio_out & 1:       # SCK rising, CS low: MOSI
                bits.append(c.uio_out >> 1 & 1)
            sck[0] = k
            return ui & ~0x80 | (s.sm.levels.get(24, 1) if s else 1) << 7, uio
        w.pins = pins
    _, g, _ = run_example(tmp_path, monkeypatch, "bridge", 48_000_000, "bridge_uart_spi", "bridge",
                          {"UBIT": "48", "BIT": "8"}, wire, edit=[('BRIDGE = "i2c_uart"\n', 'BRIDGE = "uart_spi"\n')])
    got = bytes(int("".join(map(str, bits[i:i + 8])), 2) for i in range(0, len(bits), 8))
    assert got == g["msg"] and not g["link"].notes and not g["link"].events, capsys.readouterr().out
    released = {c[0] for c in fake_rp2.Pin.calls if c[1] == (fake_rp2.Pin.IN,) and c[2] == {"pull": None}}
    assert released >= {25, 26, 27, 28}                      # uio[0:3]: driven by the chip


@pytest.mark.parametrize("path", sorted(glob.glob(os.path.join(ROOT, "host", "examples", "**", "*.py"), recursive=True)),
                         ids=os.path.basename)
def test_clock_and_pio_rules(path):
    # every script, run above or not: link UART exact at any CLK (clk_peri on the system PLL), PIO can reach its pins
    src = "\n".join(l.split("#")[0] for l in open(path).read().splitlines())
    assert re.search(r"^f = machine\.freq\(\)\nassert f % .*\n(.*\n)*?machine\.freq\(f, f\)", src, re.M)
    # start-up order (D625): no ui_in or uio pin driven by the firmware, reset held before the clock changes
    at = [src.index(x) for x in ("tt.mode = RPMode.ASIC_MANUAL_INPUTS", ".enable()", "tt.reset_project(True)", "tt.uio_oe_pico.value = 0",
                                 "tt.clock_project_PWM(", "jspe.Link(", "tt.reset_project(False)")]
    assert at == sorted(at) and not re.search(r"Pin\(\w+, Pin\.IN\)", src)
    if "import eth" in src:                                # RX samples on both edges of clk: 50 % duty
        assert "assert f % (2 * CLK) == 0" in src
    if "StateMachine(" in src and re.search(r"(_base|jmp_pin)=Pin\((3[2-9]|4\d)\)", src):
        assert 0 <= src.find("rp2.PIO(0).gpio_base(Pin(16))") < src.index("rp2.StateMachine(")
