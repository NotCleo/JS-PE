# 11.5 / 11.6: j1850_vpw.s and j1850_pwm.s on the ISS against the nodes and decoders of f11_models.py.
import os
import sys

import pytest

from harness import ROOT, prog, boot, record
from f11_models import VpwNode, PwmNode, vpw_decode, pwm_decode, pulses_of, j1850_crc

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                               # noqa: E402

ETX, ERX = 0, 1
FAST = {"CLK_HZ": 6250000, "PRE": 0}                    # 8 x fewer clk; instructions 8 x slower than at 50 MHz
US = 6.25


class Bus:
    # chips (TXD uo_out[6] high = active, RXD ui_in[6]) and nodes on one wire; log holds 0 = active
    def __init__(self, name, defs, nodes=(), chips=1, delay=0, us=US, phase=0):
        self.img = prog(name, **defs)
        self.chips = [boot(self.img, (phase + i) % 4) for i in range(chips)]
        self.nodes, self.delay, self.us, self.log, self.force = list(nodes), delay, us, [], None
        self.wire = {}

    @property
    def c(self):
        return self.chips[0]

    @property
    def t(self):
        return self.c.cycle

    def run(self, us):
        for _ in range(int(us * self.us)):
            t = self.t
            nd = [n.drive(t) for n in self.nodes]
            act = any(c.uo >> 6 & 1 for c in self.chips) or 0 in nd
            if self.force and self.force(t / self.us):
                act = True
            w = 0 if act else 1
            for n in self.nodes:
                n.observe(t, w)
            self.log.append((t, w))
            self.wire[t] = w
            rx = 1 - self.wire.pop(t - int(self.delay * self.us), 1)
            for c in self.chips:
                c.step(0x08 | rx << 6, 0xFF)

    def send(self, items, chip=0, e=ETX):
        self.chips[chip].host_in[e] += items

    def tx_ev(self, chip=0):
        return [v & 0xFF for _, v in self.chips[chip].host_out[ETX]]

    def rx(self, chip=0):
        return fl.j1850_rx([v for _, v in self.chips[chip].host_out[ERX]])

    def clean(self):
        assert all(e.ovr == 0 and not e.trap for c in self.chips for e in c.eng)


def good(data, response=None, long_nb=False):
    d = {"data": list(data), "crc_ok": True}
    if response is not None:
        d.update(response=list(response), long_nb=long_nb)
    return d


def framed(data):
    return list(data) + [j1850_crc(data)]


F1 = [0x68, 0x6A, 0xF1, 0x01, 0x00]                     # a functional OBD request


def test_reference_crc():
    # CRC-8/SAE-J1850 check value, and the two implementations agree
    assert j1850_crc(b"123456789") == 0x4B == fl.j1850_crc(b"123456789")


# ---------------- VPW
def vpw(defs=FAST, nodes=(), **kw):
    b = Bus("j1850_vpw", defs, nodes, **kw)
    b.run(500)                                          # bus integration
    return b


@pytest.mark.parametrize("data", [F1, [0x00], [0xFF] * 3, [0x55, 0xAA, 0x0F, 0xF0, 1, 2, 3, 4, 5, 6, 7]])
def test_vpw_transmit_widths_and_echo(data):
    b = vpw()
    b.send(fl.j1850_frame(data))
    b.run(1500 + 130 * 8 * (len(data) + 1))
    assert b.tx_ev() == [1], b.tx_ev()
    assert vpw_decode(b.log, b.us, tol=6.0) == [("frame", framed(data), None)]
    assert b.rx() == [good(data)], b.rx()
    sof = next(p for p in pulses_of(b.log, b.us) if p[0])
    assert 197 <= sof[2] <= 205, sof
    b.clean()


@pytest.mark.parametrize("scale", [0.97, 1.0, 1.03])
def test_vpw_receive_foreign_frames(scale):
    n = VpwNode(US, scale)
    b = vpw(nodes=[n])
    frames = [F1, [0x48, 0x6B, 0x10, 0x41, 0x00, 0xBE, 0x1F], [0xFF], [0x00, 0x00]]
    for d in frames:
        n.send(framed(d), b.t)
        b.run(1500 + 130 * 8 * (len(d) + 1))
    assert b.rx() == [good(d) for d in frames], b.rx()
    assert n.result == ["sent"] * 4 and b.tx_ev() == []
    b.clean()


def test_vpw_receive_errors():
    n = VpwNode(US)
    b = vpw(nodes=[n])
    n.send(F1 + [j1850_crc(F1) ^ 1], b.t)               # CRC bad
    b.run(7000)
    n.send([], b.t, brk=True)                           # break
    b.run(1500)
    n.send(framed(F1), b.t)
    b.run(800)
    t = b.t / b.us
    b.force = lambda x: t <= x < t + 400                # the bus held active inside a frame
    b.run(1500)
    n.sym, n.out = None, 0
    b.force = None
    b.run(500)
    n.send(framed(F1), b.t)
    b.run(7000)
    r = b.rx()
    assert r[0]["crc_ok"] is False and r[1] == {"error": "break"} and {"error": "break"} in r[2:], r
    assert r[-1] == good(F1), r
    # a 12 us spike, a cut frame (not a whole byte), then a good frame
    t = b.t / b.us
    b.force = lambda x: t <= x < t + 12
    b.run(600)
    b.force = None
    t = b.t / b.us
    b.force = lambda x: t <= x < t + 200 or t + 264 <= x < t + 328
    b.run(1200)
    b.force = None
    k = len(b.rx())
    n.send(framed(F1), b.t)
    b.run(7000)
    r2 = b.rx()
    assert r2[len(r):k] == [{"error": "bad symbol"}] * 2 and r2[k:] == [good(F1)], r2[len(r):]


@pytest.mark.parametrize("other,wins", [([0x48, 0x6A, 0xF1, 0x01, 0x00], False), ([0x68, 0x6A, 0xF1, 0x00], False),
                                        ([0x68, 0x6A, 0xF2, 0x01], True), ([0xE8, 0x00], True),
                                        ([0x69, 0x6A], True), ([0x68, 0x6A, 0xF1, 0x03], True)])
@pytest.mark.parametrize("join,scale", [(0.0, 1.0), (6.0, 1.02), (12.0, 0.98)])
def test_vpw_arbitration(other, wins, join, scale):
    # the lower byte value wins (0 bits are dominant); wins: the chip's F1 beats `other`, which joins its SOF
    n = VpwNode(US, scale)
    n.join = join
    b = vpw(nodes=[n])
    n.send(framed(other))
    b.send(fl.j1850_frame(F1))
    b.run(9000)
    want = framed(F1) if wins else framed(other)
    assert b.tx_ev() == ([1] if wins else [2]), (b.tx_ev(), n.result)
    assert n.result == (["lost"] if wins else ["sent"]), n.result
    assert b.rx() == [good(want[:-1])], b.rx()
    assert vpw_decode(b.log, b.us, tol=16.0) == [("frame", want, None)]
    # the loser can send afterwards
    if not wins:
        b.send(fl.j1850_frame(F1))
        b.run(9000)
        assert b.tx_ev() == [2, 1] and b.rx()[-1] == good(F1)
    b.clean()


def test_vpw_defers_to_a_frame_already_started():
    n = VpwNode(US)
    b = vpw(nodes=[n])
    n.send(framed([0xE8, 1]), b.t)
    b.run(50)
    b.send(fl.j1850_frame(F1))
    b.run(12000)
    assert b.tx_ev() == [1] and n.result == ["sent"]
    assert b.rx() == [good([0xE8, 1]), good(F1)], b.rx()
    b.clean()


def test_vpw_two_chips():
    b = vpw(chips=2)
    b.send(fl.j1850_frame([0x68, 0x6A, 0xF1]), 0)
    b.send(fl.j1850_frame([0x68, 0x6A, 0x10]), 1)
    b.run(9000)
    assert (b.tx_ev(0), b.tx_ev(1)) == ([2], [1])
    assert b.rx(0) == b.rx(1) == [good([0x68, 0x6A, 0x10])]
    b.clean()


@pytest.mark.parametrize("long_nb", [False, True])
def test_vpw_chip_responds(long_nb):
    n = VpwNode(US)
    b = vpw(nodes=[n])
    n.send(framed(F1), b.t)
    b.run(2500)                                         # the response is queued while the frame runs
    b.send(fl.j1850_response([0x10], long_nb=long_nb))
    b.run(7000)
    assert b.tx_ev() == [1], b.tx_ev()
    kind, data, ifr = vpw_decode(b.log, b.us, tol=6.0)[0]
    assert data == framed(F1) and ifr[1] == [0x10] and abs(ifr[0] - (128 if long_nb else 64)) < 4, ifr
    assert b.rx() == [good(F1, [0x10], long_nb)], b.rx()
    p = pulses_of(b.log, b.us)
    gap = max(w for a, _, w in p[:-1] if not a and w < 280)
    assert 193 <= gap <= 222, gap                       # end of data before the response
    b.clean()


def test_vpw_response_dropped_on_bad_crc():
    n = VpwNode(US)
    b = vpw(nodes=[n])
    n.send(F1 + [j1850_crc(F1) ^ 0x80], b.t)
    b.run(2500)
    b.send(fl.j1850_response([0x10, 0x20]))
    b.run(7000)
    assert b.tx_ev() == [5] and b.rx() == [{"data": F1, "crc_ok": False}], (b.tx_ev(), b.rx())
    n.send(framed(F1), b.t)                             # the dropped bytes are gone: no stray response
    b.run(8000)
    assert b.tx_ev() == [5] and b.rx()[-1] == good(F1)


def test_vpw_chip_asks_and_node_answers():
    n = VpwNode(US)
    b = vpw(nodes=[n])
    b.send(fl.j1850_frame(F1))
    b.run(1000)
    n.respond([0x10, j1850_crc([0x10])], nb=128.0)
    b.run(9000)
    assert b.tx_ev() == [1] and n.result == ["sent"]
    assert b.rx() == [good(F1, [0x10, j1850_crc([0x10])], True)], b.rx()
    b.clean()


def test_vpw_break_and_late_byte():
    b = vpw()
    b.send(fl.J_BREAK)
    b.run(1200)
    assert b.tx_ev() == [1] and b.rx() == [{"error": "break"}]
    assert abs(vpw_decode(b.log, b.us)[0][1] - 300) < 4
    b.send(fl.j1850_frame(F1)[:3])                      # the third byte never comes in time
    b.run(4000)
    assert b.tx_ev() == [1, 4], b.tx_ev()
    b.send(fl.j1850_frame(F1)[3:] + fl.j1850_frame([0x22]))
    b.run(9000)
    assert b.tx_ev() == [1, 4, 1] and b.rx()[-1] == good([0x22]), (b.tx_ev(), b.rx())


def test_vpw_dead_transmit_path():
    b = vpw()
    b.send(fl.j1850_frame(F1))
    # RXD stuck passive: the chip's own drive is not seen
    for _ in range(int(900 * b.us)):
        b.c.step(0x08, 0xFF)
    assert b.tx_ev() == [3] and not b.c.uo >> 6 & 1, b.tx_ev()


# measured: transceiver TXD -> RXD delay (us) with TDEL set to it: both directions of arbitration pass
@pytest.mark.parametrize("delay", [0, 10, 20, 30])
def test_vpw_loop_delay(delay):
    assert vpw_delay_battery(delay) is None


def test_vpw_loop_delay_limit():
    assert vpw_delay_battery(32) is not None


def vpw_delay_battery(delay, tdel=None):
    n = VpwNode(US)
    b = vpw(dict(FAST, TDEL=delay if tdel is None else tdel), nodes=[n], delay=delay)
    b.send(fl.j1850_frame(F1))
    b.run(7000)
    if b.tx_ev() != [1] or b.rx() != [good(F1)]:
        return "tx %s %s" % (b.tx_ev(), b.rx())
    if vpw_decode(b.log, b.us, tol=8.0) != [("frame", framed(F1), None)]:
        return "wire widths"
    for other, ev in (([0x48, 1], 2), ([0xE8, 1], 1)):
        n.result, n.join = [], 0.0
        n.send(framed(other))
        b.send(fl.j1850_frame(F1))
        b.run(9000)
        if b.tx_ev()[-1] != ev or n.result != (["sent"] if ev == 2 else ["lost"]):
            return "arbitration %s %s" % (b.tx_ev(), n.result)
        b.run(1000)
    return None


def test_vpw_50mhz_build():
    n = VpwNode(50.0)
    b = vpw({}, nodes=[n], us=50.0)
    b.send(fl.j1850_frame([0x68, 0x6A]))
    b.run(3500)
    assert b.tx_ev() == [1] and b.rx() == [good([0x68, 0x6A])], (b.tx_ev(), b.rx())
    assert vpw_decode(b.log, b.us, tol=2.0) == [("frame", framed([0x68, 0x6A]), None)]
    n.send(framed([0x68]), b.t)
    b.run(1200)
    b.send(fl.j1850_response([0x10]))
    b.run(2600)
    assert b.tx_ev() == [1, 1] and b.rx()[-1] == good([0x68], [0x10]), (b.tx_ev(), b.rx())
    eod = [w for a, _, w in pulses_of(b.log, b.us)[:-1] if not a and 180 < w < 280]
    record("J1850 VPW 50 MHz: response starts %.1f us after the last edge" % eod[-1], True, "pass")
    assert 195 <= eod[-1] <= 206, eod
    b.clean()


# ---------------- PWM (50 MHz build)
def pwm(nodes=(), **kw):
    b = Bus("j1850_pwm", {}, nodes, us=50.0, **kw)
    b.run(150)                                          # bus integration
    return b


@pytest.mark.parametrize("data", [F1, [0x00], [0xFF] * 3, [0x55, 0xAA, 0x0F, 0xF0, 1, 2, 3, 4, 5, 6, 7]])
def test_pwm_transmit_widths_and_echo(data):
    b = pwm()
    b.send(fl.j1850_frame(data))
    b.run(250 + 200 * (len(data) + 1))
    assert b.tx_ev() == [1], b.tx_ev()
    assert pwm_decode(b.log, b.us) == [("frame", framed(data), None)]
    assert b.rx() == [good(data)], b.rx()
    p = [x for x in pulses_of(b.log, b.us) if x[0]]
    assert abs(p[0][2] - 32) < 0.5 and all(min(abs(w - 8), abs(w - 16)) < 0.2 for _, _, w in p[1:]), p
    assert abs(p[1][1] - p[0][1] - 48) < 0.7
    assert all(abs(y[1] - x[1] - 24) < 0.2 for x, y in zip(p[1:], p[2:]))
    b.clean()


@pytest.mark.parametrize("scale", [0.97, 1.0, 1.03])
def test_pwm_receive_foreign_frames(scale):
    n = PwmNode(50.0, scale)
    b = pwm(nodes=[n])
    frames = [F1, [0x48, 0x6B, 0x10, 0x41, 0x00, 0xBE, 0x1F], [0xFF], [0x00, 0x00]]
    for d in frames:
        n.send(framed(d), b.t)
        b.run(250 + 200 * (len(d) + 1))
    assert b.rx() == [good(d) for d in frames], b.rx()
    assert n.result == ["sent"] * 4
    b.clean()


def test_pwm_receive_errors():
    n = PwmNode(50.0)
    b = pwm(nodes=[n])
    n.send(F1 + [j1850_crc(F1) ^ 1], b.t)
    b.run(1600)
    n.send([], b.t, brk=True)
    b.run(300)
    for spans in ([(0, 4)], [(0, 32), (48, 56)], [(0, 32), (48, 56), (72, 200)]):  # spike, 1 bit, held active
        t = b.t / b.us
        b.force = lambda x, t=t, s=spans: any(a <= x - t < c for a, c in s)
        b.run(400)
        b.force = None
        b.run(150)
    n.send(framed(F1), b.t)
    b.run(1600)
    bad = {"error": "bad symbol"}
    assert b.rx() == [{"data": F1, "crc_ok": False}, {"error": "break"}, bad, bad, {"error": "break"},
                      good(F1)], b.rx()


@pytest.mark.parametrize("other,wins", [([0x48, 0x6A, 0xF1, 0x01, 0x00], False), ([0x68, 0x6A, 0xF1, 0x00], False),
                                        ([0x68, 0x6A, 0xF2, 0x01], True), ([0xE8, 0x00], True),
                                        ([0x69, 0x6A], True), ([0x68, 0x6A, 0xF1, 0x03], True)])
@pytest.mark.parametrize("join,scale", [(0.2, 1.0), (2.0, 1.01), (3.0, 0.99)])
def test_pwm_arbitration(other, wins, join, scale):
    n = PwmNode(50.0, scale)
    n.join = join
    b = pwm(nodes=[n])
    n.send(framed(other))
    b.send(fl.j1850_frame(F1))
    b.run(2000)
    want = framed(F1) if wins else framed(other)
    assert b.tx_ev() == ([1] if wins else [2]), (b.tx_ev(), n.result)
    assert n.result == (["lost"] if wins else ["sent"]), n.result
    assert b.rx() == [good(want[:-1])], b.rx()
    if not wins:
        b.send(fl.j1850_frame(F1))
        b.run(2000)
        assert b.tx_ev() == [2, 1] and b.rx()[-1] == good(F1)
    b.clean()


def test_pwm_two_chips():
    b = pwm(chips=2)
    b.send(fl.j1850_frame([0x68, 0x6A, 0xF1]), 0)
    b.send(fl.j1850_frame([0x68, 0x6A, 0x10]), 1)
    b.run(2500)
    assert (b.tx_ev(0), b.tx_ev(1)) == ([2], [1])
    assert b.rx(0) == b.rx(1) == [good([0x68, 0x6A, 0x10])]
    b.clean()


def response_start(b):
    # us from the rise of the frame's last bit to the rise of the response
    p = [x for x in pulses_of(b.log, b.us) if x[0]]
    return next(y[1] - x[1] for x, y in zip(p[1:], p[2:]) if y[1] - x[1] > 30)


@pytest.mark.parametrize("phase", range(4))
@pytest.mark.parametrize("resp", [[0x10], [0x10, 0x20, 0x30]])
def test_pwm_chip_responds(resp, phase):
    n = PwmNode(50.0)
    b = pwm(nodes=[n], phase=phase)
    n.send(framed(F1), b.t)
    b.run(600)
    b.send(fl.j1850_response(resp))
    b.run(1800)
    assert b.tx_ev() == [1], b.tx_ev()
    assert pwm_decode(b.log, b.us) == [("frame", framed(F1), resp)]
    assert b.rx() == [good(F1, resp)], b.rx()
    assert 47.5 <= response_start(b) <= 48.5, response_start(b)
    record("J1850 PWM response of %d byte(s) starts %.2f us after the last bit's rise" %
           (len(resp), response_start(b)), True, "pass")
    b.clean()


def test_pwm_chip_responds_to_a_chip():
    b = pwm(chips=2)
    b.send(fl.j1850_frame(F1), 0)
    b.run(400)
    b.send(fl.j1850_response([0x10]), 1)
    b.run(2000)
    assert b.tx_ev(0) == [1] and b.tx_ev(1) == [1]
    assert b.rx(0) == b.rx(1) == [good(F1, [0x10])], (b.rx(0), b.rx(1))


def test_pwm_response_dropped_and_node_answers():
    n = PwmNode(50.0)
    b = pwm(nodes=[n])
    n.send(F1 + [j1850_crc(F1) ^ 0x80], b.t)
    b.run(600)
    b.send(fl.j1850_response([0x10, 0x20]))
    b.run(1800)
    assert b.tx_ev() == [5] and b.rx() == [{"data": F1, "crc_ok": False}], (b.tx_ev(), b.rx())
    b.send(fl.j1850_frame(F1))
    b.run(300)
    n.respond([0x10])
    b.run(2000)
    assert b.tx_ev() == [5, 1] and b.rx()[-1] == good(F1, [0x10]) and n.result[-1] == "sent", b.rx()


def test_pwm_break_late_byte_and_dead_rxd():
    b = pwm()
    b.send(fl.J_BREAK)
    b.run(300)
    assert b.tx_ev() == [1] and b.rx() == [{"error": "break"}]
    assert abs(pwm_decode(b.log, b.us)[0][1] - 40) < 0.5
    b.send(fl.j1850_frame(F1)[:3])
    b.run(1000)
    assert b.tx_ev() == [1, 4], b.tx_ev()
    b.send(fl.j1850_frame(F1)[3:] + fl.j1850_frame([0x22]))
    b.run(2000)
    assert b.tx_ev() == [1, 4, 1] and b.rx()[-1] == good([0x22]), (b.tx_ev(), b.rx())
    b.send(fl.j1850_frame(F1))
    for _ in range(300 * 50):                           # RXD stuck passive
        b.c.step(0x08, 0xFF)
    assert b.tx_ev()[-1] == 3 and not b.c.uo >> 6 & 1, b.tx_ev()


# measured: transceiver TXD -> RXD delay (us): transmit, echo, arbitration and response all pass
@pytest.mark.parametrize("delay", [0.0, 1.5, 3.75])
def test_pwm_loop_delay(delay):
    assert pwm_delay_battery(delay) is None


def test_pwm_loop_delay_limit():
    assert pwm_delay_battery(4.0) is not None


def pwm_delay_battery(delay):
    n = PwmNode(50.0)
    b = pwm(nodes=[n], delay=delay)
    b.send(fl.j1850_frame(F1))
    b.run(1600)
    if b.tx_ev() != [1] or b.rx() != [good(F1)]:
        return "tx %s %s" % (b.tx_ev(), b.rx())
    for other, ev in (([0x48, 1], 2), ([0xE8, 1], 1)):
        n.result, n.join = [], 0.2
        n.send(framed(other))
        b.send(fl.j1850_frame(F1))
        b.run(2000)
        if b.tx_ev()[-1] != ev or n.result != (["sent"] if ev == 2 else ["lost"]):
            return "arbitration %s %s" % (b.tx_ev(), n.result)
    n.join = None
    n.send(framed(F1), b.t)
    b.run(600)
    b.send(fl.j1850_response([0x10]))
    b.run(1800)
    if b.tx_ev()[-1] != 1 or b.rx()[-1] != good(F1, [0x10]):
        return "response %s %s" % (b.tx_ev(), b.rx())
    return None


# ---------------- a queued response never outlives its frame
def j_case(kind, **kw):
    # bus, node, clk per us, us into an F1 frame at which it is still running, us for one whole frame with margin
    if kind == "vpw":
        n = VpwNode(US)
        return vpw(nodes=[n], **kw), n, 1000, 8000
    n = PwmNode(50.0)
    return pwm(nodes=[n], **kw), n, 400, 2000


def cut(b, n, kind):
    n.bits = n.sym = None
    n.out = 0


@pytest.mark.parametrize("how", ["cut", "break"])
@pytest.mark.parametrize("kind", ["vpw", "pwm"])
def test_response_dropped_with_a_broken_frame(kind, how):
    b, n, mid, full = j_case(kind)
    n.send(framed(F1), b.t)
    b.run(mid)
    b.send(fl.j1850_response([0x10]))
    b.run(mid // 2 if kind == "vpw" else 110)
    if how == "break":
        t = b.t / b.us
        b.force = lambda x: t <= x < t + (400 if kind == "vpw" else 100)
        b.run(500 if kind == "vpw" else 120)
    cut(b, n, kind)
    b.run(full // 4)
    b.force = None
    b.run(full // 4)
    assert b.tx_ev() == [5], (b.tx_ev(), b.rx())
    n.send(framed([0xE8, 0x55]), b.t)                  # an unrelated frame: nothing is appended
    b.run(full)
    assert b.tx_ev() == [5] and b.rx()[-1] == good([0xE8, 0x55]), (b.tx_ev(), b.rx())
    assert any("error" in x for x in b.rx()), b.rx()


@pytest.mark.parametrize("kind", ["vpw", "pwm"])
def test_response_queued_after_another_nodes_window_is_dropped(kind):
    b, n, mid, full = j_case(kind)
    other = framed([0x33])
    n.send(framed(F1), b.t)
    b.run(mid)
    n.respond(other)
    while not any(v & 0x100 for _, v in b.c.host_out[ERX]):
        b.run(2)
    b.run(60 if kind == "vpw" else 20)                 # the window is taken by the other node
    b.send(fl.j1850_response([0x10]))
    b.run(full)
    n.send(framed([0xE8, 0x55]), b.t)
    b.run(full)
    assert b.tx_ev() == [5], b.tx_ev()
    assert b.rx() == [good(F1, other), good([0xE8, 0x55])], b.rx()
    b.clean()


@pytest.mark.parametrize("kind", ["vpw", "pwm"])
def test_response_on_time_with_a_full_reply_fifo_at_the_event(kind):
    b, n, mid, full = j_case(kind)
    data = [1, 2, 3]                                   # 4 bytes fill the FIFO, the CRC event blocks
    b.c.tx_block[ERX] = True
    n.send(framed(data), b.t)
    b.run(mid // 2)
    b.send(fl.j1850_response([0x10]))
    b.run(full)
    assert b.tx_ev() == [1], b.tx_ev()
    kind_dec = vpw_decode if kind == "vpw" else pwm_decode
    f = kind_dec(b.log, b.us)
    assert len(f) == 1 and f[0][1] == framed(data) and f[0][2] is not None, f
    n_pulses = len(pulses_of(b.log, b.us))
    b.c.tx_block[ERX] = False
    b.run(full)
    assert len(pulses_of(b.log, b.us)) == n_pulses and b.tx_ev() == [1]


@pytest.mark.parametrize("kind", ["vpw", "pwm"])
def test_response_dropped_with_a_full_reply_fifo_at_a_byte(kind):
    b, n, mid, full = j_case(kind)
    data = [1, 2, 3, 4]                                # 5 bytes: the CRC byte does not fit
    b.c.tx_block[ERX] = True
    n.send(framed(data), b.t)
    b.run(mid // 2)
    b.send(fl.j1850_response([0x10]))
    b.run(full)
    n_pulses = len(pulses_of(b.log, b.us))
    b.c.tx_block[ERX] = False
    b.run(full)
    assert b.tx_ev() == [5] and len(pulses_of(b.log, b.us)) == n_pulses, b.tx_ev()
    n.send(framed(F1), b.t)
    b.run(full)
    assert b.tx_ev() == [5] and b.rx()[-1] == good(F1), (b.tx_ev(), b.rx())
