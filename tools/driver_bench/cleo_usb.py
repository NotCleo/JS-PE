# USB side of the bench: scripts/usbip_cleo.py with three HID devices and switchable faults. The chip runs usb_ls.s on
# the instruction-set simulator; the server is the USB host controller, so it meets a wire fault first (3 tries, then
# -EPROTO) and the guest's kernel sees its verdict. A request that is answered with NAK stays open until the kernel cancels it.
import copy
import os
import select
import struct
import sys
import threading
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(ROOT, "scripts"))
import usbip_cleo as U                                                         # noqa: E402 (sets sys.path)
import usb_host as H                                                           # noqa: E402
from models import USB_PID, usb_crc16_reg, usb_token                           # noqa: E402

PORT = 3240


# ---------------- the three devices: report descriptor, interface protocol, reports of the test
MOUSE = [0x05, 0x01, 0x09, 0x02, 0xA1, 0x01, 0x09, 0x01, 0xA1, 0x00, 0x05, 0x09, 0x19, 0x01, 0x29, 0x03, 0x15, 0x00,
         0x25, 0x01, 0x95, 0x03, 0x75, 0x01, 0x81, 0x02, 0x95, 0x01, 0x75, 0x05, 0x81, 0x01, 0x05, 0x01, 0x09, 0x30,
         0x09, 0x31, 0x15, 0x81, 0x25, 0x7F, 0x75, 0x08, 0x95, 0x02, 0x81, 0x06, 0xC0, 0xC0]
VENDOR = [0x06, 0x00, 0xFF, 0x09, 0x01, 0xA1, 0x01, 0x09, 0x02, 0x15, 0x00, 0x26, 0xFF, 0x00, 0x75, 0x08, 0x95, 0x04,
          0x81, 0x02, 0xC0]
KEYS = [[0, 0, k, 0, 0, 0, 0, 0] for k in (4, 0, 5, 0)]                  # a down, up, b down, up
HID = {
    "keyboard": (H.REPORT_DESC, 1, 1, KEYS, "KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0"),
    "mouse": (MOUSE, 1, 2, [[1, 0, 0], [0, 5, 0xFD]], "KEY_272=1 | KEY_272=0 REL_0=5 REL_1=-3"),
    "generic": (VENDOR, 0, 0, [[1, 2, 3, 4], [5, 6, 7, 8]], "01020304 05060708"),
}


def descriptors(kind):
    rep, sub, proto = HID[kind][:3]
    cfg = ([9, 2, 34, 0, 1, 1, 0, 0xA0, 50] + [9, 4, 0, 0, 1, 3, sub, proto, 0] +
           [9, 0x21, 0x11, 0x01, 0, 1, 0x22, len(rep), 0] + [7, 5, 0x81, 3, 8, 0, 10])
    return {1: list(H.DEV_DESC), 2: cfg, 0x22: list(rep)}


class Firmware(H.Rp2350):
    # the RP2350's part. Faults: stall = {descriptor type or "config": how many times}, mute = descriptor type never
    # answered, bad_crc = (descriptor type, data packet, times), toggle = reports after which the data toggle stays
    def __init__(self, img, send, queued, kind):
        super().__init__(img, send, queued, lat=300, link_b=4)
        self.reports, self.desc = [], descriptors(kind)
        self.stall, self.mute, self.bad_crc, self.toggle = {}, None, None, set()
        self.asked, self.packet, self.nrep, self.fix, self.led = None, 0, 0, None, False

    def take(self, what):
        n = self.stall.get(what, 0)
        self.stall[what] = n - 1
        return n > 0

    def setup(self, s):
        bm, br, kind, wl = s[0], s[1], s[3], s[6] | s[7] << 8
        self.asked, self.packet = None, 0
        if br == 6 and bm in (0x80, 0x81):
            self.asked = kind
            if self.mute == kind:
                return None
            if self.take(kind) or kind not in self.desc:
                return self.arm(0, stall=True)
            self.stale, self.tog0, self.after = None, 1, None
            d = self.desc[kind][:wl]
            self.chunks = [d[i:i + 8] for i in range(0, len(d), 8)]
            if len(d) % 8 == 0 and len(d) < wl:
                self.chunks.append([])
            return self.next_chunk()
        if br == 9 and bm == 0 and self.take("config"):
            return self.arm(0, stall=True)
        if br == 9 and bm == 0x21 and wl:               # SET_REPORT (the LEDs): the status stage follows the data
            self.stale, self.tog0, self.after, self.chunks, self.led = None, 1, None, [], True
            return None
        return super().setup(s)

    def arm(self, ep, pid=None, data=(), stall=False):
        super().arm(ep, pid, data, stall)
        if ep == 0 and not stall and self.asked is not None:
            if self.bad_crc and self.bad_crc[:2] == (self.asked, self.packet) and self.bad_crc[2]:
                # the CRC preset in the chip's buffer is wrong, so the chip itself sends a wrong CRC16
                good, bad = self.words, list(self.words)
                bad[1] ^= 0x0100
                self.wrmem(self.inbuf, bad)
                self.fix = good
            self.packet += 1

    def crc_seen(self):
        # the host dropped a packet: a one-time error is over
        if self.bad_crc and self.fix:
            self.bad_crc = self.bad_crc[:2] + (self.bad_crc[2] - 1,)
            if not self.bad_crc[2]:
                self.wrmem(self.inbuf, self.fix)
                self.fix = None

    def event(self, ev, pkt):
        was = self.tog1
        n = len(self.reports)
        super().event(ev, pkt)
        if self.led and ev == H.EV_OK and pkt[-1] == USB_PID["OUT"]:
            self.led = False
            self.todo[-1] = (self.now + self.lat + 1, lambda: self.after_fence(lambda: self.arm(0, "DATA1")))
        if len(self.reports) < n:
            self.nrep += 1
            if self.nrep in self.toggle:
                self.tog1 = was


class Cancelled(Exception):
    pass


class HostController(H.UsbHost):
    # in_txn as in usb_host.py; NAK is retried for ever, and wire errors are counted and written down
    fw, notes = None, None

    def in_txn(self, addr, ep, tog, max_nak=0, poll_gap=30):
        errs = 0
        while True:
            r = yield from self.send([usb_token("IN", addr, ep)])
            if r is None or not r[3] or r[2][0] in (USB_PID["DATA0"], USB_PID["DATA1"]) and usb_crc16_reg(r[2][1:]) != 0xB001:
                errs += 1
                self.notes.append("no answer" if r is None else "CRC16 error")
                assert errs < 3, "three errors in a row"
                self.fw.crc_seen()
                yield from self.idle(60)
                continue
            pid = r[2][0]
            if pid == USB_PID["NAK"]:
                self.naks += 1
                yield from self.idle(poll_gap)
                continue
            if pid == USB_PID["STALL"]:
                self.notes.append("STALL")
                return "STALL"
            yield from self.handshake("ACK")
            if pid != USB_PID["DATA1" if tog else "DATA0"]:
                self.notes.append("wrong toggle, dropped")
                continue
            if ep == 0:
                yield from self.idle(45)                # the firmware arms the next packet meanwhile: no NAK round
            return r[2][1:-2]


class Device(U.Device):
    def __init__(self, bus):
        # the record that the server lists comes from the tables: no enumeration before the kernel's own
        self.bus, self.tog = bus, {}
        self.desc, self.config = bytes(bus.rp.desc[1]), bytes(bus.rp.desc[2])
        self.reset()

    def control(self, setup, data=b""):
        if not data:
            return super().control(setup)
        h = self.bus.host

        def job():
            yield from h.line_keepalive()
            yield from h.setup_txn(U.ADDR, setup)
            yield from h.out_txn(U.ADDR, 0, 1, list(data))
            yield from h.in_txn(U.ADDR, 0, 1)
            yield from h.idle(20)
        self.bus.run(job())
        return 0, b""


class Bus(U.IssBus):
    def __init__(self, kind):
        super().__init__()
        self.rp = Firmware(self.rp_img, self.hl.send, lambda: len(self.hl.q), kind)
        h = HostController(full=None)
        h.line, h.fw, h.notes = U.Line(h.bit), self.rp, []
        self.host, self.pads_off, self.check, self.wave = h, False, lambda: None, []

    def run(self, job, max_clk=0):
        h, c, hl = self.host, self.chip, self.hl
        out = []

        def wrap():
            out.append((yield from job))
        h.gen, h.done, h.wake, n = wrap(), False, 0, 0
        while not h.done:
            t = c.cycle
            st, chip = H.bus_state(c.uio_out, 0 if self.pads_off else c.uio_oe, h.drive(t))
            if not self.wave or self.wave[-1][2:] != (st[0], st[1], int(chip)):
                self.wave.append((t, None, st[0], st[1], int(chip)))
            h.tick(t, st, chip)
            self.rp.tick(t, st, hl.got)
            c.step(hl.level(c) << 3, st[0] << 4 | st[1] << 5)
            hl.sample(c)
            n += 1
            if n % 512 == 0:
                self.check()
        assert not h.clash, "host and chip drove the bus together"
        return out[0]


class Server:
    # one device; records every request with its result
    warm = False

    def __init__(self, kind, log):
        prog = U.prog
        img = prog("usb_ls", MEMWORDS=512)
        Bus.rp_img = img
        self.kind, self.bus = kind, Bus(kind)
        self.dev = Device(self.bus)
        while not Server.warm:                          # PyPy: the first requests of a process are the slow ones
            for _ in range(3):
                self.dev.control(H.req(0x81, 6, 0x2200, 0, 255))
            Server.warm = True
        self.log, self.reqs, self.last, self.conn = log, [], time.monotonic(), None
        self.unplug_at = None                          # (descriptor type, packets): the pads go off there
        self.sock = U.listen(PORT)
        threading.Thread(target=self.serve, daemon=True).start()

    def serve(self):
        while True:
            try:
                self.conn = self.sock.accept()[0]
            except OSError:
                return
            self.conn.setsockopt(6, 1, 1)
            try:
                version, code, _ = struct.unpack(">HHI", U.recv(self.conn, 8))
                U.recv(self.conn, 32)
                self.dev.reset()
                self.conn.sendall(struct.pack(">HHI", U.VERSION, 0x0003, 0) + self.dev.record())
                self.urbs()
            except (ConnectionError, OSError, ValueError):
                pass
            finally:
                self.conn.close()
                self.conn = None

    def close(self):
        self.detach()
        self.sock.shutdown(2)                           # wakes the thread in accept(): the port is free at once
        self.sock.close()

    def detach(self):
        c = self.conn
        if c:
            try:
                c.shutdown(2)
            except OSError:
                pass
        end = time.monotonic() + 5
        while self.conn and time.monotonic() < end:
            time.sleep(0.02)

    def ret(self, seq, status, data=b"", n=None):
        self.conn.sendall(struct.pack(">5IiiiiI8x", 3, seq, 0, 0, 0, status, len(data) if n is None else n, 0, 0, 0) + data)

    def unlinked(self):
        # while a transfer runs: has the kernel cancelled something? Only the running one can be cancelled there
        fw = self.bus.rp
        if self.unplug_at and self.unplug_at[0] == fw.asked and fw.packet > self.unplug_at[1]:
            self.bus.pads_off = True
        if select.select([self.conn], [], [], 0)[0]:
            head = self.conn.recv(20, 2)                # MSG_PEEK
            if not head:
                raise ConnectionError("closed")
            if len(head) == 20 and struct.unpack(">I", head[:4])[0] == 2:
                raise Cancelled

    def urbs(self):
        waiting, bus, dev = {}, self.bus, self.dev
        while True:
            if not select.select([self.conn], [], [], 0.02)[0]:
                if bus.rp.reports:
                    for seq, ep in list(waiting.items()):
                        self.poll_in(seq, ep, waiting)
                continue
            h = U.recv(self.conn, 48)
            cmd, seq, _, direction, ep = struct.unpack(">5I", h[:20])
            self.last = time.monotonic()
            if cmd == 2:
                victim = struct.unpack(">I", h[20:24])[0]
                known = waiting.pop(victim, None) is not None
                self.conn.sendall(struct.pack(">5Ii24x", 4, seq, 0, 0, 0, U.ECONNRESET if known else 0))
                continue
            length, setup = struct.unpack(">i", h[24:28])[0], list(h[40:48])
            out = U.recv(self.conn, length) if direction == 0 and length else b""
            if ep and direction:
                waiting[seq] = ep
                if bus.rp.reports:
                    self.poll_in(seq, ep, waiting)
                continue
            if ep:
                self.ret(seq, U.EPROTO)
                continue
            n, bus.check = len(bus.host.notes), self.unlinked
            t = time.monotonic()
            try:
                if setup[:2] == [0, 5]:                 # SET_ADDRESS: kept on this side
                    status, data = 0, b""
                else:
                    status, data = dev.control(setup, out)
            except AssertionError:
                status, data = U.EPROTO, b""
            except Cancelled:
                waiting[seq] = 0
                status = None
            bus.check = lambda: None
            self.last = time.monotonic()
            self.reqs.append((bytes(setup).hex(), "cancelled" if status is None else status, round(self.last - t, 1),
                              bus.host.notes[n:]))
            if bus.pads_off:
                raise ConnectionError("unplugged")      # the hub's port reports it, here the server
            if status is None:
                continue
            if direction:
                self.ret(seq, status, data[:length])
            else:
                self.ret(seq, status, n=0 if status else len(out))

    def poll_in(self, seq, ep, waiting):
        n = len(self.bus.host.notes)
        r = self.dev.interrupt_in(ep)
        self.last = time.monotonic()
        if r is not None:
            del waiting[seq]
            self.ret(seq, 0, r)
        self.reqs.append(("in", r.hex() if r else "nothing", 0, self.bus.host.notes[n:]))

    def type(self, reports):
        # new reports: the firmware arms the first one when its loop runs next
        self.bus.rp.reports += [list(r) for r in reports]
        self.bus.rp.later(self.bus.rp.resume)


# ---------------- the rows
def rows():
    out = []

    def row(kind, key, title, where, wire, **k):
        out.append(dict(id="usbhid-%s/%s" % (kind, key), bus="usb", driver="usbhid " + kind, kind=kind, fault=title,
                        where=where, wire=wire, **k))

    def put(what, at, val):
        def f(s):
            s.bus.rp.desc[what][at:at + len(val)] = val
        return f

    def attr(**k):
        def f(s):
            for n, v in k.items():
                setattr(s.bus.rp, n, copy.copy(v))          # the counters are used up during a run
        return f

    def cut(what, n):
        def f(s):
            del s.bus.rp.desc[what][n:]
        return f

    def unplug(s):
        s.unplug_at = (0x22, 3)
    for kind in HID:
        row(kind, "good", "none (for comparison)", "-", "healthy device")
    k = "keyboard"
    row(k, "stall-2", "STALL on the first 2 GET_DESCRIPTOR(device)", "Cleo", "STALL twice, then normal", fault_fn=attr(stall={1: 2}))
    row(k, "stall-ever", "STALL on every GET_DESCRIPTOR(device)", "Cleo", "STALL every time", fault_fn=attr(stall={1: 10**6}))
    row(k, "blength-dev", "wrong bLength in the device descriptor", "model", "bLength 8 in place of 18", fault_fn=put(1, 0, [8]))
    row(k, "blength-ep", "wrong bLength in the endpoint descriptor", "model", "bLength 3 in place of 7", fault_fn=put(2, 27, [3]))
    row(k, "short-dev", "short device descriptor", "model", "8 of 18 bytes, then the end", fault_fn=cut(1, 8))
    row(k, "maxpacket0", "wMaxPacketSize 0 on the interrupt endpoint", "model", "wMaxPacketSize 0", limit=60, fault_fn=put(2, 31, [0]))
    row(k, "report-cut", "truncated report descriptor", "model", "31 of 63 bytes, then the end", fault_fn=cut(0x22, 31))
    row(k, "setcfg-1", "STALL on the first SET_CONFIGURATION", "Cleo", "STALL once", fault_fn=attr(stall={"config": 1}))
    row(k, "setcfg-ever", "STALL on every SET_CONFIGURATION", "Cleo", "STALL every time", fault_fn=attr(stall={"config": 10**6}))
    row(k, "nak", "NAK for ever on GET_DESCRIPTOR(device)", "Cleo", "NAK to every IN", fault_fn=attr(mute=1))
    row(k, "crc-1", "CRC16 error on one data stage, once", "Cleo", "second packet of the report descriptor, once",
        fault_fn=attr(bad_crc=(0x22, 1, 1)))
    row(k, "crc-ever", "CRC16 error on one data stage, every try", "Cleo", "second packet of the report descriptor, always",
        fault_fn=attr(bad_crc=(0x22, 1, 10**6)))
    row(k, "toggle", "wrong data toggle on one report", "Cleo", "'a released' repeats the toggle of 'a pressed'", fault_fn=attr(toggle={1}))
    row(k, "unplug", "unplugged in the middle of a transfer", "wire", "pads off during the report descriptor", fault_fn=unplug)
    row("mouse", "report-garbled", "garbled report descriptor", "model", "every 5th byte is FF",
        fault_fn=lambda s: s.bus.rp.desc.__setitem__(0x22, [255 if i % 5 == 4 else b for i, b in enumerate(s.bus.rp.desc[0x22])]))
    row("mouse", "fast", "reports faster than the program reads them", "Cleo", "100 movements in a row, read afterwards", fast=100)
    row("generic", "report-garbled", "garbled report descriptor", "model", "every 5th byte is FF",
        fault_fn=lambda s: s.bus.rp.desc.__setitem__(0x22, [255 if i % 5 == 4 else b for i, b in enumerate(s.bus.rp.desc[0x22])]))
    row("generic", "report-long", "report longer than its descriptor says", "model", "8 bytes in place of 4", reports=[[1, 2, 3, 4, 5, 6, 7, 8]])
    return out


def text(reqs):
    # one line: every request with its result
    names = {"8006": "GET_DESCRIPTOR", "8106": "GET_DESCRIPTOR", "0009": "SET_CONFIGURATION", "0005": "SET_ADDRESS",
             "210a": "SET_IDLE", "210b": "SET_PROTOCOL", "2109": "SET_REPORT", "a101": "GET_REPORT", "8000": "GET_STATUS"}
    kinds = {1: "device", 2: "config", 3: "string", 0x22: "report", 6: "qualifier", 15: "BOS"}
    out = []
    for q, st, s, notes in reqs:
        if q == "in":
            n = "IN " + st
        else:
            n = names.get(q[:4], q[:4])
            if "DESC" in n:
                n += "(%s %d)" % (kinds.get(int(q[6:8], 16), q[6:8]), int(q[14:16] + q[12:14], 16))
            n += {0: "", -32: " STALL", -71: " EPROTO"}.get(st, " " + str(st))
        if notes and notes != ["STALL"]:
            n += " {%s}" % ", ".join(notes)
        if out and out[-1][0] == n:
            out[-1][1] += 1
        else:
            out.append([n, 1])
    return "; ".join(n if c == 1 else "%s x%d" % (n, c) for n, c in out)
