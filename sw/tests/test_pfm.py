# MODE pfm = 1 (docs/spec/prefetch.md): requests from start-of-clock state, BT buffer, registered watcher cells.
# Same results as pfm = 0; a taken jump whose target is in BT arms it 1 clk after the fire at every slot phase;
# without BT the redirect is requested 1 clk late; MODE writes are refused while an engine runs
import pytest

from harness import boot, simulate
from jspe_asm import assemble_text

HEAD = ".engine 0\n.entry go\n.code\n.org 20\n"

LOOP = HEAD + """go:     li    R0, #9
        mov   P, R0
        tsync
lp:     @tick : jlo p0, lp
"""

CALC = HEAD + """go:     li    R0, #0
        li    R1, #12
        li    R2, #200
lp:     call  sub
        st    R0, [R2]
        add   R2, #1
        add   R1, #-1
        jnz   lp
        ld    R1, [R2]
        halt
sub:    add   R0, #3
        ret
"""


def run(src, pfm, n, phase=0, smap=None):
    img = assemble_text(src)
    if smap is not None:
        img.slotmap = smap
    c = boot(img, phase=phase)
    c.mode = pfm
    simulate(c, n)
    return c


def target_lat(c, pc_jump, pc_tgt):
    e = c.eng[0]
    arms = sorted(t for t, pc, _ in e.arms if pc == pc_tgt)
    out = []
    for f, pc, _, name, _ in e.fires:
        if pc == pc_jump:
            nxt = [t for t in arms if t > f]
            if nxt:
                out.append(nxt[0] - f)
    return out


@pytest.mark.parametrize("phase", range(4))
def test_pfm_bt_hit_arms_target_next_clock(phase):
    lat0 = target_lat(run(LOOP, 0, 400, phase), 23, 23)
    lat1 = target_lat(run(LOOP, 1, 400, phase), 23, 23)
    assert len(lat1) >= 30 and set(lat1[1:]) == {1}, lat1[:8]       # the first fire comes before BT is read
    assert len(lat0) >= 30 and max(lat0) >= 1


@pytest.mark.parametrize("phase", range(4))
def test_pfm_same_results_redirect_one_clk_later(phase):
    c0, c1 = run(CALC, 0, 3000, phase), run(CALC, 1, 3000, phase)
    for c in (c0, c1):
        assert c.eng[0].halted and not c.eng[0].trap
        assert [c.mem[200 + k] for k in range(12)] == [3 * (k + 1) for k in range(12)]
    assert c0.eng[0].R == c1.eng[0].R
    # with every slot its own (map 0x00), a call that fires as it arms (no BT yet) reaches its target 1 clk later
    l0 = target_lat(run(CALC, 0, 3000, phase, smap=0x00), 23, 30)
    l1 = target_lat(run(CALC, 1, 3000, phase, smap=0x00), 23, 30)
    assert l0 and l1 and set(l1) == {max(l0) + 1}, (l0, l1)


def test_pfm_mode_write_refused_while_running():
    c = boot(assemble_text(LOOP))
    simulate(c, 20)
    assert c.eng[0].run
    c.link.wrreg(0x07, 1)
    c.step(0x08, 0)
    assert c.mode == 0 and c.link.rdreg(0x07) == 0
