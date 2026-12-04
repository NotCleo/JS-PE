# SPI options (docs/spec/programs/spi_options_design.md, PROTOCOL_MATRIX 10 family 8) against the reference models
# in spi_models.py: several configurations and slot phases per program, error and negative cases, rates by data.
import os
import random
import sys

import pytest
from harness import ROOT, prog, boot, simulate, changes
from models import SpiController, spi_ctrl_check, pad_levels, level_at
from spi_models import Board, SpiDev, ChainDev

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


def test_ncs4_unused_number():
    # NCS = 4: numbers above 3 select nothing; the next transfer is correct
    xf = [(7, 2), (3, 2), (255, 1), (0, 1)]
    c, bd, devs, out, resp, pull = ncs_run(4, 0, xf, 1)
    ncs_check(c, bd, devs, xf, out, resp, pull, 0)


def test_ncs4_slow_pullup_rise():
    # the released CS needs its pull-up; without one (pads released = low) every CS would stay selected
    c, bd, devs, out, resp, pull = ncs_run(4, 0, [(1, 2)], 0)
    bits = [changes(c, lambda uo, o, oe, k=k: (o >> k & 1) if oe >> k & 1 else 2, 2) for k in CS_PINS[4]]
    assert all(v in (0, 2) for ch in bits for t, v in ch), "an open-drain CS pad drove high"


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
