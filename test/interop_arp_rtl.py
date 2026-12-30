# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# Linux ARP and ping against the RTL simulation over a TAP device (docs/spec/arp_tap_design.md, D451, D634), RTL == ISS
# every clock. Frames from the TAP device become Manchester on RXD; the host model (host/eth.py, f12_layers.net_answer)
# reads them over the UART host link and answers ARP and ICMP echo requests for IP through eth_tx.s; TXP/TXN are decoded
# back to the TAP device. CLEO_TAP=<dev>: Linux's end (kernel neighbour resolution, then arping -f: a request a second
# until the first reply; CLEO_ARPING=0 skips it; then ping: CLEO_PING=<count>, 0 skips it); unset: a test client.
# CLEO_ARP_WAIT, CLEO_PING_WAIT: seconds to wait for an answer (900): an exchange takes seconds of simulation.
# `make interop-arp-rtl`.

import fcntl
import os
import queue
import socket
import struct
import subprocess
import sys
import threading
import time

import cocotb
from cocotb.task import bridge, resume

from test_eth_rx import rxbench, until_time, K, ESC                 # noqa: E402 (sets sys.path)
from test_uart import ROOT                                           # noqa: E402
from jspe_asm import Assembler                                       # noqa: E402
from eth_line import decode, fcs_ok                                  # noqa: E402

sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                           # noqa: E402
import f12_layers as F                                               # noqa: E402

PROG = os.path.join(ROOT, "docs", "spec", "programs")
MAC = bytes.fromhex("02c1e0000002")
IP = "198.18.7.2"
MAC_TXT = ":".join("%02x" % x for x in MAC)


def node_image():
    # eth_tx.s at 40 MHz + the default RX ring (2 x 64 words); the frame buffer ends at RX_B (sw/tests/test_eth_arp.py)
    src = [(PROG + "/eth_tx.s", open(PROG + "/eth_tx.s").read()),
           (PROG + "/arp_node.s", '.include "cleo_mem.inc"\n.include "rx_ring.inc"\n')]
    return Assembler(src, {"CLK_HZ": "40000000", "FBUF_N": "MEM_DATA - 2 * 64 - FBUF"}).run()


class Host:
    # host/eth.py's chip object: the bench's UART host link, called from the bridge thread
    def __init__(self, b):
        self.b, self.B = b, b.hl.B

    def wrreg(self, r, v):
        resume(self.b.wrreg)(r, v)

    def rdreg(self, r):
        return resume(self.b.rdreg)(r)

    def wrmem(self, a, words):
        resume(self.b.wrmem)(a, words)

    def rdmem(self, a, n):
        return resume(self.b.rdmem)(a, n)


def line_levels(c, t0):
    # +1 TXP high, -1 TXN high, 0 released, per clock from t0 (the ISS pad trace; equal to the RTL every clock)
    cur, out, ev = (0, 0), [], [(t, o, e) for t, _, o, e in c.pad_trace]
    j = 0
    while j < len(ev) and ev[j][0] <= t0:
        cur, j = ev[j][1:], j + 1
    for t in range(t0 + 1, c.cycle + 1):
        while j < len(ev) and ev[j][0] == t:
            cur, j = ev[j][1:], j + 1
        o, e = cur
        out.append((o & e & 1) - (o >> 1 & e >> 1 & 1))
    return out


class Tap:
    def __init__(self, name):
        self.fd = os.open("/dev/net/tun", os.O_RDWR)
        fcntl.ioctl(self.fd, 0x400454CA, struct.pack("16sH", name.encode(), 0x0002 | 0x1000))  # TUNSETIFF TAP NO_PI
        os.set_blocking(self.fd, False)

    def get(self, timeout):
        import select
        if select.select([self.fd], [], [], timeout)[0]:
            return os.read(self.fd, 2048)
        return None

    def put(self, frame):
        os.write(self.fd, frame)


class Loopback:
    # the test client's side of the bridge
    def __init__(self):
        self.to_cleo, self.from_cleo = queue.Queue(), queue.Queue()

    def get(self, timeout):
        try:
            return self.to_cleo.get(timeout=timeout)
        except queue.Empty:
            return None

    def put(self, frame):
        self.from_cleo.put(frame)


def linux_client(dev, log):
    # the kernel resolves IP (a UDP datagram queues behind the ARP request), then arping on the same device
    out = {}
    s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
    s.sendto(b"cleo", (IP, 9))
    s.close()
    t0, deadline = time.time(), time.time() + float(os.environ.get("CLEO_ARP_WAIT", "900"))
    while time.time() < deadline:
        n = subprocess.run(["ip", "-4", "neigh", "show", "to", IP, "dev", dev], capture_output=True, text=True).stdout
        if "lladdr " + MAC_TXT in n:
            out["neigh"], out["neigh_s"] = n.strip(), time.time() - t0
            break
        time.sleep(0.5)
    assert "neigh" in out, "no neighbour entry for %s on %s: %r" % (IP, dev, n)
    log("Linux neighbour table after %.1f s: %s" % (out["neigh_s"], out["neigh"]))
    if os.environ.get("CLEO_ARPING", "1") != "0":
        t0 = time.time()
        r = subprocess.run(["arping", "-f", "-w", "600", "-I", dev, IP], capture_output=True, text=True)
        log("arping (%.1f s, exit %d):\n%s" % (time.time() - t0, r.returncode, r.stdout.strip()))
        assert r.returncode == 0 and MAC_TXT.upper() in r.stdout.upper(), r.stdout + r.stderr
        out["arping"] = r.stdout
    n = int(os.environ.get("CLEO_PING", "3"))
    # the largest echo that fits a ring slot (126 bytes with FCS), filled with ESC, the host link's escape byte
    for args in ((["-c", str(n)], ["-c", "1", "-s", "80", "-p", "1b"]) if n else ()):
        t0 = time.time()
        r = subprocess.run(["ping", "-n", "-W", os.environ.get("CLEO_PING_WAIT", "900")] + args + ["-I", dev, IP],
                           capture_output=True, text=True)
        log("ping %s (%.1f s, exit %d):\n%s" % (" ".join(args), time.time() - t0, r.returncode, r.stdout.strip()))
        assert r.returncode == 0 and "%s received, 0%% packet loss" % args[1] in r.stdout, r.stdout + r.stderr
        assert not any(x in r.stdout for x in ("wrong data", "DUP", "truncated", "BAD CHECKSUM")), r.stdout
        out["ping " + args[1]] = r.stdout
    return out


def echo_request(sha, n, seq, data=None):
    # what `ping -s n` sends, without FCS
    data = bytes(k & 255 for k in range(n)) if data is None else data
    icmp = b"\x08\0\0\0" + struct.pack(">HH", 0xC1E0, seq) + data
    icmp = icmp[:2] + struct.pack(">H", F._csum(icmp)) + icmp[4:]
    ip = struct.pack(">BBHHHBBH", 0x45, 0, 20 + len(icmp), 0x1234, 0x4000, 64, 1, 0) + F.ip4("198.18.7.1") + F.ip4(IP)
    return MAC + sha + b"\x08\0" + ip[:10] + struct.pack(">H", F._csum(ip)) + ip[12:] + icmp


def local_client(lb, log):
    # a UDP frame for someone else, then an ARP request for IP: one reply, equal to arp_answer's padded frame; then echo
    # requests of 56 and 80 bytes, with one between them whose checksum is wrong: two replies
    sha = bytes.fromhex("0a1b2c3d4e5f")
    req = b"\xff" * 6 + sha + bytes.fromhex("08060001080006040001") + sha + F.ip4("198.18.7.1") + bytes(6) + F.ip4(IP)
    lb.to_cleo.put(K.udp_frame()[:-4])
    lb.to_cleo.put(req)
    got = lb.from_cleo.get(timeout=1800)
    want = eth.mii_frame(F.arp_answer(req, MAC, IP))[8:-4]
    assert got == want, (got.hex(), want.hex())
    log("reply: %s" % got.hex())
    reqs = [echo_request(sha, 56, 1), echo_request(sha, 56, 2)[:-1] + b"\xff", echo_request(sha, 80, 3, b"\x1b" * 80)]
    for q in reqs:
        lb.to_cleo.put(q)
    for q in (reqs[0], reqs[2]):
        a = lb.from_cleo.get(timeout=1800)
        assert a[:14] == sha + MAC + b"\x08\0" and a[26:34] == q[30:34] + q[26:30] and a[23] == 1, a.hex()
        assert a[34:36] == b"\0\0" and a[38:] == q[38:] and not F._csum(a[14:34]) and not F._csum(a[34:]), a.hex()
        log("echo reply %d: %d data bytes" % (a[41], len(a) - 42))
    return {"reply": got}


@cocotb.test()
async def test_arp_tap_rtl(dut):
    b = await rxbench(dut, 951)
    img = node_image()
    img.clk = None                                     # cycle-level: built for 40 MHz, the bench's clock
    await b.load(img)
    await b.op([ESC, 0x31])                            # RUN E0 (eth_tx.s)
    rxb, sw, ns = eth.erx_ring(img)
    fbuf = img.symbol("FBUF")
    dev = os.environ.get("CLEO_TAP", "")
    end = Tap(dev) if dev else Loopback()
    stats = []

    async def play(data):
        ln = K.Line(max_len=2 * (sw - 1), seed=len(stats))
        ln.frame(data)
        await until_time(b, b.play(ln))

    async def tx_done(t0):
        c = b.chip
        await b.run(10 ** 6, lambda: c.sig >> 7 & 1 and c.rx[0].empty() and c.uio_oe & 3 == 0, "reply on the line")
        await b.run(100)
        await b.op([ESC, 0x72, 0x03, 0, 0])            # SIG = 0 (done flag 7, rxg 6)
        return [f for f in decode(line_levels(c, t0), h=2) if f["kind"] == "frame"]

    def session():
        log = cocotb.log.info
        h, k, res, errors = Host(b), 0, {}, []
        eth.erx_cfg(h, rxb, sw, ns, rxg=6)

        def client():
            try:
                res.update(linux_client(dev, log) if dev else local_client(end, log))
            except BaseException as e:                 # reported by the bridge thread below
                errors.append(e)
        t = threading.Thread(target=client, daemon=True)
        t.start()
        while t.is_alive():
            f = end.get(0.2)
            if f is None:
                continue
            w0, c0 = time.time(), b.now
            data = f.ljust(60, b"\0")                  # a NIC pads to 60 bytes and appends the FCS
            resume(play)(data + K.fcs(data))
            while True:
                r = eth.erx_recv(h, rxb, sw, ns, k)
                if r is None:
                    break
                k += 1
                st, got = r
                reply = F.net_answer(got[:-4], MAC, IP) if got and st & eth.RX_CRCOK else None
                log("frame %d: %d bytes, status %04x, %s" % (k, len(f), st, "ignored" if reply is None else
                                                             "ARP reply" if reply[12:14] == b"\x08\x06" else "echo reply"))
                if reply is None:
                    continue
                t0 = b.now
                eth.etx_send(h, fbuf, reply)
                fr = resume(tx_done)(t0)
                assert len(fr) == 1 and fr[0]["err"] is None and fcs_ok(fr[0]["data"]), fr
                end.put(fr[0]["data"][:-4])
                stats.append((b.now - c0, time.time() - w0))
                log("exchange %d: %d clk (%.1f us at 40 MHz), %.1f s wall" %
                    (len(stats), b.now - c0, (b.now - c0) / 40, time.time() - w0))
        t.join()
        assert not errors, errors

    await bridge(session)()
    assert stats and b.notes() == [] and not b.chip.eng[0].ovr
    cocotb.log.info("ARP and ping over %s: %d replies, %s", dev or "the test client", len(stats),
                    ", ".join("%d clk / %.1f s" % s for s in stats))
