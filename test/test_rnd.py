# SPDX-FileCopyrightText: © 2026 NotCleo
# SPDX-License-Identifier: Apache-2.0
# RND2 at R (docs/spec/rnd_design.md, D283): seeded random UART, SPI and I2C traffic through the host link, pads ==
# ISS every clock; payload, format, rate and injected line errors drawn per seed, checked by the sw/tests models.
# JSPE_RND_SEEDS seeds per test (default 1) from JSPE_RND_SEED0 (default 0); 20 for the sign-off run.
import os
import random
import cocotb
from test_uart import bench, img_of, GL, CLK, host_bytes                                 # noqa: E402 (sets sys.path)
from test_spi import sbench, ccfg, ctrl_load, ctrl_xfers, tgt_load as spi_tgt_load, tgt_run as spi_tgt_run, Bus, TAB
from test_i2c import (ibench, iload, refill, i2c_img, ctrl_run, bus_of, tgt_load as i2c_tgt_load,
                      tgt_run as i2c_tgt_run,
                      ADDR, TA, FM400, SM100, R_FM, R_SM, CTL_SM, START, BYTE, REL, STOP, S, P, W, R)
from models import UartSender, uart_decode, SpiController, I2cTargetModel                # noqa: E402

N = int(os.environ.get("JSPE_RND_SEEDS", "1"))
SEED0 = int(os.environ.get("JSPE_RND_SEED0", "0"))


async def fresh(b, fill=False):
    # HOSTIF 6 step 1 before a program replaces another: rst_n pulse, SYNC; I2C bench: random memory as on silicon
    await b.reset(4)
    await b.sync()
    await b.set_link(2)
    if fill:
        await refill(b)


def rev(v, n):
    return int(format(v, "0%db" % n)[::-1], 2)


def seeds(name):
    return [(s, random.Random(s * 1000003 + sum(name.encode()))) for s in range(SEED0, SEED0 + N)]


# RTL only, also with GL_ALL: make rnd-rtl and full.yaml run the seeds (D542)
@cocotb.test(skip=GL)
async def test_rnd_uart(dut):
    b = await bench(dut, 1)
    for s, r in seeds("uart"):
        b.r = r
        await fresh(b)
        db, par = r.choice((5, 7, 8, 8, 9)), r.choice((0, 1, 2))
        baud = r.choice((115200, 460800, 921600, 1000000, 2000000))
        nom = CLK / baud
        inv, msb, rmsb = int(r.random() < 0.25), int(r.random() < 0.25), int(r.random() < 0.25)
        await b.load(img_of(["uart_tx", "uart_rx"], BAUD=baud, DBITS=db, PARITY=par,
                            **{"uart_tx.s:INV": inv, "uart_tx.s:MSB": msb, "uart_rx.s:MSB": rmsb}))
        await b.run(200)
        assert b.tx_lv == 1 - inv, "TXD not idle after load"
        b.tx_ch = []
        b.clear()
        tx = [r.getrandbits(db) for _ in range(r.randint(1, 8))]
        b.send(0, host_bytes(tx, db))
        rx = [r.getrandbits(db) for _ in range(r.randint(1, 8))]
        bad, badp, brk, want = set(), set(), set(), []
        for k, v in enumerate(rx):
            e = r.choice((0, 0, 0, 1, 2, 3))
            if e == 3:
                brk.add(k)
                want += [0, 0] if db == 9 else [0]
                want += [("ev", 2)] if par == 2 else []
                want.append(("ev", 1))
                continue
            want += host_bytes([v], db)
            if e == 2 and par:
                badp.add(k)
                want.append(("ev", 2))
            if e == 1:
                bad.add(k)
                want.append(("ev", 1))
        gap = max(nom, r.uniform(0, 3) * nom) if bad else r.uniform(0, 3) * nom * r.randrange(2)
        sent = [rev(v, db) if rmsb else v for v in rx]                 # MSB first = the bit-reversed value LSB first
        sd = b.line.add(UartSender(nom * r.uniform(0.98, 1.02), sent, db, par, t0=b.now + 300, gap=gap, bad_stop=bad,
                                   bad_parity=badp, breaks=brk))
        line = lambda: [(t, v ^ inv) for t, v in b.tx_ch]                # noqa: E731 (logical TXD)
        await b.run(10 ** 7, lambda: len(uart_decode(line(), nom, db, par)) >= len(tx) and
                    b.now > max(sd.end, uart_decode(line(), nom, db, par)[-1][0] + (db + 4) * nom) + 4 * nom + 200,
                    "UART both ways")
        dec = uart_decode(line(), nom, db, par)
        got = [rev(d[1], db) if msb else d[1] for d in dec]
        assert got == tx and all(d[2] and d[3] for d in dec), (s, baud, db, par, inv, msb, tx, dec)
        assert b.stream(1) == want, (s, baud, db, par, b.stream(1), want)
        assert b.notes() == [] and b.chip.eng[0].ovr == 0 and b.chip.eng[1].ovr == 0
        cocotb.log.info("RND2 uart seed %d: %d baud %d%s, TX inv %d msb %d, RX msb %d, %d / %d chars, errors %d", s,
                        baud, db, "NEO"[par], inv, msb, rmsb, len(tx), len(rx), len(bad | badp | brk))


@cocotb.test(skip=GL)
async def test_rnd_spi(dut):
    b = await sbench(dut, 1)
    for s, r in seeds("spi"):
        b.r = r
        await fresh(b)
        bit, smp = r.choice(((8, 6), (10, 5), (12, 8), (13, 6), (50, 25)))
        cfg = ccfg(r.randrange(4), r.randrange(2), r.randint(1, 16), bit, smp, r.choice((6, 8, 16, 40)))
        await ctrl_load(b, cfg)
        xf = [[r.getrandbits(cfg["WL"]) for _ in range(r.randint(1, 5))] for _ in range(r.randint(1, 3))]
        await ctrl_xfers(b, cfg, xf)
        m12 = r.randrange(2)
        mode = r.choice((1, 2) if m12 else (0, 3))
        b.partner = None
        await fresh(b)
        await spi_tgt_load(b, m12)
        T, ph = r.choice((11.25, 12.5, 25, 50)), r.choice((0.0, 0.25, 0.5, 0.75))
        bus, want, t = Bus(mode >> 1), [], b.now + 30
        for _ in range(r.randint(1, 3)):
            n = r.randint(1, 4)
            c = r.randrange(8 - n)
            x = bus.add(SpiController(T, mode, [c] + [0] * n, phase=ph, t0=t))
            want.append((x, [0] + TAB[c:c + n]))
            t = x.cs_hi + 25
        await spi_tgt_run(b, bus, want, T)
        cocotb.log.info("RND2 spi seed %d: ctrl %s, %d transfers; tgt mode %d T %g", s, cfg, len(xf), mode, T)


@cocotb.test(skip=GL)
async def test_rnd_i2c(dut):
    b = await ibench(dut, 1)
    for s, r in seeds("i2c"):
        b.r = r
        await fresh(b, True)
        sm = r.randrange(2)
        await iload(b, i2c_img(ctrl=CTL_SM if sm else {}))
        nack = r.randint(1, 6) if r.random() < 0.3 else None
        steps, want, rx, wd, nb, idle = [], [], [], [], 0, False
        for _ in range(r.randint(1, 3)):
            other = r.random() < 0.15
            a = r.choice([x for x in range(1, 0x78) if x != TA]) if other else TA
            n = r.randint(1, 4)
            if r.random() < 0.6 or other:
                d = [r.getrandbits(8) for _ in range(n)]
                st = [(START | BYTE | REL, a << 1)] + [(BYTE | REL, x) for x in d]
                steps += st[:-1] + [(st[-1][0] | STOP, st[-1][1])]
                want.append((a << 1, int(other)))
                idle = other
                for x in d:
                    ack = 1
                    if not idle:
                        nb += 1
                        wd.append(x)
                        if nack is None or nb < nack:
                            ack = 0
                        else:
                            idle = True
                    want.append((x, ack))
            else:
                d = [r.getrandbits(8) for _ in range(n)]
                steps += [(START | BYTE | REL, a << 1 | 1)] + [(BYTE, 0xFF)] * (n - 1) + [(BYTE | REL | STOP, 0xFF)]
                rx += d
                want += [(a << 1 | 1, 0)] + [(x, 0) for x in d[:-1]] + [(d[-1], 1)]
        tgt = I2cTargetModel(TA, tx=rx, nack_after=nack)
        words, bus = await ctrl_run(b, steps, tgt, R_SM if sm else R_FM)
        assert words == want, (s, steps, words, want)
        assert bus.mon.summary() == bus_of(steps, want) and tgt.rx == wd, (s, bus.mon.summary(), tgt.rx, wd)
        # target: writes and reads from a controller model, other addresses NACKed
        b.bus = None
        await fresh(b, True)
        await i2c_tgt_load(b, **(dict(TSU=60) if sm else {}))
        script, host, hwant, reads = [], [], [], []
        for _ in range(r.randint(1, 3)):
            k = r.random()
            if k < 0.5:
                d = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
                script += [S, W(ADDR << 1)] + [W(x) for x in d] + [P]
                hwant += [ADDR << 1] + d
            elif k < 0.85:
                d = [r.getrandbits(8) for _ in range(r.randint(1, 4))]
                script += [S, W(ADDR << 1 | 1)] + [R(0)] * (len(d) - 1) + [R(1), P]
                hwant.append(ADDR << 1 | 1)
                host += d
                reads += d
            else:
                script += [S, W(r.choice([x for x in range(1, 0x78) if x != ADDR]) << 1), W(r.getrandbits(8)), P]
        m, bus = await i2c_tgt_run(b, script, host, SM100 if sm else FM400, R_SM if sm else R_FM, off=r.randrange(4),
                                   active=bool(hwant))            # only other addresses: the chip never drives
        assert b.rx_data(0) == hwant and m.read == reads, (s, script, b.rx_data(0), hwant, m.read, reads)
        cocotb.log.info("RND2 i2c seed %d: %s, ctrl %d steps (NACK after %s), tgt %d ops", s,
                        "100 kHz" if sm else "400 kHz", len(steps), nack, len(script))
