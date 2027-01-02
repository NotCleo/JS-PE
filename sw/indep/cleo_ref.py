"""Independent reference model of one Cleo chip, written from the documents only.

Sources: docs/spec/isa.md, arch.md, hostif.md, pins.md, isa.yaml (encodings), docs/03_isa.md.
No import from the repository. Rules: sw/indep/README.md. "Qn" marks a place where the
documents leave a choice; the list with the readings is in sw/indep/README.md.
Not modelled: memory feeder (FEED), 10BASE-T receiver (ERX*), the flop memory build.
"""

M16 = 0xFFFF


def sext(v, bits):
    return v - (1 << bits) if v >> (bits - 1) & 1 else v


class Fifo:
    """Depth 4. Levels are the ones at the start of the clock (ARCH 2.4)."""

    def __init__(self):
        self.q = []
        self.wr = None
        self.rd = False
        self.flush = False

    def empty(self):
        return len(self.q) == 0

    def full(self):
        return len(self.q) == 4

    def free(self):
        return 4 - len(self.q)

    def edge(self):
        was_full = self.full()
        if self.rd and self.q:
            self.q.pop(0)
        if self.wr is not None and not was_full:
            self.q.append(self.wr)
        if self.flush:
            self.q = []
        self.wr, self.rd, self.flush = None, False, False


def defined(w):
    """isa.md 8 and 11: True if the word is a listed encoding."""
    if w >> 15 == 0 or w >> 14 == 2:
        return True
    top = w >> 12
    if top == 0xC:
        cond = w >> 7 & 31
        return cond != 1 and cond >> 1 <= 12
    if top == 0xD:
        sub, k, n = w >> 10 & 3, w >> 7 & 7, w >> 4 & 7
        if sub in (0, 3):
            return True
        if sub == 1:
            return k < 4
        if k == 0:
            return n != 7
        if k in (1, 2, 3):
            return True
        return k == 5 and n < 4
    if top == 0xE:
        return True
    x = w & 0xFFF
    if x >> 10 == 0:
        return (x >> 6 & 15) not in (3, 13, 14, 15)
    if x >> 10 == 1:
        return True
    kind = x >> 8
    if kind in (8, 9):
        return x & 1 == 0
    if kind == 10:
        return x >> 3 & 31 != 21
    return kind == 11


def jump_target(w, addr):
    """Target of an unconditional jmp at addr, else None."""
    if w & 0xFF80 == 0xC000:
        return (addr + 1 + sext(w & 127, 7)) & 511
    if w & 0xFE00 == 0xF400:
        return w & 511
    return None


class HostPulses:
    """What the link asks of one engine in this clock."""

    def __init__(self):
        self.run = self.stop = self.step = self.rst = False
        self.exec_word = None
        self.clr_ovr = self.clr_ht = False
        self.rx_ovf = False


class Engine:
    def __init__(self):
        # Not reset by the hardware (ARCH 9.1); 0 here, programs write them first.
        self.R = [0, 0, 0]
        self.S = self.P = self.C = self.T = 0
        self.rxf, self.txf = Fifo(), Fifo()
        self.prev = [0] * 4
        self.reset()

    def reset(self):
        self.run = self.xm = self.stepm = False
        self.IR, self.irv, self.PC = 0, False, 0
        self.HR, self.hrv = 0, False
        self.PF, self.pfv, self.FP = 0, False, 1
        self.L = 0
        self.mo_v = False
        self.fl_v = self.fl_ld = False
        self.wen = 0
        self.wprev = [0, 0]
        self.F, self.D = [0] * 10, [0] * 10
        self.ovr = 0
        self.Z = self.CY = 0
        self.halted = self.trap = 0
        self.waiting = 0
        self.shcfg, self.tapcfg, self.tcfg = 0x0007, 0, 0
        self.bind = [0, 0]
        self.bind_new = [False, False]
        self.cc = [0, 0]
        self.wv = [0, 0]
        self.N = self.B = self.PAR = self.RUN = self.LV = self.LD = 0
        self.val, self.oe, self.fol = [0] * 4, [0] * 4, [0] * 4
        self.trun = self.tone = self.skip = 0
        self.FA = self.PSC = 0

    # --- registers -------------------------------------------------------------------------
    def get(self, r):
        if r < 3:
            return self.R[r]
        return (self.S, self.P, self.C, self.T, self.L)[r - 3]

    def put(self, r, v):
        if r < 3:
            self.R[r] = v & M16
        elif r == 3:
            self.S = v & M16
        elif r == 4:
            self.P = v & M16
        elif r == 5:
            self.C = v & M16
        elif r == 7:
            self.L = v & 511

    def status(self):
        return (self.PC | int(self.run) << 9 | self.waiting << 10 | self.ovr << 11
                | self.trap << 12 | self.halted << 13
                | int(not self.rxf.empty()) << 14 | int(not self.txf.empty()) << 15)

    # --- shifter helpers (isa.md 7) --------------------------------------------------------
    def wl(self):
        return self.shcfg & 15

    def tap_out(self, s):
        return s & 1 if self.shcfg >> 4 & 1 else s >> self.wl() & 1

    def shifted(self, s, f):
        w = self.wl()
        mask = (2 << w) - 1
        if self.shcfg >> 4 & 1:
            return (s & mask) >> 1 | f << w
        return (s << 1 | f) & mask

    def tap(self, t):
        rl_ones = self.tapcfg >> 7 & 1
        if rl_ones:
            self.RUN = min(self.RUN + 1, 7) if t else 0
        else:
            self.RUN = min(self.RUN + 1, 7) if t == self.B else 1
        self.B = t

    # --- one clock ---------------------------------------------------------------------------
    def clock(self, lvl, sig, lfsr, rdata, own, h):
        """own: this clock's memory slot belongs to this engine. Returns the requests."""
        out = dict(mem=None, req=False, sset=0, sclr=0, lf_bit=None, lf_wr=None)
        if h.rst:
            self.prev = self.pin_levels(lvl, sig)
            self.reset()
            self.rxf.flush = self.txf.flush = True
            return out

        # events of the clock
        level = self.pin_levels(lvl, sig)
        rise, fall = [0] * 4, [0] * 4
        for p in range(4):
            if not self.bind_new[p >> 1]:
                rise[p] = level[p] & ~self.prev[p] & 1
                fall[p] = ~level[p] & self.prev[p] & 1
        self.bind_new = [False, False]
        pre = self.tcfg >> 8 & 3
        st = {0: True, 1: self.PSC & 15 == 15, 2: self.PSC == 255, 3: True}[pre]
        count = bool(self.trun and st and not self.skip)
        tick = int(count and self.T == 0)
        tock = int(count and self.T == self.C)
        hrx, htx = int(not self.rxf.empty()), int(not self.txf.full())
        inpin = self.shcfg >> 5 & 3
        mis = level[inpin] ^ self.LD
        signals = level + rise + fall + [tick, tock, mis, hrx]
        cc = []
        for k in (0, 1):
            a, b = signals[self.cc[k] & 15], signals[self.cc[k] >> 4 & 15]
            cc.append(self.cc[k] >> 8 >> (b << 1 | a) & 1)
        live = rise + fall + [tick, tock]
        spin, sedge = self.tcfg >> 12 & 3, self.tcfg >> 10 & 3
        sync_edge = (sedge & 1 and rise[spin]) or (sedge & 2 and fall[spin])

        active = self.run or self.xm
        inj = self.xm
        arrive = self.fl_v
        arrive_ld = self.fl_v and self.fl_ld
        self.fl_v = self.fl_ld = False

        # prefetcher folds an unconditional jmp that is valid in PF (ARCH 4.2)
        if active and self.pfv:
            t = jump_target(self.PF, self.FP)
            if t is not None:
                self.FP, self.pfv = t, False

        watcher = None
        if self.run and not self.xm:
            for k in (1, 0):
                if self.wen >> k & 1 and self.cc[k] >> 12 & 3 in (1, 2) and cc[k] and not self.wprev[k]:
                    watcher = k

        # what this clock does; filled in by the branches below
        self.x = dict(redirect=None, done=False, stay=False, swap=False, timer=None, watch=watcher is not None,
                      stop=False, ovr=0, ovclr=False, pin=set())
        x = self.x
        data_req = False
        consumed = None
        abort = waiting = False
        old_S, old_P, old_C, old_T, tcfg = self.S, self.P, self.C, self.T, self.tcfg
        # a following pin samples the tap of S as it is in this clock (Q8)
        fol_D = self.tap_out(old_S) ^ (self.shcfg >> 7 & 1)

        if watcher is not None:
            x['redirect'] = self.wv[watcher]
            if self.cc[watcher] >> 12 & 3 == 2:
                self.L = self.PC
            else:
                abort = True
            self.mo_v = False
        elif self.mo_v:
            data_req = self.memory(active, arrive_ld, rdata, own, out)
        elif active and self.irv:
            w = self.IR
            if not defined(w):
                self.trap = 1
                self.run = False
                self.stepm = False
                if self.xm:
                    self.xm = self.irv = False
            else:
                g = w & 15 if (w >> 15 == 0 or w >> 14 == 2 or w >> 12 == 13) else 0
                ev = {1: 8, 2: 9}.get(g, g - 8 if g >= 8 else None)
                if ev is not None:
                    ok = live[ev] or self.F[ev]
                else:
                    ok = {0: 1, 3: hrx, 4: htx, 5: cc[0], 6: cc[1], 7: 0}[g]
                if ok:
                    consumed = ev
                    if w >> 9 == 0x7C:          # ld, st
                        self.mo_v = True
                        data_req = self.memory(active, False, rdata, own, out)
                    else:
                        self.execute(w, level, mis, hrx, htx, cc, lfsr, sig, out)
                else:
                    waiting = True

        # timer (ARCH 7), with the values of the start of the clock
        self.timer_edge(st, old_P, old_C, old_T, tcfg, sync_edge)

        # event flags (ARCH 6)
        timer_started = self.x['tstart']
        if not active or abort or waiting:
            self.F, self.D = [0] * 10, [0] * 10
        else:
            for e in range(10):
                if e == consumed:
                    if self.D[e]:
                        x['ovr'] = 2
                    self.F[e] &= live[e]
                    self.D[e] = 0
                elif live[e]:
                    self.D[e] |= self.F[e]
                    self.F[e] = 1
        if timer_started:
            self.F[8] = self.F[9] = self.D[8] = self.D[9] = 0
        self.waiting = int(waiting)
        if x['ovclr']:
            self.ovr = 0
        if x['ovr']:
            self.ovr = 1

        # following pins (isa.md 7)
        for p in range(4):
            if self.fol[p] and p not in x['pin']:
                self.val[p] = fol_D

        # next instruction and fetch (ARCH 4.2, 5.7, 5.9)
        self.sequence(active, inj, arrive and not arrive_ld, arrive, rdata, data_req, own, out)

        self.prev = level
        self.wprev = cc
        self.host_control(h)
        return out

    def pin_levels(self, lvl, sig):
        r = []
        for p in range(4):
            f = self.bind[p >> 1] >> (8 * (p & 1))
            s = f & 31
            if s < 16:
                v = lvl >> s & 1
            elif s < 24:
                v = sig >> (s - 16) & 1
            else:
                v = int(s == 25)
            r.append(v ^ (f >> 5 & 1))
        return r

    def memory(self, active, arrived, rdata, own, out):
        """ld/st in progress (isa.md 8.8). Returns True if the data access is requested."""
        w = self.IR
        reg, rb, mode = w >> 5 & 7, w >> 3 & 3, w >> 1 & 3
        base = self.get(rb)
        ea = (base + (0, 1, self.S, self.S)[mode]) & M16
        store = w >> 8 & 1
        if store:
            if not active:
                return False
            if own:
                out['mem'] = (1, ea & 511, self.get(reg))
                if mode & 1:
                    self.put(rb, ea)
                self.mo_v = False
                self.x['done'] = True
            return True
        if arrived:
            if mode & 1:
                self.put(rb, ea)
            self.put(reg, rdata)
            self.mo_v = False
            self.x['done'] = True
            return False
        if not active:
            return False
        if own:
            out['mem'] = (0, ea & 511, 0)
            self.fl_v = self.fl_ld = True
        return True

    # --- operations ----------------------------------------------------------------------------
    def push(self, v, htx):
        if htx:
            self.txf.wr = v
        else:
            self.x['ovr'] = 1

    def execute(self, w, level, mis, hrx, htx, cc, lfsr, sig, out):
        x = self.x
        x['done'] = True
        if w >> 15 == 0:
            self.pin_instant(w, level, hrx, htx, out)
            return
        rel = (self.PC + 1 + sext(w >> 4 & 127, 7)) & 511
        if w >> 14 == 2:
            if level[w >> 11 & 3] == w >> 13 & 1:
                x['redirect'] = rel
            return
        top = w >> 12
        if top == 0xC:
            src = [1, self.Z, self.CY, self.B, self.PAR, self.limit(), int(self.N != 0), hrx, htx,
                   cc[0], cc[1], self.ovr, mis][w >> 8 & 15]
            if src ^ (w >> 7 & 1):
                x['redirect'] = (self.PC + 1 + sext(w & 127, 7)) & 511
        elif top == 0xD:
            self.move_group(w, level, hrx, htx, out)
        elif top == 0xE:
            op, rd, imm = w >> 10 & 3, w >> 8 & 3, w & 255
            a = self.get(rd)
            if op == 0:
                self.put(rd, imm)
            elif op == 1:
                self.put(rd, a & 255 | imm << 8)
            elif op == 2:
                self.put(rd, self.flags(a + (sext(imm, 8) & M16)))
            else:
                self.flags(a + (~imm & M16) + 1)
        else:
            self.rx_group(w, lfsr, sig, out)

    def limit(self):
        rl = self.tapcfg >> 4 & 7
        return int(rl != 0 and self.RUN == rl)

    def flags(self, r):
        self.Z, self.CY = int(r & M16 == 0), r >> 16 & 1
        return r & M16

    def move_group(self, w, level, hrx, htx, out):
        x = self.x
        sub, k, n = w >> 10 & 3, w >> 7 & 7, w >> 4 & 7
        if sub == 0:
            self.put(k, self.get(n))
        elif sub == 1:
            if k == 0:
                self.push(self.get(n) & 255, htx)
            elif k == 1:
                self.push(self.get(n) >> 8, htx)
            elif not hrx:
                x['ovr'] = 1
            else:
                b = self.rxf.q[0]
                self.rxf.rd = True
                self.put(n, b if k == 2 else self.get(n) & 255 | b << 8)
        elif sub == 3:
            self.push(256 | w >> 4 & 63, htx)
        elif k == 0:
            if n == 0:
                x['timer'] = ('sync', None)
            elif n == 1:
                x['timer'] = ('stop', None)
            elif n == 2:
                t = self.sample(level)
                self.tap(t)
                self.PAR ^= t
            elif n == 3:
                self.word_restart()
            elif n == 4:
                x['ovclr'] = True
            elif n == 5:
                x['redirect'] = self.L
            else:
                x['stop'] = True
                self.halted = 1
        elif k == 1:
            x['timer'] = ('set', self.get(n))
        elif k == 2:
            out['sset'] = 1 << n
        elif k == 3:
            out['sclr'] = 1 << n
        else:
            self.wen = n & 3

    def word_restart(self):
        self.N, self.PAR, self.RUN = 0, self.tapcfg >> 2 & 1, 0

    def rx_group(self, w, lfsr, sig, out):
        f = w & 0xFFF
        rd, rs = w >> 3 & 7, w & 7
        if f >> 10 == 0:
            a, b, c = self.get(rd), self.get(rs), self.CY
            op = f >> 6 & 15
            if op == 0:
                self.put(rd, self.flags(a + b))
            elif op == 1:
                self.put(rd, self.flags(a + b + c))
            elif op == 2:
                self.put(rd, self.flags(a + (b ^ M16) + 1))
            elif op == 4:
                self.flags(a + (b ^ M16) + 1)
            elif op in (5, 6, 7, 8):
                r = {5: a & b, 6: a | b, 7: a ^ b, 8: a & b}[op]
                self.Z = int(r == 0)
                if op != 8:
                    self.put(rd, r)
            else:
                r = {9: b << 1, 10: b >> 1, 11: b << 1 | c, 12: c << 15 | b >> 1}[op] & M16
                self.Z = int(r == 0)
                self.CY = b >> 15 if op in (9, 11) else b & 1
                self.put(rd, r)
        elif f >> 9 == 2:
            self.x['redirect'] = w & 511
        elif f >> 9 == 3:
            self.L = (self.PC + 1) & 511
            self.x['redirect'] = w & 511
        elif f >> 8 == 10:
            self.config(w >> 3 & 31, self.get(w & 7), out)
        else:
            idx = w >> 3 & 31
            self.put(w & 7, {16: lfsr & M16, 17: lfsr >> 16, 21: sig}.get(idx, 0))

    def config(self, idx, v, out):
        if idx == 0:
            self.shcfg = v
            self.word_restart()
        elif idx == 1:
            self.tapcfg = v
        elif idx == 2:
            self.tcfg = v
        elif idx in (3, 4):
            self.bind[idx - 3] = v
            self.bind_new[idx - 3] = True
        elif idx in (5, 6):
            self.cc[idx - 5] = v
        elif idx in (7, 8):
            self.wv[idx - 7] = v & 511
        elif 16 <= idx <= 20:
            out['lf_wr'] = (idx, v)

    def sample(self, level):
        lv = level[self.shcfg >> 5 & 3]
        b = lv ^ (self.LV if self.shcfg >> 8 & 1 else 0) ^ (self.shcfg >> 7 & 1)
        self.LV = lv
        return b

    def pin_instant(self, w, level, hrx, htx, out):
        """isa.md 8.1, in the order given there."""
        x = self.x
        pa, aa, pb, ab, s, rr = (w >> 13 & 3, w >> 10 & 7, w >> 9 & 1, w >> 7 & 3, w >> 6 & 1, w >> 4 & 3)
        inv, diff = self.shcfg >> 7 & 1, self.shcfg >> 8 & 1
        apush, apull = self.shcfg >> 9 & 1, self.shcfg >> 10 & 1
        xfer_ok = (not apush or htx) and (not apull or hrx)
        state = dict(S=self.S, wend=False, moved=False)

        def shift(f, t):
            wl = self.wl()
            n = self.N
            state['wend'] = n == 1 or (n == 0 and wl == 0)
            state['S'] = self.shifted(state['S'], f)
            podd = self.tapcfg >> 2 & 1
            self.PAR = (podd if n == 0 else self.PAR) ^ t
            self.N = wl if n == 0 else n - 1
            if self.tapcfg >> 3 & 1:
                out['lf_bit'] = t
            self.tap(t)
            if state['wend'] and (apush or apull) and xfer_ok:
                state['moved'] = True
                if apush:
                    self.txf.wr = state['S'] & 255
                if apull:
                    state['S'] = self.rxf.q[0]
                    self.rxf.rd = True

        if s:
            b = self.sample(level)
            shift(b, b)
        D = self.tap_out(state['S']) ^ inv
        old_val = list(self.val)
        stuff = None
        if aa:
            x['pin'].add(pa)
            if aa in (1, 2):
                self.val[pa], self.oe[pa], self.fol[pa] = aa - 1, 1, 0
            elif aa == 3:
                self.oe[pa], self.fol[pa] = 0, 0
            elif aa in (4, 5):
                self.val[pa] = old_val[pa] ^ D if diff else D
                self.oe[pa], self.fol[pa] = 1, 0
                self.LD = D                                     # Q7
                if aa == 5 and not s:
                    shift(1, D)
            elif aa == 6:
                alt = self.tapcfg & 3
                v = (self.PAR, D ^ 1, self.B ^ 1, self.B)[alt]  # Q5: B and PAR after the sample
                if alt == 2:
                    stuff = v
                self.val[pa], self.oe[pa], self.fol[pa] = v, 1, 0
                self.LD = v
            else:
                self.val[pa], self.oe[pa], self.fol[pa] = D, 1, 1
                self.LD = D
        if ab:
            x['pin'].add(pb)
            self.val[pb] = old_val[pb] ^ 1 if ab == 3 else ab - 1
            self.oe[pb], self.fol[pb] = 1, 0
        if stuff is not None:                                   # Q6: after the tap of a sampled bit
            self.tap(stuff)
        self.S = state['S']

        loop_end = state['wend'] and not state['moved']
        if rr == 0 or self.xm:
            return
        if rr == 1:
            if not loop_end:
                x['stay'] = True
            else:
                self.hrv = False
        elif rr == 2:
            if not loop_end:
                if self.hrv:
                    x['swap'] = True
                else:
                    self.HR, self.hrv = w, True
            elif self.hrv:
                self.hrv = False
            else:
                x['redirect'] = (self.PC + 2) & 511
        else:
            if loop_end:
                self.hrv = False
            elif self.hrv:
                x['swap'] = True
            else:
                x['redirect'] = (self.PC - 1) & 511

    # --- timer -----------------------------------------------------------------------------------
    def timer_edge(self, st, P, C, T, tcfg, sync_edge):
        cmd = self.x['timer']
        start = None
        if cmd and cmd[0] == 'sync':
            start = (P, 0)
        elif cmd and cmd[0] == 'set':
            start = (cmd[1], 1)
        elif sync_edge:
            if not tcfg >> 14 & 1:
                start = (P, 0)
            elif not self.trun or T < C:
                start = (P, 1)
        self.x['tstart'] = start is not None
        if start:
            self.T, self.tone = start
            self.trun, self.FA, self.PSC, self.skip = 1, 0, 0, 0
            return
        if cmd and cmd[0] == 'stop':
            self.trun = 0                                       # Q13: T holds from this clock on
            return
        if self.trun:
            self.PSC = self.PSC + 1 & 255                       # Q9
            if st:
                if self.skip:
                    self.skip = 0
                elif T == 0:
                    if self.tone:
                        self.trun = 0
                    else:
                        self.T = P
                        fa = self.FA + (tcfg & 255)
                        self.FA, self.skip = fa & 255, fa >> 8
                else:
                    self.T = T - 1

    # --- sequencer -------------------------------------------------------------------------------
    def sequence(self, active, inj, word_in, arrive, rdata, data_req, own, out):
        x = self.x
        if x['stop']:
            self.run = False
        finished = x['done'] or x['redirect'] is not None
        if self.stepm and finished and not x['watch']:          # a watcher is no instruction
            self.run = self.stepm = False
        req = None
        if inj:
            # an injected instruction: no program fetch around it (Q10)
            if finished:
                if x['redirect'] is not None:
                    self.PC = x['redirect']
                self.FP = (self.PC + 1) & 511
                self.xm = self.irv = False
        elif x['redirect'] is not None:
            self.irv = self.pfv = self.hrv = False
            self.PC = x['redirect']
            self.FP = (self.PC + 1) & 511
            req = self.PC
        elif x['swap']:
            self.PC = (self.PC + (1 if self.IR >> 4 & 3 == 2 else -1)) & 511
            self.IR, self.HR = self.HR, self.IR
            req = self.prefetch(word_in, rdata)
        elif x['done'] and not x['stay']:
            self.PC = self.FP
            self.FP = (self.FP + 1) & 511
            if self.pfv:
                self.IR, self.pfv = self.PF, False
            elif word_in:
                self.IR = rdata
            else:
                self.irv = False
                if not arrive and not data_req:
                    req = self.PC
        elif not self.irv:
            if word_in:
                self.IR, self.irv = rdata, True
            else:
                req = self.PC
        elif not data_req:
            req = self.prefetch(word_in, rdata)
        if not active:
            req = None
        out['req'] = data_req or req is not None
        if req is not None and own:
            out['mem'] = (0, req, 0)
            self.fl_v, self.fl_ld = True, False

    def prefetch(self, word_in, rdata):
        if word_in:
            self.PF, self.pfv = rdata, True
            return None
        return None if self.pfv or self.mo_v else self.FP

    def host_control(self, h):
        if h.clr_ovr:
            self.ovr = 0
        if h.rx_ovf:
            self.ovr = 1
        if h.stop:
            self.run = self.stepm = False
            if self.xm:
                self.xm = self.irv = self.mo_v = False
                self.fl_v = self.fl_ld = False
        if h.exec_word is not None:
            self.IR, self.irv, self.xm = h.exec_word, True, True
            self.pfv = self.hrv = self.mo_v = self.fl_v = self.fl_ld = False
            self.FP = (self.PC + 1) & 511
        if h.run:
            self.run, self.stepm, self.halted = True, False, 0
        if h.step:
            self.run, self.stepm, self.halted = True, True, 0       # Q14: the documents say it for RUN only
        if h.clr_ht:
            self.halted = self.trap = 0


class Link:
    """Host link (hostif.md)."""
    ESC = 0x1B

    def __init__(self):
        self.rate = 0
        self.rx_t = None            # clocks since the start bit was seen
        self.rx_B = 16
        self.rx_sh = 0
        self.rx_break = False
        self.state = 'data'
        self.args, self.need, self.op = [], 0, 0
        self.sel = None
        self.act = []               # engine commands (engine, name, value), pulses in this clock
        self.wr_addr = self.wr_left = 0
        self.wr_lo = None
        self.wr_pend = None         # (addr, word) waiting for a free slot
        self.h_tx, self.h_rdy = 1, 0
        self.tx_rem, self.tx_bits, self.tx_B = 0, [], 16
        self.second = None          # second byte of a notice or stream escape
        self.reply = []             # bytes of the reply still to send
        self.rd_addr = self.rd_left = 0
        self.rd_wait = False
        self.notes = [0] * 13       # ovr0-3, halted0-3, trap0-3, link error
        self.lvl_prev = [0] * 12
        self.cur, self.served = None, 0

    def bit_clk(self):
        return (16, 8, 4, 16)[self.rate]

    # receiver: returns None, ('byte', b) or ('bad', b)
    def receive(self, s):
        if self.rx_break:
            if s:
                self.rx_break = False
            return None
        if self.rx_t is None:
            if s:
                return None
            self.rx_t, self.rx_B, self.rx_sh = 0, self.bit_clk(), 0
        t, B = self.rx_t - self.rx_B // 2, self.rx_B
        self.rx_t += 1
        if t < 0 or t % B:
            return None
        i = t // B
        if i == 0:
            if s:                   # Q1: a start bit that has gone high again is no start bit
                self.rx_t = None
            return None
        if i <= 8:
            self.rx_sh |= s << (i - 1)
            return None
        self.rx_t = None
        if s:
            return ('byte', self.rx_sh)
        self.rx_break = True
        return ('bad', self.rx_sh)

    def parse(self, ev):
        """At the stop sample: the operation, whose effect is visible in the next clock."""
        kind, b = ev
        if kind == 'bad':
            if b == 0:
                self.state = 'data'
            return ('err',)
        if self.state == 'data':
            if b == self.ESC:
                self.state = 'esc'
                return None
            return ('byte', self.sel, b) if self.sel is not None else ('err',)
        if self.state == 'esc':
            self.state = 'data'
            if b == self.ESC:
                return ('byte', self.sel, b) if self.sel is not None else ('err',)
            if b < 4:
                self.sel = b
                return None
            hi, m = b & 0xF0, b & 15
            if hi in (0x20, 0x30, 0x40, 0x50):
                return ({0x20: 'stop', 0x30: 'run', 0x40: 'step', 0x50: 'rst'}[hi], m)
            if 0x60 <= b < 0x64:
                self.need = 2
            elif b in (0x70, 0x71):
                self.need = 3
            elif b == 0x72:
                self.need = 3
            elif b == 0x73:
                self.need = 1
            elif b == 0x74:
                return ('sync',)
            else:
                return ('err',)
            self.op, self.args, self.state = b, [], 'args'
            return None
        if self.state == 'words':
            if self.wr_lo is None:
                self.wr_lo = b
                return None
            word, self.wr_lo = b << 8 | self.wr_lo, None
            a = self.wr_addr
            self.wr_addr = (a + 1) & 511
            self.wr_left -= 1
            if self.wr_left == 0:
                self.state = 'data'
            return ('word', a, word)
        self.args.append(b)
        if len(self.args) < self.need:
            return None
        self.state = 'data'
        a = self.args
        if self.op < 0x64:
            return ('exec', self.op & 3, a[0] | a[1] << 8)
        if self.op == 0x70:
            self.wr_addr, self.wr_left, self.wr_lo = (a[0] | a[1] << 8) & 511, a[2] + 1, None
            self.state = 'words'
            return None
        if self.op == 0x71:
            return ('rdmem', (a[0] | a[1] << 8) & 511, a[2] + 1)
        if self.op == 0x72:
            return ('wrreg', a[0], a[1] | a[2] << 8)
        return ('rdreg', a[0])

    # transmitter: picks the next byte or None
    def choose(self, chip):
        if self.second is not None:
            b, self.second = self.second, None
            return b
        if self.reply:
            return self.reply.pop(0)
        if self.rd_left or self.rd_wait:
            return None
        for i, code in enumerate(range(0x80, 0x8D)):      # Q3: lowest code first
            if self.notes[i]:
                self.notes[i] = 0
                self.second = code
                return self.ESC
        waiting = [e for e in range(4) if not chip.eng[e].txf.empty()]
        if not waiting:
            return None
        order = [(e if self.cur is None else (self.cur + 1 + e) & 3) for e in range(4)]
        stay = self.cur in waiting and (self.served < 4 or waiting == [self.cur])
        if not stay:
            self.cur = next(e for e in order if e in waiting)
            self.served = 0
            self.second = self.cur
            return self.ESC
        f = chip.eng[self.cur].txf                              # Q4: popped with its first byte
        v = f.q[0]
        f.rd = True
        self.served = min(self.served + 1, 4)
        if v >> 8:
            self.second = 0x40 | v & 63
            return self.ESC
        if v == self.ESC:
            self.second = self.ESC
        return v

    def transmit(self, chip):
        if self.tx_rem > 1:
            self.tx_rem -= 1
            i = (10 * self.tx_B - self.tx_rem) // self.tx_B
            self.h_tx = self.tx_bits[i]
            return
        self.tx_rem = 0
        b = self.choose(chip)
        self.h_tx = 1
        if b is not None:
            self.tx_B = self.bit_clk()
            self.tx_rem = 10 * self.tx_B
            self.tx_bits = [0] + [b >> i & 1 for i in range(8)] + [1]
            self.h_tx = 0


class Cleo:
    """One step() is one clock. The returned pads are the levels during that clock."""

    def __init__(self, divergences=()):
        """divergences: documented differences of the chip to follow instead of the documents."""
        self.div = set(divergences)
        self.mem = [0] * 512
        self.eng = [Engine() for _ in range(4)]
        self.link = Link()
        self.slot, self.slotmap = 0, 0xE4
        self.rdata = 0
        self.sig = 0
        self.lfsr = self.poly = self.lf_right = 0
        self.filt = 0
        self.ff1 = self.ff2 = 0                 # Q2: the synchronizer starts at 0
        self.h1 = self.h2 = self.held = 0
        self.pad = [0] * 16
        self.uo, self.uio_out, self.uio_oe = 0x10, 0, 0

    def step(self, ui, uio):
        pads = (self.uo, self.uio_out, self.uio_oe)
        lk = self.link
        # the pad registers load what the pin state, PAD and link registers hold now (D081, D078)
        next_pads = self.pad_function([(e.val[:], e.oe[:]) for e in self.eng], lk.h_tx, lk.h_rdy)
        # input path (ARCH 2.1)
        raw = self.ff2
        same = ~(raw ^ self.h1) & ~(raw ^ self.h2) & M16
        filtered = raw & same | self.held & ~same & M16
        lvl = filtered & self.filt | raw & ~self.filt & M16
        self.h2, self.h1, self.held = self.h1, raw, filtered

        # The link. A stop sample in this clock: registers, FIFOs and replies hold the result in
        # the next clock; engine commands are pulses in the next clock (HOSTIF 3).
        pulses = [HostPulses() for _ in range(4)]
        sig_wr = None
        flags = [e.ovr for e in self.eng] + [e.halted for e in self.eng] + [e.trap for e in self.eng]
        err = 0
        new_reply = None
        later = []
        for e, name, v in lk.act:
            setattr(pulses[e], name, v)
        lk.act = []
        ev = lk.receive(raw >> 3 & 1)
        act = lk.parse(ev) if ev else None
        if act and act[0] in ('stop', 'run', 'step', 'rst', 'exec'):
            err = self.command(act)
        elif act:
            err, new_reply, sig_wr = self.operate(act, pulses, raw if 'pins_raw' in self.div else lvl, later)

        # H_RDY: 1 = not ready (HOSTIF 1); a register, from the parser state after this clock
        rdy = int(lk.state in ('data', 'esc') and lk.sel is not None and self.eng[lk.sel].rxf.free() < 2)

        # engines
        owner = self.slotmap >> (2 * self.slot) & 3
        outs = []
        for i, e in enumerate(self.eng):
            outs.append(e.clock(lvl, self.sig, self.lfsr, self.rdata, owner == i, pulses[i]))

        # memory: the slot's owner, else the host leg
        rd_req = lk.rd_left and not lk.rd_wait and not lk.reply
        access = None
        if outs[owner]['req']:
            access = outs[owner]['mem']
        elif lk.wr_pend:
            access = (1, lk.wr_pend[0], lk.wr_pend[1])
            lk.wr_pend = None
        elif rd_req:
            access = (0, lk.rd_addr, 0)
        got = lk.rd_wait
        if got:
            lk.reply += [self.rdata & 255, self.rdata >> 8]
        lk.rd_wait = False
        if access and not access[0] and not outs[owner]['req']:
            lk.rd_wait = True
            lk.rd_addr = (lk.rd_addr + 1) & 511
            lk.rd_left -= 1
        if access:
            if access[0]:
                self.mem[access[1]] = access[2]
            else:
                self.rdata = self.mem[access[1]]

        # shared flags and LFSR
        s = c = 0
        for o in outs:
            s |= o['sset']
            c |= o['sclr']
        self.sig = (self.sig | s) & ~c & 255
        if sig_wr is not None:
            self.sig = sig_wr
        self.lfsr_edge(outs)

        # link transmit side: a new reply or notice can start in this clock
        for i in range(12):
            if flags[i] and not lk.lvl_prev[i]:
                lk.notes[i] = 1
        lk.lvl_prev = flags
        if err:
            lk.notes[12] = 1
        if new_reply is not None:
            lk.reply, lk.rd_left, lk.rd_addr, lk.rd_wait = new_reply
        lk.transmit(self)
        for kind, v in later:
            if kind == 'word':
                lk.wr_pend = v
            elif kind == 'slotmap':
                self.slotmap = v
            elif kind == 'filt':
                self.filt = v
            elif kind == 'link':
                lk.rate = v
            else:
                self.pad[kind] = v
        for e in self.eng:
            e.rxf.edge()
            e.txf.edge()

        lk.h_rdy = rdy
        self.uo, self.uio_out, self.uio_oe = next_pads
        self.ff2, self.ff1 = self.ff1, ui | uio << 8
        self.slot = (self.slot + 1) & 3
        return pads

    def pad_function(self, pins, h_tx, h_rdy):
        """ARCH 2.1, output function."""
        uo = out = oe = 0
        for j, cfg in enumerate(self.pad):
            val, drive = pins[cfg >> 2 & 3]
            v = val[cfg & 3] ^ (cfg >> 4 & 1)
            o = drive[cfg & 3]
            en, od = cfg >> 6 & 1, cfg >> 5 & 1
            if j < 8:
                uo |= (v & en) << j
            elif en:
                out |= (0 if od else v) << (j - 8)
                oe |= (o & (v ^ 1) if od else o) << (j - 8)
        return uo & 0xCF | h_tx << 4 | h_rdy << 5, out, oe

    def lfsr_edge(self, outs):
        for o in outs:
            if o['lf_wr']:
                idx, v = o['lf_wr']
                if idx == 16:
                    self.lfsr = self.lfsr & 0xFFFF0000 | v
                elif idx == 17:
                    self.lfsr = self.lfsr & M16 | v << 16
                elif idx == 18:
                    self.poly = self.poly & 0xFFFF0000 | v
                elif idx == 19:
                    self.poly = self.poly & M16 | v << 16
                else:
                    self.lf_right = v & 1
                return
        for o in outs:
            if o['lf_bit'] is not None:
                if self.lf_right:
                    fb = o['lf_bit'] ^ (self.lfsr & 1)
                    self.lfsr = self.lfsr >> 1 ^ (self.poly if fb else 0)
                else:
                    fb = o['lf_bit'] ^ (self.lfsr >> 31)
                    self.lfsr = (self.lfsr << 1 & 0xFFFFFFFF) ^ (self.poly if fb else 0)
                return

    def command(self, act):
        """Engine commands: pulses of the next clock. Returns 1 if refused (HOSTIF 9)."""
        op, refused = act[0], 0
        if op == 'exec':
            e = self.eng[act[1]]
            if e.run or e.xm:                                   # Q12: decided at the stop sample
                return 1
            self.link.act.append((act[1], 'exec_word', act[2]))
            return 0
        for e in range(4):
            if act[1] >> e & 1:
                if op in ('run', 'step') and self.eng[e].xm:
                    refused = 1
                else:
                    self.link.act.append((e, op, True))
        return refused

    def operate(self, act, pulses, lvl, later):
        """hostif.md 3, 5 and 9. Returns (link error, new reply, signal flag write)."""
        lk, op = self.link, act[0]
        eng = self.eng
        if op == 'err':
            return 1, None, None
        if op == 'byte':
            f = eng[act[1]].rxf
            if f.full():
                pulses[act[1]].rx_ovf = True
            f.wr = act[2]
        elif op == 'word':
            lost = lk.wr_pend is not None
            later.append(('word', act[1:]))
            return int(lost), None, None
        elif op == 'sync':
            return 0, ([lk.ESC, 0xC4, 0x10, 0x4A], 0, 0, False), None
        elif op == 'rdmem':
            return 0, ([lk.ESC, 0xC1], act[2], act[1], False), None
        elif op == 'rdreg':
            r = act[1]
            v = 0
            if r == 0:
                v = 0x4A10
            elif r == 1:
                v = lk.rate
            elif r == 2:
                v = self.slotmap
            elif r == 3:
                v = self.sig
            elif r == 5:
                v = lvl
            elif 8 <= r < 12:
                v = eng[r - 8].status()
            return 0, ([lk.ESC, 0xC3, v & 255, v >> 8], 0, 0, False), None
        elif op == 'wrreg':
            r, v = act[1], act[2]
            if r == 1:
                later.append(('link', v & 3))
            elif r == 2:
                if any(e.run or e.xm for e in eng):
                    return 1, None, None
                later.append(('slotmap', v & 255))
            elif r == 3:
                return 0, None, v & 255
            elif r == 4:
                later.append(('filt', v))
            elif r == 6:
                for e in range(4):
                    lk.act += [(e, 'clr_ovr', bool(v >> e & 1)), (e, 'clr_ht', bool(v >> (4 + e) & 1))]
            elif 0x10 <= r < 0x20 and r not in (0x14, 0x15):
                later.append((r - 0x10, v & 127))
        return 0, None, None
