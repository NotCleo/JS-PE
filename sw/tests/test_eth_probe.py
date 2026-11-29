# eth_rtl_design.md 1: no-RTL probe. 10BASE-T Manchester at clk = 20 MHz needs 1 clk per half-bit (50 ns).
# One logical pin drives TXP (uio[0]) and TXN (uio[1], pad inv); released = both low (Pmod pull-downs).
# head `p0 <- out` drives ~bit (SHCFG.inv) and shifts, tail `p0 <- t` is the mid-bit transition.
import pytest
from harness import boot, simulate, assemble_text, record
from eth_probe_src import SRC_FIFO, SRC_FIFO40, SRC_MEM, FIFO_CFG, MEM_CFG, SLOTS, line, runs, decode, to_bits

def probe_fifo(data, gap, slots=""):
    # host bytes into the RX FIFO, one every `gap` clk (0 = an ideal host that keeps the FIFO full)
    img = assemble_text(SRC_FIFO % dict(shcfg=FIFO_CFG, base=0) + slots)
    c = boot(img, 0)
    if gap == 0:
        c.host_in[0] += list(data)
        simulate(c, 40 + 20 * len(data))
    else:
        for x in data:
            c.host_in[0].append(x)
            simulate(c, gap)
        simulate(c, 200)
    lv = line(c)
    first = next(t for t, x in enumerate(lv) if x)
    rs = runs(lv)
    return lv, first, rs


def probe_mem(words, slots=""):
    img = assemble_text(SRC_MEM % dict(shcfg=MEM_CFG, base=199, words=", ".join("0x%04X" % w for w in words))
                        + slots)
    c = boot(img, 0)
    simulate(c, 60 + 40 * len(words))
    lv = line(c)
    first = next(t for t, x in enumerate(lv) if x)
    return lv, first, runs(lv)


DATA = bytes([0x55] * 7 + [0xD5] + list(range(0x10, 0x30)))


@pytest.mark.parametrize("slots", ["default", "solo"])
def test_probe_fifo_ideal_host(slots):
    # measured: after the first half-bit (stretched while the tail is fetched) every half-bit is 1 clk, across
    # every byte boundary (auto-pull at wend, the pair keeps looping), all bytes decode
    lv, first, rs = probe_fifo(DATA, 0, SLOTS[slots])
    stretch = rs[0][2]
    t1 = first + stretch                       # second half of bit 0
    bits, ok = decode(lv, t1 - 1, len(DATA) * 8)
    assert ok == len(DATA) * 8 - 0 or ok >= len(DATA) * 8 - 1
    body = [r[2] for r in rs[1:-1]]
    assert set(body) <= {1, 2}                 # a run of 2 = two equal half-bits of neighbouring bits
    assert to_bits(DATA, 8)[1:len(bits)] == bits[1:]
    record("eth probe A %s" % slots, True, "first half-bit %d clk, then 1 clk, %d bits" % (stretch, len(bits)))


def test_probe_fifo_link_rate():
    # host link at its fastest (B = 4 clk: one byte per 40 clk) cannot keep up with 1 byte per 16 clk: the FIFO
    # runs dry, the loop ends, the line is released mid-frame
    lv, first, rs = probe_fifo(DATA, 40)
    gaps = [t for t in range(first, len(lv) - 1) if lv[t] and not lv[t + 1]]
    assert gaps and gaps[0] - first < 20 * 8   # released before 20 bytes' worth of time
    record("eth probe A host B=4", True, "released after %d clk (%d bytes)" % (gaps[0] - first, (gaps[0] - first) // 16))


@pytest.mark.parametrize("slots", ["default", "solo"])
def test_probe_mem_reload_gap(slots):
    # 16-bit words from memory: inside a word 1 clk per half-bit; at every reload the line holds the last
    # half-bit for the `ld` + rearm time (not Manchester)
    words = [0x5555, 0xD555, 0x1234, 0xBEEF, 0x0F0F, 0xA5C3]
    lv, first, rs = probe_mem(words, SLOTS[slots])
    long_runs = sorted(set(r[2] for r in rs[1:] if r[2] > 2))
    assert long_runs and min(long_runs) > 2
    record("eth probe B %s" % slots, True, "reload holds %s clk" % long_runs)
    print("probe B", slots, long_runs)


@pytest.mark.parametrize("slots", ["default", "solo"])
def test_probe_fifo_40mhz(slots):
    # clk = 40 MHz: timer-paced pair, 2 clk per half-bit after the first; the first half-bit is stretched while
    # the tail is fetched (default map: the first tock is latched before the tail is armed -> OVR)
    img = assemble_text(SRC_FIFO40 % dict(shcfg=FIFO_CFG, base=0) + SLOTS[slots])
    c = boot(img, 0)
    c.host_in[0] += list(DATA)
    simulate(c, 60 + 40 * len(DATA))
    lv = line(c)
    rs = runs(lv)
    exp = to_bits(DATA, 8)
    best = max((decode(lv, t0, len(exp), h=2) for t0 in range(rs[0][0], rs[0][0] + 12)), key=lambda r: r[1])
    bits, n = best
    lost = len(exp) - n
    assert bits == exp[lost:] and lost == (1 if slots == "default" else 0)
    assert set(r[2] for r in rs[1:-1]) == {2, 4}
    assert c.eng[0].ovr == (slots == "default")
    record("eth probe A 40 MHz %s" % slots, True, "first half-bit %d clk, then 2, bits lost %d, OVR %d" % (rs[0][2], lost, c.eng[0].ovr))
