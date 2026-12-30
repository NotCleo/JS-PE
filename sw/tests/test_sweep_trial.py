# The arming sweep of test_sweep.py (T6, D100) for the five flexibility-trial programs: the assembler's bound is never shorter
# than the arming delay measured in the ISS, for every guarded instruction, 4 slot maps x 4 phases. The .s files are as
# they were at the end of the trial; only the bit times (-D) are short, and lpc.s gets each slot map in place of its own.
import os
import random
import re
import sys
import pytest
from harness import PROG, ROOT, boot, g_map, record, simulate
from extras_sweep import drive
from jspe_asm import Assembler, slot_gap
from test_sweep import FULL, MAPS, check, never, stimulus
sys.path.insert(0, os.path.join(ROOT, "host"))
import trial_layers as tl
from trial_em4100_model import TagSignal, frame_bits
from trial_lpc_model import Peripheral
from trial_maple_model import Bus, xor
from trial_qi_model import Signal, packet_bits
from trial_tdm_model import Master

LPC_MAP = 0x44                                       # lpc.s: E0, E1, E0, E1
CASES = [("tdm", {"ENG_TX": 0, "ENG_RX": 1}), ("tdm", {"ENG_TX": 1, "ENG_RX": 0}),
         ("lpc", {"PER": 44}), ("lpc", {"PER": 44, "ENG": 1, "ENG_CK": 0}),
         ("em4100", {"BIT": 240, "ENG_TAG": 0, "ENG_RD": 1}), ("em4100", {"BIT": 240, "ENG_TAG": 1, "ENG_RD": 0, "INV": 1}),
         ("qi", {"BIT": 240, "ENG_TX": 0, "ENG_RX": 1}), ("qi", {"BIT": 240, "ENG_TX": 1, "ENG_RX": 0}),
         ("maple", {"TMO": 2000})]


def build(name, m, defs):
    src = re.sub(r"(?m)^\.slots .*$", "", open("%s/%s.s" % (PROG, name)).read())
    src += "\n.slots %s\n" % ", ".join(str(m >> 2 * s & 3) for s in range(4))
    img = Assembler([(name + ".s", src)], {k: str(v) for k, v in defs.items()}).run()
    img.defs = defs
    return img


def tdm(c, d, r):
    fr = [[r.getrandbits(16) for _ in range(8)] for _ in range(3)]
    data = tl.tdm_bytes(fr)
    m = Master(fr, r.choice((10, 24.4)), c.cycle + 100.3, drop={1: r.choice((3, 8))})

    t0 = c.cycle

    def line(t, ch):
        k, f, s = m.level(t)
        ch.tx_block[d["ENG_RX"]] = 3000 <= t - t0 < 11000                # host not reading: the bit loop ends only on a full FIFO
        return 0x88 | k << 4 | f << 5 | s << 6, 0xFF
    host = [(0, data[:5]), (3000, data[5:16]), (18000, data[16:])]       # late in a frame, then a silent frame
    drive(c, 32000, line, d["ENG_TX"], host)


def lpc(c, d, r):
    regs = [0x378 + k for k in range(5)]
    syncs = dict(zip(regs, ([0], [5, 5, 0], [6, 10], [10], [6] * 1000)))
    p = Peripheral(syncs=lambda k, a: syncs.get(a, [0]))
    p.regs = {a: r.getrandbits(8) for a in regs}
    clk = d.get("ENG_CK", 1)

    def line(t, ch):
        run = ch.eng[clk].run and slot_gap(ch.slotmap, clk) is not None
        ck = ch.uio_out >> 4 & 1 if run else int(t // 22) & 1            # its clock engine has no slot: a clock from outside
        fr = ch.uio_out >> 5 & 1
        return 0xE8, 0xC0 | fr << 5 | ck << 4 | p.step(t, ck, fr, ch.uio_oe & 15, ch.uio_out & 15)
    seq = [b for a in regs[:4] + [0x200, regs[4]] for b in (tl.lpc_read(a) if a != 0x200 else tl.lpc_write(a, 0x5A))]
    drive(c, 26000, line, d.get("ENG", 0), [(0, tl.lpc_write(regs[0], r.getrandbits(8)) + seq)], [(1500, 4000)])


def em4100(c, d, r):
    ids, inv, bit = [r.getrandbits(40) for _ in range(2)], d.get("INV", 0), 240
    f = [frame_bits(x) for x in ids]
    bad = list(f[1])
    bad[r.randrange(10, 60)] ^= 1
    a = TagSignal([1, 0] + f[0] + bad + f[1] + f[0][:30], bit, c.cycle + 100.4, r, jitter=5)
    drive(c, int(a.end - c.cycle) + 1500, lambda t, ch: (0x08 | (a.level(t) ^ inv) << 5, 0xFF), d["ENG_TAG"],
          [(0, tl.em_frame(ids[0])), (20000, tl.em_frame(ids[1]))])


def qi(c, d, r):
    sent = [tl.qi_signal_strength(r.getrandbits(8)), tl.qi_configuration(0, 10, count=1)]
    s, t = Signal(r.getrandbits(1)), c.cycle + 200.4
    for k in range(5):
        p = sent[k & 1][1:-1]
        bits = packet_bits(p, 12)
        if k == 1:
            bits[12 + 11 + 9] ^= 1                                       # parity
        elif k == 2:
            bits[12 + 10] ^= 1                                           # stop bit
        elif k == 3:
            bits = packet_bits(p, 12)[:12 + 11 + 5]                      # cut in a byte
        elif k == 4:
            q = packet_bits([p[0], p[1] ^ 1] + p[2:], 12)
            bits[12 + 11:12 + 22] = q[12 + 11:12 + 22]                   # another byte with its own parity: checksum
        s.add(bits, 240, t, r, jitter=4, close=k != 3)
        t = s.end + 14 * 240
    drive(c, int(s.end - c.cycle) + 1500, lambda t, ch: (0x08 | s.level(t) << 5, 0xFF), d["ENG_TX"], [(0, sent[0] + sent[1])])


def maple(c, d, r):
    req = tl.maple_request(tl.MAPLE_DEVICE_INFO)
    good = [1, 0x20, 0x00, 0x05] + [r.getrandbits(8) for _ in range(4)]
    replies = [(good + [xor(good)], {}), (good + [xor(good) ^ 1], {}), (good[:3], {}), (good + [xor(good)], {"pulses": 6}),
               (good + [xor(good)], {"end": 3}), (None, {})]
    bus = Bus(None, delay=600, bit=r.choice((25.0, 50.0)))

    def line(t, ch):
        a, b = bus.step(t, (ch.uio_oe >> 6 & 1, ch.uio_oe >> 7 & 1), (ch.uio_out >> 6 & 1, ch.uio_out >> 7 & 1))
        return 0xE8, 0x3F | a << 6 | b << 7
    for data, kw in replies:
        bus.reply, bus.kw = (lambda f, x=data: x) if data else None, kw
        drive(c, 9500, line, 0, [(0, req[:2]), (700, req[2:])])


TRAFFIC = {"tdm": tdm, "lpc": lpc, "em4100": em4100, "qi": qi, "maple": maple}
IDS = ["-".join([n] + ["%s%s" % kv for kv in d.items()]) for n, d in CASES]


def sweep(name, defs, maps, cover, phases=range(4)):
    total, bad, seen, gs = 0, [], set(), set()
    for m in maps:
        img = build(name, m, defs)
        live = [e for e in img.engines if slot_gap(m, e) is not None]
        gs |= {v[0] for a, v in g_map(img).items() if img.owner[a] in live and not never(img, v[0])}
        for ph in phases:
            for seed in range(2 if FULL else 1):
                r = random.Random(1000 * m + 10 * ph + seed)
                c, x = boot(img, ph), boot(img, ph)
                simulate(c, 2800, stimulus(1000 * m + 10 * ph + seed, live))
                TRAFFIC[name](x, defs, r)
                n, b, s = check(img, [c, x], live)
                total, bad, seen = total + n, bad + b, seen | s
    record("T6 %s %s: bound >= measured on every step, maps %s x %d phases" % (name, defs, "/".join("%02X" % m for m in maps), len(phases)),
           not bad, "%d steps, %d of %d G seen, %d over the bound %s" % (total, len(seen & gs), len(gs), len(bad), bad[:2]))
    assert not bad, bad[:4]
    assert seen >= gs or not cover, ("G never reached", sorted(gs - seen))
    return total, len(gs)


@pytest.mark.parametrize("name,defs", CASES, ids=IDS)
def test_t6_trial_own_map(name, defs):
    sweep(name, defs, (LPC_MAP if name == "lpc" and "ENG" not in defs else 0x11 if name == "lpc" else 0xE4,), False, (0,))


@pytest.mark.slow
@pytest.mark.parametrize("name,defs", CASES, ids=IDS)
def test_t6_trial_every_step(name, defs):
    n, g = sweep(name, defs, MAPS + ((LPC_MAP,) if name == "lpc" and LPC_MAP not in MAPS else ()), True)
    print("%s: %d steps, %d guarded instructions" % (name, n, g))
