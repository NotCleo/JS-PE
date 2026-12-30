# host/jspe.py Parser.feed() and the Link on top of it with random and damaged chip -> host bytes (D638): noise, lost and
# doubled bytes. The link has no checksum, so a reply that was hit itself can be wrong; no other reply may be.
import os
import random
import sys
import pytest
from harness import ROOT

sys.path.insert(0, os.path.join(ROOT, "host"))
import jspe                                                           # noqa: E402

ESC = 0x1B
REPLY = (0xC1, 0xC3, 0xC4)


class Tap(jspe.Parser):
    # every reply in order, not only the last one
    def feed(self, data):
        for x in data:
            n = self.replies
            jspe.Parser.feed(self, bytes([x]))
            assert self.replies - n in (0, 1)
            if self.replies > n:
                self.all = getattr(self, "all", []) + [self.reply]


def session(r, n):
    # -> [(kind, bytes on the line, what the parser must make of them)]
    out, cur = [], None
    for _ in range(n):
        k = r.choice("ddddsenrrm") if cur is not None else "s"
        if k == "s":
            cur = r.randrange(4)
            out.append((k, bytes([ESC, cur]), cur))
        elif k == "d":
            d = bytes(r.choice((ESC, r.getrandbits(8), 0xC3)) for _ in range(r.randrange(1, 9)))
            out.append((k, d.replace(b"\x1b", b"\x1b\x1b"), d))
        elif k == "e":
            c = r.getrandbits(6)
            out.append((k, bytes([ESC, 0x40 | c]), c))
        elif k == "n":
            c = r.randrange(0x80, 0x8D)
            out.append((k, bytes([ESC, c]), c))
        else:
            c = 0xC1 if k == "m" else r.choice(REPLY[1:])
            p = r.randbytes(2 * r.randrange(1, 40) if k == "m" else 2)
            out.append((k, bytes([ESC, c]) + p, (c, p)))
    return out


@pytest.mark.parametrize("seed", range(4))
def test_whatever_the_cuts_every_item_arrives_once(seed):
    r = random.Random(seed)
    for _ in range(60):
        items, p = session(r, 60), jspe.Parser()
        rx, ev, notes, cur, got = {}, [], [], None, []
        for k, raw, v in items:
            if k == "m":                                              # its length is known to the host beforehand
                p.rd_len = len(v[1])
            while raw:                                                # pieces of any size, also inside an escape
                n = r.randrange(1, len(raw) + 1)
                a = p.replies
                p.feed(raw[:n])
                raw = raw[n:]
                if p.replies > a:
                    got.append(p.reply)
            if k == "s":
                cur = v
            elif k == "d":
                rx[cur] = rx.get(cur, b"") + v
            elif k == "e":
                ev.append((cur, v, len(rx.get(cur, b""))))
            elif k == "n":
                notes.append(v)
        assert {e: bytes(d) for e, d in p.rx.items() if d} == rx and p.events == ev and p.notes == notes
        assert got == [v for k, _, v in items if k in "rm"] and p.replies == len(got) and not p.buf and not p.dropped


@pytest.mark.parametrize("seed", range(4))
def test_damaged_data_between_replies_costs_no_reply(seed):
    # stream bytes changed, lost, doubled and added, but no ESC made or hit: every reply still arrives once, unchanged
    r = random.Random(100 + seed)
    plain = [v for v in range(256) if v != ESC]
    for _ in range(150):
        p, want = Tap(), []
        for k, raw, v in session(r, 60):
            if k == "m":
                p.rd_len = len(v[1])
            if k == "d" and ESC not in raw:
                how, i = r.randrange(5), r.randrange(len(raw))
                raw = (raw, raw[:i] + raw[i + 1:], raw[:i + 1] + raw[i:], raw[:i] + bytes([r.choice(plain)]) + raw[i + 1:],
                       raw + bytes(r.choice(plain) for _ in range(5)))[how]
            p.feed(raw)
            want += [v] if k in "rm" else []
        assert getattr(p, "all", []) == want


class Chip:
    # answers RDREG and SYNC after a stretch of stream data; one byte per clock step; hurt: chance that a byte is damaged
    def __init__(self, r, hurt):
        self.r, self.hurt, self.t, self.line, self.hits = r, hurt, 0, [], 0
        self.sent = 0

    def value(self, reg):
        return (reg * 0x3B1D + 0x1BC3) & 0xFFFF

    def cmd(self, b):
        assert b[0] == ESC
        raw = b"".join(bytes([v, v]) if v == ESC else bytes([v]) for v in
                       (self.r.choice((ESC, 0xC3, 0xC4, 0x40, self.r.getrandbits(8))) for _ in range(self.r.randrange(6))))
        v = jspe.ID if b[1] == 0x74 else self.value(b[2])
        raw += bytes([ESC, 0xC4 if b[1] == 0x74 else 0xC3, v & 255, v >> 8])
        t = max([self.t] + [x[0] for x in self.line])
        for x in raw:
            t += 1
            if self.r.random() < self.hurt:
                self.hits += 1
                for y in self.r.choice(((), (x, x), (self.r.getrandbits(8),), (x, self.r.getrandbits(8)), (x, ESC))):
                    self.line.append((t, y))
                    t += 1
            else:
                self.line.append((t, x))

    def read(self):
        self.t += self.r.randrange(3)
        d = bytes(x for t, x in self.line if t <= self.t)
        self.line = [e for e in self.line if e[0] > self.t]
        return d

    def ticks_ms(self):
        self.t += 1
        return self.t

    @staticmethod
    def ticks_diff(a, b):
        return a - b


def talk(seed, hurt, n):
    # n register reads -> [(own reply bytes undamaged, result: "ok", "error" or "wrong")]
    r = random.Random(seed)
    c = Chip(r, hurt)
    k = jspe.Link.__new__(jspe.Link)
    jspe.Parser.__init__(k)
    k.port, k.pads, out = c, None, []
    for _ in range(n):
        h, reg = c.hits, r.randrange(0x40)
        try:
            v = k.rdreg(reg)
            res = "ok" if v == c.value(reg) else "wrong"
        except OSError:
            res = "error"
        out.append((c.hits == h, res))
        c.t += 60                                                     # the caller's own work: the line is quiet again
    return out


@pytest.mark.parametrize("seed", range(6))
def test_a_damaged_reply_never_spoils_a_later_one(seed, monkeypatch):
    clean = lost = hit = 0
    for s in range(60):
        k = random.Random((seed, s).__hash__()).choice((0.01, 0.03, 0.1))
        chip = {}
        monkeypatch.setattr(jspe, "time", type("T", (), {"ticks_ms": staticmethod(lambda: chip["c"].ticks_ms()),
                                                         "ticks_diff": staticmethod(Chip.ticks_diff)}))
        monkeypatch.setattr(Chip, "__init__", _remember(chip))
        out = talk(1000 * seed + s, k, 60)
        for (prev, _), (ok, res) in zip([(True, "ok")] + out, out):
            assert not (ok and res == "wrong"), (seed, s, out)
            assert not (ok and prev and res != "ok"), (seed, s, out)
            clean, lost, hit = clean + ok, lost + (ok and res == "error"), hit + (not ok)
    assert hit > 300 and clean > 1500 and lost < clean / 20, (clean, lost, hit)


_init = Chip.__init__


def _remember(box):
    def f(self, r, hurt):
        _init(self, r, hurt)
        box["c"] = self
    return f


def test_a_reply_cut_short_does_not_start_the_next_one(monkeypatch):
    # the case that failed before D638: one byte of a reply lost, the next answer built from both
    chip = {}
    monkeypatch.setattr(jspe, "time", type("T", (), {"ticks_ms": staticmethod(lambda: chip["c"].ticks_ms()),
                                                     "ticks_diff": staticmethod(Chip.ticks_diff)}))
    monkeypatch.setattr(Chip, "__init__", _remember(chip))
    c = Chip(random.Random(1), 0)
    c.r.randrange = lambda *a: 0 if a == (6,) else 1                  # no stream data in front
    k = jspe.Link.__new__(jspe.Link)
    jspe.Parser.__init__(k)
    k.port, k.pads = c, None
    for gone in range(4):
        cmd = c.cmd

        def cut(b):
            cmd(b)
            del c.line[gone]
        c.cmd = cut
        with pytest.raises(OSError, match="no reply"):
            k.rdreg(5)
        c.cmd = cmd
        assert k.rdreg(6) == c.value(6) and k.rdreg(7) == c.value(7)
