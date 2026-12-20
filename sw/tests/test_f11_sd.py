# 11.9 SD card in SPI mode: sd_spi.s against a card model, through the host driver.
import os
import random
import sys
import pytest
from harness import ROOT, prog, simulate
from f11_models import SdCard, sd_crc7, sd_crc16
from test_uart_family import boot, bytes_of

sys.path.insert(0, os.path.join(ROOT, "host"))
import f11_layers as fl                                              # noqa: E402


class Host:
    def __init__(self, card, slot=0, block=(), **defs):
        self.card = card
        self.c = boot(prog("sd_spi", **defs), slot)
        simulate(self.c, 30, card.inputs)
        self.n, self.block = 0, block

    def no_reply(self, rec):
        self.c.host_in[0] += rec

    def __call__(self, rec, limit=3000000, feed=None):
        c = self.c
        rec = list(rec)

        def inp(t, ch):
            if rec and len(ch.host_in[0]) < 8:
                ch.host_in[0].append(rec.pop(0))
            if self.block:
                ch.tx_block[0] = any(a <= ch.cycle < b for a, b in self.block)
            return self.card.inputs(t, ch)
        done = lambda ch: any(isinstance(x, tuple) for x in bytes_of(ch, 0)[self.n:])
        assert simulate(c, limit, inp, until=done), (bytes_of(c, 0)[self.n:], self.card.errors, self.card.cmds)
        simulate(c, 1500 if c.cycle < 200000 else 200, self.card.inputs)
        got = bytes_of(c, 0)[self.n:]
        self.n += len(got)
        assert not c.eng[0].trap and not c.eng[0].ovr
        return got


def test_crc_vectors():
    # CMD0 and CMD8(0x1AA) of the physical layer description; CRC-16 of 512 bytes 0xFF
    assert fl.sd_cmd(0)[6] == 0x95 and fl.sd_cmd(8, 0x1AA)[6] == 0x87
    assert sd_crc16(b"\xff" * 512) == 0x7FA1 and sd_crc7([0x51, 0, 0, 0, 0]) == fl.sd_crc7([0x51, 0, 0, 0, 0]) == 0x2A


def init(h):
    assert fl.sd_init(h, h.no_reply) is True
    assert h.card.cmds == ["CMD0", "CMD8", "CMD55", "ACMD41", "CMD55", "ACMD41", "CMD55", "ACMD41", "CMD58"]
    assert h.card.min_init_period >= 124.9 and h.card.powerclk >= 80 and not h.card.errors, h.card.errors


@pytest.mark.parametrize("slot,fast,td,ncr,nac", [(0, 8, 2.0, 1, 3), (1, 8, 2.0, 7, 0), (2, 16, 8.0, 0, 40),
                                                  (3, 32, 20.0, 2, 3)])
def test_init_read_write(slot, fast, td, ncr, nac):
    r = random.Random(slot)
    block = bytes(r.randrange(256) for _ in range(512))
    card = SdCard(blocks={7: block}, td=td, ncr=ncr, nac=nac, busy=300 if fast == 8 else 5)
    h = Host(card, slot)
    assert fl.sd_init(h, h.no_reply, fast=fast) is True and not card.errors, card.errors
    card.min_period = 1e9
    assert fl.sd_read_block(h, 7) == block
    data = bytes(r.randrange(256) for _ in range(512))
    fl.sd_write_block(h, 9, data)
    assert card.blocks[9] == data and fl.sd_read_block(h, 9) == data
    assert card.min_period >= fast - 0.1 and not card.errors, (card.min_period, card.errors)
    assert h.c.uio_out & 1                                            # CS released
    h(fl.sd_cmd(9, 0, 0, True))
    assert bytes(h(fl.sd_read(16))[:-1]) == bytes(range(0x40, 0x50))


def test_init_sequence_details():
    h = Host(SdCard())
    init(h)


def test_byte_addressed_card():
    card = SdCard(sdsc=True, blocks={7 * 512: bytes(range(256)) * 2})
    h = Host(card, 1)
    assert fl.sd_init(h, h.no_reply) is False and card.cmds[-1] == "CMD16" and not card.errors, card.cmds
    assert fl.sd_read_block(h, 7, False) == bytes(range(256)) * 2
    fl.sd_write_block(h, 9, bytes(512), False)
    assert card.blocks[9 * 512] == bytes(512) and not card.errors, card.errors


def test_write_length_is_checked_before_the_command():
    h = Host(SdCard(), 2)
    fl.sd_init(h, h.no_reply)
    simulate(h.c, 2000, h.card.inputs)
    n = len(h.card.cmds)
    for data in (bytes(511), bytes(513)):
        with pytest.raises(ValueError):
            fl.sd_write_block(h, 3, data)
    assert len(h.card.cmds) == n and h.c.uio_out & 1 and not h.c.host_in[0]


def test_read_errors():
    card = SdCard(blocks={1: bytes(512)})
    h = Host(card, 1, WAITN=60, BUSYN=2)
    fl.sd_init(h, h.no_reply)
    card.bad_crc = True
    with pytest.raises(fl.SdError, match="read CRC"):
        fl.sd_read_block(h, 1)
    card.bad_crc, card.err_token = False, 0x08
    assert h(fl.sd_cmd(17, 1, keep=True)) == [0, ("ev", 1)]
    assert h(fl.sd_read()) == [0x08, ("ev", 5)]
    card.err_token, card.no_token = None, True
    assert h(fl.sd_cmd(17, 1, keep=True)) == [0, ("ev", 1)]
    assert h(fl.sd_read()) == [("ev", 3)] and h.c.uio_out & 1
    card.no_token = False
    assert fl.sd_read_block(h, 1) == bytes(512) and not card.errors, card.errors


def test_write_errors_and_no_card():
    card = SdCard()
    h = Host(card, 2, WAITN=40, BUSYN=3)
    fl.sd_init(h, h.no_reply)
    card.reject = 0xED                                                # write error
    assert h(fl.sd_cmd(24, 3, keep=True)) == [0, ("ev", 1)]
    assert h(fl.sd_write(bytes(512))) == [0xED, ("ev", 6)] and 3 not in card.blocks
    card.reject, card.busy = None, 100                                # under 3 x 40 polls
    fl.sd_write_block(h, 3, bytes(range(256)) * 2)
    card.busy = 200
    assert h(fl.sd_cmd(24, 4, keep=True)) == [0, ("ev", 1)]
    assert h(fl.sd_write(bytes(512))) == [("ev", 3)] and h.c.uio_out & 1
    card.dead = True
    assert h(fl.sd_cmd(58, 0, 4)) == [("ev", 2)] and h.c.uio_out & 1 and not h.c.host_in[0]
    with pytest.raises(fl.SdError, match="no response"):
        fl.sd_read_block(h, 3)


def test_slow_host_and_full_fifo():
    # the card sees only a stopped clock
    block = bytes(range(256)) * 2
    card = SdCard(blocks={2: block})
    h = Host(card, 3)
    fl.sd_init(h, h.no_reply)
    t = h.c.cycle
    h.block = [(t + 2000, t + 9000), (t + 20000, t + 23000)]
    assert fl.sd_read_block(h, 2) == block and not card.errors


def test_block_throughput():
    # clocks per 512-byte block with a host that is always ready, SCK 6.25 MHz
    card = SdCard(blocks={0: bytes(512)}, nac=0, busy=0)
    h = Host(card, 0)
    fl.sd_init(h, h.no_reply)
    out = {}
    for name, rec, pre in (("read", fl.sd_read(), fl.sd_cmd(17, 0, keep=True)),
                           ("write", fl.sd_write(bytes(512)), fl.sd_cmd(24, 0, keep=True))):
        h(pre)
        t0, n0 = h.c.cycle, h.n
        h(rec)
        done = h.c.host_out[0][h.n - 1][0]
        out[name] = (done - t0) / 512.0
    assert all(64 <= v <= 110 for v in out.values()), out
    print("clk per byte", out)


@pytest.mark.parametrize("f,bad,good", [(fl.sd_clocks, (0, 256), (1, 255)), (fl.sd_read, (0, 65536), (1, 65535)),
                                        (fl.sd_write, (b"", bytes(65536)), (b"x", bytes(65535)))])
def test_sd_helpers_reject_counts_the_chip_would_wrap(f, bad, good):
    for x in bad:
        with pytest.raises(ValueError):
            f(x)
    assert all(any(f(x)[1:3]) for x in good)
