# SPI options (docs/spec/programs/spi_options_design.md, PROTOCOL_MATRIX 10 family 8) against the reference models
# in spi_models.py: several configurations and slot phases per program, error and negative cases, rates by data.
import os
import random
import sys

import pytest
from harness import ROOT, prog, boot, simulate, changes
from models import SpiController, spi_ctrl_check, pad_levels, level_at
from spi_models import (Board, SpiDev, ChainDev, ThreeWireDev, DualDev, Master, Masters, MasterDev, bits_of,
                        words_of, released_while, SsiSlave, SsiMaster, Eeprom93, NsDev, MwMaster, FlashRef)

sys.path.insert(0, os.path.join(ROOT, "host"))


def pads(c, bit, pull=0xFF):
    return changes(c, lambda uo, o, oe: pad_levels(o, oe, pull) >> bit & 1, pull >> bit & 1)


def wbytes(words, wl):
    return [b for w in words for b in ((w & 0xFF, w >> 8) if wl > 8 else (w,))]


def wjoin(bs, wl):
    return [bs[k] | bs[k + 1] << 8 for k in range(0, len(bs) - 1, 2)] if wl > 8 else list(bs)


# ---------------------------------------------------------------- 8.4 multi-CS, 8.7 active-high CS (controller)
CS_PINS = {1: (0,), 2: (0, 4), 4: (0, 4, 5, 6)}


def ncs_run(ncs, mode, xfers, slot=0, cshi=0, wl=8, bit=8, smp=6, csdly=16, seed=1):
    # xfers: (cs number, word count); one device per CS line
    r = random.Random(seed)
    pins = CS_PINS[ncs]
    img = prog("spi_ctrl", NCS=ncs, CPHA=mode & 1, CPOL=mode >> 1, CSHI=cshi, WL=wl, BIT=bit, SMP=smp, CSDLY=csdly)
    out = [[r.getrandbits(wl) for _ in range(n)] for _, n in xfers]
    resp = [[r.getrandbits(wl) for _ in range(sum(n for s, n in xfers if s == k))] for k in range(len(pins))]
    devs = [SpiDev(mode, resp[k], wl, cs=p, active=cshi) for k, p in enumerate(pins)]
    pull = 0xFF & ~(sum(1 << p for p in pins) if cshi else 0)
    bd = Board(devs, pull)
    c = boot(img, slot)
    for (s, n), w in zip(xfers, out):
        c.host_in[0] += ([s] if ncs > 1 else []) + [n] + wbytes(w, wl)
    nb = len(wbytes([0], wl)) * sum(n for _, n in xfers)
    assert simulate(c, 400000, bd.inputs, lambda ch: len(ch.host_out[0]) >= nb), len(c.host_out[0])
    simulate(c, 4 * csdly + 200, bd.inputs)
    return c, bd, devs, out, resp, pull


def ncs_check(c, bd, devs, xfers, out, resp, pull, mode, wl=8, bit=8, smp=6, csdly=16):
    pins = CS_PINS[len(devs)]
    got, used = wjoin(c.host_bytes(0), wl), [0] * len(devs)
    k = 0
    for (s, n), w in zip(xfers, out):
        if s < len(devs):
            assert got[k:k + n] == resp[s][used[s]:used[s] + n], (s, n, got[k:k + n])
            used[s] += n
        else:
            assert got[k:k + n] == [(1 << wl) - 1] * n, "no device selected: MISO pulled high"
        k += n
    for i, d in enumerate(devs):
        mine = [w for (s, n), w in zip(xfers, out) if s == i]
        assert [d.words(j) for j in range(len(d.windows))] == mine, (i, mine)
    # one CS at a time, CS held >= CSDLY around the clocks, SCK idle outside the selected windows
    wins = sorted((w["lo"], w["hi"], w) for d in devs for w in d.windows)
    assert all(a[1] <= b[0] for a, b in zip(wins, wins[1:])), "two CS active at once"
    for lo, hi, w in wins:
        assert w["edges"][0] - lo >= csdly and hi - w["edges"][-1] >= csdly, (w["edges"][0] - lo, hi - w["edges"][-1])
        lead = w["edges"][::2]
        for j in range(0, len(lead), wl):
            assert all(y - x == bit for x, y in zip(lead[j:j + wl], lead[j + 1:j + wl])), lead[j:j + wl]
    edges = [t for t, v in pads(c, 3, pull) if t > c.t_run + 20]
    nsel = sum(2 * wl * n for s, n in xfers if s < len(devs))
    assert sum(len(w["edges"]) for _, _, w in wins) == nsel
    assert len(edges) == 2 * wl * sum(n for _, n in xfers)
    assert not bd.fights and c.eng[0].ovr == 0, bd.fights[:3]


@pytest.mark.parametrize("mode,slot,wl", [(0, 0, 8), (1, 1, 8), (2, 2, 8), (3, 3, 12)])
@pytest.mark.parametrize("ncs", [2, 4])
def test_ncs(ncs, mode, slot, wl):
    xf = [(0, 2), (ncs - 1, 3), (1, 1), (ncs - 1, 1), (0, 1)] + ([(2, 2)] if ncs == 4 else [])
    r = ncs_run(ncs, mode, xf, slot, wl=wl, seed=mode)
    c, bd, devs, out, resp, pull = r
    ncs_check(c, bd, devs, xf, out, resp, pull, mode, wl)


@pytest.mark.parametrize("ncs", [2, 4])
def test_ncs_unused_number(ncs):
    # numbers from NCS up select nothing (the clocks run with every CS inactive); the next transfer is correct
    xf = [(7, 2), (ncs - 1, 2), (ncs, 1), (255, 1), (0, 1)]
    c, bd, devs, out, resp, pull = ncs_run(ncs, 0, xf, 1)
    ncs_check(c, bd, devs, xf, out, resp, pull, 0)


@pytest.mark.parametrize("csdly,slot", [(16, 0), (16, 3), (60, 1)])
def test_ncs4_released_cs_has_csdly_to_rise(csdly, slot):
    # open-drain CS: never driven high, and CSDLY clk or more pass between releasing one and pulling the next low
    # (the pull-up rise time is not simulated: this is the time it gets)
    xf = [(0, 1), (1, 1), (2, 1), (3, 1), (3, 1), (0, 1)]
    c = ncs_run(4, 0, xf, slot, csdly=csdly)[0]
    ev = []
    for k in CS_PINS[4]:
        ch = changes(c, lambda uo, o, oe, k=k: (o >> k & 1) if oe >> k & 1 else 2, 2)
        assert all(v in (0, 2) for t, v in ch), "an open-drain CS pad drove high"
        ev += [(t, v) for t, v in ch if t > c.t_run + 20]
    ev.sort()
    gaps = [b[0] - a[0] for a, b in zip(ev, ev[1:]) if a[1] == 2 and b[1] == 0]
    assert len(gaps) == len(xf) - 1 and min(gaps) >= csdly, gaps


@pytest.mark.parametrize("ncs,mode,slot", [(1, 0, 0), (1, 3, 2), (2, 1, 1), (2, 2, 3)])
def test_ctrl_cs_active_high(ncs, mode, slot):
    xf = [(0, 3), (ncs - 1, 2), (0, 1)]
    c, bd, devs, out, resp, pull = ncs_run(ncs, mode, xf, slot, cshi=1, seed=slot)
    ncs_check(c, bd, devs, xf, out, resp, pull, mode)
    for p in CS_PINS[ncs]:
        ch = pads(c, p, pull)
        assert ch and ch[0][1] == 1 and ch[-1][1] == 0, "CS idle low, active high"


def test_ctrl_cs_polarity_negative():
    # an active-high device on the default (active-low) build sees no clocked window with its response
    img = prog("spi_ctrl")
    d = SpiDev(0, [0x5A, 0xA5], active=1)
    bd = Board([d])
    c = boot(img, 0)
    c.host_in[0] += [2, 1, 2]
    simulate(c, 900, bd.inputs)
    assert c.host_bytes(0) != [0x5A, 0xA5]


# ---------------------------------------------------------------- 8.7 active-high CS (target)
TAB = [0xA5, 0x5A, 1, 2, 3, 4, 5, 6]


def tgt_cshi(T, mode, cmds, nresp, slot, cshi, phase=0.0):
    img = prog("spi_tgt", CSHI=cshi, MODE12=int(mode in (1, 2)))
    c = boot(img, slot)
    ctrls, t = [], c.cycle + 60
    for cm in cmds:
        x = SpiController(T, mode, [cm] + [0] * nresp, phase=phase, t0=t)
        ctrls.append(x)
        t = x.cs_hi + 40 - phase
    cpol = mode >> 1

    def inputs(tt, ch):
        x = next((x for x in ctrls if tt < x.cs_hi + 20), ctrls[-1])
        miso = (ch.uio_out >> 2) & (ch.uio_oe >> 2) & 1
        return 8, x.sck(tt) << 3 | (x.cs(tt) ^ 1 if cshi else x.cs(tt)) | x.mosi(tt) << 1 | miso << 2 if tt >= \
            ctrls[0].t0 - 10 else cpol << 3 | (0 if cshi else 1) | miso << 2
    simulate(c, int(ctrls[-1].cs_hi) + 60, inputs)
    miso = changes(c, lambda uo, o, oe: (o >> 2) & (oe >> 2) & 1)
    return c, ctrls, [x.sample(miso) for x in ctrls]


@pytest.mark.parametrize("mode,T,slot", [(0, 25, 0), (3, 12.5, 1), (1, 25, 2), (2, 50, 3), (0, 11.25, 2)])
def test_tgt_cs_active_high(mode, T, slot):
    c, ctrls, got = tgt_cshi(T, mode, [0, 3, 6], 2, slot, 1, phase=slot / 4)
    for cm, g in zip([0, 3, 6], got):
        assert g == [0] + TAB[cm:cm + 2], (cm, g)
    oe = changes(c, lambda uo, o, e: e >> 2 & 1)
    on = [t for t, v in oe if v == 1]
    off = [t for t, v in oe if v == 0]
    assert len(on) == len(off) == 3
    for x, a, b in zip(ctrls, on, off):
        assert 0 < a - x.cs_lo <= 4 and 0 < b - x.cs_hi <= 9, (a - x.cs_lo, b - x.cs_hi)
    assert c.eng[0].ovr == 0


def test_tgt_cs_active_high_ignores_low():
    # the CSHI = 1 build is deselected while an active-low frame has CS low: MISO released, nothing driven
    img = prog("spi_tgt", CSHI=1)
    c = boot(img, 0)
    x = SpiController(25, 0, [1, 0], t0=c.cycle + 60)
    simulate(c, int(x.cs_hi) - 5, lambda t, ch: (8, x.sck(t) << 3 | (0 if t < x.t0 else x.cs(t)) | x.mosi(t) << 1))
    assert not any(oe >> 2 & 1 for t, uo, o, oe in c.pad_trace if x.cs_lo + 12 < t < x.cs_hi)
    assert not any(oe >> 2 & 1 for t, uo, o, oe in c.pad_trace if t < x.t0)


# ---------------------------------------------------------------- 8.5 daisy chain, controller (spi_ctrl.s unchanged)
@pytest.mark.parametrize("n,wl,mode,slot", [(2, 8, 0, 0), (4, 8, 3, 1), (3, 16, 0, 2), (5, 12, 0, 3)])
def test_chain_controller(n, wl, mode, slot):
    import spi_layers as sl
    r = random.Random(n * wl)
    status = [r.getrandbits(wl) for _ in range(n)]
    cmds = [[r.getrandbits(wl) for _ in range(n)] for _ in range(2)]     # per device, device 0 next to MOSI
    d = ChainDev(n, wl, status, mode)
    bd = Board([d])
    c = boot(prog("spi_ctrl", WL=wl, CPHA=mode & 1, CPOL=mode >> 1), slot)
    for x in cmds:
        c.host_in[0] += sl.chain_stream(x, wl)
    nb = 2 * len(sl.chain_stream(cmds[0], wl)) - 2
    simulate(c, 2 * n * (wl * 8 + 80) + 600, bd.inputs)
    got = sl.chain_replies(c.host_bytes(0), n, wl)
    assert d.latched == cmds, (d.latched, cmds)
    assert got == [status, status], got
    assert len(c.host_bytes(0)) == nb and not bd.fights and c.eng[0].ovr == 0


# ---------------------------------------------------------------- 8.5 daisy chain, device (spi_chain.s)
def chain_dev_run(T, mode, frames, slot=0, wl=8, cshi=0, status=0x5A, phase=0.0, gap=80, cut=None, setup=25,
                  hold=None):
    # frames: lists of words sent by the master; status may be replaced between frames: (words, status or None)
    img = prog("spi_chain", WL=wl, MODE12=int(mode in (1, 2)), CSHI=cshi)
    c = boot(img, slot)
    c.host_in[0] += wbytes([status], wl)
    ms = Masters(active=cshi)
    t, st = c.cycle + 120 + phase, []
    for k, (words, new) in enumerate(frames):
        f = ms.add(Master(T, mode, bits_of(words, wl), t, cs_setup=setup, cs_hold=hold,
                          cut=cut[1] if cut and cut[0] == k else None))
        if new is not None:
            status = new
            st.append((f.cs_lo - gap + 20, wbytes([new], wl)))
        t = f.cs_hi + gap
    bd = Board([MasterDev(ms)], 0xFF if not cshi else 0xFE)

    def inputs(tt, ch):
        while st and tt >= st[0][0]:
            ch.host_in[0] += st.pop(0)[1]
        return bd.inputs(tt, ch)
    simulate(c, int(ms.end + 200 - c.cycle), inputs)
    miso = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    return c, ms, bd, [f.sample(miso, 1) for f in ms.f]


def chain_expect(frames, wl, status, cut=None):
    # independent oracle: DOUT stream = status word, then DIN delayed by wl clocks; latch = last wl bits of the register
    out, host = [], []
    for k, (words, new) in enumerate(frames):
        status = status if new is None else new
        din = bits_of(words, wl)
        if cut and cut[0] == k:
            din = din[:cut[1]]
        reg = bits_of([status], wl) + din
        out.append(reg[:len(din)])
        lat = words_of(reg[-wl:], wl)[0]
        host.append((len(din) % wl != 0, lat))
    return out, host


def chain_host(items, wl):
    out, ev, i = [], False, 0
    while i < len(items):
        if items[i] & 0x100:
            assert items[i] == 0x101
            ev, i = True, i + 1
            continue
        n = 2 if wl > 8 else 1
        out.append((ev, wjoin(items[i:i + n], wl)[0]))
        ev, i = False, i + n
    return out


@pytest.mark.parametrize("mode,T,slot,wl,cshi", [(0, 25, 0, 8, 0), (3, 12, 1, 8, 0), (1, 16, 2, 16, 0),
                                                 (2, 25, 3, 5, 0), (0, 14, 2, 12, 1)])
def test_chain_device(mode, T, slot, wl, cshi):
    r = random.Random(T * wl)
    frames = [([r.getrandbits(wl) for _ in range(n)], r.getrandbits(wl) if k % 2 else None)
              for k, n in enumerate((1, 3, 4, 1, 2))]
    for ph in (0.0, 0.5):
        c, ms, bd, got = chain_dev_run(T, mode, frames, slot, wl, cshi, phase=ph, gap=120)
        out, host = chain_expect(frames, wl, 0x5A & ((1 << wl) - 1))
        assert got == out, [(k, g, o) for k, (g, o) in enumerate(zip(got, out)) if g != o][:1]
        assert chain_host([v for _, v in c.host_out[0]], wl) == host
        assert not bd.fights and c.eng[0].ovr == 0


@pytest.mark.parametrize("cut", [3, 8, 13, 17])
def test_chain_device_cs_mid_word(cut):
    # CS rises after a number of clocks that is no multiple of WL: evt 1, the last 8 bits latched, next frame good
    frames = [([0xC3, 0x99, 0x71], None), ([0x12, 0x34], None)]
    c, ms, bd, got = chain_dev_run(25, 0, frames, 1, cut=(0, cut))
    out, host = chain_expect(frames, 8, 0x5A, cut=(0, cut))
    assert got == out and chain_host([v for _, v in c.host_out[0]], 8) == host
    assert host[0][0] == (cut % 8 != 0)


def test_chain_device_cs_high_ignored():
    # SCK activity of other devices while CS is high: not shifted, DOUT released
    img = prog("spi_chain")
    c = boot(img, 0)
    c.host_in[0] += [0xA7]
    t0 = c.cycle + 100
    ms = Masters([Master(25, 0, bits_of([0x3C, 0x81], 8), t0 + 400, cs_setup=30)])

    def inputs(t, ch):
        if t < t0 + 330:
            return 8, 1 | (int(t / 7) & 1) << 3 | (int(t / 11) & 1) << 1
        f = ms.f[0]
        return 8, f.cs(t) | f.sck(t) << 3 | f.mosi(t) << 1
    simulate(c, int(ms.end + 200 - c.cycle), inputs)
    miso = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    assert words_of(ms.f[0].sample(miso, 1), 8) == [0xA7, 0x3C]
    assert chain_host([v for _, v in c.host_out[0]], 8) == [(False, 0x81)]
    assert not any(oe >> 2 & 1 for t, uo, o, oe in c.pad_trace if t < t0 + 330)


def chain_ok(T, mode=0, slot=0, wl=8):
    r = random.Random(7)
    frames = [([r.getrandbits(wl) for _ in range(3)], None) for _ in range(2)]
    for ph in (0.0, 0.25, 0.5, 0.75):
        c, ms, bd, got = chain_dev_run(T, mode, frames, slot, wl, phase=ph, gap=100, setup=30)
        out, host = chain_expect(frames, wl, 0x5A)
        if got != out or chain_host([v for _, v in c.host_out[0]], wl) != host:
            return False
    return True


def test_chain_device_rate():
    # header rate: T = 10 clk (5 MHz) correct in modes 0 and 3, every slot phase and partner phase; T = 8 fails
    for mode in (0, 3):
        for slot in range(4):
            assert chain_ok(10, mode, slot), (mode, slot)
    assert not all(chain_ok(8, 0, s) for s in range(4)), "rate claim is far from the limit"


def test_chain_device_rule():
    # the header rule's minima: CS high 40 clk, first SCK edge 20, CS hold 8
    for slot in range(4):
        for wl in (8, 16):
            r = random.Random(slot)
            frames = [([r.getrandbits(wl)], None), ([r.getrandbits(wl) for _ in range(2)], None)]
            c, ms, bd, got = chain_dev_run(12, 0, frames, slot, wl, gap=40, setup=20, hold=8, status=0x3C)
            assert (got, chain_host([v for _, v in c.host_out[0]], wl)) == \
                chain_expect(frames, wl, 0x3C), (slot, wl)


def joined_late(c, ms):
    # frames in which the device starts driving after the first sampling edge (it joined a running frame)
    oe = changes(c, lambda uo, o, e: e >> 2 & 1, 0)
    return [k for k, f in enumerate(ms.f) if any(v and f.samp[0] <= t < f.cs_hi for t, v in oe)]


def target_stalls(name, bits, nbits, seed, slot, trickle=0, **defs):
    # long frames while the host stops reading in the middle of them (and, trickle, sends its words byte by byte)
    r = random.Random(seed)
    c = boot(prog(name, **defs), slot)
    ms, t, frames = Masters(), c.cycle + 200 + r.random(), []
    for _ in range(24):
        frames.append([r.getrandbits(1) for _ in range(nbits)])
        t = ms.add(Master(24, 0, frames[-1], t, cs_setup=30)).cs_hi + 120
    bd = Board([MasterDev(ms)])
    resp = [r.getrandbits(bits) for _ in range(12)]
    nb = (bits + 7) // 8
    import spi_layers as sl
    stream = [b for v in resp for b in (sl.wtgt_response(v, bits) if name == "spi_wtgt" else sl.word_bytes([v], bits))]
    pend = list(stream) if trickle else []
    if not trickle:
        c.host_in[0] += stream[:len(stream) // len(resp)]
        resp = resp[:1]
    st = {"flip": c.cycle, "byte": c.cycle}

    def inputs(tt, ch):
        if tt >= st["flip"]:
            ch.tx_block[0] = not ch.tx_block[0]
            st["flip"] = tt + (r.uniform(2000, 6000) if ch.tx_block[0] else r.uniform(100, 900))
        if pend and tt >= st["byte"]:
            ch.host_in[0].append(pend.pop(0))
            st["byte"] = tt + r.uniform(1, trickle)
        return bd.inputs(tt, ch)
    simulate(c, int(ms.end + 200 - c.cycle), inputs)
    c.tx_block[0] = False
    simulate(c, 400, bd.inputs)
    miso = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    return c, ms, frames, resp, [f.sample(miso, 1) for f in ms.f]


@pytest.mark.parametrize("bits,trickle,slot", [(32, 0, 0), (32, 0, 3), (24, 0, 1), (32, 900, 2), (24, 1500, 0)])
def test_wide_target_never_joins_a_frame(bits, trickle, slot):
    wtgt_joins(bits, trickle, slot, bits + trickle + slot)


def wtgt_joins(bits, trickle, slot, seed):
    import spi_layers as sl
    c, ms, frames, resp, got = target_stalls("spi_wtgt", bits, bits + 40, seed, slot, trickle, BITS=bits)
    assert not joined_late(c, ms), joined_late(c, ms)
    words = sl.wtgt_parse([v for _, v in c.host_out[0]], bits)
    it = iter(words_of(f[:bits], bits)[0] for f in frames)
    assert len(words) > 1 and None not in words and all(w in it for w in words), words
    served = {tuple(bits_of([v], bits)) for v in resp + [0]}
    oe = changes(c, lambda uo, o, e: e >> 2 & 1, 0)
    for f, g in zip(ms.f, got):
        if level_at(oe, f.samp[0], 0):
            assert tuple(g[:bits]) in served, words_of(g[:bits], bits)


@pytest.mark.parametrize("wl,trickle,slot", [(8, 0, 0), (8, 0, 2), (16, 0, 1), (16, 700, 3), (8, 300, 1)])
def test_chain_device_never_joins_a_frame(wl, trickle, slot):
    chain_joins(wl, trickle, slot, wl + trickle + slot)


def chain_joins(wl, trickle, slot, seed):
    c, ms, frames, resp, got = target_stalls("spi_chain", wl, 3 * wl, seed, slot, trickle, WL=wl)
    assert not joined_late(c, ms), joined_late(c, ms)
    host = [w for p, w in chain_host([v for _, v in c.host_out[0]], wl)]
    it = iter(words_of(f[-wl:], wl)[0] for f in frames)
    assert len(host) > 1 and not any(p for p, w in chain_host([v for _, v in c.host_out[0]], wl)), host
    assert all(w in it for w in host), host
    oe = changes(c, lambda uo, o, e: e >> 2 & 1, 0)
    for f, g, fr in zip(ms.f, got, frames):
        if level_at(oe, f.samp[0], 0):
            assert words_of(g[:wl], wl)[0] in resp + [0] and g[wl:] == fr[:2 * wl], "chain data"


# ---------------------------------------------------------------- 8.6 24 / 32-bit words
@pytest.mark.parametrize("bits,wl,mode,slot", [(24, 8, 0, 0), (24, 12, 3, 1), (32, 16, 0, 2), (32, 8, 1, 3)])
def test_wide_controller(bits, wl, mode, slot):
    # spi_ctrl.s unchanged: bits / wl shifter words under one CS = one wide word at the device
    import spi_layers as sl
    r = random.Random(bits + wl)
    out = [r.getrandbits(bits) for _ in range(3)]
    back = [r.getrandbits(bits) for _ in range(3)]
    d = SpiDev(mode, back, bits)
    bd = Board([d])
    c = boot(prog("spi_ctrl", WL=wl, CPHA=mode & 1, CPOL=mode >> 1), slot)
    for v in out:
        c.host_in[0] += sl.wide_stream([v], bits, wl)
    nb = 3 * len(sl.word_bytes(sl.wide_split(0, bits, wl), wl))
    assert simulate(c, 20000, bd.inputs, lambda ch: len(ch.host_out[0]) >= nb)
    simulate(c, 200, bd.inputs)
    assert [d.words(k) for k in range(3)] == [[v] for v in out]
    assert sl.wide_join(sl.join_words(c.host_bytes(0), wl), bits, wl) == back
    assert all(len(w["edges"]) == 2 * bits for w in d.windows) and not bd.fights


def wtgt_run(T, mode, frames, slot=0, bits=32, cshi=0, phase=0.0, gap=120, setup=30, hold=None):
    # frames: (master word, new response or None, clocks); returns (chip, received at the master, response list)
    import spi_layers as sl
    img = prog("spi_wtgt", BITS=bits, MODE12=int(mode in (1, 2)), CSHI=cshi)
    c = boot(img, slot)
    ms = Masters(active=cshi)
    t, st, resp, cur = c.cycle + 200 + phase, [], [], 0
    for word, new, n in frames:
        if new is not None:
            cur = new
            st.append((t - gap + 8, sl.wtgt_response(new, bits)))
        resp.append(cur)
        b = bits_of([word], bits) + [1, 0] * 8
        f = ms.add(Master(T, mode, b[:n], t, cs_setup=max(setup, T), cs_hold=hold))
        t = f.cs_hi + gap
    bd = Board([MasterDev(ms)], 0xFE if cshi else 0xFF)

    def inputs(tt, ch):
        while st and tt >= st[0][0]:
            ch.host_in[0] += st.pop(0)[1]
        return bd.inputs(tt, ch)
    simulate(c, int(ms.end + 250 - c.cycle), inputs)
    miso = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    return c, ms, bd, [f.sample(miso, 1) for f in ms.f], resp


def wtgt_check(c, frames, got, resp, bits):
    import spi_layers as sl
    want = []
    for (word, new, n), g, rv in zip(frames, got, resp):
        assert g[:min(n, bits)] == bits_of([rv], bits)[:min(n, bits)], (n, words_of(g, len(g)), hex(rv))
        want.append(word if n >= bits else None)
    assert sl.wtgt_parse([v for _, v in c.host_out[0]], bits) == want, (c.host_out[0], want)


def wtgt_frames(seed, bits, short=False):
    r = random.Random(seed)
    fr = [(r.getrandbits(bits), r.getrandbits(bits), bits), (r.getrandbits(bits), None, bits),
          (r.getrandbits(bits), r.getrandbits(bits), bits + 7), (r.getrandbits(bits), None, bits)]
    if short:
        fr[1:1] = [(r.getrandbits(bits), None, r.randrange(1, bits)), (r.getrandbits(bits), None, bits)]
    return fr


@pytest.mark.parametrize("bits,mode,T,slot,cshi", [(32, 0, 25, 0, 0), (24, 3, 12, 1, 0), (32, 1, 16, 2, 0),
                                                   (24, 2, 50, 3, 0), (32, 0, 14, 1, 1)])
def test_wide_target(bits, mode, T, slot, cshi):
    fr = wtgt_frames(bits + T, bits, short=True)
    c, ms, bd, got, resp = wtgt_run(T, mode, fr, slot, bits, cshi, phase=slot / 4)
    wtgt_check(c, fr, got, resp, bits)
    assert not bd.fights and c.eng[0].ovr == 0


def wtgt_ok(T, mode=0, slot=0, bits=32, **kw):
    for ph in (0.0, 0.25, 0.5, 0.75):
        fr = wtgt_frames(3, bits)
        try:
            c, ms, bd, got, resp = wtgt_run(T, mode, fr, slot, bits, phase=ph, **kw)
            wtgt_check(c, fr, got, resp, bits)
        except AssertionError:
            return False
    return True


def test_wide_target_rate():
    # header rate: T = 12 clk correct in modes 0 and 3, every slot phase and partner phase; T = 10 fails
    for mode in (0, 3):
        for slot in range(4):
            assert wtgt_ok(12, mode, slot), (mode, slot)
    assert not all(wtgt_ok(10, 0, s) for s in range(4))


def test_wide_target_rule():
    # the header rule's minima: first SCK edge 20 clk after CS falls, CS high 60, CS hold 8
    for slot in range(4):
        assert wtgt_ok(12, 0, slot, setup=20, gap=60, hold=8), slot


# ---------------------------------------------------------------- 8.1 3-wire controller (spi_hd.s)
def hd_run(mode, script, slot=0, wl=8, ta=0, lsb=0, cshi=0, bit=8, smp=6, delay=1.0, regs=None, check=True):
    # script: (written words, read count); device: ThreeWireDev
    import spi_layers as sl
    img = prog("spi_hd", CPHA=mode & 1, CPOL=mode >> 1, WL=wl, TA=ta, LSB=lsb, CSHI=cshi, BIT=bit, SMP=smp)
    top = 1 << (wl - 1)
    r = random.Random(wl + mode)
    regs = regs if regs is not None else {k: r.getrandbits(wl) for k in range(16)}
    d = ThreeWireDev(mode, regs, wl, bool(lsb), ta, delay, active=cshi)
    bd = Board([d], 0xFE if cshi else 0xFF)
    c = boot(img, slot)
    ref, want = dict(regs), []
    for w, nr in script:
        c.host_in[0] += sl.hd_transfer(w, nr, wl)
        a = w[0] & (top - 1)
        if w[0] & top:
            want += [ref.get(a + i, 0) for i in range(nr)]
        else:
            for i, v in enumerate(w[1:]):
                ref[a + i] = v
    nb = len(wbytes(want, wl))
    simulate(c, 400000, bd.inputs, lambda ch: len(ch.host_out[0]) >= nb and not ch.host_in[0])
    simulate(c, 100 + 60 * max(len(w) + n for w, n in script) * wl // 4, bd.inputs)
    got = wjoin(c.host_bytes(0), wl)
    if check:
        assert got == want, (got, want)
        assert d.reg == ref and d.frames == [w for w, n in script], (d.frames, script)
        released_while(c.pad_trace, d.driving, 2)
        assert not bd.fights and c.eng[0].ovr == 0, bd.fights[:3]
        sck = [t for t, v in pads(c, 3, bd.pull) if t > c.t_run + 20]
        assert len(sck) == sum(2 * (wl * (len(w) + n) + (ta if n else 0)) for w, n in script)
        assert pads(c, 3, bd.pull)[-1][1] == mode >> 1
    return c, d, bd, got, want


def hd_script(seed, wl, n=5):
    r = random.Random(seed)
    top = 1 << (wl - 1)
    out = [([top | 2], 3)]
    for _ in range(n):
        a = r.randrange(12)
        if r.random() < 0.5:
            out.append(([a] + [r.getrandbits(wl) for _ in range(r.randint(1, 3))], 0))
        else:
            out.append(([top | a], r.randint(1, 4)))
    return out + [([top | 1], 2)]


@pytest.mark.parametrize("mode,slot,wl,ta,lsb,cshi", [(0, 0, 8, 0, 0, 0), (1, 1, 8, 1, 0, 0), (2, 2, 16, 0, 0, 0),
                                                      (3, 3, 9, 3, 0, 0), (0, 1, 8, 0, 1, 0), (0, 2, 8, 2, 0, 1)])
def test_3wire_controller(mode, slot, wl, ta, lsb, cshi):
    hd_run(mode, hd_script(slot + wl, wl), slot, wl, ta, lsb, cshi)


@pytest.mark.parametrize("mode", [0, 3])
def test_3wire_controller_window(mode):
    # as spi_ctrl.s at BIT 8 / SMP 6: a device answering 2.9 clk after the launch edge is read, 4 clk is not
    for slot in range(4):
        hd_run(mode, hd_script(slot, 8, 2), slot, delay=2.9)
    c, d, bd, got, want = hd_run(mode, [([0x82], 4)], 0, delay=4.1, check=False,
                                 regs={k: 0x55 << (k & 1) & 255 for k in range(16)})
    assert got != want


def test_3wire_controller_slow_device():
    hd_run(0, hd_script(9, 8, 3), 2, bit=50, smp=25, delay=20.0)


def test_3wire_controller_missing_turnaround_clock():
    # negative: a device with one turnaround clock read by a TA = 0 build is read one bit early (pulled-up first bit)
    d = ThreeWireDev(0, {1: 0x00, 2: 0x00}, ta=1)
    bd = Board([d])
    c = boot(prog("spi_hd"), 0)
    c.host_in[0] += [1, 0x81, 2]
    simulate(c, 900, bd.inputs)
    assert c.host_bytes(0)[0] == 0x80


# ---------------------------------------------------------------- 8.8 dual SPI (spi_hd.s DUAL = 1, spi_dsmp.s)
def dual_img(mode=0, bit=8, smp=6, dbit=16, dsmp=9, sampler=True):
    from jspe_asm import assemble
    from harness import PROG
    files = ["spi_hd"] + (["spi_dsmp"] if sampler else [])
    d = dict(DUAL=1, CPHA=mode & 1, CPOL=mode >> 1, BIT=bit, SMP=smp, DBIT=dbit, DSMP=dsmp, MODE12=int(mode in (1, 2)))
    return assemble([os.path.join(PROG, f + ".s") for f in files], {k: str(v) for k, v in d.items()})


def dual_run(mode, ops, slot=0, bit=8, smp=6, dbit=16, dsmp=9, delay=1.0, check=True, seed=1):
    # ops: ("3B" | "BB", addr, n) reads, ("A2", addr, data) writes
    import spi_layers as sl
    r = random.Random(seed)
    mem = [r.getrandbits(8) for _ in range(256)]
    d = DualDev(mem, mode, delay)
    bd = Board([d])
    c = boot(dual_img(mode, bit, smp, dbit, dsmp), slot)
    n0 = n1 = 0
    plan = []
    for k, (op, a, x) in enumerate(ops):
        if op == "A2":
            c.host_in[0] += sl.dual_program(a, x)
            plan.append((op, a, x, 0))
        else:
            late = k % 2 and op == "3B"
            c.host_in[0] += sl.dual_read(a, x, late) if op == "3B" else sl.dual_io_read(a, x)
            plan.append((op, a, x, 1 if late else 0))
            n0 += x // 2 + (1 if late else 0)
    simulate(c, 600000, bd.inputs, lambda ch: len(ch.host_out[0]) >= n0 and len(ch.host_out[1]) >= n0
             and not ch.host_in[0])
    simulate(c, 400 + 100 * max([len(x) for op, a, x in ops if op == "A2"] + [8]), bd.inputs)
    io1, io0 = c.host_bytes(0), c.host_bytes(1)
    got, want, i = [], [], 0
    for op, a, x, late in plan:
        if op != "A2":
            m = x // 2 + late
            got.append(sl.dual_join(io1[i:i + m], io0[i:i + m])[2 * late:])
            want.append([mem[(a + j) % 256] for j in range(x)])
            i += m
    if check:
        assert got == want, (got, want)
        assert [(q["cmd"], q["addr"]) for q in d.log] == [(int(op, 16), a) for op, a, x in ops]
        assert [q["din"] for q, (op, a, x) in zip(d.log, ops) if op == "A2"] == [x for op, a, x in ops if op == "A2"]
        released_while(c.pad_trace, d.driving, 6)
        assert not bd.fights and not any(g.ovr for g in c.eng), bd.fights[:3]
        assert len(io1) == len(io0) == n0
    return got, want, d, bd, c


OPS = [("3B", 0x000010, 6), ("3B", 0x000021, 4), ("A2", 0x000040, [0x12, 0xFE, 0x81]), ("BB", 0x000070, 8),
       ("A2", 0x000005, [0x00, 0xFF, 0x5A, 0xA5]), ("3B", 0x0000FC, 8)]


@pytest.mark.parametrize("mode,slot", [(0, 0), (0, 1), (3, 2), (3, 3), (1, 0), (2, 1)])
def test_dual(mode, slot):
    dual_run(mode, OPS, slot, seed=slot)


def test_dual_read_rate():
    # header rate: BIT 8 (SMP 6) read with a device answering 2.9 clk after the launch edge, every slot phase
    for slot in range(4):
        dual_run(0, [("3B", 3, 16), ("BB", 99, 16)], slot, delay=2.9, seed=slot)
        c = dual_run(0, [("3B", 0, 128)], slot)[4]
        data = [t for t, v in pads(c, 3) if v == 1 and t > c.t_run + 20][40:]
        assert 8.6 < 8 * 128 / (data[-1] - data[0] + 8) * 50 < 8.9                    # Mbit/s streamed


@pytest.mark.parametrize("dbit,dsmp", [(16, 9), (20, 12), (40, 20)])
def test_dual_write_rates(dbit, dsmp):
    for slot in range(4):
        got, want, d, bd, c = dual_run(0, [("A2", 0, list(range(0, 250, 17)))], slot, dbit=dbit, dsmp=dsmp)
        sck = [t for t, v in pads(c, 3) if v == 1 and t > c.t_run + 20][32:]
        lines = sorted(t for k in (1, 2) for t, v in pads(c, k))
        for e in sck:
            assert not any(e - 2 <= t <= e + 1 for t in lines), "data changes at the sampling edge"
        if dbit == 16:
            c = dual_run(0, [("A2", 0, [k & 255 for k in range(200)])], slot)[4]
            sck = [t for t, v in pads(c, 3) if v == 1 and t > c.t_run + 20][32:]
            assert 4.7 < 8 * 200 / (sck[-1] - sck[0] + 16) * 50 < 4.9                  # Mbit/s streamed


def test_dual_sampler_late_host():
    # the second line's stream is not drained for a while: SCK stalls, nothing is lost, no OVR
    import spi_layers as sl
    d = DualDev(range(256))
    bd = Board([d])
    c = boot(dual_img(), 0)
    c.tx_block[1] = True
    c.host_in[0] += sl.dual_read(0, 40)
    simulate(c, 5000, bd.inputs)
    n = d.log[0]["clocks"]
    simulate(c, 500, bd.inputs)
    assert d.log[0]["clocks"] == n and len(c.host_bytes(0)) <= 6 and not c.host_bytes(1)    # stalled
    c.tx_block[1] = False
    simulate(c, 3000, bd.inputs)
    assert sl.dual_join(c.host_bytes(0), c.host_bytes(1)) == list(range(40)) and not any(g.ovr for g in c.eng)


# ---------------------------------------------------------------- 8.1 3-wire target (spi_3wt.s)
def twt_run(T, mode, script, slot=0, phase=0.0, cshi=0, gap=60, setup=25, hold=None, rel="samp", nreg=16, seed=1,
            img=None):
    # script: (command byte, written bytes, read count). The master releases SDIO after its 8th sampling edge of a
    # read command (rel = "samp") or at the following launch edge ("launch")
    img = img or prog("spi_3wt", MODE12=int(mode in (1, 2)), CSHI=cshi, NREG=nreg)
    c = boot(img, slot)
    r = random.Random(seed)
    tab = img.label("table")
    ref = [r.getrandbits(8) for _ in range(nreg)]
    for i, v in enumerate(ref):
        c.mem[tab + i] = v
    guard = [c.mem[tab + nreg + i] for i in range(4)]
    ms = Masters(active=cshi)
    t, want = c.cycle + 80 + phase, []
    for cmd, data, n in script:
        bits = bits_of([cmd] + list(data) + [0] * n, 8)
        f = ms.add(Master(T, mode, bits, t, cs_setup=max(setup, 0), cs_hold=hold))
        f.read = bool(cmd & 0x80)
        reg = cmd & 127
        if f.read:
            want.append([ref[(reg + i) % nreg] for i in range(n)])
        else:
            for i, v in enumerate(data):
                if reg + i < nreg:
                    ref[reg + i] = v
        t = f.cs_hi + gap

    def release(tt, f):
        if not f.read or len(f.lead) <= 8:
            return False
        edge = f.samp[7] + 1 if rel == "samp" else (f.lead[8] if f.cpha else f.trail[7])
        return tt >= edge
    bd = Board([MasterDev(ms, release, mosi=1)], 0xFE if cshi else 0xFF)
    simulate(c, int(ms.end + 80 - c.cycle), bd.inputs)
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 1 & 1, 1)
    got = [words_of(f.sample(line, 1)[8:], 8) for f in ms.f if f.read]
    mem = [c.mem[tab + i] for i in range(nreg)]
    return c, ms, bd, got, want, mem, ref, guard == [c.mem[tab + nreg + i] for i in range(4)]


def twt_script(seed, nreg=16, n=6):
    r = random.Random(seed)
    out = [(0x80 | 3, [], 3)]
    for _ in range(n):
        a = r.randrange(nreg)
        if r.random() < 0.5:
            out.append((a, [r.getrandbits(8) for _ in range(r.randint(1, 3))], 0))
        else:
            out.append((0x80 | a, [], r.randint(1, 4)))
    far = nreg + r.randrange(128 - nreg) if nreg < 128 else 0
    return out + [(nreg - 1, [0x11, 0x22, 0x33], 0), (0x80 | (nreg - 2), [], 5), (0x80, [], 2), (0x80 | far, [], 3)]


def twt_check(r, ms):
    c, ms, bd, got, want, mem, ref, intact = r
    assert got == want, (got, want)
    assert mem == ref and intact, (mem, ref)
    assert c.eng[0].ovr == 0
    for f in ms.f:
        free = (f.samp[7] + 1) if f.read else f.cs_hi
        assert not any(oe >> 1 & 1 for t, uo, o, oe in c.pad_trace if f.cs_lo + 12 < t < free), "SDIO fight"


@pytest.mark.parametrize("mode,T,slot,cshi,rel,nreg", [(0, 50, 0, 0, "samp", 16), (3, 32, 1, 0, "launch", 16),
                                                       (1, 40, 2, 0, "samp", 8), (2, 100, 3, 0, "launch", 16),
                                                       (0, 32, 2, 1, "samp", 32)])
def test_3wire_target(mode, T, slot, cshi, rel, nreg):
    r = twt_run(T, mode, twt_script(T + slot, nreg), slot, phase=slot / 4, cshi=cshi, rel=rel, nreg=nreg)
    twt_check(r, r[1])


@pytest.mark.parametrize("nreg,slot", [(16, 0), (8, 2), (64, 1)])
def test_3wire_target_start_past_the_table(nreg, slot):
    # a read starting at a register >= NREG is taken modulo NREG; a write there is ignored
    script = [(0x80 | nreg, [], 3), (0x80 | (nreg + 5), [], nreg), (0xFF, [], 3), (nreg + 1, [0x5A, 0xA5], 0),
              (0x80, [], nreg)] if nreg < 128 else []
    r = twt_run(40, 0, script, slot, nreg=nreg)
    twt_check(r, r[1])


def twt_ok(T, mode=0, slot=0, **kw):
    for ph in (0.0, 0.25, 0.5, 0.75):
        try:
            r = twt_run(T, mode, twt_script(5), slot, phase=ph, **kw)
            twt_check(r, r[1])
        except AssertionError:
            return False
    return True


def test_3wire_target_rate():
    for mode in (0, 3):
        for slot in range(4):
            assert twt_ok(27, mode, slot), (mode, slot)
    assert not all(twt_ok(24, 0, s) for s in range(4))


def test_3wire_target_rule():
    for slot in range(4):
        assert twt_ok(32, 0, slot, setup=8, gap=30, hold=20), slot


# ---------------------------------------------------------------- 8.2 National Microwire device (spi_3wt.s NSM = 1)
def ns_run(T, script, slot=0, phase=0.0, dw=8, nreg=16, gap=60, setup=25, hold=None, seed=1, img=None,
           check=True):
    # script: (control byte, words read). 8 control clocks, one wait clock, then the words, MSB first
    img = img or prog("spi_3wt", NSM=1, DW=dw, NREG=nreg)
    c = boot(img, slot)
    r = random.Random(seed)
    tab = img.label("table")
    ref = [r.getrandbits(dw) for _ in range(nreg)]
    for i, v in enumerate(ref):
        c.mem[tab + i] = v
    ms = Masters()
    t, want = c.cycle + 80 + phase, []
    for ctl, n in script:
        f = ms.add(Master(T, 0, bits_of([ctl], 8) + [0] * (1 + n * dw), t, cs_setup=setup, cs_hold=hold))
        want.append([ref[(ctl + i) % nreg] for i in range(n)])
        t = f.cs_hi + gap
    bd = Board([MasterDev(ms, lambda tt, f: False, mosi=1)])
    simulate(c, int(ms.end + 80 - c.cycle), bd.inputs)
    if not check:
        return c
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    got = [words_of(f.sample(line, 1)[9:], dw) for f in ms.f]
    assert got == want, (got, want)
    drv = [(t, v) for t, v in changes(c, lambda uo, o, oe: oe >> 2 & 1, 0) if t > c.t_run + 20]
    on, off = [t for t, v in drv if v], [t for t, v in drv if not v]
    assert len(on) == len(off) == len(ms.f), (len(on), len(off))
    for f, a, b in zip(ms.f, on, off):
        assert f.trail[8] <= a < f.trail[8] + T / 2 and f.cs_hi < b <= f.cs_hi + 14, (a - f.trail[8], b - f.cs_hi)
    assert not bd.fights and c.eng[0].ovr == 0 and [c.mem[tab + i] for i in range(nreg)] == ref
    return c


def ns_script(seed, nreg=16, n=8):
    r = random.Random(seed)
    return [(r.getrandbits(8), r.randint(1, 3)) for _ in range(n)] + [(nreg - 1, 3), (0, 1), (0xFF, 2)]


@pytest.mark.parametrize("T,dw,nreg,slot", [(50, 8, 16, 0), (40, 16, 8, 1), (64, 12, 32, 2), (100, 4, 16, 3),
                                            (40, 9, 64, 0)])
def test_national_microwire_device(T, dw, nreg, slot):
    ns_run(T, ns_script(T, nreg), slot, phase=slot / 4, dw=dw, nreg=nreg, seed=slot)


def ns_ok(T, slot, **kw):
    for ph in (0.0, 0.25, 0.5, 0.75):
        try:
            ns_run(T, ns_script(5), slot, phase=ph, **kw)
        except AssertionError:
            return False
    return True


@pytest.mark.slow
def test_national_microwire_device_rate_and_rule():
    # header: max SK T = 26 clk; CS high 30 clk, first rising edge 8 clk after CS falls, CS rises 14 clk after
    for slot in range(4):
        assert ns_ok(26, slot) and ns_ok(26, slot, dw=16), slot
        assert ns_ok(40, slot, setup=8, gap=30, hold=14), slot
    assert not all(ns_ok(23, s) for s in range(4)) and not all(ns_ok(23, s, dw=16) for s in range(4))


@pytest.mark.parametrize("dw,slot", [(8, 0), (16, 1), (5, 2)])
def test_national_microwire_both_ends(dw, slot):
    # spi_mw.s NSM = 1 (E0) against spi_3wt.s NSM = 1 (E1) on the same pads
    from jspe_asm import assemble
    from harness import PROG
    img = assemble([os.path.join(PROG, "spi_mw.s"), os.path.join(PROG, "spi_3wt.s")],
                   {"spi_mw.s:NSM": "1", "spi_mw.s:DW": str(dw), "spi_mw.s:BIT": "40", "spi_mw.s:HI": "20",
                    "spi_3wt.s:NSM": "1", "spi_3wt.s:DW": str(dw), "spi_mw.s:ENG": "0", "spi_3wt.s:ENG": "1",
                    "spi_mw.s:ORG": "200"})
    c = boot(img, slot)
    r = random.Random(slot)
    ref = [r.getrandbits(dw) for _ in range(16)]
    tab = img.label("table")
    for i, v in enumerate(ref):
        c.mem[tab + i] = v
    reads = [(r.getrandbits(8), r.randint(1, 4)) for _ in range(6)]
    for ctl, n in reads:
        c.host_in[0] += sl.mw_xfer(ctl, nr=n, dw=dw)
    exp = [(n, False, [ref[(ctl + i) % 16] for i in range(n)]) for ctl, n in reads]
    n = mw_items(exp, dw)

    def inputs(t, ch):
        return 8, pad_levels(ch.uio_out, ch.uio_oe, 0xFF)
    assert simulate(c, 200000, inputs, lambda ch: len(ch.host_out[0]) >= n), len(c.host_out[0])
    items = [v for _, v in c.host_out[0]]
    for n, _, data in exp:
        (_, got, _), items = sl.mw_reply(items, n, dw)         # the first byte is the released DO line
        assert got == data, (got, data)
    assert not items and not any(g.ovr for g in c.eng)


# ---------------------------------------------------------------- 8.3 TI SSI controller (spi_ssi.s)
def ssi_run(wl, xfers, slot=0, bit=8, smp=6, delay=1.0, late=None, check=True, seed=1):
    r = random.Random(seed)
    out = [[r.getrandbits(wl) for _ in range(n)] for n in xfers]
    flat = [w for x in out for w in x]
    resp = [r.getrandbits(wl) for _ in flat]
    d = SsiSlave(wl, resp, delay)
    bd = Board([d])
    c = boot(prog("spi_ssi", WL=wl, BIT=bit, SMP=smp), slot)
    host = []
    for x in out:
        host += [len(x)] + wbytes(x, wl)
    k = len(host) if late is None else late[1]
    c.host_in[0] += host[:k]
    t0 = c.cycle

    def inputs(t, ch):
        if late and t > t0 + late[0] and len(host) > k and not getattr(d, "sent", False):
            d.sent = True
            ch.host_in[0] += host[k:]
        return bd.inputs(t, ch)
    nb = len(wbytes(flat, wl))
    simulate(c, 400000, inputs, lambda ch: len(ch.host_out[0]) >= nb)
    simulate(c, 6 * bit + 60, inputs)
    got = wjoin(c.host_bytes(0), wl)
    if check:
        assert d.words == flat, (d.words, flat)
        assert got == resp, (got, resp)
        ssi_rules(c, d, xfers, wl, bit, smp)
        assert not bd.fights and c.eng[0].ovr == 0
    return got, resp, d, c


def ssi_rules(c, d, xfers, wl, bit, smp):
    sck = [x for x in pads(c, 3) if x[0] > c.t_run + 20]
    rise = [t for t, v in sck if v == 1]
    fall = [t for t, v in sck if v == 0]
    # exactly one clock per bit plus one frame-sync clock per transfer: back-to-back frames add none
    assert len(rise) == sum(n * wl + 1 for n in xfers) == len(fall) and sck[-1][1] == 0, (len(rise), xfers)
    assert not d.errors and len(d.fsfall) == sum(xfers), (d.errors, len(d.fsfall))
    i = j = 0
    for n in xfers:
        want = [fall[i]] + [fall[i + wl * k] for k in range(1, n)]
        assert d.fsfall[j:j + n] == want, "frame sync not on the sync clock / the LSB clocks"
        for k in range(n):
            w = rise[i + 1 + k * wl:i + 1 + (k + 1) * wl]
            assert all(b - a == bit for a, b in zip(w[:-1], w[1:-1])), w             # exact up to the LSB
            assert all(f - a == smp for a, f in zip(w, fall[i + 1 + k * wl:])), "high time"
        i += n * wl + 1
        j += n
    for t, v in pads(c, 0):                                       # every FS pulse: high >= 5 clk past its latching edge
        if not v and t > c.t_run + 20:
            assert t - max(f for f in fall if f <= t) >= 5, ("FS drops early", t)
    lines = [t for k in (0, 1) for t, v in pads(c, k) if t > c.t_run + 20]
    assert not any(abs(t - f) < 1 for t in lines for f in fall), "FS / TXD change at a falling edge"


@pytest.mark.parametrize("wl,slot,bit,smp", [(8, 0, 8, 6), (16, 1, 8, 6), (4, 2, 8, 6), (9, 3, 12, 8),
                                             (12, 0, 50, 25), (5, 1, 10, 7)])
def test_ssi_controller(wl, slot, bit, smp):
    ssi_run(wl, (3, 1, 4, 2), slot, bit, smp, seed=wl)


def test_ssi_controller_window():
    for slot in range(4):
        ssi_run(8, (6,), slot, delay=2.9, seed=slot)
    got, resp, d, c = ssi_run(8, (6,), 0, delay=4.1, check=False)
    assert got != resp


def test_ssi_controller_host_late():
    # the second frame's word arrives late: SCK waits after the LSB, nothing lost, still one FS per frame
    got, resp, d, c = ssi_run(8, (4,), 2, late=(1500, 3))
    rise = [t for t, v in pads(c, 3) if v == 1 and t > c.t_run + 20]
    assert max(b - a for a, b in zip(rise, rise[1:])) > 1000


# ---------------------------------------------------------------- 8.3 TI SSI slave (spi_ssit.s)
def ssit_run(T, wl, groups, tx=1, slot=0, phase=0.0, gap=300.0, idle=0, fsw=1.0, ntx=None, drain=True, check=True,
             seed=1):
    r = random.Random(seed)
    c = boot(prog("spi_ssit", WL=wl, TX=tx), slot)
    n = sum(len(g) for g in groups)
    resp = [r.getrandbits(wl) for _ in range(n if ntx is None else ntx)]
    if tx:
        c.host_in[0] += wbytes(resp, wl)
    m = SsiMaster(T, wl, groups, c.cycle + 100 + phase, gap, idle, fsw)
    bd = Board([m])
    c.tx_block[0] = not drain
    simulate(c, int(m.end - c.cycle + 100), bd.inputs)
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    got = wjoin(c.host_bytes(0), wl)
    flat = [w for g in groups for w in g]
    sent = m.sample(line) if tx else []
    if check:
        assert got == flat, (got, flat)
        if tx:
            assert sent == (resp + [0] * n)[:n], (sent, resp)
            last = m.words[-1][-1]
            assert not any(oe >> 2 & 1 for t, uo, o, oe in c.pad_trace if t > last + 12), "TXD released"
        else:
            assert not any(oe for t, uo, o, oe in c.pad_trace if t > c.t_run + 5), "a receiver drives nothing"
        assert not bd.fights
    return got, flat, sent, resp, c, m


def ssit_groups(seed, wl):
    r = random.Random(seed)
    return [[r.getrandbits(wl) for _ in range(n)] for n in (1, 3, 1, 4)]


@pytest.mark.parametrize("tx,wl,T,slot,idle", [(1, 8, 50, 0, 0), (1, 16, 64, 1, 0), (1, 5, 100, 2, 3),
                                               (0, 8, 24, 3, 0), (0, 16, 30, 0, 4), (0, 4, 40, 1, 0),
                                               (1, 8, 200, 3, 2)])
def test_ssi_slave(tx, wl, T, slot, idle):
    ssit_run(T, wl, ssit_groups(T, wl), tx, slot, phase=slot / 4, idle=idle, gap=max(300, 3 * T), seed=slot)


def test_ssi_slave_long_frame_sync():
    # FS may stay high for any length up to the word: it is looked at again only with the LSB
    for wl, fsw in ((8, 2.0), (8, 5.5), (8, 8.0), (16, 16.0), (4, 3.0)):
        T = 40 if wl <= 8 else 60
        ssit_run(T, wl, ssit_groups(wl, wl), 1, wl % 4, fsw=fsw, gap=T * (wl + 4), seed=wl)


def test_ssi_slave_frame_sync_past_the_word():
    # negative: FS still high at the LSB of a frame that nothing follows starts a frame that is not there
    got, flat = ssit_run(40, 8, [[0x12], [0x34], [0x56]], tx=0, fsw=9.0, idle=12, gap=600, check=False)[:2]
    assert got != flat


@pytest.mark.parametrize("wl,slot", [(8, 0), (13, 2)])
def test_ssi_lsb_first_by_the_host(wl, slot):
    # an LSB-first peer is served by reversing every word on the host (spi_layers.reverse), both roles
    import spi_layers as sl
    r = random.Random(wl)
    out, resp = [r.getrandbits(wl) for _ in range(6)], [r.getrandbits(wl) for _ in range(6)]
    d = SsiSlave(wl, resp, 1.0, lsb=True)
    bd = Board([d])
    c = boot(prog("spi_ssi", WL=wl, BIT=16, SMP=9), slot)
    c.host_in[0] += [6] + wbytes(sl.reverse(out, wl), wl)
    simulate(c, 4000, bd.inputs, lambda ch: len(ch.host_out[0]) >= len(wbytes(resp, wl)))
    simulate(c, 100, bd.inputs)
    assert d.words == out and sl.reverse(wjoin(c.host_bytes(0), wl), wl) == resp
    c = boot(prog("spi_ssit", WL=wl), slot)
    c.host_in[0] += wbytes(sl.reverse(resp, wl), wl)
    m = SsiMaster(60, wl, [out[:1], out[1:4], out[4:]], c.cycle + 100, 600.0, lsb=True)
    bd = Board([m])
    simulate(c, int(m.end - c.cycle + 100), bd.inputs)
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    assert sl.reverse(wjoin(c.host_bytes(0), wl), wl) == out and m.sample(line) == resp


def test_ssi_slave_underrun():
    got, flat, sent, resp, c, m = ssit_run(50, 8, [[1, 2, 3], [4]], ntx=2)
    assert sent[2:] == [0, 0]


@pytest.mark.parametrize("wl", [8, 16])
def test_ssi_slave_full_fifo_drops_whole_frames(wl):
    # negative: the host stops reading: later frames are lost whole, none misaligned, and the loss sets ovr
    got, flat, sent, resp, c, m = ssit_run(40, wl, [[0x10 + k for k in range(12)]], tx=0, drain=False, check=False)
    c.tx_block[0] = False
    simulate(c, 200)
    got = wjoin(c.host_bytes(0), wl)
    it = iter(flat)
    assert 1 <= len(got) < 12 and all(w in it for w in got) and c.eng[0].ovr, got


def ssit_drain(T, wl, tx, slot, phase, seed, host_gap=0):
    # the host stops and resumes reading in the middle of back-to-back streams; host_gap: TX bytes trickle in
    r = random.Random(seed)
    flat = r.sample(range(1 << wl), 60)
    c = boot(prog("spi_ssit", WL=wl, TX=tx), slot)
    pend = wbytes([r.getrandbits(wl) for _ in flat], wl) if tx else []
    if not host_gap:
        c.host_in[0] += pend
        pend = []
    m = SsiMaster(T, wl, [flat[:30], flat[30:50], flat[50:]], c.cycle + 100 + phase, 200.0)
    bd = Board([m])
    st = {"flip": c.cycle, "byte": c.cycle}

    def inputs(t, ch):
        if t >= st["flip"]:
            ch.tx_block[0] = not ch.tx_block[0]
            st["flip"] = t + r.uniform(0.2, 6 if ch.tx_block[0] else 3) * wl * T
        if pend and t >= st["byte"]:
            ch.host_in[0].append(pend.pop(0))
            st["byte"] = t + r.uniform(1, host_gap)
        return bd.inputs(t, ch)
    simulate(c, int(m.end - c.cycle + 100), inputs)
    c.tx_block[0] = False
    simulate(c, 300, bd.inputs)
    got = wjoin(c.host_bytes(0), wl)
    it = iter(flat)
    assert all(w in it for w in got), (seed, [hex(w) for w in got], [hex(w) for w in flat])
    return got


@pytest.mark.parametrize("tx,wl,T", [(0, 8, 10), (0, 16, 18), (1, 8, 27), (1, 16, 47), (0, 8, 40), (1, 16, 70)])
def test_ssi_slave_host_stops_mid_stream(tx, wl, T):
    # only whole sent words, in order, whenever the stalled engine resumes
    n = 0
    for seed in range(4):
        n += len(ssit_drain(T, wl, tx, seed, seed / 4 + 0.1, seed))
    assert n > 20, n


@pytest.mark.parametrize("wl,T", [(16, 60), (12, 80)])
def test_ssi_slave_half_sent_tx_word(wl, T):
    # WL > 8: the second TX byte arrives after its frame began: no wrong received word
    n = 0
    for seed in range(3):
        n += len(ssit_drain(T, wl, 1, seed, seed / 4 + 0.1, 100 + seed, host_gap=3 * wl * T))
    assert n > 8, n


def ssit_ok(T, tx, slot, wl=8, **kw):
    for ph in (0.0, 0.25, 0.5, 0.75):
        try:
            ssit_run(T, wl, ssit_groups(3, wl), tx, slot, phase=ph, **kw)
        except AssertionError:
            return False
    return True


def test_ssi_slave_rates():
    # header rates, every slot phase and partner phase
    for tx, wl, T in ((1, 8, 27), (1, 4, 27), (1, 16, 47), (0, 8, 10), (0, 4, 10), (0, 16, 18)):
        for slot in range(4):
            assert ssit_ok(T, tx, slot, wl=wl, gap=100), (tx, wl, T, slot)
    for tx, wl, T in ((1, 8, 25), (1, 16, 44), (0, 8, 8), (0, 16, 16)):
        assert not all(ssit_ok(T, tx, s, wl=wl, gap=100) for s in range(4)), (tx, wl, T)


def test_ssi_slave_rule():
    # FS high >= 5 clk after the falling edge it is latched on; a frame may follow after any gap of idle SCK
    for tx, wl, T in ((1, 8, 27), (1, 16, 47), (0, 8, 10), (0, 16, 18)):
        for slot in range(4):
            for gap in (0, 2):
                assert ssit_ok(T, tx, slot, wl=wl, gap=gap, fsw=(T / 2 + 5) / T), (tx, wl, T, slot, gap)
    assert not all(ssit_ok(10, 0, s, gap=0, fsw=(5 + 3) / 10) for s in range(4))
    assert not any(ssit_ok(27, 1, s, gap=100, fsw=(13.5 + 1) / 27) for s in range(4))
    assert all(ssit_ok(14, 0, s, gap=0, idle=1) for s in range(4))


@pytest.mark.parametrize("wl,slot", [(8, 0), (16, 2)])
def test_ssi_both_ends(wl, slot):
    # spi_ssi.s (E0) -> spi_ssit.s TX = 0 (E1) on the same pads
    from jspe_asm import assemble
    from harness import PROG
    img = assemble([os.path.join(PROG, "spi_ssi.s"), os.path.join(PROG, "spi_ssit.s")],
                   {"BIT": "16", "SMP": "8", "WL": str(wl), "TX": "0", "spi_ssi.s:ENG": "0", "spi_ssit.s:ENG": "1",
                    "spi_ssit.s:ORG": "100"})
    c = boot(img, slot)
    r = random.Random(wl)
    w = [r.getrandbits(wl) for _ in range(6)]
    c.host_in[0] += [6] + wbytes(w, wl)
    simulate(c, 6000, lambda t, ch: (8, pad_levels(ch.uio_out, ch.uio_oe)))
    assert wjoin(c.host_bytes(1), wl) == w and not any(g.ovr for g in c.eng)


@pytest.mark.parametrize("wl,tx,bit,slot", [(8, 0, 10, 0), (8, 0, 10, 3), (8, 1, 28, 1), (16, 1, 48, 2),
                                            (16, 0, 18, 1)])
def test_ssi_both_ends_at_slave_rate(wl, tx, bit, slot):
    # spi_ssi.s and spi_ssit.s at the slave's maximum rate, several transfers (every one starts on the hunt path)
    from jspe_asm import assemble
    from harness import PROG
    img = assemble([os.path.join(PROG, "spi_ssi.s"), os.path.join(PROG, "spi_ssit.s")],
                   {"BIT": str(bit), "SMP": str(bit // 2), "WL": str(wl), "TX": str(tx), "spi_ssi.s:ENG": "0",
                    "spi_ssit.s:ENG": "1", "spi_ssit.s:ORG": "100"})
    c = boot(img, slot)
    r = random.Random(bit + slot)
    out = [[r.getrandbits(wl) for _ in range(n)] for n in (1, 3, 1, 2)]
    w = [x for g in out for x in g]
    back = [r.getrandbits(wl) for _ in w]
    if tx:
        c.host_in[1] += wbytes(back, wl)
    for g in out:
        c.host_in[0] += [len(g)] + wbytes(g, wl)
    simulate(c, 9000 + 200 * bit, lambda t, ch: (8, pad_levels(ch.uio_out, ch.uio_oe)))
    assert wjoin(c.host_bytes(1), wl) == w and not any(g.ovr for g in c.eng)
    if tx:
        assert wjoin(c.host_bytes(0), wl) == back


# ---------------------------------------------------------------- 8.2 Microwire controller (spi_mw.s)
import spi_layers as sl


def mw_run(stream, dev, slot=0, n=None, maxc=400000, **defs):
    c = boot(prog("spi_mw", **defs), slot)
    bd = Board([dev], 0xFF & ~(0x01 if defs.get("CSHI", 1 - defs.get("NSM", 0)) else 0))
    c.host_in[0] += stream
    simulate(c, maxc, bd.inputs, lambda ch: len(ch.host_out[0]) >= n)
    simulate(c, 400, bd.inputs)
    assert not bd.fights and c.eng[0].ovr == 0, bd.fights[:3]
    return c, c.host_bytes(0), [v for _, v in c.host_out[0]]


def mw_session(abits=6, dw=16, seed=1):
    # (stream, expected replies as (nr, poll, data or None)), reference memory
    r = random.Random(seed)
    N, m = 1 << abits, (1 << dw) - 1
    mem = [r.getrandbits(dw) for _ in range(N)]
    ref = list(mem)
    s, exp = [], []

    def rd(a, n):
        s.extend(sl.mw_read(a, n, abits, dw))
        exp.append((n, False, [ref[(a + i) % N] for i in range(n)]))

    def op(rec, poll):
        s.extend(rec)
        exp.append((0, poll, []))
    a, b, v = r.randrange(N), N - 1, r.getrandbits(dw)
    rd(a, 2)
    op(sl.mw_write(a, v, abits, dw, poll=False), False)          # write disabled: ignored
    rd(a, 1)
    op(sl.mw_control("ewen", abits=abits, dw=dw), False)
    op(sl.mw_write(a, v, abits, dw), True)
    ref[a] = v
    rd(a, 1)
    rd(b, 3)                                                     # sequential, wrapping
    op(sl.mw_erase(a, abits, dw), True)
    ref[a] = m
    rd(a, 1)
    op(sl.mw_control("wral", v ^ 0x5A, abits, dw), True)
    ref[:] = [(v ^ 0x5A) & m] * N
    rd(r.randrange(N), 2)
    op(sl.mw_control("eral", abits=abits, dw=dw), True)
    ref[:] = [m] * N
    op(sl.mw_write(0, 0x1234 & m, abits, dw), True)
    ref[0] = 0x1234 & m
    rd(0, 2)
    op(sl.mw_control("ewds", abits=abits, dw=dw), False)
    op(sl.mw_erase(0, abits, dw, poll=False), False)
    rd(0, 1)
    return s, exp, mem, ref


def mw_replies(items, exp, dw):
    k = 2 if dw > 8 else 1
    for n, poll, data in exp:
        (dummy, got, ready), items = sl.mw_reply(items, n, dw, poll)
        assert got == data and (not n or dummy == 0) and ready == (True if poll else None), (n, poll, got, data, ready)
    assert not items, items


def mw_items(exp, dw):
    return sum(1 + n * (2 if dw > 8 else 1) + poll for n, poll, _ in exp)


def mw_limits(d):
    # 93C46 at 3.3 V, 1 MHz class, in clk of 20 ns
    for k, v in (("skh", 12), ("skl", 12), ("css", 10), ("csl", 12), ("dis", 8), ("dih", 8)):
        assert d.min.get(k, 1e9) >= v - 1e-6, (k, d.min)
    assert not d.errors, d.errors[:3]


@pytest.mark.parametrize("abits,dw,slot", [(6, 16, 0), (7, 8, 1), (6, 16, 3), (8, 16, 2)])
def test_mw_controller_93c46(abits, dw, slot):
    s, exp, mem, ref = mw_session(abits, dw, abits + slot)
    d = Eeprom93(abits, dw, mem, delay=1.0 + slot, twp=4000)
    c, _, items = mw_run(s, d, slot, mw_items(exp, dw), ABITS=abits, DW=dw)
    mw_replies(items, exp, dw)
    assert d.mem == ref
    mw_limits(d)


def test_mw_controller_poll_timeout_and_absent():
    # a device busy longer than the poll bound: evt 3; no device: the dummy bit reads 1
    s = sl.mw_control("ewen") + sl.mw_write(5, 0xBEEF)
    d = Eeprom93(twp=1e8)
    c, _, items = mw_run(s, d, 0, 3, POLLN=40)
    assert items[-1] == sl.MW_EVT_BUSY, items
    c, _, items = mw_run(sl.mw_read(5, 1), SsiSlave(4, txd=6), 0, 3)
    assert items == [items[0], 0xFF, 0xFF] and items[0] & 1 == 1, items


def test_mw_controller_window():
    # fast build: the device must answer within HI - 3 clk
    for delay, ok in ((2.5, True), (4.5, False)):
        res = []
        for slot in range(4):
            s, exp, mem, ref = mw_session(seed=3)
            d = Eeprom93(mem=mem, delay=delay, twp=500)
            try:
                c, _, items = mw_run(s, d, slot, mw_items(exp, 16), maxc=30000, BIT=8, HI=6)
                mw_replies(items, exp, 16)
                assert d.mem == ref
                res.append(True)
            except AssertionError:
                res.append(False)
        assert all(res) if ok else not any(res), (delay, res)


@pytest.mark.parametrize("dw,slot,bit,hi", [(8, 0, 50, 25), (16, 1, 20, 10), (4, 2, 16, 8), (12, 3, 50, 25)])
def test_mw_controller_national(dw, slot, bit, hi):
    r = random.Random(dw)
    regs = {k: [r.getrandbits(dw) for _ in range(3)] for k in range(128)}
    d = NsDev(lambda c: regs[c] if c < 128 else None, dw, delay=1.0 + slot)
    s = sl.mw_xfer(5, [], 1, dw) + sl.mw_xfer(0x83, [7 % (1 << dw), 1], 0, dw) + sl.mw_xfer(0x22, [], 3, dw)
    n = sl.mw_xfer(5, [], 1, dw)
    k = 2 if dw > 8 else 1
    c, _, items = mw_run(s, d, slot, 3 + 4 * k, NSM=1, DW=dw, BIT=bit, HI=hi)
    got = [sl.mw_reply(items, 1, dw)]
    (_, a, _), rest = got[0]
    (_, b, _), rest = sl.mw_reply(rest, 0, dw)
    (_, e, _), rest = sl.mw_reply(rest, 3, dw)
    assert a == regs[5][:1] and e == regs[0x22] and not rest, (a, e, rest)
    assert [f["ctl"] for f in d.frames] == [5, 0x83, 0x22]
    assert words_of(d.frames[1]["bits"][8:], dw) == [7 % (1 << dw), 1]
    # clocks per frame: control, one wait clock before a read, the data
    assert [len(f["bits"]) for f in d.frames] == [9 + dw, 8 + 2 * dw, 9 + 3 * dw]


# ---------------------------------------------------------------- 8.2 93C46 emulation (spi_mwt.s)
TWR_US = 40                                                   # 2000 clk, test build


def mwt_run(T, ops, slot=0, phase=0.0, abits=6, dw=16, cshi=1, gap=60, setup=None, hold=None, seed=1, twr=TWR_US,
            check=True, img=None):
    r = random.Random(seed)
    img = img or prog("spi_mwt", ABITS=abits, DW=dw, TWR_US=twr, CSHI=cshi)
    c = boot(img, slot)
    n, m, base = 1 << abits, (1 << dw) - 1, sl.mw_base(abits)
    ref = [r.getrandbits(dw) for _ in range(n)]
    for i, v in enumerate(ref):
        c.mem[base + i] = v
    guard = [c.mem[base + n + i] for i in range(4)] + [c.mem[base - 1 - i] for i in range(4)]
    ms = MwMaster(T, c.cycle + 100 + phase, cshi)
    wen, w = False, twr * 50
    exp = []                                                 # (sample times, expected DO bits)

    def poll(busy, fill=0):
        f = ms.frame([], setup=w + 300 + fill, hold=0, gap=gap)
        if busy:
            exp.append(([f["lo"] + (40 if fill else 24), f["lo"] + w // 2, f["hi"] - 1], [0, 0, 1]))
        else:
            exp.append(([f["lo"] + 40, f["hi"] - 1], [1, 1]))
    for op in ops:
        if op[0] == "read":
            a, k = op[1], op[2]
            f = ms.frame([0] * (r.randrange(3)) + [1, 1, 0] + bits_of([a], abits) + [0] * (k * dw),
                         setup=setup, hold=hold, gap=gap)
            s = f["samp"][-(k * dw + 1):]
            exp.append((s, [0] + bits_of([ref[(a + i) % n] for i in range(k)], dw)))
        elif op[0] in ("ewen", "ewds"):
            sub = 3 if op[0] == "ewen" else 0
            ms.frame([1, 0, 0] + bits_of([sub << (abits - 2) | r.getrandbits(abits - 2)], abits),
                     setup=setup, hold=hold, gap=gap)
            wen = sub == 3
        elif op[0] == "wait":
            ms.t += op[1]
        elif op[0] == "busyread":
            f = ms.frame([1, 1, 0] + bits_of([0], abits) + [0] * dw, setup=setup, hold=hold, gap=gap)
            exp.append((f["samp"], [0] * len(f["samp"])))
        else:
            if op[0] == "write":
                a, v = op[1], op[2] & m
                bits = [1, 0, 1] + bits_of([a], abits) + bits_of([v], dw)
                new = {a: v}
            elif op[0] == "erase":
                a = op[1]
                bits = [1, 1, 1] + bits_of([a], abits)
                new = {a: m}
            elif op[0] == "wral":
                v = op[1] & m
                bits = [1, 0, 0] + bits_of([1 << (abits - 2)], abits) + bits_of([v], dw)
                new = {i: v for i in range(n)}
            else:
                bits = [1, 0, 0] + bits_of([2 << (abits - 2)], abits)
                new = {i: m for i in range(n)}
            ms.frame(bits, setup=setup, hold=hold, gap=gap)
            if wen:
                for i, v in new.items():
                    ref[i] = v
            if len(op) > 3 or (op[0] == "eral" and len(op) > 1):
                continue                                     # the caller polls
            poll(wen, n * 40 if op[0] in ("wral", "eral") else 0)
    bd = Board([ms])
    simulate(c, int(ms.t + 100 - c.cycle), bd.inputs)
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    got = [[level_at(line, t - 1e-9, 1) for t in s] for s, _ in exp]
    mem = [c.mem[base + i] for i in range(n)]
    if check:
        for k, (s, want) in enumerate(exp):
            assert got[k] == want, (k, s[0], got[k], want)
        assert mem == ref, [(i, a, b) for i, (a, b) in enumerate(zip(mem, ref)) if a != b][:4]
        assert guard == [c.mem[base + n + i] for i in range(4)] + [c.mem[base - 1 - i] for i in range(4)]
        assert c.eng[0].ovr == 0 and not bd.fights
        mwt_released(c, ms, cshi)
    return c, ms, got, exp, mem, ref


def mwt_released(c, ms, cshi, within=30):
    cs, sel, off = ms.line(0), False, []
    for t, v in zip(cs.t, cs.v):
        if v != cshi:
            off.append([t, 1e18])
        elif off:
            off[-1][1] = t
    tr = c.pad_trace
    for a, b in off:
        a += within
        if a >= b:
            continue
        oe = [x[3] for x in tr if x[0] <= a]
        bad = (oe and oe[-1] >> 2 & 1) or any(x[3] >> 2 & 1 for x in tr if a < x[0] < b)
        assert not bad, ("DO driven while deselected", a, b)


def mwt_ops(abits=6, dw=16, seed=1):
    r = random.Random(seed)
    N = 1 << abits
    a, v = r.randrange(N), r.getrandbits(dw)
    return [("read", a, 2), ("write", a, v), ("read", a, 1), ("ewen",), ("write", a, v), ("read", a, 1),
            ("read", N - 2, 4), ("erase", a), ("read", a, 1), ("wral", v ^ 0x33), ("read", r.randrange(N), 2),
            ("eral",), ("write", 0, 0x5A5A), ("read", 0, 2), ("ewds",), ("erase", 0), ("read", 0, 1)]


@pytest.mark.parametrize("T,abits,dw,slot,cshi", [(100, 6, 16, 0, 1), (60, 7, 8, 1, 1), (50, 6, 16, 2, 0),
                                                  (80, 7, 16, 3, 1), (60, 8, 16, 1, 1), (100, 8, 16, 2, 1)])
def test_mw_emulation(T, abits, dw, slot, cshi):
    mwt_run(T, mwt_ops(abits, dw, T), slot, phase=slot / 4, abits=abits, dw=dw, cshi=cshi, seed=slot)


def test_mw_emulation_busy_ignores_instructions():
    mwt_run(60, [("ewen",), ("write", 3, 0x1111, "nopoll"), ("busyread",)], 1, twr=200)
    mwt_run(60, [("ewen",), ("write", 3, 0x1111, "nopoll"), ("busyread",), ("wait", 3000), ("read", 3, 1)], 2, twr=60)


@pytest.mark.slow
@pytest.mark.parametrize("slot", [0, 3])
def test_mw_emulation_write_time_as_written(slot):
    # the default image: every programming instruction keeps DO busy for TWR_US = 3 ms (+ at most 2 us)
    w = 3000 * 50
    ops = [("ewen",), ("write", 5, 0xA35C), ("read", 5, 1), ("erase", 7), ("read", 7, 1), ("wral", 0x1234),
           ("read", 9, 1)]
    c, ms, got, exp, mem, ref = mwt_run(40, ops, slot, twr=3000, img=prog("spi_mwt"))
    line = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    polls = [s for s, want in exp if want == [0, 0, 1]]
    assert len(polls) == 3
    for lo24, mid, end in polls[:2]:
        rise = next(t for t, v in line if t > mid and v == 1)
        busy = rise - (lo24 - 24 - 60)                      # from the CS fall that started programming
        assert w <= busy <= w + 100, busy


def mwt_ok(T, slot, **kw):
    kw.setdefault("ops", [("read", 62, 3), ("ewen",), ("write", 5, 0xA35C), ("read", 5, 1), ("erase", 7),
                          ("read", 7, 1), ("ewds",), ("read", 6, 1)])
    ops = kw.pop("ops")
    for ph in (0.0, 0.25, 0.5, 0.75):
        try:
            mwt_run(T, ops, slot, phase=ph, **kw)
        except AssertionError:
            return False
    return True


@pytest.mark.slow
def test_mw_emulation_rate_and_rule():
    # header: max SK T = 26 clk; CS low 30 clk between instructions, setup / hold 10 clk
    for slot in range(4):
        assert mwt_ok(26, slot), slot
        assert mwt_ok(40, slot, gap=30, setup=10, hold=10), slot
    assert not all(mwt_ok(22, s) for s in range(4))
    for slot in range(4):
        assert mwt_ok(26, slot, abits=8, ops=[("read", 254, 4), ("ewen",), ("write", 200, 0xA35C), ("read", 200, 1)]), slot


def test_mw_emulation_release():
    for slot in range(4):
        c, ms, got, exp, mem, ref = mwt_run(40, mwt_ops(seed=4), slot, gap=100)
        mwt_released(c, ms, 1, within=16)


@pytest.mark.parametrize("abits,dw,slot", [(6, 16, 0), (7, 8, 2), (8, 16, 1)])
def test_mw_both_ends(abits, dw, slot):
    # spi_mw.s (E0, 93C46 timing) against spi_mwt.s (E1) on the same pads
    from jspe_asm import assemble
    from harness import PROG
    img = assemble([os.path.join(PROG, "spi_mw.s"), os.path.join(PROG, "spi_mwt.s")],
                   {"spi_mw.s:ABITS": str(abits), "spi_mw.s:DW": str(dw), "spi_mwt.s:ABITS": str(abits),
                    "spi_mwt.s:DW": str(dw), "spi_mwt.s:TWR_US": "100", "spi_mw.s:ENG": "0",
                    "spi_mwt.s:ENG": "1", "spi_mw.s:ORG": "364" if abits > 7 else "120"})
    c = boot(img, slot)
    s, exp, mem, ref = mw_session(abits, dw, slot + 9)
    base = sl.mw_base(abits)
    for i, v in enumerate(mem):
        c.mem[base + i] = v
    c.host_in[0] += s
    n = mw_items(exp, dw)

    def inputs(t, ch):
        return 8, pad_levels(ch.uio_out, ch.uio_oe, 0xFE)
    assert simulate(c, 600000, inputs, lambda ch: len(ch.host_out[0]) >= n), len(c.host_out[0])
    mw_replies([v for _, v in c.host_out[0]], exp, dw)
    assert [c.mem[base + i] for i in range(1 << abits)] == ref and not any(g.ovr for g in c.eng)


# ---------------------------------------------------------------- 8.9 serial-flash personality (spi_flash.s)
def fl_frame(ms, T, mode, tx, nr, t, bits=None, setup=None, hold=None, dual=False):
    nb = 8 * len(tx) + (4 if dual else 8) * nr
    all_bits = bits_of(tx, 8) + [0] * (nb - 8 * len(tx))
    if bits is not None and bits > nb:
        all_bits += [0] * (bits - nb)
    f = ms.add(Master(T, mode, all_bits, t, cs_setup=setup, cs_hold=hold, cut=bits))
    f.free = 8 * len(tx) - 1 if dual else None
    return f


def fl_run(T, ops, slot=0, mode=0, dual=0, size=128, phase=0.0, gap=150, setup=None, hold=None, seed=1, check=True,
           img=None, times=None):
    # ops: (tx bytes, read count[, bits[, CS hold]]) or ("wait", clk)
    r = random.Random(seed)
    tpp, tse = times or (max(2 * T, 80), max(4 * T, 160))    # us; test build: busy longer than a few frames
    img = img or prog("spi_flash", DUAL=dual, SIZE=size, TPP_US=tpp, TSE_US=tse, MODE12=int(mode in (1, 2)))
    c = boot(img, slot)
    base = sl.flash_base(size)
    data = [r.getrandbits(8) for _ in range(size)]
    c.mem[base:base + size] = sl.flash_words(data, size)
    ref = FlashRef(data, jedec=(0x42, 0x20, 6 + (size >> 7)), tpp=(tpp * 50 // 256) * 256.0,
                   tse=(tse * 50 // 256) * 256.0)
    guard = c.mem[base - 4:base]
    ms, t, exp = Masters(), c.cycle + 600 + phase, []
    for op in ops:
        if op[0] == "wait":
            t += op[1]
            continue
        if op[0] == "ready":
            t = max(t, ref.busy_until + 1500)
            continue
        tx, nr, bits, late = (list(op) + [None, None])[:4]       # late: extra CS hold, clk
        d = dual and tx[0] == 0x3B
        f = fl_frame(ms, T, mode, tx, nr, t, bits, setup, late if late else hold, d)
        want = ref.frame(tx, nr, f.cs_lo + 9 * T, f.cs_hi, bits)
        exp.append((f, tx, nr, want, d))
        t = f.cs_hi + gap

    def release(tt, f):
        if tt < f.cs_lo - 20:
            return True                                      # between frames: free until shortly before CS
        return f.free is not None and len(f.samp) > f.free and tt >= f.samp[f.free] + 1
    bd = Board([MasterDev(ms, release)])
    simulate(c, int(ms.end + 200 - c.cycle), bd.inputs)
    l2 = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 2 & 1, 1)
    l1 = changes(c, lambda uo, o, oe: pad_levels(o, oe) >> 1 & 1, 1)
    got = []
    for f, tx, nr, want, d in exp:
        a = f.sample(l2, 1)[8 * len(tx):]
        if d:
            b = f.sample(l1, 1)[8 * len(tx):]
            a = [x for pair in zip(a, b) for x in pair]
        got.append(words_of(a, 8)[:nr])
    mem = [c.mem[base + i] for i in range(size)]
    if check:
        for k, ((f, tx, nr, want, d), g) in enumerate(zip(exp, got)):
            w = [0xFF if x is None else x for x in want]
            assert g == w[:len(g)], (k, f.cs_lo, tx, g, w)
        assert mem == ref.mem, [(i, a, b) for i, (a, b) in enumerate(zip(mem, ref.mem)) if a != b][:6]
        assert c.mem[base - 4:base] == guard and not bd.fights and not any(g.ovr for g in c.eng), \
            (bd.fights[:3], [g.ovr for g in c.eng])
        assert not any(oe & 6 for x, uo, o, oe in c.pad_trace if x > ms.end + 40), "released"
    return c, got, exp, mem, ref


@pytest.mark.slow
@pytest.mark.parametrize("slot", [1])
def test_flash_program_and_erase_times_as_written(slot):
    # the default image: WIP still set within 20 us before the end of 0.7 ms / 45 ms, clear within 50 us after
    tpp, tse = 700 * 50, 45000 * 50
    d = [0x12, 0x34, 0x56]
    ops = [([0x06], 0), ([0x02, 0, 0, 0x21] + d, 0), ([0x05], 1), ("wait", tpp - 1700), ([0x05], 1), ("ready",),
           ([0x05], 1), ([0x03, 0, 0, 0x20], 6),
           ([0x06], 0), ([0x20, 0, 0, 0x22], 0), ([0x05], 1), ("wait", tse - 1700), ([0x05], 1), ("ready",),
           ([0x05], 1), ([0x03, 0, 0, 0x20], 6)]
    got, exp = fl_run(40, ops, slot, img=prog("spi_flash"), times=(700, 45000))[1:3]
    assert [got[k] for k in (2, 3, 4, 8, 9, 10)] == [[3], [3], [0], [3], [3], [0]], got
    for k, w, d in ((1, 3, tpp), (7, 9, tse)):
        at = [exp[j][0].cs_lo + 9 * 40 - exp[k][0].cs_hi - d for j in (w, w + 1)]
        assert -1000 <= at[0] < 0 < at[1] <= 2500, at


def fl_ops(seed=1, size=128, dual=False):
    r = random.Random(seed)
    a = r.randrange(size)
    d = [r.getrandbits(8) for _ in range(5)]
    long = [r.getrandbits(8) for _ in range(19)]
    ops = [([0x9F], 3), ([0x05], 2), ([0x03, 0, 0, a], 4), ([0x0B, 0, 0, size - 2, 0], 4),
           ([0x02, 0, 0, a] + d, 0), ("wait", 1500), ([0x05], 1),                     # refused: no WEL
           ([0x06], 0), ([0x05], 1),
           ([0x02, 0, 0, a] + d, 0), ([0x05], 1), ([0x03, 0, 0, a], 2),             # busy
           ([0x04], 0), ("ready",), ([0x05], 1), ([0x06], 0), ([0x20, 0, 0, a], 0), ([0x05], 1), ("ready",),
           ([0x05], 1), ([0x03, 0, 0, a], 6),
           ([0x06], 0), ([0x20, 0, 0, a], 0), ([0x05], 1), ("ready",), ([0x05], 1), ([0x0B, 0, 0, a, 0], 5),
           ([0x06], 0), ([0x02, 0, 0, 0x2C] + long, 0), ("ready",), ([0x05], 1), ([0x03, 0, 0, 0x20], 16),
           ([0x06], 0), ([0x04], 0), ([0x05], 1),
           ([0xAB], 2), ([0x03, 0, 0, 1], 1)]
    if dual:
        ops += [([0x3B, 0, 0, a, 0], 6), ([0x3B, 0, 0, size - 1, 0], 3), ([0x03, 0, 0, a], 2)]
    return ops


def fl_negative():
    return [([0x06], 0, 9), ([0x05], 1),                                            # 06 with a ninth clock
            ([0x06], 0), ([0x20, 0, 0, 0x40, 0], 0), ([0x05], 1),                     # 20 followed by a byte
            ([0x20, 0, 0, 0x40], 0, 31), ([0x05], 1),                               # cut address
            ([0x02, 0, 0, 0x10, 0x00, 0x00], 0, 45), ("wait", 1500), ([0x05], 1),    # cut data byte
            ([0x02, 0, 0, 0x10], 0), ([0x05], 1),                                   # no data byte
            ([0x03, 0, 0, 0x10], 4), ([0x03, 0, 0, 0x40], 2),
            ([0x02, 0, 0, 0x10, 0x00], 0), ("ready",), ([0x05], 1), ([0x03, 0, 0, 0x10], 2)]


@pytest.mark.parametrize("T,mode,slot,dual,size", [(64, 0, 0, 0, 128), (40, 3, 1, 0, 64), (50, 1, 2, 0, 128),
                                                   (64, 0, 3, 1, 128), (80, 3, 2, 1, 64), (100, 2, 0, 0, 128)])
def test_flash(T, mode, slot, dual, size):
    fl_run(T, fl_ops(T + slot, size, dual), slot, mode, dual, size, phase=slot / 4, seed=slot)


@pytest.mark.parametrize("slot", [0, 2])
def test_flash_refused(slot):
    c, got, exp, mem, ref = fl_run(48, fl_negative(), slot, phase=0.5)
    assert ref.mem[0x10] == 0 and ref.mem[0x40:0x44] != [0xFF] * 4


def fl_ok(T, slot, mode=0, dual=0, ops=None, phases=(0.0, 0.5), **kw):
    for ph in phases:
        try:
            fl_run(T, ops or fl_ops(3, 128, dual), slot, mode, dual, phase=ph, **kw)
        except AssertionError:
            return False
    return True


@pytest.mark.slow
def test_flash_rates_and_rule():
    # header: T 24 (DUAL build 29) with CS high 100, setup 8, hold 16 clk
    for slot in range(4):
        for mode in (0, 3):
            assert fl_ok(24, slot, mode, gap=100, setup=8, hold=16, phases=(0.25 * slot,)), (slot, mode)
        assert fl_ok(29, slot, 0, 1, gap=100, setup=8, hold=16, phases=(0.5,)), slot
    wrap = [([0x03, 0, 0, 126], 5), ([0x0B, 0, 0, 127, 0], 3), ([0x03, 0, 0, 125], 6)]
    for slot in range(4):
        for data in (1, 2, 3):
            assert fl_ok(31, slot, ops=wrap, seed=data, phases=(0.25 * slot, 0.9)), (slot, data)
    assert not all(fl_ok(27, s, ops=wrap, seed=d) for s in range(4) for d in (1, 2, 3))
    assert not fl_ok(20, 0, phases=(0.0,))
    assert not fl_ok(20, 0, 0, 1, phases=(0.0,))
    assert not fl_ok(32, 0, gap=36, phases=(0.0,))


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_flash_status_frame_across_the_end_of_busy(slot):
    # one long 05 frame: WIP | WEL, then 0, never a value with WEL set and WIP clear, switching at the end of busy
    ops = [([0x06], 0), ([0x02, 0, 0, 0x10, 0x55], 0), ([0x05], 30)]
    c, got, exp = fl_run(40, ops, slot, phase=slot / 4, check=False)[:3]
    v, f = got[-1], exp[-1][0]
    n = next(i for i, x in enumerate(v) if x == 0)
    assert 0 < n < 29 and all(x in (3, 1) for x in v[:n]) and v[n:] == [0] * (30 - n), v
    done = exp[1][0].cs_hi + 80 * 50 // 256 * 256                                    # TPP_US = 80
    assert -400 < f.cs_lo + 40 * 8 * (n + 1) - done < 1500, (n, f.cs_lo, done)      # + page write and buffer clear


def two_chips(a, b, n, until=None, pull=0xFF):
    # two chips on the same eight uio wires, same clock
    fights = []
    for _ in range(n):
        ea, eb = a.uio_oe, b.uio_oe
        if ea & eb & (a.uio_out ^ b.uio_out):
            fights.append(a.cycle)
        lv = pull & ~ea & ~eb & 0xFF | a.uio_out & ea | b.uio_out & eb
        a.step(0x08, lv)
        b.step(0x08, lv)
        if until and until():
            break
    return fights


@pytest.mark.parametrize("slot", [0, 2])
def test_dual_input_received_by_the_monitor(slot):
    # dual-input target side: spi_mon.s (two lanes, two engines) on one chip takes the A2 writes of spi_hd.s DUAL = 1
    import spi_layers as sl
    from jspe_asm import assemble
    from harness import PROG
    sys.path.insert(0, os.path.join(ROOT, "host"))
    import monitor
    m = boot(prog("spi_mon"), slot)
    h = boot(assemble([os.path.join(PROG, "spi_hd.s"), os.path.join(PROG, "spi_dsmp.s")],
                      {"DUAL": "1", "BIT": "16", "SMP": "9", "DBIT": "16", "CSDLY": "60"}), (slot + 1) % 4)
    r = random.Random(slot)
    writes = [(r.randrange(1 << 24), [r.getrandbits(8) for _ in range(n)]) for n in (2, 8, 40)]
    two_chips(m, h, 800)
    for a, data in writes:
        h.host_in[0] += sl.dual_program(a, data)
    assert not two_chips(m, h, 12000)
    frames = monitor.spi(monitor.iss_entries(m, 0), monitor.iss_entries(m, 1))
    got = [sl.dual_received(f["mosi"], f["miso"], 4) for f in frames if not (f["partial"] or f["lost"])]
    assert got == [([0xA2, a >> 16, a >> 8 & 255, a & 255], data) for a, data in writes], got
    assert not any(oe for t, uo, o, oe in m.pad_trace if t > m.t_run + 5) and not any(g.ovr for g in m.eng)


def test_flash_dual_io_read_is_not_answered():
    # BB (address on two lines) is not decoded by spi_flash.s DUAL = 1: ignored, nothing driven
    ops = [([0xBB, 0, 0, 0], 4), ([0x9F], 3)]
    c, got = fl_run(40, ops, 1, dual=1, check=False)[:2]
    assert got == [[0xFF] * 4, [0x42, 0x20, 7]], got


@pytest.mark.parametrize("slot", [0, 1, 3])
def test_flash_dual_against_the_dual_controller(slot):
    # spi_flash.s DUAL = 1 on one chip, spi_hd.s DUAL = 1 + spi_dsmp.s on another: ID, 03, 3B, no line fought over
    import spi_layers as sl
    from jspe_asm import assemble
    from harness import PROG
    f = boot(prog("spi_flash", DUAL=1), slot)
    h = boot(assemble([os.path.join(PROG, "spi_hd.s"), os.path.join(PROG, "spi_dsmp.s")],
                      {"DUAL": "1", "BIT": "32", "SMP": "16", "CSDLY": "120"}), (slot + 1) % 4)
    r = random.Random(slot)
    data = [r.getrandbits(8) for _ in range(128)]
    base = sl.flash_base()
    f.mem[base:base + 128] = sl.flash_words(data)
    two_chips(f, h, 800)

    def run(stream, n0, n1):
        k0, k1 = len(h.host_out[0]), len(h.host_out[1])
        h.host_in[0] += stream
        done = lambda: len(h.host_out[0]) >= k0 + n0 and len(h.host_out[1]) >= k1 + n1
        fights = two_chips(f, h, 40000, done)
        fights += two_chips(f, h, 600)
        assert done() and not fights, fights[:3]
        return h.host_bytes(0)[k0:], h.host_bytes(1)[k1:]
    assert run(sl.hd_transfer([0x9F], 3, dual=[]), 3, 3)[0] == [0x42, 0x20, 7]
    assert run(sl.hd_transfer([0x03, 0, 0, 9], 4, dual=[]), 4, 4)[0] == data[9:13]
    assert sl.dual_join(*run(sl.dual_read(0x7A, 12), 6, 6)) == [data[(0x7A + k) % 128] for k in range(12)]
    assert not any(g.ovr for c in (f, h) for g in c.eng)


@pytest.mark.parametrize("slot,cut", [(0, 40), (1, 48), (3, 56)])
def test_flash_program_cut_on_a_byte_boundary(slot, cut):
    # CS rises on a byte boundary before the last data byte the master had: the bytes clocked in are programmed
    ops = [([0x06], 0), ([0x20, 0, 0, 0], 0), ("ready",), ([0x06], 0),
           ([0x02, 0, 0, 0x08, 0x5A, 0x3C, 0x0F, 0xF0], 0, cut), ("ready",), ([0x05], 1), ([0x03, 0, 0, 0x08], 5)]
    c, got = fl_run(40, ops, slot, phase=0.2 * slot)[:2]
    assert got[-1][:(cut - 32) // 8 + 1] == [0x5A, 0x3C, 0x0F, 0xF0][:(cut - 32) // 8] + [0xFF], got[-1]


@pytest.mark.parametrize("slot,clocks", [(0, 40), (1, 2), (2, 9)])
def test_flash_write_enable_while_busy_stays_ignored(slot, clocks):
    # 06 received while busy, the select held past the end of the busy time: no write enable, whatever the clock count
    held = ([0x06] + [0] * clocks, 0) if clocks < 40 else ([0x06], clocks)
    ops = [([0x06], 0), ([0x02, 0, 0, 0x10, 0x55], 0), held + (None, 12000), ([0x05], 1),
           ([0x06], 0), ([0x20, 0, 0, 0], 0), ([0x9F], 3, None, 12000), ([0x05], 1)]
    fl_run(40, ops, slot, phase=0.3 * slot)


@pytest.mark.parametrize("slot", [0, 2])
def test_flash_select_without_clocks(slot):
    # a CS pulse with no SCK edge changes nothing, at start and with a 0x06 data byte left in the shifter
    empty = ([0x00], 0, 0)
    ops = [empty, ([0x05], 1), ([0x06], 0), ([0x20, 0, 0, 0], 0), ("ready",), ([0x06], 0),
           ([0x02, 0, 0, 0x10, 0x06], 0), ("ready",), ([0x05], 1), ([0x03, 0, 0, 0x0F], 1), empty, ([0x05], 1)]
    fl_run(40, ops, slot, phase=0.3 * slot)


@pytest.mark.parametrize("slot", [0, 1])
def test_flash_with_controller(slot):
    # spi_ctrl.s (E2, 2.08 MHz) with the host helpers against spi_flash.s (E0 / E1) on the same pads
    from jspe_asm import assemble
    from harness import PROG
    img = assemble([os.path.join(PROG, "spi_flash.s"), os.path.join(PROG, "spi_ctrl.s")],
                   {"TPP_US": "100", "TSE_US": "200", "spi_ctrl.s:ENG": "2", "spi_ctrl.s:ORG": "200",
                    "spi_ctrl.s:BIT": "24", "spi_ctrl.s:SMP": "12", "spi_ctrl.s:CSDLY": "120"})
    c = boot(img, slot)
    base = sl.flash_base()
    data = list(range(128))
    c.mem[base:base + 128] = sl.flash_words(data)

    def run(stream, n):
        k = len(c.host_out[2])
        c.host_in[2] += stream
        assert simulate(c, 60000, lambda t, ch: (8, pad_levels(ch.uio_out, ch.uio_oe)),
                        lambda ch: len(ch.host_out[2]) >= k + n)
        simulate(c, 300, lambda t, ch: (8, pad_levels(ch.uio_out, ch.uio_oe)))
        return c.host_bytes(2)[k:]
    simulate(c, 600)
    assert run(sl.flash_jedec(), 4)[1:] == [0x42, 0x20, 7]
    assert run(sl.flash_read(10, 4), 8)[4:] == data[10:14]
    run(sl.flash_erase(0x20), 5)
    assert run(sl.flash_status(), 2)[1] == 3
    simulate(c, 14000)
    assert run(sl.flash_status(), 2)[1] == 0
    run(sl.flash_program(0x2E, [0xA5, 0x5A, 0x0F, 0xF0]), 9)
    simulate(c, 8000)
    assert run(sl.flash_read(0x20, 16, fast=True), 21)[5:] == [0x0F, 0xF0] + [0xFF] * 12 + [0xA5, 0x5A]
    assert not any(g.ovr for g in c.eng)


# ---------------------------------------------------------------- T5 scenarios (test_bounds.py)
def t5_3wtns(img, ph, pp):
    return ns_run(32, [(0x03, 2), (0x0F, 3)], ph, phase=pp * 0.25, dw=12, gap=40, img=img)


def t5_3wt(img, ph, pp):
    r = twt_run(32, 0, [(0x03, [0x5A], 0), (0x83, [], 2)], ph, phase=pp * 0.25, gap=40, img=img)
    twt_check(r, r[1])
    return r[0]


def t5_mwt(img, ph, pp):
    ops = [("ewen",), ("write", 3, 0x1234, "nopoll"), ("wait", 2600), ("read", 3, 1)]
    c, ms, got, exp, mem, ref = mwt_run(32, ops, ph, phase=pp * 0.25, check=False, img=img)
    assert mem == ref and got[-1] == exp[-1][1], (got, exp[-1][1])
    return c


def t5_flash(img, ph, pp):
    ops = [([0x9F], 1), ([0x03, 0, 0, 9], 1), ([0x06], 0), ([0x05], 1)]
    return fl_run(32, ops, ph, phase=pp * 0.25, img=img, check=True)[0]


# ---------------------------------------------------------------- T6 stress (test_sweep.py): rates far outside headers
SPI8 = ("spi_chain", "spi_wtgt", "spi_hd", "spi_dsmp", "spi_3wt", "spi_mw", "spi_mwt", "spi_ssi", "spi_ssit",
        "spi_flash")


def flags_run(c, inputs, n, r, bits, p=0.01):
    for _ in range(n):
        if r.random() < p:
            c.sig ^= 1 << r.choice(bits)
        simulate(c, 1, inputs)
    return c


def spi_stress(name, img, ph, r):
    d = img.defs
    if name == "spi_mwt":
        T = r.choice((6, 12, 26, 60))
        gap = r.choice((4, 30, 90))
        if ph == 0:
            T, gap = 30, 1500                                   # programming ends while deselected
        return mwt_run(T, mwt_ops(d.get("ABITS", 6), d.get("DW", 16), r.randrange(99))[:12], ph, phase=r.random(),
                       gap=gap, twr=d.get("TWR_US", 40), check=False, img=img, abits=d.get("ABITS", 6),
                       dw=d.get("DW", 16))[0]
    if name == "spi_3wt" and d.get("NSM"):
        return ns_run(r.choice((4, 10, 27, 60)), ns_script(r.randrange(99), n=4), ph, phase=r.random(),
                      gap=r.choice((6, 30)), setup=r.choice((2, 25)), dw=d.get("DW", 8), img=img, check=False)
    if name == "spi_3wt":
        return twt_run(r.choice((4, 10, 27, 60)), 0, twt_script(r.randrange(99), n=4), ph, phase=r.random(),
                       gap=r.choice((6, 30)), setup=r.choice((2, 25)), img=img)[0]
    if name == "spi_flash":
        ops = fl_ops(r.randrange(99), 128, d.get("DUAL", 0)) + fl_negative()
        T = r.choice((6, 14, 24, 40))
        if ph == 0 and d.get("DUAL", 0):
            ops, T = [([0x3B, 0, 0, r.randrange(128), 0], 6), ([0x3B, 0, 0, 127, 0], 3)] * 2, 40
        return fl_run(T, ops[:20] if r.random() < 0.5 else ops[-18:], ph, 0, d.get("DUAL", 0), phase=r.random(),
                      gap=r.choice((8, 120)), setup=r.choice((3, 30)), hold=r.choice((2, 30)), check=False, img=img)[0]
    c = boot(img, ph)
    e = sorted(img.engines)[0]
    wl = d.get("WL", 8)
    if name == "spi_ctrl":                                      # NCS options: every chip select, short transfers
        for k in range(12):
            n = r.randint(1, 2)
            c.host_in[e] += [k % d["NCS"] if k < 8 else r.randrange(6), n] + wbytes([r.getrandbits(wl) for _ in range(n)], wl)
        simulate(c, 12000, Board([]).inputs)
        return c
    if name in ("spi_chain", "spi_wtgt"):
        n = d.get("BITS", 3 * wl if name == "spi_chain" else 32)
        ms, t = Masters(active=d.get("CSHI", 0)), c.cycle + 60
        c.host_in[e] += [r.getrandbits(8) for _ in range(40)]
        for k in range(12):
            T = r.choice((4, 10, 16, 60))
            f = ms.add(Master(T, 3 * d.get("MODE12", 0) & 1, [r.getrandbits(1) for _ in range(n * r.choice((1, 2)))],
                              t, cs_setup=r.choice((3, 30, 80)), cut=r.choice((None, None, 5, n - 1))))
            t = f.cs_hi + r.choice((8, 40, 100))
        simulate(c, int(ms.end + 100 - c.cycle), Board([MasterDev(ms)]).inputs)
        return c
    if name == "spi_hd":
        dual = d.get("DUAL", 0)
        for _ in range(10):
            w = [r.getrandbits(8) for _ in range(r.randint(1, 3))]
            c.host_in[e] += sl.hd_transfer(w, r.choice((0, 2, 4)), wl,
                                           [r.getrandbits(8) for _ in range(r.randint(0, 3))] if dual else None)
        bd = Board([ThreeWireDev(0, {}, wl)])
        return flags_run(c, bd.inputs, 14000, r, (2, 3))
    if name == "spi_dsmp":
        st = {"v": 0xFF}

        def inputs(t, ch):
            if r.random() < 0.2:
                st["v"] ^= 1 << r.choice((3, 3, 3, 2, 2, 0))
            if r.random() < 0.002:
                st["v"] |= 1
            elif r.random() < 0.01:
                st["v"] &= ~1
            return 8, st["v"]
        return flags_run(c, inputs, 12000, r, (2,), 0.004)
    if name == "spi_mw":
        nsm, dw = d.get("NSM", 0), d.get("DW", 16)
        if nsm:
            dev = NsDev(lambda ctl: [r.getrandbits(dw)] * 3 if ctl & 1 else None, dw)
            for _ in range(8):
                c.host_in[e] += sl.mw_xfer(r.getrandbits(8), [r.getrandbits(dw)] * r.choice((0, 2)), r.choice((0, 2)), dw)
        else:
            dev = Eeprom93(twp=r.choice((50, 3000, 1e7)))
            c.host_in[e] += mw_session(seed=r.randrange(99))[0]
        simulate(c, 40000, Board([dev], 0xFF if nsm else 0xFE).inputs)
        return c
    if name == "spi_ssi":
        for _ in range(10):
            n = r.randint(1, 4)
            c.host_in[e] += [n] + wbytes([r.getrandbits(wl) for _ in range(n)], wl)
        simulate(c, 12000, Board([SsiSlave(wl)]).inputs)
        return c
    if name == "spi_ssit":                                      # host stalls and TX bytes one at a time
        m = SsiMaster(r.choice((4, 8, 12, 33, 60)), wl, ssit_groups(r.randrange(99), wl) * 3, c.cycle + 80,
                      r.choice((20, 200)), r.choice((0, 3)), r.choice((0.6, 1.0)))
        bd, p = Board([m]), r.choice((0.0005, 0.005, 0.05))

        def inputs(t, ch):
            ch.tx_block[e] = r.random() >= p                    # one byte now and then: odd FIFO levels
            if r.random() < p and len(ch.host_in[e]) < 4:
                ch.host_in[e] += [r.getrandbits(8) for _ in range(r.choice((1, 1, 2, 3)))]
            return bd.inputs(t, ch)
        simulate(c, min(30000, int(m.end - c.cycle + 80)), inputs)
        return c
    raise ValueError(name)


# ---------------------------------------------------------------- RND2 cases (test_rnd.py)
def rnd_chain(r):
    wl, mode, T = r.choice((8, 8, 5, 12, 16)), r.randrange(4), r.choice((10, 12, 16, 25, 60))
    cshi, status = int(r.random() < 0.25), r.getrandbits(wl)
    frames = [([r.getrandbits(wl) for _ in range(r.randint(1, 4))], r.getrandbits(wl) if r.random() < 0.4 else None)
              for _ in range(r.randint(2, 6))]
    c, ms, bd, got = chain_dev_run(T, mode, frames, r.randrange(4), wl, cshi, status, r.random(),
                                   r.choice((80, 150)), setup=r.choice((20, 25, 60)), hold=r.choice((None, 8, 30)))
    out, host = chain_expect(frames, wl, status)
    assert got == out and chain_host([v for _, v in c.host_out[0]], wl) == host
    assert not bd.fights and c.eng[0].ovr == 0


def rnd_wtgt(r):
    bits, mode, T = r.choice((24, 32)), r.randrange(4), r.choice((12, 14, 20, 33, 64))
    fr = wtgt_frames(r.getrandbits(16), bits, short=r.random() < 0.5)
    c, ms, bd, got, resp = wtgt_run(T, mode, fr, r.randrange(4), bits, int(r.random() < 0.25), r.random(),
                                    r.choice((120, 200)), r.choice((30, 60)), r.choice((None, 8, 40)))
    wtgt_check(c, fr, got, resp, bits)
    assert not bd.fights and c.eng[0].ovr == 0


def rnd_hd(r):
    wl, mode = r.choice((8, 8, 9, 12, 16)), r.randrange(4)
    bit, smp = r.choice(((8, 6), (12, 8), (16, 10), (50, 25)))
    hd_run(mode, hd_script(r.getrandbits(16), wl, r.randint(3, 7)), r.randrange(4), wl, r.choice((0, 0, 1, 3)),
           int(r.random() < 0.25), int(r.random() < 0.25), bit, smp, 0.5 + 2 * r.random())


def rnd_dual(r):
    ops = []
    for _ in range(r.randint(2, 6)):
        k = r.choice(("3B", "3B", "BB", "A2"))
        a = r.randrange(256)
        ops.append((k, a, [r.getrandbits(8) for _ in range(r.randint(1, 6))] if k == "A2" else 2 * r.randint(1, 6)))
    dbit, dsmp = r.choice(((16, 9), (20, 12), (40, 20)))
    dual_run(r.randrange(4), ops, r.randrange(4), 8, 6, dbit, dsmp, 0.5 + 2 * r.random(), seed=r.getrandbits(16))


def fl_random(r, size, dual):
    ops = [([0x9F], 3)]
    for _ in range(r.randint(5, 12)):
        k = r.choice(("read", "fast", "pp", "pp", "se", "refused", "dis", "stat", "empty") +
                     (("dual", "dual") if dual else ()))
        a = r.randrange(size)
        if k == "read":
            ops.append(([0x03, 0, 0, a], r.randint(1, 6)))
        elif k == "fast":
            ops.append(([0x0B, 0, 0, a, 0], r.randint(1, 6)))
        elif k == "dual":
            ops.append(([0x3B, 0, 0, a, 0], r.randint(1, 8)))
        elif k in ("pp", "se"):
            body = [0x02, 0, 0, a] + [r.getrandbits(8) for _ in range(r.randint(1, 20))] if k == "pp" else [0x20, 0, 0, a]
            ops += [([0x06], 0), (body, 0), ([0x05], 1)]
            if r.random() < 0.4:
                ops.append(([r.choice((0x06, 0x04))], 0))                # while busy: ignored
            ops += [("ready",), ([0x05], 1), ([0x03, 0, 0, a & ~15], r.randint(4, 8))]
        elif k == "refused":
            ops += [([0x02, 0, 0, a, r.getrandbits(8)], 0), ("wait", 1500), ([0x03, 0, 0, a], 2)]
        elif k == "empty":
            ops += [([0x00], 0, 0), ([0x05], 1)]
        elif k == "dis":
            ops += [([0x06], 0), ([0x04], 0), ([0x20, 0, 0, a], 0), ([0x05], 1)]
        else:
            ops += [([0x05], r.randint(1, 3))]
    return ops
