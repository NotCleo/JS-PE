# SPDX-License-Identifier: Apache-2.0
# The demos: a(p) is Cleo A's side, b(p) Cleo B's. Both sides call sync() at the same points.
# Values that belong to a real part come from its datasheet; docs in fpga/README.md.
import math

import debug
import eth
import extras_layers as xl
import f11_layers as f11
import fault
import font
import i2c_layers as i2c
import ps2
from player import *                                             # noqa: F401,F403

UART = ["uart_tx.s", "uart_rx.s"]
FRAME = 1000                                                     # us: a request and its answer over the link between the hosts take up to
#                                                                  four frames of 225 us


# ---------------- D0 self-test: wires inside the FPGA, clocks, chip IDs, codec, PHY, display
WIRE = ["UART A to B", "UART B to A", "SCL", "SDA", "CS", "MOSI", "MISO", "SCK", "SWCLK", "SWDIO"]


def _clock(p, name):
    p.boot()
    p.chip(0)
    for sel in (1, 0):
        p.ctl(1, sel)
        p.us(350)
        ok = p.new("freq")
        p.jmp(ok, FLAG, FREQ_OK)
        p.op(EXP, 5 << 9 | 0x1FF)                                # never comes: a failed check
        p.at(ok)
        p.boot()
        p.chip(0)
    p.line("Cleo %s answers with ID 4A10 at 50 MHz, at 48 MHz and at 50 MHz again" % name)


def d0_a(p):
    bad, end = p.new("bad"), p.new("end")
    p.setr(0, 1)                                                 # stays 1 while every wire is good
    p.us(FRAME)
    for k in range(-1, 10):
        mask = 0x3FF if k < 0 else 0x3FF ^ 1 << k
        p.puts("  %-12s" % (WIRE[k] if k >= 0 else "all at rest"))
        for way in (0, 1):
            p.setr(3, 0x3FF ^ mask)
            p.ctl(4 if way else 3, 1)
            p.us(FRAME)
            p.setr(3, mask)
            ok, on = p.new("ok"), p.new("on")
            p.jmp(ok, WIRES_ARE if way else PEER_WIRES_ARE)
            p.puts("  FAIL, sees ")
            p.hex(5 if way else 4)
            p.setr(0, 2)
            p.jmp(on)
            p.at(ok)
            p.puts("  B to A ok" if way else "  A to B ok")
            p.at(on)
            p.ctl(4 if way else 3, 0)
            p.us(5)
        p.puts("\r\n")
    p.sync()
    p.jmp(bad, DJNZ, 0)
    _clock(p, "A")
    p.sync()
    p.sync()
    p.line("The display must show SELF-TEST and, in a moment, PASS")
    p.jmp(end)
    p.at(bad)
    p.sync(p.steps)
    p.ctl(7, FAIL)
    p.at(end)


def _phy(p):
    # the first ID register, after the PHY's start-up time; up to 4 more tries, 10 ms apart, if it does not answer
    go, again, no, ok = p.new("phy"), p.new("again"), p.new("no"), p.new("ok")
    p.chip(0)                                                    # waited in reset: the capture check replays only what follows
    p.until(FLAG, PHY_OK, 200, go)
    p.at(go)
    p.boot()
    p.load(["mdio_ctrl.s"], {"BIT": 50})
    p.ctl(2, PHY)
    p.us(50)
    p.send(0, b"")
    p.setr(0, 5)
    p.at(again)
    p.send(0, eth.c22_read(1, 2))
    p.get(0)
    p.jmp(no, ACC_EV, 1)
    p.jmp(ok, ACC_IS, 0x1C)
    p.at(no)
    p.get(0, 2)
    p.line("no answer from the Ethernet PHY yet")
    p.ms(10)
    p.again(again, 0)
    p.send(0, eth.c22_read(1, 2))                                # the last try, as a check
    p.expect(0, 0x1C)
    p.at(ok)
    p.expect(0, 0x00)


def d0_b(p):
    p.i2ce = 0
    p.ctl(10, 3)                                                 # follow A's wire commands
    p.sync()
    p.ctl(10, 2)
    _clock(p, "B")
    p.sync()
    p.boot()
    p.load(*READER)
    p.ctl(2, CODEC)
    p.us(50)
    creg(p, 0x4000, 0x01)
    cread(p, 0x4000, 0x01)
    p.line("audio codec ADAU1761 answers at I2C address 3B")
    _phy(p)
    p.line("Ethernet PHY RTL8211E answers at MDIO address 1")
    p.sync()


# ---------------- D1 UART, console to console
HELLO = b"Cleo says hello, both ways. 0123456789"


def d1_a(p):
    p.boot()
    p.load(UART)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    p.line("1 Mbaud, 8N1: Cleo A sends, Cleo B receives and sends back")
    p.puts("  echo: ")
    for k in range(0, len(HELLO), 4):
        p.send(0, HELLO[k:k + 4])
        for x in HELLO[k:k + 4]:
            p.expect(1, x)
            p.op(PUTX, 15)
    p.puts("\r\n")
    end, loop, nokey, norx = p.new("end"), p.new("loop"), p.new("nokey"), p.new("norx")
    p.jmp(end, FLAG, ALL)
    p.line("Self-check passed. Now type: every key goes to Cleo B and back. Esc ends the demo")
    p.puts("  ")
    p.at(loop)
    p.jmp(nokey, NOFLAG, Q[5])
    p.get(5)
    p.jmp(end, ACC_IS, 0x1B)
    p.send_acc()
    p.at(nokey)
    p.jmp(norx, NOFLAG, Q[1])
    p.get(1)
    p.op(PUTX, 15)
    p.at(norx)
    p.jmp(loop)
    p.at(end)
    p.puts("\r\n")


def d1_b(p):
    p.boot()
    p.load(UART)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    for x in HELLO:
        p.expect(1, x)
        p.send(0, [x])
    loop, none, end = p.new("loop"), p.new("none"), p.new("end")
    p.jmp(end, FLAG, ALL)
    p.show(2, "NOW TYPE")
    p.at(loop)
    p.jmp(none, NOFLAG, Q[1])
    p.get(1)
    p.send_acc()
    p.at(none)
    p.jmp(loop, PEER_IS, RUN)
    p.at(end)


# ---------------- D2 SWD
MEMW = int.from_bytes(b"CLEO", "little")
BOX = 455                                                        # cleo_mem.inc SWD_BOX


def _swd_ok(p, value=None):
    p.expect(0, debug.ACK_OK)
    if value is not None:
        p.expect(0, *value.to_bytes(4, "little"))
        _par(p, value)


def _par(p, value):
    # only bit 0 of the parity byte counts (swd_host.s)
    p.get(0)
    good, bad = p.new("par"), p.new("par")
    p.jmp(good if debug.parity(value) else bad, ACC_BIT, 0)
    if not debug.parity(value):
        p.jmp(good)
    p.at(bad)
    p.op(EXP, 0 << 9 | EV)                                       # nothing sends event 0: a failed check
    p.at(good)


def d2_a(p):
    p.boot()
    p.load(["swd_host.s"], {"BIT": 100, "SMP": 50})
    p.sync()
    p.ctl(2, SWD)
    p.sync()
    raw = debug.swd_jtag_to_swd()
    p.send(0, raw)
    p.get(0, len(raw) // 2)
    p.send(0, debug.swd_read(0, 0x0))
    _swd_ok(p, 0x0C001001)
    p.line("DPIDR reads 0C001001: a debug port at 500 kHz, played by Cleo B")
    p.send(0, debug.swd_write(0, 0x4, 0x50000000))
    _swd_ok(p)
    p.send(0, debug.swd_read(0, 0x4))
    _swd_ok(p, 0xF0000000)
    p.line("power-up request acknowledged (CTRL/STAT F0000000)")
    for ap, a, v in ((0, 0x8, 0), (1, 0x4, 0x20000000)):         # SELECT, then TAR
        p.send(0, debug.swd_write(ap, a, v))
        _swd_ok(p)
        p.sync()
        p.sync()
    p.send(0, debug.swd_read(1, 0xC))                            # DRW is posted: the word comes with RDBUFF
    _swd_ok(p, 0)
    p.sync()
    p.sync()
    p.send(0, debug.swd_read(0, 0xC))
    p.puts("  memory word at 20000000: ")
    p.expect(0, debug.ACK_OK)
    for x in MEMW.to_bytes(4, "little"):
        p.expect(0, x)
        p.op(PUTX, 15)
    _par(p, MEMW)
    p.puts("\r\n")
    p.send(0, debug.swd_read(0, 0x0))
    _swd_ok(p, 0x0C001001)


def d2_b(p):
    p.boot()
    p.load(["swd_dp.s"])
    p.sync()
    p.ctl(2, SWD)
    p.sync()
    for ap, a, v in ((0, 0x8, 0), (1, 0x4, 0x20000000)):
        p.expect(0, 0x10 | ap | a)
        p.port.mem.update({BOX + 3: v & 0xFFFF, BOX + 4: v >> 16})   # what the chip must have stored
        p.l.rdmem(BOX + 3, 2)
        p.l.wrmem(BOX + 2, [0])
        p.sync()
        p.sync()
    p.expect(0, 0x10 | 1 | 2 | 0xC)
    p.l.wrmem(BOX, [MEMW & 0xFFFF, MEMW >> 16, 0])
    p.sync()
    p.sync()


# ---------------- D3 hot swap: the scenario of docs/08_demo_hotswap.md, with Cleo B and a console in logic as partners
# program -> (engine on A, options); joybus takes the engine and the words of spi
HOT = {"uart": ("uart_tx.s", {"ENG": 0, "ORG": 0, "BAUD": 115200}), "spi": ("spi_tgt.s", {"ENG": 1, "ORG": 8}),
       "i2c": ("i2c_regs.s", {"ENG": 2, "ORG": 104, "NREG": 16, "RO": 8, "NOTIFY": 0, "TSU": 60}),
       "joybus": ("joybus_dev.s", {"ENG": 1, "ORG": 8})}
HOTB = (["uart_rx.s", "spi_ctrl.s", "i2c_ctrl.s"],
        {"uart_rx.s:ENG": 0, "uart_rx.s:BAUD": 115200, "spi_ctrl.s:ENG": 1, "spi_ctrl.s:BIT": 50, "spi_ctrl.s:SMP": 25,
         "i2c_ctrl.s:ENG": 2})
REGS = [0x19, 0x80, 0x4B, 0x00, 0x50, 0x00, 0xA5, 0x5A, 1, 2, 3, 4, 5, 6, 7, 8]
REPORT = [[0xA0, 0x01, 0x50, 0xB0], [0x00, 0xFF, 0x80, 0x7F]]
WORD = b"CLEO"                                                   # the UART says this over and over
LAST_WORDS, LONG_WORDS = 16, 1000                                # of D3, short enough for one recording, and of D12
H_UART, H_SPI, H_I2C, H_NOSPI, H_JOY, H_PAUSE, H_JOY2, H_END = range(2, 10)      # steps both sides pass


def d3_a(p):
    said, dev = [0], [None]

    def drain():
        # Cleo's engine 1 talks too: the bytes of every SPI transfer, later an event for every Joybus poll. Nobody would
        # take them out of the host's queue during a long text. 1 and 2 are the good events of joybus_dev.s
        if dev[0]:
            lab, end = p.new("dr"), p.new("dr")
            p.at(lab)
            p.jmp(end, NOFLAG, Q[1])
            p.get(1)
            if dev[0] == "joybus":
                p.jmp(lab, ACC_EV, 1)
                p.jmp(lab, ACC_EV, 2)
                p.puts("  the Joybus device reports ")
                p.hex(0)
                p.puts("\r\n")
                p.op(EXP, 3 << 9 | EV | 1)                       # never comes: a failed check
            p.jmp(lab)
            p.at(end)

    def nxt():
        said[0] += 1
        return WORD[(said[0] - 1) % 4]

    def say(n=3):
        # whole words, so that the text goes on after a loop; n: words, None: as many as the demo has at its end
        while said[0] % 4:
            p.send(0, [nxt()])
        lab, one = p.new("say"), p.new("long")
        p.setr(0, n or LONG_WORDS)
        if n is None:
            p.jmp(one, DEMO_IS, 12)
            p.setr(0, LAST_WORDS)
            p.at(one)
        p.at(lab)
        p.send(0, WORD)
        drain()
        p.again(lab, 0)

    def load(n):
        f, d = HOT[n]
        p.load([f], d, keep=True, run=False)

    p.boot()
    p.l.wrmem(28, [0])                                           # spi_tgt.s sends the first bit of the word behind its table
    load("uart")                                                 # before the wires are on: its pad idles high from here
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    p.l.start(0)
    say()
    p.line("1  UART runs on engine 0")
    p.port.talk = nxt
    load("spi")
    p.l.start(1)
    dev[0] = "spi"
    p.sync(H_SPI)
    say()
    p.line("2  SPI loaded and started on engine 1; UART goes on")
    load("i2c")
    p.l.wrmem(i2c.regs_base(16), i2c.regs_words(REGS))
    p.port.talk = None
    p.us(700)                                                    # FIFO and shift register are empty after 6 characters
    p.l.stop(0)
    p.l.start(2)
    p.sync(H_I2C)
    p.us(2000)
    p.line("3  I2C loaded, UART stopped, I2C started on engine 2; SPI goes on")
    p.l.start(0)
    say()
    p.line("4  UART started again; SPI and I2C go on")
    p.sync(H_NOSPI)
    p.l.stop(1)
    p.port.talk = nxt
    load("joybus")
    p.port.talk = None
    drain()                                                      # what SPI left
    dev[0] = "joybus"
    p.l.start(1)
    p.send(1, REPORT[0])
    p.us(20)
    p.sync(H_JOY)
    p.line("5  SPI stopped, Joybus loaded in its place and started; UART and I2C go on")
    say()
    p.sync(H_PAUSE)
    p.send(1, REPORT[1])
    p.us(20)
    p.sync(H_JOY2)
    say(None)
    p.line("   the Joybus device answers with new values too")
    p.us(700)
    p.sync(H_END)
    drain()
    p.line("Cleo B's side checked every character, register and reply on the way")


def d3_b(p):
    p.boot()
    p.load(*HOTB)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()

    def st(ph, k):
        return "hot%d_%d" % (ph, k)

    def spi(k):
        reg = (0, 3, 5, 2)[k]
        p.send(1, [4, reg, 0, 0, 0])
        p.get(1)
        p.expect(1, *TABLE[reg:reg + 3])

    def iic(k):
        w, a = 0x90, 0x48
        if k == 2:
            p.i2c(2, i2c.write(a, [9, 0x3C]), [(w, 0), (9, 0), (0x3C, 0)])
            reg, v = 9, [0x3C]
        else:
            reg = (0, 3, 9, 10)[k]
            v = REGS[reg:reg + 3]
        p.i2c(2, i2c.read(a, len(v), [reg]), [(w, 0), (reg, 0), (w | 1, 0)] + [(x, int(i == len(v) - 1))
                                                                              for i, x in enumerate(v)])

    def joy(k, rep):
        p.ctl(15, k & 1)
        p.expect(5, *(rep if k & 1 else [0x05, 0x00, 0x02]))
        p.us(60)

    act = {H_UART: (), H_SPI: (spi,), H_I2C: (spi, iic), H_NOSPI: (iic,), H_JOY: (iic, lambda k: joy(k, REPORT[0])),
           H_PAUSE: (iic,), H_JOY2: (iic, lambda k: joy(k, REPORT[1]))}
    for ph in range(H_UART, H_END):
        for k in range(4):                                       # k: the character of WORD that comes next
            more, out = p.new("more"), p.new("out")
            p.at(st(ph, k))
            p.jmp(more, NOFLAG, Q[0])
            p.expect(0, WORD[k])
            p.jmp(st(ph, (k + 1) % 4))
            p.at(more)
            p.e = None                                           # reached from several places: select the engine again
            p.jmp(out, PEER_STEP, ph + 1)
            for f in act[ph]:
                f(k)
            p.jmp(st(ph, k))
            p.at(out)
            p.sync(ph + 1)
            p.jmp(st(ph + 1, k))
    for k in (1, 2, 3):
        p.at(st(H_END, k))
    p.op(EXP, 0 << 9 | EV)                                       # the text must end after a whole word
    p.at(st(H_END, 0))
    p.line("UART, SPI, I2C and Joybus partners: every exchange was right")


# ---------------- D4 text on the OLED (SSD1306; board manual and datasheet)
OLED_INIT = [0xAE, 0xA8, 0x1F, 0x8D, 0x14, 0xD9, 0xF1, 0x81, 0x0F, 0xA0, 0xC0, 0xDA, 0x02, 0x20, 0x00, 0x21, 0, 127,
             0x22, 0, 3, 0x40, 0xAF]
OLED_TEXT = ["HELLO FROM CLEO", "SPI AT 6.25 MHZ", "SPI_CTRL.S", "25 WORDS OF CODE"]


def d4_a(p):
    p.line("Cleo B draws on the display of the board. Look there:")
    for t in OLED_TEXT:
        p.line("    " + t)
    p.sync()


def d4_b(p):
    p.ctl(13, 0x80)                                              # the status driver lets go, with a reset pulse
    p.us(50)
    p.boot()
    img = p.load(["spi_ctrl.s"], {"NCS": 2})
    p.ctl(8, 1)                                                  # the bytes that come back mean nothing here
    p.ctl(2, OLED)
    p.send(0, [0, len(OLED_INIT)] + OLED_INIT)                   # CS0 low = command
    for t in OLED_TEXT:
        p.send(0, [1, 128] + font.page(t))                       # CS1 = data
    p.ms(1)
    p.sync()
    return img


# ---------------- D5 all engines at once, both Cleos
D5A = (["i2c_tgt.s", "uart_tx.s", "uart_rx.s", "spi_tgt.s"],
       {"i2c_tgt.s:ENG": 0, "i2c_tgt.s:ORG": 144, "uart_tx.s:ENG": 1, "uart_rx.s:ENG": 2, "spi_tgt.s:ENG": 3})
D5B = (["i2c_ctrl.s", "uart_tx.s", "uart_rx.s", "spi_ctrl.s"],
       {"i2c_ctrl.s:ENG": 0, "uart_tx.s:ENG": 1, "uart_rx.s:ENG": 2, "spi_ctrl.s:ENG": 3, "spi_ctrl.s:BIT": 50,
        "spi_ctrl.s:SMP": 25, "spi_ctrl.s:ORG": 48})
ROUNDS = 8
TABLE = [0xA5, 0x5A, 1, 2, 3, 4, 5, 6]                           # spi_tgt.s


def _r(k, n, s):
    return [(k * 37 + i * 91 + s) & 255 for i in range(n)]


def d5_a(p):
    p.boot()
    p.load(*D5A)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    for k in range(ROUNDS):
        w, r = _r(k, 2, 11), _r(k, 2, 77)
        p.send(1, _r(k, 4, 3))
        p.expect(0, 0x84, *w)
        p.expect(0, 0x85)
        p.send(0, r)
        p.expect(2, *_r(k, 4, 200))
    p.line("%d rounds: I2C target, UART out, UART in and SPI target ran together in one Cleo" % ROUNDS)
    p.sync()


def d5_b(p):
    p.boot()
    p.load(*D5B)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    for k in range(ROUNDS):
        w, r = _r(k, 2, 11), _r(k, 2, 77)
        p.send(1, _r(k, 4, 200))
        reg = k % 4
        p.send(3, [4, reg, 0, 0, 0])
        p.i2c(0, i2c.write(0x42, w) + i2c.read(0x42, 2), [(0x84, 0), (w[0], 0), (w[1], 0), (0x85, 0), (r[0], 0),
                                                         (r[1], 1)])
        p.get(3)
        p.expect(3, *TABLE[reg:reg + 3])
        p.expect(2, *_r(k, 4, 3))
    p.sync()


# ---------------- D6 one reader: a real I2C device, then an emulated one
READER = (["i2c_ctrl.s"], {"RECOV": 1})
CODEC_ADDR = 0x3B                                                # board manual, schematic
T_ADDR, T_ID = 0x4B, 0xCB                                        # ADT7420: address with A1 = A0 = 1, ID register 0x0B
T_REGS = [0x0C, 0x80, 0, 0, 0x20, 0, 0x05, 0, 0x49, 0x80, 0x05, T_ID, 0, 0, 0, 0]    # 25.0 C, then power-on defaults


def creg(p, a, v):
    d = [a >> 8, a & 255, v]
    p.i2c(p.i2ce, i2c.write(CODEC_ADDR, d), [(CODEC_ADDR << 1, 0)] + [(x, 0) for x in d])


def cread(p, a, v):
    p.i2c(p.i2ce, i2c.read(CODEC_ADDR, 1, [a >> 8, a & 255]),
          [(CODEC_ADDR << 1, 0), (a >> 8, 0), (a & 255, 0), (CODEC_ADDR << 1 | 1, 0), (v, 1)])


def d6_a(p):
    p.boot()
    p.load(["i2c_regs.s"], {"ADDR": T_ADDR, "NREG": 16, "RO": 16, "TSU": 60})
    base = i2c.regs_base(16)
    p.l.wrmem(base, i2c.regs_words(T_REGS))
    p.sync()
    p.line("Cleo B runs one I2C reader program for everything below")
    p.sync()
    p.line("real part: the ADAU1761 codec at 3B: registers written and read back")
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    p.sync()
    p.line("emulated part: Cleo A as an ADT7420 sensor at 4B: ID CB, 25.0 C")
    p.l.wrmem(base, i2c.regs_words([0x0D, 0x40]))
    p.sync()
    p.sync()
    p.line("the same sensor after a new value: 26.5 C")


def d6_b(p):
    p.i2ce = 0
    p.boot()
    p.load(*READER)
    p.sync()
    p.ctl(2, CODEC)
    p.us(50)
    p.i2c(0, i2c.write(CODEC_ADDR ^ 1, []), [((CODEC_ADDR ^ 1) << 1, 1)])        # nobody at the next address
    creg(p, 0x4000, 0x01)                                        # core clock on: the other registers need it
    cread(p, 0x4000, 0x01)
    for a, v in ((0x401A, 0x5A), (0x401B, 0xA5)):                # digital input volumes, then back to 0
        creg(p, a, v)
        cread(p, a, v)
        creg(p, a, 0)
        cread(p, a, 0)
    p.line("ADAU1761 at 3B: 4000 = 01, 401A = 5A, 401B = A5 read back")
    p.sync()
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    w = T_ADDR << 1
    p.i2c(0, i2c.read(T_ADDR, 1, [0x0B]), [(w, 0), (0x0B, 0), (w | 1, 0), (T_ID, 1)])
    p.i2c(0, i2c.read(T_ADDR, 2, [0]), [(w, 0), (0, 0), (w | 1, 0), (0x0C, 0), (0x80, 1)])
    p.line("sensor at 4B: ID CB, temperature 0C80 = 25.0 C")
    p.sync()
    p.sync()
    p.i2c(0, i2c.read(T_ADDR, 2, [0]), [(w, 0), (0, 0), (w | 1, 0), (0x0D, 0), (0x40, 1)])
    p.line("sensor at 4B: temperature 0D40 = 26.5 C")
    p.sync()


# ---------------- D7 the same reader against a faulty target
def d7_a(p):
    a = 0x42
    p.boot()
    p.load(["i2c_tgt.s"], {"FAULTS": 1})
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    p.expect(0, a << 1, 0x11, 0x22)
    p.line("healthy target: the write is acknowledged")
    p.sync()
    fault.arm(p.l, 0, "i2c_tgt", 1, pos=2, arg=1)
    p.sync()
    p.expect(0, a << 1, 0x11, 0x22)
    p.line("fault 1, NACK on the second data byte: the reader sees it")
    p.sync()
    fault.arm(p.l, 0, "i2c_tgt", 3)
    p.sync()
    p.line("fault 2, target does not answer its address: NACK, the next try works")
    p.sync()
    p.expect(0, a << 1, 0x11)
    fault.arm(p.l, 0, "i2c_tgt", 2, pos=1, arg=250)
    p.sync()
    p.expect(0, a << 1, 0x11)
    p.line("fault 3, clock held low for 80 us: the reader waits and goes on")
    p.sync()
    p.expect(0, a << 1 | 1)                                      # a read that gets no data: SCL stays low
    p.sync()
    p.line("fault 4, clock held low for good: the reader gives up after 1 ms")
    p.ctl(2, 0)
    p.chip(0)
    p.boot()
    p.load(["i2c_tgt.s"], {"FAULTS": 1})
    p.ctl(2, WIRES)
    fault.arm(p.l, 0, "i2c_tgt", 4, pos=1, arg=255)
    p.sync()
    p.sync()
    p.line("fault 5, data line stuck low: nine clocks and a STOP free the bus")
    p.ctl(12)
    p.sync()
    p.expect(0, a << 1, 0x33)
    p.line("healthy again")


def d7_b(p):
    a = 0x42
    w = a << 1
    p.boot()
    p.load(*READER)
    p.sync()
    p.ctl(2, WIRES)
    p.sync()
    p.i2c(0, i2c.write(a, [0x11, 0x22]), [(w, 0), (0x11, 0), (0x22, 0)])
    p.sync()
    p.sync()
    p.i2c(0, i2c.write(a, [0x11, 0x22]), [(w, 0), (0x11, 0), (0x22, 1)])
    p.line("NACK seen on the second data byte")
    p.sync()
    p.sync()
    p.i2c(0, i2c.write(a, [0x11]), [(w, 1), (0x11, 1)])
    p.line("no answer to the address")
    p.sync()
    p.i2c(0, i2c.write(a, [0x11]), [(w, 0), (0x11, 0)])
    p.sync()
    p.i2c(0, i2c.write(a, [0x11]), [(w, 0), (0x11, 0)])
    p.line("stretched clock tolerated")
    p.sync()
    p.i2c(0, i2c.read(a, 1), [(w | 1, 0), i2c.EV_TIMEOUT])
    p.line("clock held low: timeout after 1 ms")
    p.sync()
    p.sync()
    p.i2c(0, i2c.write(a, [0x5A], stop=False), [(w, 0), None])
    # 9 clocks may end before the target lets go: event 5, then once more
    loop, free = p.new("rec"), p.new("free")
    p.setr(0, 20)
    p.at(loop)
    p.send(0, i2c.flat(i2c.recover()))
    p.get(0)
    p.jmp(free, ACC_EV, i2c.EV_RECOVERED)
    p.us(20)
    p.again(loop, 0)
    p.op(EXP, 0 << 9 | EV | i2c.EV_RECOVERED)
    p.at(free)
    p.line("stuck data line: bus freed by the recovery step")
    p.sync()
    p.sync()
    p.i2c(0, i2c.write(a, [0x33]), [(w, 0), (0x33, 0)])


# ---------------- D8 codec: I2C set-up and I2S audio from one Cleo
# MCLK 12.5 MHz = 256 fs and a frame of 1024 clk at 50 MHz: both from one MMCM, so fs = 48.83 kHz exactly on both sides
I2S = (["i2s.s", "i2c_ctrl.s", "\n.slots 0, 1, 0, 1\n"],
       {"i2s.s:ENG": 0, "i2c_ctrl.s:ENG": 1, "HALF": 16, "FRAC": 0, "DUPLEX": 1})
CODEC_INIT = [(0x4000, 0x01),                                    # R0 core clock on, MCLK = 256 fs, no PLL
              (0x40F9, 0x7F), (0x40FA, 0x03),                    # R65, R66 digital clocks
              (0x4015, 0x00), (0x4016, 0x20),                    # R15, R16 serial port: target, I2S, 32 BCLK per frame
              (0x4017, 0x00), (0x40F8, 0x00),                    # R17, R64 converters and serial port at fs
              (0x40F2, 0x01), (0x40F3, 0x01),                    # R58, R59 serial port straight to DAC and from ADC
              (0x4029, 0x03), (0x402A, 0x03),                    # R35, R36 playback power, both DACs
              (0x401C, 0x21), (0x401E, 0x41),                    # R22, R24 left and right DAC into their mixers
              (0x4023, 0x97), (0x4024, 0x97),                    # R29, R30 headphone -20 dB, on
              (0x400A, 0x01), (0x400B, 0x05),                    # R4, R5 record mixer left: line-in 0 dB
              (0x400C, 0x01), (0x400D, 0x05),                    # R6, R7 the same, right
              (0x4019, 0x13)]                                    # R19 both ADCs


PERIODS = 400                                                    # of the tone: 0.4 s, on the board as in the simulation


TONE = [round(8000 * math.sin(2 * math.pi * k / 48)) for k in range(48)]


def tone(s=TONE):
    return xl.i2s_pack([v for x in s for v in (x, x)], prev=s[-1])


def d8_a(p):
    p.line("Headphones: the BLACK jack (J3), volume is set low. Without them the codec is still checked")
    p.line("0.4 s of a 1 kHz tone, made by Cleo's I2S program after its I2C program has set up the codec")
    p.sync()
    p.line("the codec took all %d settings" % len(CODEC_INIT))
    p.op(SYNC, 100)
    p.line("0.4 s of tone went out and the codec kept sending. Only ears can tell if it was heard")
    end = p.new("end")
    p.jmp(end, FLAG, ALL)
    p.line("Self-check passed. Now the BLUE jack (line in, J7) goes to the headphones, through Cleo both ways")
    p.line("Esc ends the demo")
    loop = p.new("loop")
    p.at(loop)
    p.jmp(loop, NOFLAG, Q[5])
    p.get(5)
    p.jmp(end, ACC_IS, 0x1B)
    p.jmp(loop)
    p.at(end)


def d8_b(p):
    p.i2ce = 1
    p.boot()
    p.load(*I2S)
    p.ctl(2, CODEC)
    p.us(50)
    for a, v in CODEC_INIT:
        creg(p, a, v)
        cread(p, a, v)
    p.sync()
    t = tone()
    lag = 8
    p.send(0, t[:4 * lag])                                       # 8 frames ahead of the ones that come back
    inner = p.new("per")
    p.setr(0, PERIODS)
    p.at(inner)
    for k in range(len(t) // 4):
        i = (k + lag) * 4 % len(t)
        p.send(0, t[i:i + 4])
        p.get(0, 4)
    p.again(inner, 0)
    p.op(SYNC, 100)
    end, loop = p.new("end"), p.new("loop")
    p.jmp(end, FLAG, ALL)
    p.show(2, "LINE IN TO PHONE")
    p.at(loop)                                                   # what comes in goes out, 8 frames later
    for _ in range(16):
        p.get(0)
        p.send_acc()
    p.jmp(loop, PEER_IS, RUN)
    p.at(end)


# ---------------- D9 PS/2 keyboard on the USB-HID port
def d9_a(p):
    end, loop = p.new("end"), p.new("loop")
    p.line("A USB keyboard belongs into the USB HOST port (J15)")
    p.op(SYNC, 100)
    p.jmp(end, FLAG, ALL)
    p.line("Type on that keyboard: the letters appear here and on the display. Esc on it ends the demo")
    p.at(loop)
    p.jmp(loop, PEER_IS, RUN)
    p.at(end)


def d9_b(p):
    nokey, silent, mouse, skip, end, loop, sent, fa, ab, wrong = map(p.new, (
        "nokey", "silent", "mouse", "skip", "end", "loop", "sent", "fa", "ab", "wrong"))
    p.ctl(2, PS2)
    p.ms(100)                                                    # waited in reset: the capture check replays only what follows
    p.boot(PS2)
    p.load(["ps2_host.s"])
    p.send(0, ps2.h_release())
    p.ms(1)
    p.ctl(12)                                                    # a report from before is dropped
    p.link_keep()
    p.send(0, ps2.h_send(0xF2))                                  # read ID
    p.get(0, 1, 200, True)
    for cond, imm in ((FLAG, TMO), (ACC_EV, 5), (ACC_EV, 2)):
        p.jmp(nokey, cond, imm)
    p.jmp(sent, ACC_EV, 1)
    p.jmp(wrong)
    p.at(sent)                                                   # the converter of the board takes the command also when
    p.get(0, 1, 200, True)                                       # no keyboard is plugged in: only an answer counts
    p.jmp(silent, FLAG, TMO)
    p.jmp(fa, ACC_IS, 0xFA)
    p.jmp(wrong)
    p.at(fa)
    p.get(0, 1, 200)
    p.jmp(mouse, ACC_IS, 0x00)
    p.jmp(ab, ACC_IS, 0xAB)
    p.at(wrong)
    p.puts("  not the answer of a keyboard: ")
    p.hex(0)
    p.puts("\r\n")
    p.op(EXP, 3 << 9 | 0xFA)                                     # never comes: a failed check
    p.at(ab)
    p.puts("  keyboard ID AB ")
    p.get(0, 1, 200)
    p.hex(0)
    p.puts(" (AB 83 is a standard keyboard)\r\n")
    p.op(SYNC, 100)
    p.jmp(end, FLAG, ALL)
    p.show(2, "TYPE:")
    p.show(3, "")
    p.ctl(13, 48)
    p.puts("  ")
    p.at(loop)
    p.get(0, 1, 500, True)
    p.jmp(loop, FLAG, TMO)
    up, ext = p.new("up"), p.new("ext")
    p.jmp(up, ACC_IS, 0xF0)
    p.jmp(ext, ACC_IS, 0xE0)
    p.jmp(end, ACC_IS, 0x76)                                     # Esc
    for ch, code in KEYS.items():
        no = p.new("k")
        yes = p.new("y")
        p.jmp(yes, ACC_IS, code)
        p.jmp(no)
        p.at(yes)
        p.puts(ch)
        p.puts(ch, True)
        p.jmp(loop)
        p.at(no)
    p.jmp(loop)
    p.at(ext)                                                    # E0 xx, E0 F0 xx
    p.get(0, 1, 500, True)
    p.jmp(up, ACC_IS, 0xF0)
    p.jmp(loop)
    p.at(up)                                                     # the code after F0 is a key going up
    p.get(0, 1, 500, True)
    p.jmp(loop)
    p.at(mouse)
    p.line("a mouse is plugged in, no keyboard: skipped")
    p.jmp(skip)
    p.at(silent)
    p.line("the converter of the board took the command, no keyboard answers: skipped")
    p.jmp(skip)
    p.at(nokey)
    p.line("nothing answers, neither converter nor keyboard: skipped")
    p.at(skip)
    p.ctl(7, SKIP)
    p.op(SYNC, 100)
    p.at(end)
    p.puts("\r\n")


# scan code set 2
KEYS = dict(zip("ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789 ",
                [0x1C, 0x32, 0x21, 0x23, 0x24, 0x2B, 0x34, 0x33, 0x43, 0x3B, 0x42, 0x4B, 0x3A, 0x31, 0x44, 0x4D, 0x15,
                 0x2D, 0x1B, 0x2C, 0x3C, 0x2A, 0x1D, 0x22, 0x35, 0x1A, 0x45, 0x16, 0x1E, 0x26, 0x25, 0x2E, 0x36, 0x3D,
                 0x3E, 0x46, 0x29]))


# ---------------- D10 MDIO: the Ethernet PHY (RTL8211E, address 1: board manual; ID 001C C915: datasheet)
def d10_a(p):
    p.line("Cleo B asks the Ethernet PHY of the board who it is")
    p.sync()
    p.line("RTL8211E at address 1: ID registers 001C and C915, as in its datasheet")


def d10_b(p):
    _phy(p)
    p.send(0, eth.c22_read(1, 3))
    p.expect(0, 0x15, 0xC9)
    p.send(0, eth.c22_read(2, 2))                                # nobody at address 2
    p.expect(0, EV | 1)
    p.get(0, 2)
    p.line("PHY at address 1: ID 001C C915. Address 2: no answer")
    p.sync()


# ---------------- D11 microSD: only read
def d11_a(p):
    p.line("Cleo B reads the first block of the microSD card")
    p.op(SYNC, 100)


def d11_b(p):
    e, nocard, end = 0, p.new("nocard"), p.new("end")
    p.ctl(2, SD)                                                 # also powers the slot
    p.ms(250)                                                    # waited in reset: the capture check replays only what follows
    p.boot(SD)
    p.load(["sd_spi.s"])
    p.send(e, f11.sd_speed(125) + f11.sd_clocks(10))
    p.expect(e, EV | 1)
    p.send(e, f11.sd_cmd(0))
    p.get(e)
    p.jmp(nocard, ACC_EV, 2)
    ok = p.new("cmd0")
    p.jmp(ok, ACC_IS, 1)
    p.op(EXP, e << 9 | 1)
    p.at(ok)
    p.expect(e, EV | 1)
    p.send(e, f11.sd_cmd(8, 0x1AA, 4))
    p.expect(e, 1)
    p.get(e, 2)
    p.expect(e, 1, 0xAA, EV | 1)
    loop, ready = p.new("acmd41"), p.new("ready")
    p.setr(0, 1000)
    p.at(loop)
    p.send(e, f11.sd_cmd(55))
    p.get(e)
    p.expect(e, EV | 1)
    p.send(e, f11.sd_cmd(41, 0x40000000))
    p.get(e)
    p.jmp(ready, ACC_IS, 0)
    p.expect(e, EV | 1)
    p.ms(1)
    p.again(loop, 0)
    p.op(EXP, e << 9)
    p.at(ready)
    p.expect(e, EV | 1)
    p.send(e, f11.sd_cmd(58, 0, 4))
    p.expect(e, 0)
    p.get(e, 4)
    p.expect(e, EV | 1)
    p.send(e, f11.sd_speed(8))
    p.send(e, f11.sd_cmd(17, 0, keep=True))
    p.expect(e, 0, EV | 1)
    p.send(e, f11.sd_read())
    p.get(e, 510)
    p.puts("  block 0 read, CRC-16 good, last two bytes ")
    for _ in range(2):
        p.get(e)
        p.hex(0)
    p.puts(" (55AA on a formatted card)\r\n")
    p.expect(e, EV | 1)
    p.op(SYNC, 100)
    p.jmp(end)
    p.at(nocard)
    p.line("no card answers: skipped")
    p.ctl(7, SKIP)
    p.op(SYNC, 100)
    p.at(end)


# number: (title, short title for the 16-character display, Cleo A, Cleo B)
DEMOS = {
    0: ("self-test: wires, clocks, parts", "SELF-TEST", d0_a, d0_b),
    1: ("UART from Cleo A to Cleo B and back", "UART", d1_a, d1_b),
    2: ("SWD probe reads a target", "SWD", d2_a, d2_b),
    3: ("hot swap: programs change while others run", "HOT SWAP", d3_a, d3_b),
    4: ("SPI: text on a real OLED", "OLED", d4_a, d4_b),
    5: ("all engines at once in both Cleos", "ALL ENGINES", d5_a, d5_b),
    6: ("I2C: real part and emulated part, one reader", "I2C REAL/EMUL", d6_a, d6_b),
    7: ("I2C: the same reader against faults", "I2C FAULTS", d7_a, d7_b),
    8: ("I2C and I2S: audio codec", "AUDIO", d8_a, d8_b),
    9: ("PS/2 keyboard", "KEYBOARD", d9_a, d9_b),
    10: ("MDIO: Ethernet PHY", "MDIO", d10_a, d10_b),
    11: ("microSD card", "MICROSD", d11_a, d11_b),
    12: ("hot swap with a long text: 1000 words", "LONG HOTSWAP", lambda p: p.jmp("demo3"), lambda p: p.jmp("demo3")),
}
LAST = 12
