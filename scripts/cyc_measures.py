# What is measured per scenario (docs/06_timing.md): functions over a recording, chosen by the scenario id.
# Each yields (label, (least, most, samples) or None). Signals: docs/spec/programs/*.s pin lines.
import re
from scn_wave import (span, steps, period, lat, bursts, lens, gaps, since, pulses, frames, fresh, chunks, windows)

M = []


def m(*pats):
    def deco(f):
        for p in pats:
            M.append((re.compile(p + "$"), f))
        return f
    return deco


def find(sid):
    return next((f for p, f in M if p.match(sid)), None)


def num(o, k, d):
    return int(o.get(k, d))


def one_bit(R, s, bit):
    return span(x for x in steps(R.active(s)) if .7 * bit < x < 1.5 * bit)


# ---- UART
def ushape(o, hz, baud=1000000):
    bit = hz / num(o, "BAUD", baud)
    n = 2 + num(o, "DBITS", 8) + (num(o, "PARITY", 0) > 0)
    return bit, n + num(o, "STOP2", 0) + .5 * num(o, "STOP15", 0)


def utx(R, s, bit, n, e=0, host=True):
    st = frames(R.edges(s, "f"), (n - .6) * bit)
    yield "Bit", one_bit(R, s, bit)
    yield "Frame, start bit to next start bit", span(x for x in steps(st) if x < (n + 1.5) * bit)
    if host:
        yield "Host byte in the FIFO to start bit, line idle", lat(fresh(R.host("in", e), st, n * bit), st)


def urx(R, s, bit, n, e=1, skip=0):
    st = frames(R.edges(s, "f"), (n - .6) * bit)
    yield "Bit", one_bit(R, s, bit)
    yield "Frame spacing in the run", span(x for x in steps(st) if x < (n + 4) * bit)
    yield "Start bit to byte in the host FIFO", lat(st, R.host("out", e, evt=False), (n + 2) * bit)


@m("uart-tx-.*")
def _(R, o, hz):
    bit, n = ushape(o, hz)
    yield from utx(R, "!uo0" if num(o, "INV", 0) else "uo0", bit, n)
    if num(o, "CTS", 0):
        yield "CTS low to start bit", lat(R.edges("ui2", "f"), frames(R.edges("uo0", "f"), (n - .6) * bit), 2 * bit)


@m("uart-rx-.*", "swo-nrz")
def _(R, o, hz):
    bit, n = ushape(o, hz)
    yield from urx(R, "!ui7" if num(o, "INV", 0) else "ui7", bit, n - num(o, "STOP2", 0))
    if num(o, "RTS", 0):
        yield "RTS high (host FIFO nearly full)", pulses(R.wave("uo1"), 1)


@m("autobaud-.*")
def _(R, o, hz):
    f, out = R.edges("ui7", "f"), R.host("out", evt=False)
    bit = min(steps(R.active("ui7")))
    st = [t for t in f if t > f[0] + 9.5 * bit]
    yield "Bit in the run", one_bit(R, "ui7", bit)
    yield "Sync character start to first lock byte", span([out[0] - f[0]])
    yield "Lock record of 4 bytes", span([out[3] - out[0]])
    yield "Start bit to first data byte", span([out[4] - st[0]])


@m("uart-mon-.*")
def _(R, o, hz):
    bit = hz / 115200
    for s, e, name in (("ui7", 0, "line A"), ("ui6", 1, "line B")):
        st = frames(R.edges(s, "f"), 9.4 * bit)
        yield "Bit, " + name, one_bit(R, s, bit)
        yield "Start bit to first host byte, " + name, lat(st, R.host("out", e), 12 * bit)


@m("rs485-tx")
def _(R, o, hz):
    bit, n = ushape(o, hz)
    st = frames(R.edges("uo0", "f"), (n - .6) * bit)
    de = windows(R.wave("uo1"), 1)
    yield "Bit", one_bit(R, "uo0", bit)
    yield "Driver enable to first start bit", lat([a for a, _ in de], st)
    yield "Last start bit to driver off", since([b for _, b in de], st)
    yield "Start bit to next start bit", span(x for x in steps(st) if x < (n + 1.5) * bit)


@m("uart-gap-.*", "uart-brk.*", "multidrop-rx", "uart-maj-.*")
def _(R, o, hz):
    bit, n = ushape(o, hz)
    st = frames(R.edges("ui7", "f"), (n - .6) * bit)
    yield from urx(R, "ui7", bit, n)
    yield "Last start bit to event", since(R.host("out", 1, evt=True), st)


@m("uart-hd-1m", "updi-225k")
def _(R, o, hz):
    bit, n = ushape(o, hz)
    f = R.edges("uio4", "f")
    mine = [t for t in frames(f, (n - .6) * bit) if R.value(R.r["pads"][0], "oe4") is not None]
    yield "Bit", one_bit(R, "uio4", bit)
    yield "Start bit to next start bit", span(x for x in steps(mine) if x < (n + 1.5) * bit)
    yield "Start bit to byte in the host FIFO", lat(mine, R.host("out", evt=False), (n + 2) * bit)
    yield "Start bit to event", lat(mine, R.host("out", evt=True), (n + 40) * bit)


@m("sdi12-1200")
def _(R, o, hz):
    bit = hz / 1200.0
    w = R.wave("uio4")
    long = [(a, b) for v in (0, 1) for a, b in windows(w, v) if b - a > 10 * bit]
    yield "Bit", one_bit(R, "uio4", bit)
    yield "Break", span(b - a for a, b in long if b - a > 13 * bit)
    yield "Host byte in the FIFO to line change", lat(R.host("in"), R.edges("uio4"))


@m("irda-tx-.*")
def _(R, o, hz):
    bit = hz / num(o, "BAUD", 9600)
    r = R.edges("uo0", "r")
    yield "Pulse", pulses(R.wave("uo0"), 1)
    yield "Bit, pulse to next pulse", span(x for x in steps(r) if x < 1.5 * bit)
    yield "Host byte in the FIFO to first pulse", lat(fresh(R.host("in"), r, 10 * bit), r)


@m("irda-rx-.*")
def _(R, o, hz):
    bit = hz / num(o, "BAUD", 9600)
    f = R.edges("ui7", "f")
    yield "Bit, pulse to next pulse", span(x for x in steps(f) if .9 * bit < x < 1.1 * bit)
    yield "Start pulse to byte in the host FIFO", lat(frames(f, 9.4 * bit), R.host("out", evt=False), 12 * bit)


@m("lin-resp-.*")
def _(R, o, hz):
    bit = hz / num(o, "BAUD", 19200)
    a = R.edges("uo0", "f")
    st = frames(a, 9.4 * bit)
    yield "Bit", one_bit(R, "uo0", bit)
    yield "Identifier start bit to response start bit", since(
        [b[0] for b in bursts(st, 14 * bit)], frames([t for t in R.edges("ui7", "f") if t not in a], 9.4 * bit))
    yield "Response, first to last start bit", lens(bursts(st, 14 * bit))


@m("iso7816-.*")
def _(R, o, hz):
    bit = hz / num(o, "BAUD", 500000)
    st = frames(R.edges("uio4", "f"), 11.8 * bit)
    yield "Bit", one_bit(R, "uio4", bit)
    yield "Character spacing in the run", span(x for x in steps(st) if x < 15 * bit)
    yield "Start bit to byte at the host", lat(st, R.host("out", evt=False), 12 * bit)
    yield "Start bit to the chip's error signal", lat(st, R.edges("oe4", "r"), 12 * bit)
    yield "Error signal", pulses(R.wave("oe4"), 1)


@m("dmx512")
def _(R, o, hz):
    w = R.wave("uo0")
    lo = [(a, b) for a, b in windows(w, 0) if b - a > 15 * 200]
    st = frames(R.edges("uo0", "f"), 10.4 * 200)
    yield "Bit", one_bit(R, "uo0", 200)
    yield "Break", span(b - a for a, b in lo)
    yield "Mark after break", lat([b for _, b in lo], R.edges("uo0", "f"))
    yield "Slot, start bit to next start bit", span(x for x in steps(st) if x < 2500)
    yield "Slot start bit to byte in the host FIFO", lat(st, R.host("out", 1, evt=False), 2400)


@m("modbus-rtu", "profibus")
def _(R, o, hz):
    bit = hz / float(o.get("uart_frm.s:BAUD", 1000000))
    st = frames(R.edges("uo0", "f"), 10.4 * bit)
    b = bursts(st, 14 * bit)
    yield "Bit", one_bit(R, "uo0", bit)
    yield "Driver on to first start bit", lat(R.edges("uo1", "r"), st)
    yield "Character, start bit to next start bit", span(x for x in steps(st) if x < 14 * bit)
    yield "Last start bit to driver off", since(R.edges("uo1", "f"), st)
    yield "Silence, last start bit to next frame", gaps(b)
    yield "Last start bit to frame-sent event", since(R.host("out", 0, evt=True), st)
    if R.sid == "profibus":
        rx = frames(R.edges("ui7", "f"), 10.4 * bit)
        yield "Start bit received to byte in the host FIFO", lat(rx, R.host("out", 1, evt=False), 14 * bit)
        yield "Last start bit received to end-of-telegram event", since(R.host("out", 1, evt=True), rx)


@m("lin-ctrl")
def _(R, o, hz):
    bit = hz / 19200.0
    lo = [(a, b) for a, b in windows(R.wave("uo0"), 0) if b - a > 11 * bit]
    st = [t for t in frames(R.edges("uo0", "f"), 9.4 * bit)]
    yield "Bit", one_bit(R, "uo0", bit)
    yield "Break", span(b - a for a, b in lo)
    yield "Break end to sync start bit", lat([b for _, b in lo], R.edges("uo0", "f"))
    yield "Header and data, break to last start bit", span(max([t for t in st if a < t < a + 200 * bit] or [a]) - a for a, _ in lo)


@m("midi", "sbus", "multi-uart-echo")
def _(R, o, hz):
    bit, n, s = {"midi": (1600, 10, "uo0"), "sbus": (500, 12, "!uo0")}.get(R.sid, (50, 10, "uo0"))
    yield from utx(R, s, bit, n)
    st = frames(R.edges(s, "f"), (n - .6) * bit)
    if R.sid == "multi-uart-echo":
        inp = frames(R.edges("ui1", "f"), 9.4 * bit)
        yield "Start bit received to byte in the host FIFO", lat(inp, R.host("out", evt=False), 14 * bit)
        yield "Start bit received to start bit sent", lat(inp, st)
    else:
        yield "Start bit to byte in the host FIFO", lat(st, R.host("out", 1, evt=False), 14 * bit)
        if R.sid == "sbus":
            yield "Last start bit to end-of-frame event", since(R.host("out", 1, evt=True), st)


# ---- SPI
def spi(R, o, cs="uio0", sck="uio3", wl=8, host=True, e=0):
    cpol, cpha = num(o, "CPOL", 0), num(o, "CPHA", 0)
    lead = R.edges(sck, "f" if cpol else "r")
    win = windows(R.wave(cs))
    yield "SCK period", period(lead)
    yield "CS on to first SCK edge", lat([a for a, _ in win], R.edges(sck))
    yield "Word to next word", chunks(lead, wl, win)
    yield "Last SCK edge to CS off", since([b for _, b in win], R.edges(sck))
    yield "CS off to CS on", span(x for x in (c - b for (_, b), (c, _) in zip(win, win[1:])) if x < 400)
    if host:
        yield "Host byte in the FIFO to CS on, idle", lat(fresh(R.host("in", e), R.edges(sck), 300), [a for a, _ in win])
        yield "Last SCK edge of a word to host byte", since(R.host("out", e, evt=False), R.edges(sck))


@m("spi-ctrl-.*", "max7219")
def _(R, o, hz):
    yield from spi(R, o, "!uio0" if num(o, "CSHI", 0) else "uio0", wl=num(o, "WL", 8))


@m("spi-tgt-.*")
def _(R, o, hz):
    cs = "!uio0" if num(o, "CSHI", 0) else "uio0"
    yield "SCK period in the run", period(R.edges("uio3", "r"))
    yield "SCK edge to MISO change", since(R.edges("uio2"), R.edges("uio3"), 14)
    yield "CS on to MISO driven", lat(R.edges(cs, "f"), R.edges("oe2", "r"), 40)
    yield "CS off to MISO released", lat(R.edges(cs, "r"), R.edges("oe2", "f"), 40)
    yield "Last SCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 60)


@m("spi-mon-.*")
def _(R, o, hz):
    yield "SCK period in the run", period(R.edges("uio3", "r"))
    yield "Last SCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 60)
    yield "CS edge to event", lat(R.edges("uio0"), R.host("out", evt=True), 60)


@m("spi-hd-.*", "spi-dual-read", "qspi-read")
def _(R, o, hz):
    yield from spi(R, o)
    yield "Data line released to next SCK edge", lat(R.edges("oe1", "f"), R.edges("uio3"), 60)


@m("spi-3wt.*", "spi-word-.*", "spi-flash.*", "microwire-tgt", "spi-chain")
def _(R, o, hz):
    out = "uio1" if R.sid.startswith("spi-3wt") else "uio2"
    if R.sid == "spi-3wt-nsm" and R.edges("oe2"):
        out = "uio2"
    k = out[-1]
    yield "SCK period in the run", period(R.edges("uio3", "r"))
    yield "SCK edge to data out", since([t for t in R.edges(out) if R.at("oe" + k, t)], R.edges("uio3"), 14)
    yield "SCK edge to output driven", since(R.edges("oe" + k, "r"), R.edges("uio3"), 40)
    yield "CS off to output released", lat(R.edges("uio0", "f" if R.sid == "microwire-tgt" else "r"), R.edges("oe" + k, "f"), 60)
    yield "Last SCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 200)


@m("microwire-93c46", "microwire-nsm")
def _(R, o, hz):
    yield "SK period", period(R.edges("uio3", "r"))
    cs = "uio0" if num(o, "NSM", 0) else "!uio0"
    win = windows(R.wave(cs))
    yield "CS on to first SK edge", lat([a for a, _ in win], R.edges("uio3"))
    yield "Last SK edge to CS off", since([b for _, b in win], R.edges("uio3"))
    yield "CS on, one instruction", span(b - a for a, b in win)
    yield "Host byte in the FIFO to CS on, idle", lat(fresh(R.host("in"), R.edges("uio3"), 300), [a for a, _ in win])


@m("ti-ssi-.*")
def _(R, o, hz):
    yield "SCK period", period(R.edges("uio3", "r"))
    fs = R.edges("uio0", "r")
    yield "Frame pulse", pulses(R.wave("uio0"), 1)
    yield "Word to next word", span(x for x in steps(fs) if x < 40 * min(steps(R.edges("uio3", "r"))))
    if R.sid == "ti-ssi-tgt":
        yield "SCK edge to data out", since(R.edges("uio2"), R.edges("uio3"), 14)
    yield "Last SCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 200)


@m("sd-spi")
def _(R, o, hz):
    yield "SCK period, fast phase", period(R.edges("uio3", "r"))
    b = bursts(R.edges("uio3", "r"), 400)
    yield "Longest SCK burst (512-byte block)", span([max(y - x for x, y in b)])
    yield "Host byte in the FIFO to first SCK edge, idle", lat(fresh(R.host("in"), R.edges("uio3"), 300), R.edges("uio3"))
    yield "Last SCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 400)


# ---- I2C
class I2c:
    def __init__(s, R, scl="uio6", sda="uio5"):
        s.r, s.f = R.edges(scl, "r"), R.edges(scl, "f")
        s.start = [t for t in R.edges(sda, "f") if R.at(scl, t) and t not in s.f]
        s.stop = [t for t in R.edges(sda, "r") if R.at(scl, t) and t not in s.r]
        s.R, s.scl, s.sda = R, scl, sda

    def bus(s):
        lo, hi = pulses(s.R.wave(s.scl), 0), pulses(s.R.wave(s.scl), 1)
        w = s.R.wave(s.scl)
        if lo and hi:
            yield "SCL low, inside a byte", span(b - a for a, b in windows(w, 0) if b - a < 1.5 * lo[0])
            yield "SCL low, longer ones (after a byte, or stretched)", span(b - a for a, b in windows(w, 0) if b - a >= 1.5 * lo[0])
            yield "SCL high", span(b - a for a, b in windows(w, 1) if b - a < 1.5 * hi[0])
        yield "START to SCL low", lat(s.start, s.f)
        yield "SCL high to STOP", since(s.stop, s.r)
        out = []
        for a, b in zip(s.start, s.start[1:] + [s.R.end]):
            end = min([t for t in s.stop if t > a] + [b])
            x = [t for t in s.r if a < t < min(b, end)]
            out += steps(x[::9])
        yield "Byte with ACK", span(out)
        yield "STOP to START", lat(s.stop, s.start, 5000)


@m("i2c-ctrl-.*", "smbus-pec-.*", "i2c-mc-.*")
def _(R, o, hz):
    b = I2c(R)
    yield from b.bus()
    yield "Host byte in the FIFO to START, idle", lat(fresh(R.host("in", 0), b.r, 2500), b.start)
    if R.sid == "i2c-ctrl-stretch":
        yield "Partner releases SCL to next SCL fall", lat([t for t in b.r if t not in R.edges("oe6", "f")], b.f, 400)
    yield "Last SCL edge to host byte", since(R.host("out", 0), sorted(b.r + b.f), 400)


@m("i2c-tgt-.*", "i2c-eeprom", "i2c-regs", "fault-i2c-tgt")
def _(R, o, hz):
    b = I2c(R)
    lo = pulses(R.wave("uio6"), 0)
    yield "SCL period in the run", period(b.r)
    yield "SCL fall to SDA driven or released", since(R.edges("oe5"), b.f, 60)
    yield "SCL held low by the chip", pulses(R.wave("oe6"), 1)
    yield "SCL edge to host byte", since(R.host("out", evt=False), sorted(b.r + b.f), 400)
    yield "SCL or SDA edge to event", since(R.host("out", evt=True), sorted(b.r + b.f + b.start + b.stop), 400)


@m("i2c-mon-.*")
def _(R, o, hz):
    b = I2c(R)
    ev = R.host("out")
    yield "SCL period in the run", period(b.r)
    yield "START to host record", lat(b.start, ev, 400)
    yield "Ninth SCL rise to host byte", since(R.host("out", evt=False), b.r, 600)
    yield "STOP to host record", lat(b.stop, ev, 400)


# ---- bridges
@m("bridge-uart-spi-.*")
def _(R, o, hz):
    u = num(o, "UBIT", 50)
    st = frames(R.edges("ui7", "f"), 9.4 * u)
    win = windows(R.wave("uio0"))
    yield "UART byte spacing in the run", span(x for x in steps(st) if x < 14 * u)
    yield "UART start bit to CS on", lat(st, [a for a, _ in win], 14 * u)
    yield "SCK period", period(R.edges("uio3", "r"))
    yield "CS on, one byte", span(b - a for a, b in win)


@m("bridge-i2c-uart-.*")
def _(R, o, hz):
    b = I2c(R)
    st = frames(R.edges("uo0", "f"), 9.4 * num(o, "UBIT", 50))
    yield "SCL period in the run", period(b.r)
    yield "SCL edge to UART start bit", since(st, sorted(b.r + b.f), 10 * num(o, "UBIT", 50))
    yield "UART start bit to next start bit", span(x for x in steps(st) if x < 14 * num(o, "UBIT", 50))
    yield "SCL held low by the chip", pulses(R.wave("oe6"), 1)


# ---- USB: a packet ends with SE0 (both lines low) for two bits; the chip's own packets from oe4
def usb(R):
    ed = sorted(set(R.edges("uio4") + R.edges("uio5")))
    mine = windows(R.wave("oe4"), 1)
    se0, t = [], None
    for x in ed:
        low = not R.at("uio4", x) and not R.at("uio5", x)
        if t is not None and not low and 40 < x - t < 200:
            se0.append((t, x))
        t = x if low else None
    other = [z for a, z in se0 if not any(p <= a <= q for p, q in mine)]
    return ed, mine, other


@m("usb-dev-.*", "usb-host-.*")
def _(R, o, hz):
    ed, mine, other = usb(R)
    yield "Bit", span(x for x in steps(ed) if 24 <= x <= 40)
    yield "Packet sent by the chip, pads driven", span(b - a for a, b in mine)
    yield "End of the partner's packet (SE0 end) to the chip's packet", since([a for a, _ in mine], other, 2000)
    yield "Chip's packet to its next packet", span(x for x in (c - b for (_, b), (c, _) in zip(mine, mine[1:])) if x < 300)
    yield "End of the partner's packet to host byte or event", lat(other, R.host("out"), 2000)


@m("usb-sniff")
def _(R, o, hz):
    ed, _, other = usb(R)
    yield "Bit in the run", span(x for x in steps(ed) if 24 <= x <= 40)
    yield "End of packet (SE0 end) to verdict event", lat(other, R.host("out", evt=True), 2000)


# ---- Ethernet
@m("eth-tx-.*", "arp-udp-tx")
def _(R, o, hz):
    half = hz / 20e6
    ed = R.edges("uio0")
    b = [x for x in bursts(ed, 40 * half) if x[1] - x[0] > 400 * half]
    yield "Half bit", span(x for x in steps(ed) if x < 1.5 * half)
    yield "Frame with preamble and end pulse", lens(b)
    yield "End pulse (TP_IDL)", span(z - max(t for t in ed if t < z) for _, z in b)
    yield "Frame end to next frame", gaps(b)


@m("eth-nlp")
def _(R, o, hz):
    yield "Link pulse", pulses(R.wave("uio0"), 1)
    yield "Pulse to next pulse", span(steps(R.edges("uio0", "r")))


@m("eth-flp")
def _(R, o, hz):
    r = R.edges("uio0", "r")
    yield "Link pulse", pulses(R.wave("uio0"), 1)
    yield "Pulse spacing in a burst", span(x for x in steps(r) if x < 7000)
    yield "Burst, first to last pulse", lens([b for b in bursts(r, 7000) if b[1] > b[0]])
    yield "Host word in the FIFO to first pulse", lat(R.host("in"), r)


@m("eth-lp-rx")
def _(R, o, hz):
    r = R.edges("uio2", "r")
    yield "Pulse spacing in the run", span(steps(r))
    yield "Last pulse of the burst to code word", since(R.host("out")[:1], r)


@m("mii-tx")
def _(R, o, hz):
    ck = R.edges("uio7")
    yield "TX_CLK period in the run", period(R.edges("uio7", "r"))
    yield "TX_CLK edge to data", since(sorted(sum((R.edges("uio%d" % k) for k in range(4)), [])), R.edges("uio7", "r"))
    yield "TX_EN high, one frame", pulses(R.wave("uio6"), 1)
    yield "Frame end to next frame", span(c - b for (_, b), (c, _) in zip(windows(R.wave("uio6"), 1), windows(R.wave("uio6"), 1)[1:]))


@m("crc32")
def _(R, o, hz):
    i, q = R.host("in"), R.host("out")
    yield "Byte to next byte, FIFO full", span(steps(i[8:]))
    yield "Last byte in the FIFO to first result byte", since(q[:1], i)
    yield "First byte to last result byte", span([q[3] - i[0]]) if len(q) > 3 else None


@m("mdio-.*")
def _(R, o, hz):
    r = R.edges("uio4", "r")
    yield "MDC period", period(r)
    if "ctrl" in R.sid:
        yield "MDC edge to MDIO change", since([t for t in R.edges("uio5") if R.at("oe5", t)], R.edges("uio4"), 100)
        fr = [r[k:k + 64] for k in range(0, len(r) - 63, 64)]
        yield "Frame of 64 MDC clocks", span(x[-1] - x[0] + min(steps(x)) for x in fr)
        yield "Host byte in the FIFO to first MDC edge, idle", lat(fresh(R.host("in"), r, 300), R.edges("uio4"))
        yield "Last MDC edge to host byte", since(R.host("out", evt=False), R.edges("uio4"), 300)
    else:
        yield "MDC edge to MDIO driven", since(R.edges("oe5", "r"), R.edges("uio4"), 60)
        yield "MDC rise to MDIO change", since([t for t in R.edges("uio5") if R.at("oe5", t - 1) and R.at("oe5", t)], r, 60)
        yield "Last MDC edge to host byte", since(R.host("out", evt=False), R.edges("uio4"), 300)


# ---- CAN
@m("can-.*", "fault-can")
def _(R, o, hz):
    bit = num(o, "BIT", 100)
    w = R.wave("uio4")
    ed = R.edges("uio4")
    sof = [ed[0]] + [b for a, b in zip(ed, ed[1:]) if b - a > 9.5 * bit and not R.at("uio4", b)]
    sof = [t for t in sof if not R.at("uio4", t)]
    yield "Bit", one_bit(R, "uio4", bit)
    yield "Frame, start of frame to last edge", span(max(t for t in ed if t < b) - a for a, b in zip(sof, sof[1:] + [R.end]))
    yield "Start of frame to next start of frame", span(steps(sof))
    if len(R.edges("oe4", "r")):
        yield "Host byte in the FIFO to start of frame, bus idle", lat(fresh(R.host("in"), ed, 12 * bit), sof, 3000)
    yield "Last edge to event", since(R.host("out", evt=True), ed, 30 * bit)


# ---- debug
@m("jtag-.*")
def _(R, o, hz):
    r, f = R.edges("uio3", "r"), R.edges("uio3", "f")
    yield "TCK period", period(r)
    if "tap" in R.sid:
        yield "TCK rise to TDO change", since([t for t in R.edges("uio2") if R.at("oe2", t)], r, 60)
        return
    yield "TCK edge to TMS or TDI change", since(sorted(R.edges("uio0") + R.edges("uio1")), R.edges("uio3"), 60)
    yield "TCK burst of 32 clocks", span(x[31] - x[0] for x in [r[k:k + 32] for k in range(0, len(r) - 31, 32)] if max(steps(x)) < 9 * min(steps(x)))
    yield "Last TCK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 300)


@m("swd-.*")
def _(R, o, hz):
    r = R.edges("uio3", "r")
    yield "SWCLK period", period(r)
    if "host" in R.sid:
        yield "SWDIO released to first SWCLK edge", lat(R.edges("oe1", "f"), R.edges("uio3"), 200)
        yield "Host byte in the FIFO to first SWCLK edge, idle", lat(fresh(R.host("in"), r, 300), R.edges("uio3"))
        yield "Last SWCLK edge to host byte", since(R.host("out", evt=False), R.edges("uio3"), 300)
        return
    yield "SWCLK edge to SWDIO driven (ACK)", since(R.edges("oe1", "r"), R.edges("uio3"), 200)
    yield "SWCLK rise to SWDIO change", since([t for t in R.edges("uio1") if R.at("oe1", t) and R.at("oe1", t - 1)], r, 200)
    yield "ACK driven, answer without data or with 32 bits", pulses(R.wave("oe1"), 1)


@m("swo-man.*")
def _(R, o, hz):
    ed = R.edges("ui7")
    q = min(steps(ed))
    b = bursts(ed, 3 * 50)
    yield "Bit in the run", span(x for x in steps(ed) if 40 < x < 60)
    yield "Frame in the run", lens(b)
    yield "Host byte to next host byte", span(x for x in steps(R.host("out", evt=False)) if x < 600)
    yield "Last line edge to last host byte", since(R.host("out")[-1:], ed)


@m("swim-.*")
def _(R, o, hz):
    lo = windows(R.wave("oe4"), 1)
    yield "Low of a 1 bit, chip sends", span(b - a for a, b in lo if b - a < 100)
    yield "Low of a 0 bit, chip sends", span(b - a for a, b in lo if 100 < b - a < 400)
    yield "Bit, chip sends", span(x for x in steps([a for a, _ in lo]) if x < 1.4 * min(steps([a for a, _ in lo])))
    yield "Last line edge to host byte", since(R.host("out", evt=False), R.edges("uio4"), 3000)


@m("ps2-.*")
def _(R, o, hz):
    f = R.edges("uio6", "f")
    yield "Clock period", period(f)
    fr = bursts(f, 1.6 * min(x for x in steps(f) if x > 1000))
    yield "Frame, first to last clock fall", lens([b for b in fr if b[1] - b[0] > 9 * 1000])
    if "dev" in R.sid:
        yield "Data change to clock fall", lat([t for t in R.edges("oe5")], f, 3000)
        yield "Host byte in the FIFO to first clock, idle", lat(fresh(R.host("in"), f, 6000), f)
    else:
        yield "Clock held low before a command", span(b - a for a, b in windows(R.wave("oe6"), 1))
    yield "Last clock edge to host byte", since(R.host("out", evt=False), R.edges("uio6"), 6000)


# ---- Manchester
@m("manch-.*")
def _(R, o, hz):
    s = "uo3" if len(R.edges("uo3")) > 4 else "ui4"
    ed = R.edges(s)
    b = bursts(ed, 80)
    yield "Bit", span(x for x in steps(ed) if 40 <= x <= 60)
    yield "Frame, first to last edge", lens(b)
    if R.edges("uo3"):
        yield "Host byte in the FIFO to first edge, idle", lat(fresh(R.host("in", 0), ed, 300), ed)
    r = R.edges("ui4")
    yield "Byte to next byte at the host", span(x for x in steps(R.host("out", 1, evt=False)) if x < 900)
    yield "Last line edge to event", since(R.host("out", 1, evt=True), r, 600)


@m("dman-.*", "psi5-.*")
def _(R, o, hz):
    bit = hz / num(o, "BAUD", 1000000 if "dman" in R.sid else 125000)
    s = "uo6" if "-tx-" in R.sid else "ui6"
    b = bursts(R.edges(s), (1.03 if R.sid.startswith("psi5-rx") else 1.6) * bit)     # partner frames 1.05 bit apart
    yield "Half bit", span(x for x in steps(R.edges(s)) if x < .7 * bit)
    yield "Frame, first to last edge", lens(b)
    yield "Last edge to first edge of the next frame", gaps(b)
    if s == "uo6":
        if num(o, "SYNC", 0):
            yield "Sync pulse end to first edge", lat(R.edges("ui6", "r"), R.edges(s))
        else:
            yield "Host byte in the FIFO to first edge, idle", lat(fresh(R.host("in"), R.edges(s), 8 * bit), R.edges(s))
    else:
        yield "Last edge to last host entry of the frame", span(
            max([t for t in R.host("out") if z - 2 * bit < t < z + 6 * bit] or [z]) - z for _, z in b)


# ---- measurement
@m("meter-.*")
def _(R, o, hz):
    ed = R.edges("ui0") or R.edges("ui5")
    yield "Shortest phase in the run", span([min(steps(ed))])
    yield "Input edge to first record byte", lat(ed, R.host("out", evt=False), 5000)
    yield "Record of 2 bytes", span(x for x in steps(R.host("out", evt=False)) if x < 12)


@m("freq")
def _(R, o, hz):
    q = R.host("out", evt=False)
    yield "Gate window to next window", span(steps(q[::4]))
    yield "Record of 4 bytes", span(b - a for a, b in zip(q[::4], q[3::4]))


@m("nec-rx", "ir-rx-.*")
def _(R, o, hz):
    s = max(("ui%d" % k for k in range(8) if k != 3), key=lambda x: len(R.edges(x)))
    ed = R.active(s)
    b = bursts(ed, 9500 * hz / 1e6)
    yield "Shortest segment in the run", span([min(x for x in steps(ed) if x > 1000)])
    yield "Frame in the run, first to last edge", lens([x for x in b if x[1] > x[0]])
    yield "Edge to host byte", lat(ed, R.host("out", evt=False), 6000)
    yield "Last edge to last host entry", since(R.host("out")[-1:], ed)


# ---- pulse outputs
@m("ws2812", "sk6812", "dshot.*")
def _(R, o, hz):
    s = "uo6" if "dshot" in R.sid else "uo2"
    hi = pulses(R.wave(s), 1)
    mid = (hi[0] + hi[1]) / 2.0
    w = [b - a for a, b in windows(R.wave(s), 1)]
    r = R.edges(s, "r")
    n = 16 if "dshot" in R.sid else 32 if R.sid == "sk6812" else 24
    bit = min(steps(r))
    yield "High time of a 0", span(x for x in w if x < mid)
    yield "High time of a 1", span(x for x in w if x > mid)
    yield "Bit", span(x for x in steps(r) if x < 1.3 * bit)
    fr = [b for b in bursts(r, 1.3 * bit)]
    if "dshot" in R.sid:
        yield "Frame of 16 bits, first to last rise", lens([b for b in fr if b[1] - b[0] > 14 * bit])
        yield "Frame to next frame", span(x for x in steps([b[0] for b in fr]) if x < 40 * bit)
    else:
        yield "One LED, %d bits" % n, span(x for x in steps(r[::n]) if x < 1.1 * n * bit)
    yield "Host byte in the FIFO to first rise, idle", lat(fresh(R.host("in"), r, 3 * bit), r)


@m("apa102")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    yield "Clock period", period(r)
    yield "One LED, 32 clocks", span(x for x in steps(r[::32]) if x < 1.2 * 32 * min(steps(r)) + 60)
    yield "Data change to clock rise", lat(R.edges("uo7"), r, 100)
    yield "Host byte in the FIFO to first clock, idle", lat(fresh(R.host("in"), r, 300), r)


@m("pwm-50k", "servo", "ppm")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    yield "Period, rise to rise", span(steps(r))
    yield "High time", pulses(R.wave("uo6"), 1)
    yield "Host word in the FIFO to first rise", span([min(t for t in r if t > R.host("in")[0]) - R.host("in")[0]])


@m("quad-dec")
def _(R, o, hz):
    yield "Input edge spacing in the run", span(steps(sorted(set(R.edges("ui5") + R.edges("ui6")))))
    yield "Host query to count, 2 bytes", span(R.host("out")[k + 1] - t for k, t in enumerate(R.host("in")[:1]) if len(R.host("out")) > 1)


@m("quad-gen")
def _(R, o, hz):
    ed = sorted(R.edges("uo6") + R.edges("uo7"))
    yield "Edge to next edge", span(steps(ed))
    yield "Host command in the FIFO to first edge", span([ed[0] - R.host("in")[1]])


@m("stepdir-.*")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    yield "STEP pulse", pulses(R.wave("uo6"), 1)
    yield "STEP period", span(steps(r))
    yield "DIR change to STEP", lat(R.edges("uo7"), r)
    yield "ESTOP to stop event", lat(R.edges("ui6", "r"), R.host("out", evt=True), 500)
    yield "Host command in the FIFO to first STEP", span([r[0] - R.host("in")[0]])


@m("ir-tx-.*")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    c = hz / float(num(o, "CARRIER", 38000))
    yield "Carrier period", span(x for x in steps(r) if x < 1.5 * c)
    yield "Carrier high time", pulses(R.wave("uo6"), 1)
    b = bursts(r, 1.5 * c)
    yield "Leader mark, first to last carrier pulse", span([b[0][1] - b[0][0]])
    yield "Leader start to next mark", span([b[1][0] - b[0][0]])
    yield "Host word in the FIFO to first carrier pulse", lat(fresh(R.host("in"), r, 9e6), r)


@m("hcsr04")
def _(R, o, hz):
    yield "Trigger pulse", pulses(R.wave("uo6"), 1)
    yield "Host command in the FIFO to trigger", lat(R.host("in"), R.edges("uo6", "r"))
    yield "Echo in the run", pulses(R.wave("ui6"), 1) or pulses(R.wave("ui5"), 1)
    yield "Echo end to host record", lat(R.edges("ui6", "f") or R.edges("ui5", "f"), R.host("out"), 5000)


@m("hcsr04-dev")
def _(R, o, hz):
    yield "Trigger end to echo", lat(R.edges("ui5", "f"), R.edges("uo7", "r"))
    yield "Echo (1160 us asked)", pulses(R.wave("uo7"), 1)


# ---- sensors
@m("onewire-std", "onewire-od")
def _(R, o, hz):
    lo = windows(R.wave("oe4"), 1)
    k = 1 if R.sid == "onewire-std" else .1
    if k < 1:                                          # overdrive starts at its first reset (70 us)
        lo = lo[next(i for i, (x, y) in enumerate(lo) if 3200 < y - x < 4000):]
    a = [x for x, _ in lo]
    big = [(x, y) for x, y in lo if y - x > 300 * 50 * k]
    yield "Reset low", span(y - x for x, y in big if y - x > 3200)
    yield "Bit slot", span(x for x in steps(a) if 50 * 50 * k < x < 110 * 50 * k)
    yield "Low of a 1 or a read slot", span(y - x for x, y in lo if y - x < 15 * 50 * k)
    yield "Low of a 0", span(y - x for x, y in lo if 55 * 50 * k < y - x < 120 * 50 * k)


@m("onewire-dev")
def _(R, o, hz):
    lo = windows(R.wave("uio7"), 0)
    mine = windows(R.wave("oe7"), 1)
    yield "Reset end to presence", since([a for a, _ in mine if a][:1], R.edges("uio7", "r"))
    yield "Presence low", span(b - a for a, b in mine[:1])
    yield "Slot start to the chip's low, read 0", since([a for a, _ in mine[1:]], R.edges("uio7", "f"), 500)
    yield "Low held for a 0", span(b - a for a, b in mine[1:])


@m("dht22")
def _(R, o, hz):
    yield "Start pulse", pulses(R.wave("oe4"), 1)
    f = R.edges("uio4", "f")
    yield "Answer and 40 bits, first to last fall", span([f[-1] - f[1]])
    yield "Last edge to last host byte", since(R.host("out")[-1:], R.edges("uio4"))


@m("dht22-dev")
def _(R, o, hz):
    mine = windows(R.wave("oe7"), 1)
    yield "Start pulse end to answer", since([mine[0][0]], R.edges("uio7", "r"))
    yield "Answer low", span([mine[0][1] - mine[0][0]])
    yield "Low before each bit", span(b - a for a, b in mine[1:])
    yield "Answer and 40 bits", span([mine[-1][1] - mine[0][0]])


@m("hx711")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    yield "SCK period", period(r)
    b = bursts(r, 200)
    yield "Read of 25 to 27 clocks", lens([x for x in b if x[1] - x[0] > 2000])
    yield "Data ready to first SCK", lat(R.edges("ui6", "f"), [x[0] for x in b], 1000)
    yield "Last SCK edge to last host entry", since(R.host("out")[-1:], R.edges("uo6"))


@m("hx711-dev")
def _(R, o, hz):
    yield "SCK period in the run", period(R.edges("ui5", "r"))
    yield "SCK rise to DOUT", since(R.edges("uo7"), R.edges("ui5", "r"), 45)


@m("ssi-enc-ctrl")
def _(R, o, hz):
    f = R.edges("uo6", "f")
    yield "MA period", period(f)
    yield "Read, first to last MA fall", lens([b for b in bursts(f, 4 * min(steps(f))) if b[1] > b[0]])
    yield "Host command in the FIFO to first MA edge", lat(fresh(R.host("in"), f, 1000), f)
    yield "Last MA edge to last host entry", since(R.host("out")[-1:], R.edges("uo6"))


@m("ssi-enc-dev")
def _(R, o, hz):
    yield "MA period in the run", period(R.edges("ui5", "r"))
    yield "MA rise to data", since(R.edges("uo7"), R.edges("ui5", "r"), 24)


@m("sent-.*")
def _(R, o, hz):
    tick = hz * num(o, "TICK_NS", 3000) / 1e9
    f = R.edges("uo6" if "-tx-" in R.sid else "ui6", "f")
    d = steps(f)
    yield "Low pulse", pulses(R.wave("uo6" if "-tx-" in R.sid else "ui6"), 0)
    yield "Sync, 56 ticks", span(x for x in d if 54 * tick < x < 58 * tick)
    yield "Data nibble, 12 to 27 ticks", span(x for x in d if 11.5 * tick < x < 27.5 * tick)
    yield "Fall to host entry" if "-rx-" in R.sid else "Host byte in the FIFO to first fall", \
        since(R.host("out"), f, 27 * tick) if "-rx-" in R.sid else span([f[0] - R.host("in")[0]])


@m("wiegand-tx", "wiegand-rx")
def _(R, o, hz):
    a, b = ("uo6", "uo7") if "tx" in R.sid else ("ui5", "ui6")
    f = sorted(R.edges(a, "f") + R.edges(b, "f"))
    yield "Pulse", pulses(R.wave(a), 0)
    yield "Bit interval", span(steps(f))
    yield "Frame of 26 bits, first to last pulse", span([f[25] - f[0]])
    if "tx" in R.sid:
        yield "Host byte in the FIFO to first pulse", span([f[0] - R.host("in")[0]])
    else:
        yield "Last pulse to frame record", since(R.host("out")[-1:], f)


# ---- other buses
@m("dali", "dali-gear")
def _(R, o, hz):
    te = hz * 416.667e-6
    tx, rx = ("uo6", "ui6") if R.sid == "dali" else ("uo7", "ui5")
    t, r = R.edges(tx), [x for x in R.edges(rx) if x not in R.edges(tx) and x - 1 not in R.edges(tx)]
    yield "Half bit sent", span(x for x in steps(t) if x < 1.4 * te)
    b = [x for x in bursts(t, 3 * te) if x[1] > x[0]]
    yield "Forward frame sent, first to last edge" if R.sid == "dali" else "Backward frame sent, first to last edge", lens(b)
    yield "Host byte in the FIFO to first edge", since([b[0][0]], R.host("in"))
    yield "Last bus edge to last host entry", since(R.host("out")[-1:], sorted(t + R.edges(rx)))


@m("cec-.*")
def _(R, o, hz):
    ms = hz / 1000.0
    if "init" in R.sid:
        lo = windows(R.wave("oe4"), 1)
        yield "Start bit low", span([lo[0][1] - lo[0][0]])
        yield "Start bit", span([lo[1][0] - lo[0][0]])
        yield "Bit", span(x for x in steps([a for a, _ in lo[1:]]) if x < 3 * ms)
        yield "Host byte in the FIFO to start bit", span([lo[0][0] - R.host("in")[0]])
    else:
        f = R.edges("uio7", "f")
        yield "Bit in the run", span(x for x in steps(f) if x < 3 * ms)
        yield "Fall of the ACK bit to the chip's low", since(R.edges("oe7", "r"), f, ms)
        yield "ACK low held", pulses(R.wave("oe7"), 1)
        yield "Fall to host byte", since(R.host("out", evt=False), f, 3 * ms)


@m("j1850-.*")
def _(R, o, hz):
    ed = R.edges("uo6")
    us = hz / 1e6
    v = "vpw" in R.sid
    b = bursts(ed, (250 if v else 40) * us)
    yield "Start of frame", span(steps(ed)[:1])
    yield "Shortest symbol sent", span([min(steps(ed))])
    yield "Frame sent, first to last edge", lens([x for x in b if x[1] > x[0]])
    yield "Host byte in the FIFO to start of frame", lat(fresh(R.host("in"), ed, 400 * us), ed)
    yield "Last edge to host event", since(R.host("out", evt=True), R.edges("ui6"), 1000 * us)


@m("i2s-.*", "tdm")
def _(R, o, hz):
    s, ws = ("uo6", "uo7") if len(R.edges("uo6")) > 4 else ("ui5", "ui6")
    r = R.edges(s, "r")
    if R.sid == "tdm" and s != "uo6":
        s, ws = max((("ui%d" % k, "ui5") for k in (4, 5, 6)), key=lambda x: len(R.edges(x[0])))
        r = R.edges(s, "r")
    yield "Bit clock period", period(r)
    yield "Word select or frame sync, rise to rise", span(steps(R.edges(ws, "r"))[1:])      # the first interval holds the start
    yield "Bit clock fall to data", since(R.edges("uo3"), R.edges(s, "f"), 40, same=True)
    yield "Host byte to next host byte", span(x for x in steps(R.host("out", evt=False)) if x < 2000)


@m("spdif-.*")
def _(R, o, hz):
    ui = hz / (128.0 * num(o, "FS", 48000))
    s = "uo6" if "-tx-" in R.sid else "ui6"
    ed = R.edges(s)
    pre = [b for a, b in zip(ed, ed[1:]) if b - a > 2.6 * ui]
    yield "Unit interval", span(x for x in steps(ed) if x < 1.5 * ui)
    sf = frames(pre, 40 * ui)
    yield "Subframe, preamble to preamble", span(x for x in steps(sf) if x < 64.7 * ui)
    if s == "ui6":
        yield "First edge to first host byte", span([R.host("out", evt=False)[0] - ed[0]])
    else:
        yield "Frame of 2 subframes", span(x for x in steps(sf[::2]) if x < 150 * ui)


@m("tm1637")
def _(R, o, hz):
    r = R.edges("uo6", "r")
    yield "Clock period", period(r)
    yield "Byte with ACK, 9 clocks", span([r[8] - r[0] + min(steps(r))])
    yield "Host byte in the FIFO to first edge, idle", lat(fresh(R.host("in"), R.edges("uo6"), 1000), R.edges("uio4", "f"))
    yield "Last clock edge to host entry", since(R.host("out"), R.edges("uo6"), 2000)


@m("irig-tx", "irig-rx")
def _(R, o, hz):
    s = "uo6" if "tx" in R.sid else "ui6"
    r = R.edges(s, "r")
    yield "Element, rise to rise", span(steps(r))
    yield "Pulses", pulses(R.wave(s), 1)
    if "tx" in R.sid:
        yield "Host byte in the FIFO to first pulse", span([r[0] - R.host("in")[0]])
    else:
        yield "Reference marker rise to 1PPS", since(R.edges("uo7", "r"), r)
        yield "Edge to host entry", since(R.host("out"), R.edges(s))


@m("ltc-.*")
def _(R, o, hz):
    bit = hz / 80.0 / num(o, "FPS", 30)
    s = "uo6" if "-tx-" in R.sid else "ui6"
    ed = R.edges(s)
    yield "Bit", span(x for x in steps(ed) if x > .7 * bit)
    yield "Half bit", span(x for x in steps(ed) if x < .7 * bit)
    if s == "uo6":
        i = R.host("in")
        yield "Host byte in the FIFO to first edge", span([ed[0] - i[0]])
    else:
        yield "Line edge to first host entry", since(R.host("out")[:1], ed)
        yield "Host byte to next host byte", span(x for x in steps(R.host("out", evt=False)) if x < 12 * bit)


@m("spw-.*")
def _(R, o, hz):
    p = ("uo6", "uo7") if "-tx-" in R.sid else ("ui6", "ui5")
    ed = sorted(R.edges(p[0]) + R.edges(p[1]))
    yield "Bit", span(x for x in steps(ed) if x < 1.5 * min(steps(ed)))
    if "-tx-" in R.sid:
        yield "Burst, first to last edge", lens([b for b in bursts(ed, 60) if b[1] > b[0]])
        yield "Last edge to event", since(R.host("out", evt=True), ed)
    else:
        yield "Host byte to next host byte", span(x for x in steps(R.host("out")) if x < 200)
        yield "Line edge to host byte", since(R.host("out"), ed, 100)


# ---- faults
@m("fault-uart-tx")
def _(R, o, hz):
    st = frames(R.edges("uo0", "f"), 9.4 * 50)
    yield "Bit or fault pulse, shortest", span([min(steps(R.edges("uo0")))])
    yield "Host byte in the FIFO to start bit, line idle", lat(fresh(R.host("in", 0), st, 500), st)
    yield "Start bit to next start bit", span(x for x in steps(st) if x < 1000)


@m("fault-spi-tgt")
def _(R, o, hz):
    yield "SCK edge to MISO change", since(R.edges("uio2"), R.edges("uio3"), 14)
    yield "SCK period in the run", period(R.edges("uio3", "r"))


# ---- later additions
@m("lpc")
def _(R, o, hz):
    ck = R.edges("uio4", "r")
    f = R.edges("uio5", "f")
    lad = sorted(set(sum((R.edges("uio%d" % k) for k in range(4)), [])))
    yield "LCLK period in the run", period(ck)
    yield "LFRAME# low", pulses(R.wave("uio5"), 0)
    yield "LCLK rise to LAD change", since([t for t in lad if R.at("oe0", t)], ck, 40)
    yield "Host byte in the FIFO to LFRAME#", since(f, R.host("in"), 5000)
    yield "Last LAD change to host entry", since(R.host("out"), lad, 1500)


@m("em4100.*", "qi")
def _(R, o, hz):
    s, r = "uo6", "ui5"
    ed = R.edges(s) or R.edges(r)
    yield "Shortest half bit", span([min(steps(ed))])
    yield "Longest interval between edges", span([max(x for x in steps(ed) if x < 4 * min(steps(ed)))])
    b = bursts(ed, 4 * min(steps(ed)))
    yield "Frame or packet, first to last edge", lens([x for x in b if x[1] - x[0] > 20 * min(steps(ed))])
    yield "Last edge to host entry", since(R.host("out"), R.edges(r) or ed, 200000)


@m("maple")
def _(R, o, hz):
    a, b = R.edges("uio6"), R.edges("uio7")
    mine = windows(R.wave("oe6"), 1)
    yield "Shortest clock phase", span([min(steps(sorted(set(a + b))))])
    yield "Request, pads driven", span(y - x for x, y in mine)
    yield "Host byte in the FIFO to pads driven", since([x for x, _ in mine], R.host("in"))
    yield "Line edge to host byte", since(R.host("out", evt=False), sorted(a + b), 500)


# ---- several engines
@m("multi-uart-spi")
def _(R, o, hz):
    yield from (("UART: " + a, b) for a, b in utx(R, "uo0", 50, 10, 0))
    yield from (("SPI: " + a, b) for a, b in spi(R, {}, e=2))


@m("multi-c2-full")
def _(R, o, hz):
    yield from (("UART: " + a, b) for a, b in utx(R, "uo0", 50, 10, 1))
    yield "SPI: SCK edge to MISO change", since(R.edges("uio2"), R.edges("uio3"), 14)
    yield "I2C: SCL fall to SDA driven or released", since(R.edges("oe5"), R.edges("uio6", "f"), 60)


@m("multi-can-uart", "multi-can2b-uart", "multi-listen-uart")
def _(R, o, hz):
    yield from (("UART: " + a, b) for a, b in utx(R, "uo0", 50, 10, 2))
    yield from (("CAN: " + a, b) for a, b in find("can-legacy")(R, {}, hz))


@m("multi-spi-pair-mon")
def _(R, o, hz):
    yield from spi(R, {})
    yield "Target: SCK edge to MISO change", since(R.edges("uio2"), R.edges("uio3"), 14)
    yield "Monitor: last SCK edge to host byte", since(sorted(R.host("out", 2, evt=False) + R.host("out", 3, evt=False)), R.edges("uio3"), 60)


@m("multi-uart-mon")
def _(R, o, hz):
    yield from utx(R, "uo0", 50, 10)
    a = max(("ui7", "ui6", "ui0"), key=lambda s: len(R.edges(s)))
    st = frames(R.edges(a, "f"), 470)
    yield "Monitor: start bit to host byte", lat(st, sorted(R.host("out", 2) + R.host("out", 3)), 700)


@m("multi-i2c-mon")
def _(R, o, hz):
    yield from I2c(R).bus()
    yield "Monitor: ninth SCL rise to host byte", since(R.host("out", 1, evt=False), R.edges("uio6", "r"), 600)


@m("multi-i2c-pair")
def _(R, o, hz):
    yield from I2c(R).bus()
    yield "Target: SCL fall to SDA driven", since(R.edges("oe1", "r"), R.edges("uio6", "f"), 60)


@m("multi-meter-freq")
def _(R, o, hz):
    yield "Meter: record of 2 bytes", span(x for x in steps(R.host("out", 0, evt=False)) if x < 12)
    q = R.host("out", 1, evt=False)
    yield "Counter: window to next window", span(steps(q[::4]))


@m("multi-jtag-pair")
def _(R, o, hz):
    yield from find("jtag-ctrl-4m17")(R, o, hz)
    yield "TAP: TCK rise to TDO change", since(R.edges("uio2"), R.edges("uio3", "r"), 60)


@m("multi-swd-pair")
def _(R, o, hz):
    r = R.edges("uio3", "r")
    yield "SWCLK period", period(r)
    yield "Target: SWCLK edge to SWDIO driven (ACK)", since(R.edges("oe4", "r"), R.edges("uio3"), 200)
    yield "Last SWCLK edge to host byte", since(R.host("out", 0, evt=False), R.edges("uio3"), 300)


@m("multi-ps2-pair")
def _(R, o, hz):
    s = "uio6" if len(R.edges("uio6")) > 4 else "uio4"
    f = R.edges(s, "f")
    yield "Clock period", period([t for t in f])
    yield "Last clock edge to host byte", since(R.host("out", 0, evt=False), R.edges(s), 6000)


@m("multi-mdio-pair")
def _(R, o, hz):
    yield from find("mdio-ctrl-c22")(R, o, hz)
    yield "PHY: MDC edge to MDIO driven", since(R.edges("oe7", "r"), R.edges("uio6"), 60)


@m("multi-lp-crc")
def _(R, o, hz):
    yield "Link pulse", pulses(R.wave("uio0"), 1)
    yield "Pulse spacing", span(x for x in steps(R.edges("uio0", "r")) if x < 7000)
    yield "Pulse to host entry of the receiver", since(R.host("out", 1), R.edges("uio0", "r"))
    yield "CRC: byte to next byte", span(x for x in steps(R.host("in", 2)) if x < 100)
