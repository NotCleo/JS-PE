# host/examples/can.py and eth_arp.py run unchanged in CPython: fake rp2 / machine / ttboard (fake_rp2.py), the chip in
# the ISS behind the UART host link. CAN frames are also decoded by the independent node of models.py.
import os
import runpy
import sys
import pytest
from harness import ROOT, PROG, assemble
from jspe_iss import Chip
from models import CanNode
import fake_rp2


def run_example(tmp_path, monkeypatch, name, clk, prog, out, defs, wire=None):
    img = assemble([os.path.join(PROG, prog + ".s")], defs)
    (tmp_path / (out + ".bin")).write_bytes(img.bin_bytes())
    chip = Chip(direct=False)
    for e in chip.eng:
        e.trace = False
    saved = dict(sys.modules)
    try:
        w, _, _ = fake_rp2.install_board(chip, clk)
        if wire:
            wire(w)
        monkeypatch.setitem(sys.modules, "time", w.time)
        monkeypatch.chdir(tmp_path)
        g = runpy.run_path(os.path.join(ROOT, "host", "examples", name + ".py"))
    finally:
        monkeypatch.undo()
        for m in ("rp2", "machine", "uctypes", "ttboard", "ttboard.demoboard", "ttboard.mode", "jspe", "eth"):
            sys.modules.pop(m, None)
            if m in saved:
                sys.modules[m] = saved[m]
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
