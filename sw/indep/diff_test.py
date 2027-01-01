"""Differential test: sw/indep/cleo_ref.py against sw/jspe_iss.py, pins only.

Both chips get the same ui_in / uio_in every clock (the host link is one of these pins) and all
24 output pad bits are compared after every clock; the bytes on H_TX are decoded as well.
The ISS is a black box here: Chip(direct=False), step(ui, uio), uo / uio_out / uio_oe, mem.
Usage: diff_test.py [single|short|long|chip|programs ...] [--n N] [--seed S] [--jobs J]
"""
import argparse
import os
import random
import subprocess
import sys
import tempfile
import time
from multiprocessing import Pool

import yaml

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path[:0] = [HERE, os.path.join(ROOT, 'sw')]
import cleo_ref                                                   # noqa: E402

ISA = yaml.safe_load(open(os.path.join(ROOT, 'docs/spec/isa.yaml')))
INS = {i['name']: i for i in ISA['instructions']}
ESC = 0x1B
HANDLER = 120                                                    # offset of the watcher handler of an engine
LEVELS = {'directed': 1, 'single': 1, 'short': 1, 'long': 1, 'chip': 4, 'link': 2}        # engines in use
RATE_FROM = 60 + 5 * 160                                         # the link runs at 4 clk per bit from here
JF = [n for n, i in INS.items() if i['format'] == 'JF']
UNDEFINED = [0xC080, 0xCD80, 0xCF00, 0xD600, 0xD870, 0xDA00, 0xDAC0, 0xDB00, 0xF0C0, 0xF340, 0xF3C0, 0xF801, 0xF901,
             0xFAA8, 0xFC00, 0xFFFF]
ALU = ['add', 'adc', 'sub', 'cmp', 'and', 'or', 'xor', 'tst', 'shl', 'shr', 'rlc', 'rrc']


def enc(name, **f):
    i = INS[name]
    w = i['value']
    for k, (hi, lo) in i.get('fields', {}).items():
        v = f.pop(k, 0)
        w |= (v & (1 << hi - lo + 1) - 1) << lo
    assert not f, (name, f)
    return w


# differences between chip and documents that are written down (docs/19_bugs.md); the model
# follows the chip there so that the comparison can go on behind them
KNOWN = ('pins_raw',)


def new_iss():
    import jspe_iss
    return jspe_iss.Chip(direct=False)


# --- host side ------------------------------------------------------------------------------
class Wave:
    """H_RX level per clock, built in advance."""

    def __init__(self):
        self.t, self.B = [1] * 60, 16

    def idle(self, n):
        self.t += [1] * n

    def raw(self, *bs):
        for b in bs:
            for bit in [0] + [b >> k & 1 for k in range(8)] + [1]:
                self.t += [bit] * self.B

    def op(self, code, *args):
        self.raw(ESC, code, *args)

    def wrreg(self, r, v):
        self.op(0x72, r, v & 255, v >> 8)

    def rate(self, sel):
        self.wrreg(1, sel)
        self.idle(8)
        self.B = (16, 8, 4)[sel]

    def ex(self, e, w):
        self.op(0x60 | e, w & 255, w >> 8)

    def data(self, bs):
        for b in bs:
            self.raw(*((ESC, ESC) if b == ESC else (b,)))


def decode(bits, B_at):
    """8N1 bytes on H_TX: [(clock, byte)]. B_at(clock) = bit time."""
    out, i, n = [], 0, len(bits)
    while i < n:
        if bits[i]:
            i += 1
            continue
        B = B_at(i)
        if i + 10 * B > n:
            break
        out.append((i, sum(bits[i + B * (k + 1) + B // 2] << k for k in range(8))))
        i += 9 * B + B // 2
    return out


# --- program generator ----------------------------------------------------------------------
class Gen:
    def __init__(self, rnd):
        self.r = rnd
        self.often = rnd.choice([1, 2] + list(range(8, 16)))      # one event the program likes to wait for

    def guard(self):
        r = self.r
        if r.random() < .3:
            return self.often
        return r.choice([0] * 10 + [1] * 5 + [2] * 3 + [3, 4, 5, 6] + list(range(8, 16)) + ([7] if r.random() < .05 else []))

    def pin(self, rr=0, shift=None, g=None):
        r = self.r
        aa = r.choice([0, 1, 2, 3, 4, 5, 5, 6, 7])
        pa, pb, ab = r.randrange(4), r.randrange(2), r.choice([0, 0, 0, 1, 2, 3])
        s = int(r.random() < .35)
        if shift:
            if r.random() < .5:
                aa, s = 5, 0
            else:
                s = 1
        if shift is False:
            s, aa = 0, 4 if aa == 5 else aa
        if aa == 5:
            s = 0
        if aa and ab and pa == pb:
            ab = 0
        return enc('pin', pa=pa, aa=aa, pb=pb, ab=ab, s=s, rr=rr, g=self.guard() if g is None else g)

    def loop(self):
        r = self.r
        if r.random() < .5:
            return [self.pin(1, True)]
        first = r.random() < .5
        both = r.random() < .15
        return [self.pin(2, both or first), self.pin(3, both or not first)]

    def show(self, flags=('jz', 'jc', 'jb', 'jpar', 'jrun', 'jw', 'jovr', 'jmis')):
        """A flag on a pin: toggle p0 or p1 unless it is set."""
        r = self.r
        return [enc(r.choice(flags), rel=1), enc('pin', pb=r.randrange(2), ab=3)]

    def idiom(self):
        """Short sequences that bring rare states to a pad."""
        r, c = self.r, self.r.randrange(7)
        toggle = enc('pin', pb=r.randrange(2), ab=3)
        if c == 0:                                                # a jmp behind a wait is folded
            return [self.pin(g=self.often), enc('jmp', rel=0), toggle]
        if c == 1:                                                # overrun by a full or an empty FIFO
            x = r.choice(['push', 'evt', 'pull'])
            return [enc('ovclr')] + [self.one(x) & ~15 for _ in range(r.randint(1, 6))] + self.show(['jovr'])
        if c == 2:                                                # late and doubled events
            return [enc('ovclr')] + [toggle] * r.randint(2, 9) + [self.one('ovclr') & ~15 | self.often] + self.show(['jovr'])
        if c == 3:
            return [enc('ovclr')] + [toggle] * r.randint(2, 9) + [self.pin(g=self.often)] + self.show(['jovr'])
        if c == 4:                                                # carry and zero of the ALU
            return [self.one(r.choice(ALU + ['addi', 'cmpi'])) for _ in range(2)] + self.show(['jz', 'jc', 'jc'])
        if c == 5:                                                # taps after a few sampled bits
            return [self.pin(0, True) for _ in range(r.randint(1, 4))] + \
                [self.one(r.choice(['smp', 'wrst', 'mov']))] + self.show(['jb', 'jpar', 'jrun', 'jw', 'jmis'])
        a, b = r.randrange(3), r.choice([0, 1, 2, 3])             # memory: same or different registers, then the values
        m = [self.one(r.choice(['ld', 'st'])) for _ in range(2)]
        return m + [enc(x, rs=y) for x in ('push', 'pushh') for y in (a, b)]

    def rel(self):
        return self.r.randint(-12, 12) & 127

    def one(self, name):
        """One instruction with random fields."""
        r, i = self.r, INS[name]
        if name == 'pin':
            return self.pin()
        f = {}
        for k, (hi, lo) in i['fields'].items():
            f[k] = r.randrange(1 << hi - lo + 1)
        if 'g' in f:
            f['g'] = self.guard()
        if 'rel' in f:
            f['rel'] = self.rel()
        if name == 'wcfg':
            f['creg'] = r.choice([0, 1, 2, 3, 4, 5, 6, 7, 8, 16, 17, 18, 19, 20, 9, 25])
        if name == 'rcfg':
            f['creg'] = r.choice([16, 17, 21, 21, r.randrange(32)])
        return enc(name, **f)

    def body(self, n):
        r, out = self.r, []
        while len(out) < n:
            c = r.random()
            if c < .10:
                out.append(self.pin())
            elif c < .22:
                out += self.idiom() if r.random() < .6 else self.show()
            elif c < .36:
                out += self.loop()
            elif c < .39:
                out.append(self.one(r.choice(['jlo', 'jhi'])))
            elif c < .43:
                out += [self.pin(g=self.often), enc('jmp', rel=self.rel())]
            elif c < .50:
                out.append(self.one(r.choice(JF)))
            elif c < .58:
                out.append(self.one(r.choice(['push', 'pushh', 'pull', 'pullh', 'evt'])))
            elif c < .66:
                out.append(self.one(r.choice(['tsync', 'tsync', 'tset', 'tstop', 'smp', 'wrst', 'ovclr'])))
            elif c < .72:
                out.append(self.one('mov'))
            elif c < .76:
                out.append(self.one(r.choice(['sset', 'sclr'])))
            elif c < .81:
                out.append(self.one(r.choice(['li', 'lih', 'addi', 'cmpi'])))
            elif c < .89:
                out.append(self.one(r.choice(ALU)))
            elif c < .94:
                out.append(self.one(r.choice(['ld', 'ld', 'st'])))
            elif c < .96:
                out.append(self.one(r.choice(['rcfg', 'wcfg'])))
            elif c < .975:
                out.append(self.one(r.choice(['jmpa', 'call', 'ret'])))
            elif c < .985:
                out.append(self.one('watch'))
            elif c < .987:
                out.append(self.one('halt'))
            elif c < .990:
                w = r.choice(UNDEFINED)
                out.append(w | self.guard() if w >> 12 == 13 else w)
            else:
                out.append(self.pin(0, None, 0))
        return out

    def cfg_value(self, creg):
        r = self.r
        if creg == 0:
            v = r.choice([7, 7, r.randrange(16)]) | r.randrange(8) << 4
            for bit, p in ((7, .3), (8, .2), (9, .35), (10, .35)):
                v |= (r.random() < p) << bit
            return v
        if creg == 1:
            return r.randrange(8) | (r.random() < .5) << 3 | r.randrange(8) << 4 | (r.random() < .3) << 7
        if creg == 2:
            sync = r.choice([0, 0, r.randrange(32)])
            return r.choice([0, r.randrange(256), 255]) | r.choice([0, 0, 0, 0, 1, 2]) << 8 | sync << 10
        if creg in (3, 4):
            return sum((r.choice([r.randrange(16), r.randrange(16), r.randrange(16, 24), r.randrange(32)])
                        | r.randrange(2) << 5) << s for s in (0, 8))
        if creg in (5, 6):
            sel = r.choice([r.randrange(256), r.choice([12, 13, 14, 15]) * 0x11, r.randrange(4, 16) * 0x11])
            return sel | r.randrange(16) << 8 | r.choice([0, 1, 2, 2]) << 12
        return r.randrange(512)

    def prologue(self, base):
        """Registers and configuration, from memory (4 clocks per word)."""
        r, out, both = self.r, [], 0

        def const(reg, v):
            out.extend([enc('li', rd=reg, imm=v & 255), enc('lih', rd=reg, imm=v >> 8)])
        for c in range(9):
            handler = r.choice([HANDLER, HANDLER, r.randrange(96)])
            v = base + handler if c in (7, 8) else self.cfg_value(c)
            if c == 6 and r.random() < .4:                        # both watchers in one clock
                v = both
            both = v
            if c == 2:
                self.tcfg = v
            const(0, v)
            out.append(enc('wcfg', creg=c, rs=0))
        slow = self.tcfg >> 8 & 3 in (1, 2)
        period = r.randrange(3) if slow else r.choice([r.randrange(6), r.randrange(6), r.randrange(40), r.randrange(300)])
        for reg, v in ((4, period), (5, r.choice([period, period, 0, r.randrange(period + 1), r.randrange(20)]))):
            const(0, v)
            out.append(enc('mov', rd=reg, rs=0))
        for reg in range(4):
            const(reg, r.choice([r.randrange(65536), r.randrange(512), 0, 0xFFFF]))
        out.append(r.choice([enc('tsync'), enc('tset', rs=4)]))
        if r.random() < .45:
            out.append(enc('watch', m=r.randrange(4)))
        return out


# --- directed programs: states that the random ones hardly ever bring to a pad ----------------
def const(reg, v):
    return [enc('li', rd=reg, imm=v & 255), enc('lih', rd=reg, imm=v >> 8)]


def config(creg, v):
    return const(0, v) + [enc('wcfg', creg=creg, rs=0)]


def show(flag):
    return [enc(flag, rel=1), TOGGLE]


TOGGLE, SHIFT = enc('pin', ab=3), enc('pin', s=1)
STOP_HERE = [enc('pin', g=7)]
FLAG0 = config(3, 0x1010)                                         # p0 and p1 read signal flag 0, which the host sets


def directed():
    """[(name, code, [host writes to SIG or 'stop' / 'run'])]"""
    li = lambda rd, imm: enc('li', rd=rd, imm=imm)
    head, tail = enc('pin', pa=2, aa=2, rr=2), enc('pin', pb=1, ab=3, s=1, rr=3)
    word = config(3, 0) + config(0, 1)                            # 2-bit words, p0 = 1
    out = [('loop entered at the head of a word that ends there', word + [SHIFT, enc('pin', pb=0, ab=3, s=1, rr=2), enc('pin', pb=1, ab=3, rr=3), TOGGLE], []),
           ('addi keeps carry of a negative number', [li(0, 5), enc('addi', rd=0, imm=255)] + show('jc'), []),
           ('st [rb+1]! of its own base', [li(0, 100), enc('st', rs=0, rb=0, mode=1), li(1, 101), enc('ld', rd=2, rb=1),
                                           enc('push', rs=2)], []),
           ('rep between head and tail', config(0, 3) + [head, enc('pin', ab=3, s=1, rr=1), tail], [])]
    out.append(('MIS compares with the driven level, not with the last bit',
                config(3, 0) + const(3, 0) + [enc('pin', pa=1, aa=5), SHIFT] + show('jmis'), []))
    timer = lambda p, tcfg: const(0, p) + [enc('mov', rd=4, rs=0)] + config(2, tcfg) + [enc('tsync')]
    out.append(('jmp folded behind a wait', timer(40, 0) + [enc('pin', pb=1, ab=3, g=1), enc('jmp', rel=0), TOGGLE], []))
    out.append(('prescaler 256', timer(0, 0x200) + [enc('pin', ab=3, g=1)] * 3, []))
    out.append(('undefined word with a guard that is never true', [0xDA0F], []))
    both = FLAG0 + config(7, 60) + config(8, 70) + config(5, 0x1A00) + config(6, 0x1A00) + [enc('watch', m=3)] + STOP_HERE
    both += [0] * (60 - len(both)) + [TOGGLE] + STOP_HERE * 9 + [enc('pin', pb=1, ab=3)]
    out.append(('both watchers in one clock', both, [1]))
    for n in range(4):
        out.append((f'smp after {n} bits', config(3, 0) + config(0, 15) + [SHIFT] * n + [enc('smp')] + show('jpar') + show('jb') + show('jrun'), []))
    for lut in (0xA, 0x5):                                        # level of p0, true or false
        watch = FLAG0 + config(7, 60) + config(5, 0x1000 | lut << 8) + [enc('watch', m=1)] + STOP_HERE
        out.append((f'watcher condition changes while stopped, LUT {lut}', watch + [0] * (60 - len(watch)) + [TOGGLE] * 3,
                    ['stop', 1, 'run', 'stop', 0, 'run', 1, 0]))
    for d in range(4):                                            # a prescaler that starts to count on a running timer
        out.append((f'prescaler switched on after {d} clocks', const(0, 40) + [enc('mov', rd=4, rs=0)] + const(0, 0x100)
                    + [enc('tsync')] + [TOGGLE] * d + [enc('wcfg', creg=2, rs=0), enc('pin', ab=3, g=1), enc('pin', ab=3, g=1)], []))
    push = lambda n: [enc('push', rs=n, g=4), enc('pushh', rs=n, g=4)]
    for op in ALU:                                                # with carry 1 and 0 before
        out.append((op, [w for cy in ('sub', 'add') for w in const(2, 0) + const(0, 0x9234) + const(1, 0x8765) + [enc(cy, rd=2, rs=2), enc(op, rd=0, rs=1)]
                         + show('jc') + show('jz') + push(0)], []))
    out.append(('cmpi', [w for v in (4, 5, 6, 255) for w in [li(0, 5), enc('cmpi', rd=0, imm=v)] + show('jc') + show('jz')], []))
    out.append(('pullh keeps the low byte', const(0, 0x1234) + [enc('pullh', rd=0, g=3)] + push(0), [('data', [0xAB])]))
    out.append(('run length after wrst', config(3, 0) + config(1, 0x20) + [SHIFT] * 2 + [enc('wrst')] + show('jrun'), []))
    out.append(('run length of ones, bit 0', config(3, 0x20) + config(1, 0x90) + [SHIFT] + show('jrun'), []))
    for alt in range(4):
        out.append((f'q with a sampled bit, alt {alt}', config(3, 0) + config(1, alt | 0x10) + const(3, 0) + [enc('pin', pa=1, aa=6, s=1)]
                    + show('jb') + show('jpar') + show('jrun') + show('jmis'), []))
        out.append((f'q alone, alt {alt}', config(3, 0) + config(1, alt) + const(3, 0) + [enc('pin', pa=1, aa=6)] + show('jb') + show('jmis'), []))
    out.append(('f sets the driven level', config(3, 0) + const(3, 0x80) + [enc('pin', pa=1, aa=7)] + show('jmis'), []))
    out.append(('d twice in differential mode', config(3, 0) + config(0, 0x107) + const(3, 0x80) + [enc('pin', pa=1, aa=4)] * 2 + show('jmis'), []))
    out.append(('z ends following', const(3, 0x80) + [enc('pin', aa=7), enc('pin', aa=3)] + const(3, 0) + [TOGGLE], []))
    out.append(('loop field under EXEC', [TOGGLE] * 3, ['stop', ('ex', enc('pin', ab=3, s=1, rr=3)), ('op', 0x73, 8)]))
    out.append(('jmp under EXEC inside a loaded pair', FLAG0 + [enc('pin', pa=2, aa=2, rr=2, g=8), enc('pin', pb=1, ab=3, rr=3)],
                [1, 'stop', ('ex', enc('jmp', rel=5)), ('op', 0x73, 8)]))
    for n in range(4):
        out.append((f'tstop {n} clocks after the start', timer(10, 0) + [enc('pin')] * n + [enc('tstop'), enc('mov', rd=0, rs=6)] + push(0), []))
    for again in ('run', 'step'):
        out.append((f'halted after {again}', [enc('halt')] + [TOGGLE] * 3, [('op', 0x73, 8), again, ('op', 0x73, 8)]))
    out.append(('bad byte inside a command', [], [('bad', 0x03), ('op', 0x73, 3)]))
    out.append(('SLOTMAP refused while EXEC waits', [], ['stop', ('ex', enc('pin', g=7)), ('wrreg', 2, 0x1B), ('op', 0x73, 2)]))
    out.append(('host memory access without a slot of engine 0', [], ['stop', ('wrreg', 2, 0x55), ('op', 0x70, 80, 0, 1, 1, 2, 3, 4), ('op', 0x71, 80, 0, 1)]))
    crc = [w for c, v in ((16, 0x1234), (17, 0x5678), (18, 0x8408), (19, 0x1021)) for w in config(c, v)]
    read = [w for c in (16, 17) for w in [enc('rcfg', rd=2, creg=c)] + push(2)]
    for right in (0, 1):
        out.append((f'LFSR, right = {right}', crc + config(20, right) + config(1, 8) + config(3, 0) + [SHIFT] * 5 + read, []))
    rise = lambda w: [w & ~15 | 8]                                # all engines act in the clock of a host write to SIG
    out.append(('two engines shift the LFSR in one clock', {0: crc + config(1, 8) + FLAG0 + rise(SHIFT) + [enc('pin')] * 8 + read,
                                                            1: config(0, 0x87) + config(1, 8) + FLAG0 + rise(SHIFT)}, [1]))
    out.append(('LFSR write against shift', {0: crc + config(1, 8) + FLAG0 + const(0, 0xBEEF) + rise(enc('pin')) + [enc('wcfg', creg=16, rs=0)] + [enc('pin')] * 8 + read,
                                             1: config(1, 8) + FLAG0 + const(0, 0xBEEF) + rise(enc('pin')) + [SHIFT] * 9}, [1]))
    out.append(('two LFSR writes in one clock', {e: FLAG0 + const(0, 0x1111 << e) + rise(enc('pin')) + [enc('wcfg', creg=16, rs=0)] + ([enc('pin')] * 9 + read if e == 0 else [])
                                                 for e in (0, 1)}, [1]))
    for a, b in (('sset', 'sclr'), ('sclr', 'sset')):
        out.append((f'{a} against {b} in one clock', {0: FLAG0 + rise(enc(a, n=3)) + [enc('pin')] * 9 + [enc('rcfg', rd=2, creg=21)] + push(2),
                                                      1: FLAG0 + rise(enc(b, n=3))}, [1]))
    out.append(('order of three streams', {e: FLAG0 + rise(enc('push', rs=0)) + [enc('push', rs=0)] * 3 for e in range(4)}, [1]))
    for gap in (0, 20, 45, 70):                                   # when a FIFO entry is freed while its escape is sent
        out.append((f'full TX FIFO with escapes, gap {gap}', [li(0, ESC)] + [w for _ in range(12) for w in [enc('push', rs=0)] + show('jovr') + [enc('ovclr')]
                    + [enc('pin')] * (gap // 6)], []))
    out.append(('host words lost while four engines use every slot', {e: [TOGGLE] * 100 + [enc('jmpa', addr=128 * e)] for e in range(4)},
                [('op', 0x70, 112, 0, 11, *range(24)), ('op', 0x2F), ('op', 0x71, 112, 0, 11), ('idle', 1500)]))
    return [(name, {e: c + STOP_HERE for e, c in (code if isinstance(code, dict) else {0: code}).items()}, host) for name, code, host in out]


# --- cases --------------------------------------------------------------------------------------
class Case:
    """Everything that determines a run; made from (level, seed) only."""

    def __init__(self, level, seed):
        r = self.r = random.Random(f'{level}:{seed}')
        g = Gen(r)
        self.level, self.seed = level, seed
        if level == 'directed':
            return self.fixed(*directed()[seed % len(directed())][1:])
        self.mem = []
        while len(self.mem) < 512:
            self.mem += g.body(40)
        self.mem = self.mem[:512]
        w = self.wave = Wave()
        w.rate(2)
        n_eng = LEVELS[level]
        self.engines = r.sample(range(4), n_eng)
        lfsr = [enc('li', rd=0, imm=0xB7), enc('lih', rd=0, imm=r.randrange(256))]
        lfsr += [enc('wcfg', creg=c, rs=0) for c in (16, 17, 18, 19, 20)]
        entry = {}
        for k, e in enumerate(self.engines):
            base = 128 * e
            code = (lfsr if k == 0 else []) + g.prologue(base)
            if level == 'single':
                names = list(INS)
                name = names[seed % len(names)]
                code += [g.one(name) for _ in range(1 if r.random() < .5 else 2)]
                code += [enc(p, rs=x, g=4) for x in range(8) for p in ('push', 'pushh')]
                code += [enc('pin', pa=2, aa=5, rr=1, g=1), enc('jmp', rel=-1 & 127)]
            else:
                n = r.randint(3, 10) if level == 'short' else r.randint(10, 60)
                code += g.body(n)
                code.append(enc('jmp', rel=-r.randint(1, min(n, 60)) & 127))
            entry[e] = base
            for i, x in enumerate(code):
                self.mem[(base + i) & 511] = x
            if len(code) <= HANDLER:                              # a watcher handler that returns
                self.mem[base + HANDLER:base + HANDLER + 5] = [g.pin(0, None, 0), g.one('mov') & ~15, g.one('push'), g.pin(0, None, 0), enc('ret')]
        if r.random() < .3:
            w.wrreg(2, r.choice([0xE4, 0x44, 0x24, 0x90, 0x1B, 0x00 if n_eng == 1 else 0xE4]) if n_eng > 1 else
                    r.choice([self.engines[0] * 0x55, 0xE4, 0x1B]))
        w.wrreg(4, r.choice([0, 0, r.randrange(65536)]) & ~8)
        for j in r.sample([x for x in range(16) if x not in (4, 5)], 11):
            w.wrreg(0x10 + j, r.randrange(4) | r.choice(self.engines) << 2 | r.randrange(4) << 4 | 64)
        for e in self.engines:
            w.ex(e, enc('jmpa', addr=entry[e]))
        if r.random() < .7:
            w.op(r.choice(self.engines))
            w.data(r.randrange(256) for _ in range(r.randint(1, 3)))
        w.op(0x30 | sum(1 << e for e in self.engines))
        w.idle(r.randint(200, 400))
        for _ in range({'single': 0, 'short': 6, 'long': 12, 'chip': 14, 'link': 14}[level]):
            if level != 'single' and r.random() < .3:             # start again somewhere else
                e = r.choice(self.engines)
                w.op(0x20 | 1 << e)
                w.ex(e, enc('jmpa', addr=r.randrange(512)))
                w.op(0x30 | 1 << e)
            else:
                (self.link_action if level == 'link' and r.random() < .7 else self.host_action)(g, w)
            w.idle(r.choice([0, 10, 60, 200]))
        if r.random() < .4:
            e = r.choice(self.engines)
            w.op(0x2F)
            w.op(0x73, 8 + e)
            w.idle(400)
            for x in r.sample(range(8), 3):
                w.ex(e, enc('push', rs=x))
                w.ex(e, enc('pushh', rs=x))
            w.op(0x71, r.randrange(256), r.randrange(2), 7)
            w.idle(1200)
        w.idle(500 if g.tcfg >> 8 & 3 == 2 else 200)
        self.loopback = r.random() < .4
        quiet = r.random() < .2
        self.rates = [0 if quiet else r.choice([.6, .3, .1, .03, .01, 0]) for _ in range(16)]
        self.level0 = r.randrange(65536)

    def fixed(self, code, host):
        self.mem = [0] * 512
        w = self.wave = Wave()
        w.rate(2)
        for j in range(4):
            w.wrreg(0x10 + j, 64 | j)
        for e, c in code.items():
            self.mem[128 * e:128 * e + len(c)] = c
            if e:
                w.ex(e, enc('jmpa', addr=128 * e))
        assert len(self.mem) == 512
        w.op(0)
        w.op(0x30 | sum(1 << e for e in code))
        w.idle(200 + 5 * max(len([x for x in c if x]) for c in code.values()))
        for x in host:
            if isinstance(x, str):
                w.op({'stop': 0x21, 'run': 0x31, 'step': 0x41}[x])
            elif isinstance(x, int):
                w.wrreg(3, x)
            elif x[0] == 'bad':                                   # a stop bit of 0 inside WRREG SIG
                n = len(w.t)
                w.wrreg(3, x[1])
                w.t[n + 20 * w.B:n + 20 * w.B] = [0] * w.B + [1] * w.B + [0] * (8 * w.B) + [1] * (3 * w.B)
            elif x[0] == 'ex':
                w.ex(0, x[1])
            else:
                getattr(w, x[0])(*x[1:])
            w.idle(60)
        w.idle(500)
        self.loopback, self.rates, self.level0 = False, [0] * 16, 0xFFFF

    def link_action(self, g, w):
        """Framing errors, breaks, refused and unknown operations, settings changed at run time."""
        r = self.r
        e = r.choice(self.engines)
        c = r.randrange(12)
        if c == 0:                                                # stop bit low
            v = r.choice([0, r.randrange(256), ESC])
            w.t += [x for bit in [0] + [v >> k & 1 for k in range(8)] + [0] for x in [bit] * w.B]
            w.idle(r.choice([1, 3, 20]))
        elif c == 1:                                              # break, perhaps inside a command
            if r.random() < .5:
                w.op(r.choice([0x60 | e, 0x70, 0x72]), r.randrange(256))
            w.t += [0] * r.randint(9 * w.B, 14 * w.B)
            w.idle(r.choice([1, 2, 30]))
        elif c == 2:                                              # glitch shorter or longer than half a bit
            w.t += [0] * r.randint(1, w.B)
            w.idle(12 * w.B)
        elif c == 3:
            w.op(r.choice([0x10, 0x2F, 0x64, 0x6F, 0x75, 0x80, 0xFF]))
            if w.t and r.random() < .5:
                w.op(0x3F & (0x30 | sum(1 << x for x in self.engines)))
        elif c == 4:
            w.ex(e, g.body(1)[0])                                 # refused if e runs
        elif c == 5:                                              # refused if anything runs
            w.wrreg(2, r.choice([0xE4, 0x1B]))
        elif c == 6:
            w.wrreg(4, r.randrange(65536) & ~8)
        elif c == 7:
            j = r.choice([x for x in range(16)])
            w.wrreg(0x10 + j, r.randrange(4) | e << 2 | r.randrange(8) << 4)
        elif c == 8:
            w.op(0x50 | 1 << e)
            w.ex(e, enc('jmpa', addr=128 * e))
            w.op(0x30 | 1 << e)
        elif c == 9:                                              # a stopped engine: stop during a guard wait
            w.op(0x20 | 1 << e)
            w.ex(e, g.one(r.choice(['mov', 'push', 'pull', 'smp', 'evt', 'ld', 'st'])))
            w.op(r.choice([0x20, 0x30, 0x40]) | 1 << e)
            w.op(0x20 | 1 << e)
            w.op(0x30 | 1 << e)
        elif c == 10:
            w.op(0x73, r.choice([0, 5, 8 + e]))                   # a reply while streams run
        else:
            w.wrreg(6, r.randrange(256))

    def host_action(self, g, w):
        r = self.r
        e = r.choice(self.engines)
        c = r.random()
        if c < .55:
            w.op(e)
            w.data(r.choice([r.randrange(256), r.randrange(256), ESC]) for _ in range(r.randint(1, 5)))
        elif c < .65:
            w.wrreg(3, r.randrange(256))
        elif c < .72:
            w.op(0x73, r.choice([0, 1, 2, 3, 5, 8, 9, 10, 11, 0x33]))
            w.idle(300)
        elif c < .78:
            w.wrreg(6, r.randrange(256))
        elif c < .88:
            w.op(0x20 | 1 << e)
            for _ in range(r.randint(0, 3)):
                w.op(0x40 | 1 << e)
            if r.random() < .6:
                w.ex(e, g.pin() if r.random() < .5 else g.body(1)[0])
            w.op(0x30 | 1 << e)
        elif c < .92:
            w.op(0x74)
            w.idle(200)
        elif c < .95:
            w.op(0x71, r.randrange(256), r.randrange(2), r.randrange(4))
            w.idle(600)
        elif c < .97:
            a = r.randrange(512)
            w.op(0x70, a & 255, a >> 8, 1, *[b for x in g.body(2)[:2] for b in (x & 255, x >> 8)])
        else:
            w.op(0x30 | 1 << e)


def run_pair(wave, mem, pins):
    """Clock both chips. pins(clock, uo, uio_out, uio_oe) = 16 input levels; bit 3 is H_RX."""
    iss, ref = new_iss(), cleo_ref.Cleo(KNOWN)
    iss.mem[:] = list(mem)
    ref.mem[:] = list(mem)
    bits = ([], [])
    a = (0x10, 0, 0)
    for c, h in enumerate(wave):
        x = pins(c, *a)
        ui, uio = x & 0xF7 | h << 3, x >> 8
        iss.step(ui, uio)
        ref.step(ui, uio)
        a = (iss.uo, iss.uio_out, iss.uio_oe)
        b = (ref.uo, ref.uio_out, ref.uio_oe)
        bits[0].append(a[0] >> 4 & 1)
        bits[1].append(b[0] >> 4 & 1)
        if a != b:
            return dict(clock=c, iss=a, ref=b, clocks=c + 1, bits=bits)
    return dict(clock=None, clocks=len(wave), bits=bits)


def pin_source(r, level0, rates, loopback=False, cross=()):
    """Random levels; loopback: a driven uio pad reads back; cross: ui[k] = uo[j] for (k, j)."""
    state = [level0]

    def pins(c, uo, out, oe):
        for j, p in enumerate(rates):
            if p and r.random() < p:
                state[0] ^= 1 << j
        x = state[0]
        if loopback:
            x = x & ~(oe << 8) | (out & oe) << 8
        for k, j in cross:
            x = x & ~(1 << k) | (uo >> j & 1) << k
        return x
    return pins


def finish(res, level, seed):
    n = [decode(b, lambda i: 4 if i > RATE_FROM else 16) for b in res.pop('bits')]
    if res['clock'] is None and n[0] != n[1]:
        res.update(clock=res['clocks'], error='H_TX bytes differ')
    res.update(level=level, seed=seed, bytes=len(n[1]))
    return res


def run_case(level, seed):
    cs = Case(level, seed)
    pins = pin_source(random.Random(seed), cs.level0, cs.rates, cs.loopback)
    return finish(run_pair(cs.wave.t, cs.mem, pins), level, seed)


# --- the programs of docs/spec/programs -----------------------------------------------------------
PROGS = os.path.join(ROOT, 'docs/spec/programs')


def program_list():
    return sorted(f[:-2] for f in os.listdir(PROGS) if f.endswith('.s'))


def assemble(name):
    """The assembler as a separate process; returns the records of the .bin (HOSTIF 7)."""
    with tempfile.TemporaryDirectory() as d:
        p = subprocess.run([sys.executable, os.path.join(ROOT, 'sw/jspe_asm.py'), os.path.join(PROGS, name + '.s'),
                            '-o', os.path.join(d, 'x')], capture_output=True, text=True, cwd=ROOT)
        if p.returncode:
            raise RuntimeError((p.stderr or p.stdout).strip()[-200:])
        b = open(os.path.join(d, 'x.bin'), 'rb').read()
    assert b[:5] == b'JSPE\x01'
    u16 = lambda i: b[i] | b[i + 1] << 8                          # noqa: E731
    i, rec = 8, []
    for _ in range(u16(6)):
        t = b[i]
        if t == 1:
            n = u16(i + 3)
            rec.append(('mem', u16(i + 1), [u16(i + 5 + 2 * k) for k in range(n)]))
            i += 5 + 2 * n
        elif t == 2:
            rec.append(('reg', b[i + 1], u16(i + 2)))
            i += 4
        elif t == 3:
            rec.append(('exec', b[i + 1], u16(i + 2)))
            i += 4
        elif t in (4, 5):
            rec.append(({4: 'run', 5: 'rst'}[t], b[i + 1]))
            i += 2
        else:
            assert t == 6
            i += 5
    assert i == len(b)
    return rec


def run_program(name, seed, clocks=9000):
    r = random.Random(f'{name}:{seed}')
    mem, w, engines = [0] * 512, Wave(), 0
    w.rate(2)
    for x in assemble(name):
        if x[0] == 'mem':
            mem[x[1]:x[1] + len(x[2])] = x[2]
            if len(x[2]) <= 24:                                   # short images also through the link
                w.op(0x70, x[1] & 255, x[1] >> 8, len(x[2]) - 1, *[b for v in x[2] for b in (v & 255, v >> 8)])
        elif x[0] == 'reg':
            w.wrreg(x[1], x[2])
        elif x[0] == 'exec':
            w.ex(x[1], x[2])
            w.idle(12)
        elif x[0] == 'rst':
            w.op(0x20 | x[1])
            w.op(0x50 | x[1])
        else:
            w.op(0x30 | x[1])
            engines = x[1]
    es = [e for e in range(4) if engines >> e & 1]
    end = len(w.t) + clocks
    while len(w.t) < end:
        c = r.random()
        if c < .8:
            w.op(r.choice(es))
            w.data(r.choice([r.randrange(256), r.randrange(8), 0, 255]) for _ in range(r.randint(1, 4)))
        elif c < .9:
            w.op(0x73, 8 + r.choice(es))
        else:
            w.wrreg(3, r.randrange(256))
        w.idle(r.choice([50, 300, 1000]))
    rate = [r.choice([.05, .02, .005, .001, 0]) for _ in range(16)]
    cross = [(7, 0), (4, 3), (6, 6), (5, 7), (2, 1)] if seed & 1 else []   # loop-back wiring of PINS 3
    pins = pin_source(r, 0xFFFF, rate, True, cross)
    return finish(run_pair(w.t, mem, pins), name, seed)


def job(a):
    try:
        r = run_case(*a) if a[0] in LEVELS else run_program(*a)
    except Exception as ex:                                     # an ISS error is a result too
        return dict(level=a[0], seed=a[1], clock=-1, clocks=0, bytes=0, error=f'{type(ex).__name__}: {ex}')
    return r


def sweep(levels, first, n, jobs, show=8):
    """All levels in one pool. Returns the results that differ."""
    t0 = time.time()
    args = [(lv, first + i) for i in range(n) for lv in levels]
    if jobs > 1:
        with Pool(jobs) as p:
            rs = p.map(job, args, chunksize=1)
    else:
        rs = [job(a) for a in args]
    groups = [lv for lv in levels if lv in LEVELS] + (['programs'] if set(levels) - set(LEVELS) else [])
    for lv in groups:
        r = [x for x in rs if (x['level'] == lv if lv in LEVELS else x['level'] not in LEVELS)]
        print(f"{lv}: {len(r)} programs, seeds {first}..{first + n - 1}, {sum(x['clocks'] for x in r)} clocks, "
              f"{sum(x['bytes'] for x in r)} host bytes, {sum(x['clock'] is not None for x in r)} mismatches")
    bad = [x for x in rs if x['clock'] is not None]
    for x in bad[:show]:
        print('  ', {k: v for k, v in x.items() if k not in ('clocks', 'bytes')})
    print(f'{time.time() - t0:.0f} s')
    return bad


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('level', nargs='*', default=['single', 'short', 'long', 'chip'])
    ap.add_argument('--n', type=int, default=100)
    ap.add_argument('--seed', type=int, default=0)
    ap.add_argument('--jobs', type=int, default=min(12, os.cpu_count() or 1))
    ap.add_argument('--show', type=int, default=8)
    a = ap.parse_args()
    if a.level == ['programs']:
        a.level = program_list()
    return 1 if sweep(a.level, a.seed, a.n, a.jobs, a.show) else 0


if __name__ == '__main__':
    sys.exit(main())
