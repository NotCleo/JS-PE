# SPDX-License-Identifier: Apache-2.0
# Assembler for the player (fpga/rtl/cleo_fpga_player.v) and the recorder of host/jspe.py: Link.load() runs unchanged on a
# port that writes every byte it sends into the ROM, and every byte the chip must answer as a check.
import os
import struct
import sys
import tempfile
import types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "host")]
import jspe                                                      # noqa: E402
from jspe_asm import assemble_text, Assembler                    # noqa: E402

PROG = os.path.join(ROOT, "docs", "spec", "programs")
ESC, ID = 0x1B, 0x4A10
EV = 0x100
SEND, DATA, EXP, GET, WUS, WMS, PUTC, PUTX, SETR, JMP, CTL, SYNC, JTAB = range(13)
# JMP conditions
(ALWAYS, ACC_IS, ACC_EV, ACC_BIT, FLAG, NOFLAG, DJNZ, PEER_IS, WIRES_ARE, PEER_WIRES_ARE, DEMO_IS, STORED_IS, PEER_GE,
 RESULT_IS, NEVER, PEER_STEP) = range(16)
# FLAG numbers
TMO, LINK, FOLLOWS, CHANGED, FREQ_OK, ALL, UF0, UF1, GO = range(9)
PHY_OK = GO                                                     # the same flag at Cleo B's side
Q = {0: 9, 1: 10, 2: 11, 3: 12, 4: 13, 5: 15}                  # queue not empty
PASS, FAIL, SKIP = 0, 1, 2
SAFE, READY, RUN, DONE_PASS, DONE_FAIL, DONE_SKIP = range(6)
WIRES, SWD, OLED, CODEC, PS2, PHY, SD = range(1, 8)


class Port:
    # stands where the MicroPython UART is: records commands, answers like a chip whose memory is what was written
    def __init__(self, p):
        self.p, self.mem, self.run, self.out, self.b = p, {}, 0, bytearray(), bytearray()
        self.ran = 0                                             # engines whose status is not all zero any more
        self.n, self.talk = 0, None                              # talk(): next character for engine 0

    def cmd(self, d):
        d = bytes(d)
        if not self.b and len(d) >= 2 and d[1] == 0x71:
            self.p.op(SETR, 2 << 10 | 2 * (d[4] + 1))
        for x in d:
            self.p.op(SEND, x)
        self.b += d
        self._parse()
        self.n += len(d)
        if self.talk and self.n > 30 and not self.b:             # an engine that talks goes on talking during a load
            self.n = 0
            self.p.op(SEND, ESC)
            self.p.op(SEND, 0)
            self.p.op(DATA, self.talk())
            self.p.e = 0

    cmd_noflow = cmd

    def _parse(self):
        b = self.b
        while len(b) >= 2:
            assert b[0] == ESC, bytes(b[:8])
            o = b[1]
            n = {0x70: 5 + 2 * (b[4] + 1) if len(b) > 4 else 5, 0x71: 5, 0x72: 5, 0x73: 3}.get(o, 4 if o >> 4 == 6 else 2)
            if len(b) < n:
                return
            c = bytes(b[:n])
            del b[:n]
            a = c[2] | c[3] << 8 if o in (0x70, 0x71) else 0
            if o == 0x70:
                for i, w in enumerate(struct.unpack("<%dH" % (c[4] + 1), c[5:])):
                    self.mem[a + i] = w
            elif o == 0x71:
                self._reply(0xC1, struct.pack("<%dH" % (c[4] + 1), *[self.mem[a + i] for i in range(c[4] + 1)]))
            elif o == 0x73:
                assert 8 <= c[2] <= 11, "only the engine status registers are read"
                r = self.run >> (c[2] - 8) & 1
                self._reply(0xC3, bytes([0, r << 1]), known=not (self.ran >> (c[2] - 8) & 1))
            elif o == 0x74:
                self._reply(0xC4, struct.pack("<H", ID))
            elif o >> 4 == 3:
                self.run |= o & 15
                self.ran |= o & 15
            elif o >> 4 in (2, 5):
                self.run &= ~(o & 15)

    def _reply(self, code, d, known=True):
        self.p.expect(4, EV | code)
        for x in d:
            self.p.expect(4, x) if known else self.p.get(4)
        self.out += bytes([ESC, code]) + d

    def data(self, d):
        for x in bytes(d):
            for y in ([ESC, ESC] if x == ESC else [x]):
                self.p.op(DATA, y)

    def read(self):
        d, self.out = bytes(self.out), bytearray()
        return d

    def flow(self, on):
        pass

    def txdone(self):
        return True


class Prog:
    def __init__(self, aw=14):
        self.w, self.lab, self.fix, self.aw = [], {}, [], aw
        self.n, self.steps, self.where, self.map = 0, 0, "", []
        self.e = None

    # ---- words
    def op(self, o, a=0):
        assert 0 <= a < 4096, (o, a)
        self.map.append((len(self.w), self.where))
        self.w.append(o << 12 | a)

    def new(self, name="l"):
        self.n += 1
        return "%s.%d" % (name, self.n)

    def at(self, lab):
        assert lab not in self.lab, lab
        self.lab[lab] = len(self.w)

    def jmp(self, lab, cond=ALWAYS, imm=0):
        self.op(JMP, cond << 8 | imm)
        self.fix.append((len(self.w), lab))
        self.w.append(0)

    def ctl(self, sub, a=0):
        self.op(CTL, sub << 8 | a)

    def org(self, a):
        assert len(self.w) <= a, "overlap at %d" % a
        self.w += [0xF000] * (a - len(self.w))                  # an undefined word is a failed check

    def finish(self):
        for a, lab in self.fix:
            self.w[a] = self.lab[lab]
        assert len(self.w) <= 1 << self.aw, "ROM full: %d words" % len(self.w)
        return self.w + [0xF000] * ((1 << self.aw) - len(self.w))

    # ---- small helpers
    def puts(self, s, disp=False):
        for ch in s:
            self.op(PUTC, ord(ch) | (256 if disp else 0))

    def line(self, s):
        self.puts("  " + s + "\r\n")

    def show(self, row, s):
        self.ctl(13, row * 16)
        self.puts(s.upper().ljust(16)[:16], True)

    def hex(self, src):
        self.op(PUTX, src)

    def us(self, n):
        self.op(WUS, n)

    def ms(self, n):
        while n > 4000:
            self.op(WMS, 4000)
            n -= 4000
        self.op(WMS, n)

    def expect(self, q, *items):
        for x in items:
            self.op(EXP, q << 9 | x)

    def get(self, q, n=1, ms=0, may_time_out=False):
        for _ in range(n):
            self.op(GET, (min(255, (ms + 15) // 16) << 4) | (8 if may_time_out else 0) | q)

    def setr(self, r, v):
        self.op(SETR, r << 10 | v)

    def until(self, cond, imm, ms, late):
        # until the condition holds, at most ms; then on to `late`. Uses r0
        loop, ok = self.new("w"), self.new("ok")
        self.setr(0, ms)
        self.at(loop)
        self.jmp(ok, cond, imm)
        self.ms(1)
        self.again(loop, 0)
        self.jmp(late)
        self.at(ok)

    def again(self, lab, r):
        self.jmp(lab, DJNZ, r)

    def sync(self, k=None):
        self.steps = self.steps + 1 if k is None else k
        self.op(SYNC, self.steps)

    # ---- Cleo
    def chip(self, on):
        self.ctl(0, on)
        if on:
            self.us(2)

    def link(self):
        # a fresh Link for a chip that comes from reset
        port = self.port = Port(self)
        jspe.UartPort = lambda *a: port
        jspe.time = types.SimpleNamespace(ticks_ms=lambda: 0, ticks_diff=lambda x, y: x - y)
        self.l = jspe.Link(None, 50_000_000)
        self.e = None
        return self.l

    def link_keep(self):
        # queues flushed: select the stream again
        self.e = None

    def boot(self, route=0):
        # whatever ran before: pads off, reset, old replies dropped; route: a part that stays connected
        self.ctl(2, route)
        self.chip(0)
        self.us(5)
        self.ctl(12)
        self.chip(1)
        self.link().sync()

    def load(self, files, defs=None, **kw):
        img = build(files, defs)
        with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as f:
            f.write(img.bin_bytes())
        self.l.load(f.name, **kw)
        os.unlink(f.name)
        self.e = None
        return img

    def send(self, e, data):
        if e != self.e:
            self.l.send(e, b"")
            self.e = e
        self.port.data(bytes(data))

    def send_acc(self):
        self.op(DATA, 256)

    def i2c(self, e, steps, replies):
        # i2c_ctrl.s steps one by one; replies: byte seen on the bus and acknowledge bit, None = any, or an event
        for (f, d), r in zip(steps, replies):
            self.send(e, [f, d])
            if r is None:
                self.get(e, 2)
            elif isinstance(r, int):
                self.expect(e, EV | r)
            elif r != ():
                self.expect(e, (r[0] << 1 | r[1]) & 0xFF, r[0] >> 7)


def build(files, defs=None):
    src = []
    for f in files:
        src.append((f, open(os.path.join(PROG, f)).read()) if not f.startswith("\n") else ("extra.s", f))
    return Assembler(src, {k: str(v) for k, v in (defs or {}).items()}).run()


__all__ = [n for n in dir() if n.isupper() or n in ("Prog", "build", "assemble_text")]
