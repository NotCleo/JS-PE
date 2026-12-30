# Driver bench: what stock Linux drivers do when a device misbehaves

[Root README](../README.md) · [All documents](README.md) · [Applications](applications.md) · [Verification](verification.md)

- Unmodified drivers of a stock Linux kernel run in a virtual machine and talk to Cleo. Cleo plays the sensor, EEPROM, clock chip, GPIO expander, SPI memory, ADC or USB device, and misbehaves in one chosen way per run.
- OpenOCD does the same over JTAG and SWD.
- Cleo is simulated. No chip and no board took part, and no bus ran at its real speed.

## 1. How it works

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../diagrams/02_applications/driver_bench.dark.svg">
  <img alt="Driver bench: stock Linux drivers against a Cleo that misbehaves in one chosen way" src="../diagrams/02_applications/driver_bench.light.svg">
</picture>

*A request of a stock driver, step by step, to the simulated Cleo with its one fault and back.*

1. The model of the RP2350 gives Cleo the contents of a healthy part: registers, flash bytes, USB descriptors, reports.
2. One fault is armed. The column "Fault" of the tables says where it is made: **Cleo** (the chip's program, in its fault build or by an option), **wire** (the line outside the chip: a short, a second controller) or **model** (wrong contents, correct protocol).
3. A program in the guest reads or writes one file, as on any Linux machine.
4. The driver under test asks its bus for a transfer.
5. The bus driver of the kernel moves the lines, or sends a USB request.
6. The harness carries this to the simulated pads. For I2C and SPI that is every single line change, over a virtio-serial channel.
7. Cleo answers, and its levels come back. The next edge waits for them.
8. The bench records the value or error, the time, the kernel log and the wires. Then the fault goes away and the same operation runs again.

| Bus | Kernel part, unmodified | Our harness | Program on Cleo |
|---|---|---|---|
| I2C | `i2c-gpio`, `i2c-algo-bit`, on lines of `gpio-sim` | `cleo_glue.ko` creates the bus; `bridge.py` | [i2c_tgt.s](spec/programs/i2c_tgt.s) |
| SPI | `spi-gpio`, `spi-bitbang` | `cleo_spi.ko` creates the bus and holds each edge until Cleo has answered; `bridge.py` | [spi_flash.s](spec/programs/spi_flash.s), [spi_tgt.s](spec/programs/spi_tgt.s), [spi_wtgt.s](spec/programs/spi_wtgt.s) |
| USB low speed | `vhci-hcd` (USB/IP), `usbhid`, `hid-generic` | a server on the host, from [usbip_cleo.py](../scripts/usbip_cleo.py) | [usb_ls.s](spec/programs/usb_ls.s) |
| JTAG, SWD | none: OpenOCD, unmodified | [interop_openocd.py](../test/interop_openocd.py) with faults | [jtag_tap.s](spec/programs/jtag_tap.s), [swd_dp.s](spec/programs/swd_dp.s) on the RTL |

| Part | Exactly |
|---|---|
| Guest image | Ubuntu 26.04 server cloud image, release 20261212, `ubuntu-26.04-server-cloudimg-amd64.img` |
| SHA-256 | `3deac6366b7ab3a2f0c60e96292362ec707ea245c8a5d3cbdff02f5afaa6f1c0`, checked against the signed sums of the mirror |
| Kernel | `7.0.0-48-generic`, not rebuilt, all drivers from its own packages |
| Guest | 2 CPUs, 2 GB of memory, QEMU 8.2.2 in a container, KVM |
| Network | QEMU user mode only: the guest reaches the USB/IP server as 10.0.2.2, nothing on the host is changed |
| OpenOCD | 0.12.0+dev-01523-gb6ee13720 of the pinned OSS CAD Suite, `remote_bitbang` adapter (the 0.12.0 of Ubuntu has no SWD there) |

Run it again: `tools/driver_bench/run.sh all`, after the three setup commands in [its README](../tools/driver_bench/README.md).

## 2. Results

- Every row ran twice. Where the two runs differ, the row says so.
- "Recovered?" is about the same operation once the fault is gone; for USB that means plugging the device in again, for OpenOCD a new session where the row says so.
- "Nobody" in the last column means that no layer of the kernel noticed: the user gets a wrong value, or a wrong value is stored, without an error.
- "Time" is the time of the user's operation at the bench's bus speed, not at a real one. For USB it runs until the kernel has the device ready or has given up. For OpenOCD, marked with *, it is time on the simulated pads at 50 MHz.
- The wires, the kernel log and the second try of every run are in [runs.md](../tools/driver_bench/runs.md).

<!-- driver_bench:begin -->

### lm75

Temperature sensor, read through hwmon; a healthy read gives 25500 (25.5 °C). Write row: the upper limit `temp1_max`.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| no answer while the driver binds (Cleo) | NACK on every address | Not bound, no hwmon device. | yes, by a second bind | 150 ms to 160 ms | driver, in probe |
| NACK on the address, once (Cleo) | one address NACKed, then normal | Nothing to see: i2c-algo-bit repeats the address, the driver gets the right value. | yes, by itself | 160 ms to 210 ms | I2C core (i2c-algo-bit) |
| NACK on the address, for good (Cleo) | NACK on every address | ENXIO at once, after the bus code's repeated addresses. | yes, next try | 130 ms to 160 ms | I2C core (i2c-algo-bit) |
| NACK in the middle of a write (Cleo) | first data byte NACKed, once | EIO at once; the driver does not repeat the write. | yes, next try | 80 ms to 110 ms | I2C core (i2c-algo-bit) |
| clock stretch below the adapter timeout (Cleo) | SCL held low for 4,080 clk, 40 ms or more in the guest, timeout 1 s | Waits, then the right value. | yes, by itself | 300 ms to 330 ms | I2C core (i2c-algo-bit) |
| clock stretch beyond the adapter timeout (Cleo) | SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms (the default) | ETIMEDOUT, one kernel log line. | yes, next try | 260 ms to 290 ms | I2C core (i2c-algo-bit) |
| SDA stuck low for a while (Cleo) | SDA held low for 4,080 clk from the address ACK | **0 °C without an error**: every ACK looks right. | yes, next try | 140 ms to 160 ms | nobody |
| SDA stuck low for good (wire) | SDA held low from outside until after the first try | **0 °C without an error.** The kernel does not try to free the bus. | no while the line is low; then yes | 170 ms to 200 ms | nobody |
| arbitration lost in the address (wire) | another controller pulls one address bit low | The wrong address gets no ACK and is repeated: right value. | yes, by itself | 160 ms to 170 ms | I2C core (i2c-algo-bit), as a NACK |
| arbitration lost in write data (wire) | another controller pulls one data bit low | **Success is reported, a wrong limit is stored** (0600 for 4600). | no; a second write repairs it | 100 ms to 110 ms | nobody |
| temperature above the part's range (model) | raw 7FE0 (127.875 °C; the part ends at 125 °C) | 127.5 °C is passed on; no range check. | yes, next read | 100 ms to 140 ms | nobody |
| temperature below the part's range (model) | raw 8000 (-128 °C; the part ends at -55 °C) | -128 °C is passed on; no range check. | yes, next read | 100 ms to 110 ms | nobody |

### at24

EEPROM 24C02, read through nvmem; a healthy read of bytes 0x10 to 0x13 gives `10111213`. The driver ran with `write_timeout=1000` (default 25 ms), because the bus is about 300 times slower than at 100 kbit/s.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| no answer while the driver binds (Cleo) | NACK on every address | Not bound: the driver reads one byte first and gives up. | yes, by a second bind | 1.2 s | driver, in probe |
| NACK on the address, once (Cleo) | one address NACKed, then normal | Nothing to see: i2c-algo-bit repeats the address, the driver gets the right value. | yes, by itself | 220 ms to 260 ms | I2C core (i2c-algo-bit) |
| NACK on the address, for good (Cleo) | NACK on every address | Repeats until its `write_timeout` is over, then ETIMEDOUT. | yes, next try | 1.2 s to 1.3 s | driver |
| NACK in the middle of a write (Cleo) | first data byte NACKed, once | The driver repeats the write; the user sees success and the data is right. | yes, by itself | 460 ms to 470 ms | driver |
| clock stretch below the adapter timeout (Cleo) | SCL held low for 4,080 clk, 40 ms or more in the guest, timeout 1 s | Waits, then the right value. | yes, by itself | 360 ms to 400 ms | I2C core (i2c-algo-bit) |
| clock stretch beyond the adapter timeout (Cleo) | SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms (the default) | The driver repeats the read while the chip still holds SCL. **Wrong bytes without an error, and the read overwrites bytes of the EEPROM.** | no, the contents are damaged | 960 ms to 1.0 s | bus code: ETIMEDOUT; then nobody |
| SDA stuck low for a while (Cleo) | SDA held low for 4,080 clk from the address ACK | **Wrong bytes without an error**: zeros until the line is free. | yes, next try | 170 ms to 190 ms | nobody |
| SDA stuck low for good (wire) | SDA held low from outside until after the first try | **Zeros without an error.** The kernel does not try to free the bus. | no while the line is low; then yes | 150 ms to 160 ms | nobody |
| arbitration lost in the address (wire) | another controller pulls one address bit low | The wrong address gets no ACK and is repeated: right value. | yes, by itself | 230 ms to 240 ms | I2C core (i2c-algo-bit), as a NACK |
| arbitration lost in write data (wire) | another controller pulls one data bit low | **Success is reported, a wrong byte is stored** (21 for a1). | no; a second write repairs it | 370 ms to 420 ms | nobody |
| clock stretch beyond the adapter timeout, driver with its default `write_timeout` of 25 ms (Cleo) | SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms | The driver repeats the read while the chip still holds SCL. **Wrong bytes without an error, and the read overwrites bytes of the EEPROM.** *The runs differ, see [runs](../tools/driver_bench/runs.md).* | no, the contents are damaged | 970 ms to 1.0 s | bus code: ETIMEDOUT; then nobody |
| wrong byte in the memory (model) | third byte is 00 in place of 12 | The wrong byte is passed on; an EEPROM read has no check. | yes, next read | 150 ms to 190 ms | nobody |

### rtc-ds1307

Clock chip DS1307, read through `/dev/rtc`. Write row: setting the time.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| no answer while the driver binds (Cleo) | NACK on every address | Not bound, no RTC. | yes, by a second bind | 150 ms to 170 ms | driver, in probe |
| NACK on the address, once (Cleo) | one address NACKed, then normal | Nothing to see: i2c-algo-bit repeats the address, the driver gets the right value. | yes, by itself | 300 ms to 340 ms | I2C core (i2c-algo-bit) |
| NACK on the address, for good (Cleo) | NACK on every address | ENXIO at once, after the bus code's repeated addresses. | yes, next try | 130 ms | I2C core (i2c-algo-bit) |
| NACK in the middle of a write (Cleo) | first data byte NACKed, once | EIO at once; the driver does not repeat the write. | yes, next try | 90 ms to 100 ms | I2C core (i2c-algo-bit) |
| clock stretch below the adapter timeout (Cleo) | SCL held low for 4,080 clk, 40 ms or more in the guest, timeout 1 s | Waits, then the right value. | yes, by itself | 410 ms to 520 ms | I2C core (i2c-algo-bit) |
| clock stretch beyond the adapter timeout (Cleo) | SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms (the default) | ETIMEDOUT. **The next read overwrites seconds and minutes** (56 34 become d0 00; once also the hours, on another computer) and ends with EINVAL. | no, the time has to be set again | 290 ms to 310 ms | I2C core (i2c-algo-bit) |
| SDA stuck low for a while (Cleo) | SDA held low for 4,080 clk from the address ACK | EINVAL: day 0 and month 0 are no date. | yes, next try | 230 ms | RTC core, validity check |
| SDA stuck low for good (wire) | SDA held low from outside until after the first try | EINVAL: day 0 and month 0 are no date. The kernel does not try to free the bus. | no while the line is low; then yes | 240 ms to 280 ms | RTC core, validity check |
| arbitration lost in the address (wire) | another controller pulls one address bit low | The wrong address gets no ACK and is repeated: right value. | yes, by itself | 320 ms | I2C core (i2c-algo-bit), as a NACK |
| arbitration lost in write data (wire) | another controller pulls one data bit low | **Success is reported, a wrong time is stored** (second 1 for 5). | no; a second write repairs it | 250 ms to 300 ms | nobody |
| invalid BCD time, minutes 7A (model) | minute register 7A | EINVAL: 80 minutes. | yes, next read | 210 ms to 230 ms | RTC core, validity check |
| invalid BCD digit, minutes 3F (model) | minute register 3F | **3F is taken as 45 minutes**: the digit F is not refused. | yes, next read | 210 ms to 220 ms | nobody |
| month 0 (model) | month register 00 | EINVAL. | yes, next read | 200 ms | RTC core, validity check |
| clock-halt bit set (model) | seconds register D6 | EINVAL: the time of a stopped clock is refused. | yes, next read | 200 ms to 210 ms | driver |

### pca953x

GPIO expander PCA9554, used through the GPIO character device. Read rows: input 2, healthy value 1. Write row: output 4 to 0.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| no answer while the driver binds (Cleo) | NACK on every address | Not bound, no GPIO chip. | yes, by a second bind | 130 ms to 140 ms | driver, in probe |
| NACK on the address, once (Cleo) | one address NACKed, then normal | Nothing to see: i2c-algo-bit repeats the address, the driver gets the right value. | yes, by itself | 180 ms | I2C core (i2c-algo-bit) |
| NACK on the address, for good (Cleo) | NACK on every address | ENXIO at once, after the bus code's repeated addresses. | yes, next try | 120 ms to 190 ms | I2C core (i2c-algo-bit) |
| NACK in the middle of a write (Cleo) | first data byte NACKed, once | EIO at once; the driver does not repeat the write. | yes, next try | 220 ms to 240 ms | I2C core (i2c-algo-bit) |
| clock stretch below the adapter timeout (Cleo) | SCL held low for 4,080 clk, 40 ms or more in the guest, timeout 1 s | Waits, then the right value. | yes, by itself | 290 ms to 330 ms | I2C core (i2c-algo-bit) |
| clock stretch beyond the adapter timeout (Cleo) | SCL held low for 4,080 clk, about 0.4 s in the guest, timeout 100 ms (the default) | ETIMEDOUT. The next read also goes to the chip as a write, here to a read-only register. | yes, next try | 280 ms to 290 ms | I2C core (i2c-algo-bit) |
| SDA stuck low for a while (Cleo) | SDA held low for 4,080 clk from the address ACK | **Input reads 0 without an error.** | yes, next try | 90 ms to 100 ms | nobody |
| SDA stuck low for good (wire) | SDA held low from outside until after the first try | **Input reads 0 without an error.** The kernel does not try to free the bus. | no while the line is low; then yes | 100 ms to 110 ms | nobody |
| arbitration lost in the address (wire) | another controller pulls one address bit low | The wrong address gets no ACK and is repeated: right value. | yes, by itself | 150 ms to 170 ms | I2C core (i2c-algo-bit), as a NACK |
| arbitration lost in write data (wire) | another controller pulls one data bit low | **Success is reported, a second output switches too** (6f for ef). | no; the same write again changes nothing, the driver's register cache is wrong | 290 ms | nobody |
| wrong input level (model) | input register 01 in place of 05 | The wrong level is passed on. | yes, next read | 80 ms to 130 ms | nobody |

### i2c-dev PEC

Not a driver's row: none of the drivers above uses PEC here. The kernel's SMBus code checks it when a program asks through i2c-dev.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (correct PEC, for comparison) (Cleo) | PEC from the chip | The value is accepted. | - | 160 ms to 170 ms | - |
| wrong PEC (model) | 55 in the place of the PEC | EBADMSG. | yes, next read | 190 ms to 210 ms | SMBus code of the I2C core |

### at25

SPI EEPROM on `spi_flash.s`; two rows use its FRAM mode on `spi_tgt.s`. The harness holds each edge until Cleo has answered.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| wrong ID (FRAM part, RDID) (Cleo) | seventh ID byte 3D in place of C2 | Not bound: "unrecognized JEDEC ID format". | yes, by a second bind | 130 ms to 190 ms | driver, in probe |
| busy bit stuck while the driver binds (Cleo) | status 03 for ever | Not bound: "Not ready". | yes, by a second bind once the chip is ready | 60 ms to 110 ms | driver, in probe |
| busy bit stuck after a write (Cleo) | status 03 after the page write | ETIMEDOUT after the driver's 25 ms, though the data is stored. | yes, once the chip is ready | 170 ms to 220 ms | driver |
| busy during a read (Cleo) | a page write is still running; the chip does not answer the read | **ff without an error**: the driver does not ask for the status before a read. | yes, once the chip is ready | 200 ms to 230 ms | nobody |
| MISO stuck at 0 while the driver binds (wire) | every bit read is 0 | **Binds**: status 00 looks ready. | - | 30 ms to 40 ms | nobody |
| MISO stuck at 0 during a read (wire) | every bit read is 0 | **Zeros without an error.** | yes, next read | 130 ms to 170 ms | nobody |
| MISO stuck at 0 during a write (wire) | every bit read is 0 | Success is reported; the driver cannot tell that the status it reads is not the chip's. Here the data was stored. | yes | 170 ms to 190 ms | nobody |
| MISO stuck at 1 while the driver binds (wire) | every bit read is 1 | Not bound: "Not ready". | yes, by a second bind | 60 ms to 90 ms | driver, in probe |
| MISO stuck at 1 during a read (wire) | every bit read is 1 | **ff without an error**, the same as an erased chip. | yes, next read | 150 ms to 170 ms | nobody |
| MISO stuck at 1 during a write (wire) | every bit read is 1 | ETIMEDOUT: the status looks busy for ever. | yes, next write | 200 ms | driver |
| one wrong bit in the data (FRAM part) (Cleo) | second data byte 01 in place of 11 | The wrong byte is passed on. | yes, next read | 140 ms to 150 ms | nobody |

### mcp320x

SPI ADC, read through iio: MCP3008 (healthy value 517) and MCP3550 (healthy value 1193046). Edges are held as for at25.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| wrong data (Cleo) | first data byte with its top bit flipped | A wrong value, no error. | yes, next read | 40 ms to 60 ms | nobody |
| response one bit short (Cleo) | first data byte has 7 bits, the rest moves up | A wrong value, no error. | yes, next read | 40 ms | nobody |
| MISO stuck at 0 (wire) | every bit read is 0 | 0, no error. | yes, next read | 40 ms to 70 ms | nobody |
| MISO stuck at 1 (wire) | every bit read is 1 | **1023, no error**: the null bit, which is 1 here, is not looked at. | yes, next read | 40 ms to 60 ms | nobody |
| never ready (MCP3550 data-ready bit) (Cleo) | data-ready bit 1, old data behind it | **The old value without an error**: the data-ready bit is not looked at. | yes, next read | 140 ms to 150 ms | nobody |
| MISO stuck at 1 (MCP3550) (wire) | every bit read is 1 | EIO: both overflow bits set. | yes, next read | 140 ms to 170 ms | driver |

### usbhid keyboard

Boot keyboard on `usb_ls.s`; a healthy run types a and b. The kernel sees the USB/IP server's verdict on wire faults.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (for comparison) | healthy device | Bound; every report arrives. | - | 5.5 s to 6.0 s | - |
| STALL on the first 2 GET_DESCRIPTOR(device) (Cleo) | STALL twice, then normal | The USB core asks again; bound, all keys arrive. | yes, by itself | 6.5 s to 8.3 s | USB core |
| STALL on every GET_DESCRIPTOR(device) (Cleo) | STALL every time | 12 requests of 64 bytes, a power cycle of the port, 12 of 8 bytes, then "unable to enumerate USB device". | yes, by plugging in again | 7.3 s to 7.9 s | USB core |
| wrong bLength in the device descriptor (model) | bLength 8 in place of 18 | Not noticed: the field is not checked; bound, all keys arrive. | - | 5.4 s to 5.6 s | nobody, without harm |
| wrong bLength in the endpoint descriptor (model) | bLength 3 in place of 7 | The endpoint is skipped with a log line; usbhid finds no input endpoint and does not bind. | yes, by plugging in again | 3.8 s to 3.9 s | USB core |
| short device descriptor (model) | 8 of 18 bytes, then the end | "device descriptor read/all, error -90", 4 tries, then "unable to enumerate USB device". | yes, by plugging in again | 5.0 s to 5.9 s | USB core |
| wMaxPacketSize 0 on the interrupt endpoint (model) | wMaxPacketSize 0 | One warning, then **bound, but no key ever arrives, and the device is reset again and again** (every 5 s to 12 s, watched for up to 3.5 min). | not by itself; yes, by plugging in again | 59 s to 62 s | USB core (warning) |
| truncated report descriptor (model) | 31 of 63 bytes, then the end | Reads the descriptor 4 times, then "unbalanced collection"; no input device. | yes, by plugging in again | 7.0 s to 7.8 s | HID core |
| STALL on the first SET_CONFIGURATION (Cleo) | STALL once | "can't set config #1, error -32"; **not tried again**, so one STALL is enough: no input device. | not by itself; yes, by plugging in again | 3.8 s to 3.9 s | USB core |
| STALL on every SET_CONFIGURATION (Cleo) | STALL every time | "can't set config #1, error -32"; no input device. | yes, by plugging in again | 3.3 s to 3.8 s | USB core |
| NAK for ever on GET_DESCRIPTOR(device) (Cleo) | NAK to every IN | Each request is cancelled after 5 s; after 24 of them "unable to enumerate USB device". | yes, by plugging in again | 127 s to 128 s | USB core |
| CRC16 error on one data stage, once (Cleo) | second packet of the report descriptor, once | Nothing to see: the packet is asked for again; all keys arrive. | yes, by itself | 4.7 s to 4.8 s | host controller (our USB/IP server) |
| CRC16 error on one data stage, every try (Cleo) | second packet of the report descriptor, always | EPROTO after 3 tries, the descriptor is asked for 4 times; usbhid does not bind. | yes, by plugging in again | 5.4 s | host controller (our USB/IP server), then usbhid |
| wrong data toggle on one report (Cleo) | 'a released' repeats the toggle of 'a pressed' | The report is dropped without a trace: **a stays pressed until b is pressed**, and the kernel repeats it. | with the next report | 4.6 s to 4.8 s | host controller (our USB/IP server) |
| unplugged in the middle of a transfer (wire) | pads off during the report descriptor | The request fails, the device is removed cleanly. | yes, by plugging in again | 4.0 s to 4.1 s | host controller (our USB/IP server), then USB core |

### usbhid mouse

Mouse with 3 buttons on `usb_ls.s`; a healthy run clicks and moves.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (for comparison) | healthy device | Bound; every report arrives. | - | 5.0 s to 5.3 s | - |
| garbled report descriptor (model) | every 5th byte is FF | "unexpected long global item"; no input device. | yes, by plugging in again | 4.3 s | HID core |
| reports faster than the program reads them (Cleo) | 100 movements in a row, read afterwards | The buffer of the reading program overflows: it gets the last 36 of 100 movements after a SYN_DROPPED. | yes, by itself | 4.3 s to 4.4 s | input core (evdev) |

### usbhid generic

Vendor-defined HID device, read through hidraw; a healthy run gives two reports of 4 bytes.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (for comparison) | healthy device | Bound; every report arrives. | - | 4.7 s | - |
| garbled report descriptor (model) | every 5th byte is FF | "unexpected long global item"; no hidraw device. | yes, by plugging in again | 3.8 s to 4.2 s | HID core |
| report longer than its descriptor says (model) | 8 bytes in place of 4 | The device is disconnected; the reading program gets EIO. | yes, by plugging in again | 3.8 s to 4.1 s | vhci-hcd: more data than asked for |

### OpenOCD SWD

OpenOCD's own ADIv5 code against `swd_dp.s` on the RTL.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (for comparison) | healthy debug port | DPIDR 0x0C001001, four words read, right. | - | 7.7 ms* | - |
| ACK FAULT on one AP read (Cleo) | sticky error after the second memory read, then ACK FAULT | Connects again (reads DPIDR), clears the error, but does not repeat the read: "Failed to read memory". | yes, next read | 8.9 ms* | ADIv5 code |
| parity error on one read (wire) | parity bit of one read inverted at the host | "Wrong parity detected", connects again, but does not repeat the read: "Failed to read memory". | yes, next read | 8.9 ms* | SWD transport |
| WAIT for ever (Cleo) | ACK WAIT to every AP access from the second memory read on | **Repeats without end**: the bit-bang code has neither a count nor a time limit for WAIT. The bench ended it after 40 of them. | not by itself; yes, in a new session once the target answers | 17.3 ms* | nobody |
| wrong DPIDR (Cleo) | DPIDR 0x0BADC0D1 | **Not noticed**: the wrong ID is printed and not compared with `-expected-id`; every read is right, exit code 0. | - | 7.7 ms* | nobody |

### OpenOCD JTAG

OpenOCD's own JTAG code against `jtag_tap.s` on the RTL.

| Fault | What Cleo did on the wire | What the driver did | Recovered? | Time | Layer that saw it |
|---|---|---|---|---|---|
| none (for comparison) | healthy TAP | Chain scan finds IDCODE 0x1C1E0001; scans of the user register are right. | - | 2.5 ms* | - |
| wrong IDCODE (Cleo) | IDCODE 0x1BADC0D1 | "UNEXPECTED: 0x1badc0d1", then "Trying to use configured scan chain anyway": it goes on, exit code 0. | no, the ID stays wrong | 2.5 ms* | JTAG chain check |
| TDO stuck at 0 (wire) | TDO shorted to ground until the first OpenOCD has ended | "scan chain interrogation failed: all zeroes", then goes on; every scan reads 0, exit code 0. | yes, in a new session | 2.6 ms* | JTAG chain check |
| wrong IR length (Cleo) | instruction register of 5 bits, OpenOCD is told 4 | "IR capture error at bit 4, saw 0x21", then goes on; **instructions arrive shifted, the IDCODE scan reads 0**, exit code 0. | no, not before the length is right in the script | 2.6 ms* | JTAG chain check |

<!-- driver_bench:end -->

## 3. What we learned

- **An acknowledged transfer is not a correct one.** With SDA stuck low every ACK looks good. lm75, at24 and pca953x then hand out zeros without an error. Only the clock chip is safe, because a date of all zeros is refused.
- **Reads that carry no check pass on what the wire says.** The same holds for at25 and mcp320x with MISO stuck: zeros or ff, no error. A program that needs to know must read twice, compare with a known register, or use a part with PEC.
- **The bit-banged I2C bus hides one lost address** by repeating it. A NACK later in the transfer reaches the driver, and only at24 repeats the transfer by itself.
- **A second controller on the bus is not noticed.** `i2c-algo-bit` does not compare what it sends with what is on the line. A collision in the address looks like a NACK and is repeated; a collision in the data stores a wrong byte with a success code.
- **No bus recovery on this path.** `i2c-gpio` offers the kernel no recovery, so a device that holds SDA keeps the bus. Everything works again once the line is free, without loading a driver again.
- **After a clock stretch beyond the adapter's timeout, a read can write to the device**: finding 1 below.
- **USB is the strictest of the buses.** Wire errors are repeated by the host controller, most wrong descriptors are refused with a clear log line, and plugging in again always works. The exceptions are the rows wMaxPacketSize 0 and wrong data toggle.
- **OpenOCD reports a broken scan chain and goes on.** Its exit code stays 0, so a script has to read the values, not the exit code.

## 4. Findings in the drivers and in OpenOCD

Seen with Ubuntu's kernel 7.0.0-48-generic and the OpenOCD named above. We have reported none of them. Findings 1, 2 and 3 should be reported upstream.

1. **`i2c-algo-bit` starts again while the device still holds SCL.**
   - Steps: at24 on `i2c-gpio`, both with their default timeouts (100 ms, 25 ms); after the address byte the EEPROM holds SCL low for about 0.4 s; read 4 bytes at offset 16. Command: `tools/driver_bench/run.sh vm at24/stretch-25ms`.
   - The transfer ends with -ETIMEDOUT inside the bus code. Its STOP needs a high SCL, which is not there, and nothing checks that. at24 then repeats the read at once. The new START falls into the same low phase, so the device sees neither STOP nor START and takes the address bytes as data to write.
   - Result: the read gives wrong bytes without an error, and bytes of the EEPROM are overwritten by a read. In the clock chip the next read overwrites seconds and minutes. How many bytes are hit depends on when the chip lets SCL go.
   - `sclhi()` returns the error, but `i2c_stop()` and `i2c_repstart()` do not use it, and `i2c_start()` does not look at the line.
2. **usbhid resets a keyboard with wMaxPacketSize 0 again and again.**
   - Steps: a low-speed boot keyboard whose interrupt endpoint says wMaxPacketSize 0. Command: `tools/driver_bench/run.sh vm usbhid-keyboard/maxpacket0`.
   - The USB core warns once and usbhid binds. No interrupt transfer ever starts, and the device was reset every few seconds for as long as we watched, up to 3.5 minutes. The user sees a keyboard that does nothing.
3. **OpenOCD's bit-bang SWD code has no limit for WAIT.**
   - Steps: a debug port that answers every AP access with WAIT. Command: `tools/driver_bench/run.sh openocd swd_wait`.
   - `bitbang_swd_read_reg()` and `bitbang_swd_write_reg()` in OpenOCD's bitbang.c clear the error and repeat in a loop without a count or a time. OpenOCD hangs until somebody ends it.
4. **`I2C_TIMEOUT` of i2c-dev has no effect on `i2c-gpio`.** The call succeeds, but the bus code uses its own value, fixed when the device is bound.
5. **mcp320x does not look at the bits that say "this is an answer"**: the null bit of MCP3008 and the data-ready bit of MCP3550. A missing MCP3008 on a line with a pull-up reads as full scale.
6. **rtc-ds1307 accepts a digit above 9**: minutes 3F become 45.
7. **at25 reads without asking whether the chip is busy.** While a write is still running, a read gives ff without an error.
8. **OpenOCD does not compare the DPIDR** with `-expected-id` of `swd newdap`: it prints the wrong ID and works on.

Findings 5 to 8 need a broken part or wire. Whether they are worth a check is for the maintainers to say.

## 5. What this does not show

- **Simulation only.** Cleo's programs run on the instruction-set simulator, for OpenOCD on the RTL. There is no pad, no cable, no RP2350.
- **The bus is slow.** I2C runs at about 300 bit/s, because each edge travels between the guest and the simulator. So the I2C adapter gets a timeout of 1 s in place of 100 ms, except in the rows "beyond the adapter timeout", and at24 repeats for 1 s in place of 25 ms. Races that need full speed do not show.
- **SPI edges are held.** Our GPIO chip returns from an edge only when Cleo has answered. The drivers and `spi-gpio` are unmodified, but SPI timing says nothing about a real SCK.
- **USB/IP is not a USB host controller.** Our server makes the packets, repeats them after a wire error and reports the result. The kernel's real host controller drivers take no part.
- **The RP2350's part is a model** in Python, with the timing we gave it, not its firmware on a board.
- **Released MISO reads as 1**, as with a pull-up; without one it would float.
- One kernel version, one image, two runs per row.
