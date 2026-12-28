# Records sigrok cases from the cocotb tests (docs/spec/sigrok_check.md); no-op unless JSPE_SIGROK_OUT is set.
import inspect
import json
import os

from cocotb.utils import get_sim_time

OUT = os.environ.get("JSPE_SIGROK_OUT")


def now():
    return get_sim_time(unit="ns")


def at(b, cycle):
    # sim ns of a bench (ISS) cycle
    return now() + (cycle - b.now) * 20


def case(family, pd, ann, expected, t0, parse="hex", label="", t1=None, div=1, scale=1, tail=0, contains=False):
    # pd: sigrok -P stack, channels written as @uo0 / @ui7 / @uio4; expected: what the parser must return for the
    # annotation lines `ann` over [t0, t1] (sim ns); div: sample every 10 * div ns; scale: sigrok is told time runs
    # `scale` times slower (for decoders with a fixed bit rate); tail: ns of the last levels held after t1;
    # contains: expected must appear as one run inside the decoded items (framing bytes around it not compared)
    if not OUT:
        return
    test = next(("%s.%s" % (os.path.basename(f.filename)[:-3], f.function)
                 for f in inspect.stack() if f.function.startswith("test_")), "?")
    with open(OUT, "a") as f:
        f.write(json.dumps(dict(test=test, family=family, pd=pd, ann=ann, expected=expected, t0=t0,
                                t1=now() if t1 is None else t1, parse=parse, label=label, div=div, scale=scale,
                                tail=tail, contains=contains)) + "\n")


def uart(pad, expected, t0, baud, dbits=8, parity="none", family="UART", label="", opts="", **kw):
    # parity / framing errors and warnings are annotation lines too: they fail the hex parser
    pd = "uart:rx=@%s:baudrate=%d:data_bits=%d:parity=%s:format=hex%s" % (pad, round(baud), dbits, parity, opts)
    case(family, pd, "uart=rx-data:rx-parity-err:rx-warnings", list(expected), t0,
         label=label or "%s %d %d%s" % (pad, round(baud), dbits, parity[0].upper()), **kw)


def spi(mosi, miso, t0, mode, lsb=0, wl=8, label="", family="SPI", sck="uio3", cs="uio0", si="uio1", so="uio2",
        cs_high=False, **kw):
    # one case per data line; None skips a line, cs=None decodes without chip select; a decoder warning fails the hex parser
    for line, pad, exp in (("mosi", si, mosi), ("miso", so, miso)):
        if exp is None:
            continue
        pd = "spi:clk=@%s:%s=@%s%s:cpol=%d:cpha=%d:bitorder=%s:wordsize=%d%s" % (
            sck, line, pad, ":cs=@" + cs if cs else "", mode >> 1, mode & 1, "lsb-first" if lsb else "msb-first", wl,
            ":cs_polarity=active-high" if cs_high else "")
        case(family, pd, "spi=%s-data:warnings" % line, list(exp), t0,
             label=("%s %s mode %d%s WL %d" % (label, line.upper(), mode, " LSB" if lsb else "", wl)).strip(), **kw)


I2C_ANN = "i2c=start:repeat-start:stop:ack:nack:address-read:address-write:data-read:data-write:warnings"


def i2c(expected, t0, label="", family="I2C", scl="uio6", sda="uio5", parse="i2c", **kw):
    # expected: "S" (also repeated), (byte, ack bit), "P"; address bytes unshifted. parse "i2cb": (byte, ack) only,
    # "i2cd": bytes only
    pd = "i2c:scl=@%s:sda=@%s:address_format=unshifted" % (scl, sda)
    case(family, pd, I2C_ANN, [list(x) if isinstance(x, tuple) else x for x in expected], t0, parse=parse,
         label=label, **kw)


CAN_ANN = "can=id:ext-id:full-id:dlc:data:warnings"


def can(frames, t0, bit=100, label="", pad="uio4", **kw):
    # frames: (identifier, extended, data bytes) in bus order; bit time in clk of 20 ns
    exp = []
    for ident, ext, data in frames:
        exp += ["id %s%d" % ("x" if ext else "", ident), "len %d" % len(data)] + list(data)
    case("CAN", "can:can_rx=@%s:nominal_bitrate=%d" % (pad, 50e6 // bit), CAN_ANN, exp, t0, parse="can",
         label=label or "%d kbit/s" % (50e3 // bit), **kw)


# the error classes are lines too: any of them differs from the expected packets
USB_ANN = "usb_packet=sync-err:crc5-err:crc16-err:" + ":".join("packet-" + p for p in (
    "out", "in", "sof", "setup", "data0", "data1", "ack", "nak", "stall", "pre", "err", "invalid", "reserved"))


USB_PIDS = {0xE1: "OUT", 0x69: "IN", 0xA5: "SOF", 0x2D: "SETUP", 0xC3: "DATA0", 0x4B: "DATA1", 0xD2: "ACK",
            0x5A: "NAK", 0x1E: "STALL", 0x3C: "PRE"}


def usb_text(p):
    # packet bytes -> the `usb_packet` packet line
    name = USB_PIDS[p[0]]
    if name in ("OUT", "IN", "SETUP"):
        return "%s ADDR %d EP %d" % (name, p[1] & 0x7F, p[1] >> 7 | (p[2] & 7) << 1)
    if name == "SOF":
        return "SOF %d" % (p[1] | (p[2] & 7) << 8)
    if name.startswith("DATA"):
        return "%s [ %s]" % (name, "".join("%02X " % v for v in p[1:-2]))
    return name


def usb_lines(p, bad_crc=False, sent=None):
    # expected lines of one packet; only a packet its test marks bad_crc, with the CRC-16 it sent, has the error line.
    # The CRC of an unmarked packet is not looked at here, so an error on it fails the case
    if not bad_crc:
        return [usb_text(p)]
    assert p[-2] | p[-1] << 8 == sent, "the packet does not carry the CRC 0x%04X" % sent
    return ["CRC16 ERROR: 0x%04X" % sent, usb_text(p)]


def usb_host_log(log, start, bit=32):
    # packet lines of a UsbHost wire log from cycle `start`, by the repo's own reference decoder
    from models import usb_decode
    return [usb_text(p[2]) for p in usb_decode(log, bit, start)]


def usb(expected, t0, label="", **kw):
    # low speed, D+ uio4, D- uio5; the images run 32 clk per bit with a 20 ns clock (built for 48 MHz)
    case("USB low speed", "usb_signalling:dp=@uio4:dm=@uio5:signalling=low-speed,usb_packet:signalling=low-speed",
         USB_ANN, expected, t0, parse="text", label=label, scale=50 / 48, **kw)
