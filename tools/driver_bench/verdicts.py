# What the runs showed, one entry per row: driver's behaviour, recovered?, layer that saw it. report.py checks that every
# row has both a result and an entry. "Recovered" is about the user's next try once the fault is gone, unless it says more.
ABOUT = {
    "lm75": "Temperature sensor, read through hwmon; a healthy read gives 25500 (25.5 °C). Write row: the upper limit `temp1_max`.",
    "at24": "EEPROM 24C02, read through nvmem; a healthy read of bytes 0x10 to 0x13 gives `10111213`. The driver ran with `write_timeout=1000` "
            "(default 25 ms), because the bus is about 300 times slower than at 100 kbit/s.",
    "rtc-ds1307": "Clock chip DS1307, read through `/dev/rtc`. Write row: setting the time.",
    "pca953x": "GPIO expander PCA9554, used through the GPIO character device. Read rows: input 2, healthy value 1. Write row: output 4 to 0.",
    "i2c-dev PEC": "Not a driver's row: none of the drivers above uses PEC here. The kernel's SMBus code checks it when a program asks through i2c-dev.",
    "at25": "SPI EEPROM on `spi_flash.s`; two rows use its FRAM mode on `spi_tgt.s`. The harness holds each edge until Cleo has answered.",
    "mcp320x": "SPI ADC, read through iio: MCP3008 (healthy value 517) and MCP3550 (healthy value 1193046, old value 703710). Edges are held as for at25.",
    "usbhid keyboard": "Boot keyboard on `usb_ls.s`; a healthy run types a and b. The kernel sees the USB/IP server's verdict on wire faults, "
                       "so the CRC16 and data toggle rows show how USB/IP reacts, not a real host controller.",
    "usbhid mouse": "Mouse with 3 buttons on `usb_ls.s`; a healthy run clicks and moves.",
    "usbhid generic": "Vendor-defined HID device, read through hidraw; a healthy run gives two reports of 4 bytes. The row with the long report shows "
                      "how USB/IP reacts, not a real host controller.",
    "OpenOCD SWD": "OpenOCD's own ADIv5 code against `swd_dp.s` on the RTL.",
    "OpenOCD JTAG": "OpenOCD's own JTAG code against `jtag_tap.s` on the RTL.",
}
BUS = "I2C core (i2c-algo-bit)"
SAID = {}


def say(row, did, recovered, layer):
    SAID[row] = (did, recovered, layer)


def rows():
    import cleo_usb
    import rows as r
    out = {x["id"]: (x["driver"], x["fault"], x["where"], x["wire"]) for x in r.i2c_rows() + r.spi_rows() + cleo_usb.rows()}
    here = open(__file__.replace("verdicts", "openocd_faults"), encoding="utf-8").read()
    table = here[here.index("\nROWS = {") + 8:]
    for i, x in eval(table[:table.index("\n}") + 2]).items():                  # that file needs cocotb to import
        out[i] = ("OpenOCD " + i[8:].split("/")[0].upper(),) + x
    order = [x[0] for x in out.values()]
    return dict(sorted(out.items(), key=lambda x: order.index(x[1][0])))         # one table per driver


# ---------------- I2C: what all four drivers share
for d in ("lm75", "at24", "rtc-ds1307", "pca953x"):
    say(d + "/nack-once", "Nothing to see: i2c-algo-bit repeats the address, the driver gets the right value.", "yes, by itself", BUS)
    say(d + "/stretch-short", "Waits, then the right value.", "yes, by itself", BUS)
    say(d + "/arb-addr", "The wrong address gets no ACK and is repeated: right value.", "yes, by itself", BUS + ", as a NACK")
say("lm75/probe-nack", "Not bound, no hwmon device.", "yes, by a second bind", "driver, in probe")
say("rtc-ds1307/probe-nack", "Not bound, no RTC.", "yes, by a second bind", "driver, in probe")
say("pca953x/probe-nack", "Not bound, no GPIO chip.", "yes, by a second bind", "driver, in probe")
say("at24/probe-nack", "Not bound: the driver reads one byte first, repeats that until its `write_timeout` (here 1 s) is over, and gives up.", "yes, by a second bind", "driver, in probe")
for d in ("lm75", "rtc-ds1307", "pca953x"):
    say(d + "/nack-ever", "ENXIO at once, after the bus code's repeated addresses.", "yes, next try", BUS)
    say(d + "/nack-write", "EIO at once; the driver does not repeat the write.", "yes, next try", BUS)
say("at24/nack-ever", "Repeats until its `write_timeout` is over, then ETIMEDOUT.", "yes, next try", "driver")
say("at24/nack-write", "The driver repeats the write; the user sees success and the data is right.", "yes, by itself", "driver")
say("lm75/stretch-long", "ETIMEDOUT, one kernel log line.", "yes, next try", BUS)
say("lm75/arb-data", "**Success is reported, a wrong limit is stored** (0600 for 4600).", "no; a second write repairs it", "nobody")
say("lm75/sda-chip", "**0 °C without an error**: every ACK looks right.", "yes, next try", "nobody")
say("lm75/sda-short", "**0 °C without an error.** The kernel does not try to free the bus.", "no while the line is low; then yes", "nobody")
say("lm75/range-high", "127.5 °C is passed on; no range check.", "yes, next read", "nobody")
say("lm75/range-low", "-128 °C is passed on; no range check.", "yes, next read", "nobody")
say("at24/sda-chip", "**Wrong bytes without an error**: zeros until the line is free.", "yes, next try", "nobody")
say("at24/sda-short", "**Zeros without an error.** The kernel does not try to free the bus.", "no while the line is low; then yes", "nobody")
say("at24/arb-data", "**Success is reported, a wrong byte is stored** (21 for a1).", "no; a second write repairs it", "nobody")
say("at24/data", "The wrong byte is passed on; an EEPROM read has no check.", "yes, next read", "nobody")
say("rtc-ds1307/sda-chip", "EINVAL: day 0 and month 0 are no date.", "yes, next try", "RTC core, validity check")
say("rtc-ds1307/sda-short", "EINVAL: day 0 and month 0 are no date. The kernel does not try to free the bus.",
    "no while the line is low; then yes", "RTC core, validity check")
say("rtc-ds1307/arb-data", "**Success is reported, a wrong time is stored** (second 1 for 5).", "no; a second write repairs it", "nobody")
say("rtc-ds1307/bcd-range", "EINVAL: 80 minutes.", "yes, next read", "RTC core, validity check")
say("rtc-ds1307/bcd-digit", "**3F is taken as 45 minutes**: the digit F is not refused.", "yes, next read", "nobody")
say("rtc-ds1307/month0", "EINVAL.", "yes, next read", "RTC core, validity check")
say("rtc-ds1307/halted", "EINVAL: the time of a stopped clock is refused.", "yes, next read", "driver")
say("pca953x/sda-chip", "**Input reads 0 without an error.**", "yes, next try", "nobody")
say("pca953x/sda-short", "**Input reads 0 without an error.** The kernel does not try to free the bus.",
    "no while the line is low; then yes", "nobody")
say("pca953x/arb-data", "**Success is reported, a second output switches too** (6f for ef).",
    "no; the same write again changes nothing, the driver's register cache is wrong", "nobody")
say("pca953x/data", "The wrong level is passed on.", "yes, next read", "nobody")
say("i2c-dev PEC/good", "The value is accepted.", "-", "-")
say("i2c-dev PEC/bad", "EBADMSG.", "yes, next read", "SMBus code of the I2C core")

# ---------------- SPI
say("at25/id", "Not bound: \"unrecognized JEDEC ID format\".", "yes, by a second bind", "driver, in probe")
say("at25/busy-probe", "Not bound: \"Not ready\".", "yes, by a second bind once the chip is ready", "driver, in probe")
say("at25/busy-write", "ETIMEDOUT after the driver's 25 ms, though the data is stored.",
    "yes, once the chip is ready", "driver")
say("at25/busy-read", "**ff without an error**: the driver does not ask for the status before a read.", "yes, once the chip is ready", "nobody")
say("at25/miso0-bind", "**Binds**: status 00 looks ready.", "-", "nobody")
say("at25/miso0-read", "**Zeros without an error.**", "yes, next read", "nobody")
say("at25/miso0-write", "Success is reported; the driver cannot tell that the status it reads is not the chip's. Here the data was stored.",
    "yes", "nobody")
say("at25/miso1-bind", "Not bound: \"Not ready\".", "yes, by a second bind", "driver, in probe")
say("at25/miso1-read", "**ff without an error**, the same as an erased chip.", "yes, next read", "nobody")
say("at25/miso1-write", "ETIMEDOUT: the status looks busy for ever.", "yes, next write", "driver")
say("at25/data", "The wrong byte is passed on.", "yes, next read", "nobody")
say("mcp320x/data", "A wrong value, no error.", "yes, next read", "nobody")
say("mcp320x/slip", "A wrong value, no error.", "yes, next read", "nobody")
say("mcp320x/miso0", "0, no error.", "yes, next read", "nobody")
say("mcp320x/miso1", "**1023, no error**: the null bit, which is 1 here, is not looked at.", "yes, next read", "nobody")
say("mcp320x/busy", "**The old value without an error**: the data-ready bit is not looked at.", "yes, next read", "nobody")
say("mcp320x/miso1-3550", "EIO: both overflow bits set.", "yes, next read", "driver")

# ---------------- USB
HOST = "host controller (our USB/IP server)"
CORE = "USB core"
for k in ("keyboard", "mouse", "generic"):
    say("usbhid-%s/good" % k, "Bound; every report arrives.", "-", "-")
k = "usbhid-keyboard/"
say(k + "stall-2", "The USB core asks again; bound, all keys arrive.", "yes, by itself", CORE)
say(k + "stall-ever", "12 requests of 64 bytes, a power cycle of the port, 12 of 8 bytes, then \"unable to enumerate USB device\".",
    "yes, by plugging in again", CORE)
say(k + "blength-dev", "Not noticed: the field is not checked; bound, all keys arrive.", "-", "nobody, without harm")
say(k + "blength-ep", "The endpoint is skipped with a log line; usbhid finds no input endpoint and does not bind.", "yes, by plugging in again", CORE)
say(k + "short-dev", "\"device descriptor read/all, error -90\", 4 tries, then \"unable to enumerate USB device\".", "yes, by plugging in again", CORE)
say(k + "maxpacket0", "One warning, then **bound, but no key ever arrives, and the device is reset again and again**: {resets} in about 60 s.",
    "not by itself; yes, by plugging in again", CORE + " (warning), then usbhid resets")
say(k + "report-cut", "Reads the descriptor 4 times, then \"unbalanced collection\"; no input device.", "yes, by plugging in again", "HID core")
say(k + "setcfg-1", "\"can't set config #1, error -32\"; **not tried again**, so one STALL is enough: no input device.",
    "not by itself; yes, by plugging in again", CORE)
say(k + "setcfg-ever", "\"can't set config #1, error -32\"; no input device.", "yes, by plugging in again", CORE)
say(k + "nak", "Each request is cancelled after 5 s; after 24 of them \"unable to enumerate USB device\".", "yes, by plugging in again", CORE)
say(k + "crc-1", "Nothing to see: the packet is asked for again; all keys arrive.", "yes, by itself", HOST)
say(k + "crc-ever", "EPROTO after 3 tries, the descriptor is asked for 4 times; usbhid does not bind.", "yes, by plugging in again",
    HOST + ", then usbhid")
say(k + "toggle", "The report is dropped without a trace: **a stays pressed until b is pressed**, and the kernel repeats it.", "with the next report", HOST)
say(k + "unplug", "The request fails, the device is removed cleanly.", "yes, by plugging in again", "vhci-hcd, then USB core")
say("usbhid-mouse/report-garbled", "\"unexpected long global item\"; no input device.", "yes, by plugging in again", "HID core")
say("usbhid-mouse/fast", "The buffer of the reading program overflows: it gets the last 36 of 100 movements after a SYN_DROPPED.", "yes, by itself", "evdev: the buffer of the reading program")
say("usbhid-generic/report-garbled", "\"unexpected long global item\"; no hidraw device.", "yes, by plugging in again", "HID core")
say("usbhid-generic/report-long", "The device is disconnected; the reading program gets EIO.", "yes, by plugging in again", "USB/IP (more data than asked for), not a real host controller")

# ---------------- OpenOCD
say("openocd-jtag/good", "Chain scan finds IDCODE 0x1C1E0001; scans of the user register are right.", "-", "-")
say("openocd-jtag/idcode", "\"UNEXPECTED: 0x1badc0d1\", then \"Trying to use configured scan chain anyway\": it goes on, exit code 0.",
    "yes, in a new session with a healthy device", "JTAG chain check")
say("openocd-jtag/tdo0", "\"scan chain interrogation failed: all zeroes\", then goes on; every scan reads 0, exit code 0.", "yes, in a new session",
    "JTAG chain check")
say("openocd-jtag/irlen", "\"IR capture error at bit 4, saw 0x21\", then goes on; **instructions arrive shifted, the IDCODE scan reads 0**, exit code 0.",
    "yes, in a new session with a healthy device", "JTAG chain check")
say("openocd-swd/good", "DPIDR 0x0C001001, four words read, right.", "-", "-")
say("openocd-swd/fault", "Connects again (reads DPIDR), clears the error, but does not repeat the read: \"Failed to read memory\".", "yes, next read",
    "ADIv5 code")
say("openocd-swd/parity", "\"Wrong parity detected\", connects again, but does not repeat the read: \"Failed to read memory\".", "yes, next read",
    "bit-bang adapter driver, then SWD reconnect")
say("openocd-swd/dpidr", "**Not noticed**: the wrong ID is printed and not compared with `-expected-id`; every read is right, exit code 0.", "-", "nobody")

# ---------------- a clock stretch beyond the adapter's timeout: docs/11_driver_bench.md, finding 1
for k in ("stretch-long", "stretch-25ms"):
    say("at24/" + k, "The driver repeats the read while the chip still holds SCL. The chip takes the address of the second read as data to write; "
        "the repeated START then cancels that write, so the memory is unchanged (with a part that stores only at a STOP, as the 24C02 does) and the value right. **A hold at another moment does overwrite the memory:** finding 1.",
        "yes, by itself", "bus code: ETIMEDOUT; the driver repeats")
say("rtc-ds1307/stretch-long", "ETIMEDOUT. **The next read overwrites seconds and minutes** (56 34 become d0 00, or 56 34 12 become a1 d0 00, depending on the moment SCL is let go) and ends with EINVAL.",
    "no, the time has to be set again", "bus code: ETIMEDOUT; then RTC core (EINVAL)")
say("pca953x/stretch-long", "ETIMEDOUT. The next read also goes to the chip as a write, here to a read-only register.", "yes, next try", "bus code: ETIMEDOUT; then nobody")
say("openocd-swd/wait", "**Repeats without end**: the bit-bang code of this version has neither a count nor a time limit for WAIT. Fixed upstream on 2024-03-16 (commit 31af18e9: 500 ms); the pinned OSS CAD Suite ships b6ee1372 of 2024-02-18 (finding 3). The bench ended it after 40 of them.",
    "not by itself; yes, in a new session once the target answers", "nobody")
