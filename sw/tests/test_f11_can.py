# 11.12: can2b.s XCVR build (TXD push-pull, RXD input) behind a transceiver model with loop delay.
import hashlib

import pytest

from harness import prog, boot, record
from models import Can2Node, can_bits, can_stuff, can_host_tx2
from f11_models import CanXcvrBus
from jspe_asm import AsmError
from test_can2b import V, ETX, ERX, E, EV_CRC, rx_expect, rx_stream, tx_events, clk, bad_crc_bits

SLOW = pytest.mark.slow
# words, init, pads and slot map of the builds without XCVR, taken before the option was added (SJW: since D521)
IDENT = {"0277821d9f5df6a7": {}, "365abda7d4b7dcfc": {"SJW": 12}, "30e87a7751b865d7": {"TRIPLE": 1},
         "88018e0631ab6f61": {"SJW": 12, "TRIPLE": 1}, "619c6ee1623eec25": {"SLOTS": 0},
         "0f18a0a3b3e95547": {"SLOTS": 0, "SJW": 16, "TRIPLE": 1, "BIT": 140}, "89289e6d3904140d": {"LISTEN": 1},
         "ba98d420688df279": {"LISTEN": 1, "SJW": 12, "TRIPLE": 1}, "f1bc53a1acca1a6c": {"LISTEN": 1, "SLOTS": 0},
         "0e2329db904be50b": {"LISTEN": 1, "SLOTS": 0, "SJW": 12}, "8e28049343351429": {"LISTEN": 1, "FD": 1},
         "abbb0a7b88a68b18": {"LISTEN": 1, "FD": 1, "SJW": 12},
         "3b90d829e306790a": {"LISTEN": 1, "FD": 1, "SLOTS": 0}, "f77d7eff4832082e": {"BIT": 50},
         "26b69539c86e3d0f": {"ENG_TX": 1, "ENG_RX": 0, "NOMAP": 1}}


def digest(img):
    pads = {e: sorted(img.engines[e]["pads"].items()) for e in sorted(img.engines)}
    blob = repr((img.slotmap, sorted(img.words.items()), [(e, img.exec_words(e)) for e in sorted(img.engines)], pads))
    return hashlib.sha256(blob.encode()).hexdigest()[:16]


def test_builds_without_xcvr_are_unchanged():
    bad = [d for h, d in IDENT.items() if digest(prog("can2b", **d)) != h]
    assert not bad, bad


def image(var="base", bit=100, **defs):
    d = dict(V[var], BIT=bit, XCVR=1, **defs)
    if d.get("SJW"):
        d["SJW"] = d["SJW"] * bit // 100
    return prog("can2b", **d)


def test_xcvr_changes_only_the_pads_and_the_binding():
    a, b = prog("can2b"), image()
    assert a.words == b.words
    assert list(b.engines[ETX]["pads"]) == [12] and not b.engines[ERX]["pads"]
    assert b.engines[ETX]["pads"][12] != a.engines[ETX]["pads"][12]            # push-pull, not od
    assert list(image(TXPAD=7).engines[ETX]["pads"]) == [15]
    assert not any(e["pads"] for e in image(LISTEN=1).engines.values())
    for bad in ({"TXPAD": 5}, {"RXPIN": 12}, {"RXPIN": 3}, {"RXPIN": 16}):
        with pytest.raises(AsmError):
            image(**bad)


class Rig:
    # chips and Can2Node partners on one bus; txd / rxd: this chip's transceiver, ndl: every node's (one way)
    def __init__(self, img, nodes, txd=0, rxd=0, ndl=0, phase=0, txpad=4, rxpin=6, chips=1):
        self.bus = CanXcvrBus()
        self.chips = [boot(img, (phase + 3 * i) % 4) for i in range(chips)]
        for _ in self.chips:
            self.bus.port(txd, rxd)
        self.nodes, self.txpad, self.rxpin, self.t = nodes, txpad, rxpin, 0
        for _ in nodes:
            self.bus.port(ndl, ndl)
        self.txlog = [[] for _ in self.chips]

    @property
    def c(self):
        return self.chips[0]

    def txd(self, c):
        return c.uio_out >> self.txpad & 1 if c.uio_oe >> self.txpad & 1 else 1

    def run(self, n):
        for _ in range(n):
            t = self.c.cycle
            tx = [self.txd(c) for c in self.chips]
            for i, v in enumerate(tx):
                self.txlog[i].append((t, v))
            rx = self.bus.step(t, tx + [x.drive(t) for x in self.nodes])
            for x, v in zip(self.nodes, rx[len(self.chips):]):
                x.observe(t, v)
            for c, v in zip(self.chips, rx):
                assert c.uio_oe & ~(1 << self.txpad) == 0
                ui, uio = 0x08, 0xFF
                if self.rxpin < 8:
                    ui |= v << self.rxpin
                else:
                    uio = uio & ~(1 << (self.rxpin - 8)) | v << (self.rxpin - 8)
                c.step(ui, uio)


def battery(img, bit, txd, rxd, ndl=0, phase=0, **pins):
    # both directions, ACK, arbitration; -> None, or what failed
    a, b = Can2Node(bit, sjw=bit // 8), Can2Node(bit, sjw=bit // 8, ack=False)
    r = Rig(img, [a, b], txd, rxd, ndl, phase, **pins)
    c = r.c
    r.run(14 * bit)
    if any(v == 0 for _, v in r.txlog[0]):
        return "TXD low while idle"
    c.host_in[ETX] += can_host_tx2(0x1ABCDE5, [0x00, 0xFF, 0x3C], ext=True) + can_host_tx2(0x123, [0x55, 0xFF])
    r.run(clk([0] * 3, bit, True) + clk([0] * 2, bit))
    if tx_events(c) != [1, 1] or a.errors or b.errors or not a.frames:
        return "chip TX %s %s" % (tx_events(c), a.errors)
    n0 = len(rx_stream(c))
    a.send(c.cycle + 20, 0x0F8, [0xFF] * 4)
    r.run(clk([0] * 4, bit))
    if rx_stream(c)[n0:] != rx_expect(0x0F8, [0xFF] * 4) or not a.acked or a.errors:
        return "chip RX / ACK %s %s" % (rx_stream(c)[n0:], a.errors)
    # the chip loses arbitration, receives the winner, and sends again
    n0 = len(rx_stream(c))
    a.send_on_sof(bit // 20, 0x100, [0x22])
    c.host_in[ETX] += can_host_tx2(0x101, [0x11])
    r.run(3 * clk([0], bit))
    if tx_events(c)[-1] != 2 or a.errors or rx_stream(c)[n0:] != rx_expect(0x100, [0x22]):
        return "arbitration lost %s %s" % (tx_events(c), a.errors)
    # the chip wins
    a.frames.clear()
    b.send_on_sof(bit // 20, 0x103, [0x33])
    c.host_in[ETX] += can_host_tx2(0x102, [0x12])
    r.run(3 * clk([0], bit))
    if tx_events(c)[-1] != 1 or a.errors or b.errors or a.frames[0][:2] != (0x102, [0x12]):
        return "arbitration won %s %s %s %s" % (tx_events(c), a.errors, b.errors, a.frames)
    return None


# measured: the widest TXD + RXD delay (clk, split in half) at which the battery passes in all four phases
LOOP = [("base", 50, {}, 3), ("base", 67, {}, 9), ("base", 80, {}, 12), ("base", 100, {}, 18),
        ("sjw", 100, {}, 17), ("triple", 100, {}, 15), ("all", 100, {}, 15), ("base", 100, {"SLOTS": 0}, 12),
        ("all", 140, {"SLOTS": 0}, 15), ("base", 200, {}, 48)]


@pytest.mark.parametrize("var,bit,defs,d", [pytest.param(*x, marks=() if x[:2] == ("base", 100) and not x[2]
                                                         else SLOW) for x in LOOP])
def test_xcvr_loop_delay(var, bit, defs, d):
    img = image(var, bit, **defs)
    for ph in range(4):
        assert battery(img, bit, d // 2, d - d // 2, phase=ph) is None, ph
    assert any(battery(img, bit, (d + 1) // 2, d + 1 - (d + 1) // 2, phase=ph) for ph in range(4))
    record("CAN XCVR %s BIT %d %s: loop delay %d clk (%d ns)" % (var, bit, defs or "", d, 20 * d), True, "pass")


@pytest.mark.parametrize("txd,rxd,ndl", [(0, 0, 0), (18, 0, 0), (0, 18, 0), (4, 5, 2)])
def test_xcvr_delay_split(txd, rxd, ndl):
    assert battery(image(), 100, txd, rxd, ndl=ndl) is None


def test_xcvr_other_pads():
    assert battery(image(TXPAD=7, RXPIN=12), 100, 6, 6, txpad=7, rxpin=12) is None


@pytest.mark.parametrize("d", [0, 9, 18])
def test_xcvr_error_flags(d):
    # receive CRC error: the chip's flag reaches the wire; own frame hit: bit error, flag, retry sent
    a = Can2Node(100, sjw=12)
    r = Rig(image(), [a], d // 2, d - d // 2)
    c = r.c
    r.run(1400)
    a.flags = False
    a.send(c.cycle + 20, 0x123, [0x55], bits=bad_crc_bits(0x123, [0x55]))
    t = c.cycle
    r.run(clk([0], 100) + 2000)
    assert rx_stream(c)[-1] == E | EV_CRC
    dom = [t0 for t0, v in r.txlog[0] if t0 > t and not v]
    assert 590 <= len(dom) <= 620, len(dom)                       # one six-bit flag, no ACK
    a = r.nodes[0] = Can2Node(100, sjw=12)
    r.run(1400)
    n = len(can_stuff(can_bits(0x2C3, [0x0F, 0xF0])))
    c.host_in[ETX] += can_host_tx2(0x2C3, [0x0F, 0xF0])
    while r.txd(c):
        r.run(1)
    t0 = c.cycle
    a.force = [(t0 + (n + 9) * 100 + 6, t0 + (n + 9) * 100 + 96)]  # EOF bit 7 dominant
    r.run(clk([0, 0], 100) + 2000)
    a.force = []
    assert tx_events(c) == [3], tx_events(c)
    c.host_in[ETX] += can_host_tx2(0x2C3, [0x0F, 0xF0])
    r.run(clk([0, 0], 100) + 2000)
    assert tx_events(c) == [3, 1] and a.frames[-1][:2] == (0x2C3, [0x0F, 0xF0]) and r.txd(c) == 1


@pytest.mark.parametrize("d,ndl", [(0, 0), (12, 0), (18, 0)])
def test_xcvr_two_chips(d, ndl):
    # chip to chip: ACK from the other chip, arbitration between them, both ways
    r = Rig(image(), [], d // 2, d - d // 2, chips=2)
    a, b = r.chips
    r.run(1400)
    a.host_in[ETX] += can_host_tx2(0x124, [1, 2])
    b.host_in[ETX] += can_host_tx2(0x123, [3])
    r.run(2 * clk([0, 0], 100))
    assert (tx_events(a), tx_events(b)) == ([2], [1])
    a.host_in[ETX] += can_host_tx2(0x124, [1, 2])
    r.run(clk([0, 0], 100))
    assert tx_events(a) == [2, 1]
    assert rx_stream(a) == rx_expect(0x123, [3]) + rx_expect(0x124, [1, 2]) == rx_stream(b)


def test_xcvr_alone_gets_ack_error_and_stays_recessive():
    r = Rig(image(), [], 4, 4)
    c = r.c
    r.run(1400)
    assert all(v == 1 for _, v in r.txlog[0])
    c.host_in[ETX] += can_host_tx2(0x2C3, [1])
    r.run(clk([0], 100) + 2000)
    assert tx_events(c) == [4] and r.txd(c) == 1 and c.uio_oe >> 4 & 1


@pytest.mark.parametrize("fd", [0, 1])
def test_xcvr_listen_drives_nothing(fd):
    a, b = Can2Node(100, sjw=12), Can2Node(100, sjw=12)
    r = Rig(image(LISTEN=1, FD=fd), [a, b], 9, 9)
    c = r.c
    r.run(1400)
    a.send(c.cycle + 20, 0x0F8, [0xFF] * 4)
    r.run(clk([0] * 4, 100))
    assert rx_stream(c) == rx_expect(0x0F8, [0xFF] * 4) and a.acked
    assert c.uio_oe == 0 and all(v == 1 for _, v in r.txlog[0])
