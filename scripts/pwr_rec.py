# pytest plugin (docs/spec/power_matrix_design.md): the chip that boots a wanted image is loaded and fed over the host link
# (4 clocks per bit) while the test runs; every clock's pads go to a file for the gate-level replay.
# PWR_JOBS = json {"images": [sha1 of every scenario image], "nodes": {pytest node: [chip numbers]}}, PWR_OUT = folder
# PWR_DIRECT = 1: the test runs unchanged (host bytes by backdoor), only the activity in the window is kept
import hashlib, json, os, pickle, re, sys
import pytest

sys.path[:0] = [os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), d) for d in ("sw", "scripts")]
import jspe_iss                                       # noqa: E402
from jspe_iss import ESC, HostLink, play_bin          # noqa: E402

JOBS = json.load(open(os.environ["PWR_JOBS"])) if "PWR_JOBS" in os.environ else {"images": [], "nodes": {}}
OUT, B, DIRECT = os.environ.get("PWR_OUT"), 4, bool(os.environ.get("PWR_DIRECT"))
WIN, FULL = 10000, 150000                             # window; longest run after RUN that is played to its end
node, recs, seen = [None], [], [0]
_boot, _step = jspe_iss.Chip.boot, jspe_iss.Chip.step


class Enough(Exception):
    pass


class Wire:
    # the host's end: chip.host_in -> H_RX bytes, H_TX bytes -> chip.host_out
    def __init__(self, c):
        self.c, self.hl, self.sel, self.cur, self.k = c, HostLink(16), None, 0, 0
        self.pads, self.cmds, self.reads, self.first, self.key, self.bytes = [], [], [], None, None, []
        self.t0 = c.cycle                             # RUN, or the end of the boot when the test starts the engines

    def feed(self):
        c, hl = self.c, self.hl
        if hl.idle() and any(c.host_in):
            e = self.sel if self.sel is not None and c.host_in[self.sel] and not c.link.h_rdy else None
            if e is None:
                more = [k for k in range(4) if c.host_in[k] and k != self.sel]
                if not more:
                    return
                e = self.sel = more[0]
                hl.send(bytes([ESC, e]))
                return
            v = c.host_in[e].pop(0)
            hl.send(bytes([ESC, ESC]) if v == ESC else bytes([v]), is_data=True)

    def reg(self, r, v):
        self.hl.send(bytes([ESC, 0x72, r, v & 255, v >> 8]))

    def backdoor(self):
        # what the test changed without the link since the last clock goes over the link, before later host bytes
        c, sh = self.c, self.shadow
        if c.mem != sh[0]:
            ad = [a for a in range(512) if c.mem[a] != sh[0][a]]
            while ad:
                n = 1
                while n < len(ad) and n < 256 and ad[n] == ad[0] + n:
                    n += 1
                self.hl.send(bytes([ESC, 0x70, ad[0] & 255, ad[0] >> 8, n - 1]) +
                             b"".join(bytes([c.mem[a] & 255, c.mem[a] >> 8]) for a in ad[:n]))
                ad = ad[n:]
            c.mem[:] = sh[0]
        if c.sig != sh[1]:
            self.reg(3, c.sig)
            c.sig = sh[1]
        for g, v in c.erx.we.items():
            self.reg(g, v)
        c.erx.we = {}
        for e, d in c.pulses.items():
            for k, v in d.items():
                self.hl.send(bytes([ESC, 0x60 | e, v & 255, v >> 8]) if k == "exec" else
                             bytes([ESC, {"run": 0x30, "stop": 0x20, "step": 0x40, "rst": 0x50}[k] | 1 << e]))
        c.pulses = {}

    def arm(self, addr, n, eng=0, sidx=None):
        self.backdoor()                               # the words to send first
        self.reg(0x0D, addr & 511)
        self.reg(0x0E, n & 2047)
        self.reg(0x0C, 1 | (eng & 3) << 1 | (sidx is not None) << 3 | ((sidx or 0) & 7) << 4)

    def parse(self):
        g = self.hl.got
        while self.k < len(g):
            if g[self.k] != ESC:
                v, n = g[self.k], 1
            elif self.k + 1 == len(g):
                return
            else:
                op, n = g[self.k + 1], 2
                v = ESC if op == ESC else op & 63 | 0x100 if 0x40 <= op < 0x80 else None
                if op < 4:
                    self.cur = op
                elif op == 0xC4:
                    if self.k + 4 > len(g):
                        return
                    n = 4
            self.k += n
            if v is not None:
                self.c.host_out[self.cur].append((self.c.cycle, v))

    def clock(self, ui, uio, neg=None):
        c = self.c
        n = sum(map(len, c.host_in)), sum(map(len, c.host_out))
        if not DIRECT:
            ui = ui & 0xF7 | self.hl.level(c) << 3
        t, own = c.cycle, (c.slotmap >> 2 * c.slot) & 3
        _step(c, ui, uio, neg)
        if c.eng[own].req is not None:
            self.reads.append(t)
        if DIRECT:
            m = n[0] - sum(map(len, c.host_in)) + sum(map(len, c.host_out)) - n[1]
            if m:
                self.bytes.append((t, m))
        else:
            self.shadow = c.mem[:], c.sig
            self.hl.sample(c)
            self.parse()
        v = (ui & 255, uio & 255, c.uo, c.uio_out, c.uio_oe)
        if not self.pads or self.pads[-1][1:] != v:
            self.pads.append((t,) + v)


def boot(self, img, phase=None, run=True, engines=None):
    if hashlib.sha1(img.bin_bytes()).hexdigest() not in JOBS["images"] or getattr(self, "seen", False):
        return _boot(self, img, phase, run, engines)
    self.seen, k = True, seen[0]
    seen[0] += 1
    if k not in JOBS["nodes"].get(node[0], []):
        return _boot(self, img, phase, run, engines)
    if DIRECT:
        for g in self.eng:
            g.trace = True
        _boot(self, img, phase, run, engines)
        self.wire = Wire(self)
        recs.append(dict(node=node[0], k=k, chip=self, t_run=self.wire.t0))
        return
    assert engines is None, "not a plain boot"
    if self.cycle:                                    # the netlist starts at reset
        self.reset()
    self.direct = False
    for g in self.eng:
        g.trace = True
    self.ff1 = self.ff2 = 0xFF08
    self.fhist = [0xFF08, 0xFF08]
    w = self.wire = Wire(self)

    def send(data, reply=0):
        n = len(w.hl.got) + reply
        w.hl.send(data)
        while not w.hl.idle() or len(w.hl.got) < n:
            w.clock(8, 0xFF)
    send(bytes([ESC, 0x74]), 4)
    send(bytes([ESC, 0x72, 0x01, 2, 0]))
    for _ in range(20):
        w.clock(8, 0xFF)
    w.hl.B = B
    send(bytes([ESC, 0x74]), 4)
    w.k = len(w.hl.got)
    for r in play_bin(img.bin_bytes()):
        if not run and r[1] & 0xF0 == 0x30:           # the test starts the engines itself
            continue
        w.cmds.append((self.cycle, r[1]))
        send(r)
    self.feed.arm = w.arm
    self.t_run = w.t0 = self.cycle
    self.pad_trace[:] = self.pad_trace[-1:]           # tests read the pads from RUN on
    recs.append(dict(node=node[0], k=k, chip=self, t_run=self.cycle))


def step(self, ui_in=0, uio_in=0, uio_neg=None):
    w = getattr(self, "wire", None)
    if w is None:
        return _step(self, ui_in, uio_in, uio_neg)
    if not DIRECT:
        w.backdoor()
        w.feed()
    w.clock(ui_in, uio_in, uio_neg)
    if w.first is None:                               # first change of a protocol pad, 4 clocks after RUN or later
        key = (ui_in & 0xF7, uio_in, self.uo & 0xCF, self.uio_out, self.uio_oe)
        if self.cycle > w.t0 + 4 and key != w.key:
            w.first = self.cycle - 1
        w.key = key
    elif self.cycle > max(w.first + WIN, w.t0 + FULL):
        raise Enough


jspe_iss.Chip.boot, jspe_iss.Chip.step = boot, step


@pytest.hookimpl(hookwrapper=True)
def pytest_runtest_call(item):
    node[0] = item.nodeid
    recs.clear()
    seen[0] = 0
    res = yield
    err = res.excinfo[0].__name__ if res.excinfo else ""
    for r in recs:
        c = r.pop("chip")
        w = c.wire
        r.update(pads=w.pads, cmds=w.cmds, reads=w.reads, end=c.cycle, err=err, ok=err in ("", "Enough"))
        a = w.first if w.first is not None else r["t_run"]
        if a + WIN > c.cycle:
            a = max(r["t_run"], c.cycle - WIN)
        r["win"] = (a, min(a + WIN, c.cycle))
        r["fires"] = [[f[0] for f in g.fires if a <= f[0] < a + WIN] for g in c.eng]
        r["bytes"] = sum(m for t, m in w.bytes if a <= t < a + WIN)
        r["run"] = sum(g.run for g in c.eng)
        name = re.sub(r"[^A-Za-z0-9_.-]+", "_", item.nodeid.split("/")[-1])
        with open(os.path.join(OUT, "%s__%d.pkl" % (name, r["k"])), "wb") as f:
            pickle.dump(r, f)
