# fpga/tools/cleo_pc.py against the simulator: assemble, load with read-back, start, send (pytest)
import argparse, os, sys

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


def test_show_decodes_notices(capsys):
    s = IssSerial()
    k = cleo_pc.PcLink(s, 50_000_000)
    s.write(b"\x1b\x7f")                    # undefined operation: link error notice
    cleo_pc.run(k, args(cmd="listen", listen=0.2))
    assert "0x8c (link error)" in capsys.readouterr().out
