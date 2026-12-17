# lpc (pool row 13): an LPC peripheral written from the Intel LPC Interface Specification rev. 1.1 (lpc_design.md), not
# from the program: it samples LFRAME# and LAD on the rising LCLK edge and drives LAD shortly behind it.
PULL = 15


class Peripheral:
    # I/O registers at base .. base + size - 1; syncs(kind, addr) -> SYNC nibbles of the cycle, the last one 0 or 10
    def __init__(self, base=0x0378, size=8, syncs=lambda kind, addr: [0], tval=0.6):
        self.base, self.size, self.syncs, self.tval = base, size, syncs, tval
        self.regs = {}
        self.ck = self.frame = None
        self.state, self.out, self.t_rise = "idle", None, 0.0
        self.next, self.low = [], 0
        self.cycles, self.viol, self.periods, self.aborts = [], [], [], 0
        self.last = (None, None)
        self.lad_t = self.frame_t = 0

    def lad(self, oe, val, t):
        # resolved LAD with pull-ups; both ends on one line at the same time is a violation
        d = self.drive if hasattr(self, "drive") else None
        v = 0
        for k in range(4):
            if oe >> k & 1:
                v |= (val >> k & 1) << k
                if d is not None:
                    self.viol.append((t, "LAD%d driven by both ends" % k))
            elif d is not None:
                v |= (d >> k & 1) << k
            else:
                v |= 1 << k
        return v

    def step(self, t, ck, frame, oe, val):
        # pads of the chip at time t (one call per clk) -> LAD level on the bus
        if self.ck is not None and ck and not self.ck:
            if self.t_rise:
                self.periods.append(t - self.t_rise)
            self.t_rise = t
            if min(t - self.lad_t, t - self.frame_t) < 2:
                self.viol.append((t, "LAD or LFRAME# changed within 2 clk before LCLK"))
            self.out = self.edge(t, self.level, self.frame, oe)       # the levels before the edge
        self.ck = ck
        if t >= self.t_rise + self.tval:
            self.drive = self.out
        v = self.lad(oe, val, t)
        if v != getattr(self, "level", PULL):
            self.lad_t = t
        if frame != self.frame:
            self.frame_t = t
        self.level, self.frame = v, frame
        return v

    def edge(self, t, lad, frame, oe):
        # one clock: returns the nibble to drive until the next rising edge, None = released
        if not frame:
            self.low += 1
            if self.low == 4:
                self.aborts += 1
                if lad != 15 or oe != 15:
                    self.viol.append((t, "abort, 4th clock: LAD not driven to 1111"))
            self.state = "start" if lad == 0 else "idle"
            self.next = []
            return None
        self.low = 0
        if self.state == "start":
            self.kind = {0b0000: "r", 0b0010: "w"}.get(lad)
            if self.kind is None:
                self.viol.append((t, "cycle type %d" % lad))
            self.state, self.n, self.addr = "addr", 0, 0
        elif self.state == "addr":
            self.addr, self.n = self.addr << 4 | lad, self.n + 1
            if self.n == 4:
                self.state, self.n, self.data = ("tar" if self.kind == "r" else "data"), 0, 0
        elif self.state == "data":
            self.data |= lad << 4 * self.n
            self.n += 1
            if self.n == 2:
                self.state, self.n = "tar", 0
        elif self.state == "tar":
            self.n += 1
            if self.n == 1 and (lad != 15 or oe != 15):
                self.viol.append((t, "turn-around clock 1: LAD not driven to 1111"))
            if self.n == 2:
                if oe:
                    self.viol.append((t, "turn-around clock 2: host still drives"))
                if not self.base <= self.addr < self.base + self.size:
                    self.cycles.append((self.kind, self.addr, self.data if self.kind == "w" else None, "ignored"))
                    self.state = "idle"
                    return None
                s = list(self.syncs(self.kind, self.addr))
                d = self.regs.get(self.addr, 0xFF)
                self.next = s + ([d & 15, d >> 4] if self.kind == "r" else []) + [15]
                self.state, self.done = "drive", False
        if self.state == "drive":
            if self.next:
                return self.next.pop(0)
            if self.kind == "w":
                self.regs[self.addr] = self.data
            self.cycles.append((self.kind, self.addr, self.data if self.kind == "w" else self.regs.get(self.addr, 0xFF), "done"))
            self.state = "idle"
        return None
