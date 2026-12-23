# Traffic for the power workloads that needs longer or link-paced streams than the test files have: pytest cases named
# test_pwr[<scenario id>], real builds, results checked (docs/spec/power_matrix_design.md 2). Recorded by pwr_rec.py.
import random
import zlib
import pytest

from scn_calls import boot, changes, img, simulate, uart_decode, UartSender


def until(c, n, cond, inputs=None, step=500):
    for _ in range(0, n, step):
        simulate(c, step, inputs)
        if cond():
            return
    raise AssertionError("not finished after %d clocks" % n)


def data(c, e):
    return [v for _, v in c.host_out[e] if v < 256]


def uart_tx():
    c, v = boot(img("uart-tx-8n1-1m"), 0, trace=False), [random.Random(1).getrandbits(8) for _ in range(26)]
    simulate(c, 200)
    c.host_in[0] += v
    simulate(c, 14000)
    ch = [(t, b) for t, b in changes(c, lambda uo, a, b: uo & 1, 1) if t > c.t_run + 100]
    assert [x[1] for x in uart_decode(ch, 50, 8, 0)] == v


def uart_rx():
    c, v = boot(img("uart-rx-8n1-1m"), 0, trace=False), [random.Random(2).getrandbits(8) for _ in range(26)]
    e = next(iter(img("uart-rx-8n1-1m").engines))
    s = UartSender(50, v, t0=c.cycle + 100)
    simulate(c, 14000, lambda t, ch: (8 | s.level(t) << 7, 0))
    assert data(c, e) == v


def spi_ctrl():
    c, r = boot(img("spi-ctrl-mode0"), 0, trace=False), random.Random(3)
    f = lambda t, ch: (8, (ch.uio_out >> 1 & 1) << 2)             # MOSI wired to MISO
    v = [[r.getrandbits(8) for _ in range(16)] for _ in range(9)]
    simulate(c, 100, f)
    for x in v:
        c.host_in[0] += [len(x)] + x
    until(c, 30000, lambda: len(data(c, 0)) >= 144, f)
    assert data(c, 0) == sum(v, [])


def spi_tgt():
    import test_spi as f
    f.tgt_run(50, 0, [0, 1, 5, 0, 1, 5, 0, 1], 2, 0)          # not 6: the word after the table, never sent whole, is not written


def spi_tgt_cshi():
    import test_spi_family as f
    v = [0, 3, 5, 1, 4, 2] * 3
    c, ctrls, got = f.tgt_cshi(25, 0, v, 2, 0, 1)
    assert [g for g in got] == [[0] + f.TAB[k:k + 2] for k in v]


def eth_tx(frames=None, **d):
    import test_eth_tx as f
    c, i = f.chip(**d)
    for x in frames or [f.with_fcs(f.frame(n, n)) for n in (60, 100) * 3]:
        t0 = c.cycle
        f.send(c, i, x)
        until(c, 40000, lambda: c.uio_oe & 3 == 0 and c.sig >> 7 & 1, step=20)
        simulate(c, 40)
        c.sig &= 0x7F
        simulate(c, 200)
        lv = f.line(c)[t0:]                                        # 40 MHz: 2 clocks per half bit, every second one kept
        k = next(k for k in range(len(lv)) if lv[k] and any(lv[k + 8:k + 40]))
        got = [y["data"] for y in f.decode(lv[k:][::2] if d else lv) if y["kind"] == "frame"]
        assert got == [x], len(got)
        if c.cycle - c.t_run > 15000:
            break


def arp_udp():
    import test_f12_eth as g
    a = g.fl.arp_announce(g.MAC, "192.168.1.50")
    eth_tx([g.eth.mii_frame(x)[8:] for x in (a, g.build(30), a, g.build(100), a, g.build(30))], CLK_HZ=40000000)


def spw_tx():
    import test_f12_spw as f
    c, n = boot(img("spw-tx-25m"), 2, trace=False), 0
    b = f.fl.spw_burst(f.chars(3, 60))
    for k in range(4):
        f.arm(c, b)
        until(c, 9000, lambda: len(f.stream(c)) > k, step=50)
        c.sig &= 0x7F
        simulate(c, 100)
    bits = f.ds_decode(c)[0]
    assert len(bits) == 4 * 8 * len(b) and f.fl.spw_parse(f.pack(bits)) == f.chars(3, 60) * 4


def spw_rx():
    import test_f12_spw as f
    c, ch = boot(img("spw-rx"), 0, trace=False), f.chars(20, 120)
    bits = f.spw_wire(["NULL"] * 3 + ch + ["NULL"] * 3)
    line = f.DsLine(bits, 7.0, c.cycle + 300.4)                    # 7.1 Mbit/s: the bytes fit the host link
    simulate(c, int(line.end - c.cycle + 800), line.inputs)
    assert f.fl.spw_parse(data(c, 1)) == ch


def crc32():
    import eth
    c, r = boot(img("crc32"), 0, trace=False), random.Random(4)
    m = [bytes(r.getrandbits(8) for _ in range(100)) for _ in range(4)]
    for x in m:
        c.host_in[0] += eth.crc_cmd(x)
    until(c, 60000, lambda: len(data(c, 0)) >= 16)
    assert [eth.crc_value(data(c, 0)[4 * k:4 * k + 4]) for k in range(4)] == [zlib.crc32(x) for x in m]


def dman_tx():
    import test_f12_dman as f
    c, r = boot(img("dman-tx-one0"), 0, trace=False), random.Random(5)
    v = [[r.randrange(256) for _ in range(9)] for _ in range(3)]
    for x in v:
        c.host_in[0] += x
        simulate(c, 5000)
    assert [g[1] for g in f.dman_decode(changes(c, lambda uo, a, b: uo >> 6 & 1), 50.0, 0)] == v


def mii_tx():
    import test_eth as f
    import test_f12_eth as g
    i = img("mii-tx")
    c = boot(i, 0, trace=False)
    phy, h, e = f.MiiTxPhy(20.0, t0=c.cycle + 37, duty=0.5, jit=0.0, seed=0), f._Host(c), i.owner[i.label("fra")]
    f_in = lambda t, ch: (8, phy.clk(t) << 7)
    fr = [f.eth.mii_frame(g.build(18, ident=k)) for k in range(4)]
    for k, x in enumerate(fr):
        f.eth.mii_load(h, i, x)
        until(c, 12000, lambda: sum(v >> 8 for _, v in c.host_out[e]) > k, f_in, step=20)
        simulate(c, 480, f_in)
    got, viol, idle_bad = phy.decode(c.pad_trace, c.cycle - 1)
    assert viol == 0 and idle_bad == 0 and [bytes(x) for x in got] == [bytes(x) for x in fr]


def spi_mon(mode):
    import test_spi_mon as f
    r = random.Random(6)
    fr = [([r.getrandbits(8) for _ in range(6)], [r.getrandbits(8) for _ in range(6)]) for _ in range(6)]
    c, idle = f.start(0, mode >> 1, MODE12=int(mode in (1, 2))), (8, 1 | (mode >> 1) << 3)
    simulate(c, 200, lambda t, ch: idle)                             # CS settles high
    for q in c.host_out:
        q.clear()
    xs, ys = f.bus(50, mode, fr, t0=c.cycle + 60)
    f.run(c, xs, ys)
    simulate(c, 800, lambda t, ch: idle)
    want = f.expect(xs, ys)
    assert f.stream(c, f.E_MOSI) == want[f.E_MOSI] and f.stream(c, f.E_MISO) == want[f.E_MISO]


CASES = {"uart-tx-8n1-1m": uart_tx, "uart-rx-8n1-1m": uart_rx, "spi-ctrl-mode0": spi_ctrl, "spi-tgt-mode0": spi_tgt, "spi-tgt-cshi": spi_tgt_cshi,
         "eth-tx-40m": lambda: eth_tx(CLK_HZ=40000000), "eth-tx-20m": eth_tx, "arp-udp-tx": arp_udp, "spw-tx-25m": spw_tx, "spw-rx": spw_rx,
         "crc32": crc32, "dman-tx-one0": dman_tx, "mii-tx": mii_tx, **{"spi-mon-mode%d" % k: lambda k=k: spi_mon(k) for k in range(4)}}


@pytest.mark.parametrize("sid", list(CASES))
def test_pwr(sid):
    CASES[sid]()
