# crc32.s against zlib.crc32 (independent reference); byte rate measured with the host FIFO kept full.
import os
import random
import sys
import zlib
import pytest
from harness import prog, boot, simulate, ROOT, assemble, PROG

sys.path.insert(0, os.path.join(ROOT, "host"))
import eth                                                            # noqa: E402


def run(msgs, slot=0, img=None, e=0):
    c = boot(img or prog("crc32", ENG=e), slot)
    out = []
    for m in msgs:
        k = len(c.host_out[e])
        c.host_in[e] += eth.crc_cmd(m)
        simulate(c, 40 * len(m) + 200, until=lambda ch: len(ch.host_out[e]) >= k + 4)
        out.append(eth.crc_value([v for _, v in c.host_out[e][k:k + 4]]))
    return c, out


@pytest.mark.parametrize("slot", [0, 1, 2, 3])
def test_crc_vs_zlib(slot):
    r = random.Random(slot)
    msgs = [b"", b"\x00", b"123456789", bytes(range(256)), bytes(r.getrandbits(8) for _ in range(r.randint(1, 80))),
            b"\xff" * 64]
    c, got = run(msgs, slot)
    assert got == [zlib.crc32(m) for m in msgs]
    assert got[2] == 0xCBF43926 and c.eng[0].ovr == 0


def test_ethernet_frame_fcs_and_residue():
    # minimum frame: dst, src, EtherType 0x0800, 46-byte payload; FCS = CRC low byte first; frame + FCS -> residue
    frame = bytes.fromhex("ffffffffffff" "020000000001" "0800") + bytes(range(46))
    fcs = zlib.crc32(frame).to_bytes(4, "little")
    _, got = run([frame, frame + fcs, frame + bytes([fcs[0] ^ 1]) + fcs[1:]], 1)
    assert got[0] == zlib.crc32(frame) and got[1] == eth.CRC_RESIDUE and got[2] != eth.CRC_RESIDUE


def test_other_engine_and_back_to_back():
    # engine 3; the next message's header arrives while the previous result is being pushed
    c = boot(prog("crc32", ENG=3), 2)
    msgs = [b"abc", b"Cleo", bytes(100)]
    for m in msgs:
        c.host_in[3] += eth.crc_cmd(m)
    simulate(c, 6000, until=lambda ch: len(ch.host_out[3]) >= 12)
    vals = [eth.crc_value([v for _, v in c.host_out[3][4 * k:4 * k + 4]]) for k in range(3)]
    assert vals == [zlib.crc32(m) for m in msgs]


def test_lfsr_write_by_another_engine_corrupts():
    # negative: the LFSR is shared; an engine writing LFSR_LO while a message runs blocks steps -> wrong CRC
    src = open(os.path.join(PROG, "crc32.s")).read()
    other = ".engine 1\n.init\n        li R0, #0\n.entry w\n.code\n.org 300\nw:      wcfg LFSR_LO, R0\n" \
            "        jmp w\n"
    from harness import assemble_text
    img = assemble_text(src + "\n" + other, {}, name=os.path.join(PROG, "crc32.s"))
    _, got = run([bytes(range(40))], 0, img=img)
    assert got[0] != zlib.crc32(bytes(range(40)))


def crc_stress(img, ph, r):
    # T6: short messages back to back, one held by a full reply FIFO (tx_block) for a while, then released
    c = boot(img, ph)
    msgs = [bytes(r.getrandbits(8) for _ in range(r.randint(0, 6))) for _ in range(4)]
    for m in msgs:
        c.host_in[0] += eth.crc_cmd(m)
    simulate(c, 300)
    c.tx_block[0] = True
    simulate(c, r.randint(50, 400))
    c.tx_block[0] = False
    simulate(c, 1200)
    return c


def test_full_reply_fifo_holds_the_loop():
    # the reply FIFO (4 bytes) fills with the first CRC; the second message's bit loop holds at @htx, nothing lost
    c = boot(prog("crc32"), 1)
    c.tx_block[0] = True
    msgs = [b"first", b"second message"]
    for m in msgs:
        c.host_in[0] += eth.crc_cmd(m)
    simulate(c, 3000)
    assert c.host_out[0] == [] and c.host_in[0]           # nothing out; the second message waits
    c.tx_block[0] = False
    simulate(c, 1000, until=lambda ch: len(ch.host_out[0]) >= 8)
    vals = [eth.crc_value([v for _, v in c.host_out[0][4 * k:4 * k + 4]]) for k in range(2)]
    assert vals == [zlib.crc32(m) for m in msgs] and c.eng[0].ovr == 0


def test_rate():
    # host FIFO kept full: clk per byte in steady state, default slot map and solo
    from harness import assemble_text
    res = {}
    for name, slots in (("default", ""), ("solo", "\n.slots 0, 0, 0, 0\n")):
        src = open(os.path.join(PROG, "crc32.s")).read() + slots
        img = assemble_text(src, {}, name=os.path.join(PROG, "crc32.s"))
        c = boot(img, 0)
        n = 600
        msg = bytes(random.Random(1).getrandbits(8) for _ in range(n))
        feed = eth.crc_cmd(msg)
        pulls = []

        def inp(t, ch):
            if len(ch.host_in[0]) < 2 and feed:
                ch.host_in[0].append(feed.pop(0))
            return 8, 0
        simulate(c, 40 * n, inp, until=lambda ch: len(ch.host_out[0]) >= 4)
        assert eth.crc_value([v for _, v in c.host_out[0][:4]]) == zlib.crc32(msg)
        pulls = [cy for cy, pc, late, nm, le in c.eng[0].fires if nm == "pull"]
        per = (pulls[-1] - pulls[100]) / (len(pulls) - 101)
        res[name] = per
    print("crc32 clk/byte", res)
    assert res["default"] <= 24 and res["solo"] <= 16
