# The fault matrix, I2C and SPI rows: which driver, which fault, who makes it, and what the user does meanwhile.
# Every row is one function call of the runner in matrix.py; nothing else changes between the runs.
#   where: "Cleo"  = the fault is made by the program on the simulated chip (its fault build or a build option)
#          "wire"  = the bench acts on the line, outside the chip (a short, a second controller)
#          "model" = the bench's stand-in for the RP2350 hands the chip wrong contents; the wire protocol is correct
import cleo_i2c as ci
import cleo_spi as cs
import fault

DEV = "/sys/bus/i2c/devices/7-%04x/"
TIME = [0x56, 0x34, 0x12, 0x04, 0x30, 0x12, 0x26]                        # 2026-12-30 12:34:56
NACK, STRETCH, IGNORE, STUCK = 1, 2, 3, 4                                # fault types of i2c_tgt.s
EVER = 255


def eeprom():
    return ci.Regs(range(256), 256, at_stop=True)


def pca():
    return ci.Regs([0x05, 0xFF, 0x00, 0xFF], 4, inc=False, fixed=(0,))


# name -> i2c name, address, device model, read (operation, good value), write (operation, what the part then holds)
I2C = {
    "lm75": ("lm75", 0x48, ci.Lm75, ("text", DEV % 0x48 + "hwmon/hwmon*/temp1_input"), "25500",
             ("echo", DEV % 0x48 + "hwmon/hwmon*/temp1_max", "70000"), lambda d: bytes(d.regs[3]).hex(), "4600"),
    "at24": ("24c02", 0x50, eeprom, ("hexread", DEV % 0x50 + "eeprom", "4", "16"), "10111213",
             ("hexwrite", DEV % 0x50 + "eeprom", "a1b2c3d4", "32"), lambda d: bytes(d.mem[32:36]).hex(), "a1b2c3d4"),
    "rtc-ds1307": ("ds1307", 0x68, lambda: ci.Regs(TIME, 64), ("rtc_read", "rtc-ds1307"), "2026-12-30 12:34:56",
                   ("rtc_set", "rtc-ds1307", "2027", "1", "2", "3", "4", "5"), lambda d: bytes(d.mem[:7]).hex(),
                   "05040301020127"),
    "pca953x": ("pca9554", 0x20, pca, ("gpio_in", "7-0020", "2"), "1",
                ("gpio_out", "7-0020", "4", "0"), lambda d: "out %02x dir %02x" % (d.mem[1], d.mem[3]), "out ef dir ef"),
}


def i2c_rows():
    rows = []

    def row(drv, key, title, where, wire, **k):
        rows.append(dict(id="%s/%s" % (drv, key), bus="i2c", driver=drv, fault=title, where=where, wire=wire, **k))
    for d in I2C:
        row(d, "probe-nack", "no answer while the driver binds", "Cleo", "NACK on every address", op="bind", arm=(NACK, 0, EVER))
        row(d, "nack-once", "NACK on the address, once", "Cleo", "one address NACKed, then normal", op="read", arm=(NACK, 0, 1))
        row(d, "nack-ever", "NACK on the address, for good", "Cleo", "NACK on every address", op="read", arm=(NACK, 0, EVER))
        row(d, "nack-write", "NACK in the middle of a write", "Cleo", "first data byte NACKed, once", op="write",
            arm=(NACK, 5, 1, 1) if d == "pca953x" else (NACK, 2, 1, 1))
        row(d, "stretch-short", "clock stretch below the adapter timeout", "Cleo", "SCL held low for 4,080 clk, 40 ms or more in the guest, timeout 1 s",
            op="read", arm=(STRETCH, 1, 255))
        row(d, "stretch-long", "clock stretch beyond the adapter timeout", "Cleo", "SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms (the default)",
            op="read", arm=(STRETCH, 1, 255), timeout=100, pace=0.005)
        row(d, "sda-chip", "SDA stuck low for a while", "Cleo", "SDA held low for 4,080 clk from the address ACK",
            op="read", arm=(STUCK, 0, 255))
        row(d, "sda-short", "SDA stuck low for good", "wire", "SDA held low from outside until after the first try",
            op="read", short=True)
        row(d, "arb-addr", "arbitration lost in the address", "wire", "another controller pulls one address bit low",
            op="read", other_ctl=(1, {0x48: 3, 0x50: 2, 0x68: 1, 0x20: 1}[I2C[d][1]]))
        row(d, "arb-data", "arbitration lost in write data", "wire", "another controller pulls one data bit low",
            op="write", other_ctl={"lm75": (1, 19), "at24": (1, 18), "rtc-ds1307": (1, 23), "pca953x": (3, 18)}[d])

    def temp(raw):
        def f(dev):
            dev.regs[0] = raw
        return f

    def reg(k, v):
        def f(dev):
            dev.mem[k] = v
        return f
    row("lm75", "range-high", "temperature above the part's range", "model", "raw 7FE0 (127.875 °C; the part ends at 125 °C)",
        op="read", data=temp([0x7F, 0xE0]))
    row("lm75", "range-low", "temperature below the part's range", "model", "raw 8000 (-128 °C; the part ends at -55 °C)",
        op="read", data=temp([0x80, 0x00]))
    row("at24", "stretch-25ms", "clock stretch beyond the adapter timeout, driver with its default `write_timeout` of 25 ms", "Cleo",
        "SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms", op="read", arm=(STRETCH, 1, 255), timeout=100, at24_ms=25, pace=0.005)
    row("at24", "data", "wrong byte in the memory", "model", "third byte is 00 in place of 12", op="read", data=reg(18, 0))
    row("rtc-ds1307", "bcd-range", "invalid BCD time, minutes 7A", "model", "minute register 7A", op="read", data=reg(1, 0x7A))
    row("rtc-ds1307", "bcd-digit", "invalid BCD digit, minutes 3F", "model", "minute register 3F", op="read", data=reg(1, 0x3F))
    row("rtc-ds1307", "month0", "month 0", "model", "month register 00", op="read", data=reg(5, 0))
    row("rtc-ds1307", "halted", "clock-halt bit set", "model", "seconds register D6", op="read", data=reg(0, 0xD6))
    row("pca953x", "data", "wrong input level", "model", "input register 01 in place of 05", op="read", data=reg(0, 0x01))
    row("i2c-dev PEC", "good", "-", "-", "correct PEC from the chip, for comparison", op="pec", bad=False)
    row("i2c-dev PEC", "bad", "wrong PEC", "model", "55 in the place of the PEC", op="pec", bad=True)
    return rows


# ---------------------------------------------------------------- SPI
SPI = "/sys/bus/spi/devices/spi*/"                                       # the only SPI device
READ8 = ("hexread", SPI + "eeprom", "8", "0")
READF = ("hexread", SPI + "fram", "8", "0")
WRITE8 = ("hexwrite", SPI + "eeprom", "a1b2c3d4", "64")
DATA = bytes(range(0x10, 0x20))
FRAM = bytes([0]) + DATA[1:8]                                            # its first byte is also the status register
FM_ID = [0x7F] * 6 + [0xC2, 0x22, 0x00]                                  # 32 KB FRAM
ADC, DELTA, OLD = 0x205, 0x123456, 0x0ABCDE                              # OLD: the conversion before, still in the part


def fm25():
    # register device: RDSR (05), READ (03, two address bytes, data), RDID (9F), RDSN (C3)
    return cs.table({**{5 + k: b for k, b in enumerate(FRAM)}, **{0x9F + k: b for k, b in enumerate(FM_ID)},
                     **{0xC3 + k: k + 1 for k in range(8)}})


def mcp3008(value=ADC, null=0):
    # after the command byte: null bit, 10 data bits, MSB first, as the driver unpacks them (rx[0] << 2 | rx[1] >> 6)
    return cs.table({0x60: value >> 2, 0x61: (value & 3) << 6 | null})


def mcp3550(value=DELTA, busy=0):
    # 32 clocks: data ready (0 = ready), 24 bits, 7 ones
    w = busy << 31 | value << 7 | 0x7F
    return cs.SpiChip("spi_wtgt", send=[w >> 16 & 255, w >> 24, w & 255, w >> 8 & 255], BITS=32)


def held(chip):
    base = cs.flash_base(128)
    return bytes(chip.c.mem[base + 64:base + 68]).hex()


SPI_DEV = {     # name on the bus -> healthy chip, read, good value
    "at25": (lambda: cs.flash(DATA), READ8, DATA[:8].hex()),
    "fm25": (fm25, READF, FRAM.hex()),
    "mcp3008": (mcp3008, ("text", SPI + "iio:device*/in_voltage0_raw"), str(ADC)),
    "mcp3550-50": (mcp3550, ("text", SPI + "iio:device*/in_voltage0-voltage1_raw"), str(DELTA)),
}


def busy():
    c = cs.flash(DATA, 335000)
    c.write_enable_and_program()
    return c


def spi_rows():
    rows = []

    def row(drv, dev, key, title, where, wire, **k):
        rows.append(dict(id="%s/%s" % (drv, key), bus="spi", driver=drv, dev=dev, fault=title, where=where, wire=wire, **k))
    w = fault.word
    row("at25", "fm25", "id", "wrong ID (FRAM part, RDID)", "Cleo", "seventh ID byte 3D in place of C2", op="bind",
        frame={1: w("spi_tgt", 1, 6, 0xFF)})
    row("at25", "at25", "busy-probe", "busy bit stuck while the driver binds", "Cleo", "status 03 for ever", op="bind", busy=True)
    row("at25", "at25", "busy-write", "busy bit stuck after a write", "Cleo", "status 03 after the page write", op="write",
        chip=lambda: cs.flash(DATA, 335000))
    row("at25", "at25", "busy-read", "busy during a read", "Cleo", "a page write is still running; the chip does not answer the read", op="read", chip=busy)
    for v in (0, 1):
        for op, name in (("bind", "while the driver binds"), ("read", "during a read"), ("write", "during a write")):
            row("at25", "at25", "miso%d-%s" % (v, op), "MISO stuck at %d %s" % (v, name), "wire", "every bit read is %d" % v,
                op=op, stuck=v)
    row("at25", "fm25", "data", "one wrong bit in the data (FRAM part)", "Cleo", "second data byte 01 in place of 11", op="read",
        frame={0: w("spi_tgt", 1, 3, 0x10)})
    row("mcp320x", "mcp3008", "data", "wrong data", "Cleo", "first data byte with its top bit flipped", op="read",
        frame={0: w("spi_tgt", 1, 0, 0x80)})
    row("mcp320x", "mcp3008", "slip", "response one bit short", "Cleo", "first data byte has 7 bits, the rest moves up", op="read",
        frame={0: w("spi_tgt", 2, 0, 1)})
    row("mcp320x", "mcp3008", "miso0", "MISO stuck at 0", "wire", "every bit read is 0", op="read", stuck=0)
    row("mcp320x", "mcp3008", "miso1", "MISO stuck at 1", "wire", "every bit read is 1", op="read", stuck=1)
    row("mcp320x", "mcp3550-50", "busy", "never ready (MCP3550 data-ready bit)", "Cleo", "data-ready bit 1, the old value 703710 behind it",
        op="read", chip=lambda: mcp3550(OLD, busy=1))
    row("mcp320x", "mcp3550-50", "miso1-3550", "MISO stuck at 1 (MCP3550)", "wire", "every bit read is 1", op="read", stuck=1)
    return rows
