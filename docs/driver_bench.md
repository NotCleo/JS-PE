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
| Guest | 2 CPUs, 2 GB of memory, QEMU 8.2.2 in a container, KVM |
| Network | QEMU user mode only: the guest reaches the USB/IP server as 10.0.2.2, nothing on the host is changed |
| OpenOCD | 0.12.0 from Ubuntu 24.04, `remote_bitbang` adapter |

Run it again: `tools/driver_bench/run.sh all`, after the three setup commands in [its README](../tools/driver_bench/README.md).

## 2. Results

- Every row ran twice. Where the two runs differ, the row says so.
- "Nobody" in the last column means that no layer of the kernel noticed: the user gets a wrong value, or a wrong value is stored, without an error.
- "Time" is the time of the user's operation at the bench's bus speed, not at a real one.
- The wires, the kernel log and the second try of every run are in [runs.md](../tools/driver_bench/runs.md).

<!-- driver_bench:begin -->

<!-- driver_bench:end -->

## 3. What we learned

- **An acknowledged transfer is not a correct one.** With SDA stuck low every ACK looks good. lm75, at24 and pca953x then hand out zeros without an error. Only the clock chip is safe, because a date of all zeros is refused.
- **Reads that carry no check pass on what the wire says.** The same holds for at25 and mcp320x with MISO stuck: zeros or ff, no error. A program that needs to know must read twice, compare with a known register, or use a part with PEC.
- **The bit-banged I2C bus hides one lost address** by repeating it. A NACK later in the transfer reaches the driver, and only at24 repeats the transfer by itself.
- **A second controller on the bus is not noticed.** `i2c-algo-bit` does not compare what it sends with what is on the line. A collision in the address looks like a NACK and is repeated; a collision in the data stores a wrong byte with a success code.
- **No bus recovery on this path.** `i2c-gpio` offers the kernel no recovery, so a device that holds SDA keeps the bus. Everything works again once the line is free, without loading a driver again.
- **After a clock stretch beyond the adapter's timeout, a read can write to the device**: finding 1 below.
- **USB is the strictest of the buses.** Wire errors are repeated by the host controller, wrong descriptors are refused with a clear log line, and a second plug-in works.

## 4. Findings in kernel code

Seen with Ubuntu's kernel 7.0.0-48-generic. We have reported none of them; the first should be reported upstream.

1. **`i2c-algo-bit` starts again while the device still holds SCL.**
   - Steps: at24 on `i2c-gpio` with the default timeout of 100 ms; the EEPROM holds SCL low for longer during a read (row at24, clock stretch beyond the timeout).
   - The transfer ends with -ETIMEDOUT inside the bus code. Its STOP needs a high SCL, which is not there, and nothing checks that. at24 then repeats the read at once. The new START falls into the same low phase, so the device sees neither STOP nor START and takes the address bytes as data to write.
   - Result: the read gives wrong bytes without an error, and bytes of the EEPROM are overwritten by a read. In the clock chip the next read finds changed registers.
   - `sclhi()` returns the error, but `i2c_stop()` and `i2c_repstart()` do not use it, and `i2c_start()` does not look at the line.
2. **`I2C_TIMEOUT` of i2c-dev has no effect on `i2c-gpio`.** The call succeeds, but the bus code uses its own value, fixed when the device is bound.
3. **mcp320x does not look at the bits that say "this is an answer"**: the null bit of MCP3008 and the data-ready bit of MCP3550. A missing chip on a line with a pull-up reads as full scale.
4. **rtc-ds1307 accepts a digit above 9**: minutes 3F become 45.
5. **at25 reads without asking whether the chip is busy.** After a write that ended with ETIMEDOUT, a read gives ff without an error.

Findings 3 to 5 need a broken part or wire. Whether they are worth a check is for the maintainers to say.

## 5. What this does not show

- **Simulation only.** Cleo's programs run on the instruction-set simulator, for OpenOCD on the RTL. There is no pad, no cable, no RP2350.
- **The bus is slow.** I2C runs at about 50 bit/s, because each edge travels between the guest and the simulator. Timeouts in the kernel are not scaled, except where a row says so. Races that need full speed do not show.
- **SPI edges are held.** Our GPIO chip returns from an edge only when Cleo has answered. The drivers and `spi-gpio` are unmodified, but SPI timing says nothing about a real SCK.
- **USB/IP is not a USB host controller.** Our server makes the packets, repeats them after a wire error and reports the result. The kernel's real host controller drivers take no part.
- **The RP2350's part is a model** in Python, with the timing we gave it, not its firmware on a board.
- **Released MISO reads as 1**, as with a pull-up; without one it would float.
- One kernel version, one image, two runs per row.
