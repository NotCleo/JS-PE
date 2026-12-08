# S.BUS presets of uart_tx.s and uart_gap.s on the ISS against a line model (f12_design.md).
import os
import random
import sys
import pytest
from harness import prog, boot, simulate, ROOT, changes
from f12_models import sbus_bytes, sbus_cells, SbusLine, sbus_decode
from test_f11_sensor import stream, clean

sys.path.insert(0, os.path.join(ROOT, "host"))
import f12_layers as fl                                               # noqa: E402


def chans(seed):
    r = random.Random(seed)
    return [r.randrange(2048) for _ in range(16)]


def test_sbus_words():
    assert len(prog("uart_tx", **fl.SBUS_TX).words) == 10 and len(prog("uart_gap", **fl.SBUS_RX).words) == 25


@pytest.mark.parametrize("ch,flags", [([0] * 16, 0), ([2047] * 16, 0x0F), (chans(1), fl.SBUS_FAILSAFE | fl.SBUS_LOST),
                                      (chans(2), fl.SBUS_CH17)])
def test_sbus_host_matches_model(ch, flags):
    assert fl.sbus_frame(ch, flags) == sbus_bytes(ch, flags)


@pytest.mark.parametrize("ph", [0, 2])
def test_sbus_tx(ph):
    c = boot(prog("uart_tx", **fl.SBUS_TX), ph, trace=False)
    todo = fl.sbus_frame(chans(ph), fl.SBUS_CH18)
    want = list(todo)

    def f(t, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08, 0xFF
    simulate(c, 26 * 12 * 500, f)
    got = sbus_decode(changes(c, lambda uo, a, b: uo & 1))
    assert [b for _, b in got] == want == sbus_bytes(chans(ph), fl.SBUS_CH18)
    assert {b[0] - a[0] for a, b in zip(got, got[1:])} == {6000}       # back to back: 12 bits of 10 us
    clean(c)


def rx(chars, ph=0, scale=1.0, tail=40):
    c = boot(prog("uart_gap", **fl.SBUS_RX), ph, trace=False)
    line = SbusLine(chars, bit=500.0 * scale, t0=c.cycle + 2000)
    simulate(c, int(line.end - c.cycle + tail * 500), line.inputs)
    return c, fl.sbus_parse(stream(c, 1))


def frame(ch, flags, idle=400):
    return [(sbus_cells(b), idle if i == 0 else 0) for i, b in enumerate(sbus_bytes(ch, flags))]


@pytest.mark.parametrize("ph,scale", [(0, 1.0), (1, 0.98), (3, 1.02)])
def test_sbus_rx_frames(ph, scale):
    c, got = rx(frame(chans(3), 0, 5) + frame(chans(4), fl.SBUS_LOST), ph, scale)
    assert got == [(chans(3), 0), (chans(4), fl.SBUS_LOST)], got
    clean(c)


@pytest.mark.parametrize("kind", ["parity", "framing", "short", "header"])
def test_sbus_rx_errors(kind):
    bad = frame(chans(5), 0, 5)
    if kind == "parity":
        bad[7] = (sbus_cells(sbus_bytes(chans(5), 0)[7], parity_ok=False), 0)
    elif kind == "framing":
        bad[7] = (sbus_cells(sbus_bytes(chans(5), 0)[7], stop_ok=False), 0)
    elif kind == "short":
        del bad[10]
    else:
        bad[0] = (sbus_cells(0x1F), 5)
    c, got = rx(bad + frame(chans(6), 0), 1)
    assert got[0][0] == "error" and got[-1] == (chans(6), 0), (kind, got)
    assert kind in ("short", "header") and got[0][1] == "format" or got[0][1] == kind, got
    clean(c)


@pytest.mark.parametrize("ph", [0, 2])
def test_sbus_loopback(ph):
    from harness import assemble, PROG
    defs = {"uart_tx.s:" + k: str(v) for k, v in fl.SBUS_TX.items()}
    defs.update({"uart_gap.s:" + k: str(v) for k, v in fl.SBUS_RX.items()})
    img = assemble([os.path.join(PROG, n + ".s") for n in ("uart_tx", "uart_gap")], defs)
    c = boot(img, ph, trace=False)
    todo = fl.sbus_frame(chans(7), fl.SBUS_FAILSAFE)

    def f(t, ch):
        while todo and len(ch.host_in[0]) < 4:
            ch.host_in[0].append(todo.pop(0))
        return 0x08 | (ch.uo & 1) << 7, 0xFF
    simulate(c, 27 * 6000 + 20000, f)
    assert fl.sbus_parse(stream(c, 1)) == [(chans(7), fl.SBUS_FAILSAFE)]
    clean(c)
