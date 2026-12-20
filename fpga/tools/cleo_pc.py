#!/usr/bin/env python3
# PC side of the FPGA's PC mode (sw3 up): host/jspe.py, the RP2350's loader, over the Arty's USB-UART. Needs pyserial.
import argparse, os, sys, tempfile, time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "host")]
import jspe                                                     # noqa: E402
from jspe_asm import AsmError, assemble                         # noqa: E402


class PcTime:
    # the MicroPython time calls jspe.py uses
    ticks_ms = staticmethod(lambda: int(time.monotonic() * 1000))
    ticks_diff = staticmethod(lambda a, b: a - b)
    sleep_us = staticmethod(lambda us: time.sleep(us / 1e6))


class SerialPort:
    # the FPGA holds bytes back while H_RDY is high and lets one through every 50 ms if it stays high, so no CTS here
    def __init__(self, ser):
        self.s = ser

    def cmd(self, b):
        self.s.write(bytes(b))

    cmd_noflow = cmd

    def flow(self, on):
        pass

    def data(self, b):
        self.s.write(bytes(b).replace(b"\x1b", b"\x1b\x1b"))

    def txdone(self):
        self.s.flush()
        return True

    def read(self):
        return self.s.read(self.s.in_waiting or 1)


class PcLink(jspe.Link):
    timeout_ms = 1500

    def __init__(self, ser, clk_hz):
        jspe.time = PcTime
        jspe.Parser.__init__(self)
        self.clk_hz, self.B, self.port = clk_hz, 16, SerialPort(ser)


def show(k):
    for n in k.notes:
        print("chip notice 0x%02x" % n + (" (engine overrun)" if n >> 2 == 0x20 else " (link error)" if n == 0x8C else ""))
    for e, c, _ in k.events:
        print("engine %s event %d" % (e, c))
    for e in sorted(k.rx, key=str):
        d = bytes(k.rx[e])
        print("engine %s data: %s  %r" % (e, d.hex(" "), d))
    k.notes, k.events, k.rx = [], [], {}


def build(files, options, clk_hz):
    # CLK_HZ follows --clk unless -D sets it; a program without a CLK_HZ constant is assembled as it is
    defs = {}
    for d in options:
        n, eq, v = d.partition("=")
        if not eq:
            raise ValueError("-D %s: write it as NAME=VALUE" % d)
        defs[n] = v
    if not any(n.split(":")[-1] == "CLK_HZ" for n in defs):
        try:
            return assemble(files, dict(defs, CLK_HZ=str(clk_hz)))
        except AsmError as e:
            if "CLK_HZ matches no .equ" not in str(e):
                raise
    return assemble(files, defs)


EST = ("running", "waiting", "overrun", "trap", "halted", "data to read by the engine", "data for the PC")      # bits 9-15


def status(k):
    r = k.rdreg
    sm, pins, feed, erx = r(0x02), r(0x05), r(0x0C), r(0x23)
    print("link: %d clk per bit" % (16, 8, 4, 16)[r(0x01) & 3])
    for e in range(4):
        v = r(0x08 + e)
        f = [n for i, n in enumerate(EST) if v >> (9 + i) & 1]
        print("engine %d: PC %d, %s" % (e, v & 511, ", ".join(f if v >> 9 & 1 else ["stopped"] + f)))
    print("memory slots 0-3: engines %s (0x%02x)" % (" ".join(str(sm >> 2 * s & 3) for s in range(4)), sm & 255))
    print("signals G7-G0: {:08b}".format(r(0x03) & 255))
    print("inputs: ui_in {:08b}, uio {:08b}".format(pins & 255, pins >> 8))
    print("feeder: " + ("on, engine %d, %d bytes left" % (feed >> 1 & 3, r(0x0E)) if feed & 1 else "off"))
    print("Ethernet receiver: %s, %d frames dropped%s" % ("on" if r(0x20) & 1 else "off", erx & 255,
                                                          ", data lost" if erx >> 8 & 1 else ""))


def stop(k):
    # before any reply is asked for: a full stream holds H_RDY high, and the reset empties it (HOSTIF 6)
    k.op_noflow(0x2F)
    k.op_noflow(0x5F)
    k.sync()
    left = [e for e in range(4) if k.rdreg(0x08 + e) >> 9 & 1]
    if left:
        raise ValueError("still running: engines %s" % left)
    print("engines 0-3 stopped and reset")


def main():
    ap = argparse.ArgumentParser(description="Load and drive programs on the Cleo FPGA (PC mode, sw3 up)")
    ap.add_argument("--port", default="/dev/ttyUSB1", help="the Arty's second serial port (Windows: COMx)")
    ap.add_argument("--clk", type=int, default=50, choices=(50, 40), help="MHz; 40 with sw2 up")
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sync", help="check the link")
    sub.add_parser("status", help="print what every engine is doing")
    sub.add_parser("stop", help="stop and reset all engines; the program stays in memory")
    p = sub.add_parser("load", help="assemble (.s) or take a .bin, load it and run it")
    p.add_argument("files", nargs="+")
    p.add_argument("-D", action="append", default=[], metavar="NAME=VALUE", help="program option; CLK_HZ follows --clk by itself")
    p.add_argument("--send", metavar="E:HEX", help="then send bytes to engine E, e.g. 0:48656c6c6f")
    p.add_argument("--listen", type=float, default=0.5, metavar="S", help="print what comes back for S seconds")
    p = sub.add_parser("send", help="send bytes to an engine, e.g. send 0 48656c6c6f")
    p.add_argument("engine", type=int, choices=(0, 1, 2, 3))
    p.add_argument("hex")
    p.add_argument("--listen", type=float, default=0.5, metavar="S")
    p = sub.add_parser("listen", help="print what the chip sends")
    p.add_argument("listen", type=float, metavar="S")
    a = ap.parse_args()
    try:
        import serial
    except ImportError:
        sys.exit("pyserial is missing: pip install pyserial")
    clk = a.clk * 1_000_000
    try:
        ser = serial.Serial(a.port, baudrate=clk // 16, timeout=0.02)
    except serial.SerialException as e:
        sys.exit("cannot open %s: %s" % (a.port, e))
    ser.reset_input_buffer()
    try:
        run(PcLink(ser, clk), a)
    except FileNotFoundError as e:
        sys.exit("file not found: %s (run this in the project folder)" % e.filename)
    except (ValueError, AsmError) as e:
        sys.exit("cleo_pc: %s" % e)
    except OSError as e:
        sys.exit("no link to the chip (%s): SW3 up? SW2 %s? JP2 open? Then press BTN0 and try again" % (e, "up" if a.clk == 40 else "down"))


def parse_send(s):
    e, _, h = s.partition(":")
    if e not in ("0", "1", "2", "3") or not h:
        raise ValueError("--send %s: write it as ENGINE:HEX with engine 0-3, e.g. 0:48656c6c6f" % s)
    return int(e), bytes.fromhex(h)


def run(k, a):
    if a.cmd == "stop":
        stop(k)
    if a.cmd in ("sync", "load", "status"):
        k.sync()
        print("link ok, chip ID 0x%04x" % jspe.ID)
    if a.cmd == "load":
        first = parse_send(a.send) if a.send else None
        if any(f.endswith(".bin") for f in a.files):
            if len(a.files) > 1 or a.D:
                raise ValueError("a .bin is loaded as it is: give it alone, without -D")
            k.load(a.files[0])
        else:
            img = build(a.files, a.D, k.clk_hz)
            with tempfile.TemporaryDirectory() as td:
                path = os.path.join(td, "image.bin")
                with open(path, "wb") as f:
                    f.write(img.bin_bytes())
                k.load(path)
        print("loaded, read back and started")
        if first:
            k.send(*first)
    if a.cmd == "status":
        status(k)
    if a.cmd == "send":
        k.send(a.engine, bytes.fromhex(a.hex))
    end = time.monotonic() + getattr(a, "listen", 0)
    while time.monotonic() < end:
        k.poll()
    show(k)


if __name__ == "__main__":
    main()
