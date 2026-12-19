# Gratuitous ARP and UDP frames of host/f12_layers.py sent by eth_tx.s (10BASE-T) and mii_tx.s, decoded from the line
# and checked by an independent parser (f12_models.parse_frame).
import os
import random
import sys
import pytest
from harness import ROOT
from f12_models import parse_frame
from test_eth import mii_run
import test_eth_tx as et

sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                            # noqa: E402
import f12_layers as fl                                               # noqa: E402

MAC = bytes((0x02, 0x00, 0x5E, 0x10, 0x20, 0x30))
PEER = bytes((0x02, 0xAA, 0xBB, 0xCC, 0xDD, 0xEE))


def udp(n, seed=1):
    r = random.Random(seed)
    return bytes(r.randrange(256) for _ in range(n))


def check_arp(p):
    assert p["dst"] == b"\xff" * 6 and p["src"] == MAC and p["type"] == 0x0806 and p["oper"] == 1
    assert p["sha"] == MAC and p["spa"] == p["tpa"] == bytes((192, 168, 1, 50)) and p["tha"] == bytes(6)


def check_udp(p, data, ident):
    assert p["dst"] == PEER and p["src"] == MAC and p["type"] == 0x0800
    assert p["sip"] == bytes((10, 0, 0, 2)) and p["dip"] == bytes((10, 0, 0, 1))
    assert (p["sport"], p["dport"], p["data"], p["ident"], p["ttl"]) == (4000, 5005, data, ident, 64)


def build(n, ident=7):
    return fl.udp_frame(MAC, PEER, "10.0.0.2", "10.0.0.1", 4000, 5005, udp(n, n), ident=ident)


@pytest.mark.parametrize("n", [0, 1, 17, 18, 19, 200, 1472])
def test_builders_against_the_parser(n):
    p = parse_frame(eth.mii_frame(build(n))[8:])
    check_udp(p, udp(n, n), 7)
    check_arp(parse_frame(eth.mii_frame(fl.arp_announce(MAC, "192.168.1.50"))[8:]))
    with pytest.raises(ValueError):
        build(1473)


def test_udp_zero_checksum_is_sent_as_ffff():
    # a payload whose sum folds to 0xFFFF: the checksum field must not read as "no checksum"
    for v in range(65536):
        f = fl.udp_frame(MAC, PEER, "10.0.0.2", "10.0.0.1", 1, 2, v.to_bytes(2, "big"))
        if f[40:42] == b"\xff\xff":
            parse_frame(eth.mii_frame(f)[8:])
            return
    raise AssertionError("no such payload")


def test_parser_rejects_errors():
    good = bytearray(eth.mii_frame(build(20))[8:])
    for k in (0, 20, 30, 45, len(good) - 1):
        bad = bytearray(good)
        bad[k] ^= 1
        with pytest.raises(AssertionError):
            parse_frame(bytes(bad))


@pytest.mark.parametrize("n", [None, 0, 100, 754])
def test_10base_t_line(n):
    # n None: the ARP announcement; 754 payload bytes fill the eth_tx.s buffer
    f = fl.arp_announce(MAC, "192.168.1.50") if n is None else build(n)
    c, img = et.chip()
    et.run_frame(c, img, eth.mii_frame(f)[8:])
    fr = et.frames(c)
    assert len(fr) == 1 and fr[0]["err"] is None and not c.eng[0].ovr
    p = parse_frame(fr[0]["data"])
    check_arp(p) if n is None else check_udp(p, udp(n, n), 7)


@pytest.mark.parametrize("slot", [0, 2])
def test_mii_line(slot):
    frames = [eth.mii_frame(fl.arp_announce(MAC, "192.168.1.50")), eth.mii_frame(build(18))]
    c, img, got, viol, idle_bad = mii_run(frames, 20.0, slot)
    assert viol == 0 and idle_bad == 0 and all(e.ovr == 0 for e in c.eng) and len(got) == 2
    check_arp(parse_frame(got[0][8:]))
    check_udp(parse_frame(got[1][8:]), udp(18, 18), 7)


def test_mii_larger_datagram():
    f = eth.mii_frame(build(300, ident=0x1234))
    c, img, got, viol, idle_bad = mii_run([f], 20.0, 1, nw=(len(f) + 3) // 4, ORG=16)
    assert viol == 0 and idle_bad == 0 and len(got) == 1
    check_udp(parse_frame(got[0][8:]), udp(300, 300), 0x1234)
