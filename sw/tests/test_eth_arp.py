# ARP responder of docs/spec/arp_tap_design.md on the ISS at clk 40 MHz: a request on RXD -> RX ring -> host/eth.py
# erx_recv -> f12_layers.arp_answer -> eth.etx_send -> eth_tx.s line, decoded by eth_line.py (D451)
import os
import struct
import sys

from harness import ROOT, PROG
from jspe_asm import Assembler
from jspe_iss import Chip
from eth_probe_src import line
from eth_line import decode, fcs_ok
import eth_rx_stim as K
from test_eth_rx_host import _Host

sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                            # noqa: E402
import f12_layers as F                                                # noqa: E402

MAC = bytes.fromhex("02c1e0000002")
IP = "198.18.7.2"
LINUX_MAC = bytes.fromhex("0a1b2c3d4e5f")
LINUX_IP = F.ip4("198.18.7.1")
TP = 40000000 // 16000


def node_image():
    # eth_tx.s at 40 MHz + the default RX ring (2 x 64 words); the frame buffer ends at RX_B (rx_ring.inc)
    src = [(PROG + "/eth_tx.s", open(PROG + "/eth_tx.s").read()),
           (PROG + "/arp_node.s", '.include "cleo_mem.inc"\n.include "rx_ring.inc"\n')]
    return Assembler(src, {"CLK_HZ": "40000000", "FBUF_N": "MEM_DATA - 2 * 64 - FBUF"}).run()


def request(tpa=IP, op=1):
    p = bytes.fromhex("000108000604") + op.to_bytes(2, "big") + LINUX_MAC + LINUX_IP + bytes(6) + F.ip4(tpa)
    return b"\xff" * 6 + LINUX_MAC + b"\x08\x06" + p


def test_arp_answer_fields():
    r = F.arp_answer(request(), MAC, IP)
    assert r == LINUX_MAC + MAC + b"\x08\x06" + bytes.fromhex("000108000604") + b"\x00\x02" + MAC + F.ip4(IP) + \
        LINUX_MAC + LINUX_IP
    assert F.arp_answer(request() + bytes(18), MAC, IP) == r          # padded to 60 bytes on the wire


def test_arp_answer_ignores():
    assert F.arp_answer(request("198.18.7.3"), MAC, IP) is None       # another address
    assert F.arp_answer(request(op=2), MAC, IP) is None               # a reply
    assert F.arp_answer(request()[:41], MAC, IP) is None              # short
    ip_frame = request()[:12] + b"\x08\x00" + request()[14:]
    assert F.arp_answer(ip_frame, MAC, IP) is None


def echo(n=56, seq=1, src=LINUX_IP, **kw):
    # an echo request built here byte by byte (RFC 791, RFC 792); kw: header fields to set wrong, checksums stay right
    def ck(b):
        b = b + b"\0" * (len(b) & 1)
        t = sum(struct.unpack(">%dH" % (len(b) // 2), b))
        while t >> 16:
            t = (t & 0xFFFF) + (t >> 16)
        return struct.pack(">H", t ^ 0xFFFF)
    icmp = bytes([kw.get("type", 8), kw.get("code", 0), 0, 0, 0x12, 0x34, 0, seq]) + bytes(k * 7 & 255 for k in range(n))
    icmp = icmp[:2] + ck(icmp) + icmp[4:]
    ip = struct.pack(">BBHHHBB2s", kw.get("vihl", 0x45), 0, 20 + len(icmp), 7, kw.get("frag", 0x4000), 64, kw.get("proto", 1),
                     b"\0\0") + src + F.ip4(kw.get("dst", IP))
    ip = ip[:10] + ck(ip) + ip[12:]
    return kw.get("mac", MAC) + LINUX_MAC + b"\x08\0" + ip + icmp


def test_icmp_answer_fields():
    for n in (0, 1, 56, 57, 80):                                      # odd lengths: the checksum's last byte
        q = echo(n)
        for pad in (0, max(0, 60 - len(q))):
            r = F.icmp_answer(q + bytes(pad), MAC, IP)
            assert len(r) == len(q) and r[:14] == LINUX_MAC + MAC + b"\x08\0" and r[26:34] == F.ip4(IP) + LINUX_IP
            assert r[14:24] == b"\x45\0" + (28 + n).to_bytes(2, "big") + b"\0\0\x40\0\x40\x01" and r[34:36] == b"\0\0"
            assert r[38:] == q[38:] and F._csum(r[14:34]) == 0 == F._csum(r[34:])
            assert F.net_answer(q, MAC, IP) == r
    assert F.net_answer(request(), MAC, IP) == F.arp_answer(request(), MAC, IP)
    # by hand: ~(1234 + 0001); 4500 + 001c + 4000 + 4001 + 2 x c612 + 0702 + 0701 = 2 5f44, ~(5f44 + 2)
    known = F.icmp_answer(echo(0), MAC, IP)
    assert known[36:38] == bytes.fromhex("edca") and known[24:26] == bytes.fromhex("a0b9")


def test_icmp_answer_ignores():
    q = echo()
    for bad in (echo(dst="198.18.7.3"), echo(mac=b"\2" * 6), echo(type=0), echo(code=1), echo(proto=17), echo(vihl=0x46),
                echo(frag=0x2000), echo(frag=1), q[:41], q[:-1], q[:-1] + b"\xff", q[:22] + b"\x41" + q[23:]):
        assert F.icmp_answer(bad, MAC, IP) is None


def test_arp_roundtrip_iss():
    img = node_image()
    rxb, sw, ns = eth.erx_ring(img)
    fbuf = img.symbol("FBUF")
    assert fbuf + img.symbol("FBUF_N") <= rxb
    c = Chip()
    c.boot(img)
    h = _Host(c, B=2)
    eth.erx_cfg(h, rxb, sw, ns, rxg=6)
    data = request().ljust(60, b"\0")
    ln = K.Line(max_len=2 * (sw - 1), seed=3)
    ln.frame(data + K.fcs(data))
    for neg, pos in K.pairs(ln.wave()):
        c.step(0x08, pos << 2, neg)
    st, got = eth.erx_recv(h, rxb, sw, ns, 0)
    assert st & eth.RX_CRCOK and got[:-4] == data
    reply = F.arp_answer(got[:-4], MAC, IP)
    assert reply is not None
    t0 = c.cycle
    eth.etx_send(h, fbuf, reply)
    for _ in range(2 * TP + 32 * 80):
        c.step(0x08, 0)
        if c.sig >> 7 & 1 and not c.feed.en and c.uio_oe & 3 == 0:
            break
    for _ in range(100):
        c.step(0x08, 0)
    fr = [f for f in decode(line(c), h=2) if f["kind"] == "frame" and f["t"] > t0]
    assert len(fr) == 1 and fr[0]["err"] is None, fr
    assert fr[0]["data"] == eth.mii_frame(reply)[8:] and fcs_ok(fr[0]["data"])
    assert not c.eng[0].ovr
