#!/usr/bin/env python3
# USB/IP server exporting the Cleo USB low-speed device (usb_ls.s) as it runs in the simulator: every URB becomes
# packets on D+/D- (the host model of sw/tests/usb_host.py), the RP2350's part is that file's Rp2350. On Linux:
#   usbip list -r 127.0.0.1 ; sudo modprobe vhci-hcd ; sudo usbip attach -r 127.0.0.1 -b 1-1      (docs/10_verification.md)
import argparse
import os
import select
import socket
import struct
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [os.path.join(ROOT, "sw"), os.path.join(ROOT, "sw", "tests")]
from harness import prog                                                       # noqa: E402
from jspe_iss import Chip, HostLink                                            # noqa: E402
from models import USB_PID, UsbHostLine, usb_token, usb_crc16_reg              # noqa: E402
from usb_host import UsbHost, Rp2350, bus_state, req, REPORTS                  # noqa: E402

VERSION, BUSID, ADDR = 0x0111, b"1-1", 7
EPIPE, EPROTO, ECONNRESET = -32, -71, -104
SPEED_LOW = 1


class Line(UsbHostLine):
    # as the model, but segments already past are dropped: the clock only moves forward, and a session is long
    def state(self, t):
        s = self.segs
        while s and s[0][1] <= t:
            del s[0]
        return s[0][2] if s and s[0][0] <= t else None


def firmware(img, send, queued, keys):
    rp = Rp2350(img, send, queued, lat=300, link_b=4)
    rp.reports = [list(x) for x in REPORTS] if keys else []
    return rp


class IssBus:
    # the program on the instruction-set simulator; the chip's clock only runs while a transfer is on the bus
    def __init__(self, keys=False):
        img = prog("usb_ls", MEMWORDS=512)
        self.chip = c = Chip(direct=False)
        c.boot(img, phase=0)
        self.hl = HostLink(16)
        self.idle(800)                             # boot() held H_RX low (a break): let its notice pass
        self.hl.send(bytes([0x1B, 0x72, 0x01, 2, 0]))       # host link to 4 clk per bit: shorter buffer writes
        self.idle(2000)
        self.hl.B = 4
        self.idle(200)
        self.hl.got = []
        self.rp = firmware(img, self.hl.send, lambda: len(self.hl.q), keys)
        self.host = UsbHost(full=None)
        self.host.line = Line(self.host.bit)

    def idle(self, n):
        for _ in range(n):
            self.chip.step(self.hl.level(self.chip) << 3, 0x20)
            self.hl.sample(self.chip)

    def run(self, job, max_clk=3_000_000):
        h, c, hl = self.host, self.chip, self.hl
        out = []

        def wrap():
            out.append((yield from job))
        h.gen, h.done, h.wake = wrap(), False, 0
        end = c.cycle + max_clk
        while not h.done:
            assert c.cycle < end, "bus transfer did not finish"
            t = c.cycle
            st, chip = bus_state(c.uio_out, c.uio_oe, h.drive(t))
            h.tick(t, st, chip)
            self.rp.tick(t, st, hl.got)
            c.step(hl.level(c) << 3, st[0] << 4 | st[1] << 5)
            hl.sample(c)
        assert not h.clash, "host and chip drove the bus together"
        return out[0]


class Device:
    # the USB host side of one attached device
    def __init__(self, bus):
        self.bus, self.tog = bus, {}
        self.reset()
        self.desc = bytes(self.control(req(0x80, 6, 0x0100, 0, 18))[1])
        head = self.control(req(0x80, 6, 0x0200, 0, 9))[1]
        self.config = bytes(self.control(req(0x80, 6, 0x0200, 0, head[2]))[1])

    def reset(self):
        # bus reset and SET_ADDRESS: the exporting side does this; the attaching kernel never sends SET_ADDRESS on
        h = self.bus.host

        def job():
            yield from h.bus_reset()
            yield from h.control_write(0, req(0x00, 5, ADDR, 0, 0))
            yield from h.idle(60)
        self.tog = {}
        self.bus.run(job())

    def control(self, setup):
        # -> (status, data)
        h = self.bus.host

        def job():
            if setup[0] & 0x80:
                r = yield from h.control_read(ADDR, setup)
            else:
                # no data stage is sent: the firmware takes none, and answers such a request with STALL
                yield from h.line_keepalive()
                yield from h.setup_txn(ADDR, setup)
                r = yield from h.in_txn(ADDR, 0, 1)
            yield from h.idle(20)
            return r
        r = self.bus.run(job())
        if r == "STALL":
            return EPIPE, b""
        if setup[0] == 0 and setup[1] == 9:                  # SET_CONFIGURATION: data toggles restart
            self.tog = {}
        return 0, bytes(r)

    def interrupt_in(self, ep):
        # one IN poll; None = NAK
        h = self.bus.host

        def job():
            r = yield from h.send([usb_token("IN", ADDR, ep)])
            if r is None or not r[3] or len(r[2]) < 3 or usb_crc16_reg(r[2][1:]) != 0xB001:
                yield from h.idle(20)
                return None
            yield from h.handshake("ACK")
            yield from h.idle(20)
            if r[2][0] != USB_PID["DATA1" if self.tog.get(ep) else "DATA0"]:
                return None
            self.tog[ep] = not self.tog.get(ep)
            return bytes(r[2][1:-2])
        return self.bus.run(job())

    # ---------------- USB/IP records
    def interfaces(self):
        c, i, out = self.config, 0, []
        while i < len(c) and c[i]:
            if c[i + 1] == 4:
                out.append(c[i + 5:i + 8])
            i += c[i]
        return out

    def record(self):
        d = self.desc
        vid, pid, bcd = struct.unpack("<HHH", d[8:14])
        return struct.pack(">256s32sIIIHHH6B", b"/sys/devices/cleo/usb1/1-1", BUSID, 1, 2, SPEED_LOW, vid, pid, bcd,
                           d[4], d[5], d[6], self.config[5], d[17], len(self.interfaces()))


def recv(conn, n):
    b = b""
    while len(b) < n:
        x = conn.recv(n - len(b))
        if not x:
            raise ConnectionError("closed")
        b += x
    return b


def urbs(conn, dev, log):
    waiting = {}                                              # seqnum -> endpoint: interrupt INs the device NAKed

    def ret(seq, status, data=b"", n=None):
        conn.sendall(struct.pack(">5IiiiiI8x", 3, seq, 0, 0, 0, status, len(data) if n is None else n, 0, 0, 0) + data)

    while True:
        if not select.select([conn], [], [], 0.05)[0]:
            if dev.bus.rp.reports:                            # keys to type: keep polling
                for seq, ep in list(waiting.items()):
                    data = dev.interrupt_in(ep)
                    if data is not None:
                        del waiting[seq]
                        log("interrupt ep%d -> %s" % (ep, data.hex()))
                        ret(seq, 0, data)
            continue
        h = recv(conn, 48)
        cmd, seq, _, direction, ep = struct.unpack(">5I", h[:20])
        if cmd == 2:                                          # UNLINK
            victim = struct.unpack(">I", h[20:24])[0]
            status = ECONNRESET if waiting.pop(victim, None) is not None else 0
            conn.sendall(struct.pack(">5Ii24x", 4, seq, 0, 0, 0, status))
            continue
        assert cmd == 1, "unknown USB/IP command %d" % cmd
        length = struct.unpack(">i", h[24:28])[0]
        setup = list(h[40:48])
        out = recv(conn, length) if direction == 0 and length else b""
        t = time.time()
        if ep == 0:
            if setup[0] == 0 and setup[1] == 5:               # SET_ADDRESS: kept on this side
                status, data = 0, b""
            else:
                status, data = dev.control(setup)
            log("control %s -> status %d, %d bytes, %.1f s" % (bytes(setup).hex(), status, len(data), time.time() - t))
            if direction:
                ret(seq, status, data[:length])
            else:
                ret(seq, status, n=0 if status else len(out))
        elif direction:
            data = dev.interrupt_in(ep)
            if data is None:
                waiting[seq] = ep
                log("interrupt ep%d -> NAK, held" % ep)
            else:
                log("interrupt ep%d -> %s" % (ep, data.hex()))
                ret(seq, 0, data[:length])
        else:
            ret(seq, EPROTO)


def serve(conn, dev, log):
    version, code, _ = struct.unpack(">HHI", recv(conn, 8))
    assert version == VERSION, "USB/IP version %04x" % version
    if code == 0x8005:                                        # OP_REQ_DEVLIST
        ifs = b"".join(i + b"\0" for i in dev.interfaces())
        conn.sendall(struct.pack(">HHII", VERSION, 0x0005, 0, 1) + dev.record() + ifs)
        log("device list sent")
    elif code == 0x8003:                                      # OP_REQ_IMPORT
        busid = recv(conn, 32).rstrip(b"\0")
        if busid != BUSID:
            conn.sendall(struct.pack(">HHI", VERSION, 0x0003, 1))
            return
        dev.reset()
        conn.sendall(struct.pack(">HHI", VERSION, 0x0003, 0) + dev.record())
        log("attached")
        urbs(conn, dev, log)


def listen(port):
    s = socket.socket()
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", port))
    s.listen(4)
    return s


def run(srv, dev, log, connections=None):
    # one connection at a time; connections: stop after that many (None = for ever)
    n = 0
    while connections is None or n < connections:
        conn = srv.accept()[0]
        conn.setsockopt(socket.IPPROTO_TCP, socket.TCP_NODELAY, 1)
        # the kernel's vhci driver keeps this socket after `usbip attach` exits
        try:
            serve(conn, dev, log)
        except ConnectionError:
            log("detached")
        finally:
            conn.close()
        n += 1


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--port", type=int, default=3240)
    ap.add_argument("--keys", action="store_true",
                    help="type 'abcde' once configured (an attached machine receives the key presses)")
    a = ap.parse_args()

    def log(m):
        print(m, flush=True)
    log("enumerating the device on the simulator ...")
    dev = Device(IssBus(a.keys))
    log("device %s" % dev.desc.hex())
    log("config %s" % dev.config.hex())
    srv = listen(a.port)
    log("listening on 127.0.0.1:%d" % a.port)
    run(srv, dev, log)


if __name__ == "__main__":
    main()
