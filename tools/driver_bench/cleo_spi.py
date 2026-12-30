# Host side of the SPI bridge: a Cleo SPI program on the instruction-set simulator, behind the guest's SCK, MOSI and CS.
# The chip's clock runs only for an edge of the guest; the guest waits for the answer to every edge.
import os
import sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests"), os.path.join(ROOT, "host")]
import fault                                                                   # noqa: E402
from harness import prog                                                       # noqa: E402
from jspe_iss import Chip                                                      # noqa: E402
from spi_layers import flash_base, flash_words                                             # noqa: E402

CS, MOSI, MISO, SCK = 0, 1, 2, 3
CLK = {"sck": 32, "mosi": 4, "cs": 220}         # clk after an edge; spi_tgt.s with FAULTS needs 160 after CS falls


class SpiChip:
    # words = {address: value} written over the host link before the first transfer; send = bytes for the engine
    def __init__(self, name, words=None, send=(), **defs):
        self.img = prog(name, **defs)
        self.c = Chip()
        self.c.boot(self.img, phase=0)
        self.pin = {"sck": 0, "mosi": 0, "cs": 1}
        self.stuck = None                               # the bench ties MISO to a level (a fault outside the chip)
        self.frames, self.at_frame = 0, {}              # fault word to write once this many frames are over
        self.wave, self.ns = [], None
        for a, v in (words or {}).items():
            self.c.mem[a] = v
        self.run(3000)
        self.c.host_in[0].extend(send)
        self.run(2000)

    def miso(self):
        # released: the line has a pull-up
        if self.stuck is not None:
            return self.stuck
        return self.c.uio_out >> MISO & 1 if self.c.uio_oe >> MISO & 1 else 1

    def run(self, n):
        p = self.pin
        for _ in range(n):
            m = self.miso()
            row = (p["cs"], p["sck"], p["mosi"], m)
            if not self.wave or self.wave[-1][2:] != row:
                self.wave.append((self.c.cycle, self.ns) + row)
            self.c.step(0x08, p["cs"] << CS | p["mosi"] << MOSI | p["sck"] << SCK | m << MISO)
        self.c.host_out[0].clear()

    def edge(self, line, v, ns):
        self.pin[line], self.ns = v, ns
        at = self.miso()                                # a controller samples at the rising edge; MISO moves after it
        if line == "cs" and v:
            self.frames += 1
        self.run(CLK[line])
        if line == "cs" and v and self.frames in self.at_frame:
            self.c.mem[fault.FAULT_W] = self.at_frame.pop(self.frames)
        return at if line == "sck" and v else self.miso()

    def transfer(self, data):
        # one CS frame from the bench itself, before the guest uses the bus
        self.edge("cs", 0, None)
        for b in data:
            for k in range(7, -1, -1):
                self.edge("mosi", b >> k & 1, None)
                self.edge("sck", 1, None)
                self.edge("sck", 0, None)
        self.edge("cs", 1, None)

    def write_enable_and_program(self):
        # leaves a part with a long TPP_US busy
        self.transfer([6])
        self.transfer([2, 0, 0, 0x70, 0])


def flash(data, tpp_us=11, **defs):
    # spi_flash.s: 128 bytes, 24-bit address, 16-byte pages; tpp_us = busy time after a page write
    base = flash_base(128)
    return SpiChip("spi_flash", dict(zip(range(base, base + 128), flash_words(data))), TPP_US=tpp_us, **defs)


def table(entries):
    # spi_tgt.s with the fault build: after the first byte n it answers table[n], table[n + 1], ... The table starts at
    # word 476 and memory addresses wrap at 512, so the code moves up (ORG) and entries from 36 on lie at word 0 and up
    c = SpiChip("spi_tgt", FAULTS=1, ORG=180)
    for k, v in entries.items():
        c.c.mem[(c.img.label("table") + k) % 512] = v
    return c


def text(wave):
    # one line per CS frame: MOSI bytes > MISO bytes
    out, mo, mi, prev = [], [], [], None
    for r in wave:
        cs, sck, mosi, miso = r[2:]
        if prev:
            if not cs and not prev[0] and sck and not prev[1]:
                mo.append(mosi)
                mi.append(miso)
            if cs and not prev[0]:
                def by(b):
                    return " ".join("%02X" % int("".join(map(str, b[i:i + 8])), 2) for i in range(0, len(b) // 8 * 8, 8))
                out.append("[%s > %s]" % (by(mo), by(mi)) if mo else "[no clocks]")
                mo, mi = [], []
        prev = (cs, sck)
    return " ".join(out)
