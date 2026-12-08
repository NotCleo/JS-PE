# T5 (D054): assembler bound >= ISS-measured arming time for every .deadline path,
# slot maps 0xE4, 0x00, 0x44, 0x24 x 4 slot phases x 4 partner phases.
import os
import pytest
from harness import PROG, assemble_text, boot, simulate, deadline_delays, record, arm_steps
from jspe_asm import slot_gap, slot_chain, slot_lead
from models import UartSender, ManchesterSender
from test_first import run_spi_tgt

MAPS = (0xE4, 0x00, 0x44, 0x24)
PH = (0, 1, 2, 3)


def build(name, m, **defs):
    # the slot map is a source directive: append it so the bound is computed for this map
    src = open(os.path.join(PROG, name + ".s")).read()
    src += "\n.slots %s\n" % ", ".join(str((m >> (2 * s)) & 3) for s in range(4))
    return assemble_text(src, {k: str(v) for k, v in defs.items()}, name=os.path.join(PROG, name + ".s"))


def sc_uart_rx(img, ph, pp, eng):
    c = boot(img, ph)
    data = [0x55, 0x00, 0xFF, 0xA3, 0x3C] * 2
    s = UartSender(15, data, t0=c.cycle + 20 + pp * 0.25)
    simulate(c, int(s.end) + 60, lambda t, ch: (s.level(t) << 7 | 8, 0))
    assert c.host_bytes(eng) == data
    return c


def sc_uart_tx(img, ph, pp, eng):
    c = boot(img, ph)
    simulate(c, 30 + pp)
    data = [0x55, 0xA3, 0x00, 0xFF, 0x81]
    c.host_in[eng] += data
    simulate(c, 11 * 10 * (len(data) + 2))
    return c


def sc_spi_tgt(img, ph, pp, eng):
    c, ctrls, got, _ = run_spi_tgt(img, 25, [0, 1, 3], 3, ph, phase=pp * 0.25)
    tab = [0x00A5, 0x005A, 1, 2, 3, 4, 5, 6]
    assert got == [[0] + tab[cm:cm + 3] for cm in (0, 1, 3)]
    return c


def sc_ws2812(img, ph, pp, eng):
    c = boot(img, ph)
    simulate(c, 30 + pp)
    c.host_in[eng] += [0x00, 0xFF, 0x5A, 0x81]
    simulate(c, 63 * 8 * 5)
    return c


def sc_manchester(bit):
    def sc(img, ph, pp, eng, et=0, er=1):
        c = boot(img, ph)
        simulate(c, 30)
        payload = [0x55, 0x55, 0xD5, 0x12, 0xA5]
        s = ManchesterSender(bit, payload, t0=c.cycle + 30 + pp * 0.25)
        c.host_in[et] += [0x55, 0xD5, 0x3C]
        simulate(c, int(s.end) + 6 * bit, lambda t, ch: (s.level(t) << 4 | 8, 0))
        if er is not None:
            assert c.host_bytes(er) == payload[3:]
        return c
    return sc


def sc_jtag_ctrl(img, ph, pp, eng):
    from test_jtag import scenario
    return scenario(img, ph, pp)


def sc_swd_host(img, ph, pp, eng):
    from test_swd import scenario
    return scenario(img, ph, pp)


def sc_ps2_dev(img, ph, pp, eng):
    from test_ps2 import dev_scenario
    return dev_scenario(img, ph, pp)


def sc_ps2_host(img, ph, pp, eng):
    from test_ps2 import host_scenario
    return host_scenario(img, ph, pp)


def sc_swo_man(img, ph, pp, eng):
    from test_swo import man_scenario
    return man_scenario(img, ph, pp)


def sc_lp_tx(img, ph, pp, eng):
    from test_lp import tx_scenario
    return tx_scenario(img, ph, pp)


def sc_mdio_ctrl(img, ph, pp, eng):
    from test_mdio import ctrl_scenario
    return ctrl_scenario(img, ph, pp)


def sc_mdio_phy(img, ph, pp, eng):
    from test_mdio import phy_scenario
    return phy_scenario(img, ph, pp)


def sc_spi(name):
    def sc(img, ph, pp, eng):
        import test_spi_family as f
        return getattr(f, "t5_" + name)(img, ph, pp)
    return sc


def sc_extra(name):
    def sc(img, ph, pp, eng):
        import random
        from extras_sweep import run
        return run(name, img, ph, random.Random(4 * ph + pp))
    return sc


def sc_f11(name):
    def sc(img, ph, pp, eng):
        import random
        from f11_sweep import RUNS
        return RUNS[name](img, ph, random.Random(4 * ph + pp))
    return sc


def sc_cec(img, ph, pp, eng):
    import random
    from extras_sweep import run_cec_init
    return run_cec_init(img, ph, random.Random(4 * ph + pp), 6000)     # two blocks: both deadlines


def sc_family(name):
    def sc(img, ph, pp, eng):
        from test_uart_family import t5
        return t5(name)(img, ph, pp, eng)
    return sc


CASES = [("uart_rx", {"BIT": 15}, sc_uart_rx, "ENG"), ("uart_tx", {"BIT": 11}, sc_uart_tx, "ENG"),
         ("spi_tgt", {}, sc_spi_tgt, "ENG"), ("ws2812", {}, sc_ws2812, "ENG"),
         ("manchester", {"BIT": 50}, sc_manchester(50), None), ("manchester", {"BIT": 22}, sc_manchester(22), None),
         ("jtag_ctrl", {}, sc_jtag_ctrl, "ENG"), ("swd_host", {}, sc_swd_host, "ENG"),
         ("ps2_dev", {"HALF": 40, "IDLE": 40}, sc_ps2_dev, "ENG"),
         ("ps2_host", {"TBIT": 10, "TDSU": 1, "TFIRST": 50}, sc_ps2_host, "ENG"),
         ("lp_tx", {"TP": 100, "PW": 3, "NTICK": 36}, sc_lp_tx, "ENG"), ("swo_man", {"BIT": 17}, sc_swo_man, "ENG"),
         ("mdio_ctrl", {}, sc_mdio_ctrl, "ENG"), ("mdio_ctrl", {"BIT": 6, "SMP": 3}, sc_mdio_ctrl, "ENG"),
         ("mdio_phy", {}, sc_mdio_phy, "ENG"), ("mdio_phy", {"C45": 1}, sc_mdio_phy, "ENG"),
         ("uart_frm", {"BIT": 50, "FRAC": 0}, sc_family("uart_frm"), "ENG"),
         ("uart_brk", {"BIT": 40, "FRAC": 0}, sc_family("uart_brk"), "ENG"),
         ("uart_md", {}, sc_family("uart_md"), "ENG"),
         ("uart_maj", {"BAUD": 500000}, sc_family("uart_maj"), "ENG"),
         ("irda_tx", {"BAUD": 1562500}, sc_family("irda_tx"), "ENG"),
         ("spi_3wt", {}, sc_spi("3wt"), "ENG"), ("spi_3wt", {"NSM": 1, "DW": 12}, sc_spi("3wtns"), "ENG"),
         ("spi_mwt", {"TWR_US": 40}, sc_spi("mwt"), "ENG"),
         ("spi_flash", {"TPP_US": 128, "TSE_US": 256}, sc_spi("flash"), "ENG"),
         ("onewire", {}, sc_extra("onewire"), "ENG"), ("onewire_dev", {"CLK_HZ": 1000000}, sc_extra("onewire_dev"), "ENG"),
         ("dht", {"CLK_HZ": 1000000}, sc_extra("dht"), "ENG"), ("dht_dev", {"CLK_HZ": 1000000}, sc_extra("dht_dev"), "ENG"),
         ("dshot", {}, sc_extra("dshot"), "ENG"), ("ws2812", {"QUAD": 1}, sc_ws2812, "ENG"),
         ("pwm", {}, sc_extra("pwm"), "ENG"),
         ("cec_init", {"CLK_HZ": 60000, "PRE": 0}, sc_cec, "ENG"),
         ("stepdir", {"PRE": 0, "PULSE_NS": 1000}, sc_f11("stepdir"), "ENG"),
         ("ssi", {"HALF": 18}, sc_f11("ssi"), "ENG"),
         ("swim", {"H1US": 20, "TOUS": 40}, sc_f11("swim_t5"), "ENG"),
         ("swim", {"H1US": 20, "TOUS": 40, "HS": 1}, sc_f11("swim_hs_t5"), "ENG")]


@pytest.mark.parametrize("name,defs,sc,engdef", CASES, ids=[c[0] + str(c[1].get("BIT", "")) for c in CASES])
def test_t5_bound_covers_measured(name, defs, sc, engdef):
    rows, bad = [], []
    for m in MAPS:
        if engdef:
            runs = [(build(name, m, **dict(defs, **{engdef: 0})), 0, {})]
        elif m == 0x00:                                # one engine has slots: measure TX and RX in turn
            runs = [(build(name, m, ENG_TX=0, ENG_RX=1, **defs), 0, {"et": 0, "er": None}),
                    (build(name, m, ENG_TX=1, ENG_RX=0, **defs), 0, {"et": 1, "er": 0})]
        else:
            runs = [(build(name, m, **defs), 0, {})]
        for img, eng, kw in runs:
            live = {0x00: {0}}.get(m)
            chips = [sc(img, ph, pp, eng, **kw) for ph in PH for pp in PH]
            for d in img.deadlines:
                if live is not None and d["engine"] not in live:
                    continue
                ms = [x for c in chips for x in deadline_delays(c, d)]
                ok = bool(ms) and max(ms) <= d["bound"]
                rows.append((m, d["line"], d["bound"], max(ms) if ms else None))
                if not ok:
                    bad.append(rows[-1])
    record("T5 %s %s: bound >= measured, 4 maps x 16 phases" % (name, defs), not bad,
           " ".join("%02X:L%d %s/%s" % r for r in rows))
    assert not bad, bad


# ---------------------------------------------------------------- first step on every slot map (D294, D297)
# path between two guards; {N} next guard, {M} {F} local labels. A jmp successor is the D294 case.
PATHS = {"ft": ["nop"], "jmp": ["jmp {N}"], "jmp_nop": ["jmp {M}", "{M}: nop", "jmp {N}"],
         "jmp_ld": ["jmp {M}", "{M}: ld R1, [R2]", "jmp {N}"], "jmp_jmp": ["jmp {M}", "{M}: jmp {N}"],
         "st": ["st R1, [R2]", "jmp {N}"], "jz": ["cmp R0, #7", "jz {N}", "jmp {N}"],
         "call": ["call {F}", "jmp {N}", "{F}: ret"]}


def step_src(m, path, gtake, pads=False):
    # every engine with slots: rise/fall guards on ui_in[7] (a taken guarded jhi/jlo when gtake), path between them;
    # gtake 2 / 3: G's (never executed) fall-through is a chain of 1 / 2 jmp (each fold delays the pfm BT read);
    # pads: the guards drive p1 on uo 0/1/2/6 (RTL lockstep shows every firing clock)
    out = []
    for e in [e for e in range(4) if slot_gap(m, e) is not None]:
        lab = lambda x: "%s%d" % (x, e)                                 # noqa: E731
        out += [".engine %d" % e, ".init", "li R0, #7", "wcfg BIND01, R0", "li R1, #0", "li R2, #500",
                ".entry " + lab("a"),
                ".code", ".org %d" % (5 + 120 * e)] + ([".pad uo%d, p1" % (0, 1, 2, 6)[e]] if pads else [])
        for g, nxt, edge, jop in (("a", "b", "rise", "jhi"), ("b", "a", "fall", "jlo")):
            body = [x.replace("{N}", lab(nxt)).replace("{M}", lab("m" + g)).replace("{F}", lab("f" + g))
                    for x in PATHS[path]]
            if gtake:
                fall = ["nop"] if gtake == 1 else \
                    ["jmp " + lab("u" + g)] + (["%s: jmp %s" % (lab("u" + g), lab("v" + g)), lab("v" + g) + ": nop"]
                                               if gtake == 3 else [lab("u" + g) + ": nop"])
                out += ["%s: @%s p0 : %s p0, %s" % (lab(g), edge, jop, lab("t" + g))] + fall + [lab("t" + g) + ":"]
            else:
                out += ["%s: @%s p0 : %s" % (lab(g), edge, ("p1 <- %d" % (g == "a")) if pads else "nop")]
            out += body
        out += ["jmp " + lab("a")]
    out += [".slots %s" % ", ".join(str((m >> (2 * s)) & 3) for s in range(4))]
    return "\n".join(out)


def toggles():
    # each spacing d after a long settle at every slot phase: the guard fires at every wait 0..13 in every phase
    t, out = 40, []
    for d in range(1, 15):
        for p in range(4):
            t += 24 + p
            out.append(t)
            t += d
            out.append(t)
    return out, t + 40


def late_cost(m, e):
    # independent oracle: a jmp successor read in G's last waiting clock (wait = G) arrives in the firing clock and
    # executes; its target is requested 2 clk after a grant in a slot that ends a largest gap
    own = [s for s in range(4) if (m >> (2 * s)) & 3 == e]
    g = slot_gap(m, e)
    ends = [s for k, s in enumerate(own) if ((s - own[k - 1]) % 4 or 4) == g]
    return 1 + max(g, max(min(t for t in range(s + 2, s + 6) if t % 4 in own) - s for s in ends))


def first_step_check(m, path, gtake, pfm=0):
    # -> (steps, failures, {engine: worst measured at wait = G after a jmp successor}); pfm: MODE pfm = 1, B1 bounds
    img = assemble_text(step_src(m, path, gtake))
    tg, n = toggles()
    c = boot(img, 0)
    c.mode = pfm
    t0 = c.cycle
    simulate(c, n, lambda t, ch: (sum(t - t0 >= x for x in tg) % 2 << 7 | 8, 0))
    steps, bad, late = 0, [], {}
    for e in img.engines:
        g = slot_gap(m, e)
        for s in arm_steps(c, img, e, g, slot_chain(m, e), lead=slot_lead(m, e)):
            steps += 1
            if s["bound"] is None or s["measured"] > s["bound"] or s["target"] != s["next"] or s["miss"]:
                bad.append((hex(m), e, path, gtake, pfm, s["wait"], s["measured"], s["bound"]))
            if path == "jmp" and not gtake and s["wait"] == g:
                late[e] = max(late.get(e, 0), s["measured"])
    return steps, bad, late


@pytest.mark.parametrize("m", (0x00, 0x24, 0x90))
def test_first_step_jmp_read_in_firing_clock(m):
    steps, bad, late = first_step_check(m, "jmp", 0)
    assert not bad, bad
    assert late and all(v == late_cost(m, e) for e, v in late.items() if late_cost(m, e) > slot_gap(m, e) + 1), late


@pytest.mark.slow
@pytest.mark.parametrize("k", range(16))
def test_first_step_every_slot_map(k):
    # all 256 SLOTMAPs (16 per case): bound >= measured on every step; the jmp-successor case is reached on every
    # engine, and its worst case attained where it exceeds G + 1
    n, bad, loose = 0, [], []
    for m in range(16 * k, 16 * k + 16):
        for path in PATHS:
            for gtake in (0, 1, 2, 3) if path in ("ft", "jmp", "jmp_nop") else (0,):
                s, b, late = first_step_check(m, path, gtake)
                n += s
                bad += b
                loose += [(hex(m), e, v) for e, v in late.items()
                          if late_cost(m, e) > slot_gap(m, e) + 1 and v != late_cost(m, e)]
                if path == "jmp" and not gtake:
                    loose += [(hex(m), e, None) for e in range(4) if slot_gap(m, e) is not None and e not in late]
    record("first step, SLOTMAP %02X-%02X: bound >= measured, late case tight" % (16 * k, 16 * k + 15),
           not bad and not loose, "%d steps" % n)
    assert not bad, bad[:10]
    assert not loose, loose[:10]


# ---------------------------------------------------------------- B1: the same first-step sweep with MODE pfm = 1
@pytest.mark.parametrize("m", (0x00, 0x24, 0x90, 0xE4))
def test_first_step_pfm(m):
    n, bad = 0, []
    for path in PATHS:
        for gtake in (0, 1, 2, 3) if path in ("ft", "jmp", "jmp_nop") else (0,):
            s, b, _ = first_step_check(m, path, gtake, pfm=1)
            n, bad = n + s, bad + b
    assert n and not bad, bad[:10]


@pytest.mark.slow
@pytest.mark.parametrize("k", range(16))
def test_first_step_every_slot_map_pfm(k):
    # all 256 SLOTMAPs with pfm = 1: B1 (prefetch.md 3) >= measured on every step and every wait 0..13
    n, bad = 0, []
    for m in range(16 * k, 16 * k + 16):
        for path in PATHS:
            for gtake in (0, 1, 2, 3) if path in ("ft", "jmp", "jmp_nop") else (0,):
                s, b, _ = first_step_check(m, path, gtake, pfm=1)
                n, bad = n + s, bad + b
    record("B1 first step, SLOTMAP %02X-%02X, pfm = 1: bound >= measured" % (16 * k, 16 * k + 15), not bad,
           "%d steps" % n)
    assert not bad, bad[:10]
