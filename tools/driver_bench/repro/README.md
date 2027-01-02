# The findings again, without Cleo

[Findings](../../../docs/11_driver_bench.md#4-findings-in-the-drivers-and-in-openocd) · [Bench](../README.md)

- Small programs that show findings 1 to 4 of the driver bench with as little around them as possible: no Cleo, no bridge, no RTL, no slowed bus.
- The drivers, the kernel (7.0.0-48-generic) and OpenOCD are the unmodified ones of the bench.
- `tools/driver_bench/run.sh repro` runs them all in about 2 minutes, after the three setup commands of the bench. `repro i2c`, `repro usb` and `repro openocd` run one.

| File | What it is |
|---|---|
| [hold_part.c](hold_part.c) | two GPIO lines with a model of a 24C02 or DS1307 on them, inside the kernel; it holds SCL once for a chosen time and logs every change of the lines |
| [i2c_hold.py](i2c_hold.py), [i2c_timeout.py](i2c_timeout.py) | reads and writes through the stock at24 and rtc-ds1307 (finding 1); I2C_TIMEOUT (finding 4) |
| [show.py](show.py) | prints the window around the hold as a waveform and an edge log |
| [usb_zero.py](usb_zero.py) | a boot keyboard of fixed descriptors behind QEMU's xHCI and UHCI controllers (finding 2) |
| [swd_wait.py](swd_wait.py) | a debug port that answers WAIT, behind OpenOCD's `remote_bitbang` (finding 3) |
| [openocd_fix.sh](openocd_fix.sh) | builds OpenOCD before and after its own fix and runs `swd_wait.py` on both; needs the network |

## Finding 1: a hold of SCL

- Stock `i2c-gpio` with its defaults: SCL period 11.7 us (85 kHz), timeout 100 ms. at24 with its default `write_timeout` of 25 ms.
- The model of the 24C02 stores a write at the STOP and drops it at a START, as the data sheet of the 24LC02B says. The model of the DS1307 stores each byte at its acknowledge, as its data sheet says.
- Healthy values: `10 11 12 13` for the EEPROM, `2026-12-30 12:34:56` for the clock.

**24c02, read, after the address byte**

| Hold (ms) | Run 1 | Run 2 |
|---|---|---|
| 0 | 10 11 12 13 | the same |
| 50 | 10 11 12 13 | the same |
| 150 | 10 11 12 13 | the same |
| 250 | a0 a1 a2 a3 | the same |
| 350 | 10 11 12 13 | the same |
| 450 | a0 a1 a2 a3 | the same |

**24c02, read, before the repeated START**

| Hold (ms) | Run 1 | Run 2 |
|---|---|---|
| 0 | 10 11 12 13 | the same |
| 50 | 10 11 12 13 | the same |
| 150 | ff ff ff ff; changed: 10:10>a1, 11:11>ff, 12:12>ff, 13:13>ff, 14:14>ff | the same |
| 250 | 10 11 12 13 | the same |
| 350 | ff ff ff ff; changed: 10:10>a1, 11:11>ff, 12:12>ff, 13:13>ff, 14:14>ff | the same |
| 450 | 10 11 12 13 | the same |

**24c02, write, after the address byte**

| Hold (ms) | Run 1 | Run 2 |
|---|---|---|
| 0 | a1 b2 c3 d4 stored | the same |
| 50 | a1 b2 c3 d4 stored | the same |
| 150 | a1 b2 c3 d4 stored | the same |
| 250 | success, but 11: 11 -> b2; 12: 12 -> c3; 13: 13 -> d4; a0: a0 -> 10 | the same |
| 350 | a1 b2 c3 d4 stored | the same |
| 450 | a1 b2 c3 d4 stored | success, but 11: 11 -> b2; 12: 12 -> c3; 13: 13 -> d4; a0: a0 -> 10 |

**ds1307, read, after the address byte**

| Hold (ms) | Run 1 | Run 2 |
|---|---|---|
| 0 | 2026-12-30 12:34:56 | the same |
| 50 | 2026-12-30 12:34:56 | the same |
| 150 | Connection timed out | the same |
| 250 | Connection timed out | the same |
| 350 | Connection timed out | the same |
| 450 | Connection timed out | the same |

**ds1307, read, before the repeated START**

| Hold (ms) | Run 1 | Run 2 |
|---|---|---|
| 0 | 2026-12-30 12:34:56 | the same |
| 50 | 2026-12-30 12:34:56 | the same |
| 150 | Invalid argument; changed: 00:56>d1, 01:34>ff, 02:12>ff, 03:04>ff, 04:30>ff, 05:12>ff, 06:26>ff, 07:00>ff | the same |
| 250 | 2026-12-30 12:34:56 | the same |
| 350 | Invalid argument; changed: 00:56>d1, 01:34>ff, 02:12>ff, 03:04>ff, 04:30>ff, 05:12>ff, 06:26>ff, 07:00>ff | the same |
| 450 | 2026-12-30 12:34:56 | the same |

The 450 ms write differs between the runs because SCL is let go right where the driver changes from one wait to the next.

### The window, 150 ms before the repeated START

```text
event 1   2   3   4   5   6   7   8   9   10  11  12  13  14  15  16  
SCL   ____/---\___________________________/---\_______/---\_______/---
SDA   ____________/-------\_______/---------------\___________/-------
   1      0.289 ms  SCL 0 SDA 0  driver: SDA 1
   2      0.292 ms  SCL 1 SDA 0  driver: SCL 1
   3      0.298 ms  SCL 0 SDA 0  driver: SCL 0
   4      0.300 ms  SCL 0 SDA 1  part holds SCL
   5      0.306 ms  SCL 0 SDA 1  driver: SCL 1
   6    101.042 ms  SCL 0 SDA 0  driver: SDA 0
   7    101.049 ms  SCL 0 SDA 0  driver: SCL 0
   8    101.052 ms  SCL 0 SDA 1  driver: SDA 1
   9    101.056 ms  SCL 0 SDA 1  driver: SCL 1
  10    150.321 ms  SCL 1 SDA 1  part lets SCL go
  11    150.332 ms  SCL 0 SDA 1  driver: SCL 0
  12    150.335 ms  SCL 0 SDA 0  driver: SDA 0
  13    150.339 ms  SCL 1 SDA 0  driver: SCL 1
  14    150.345 ms  SCL 0 SDA 0  driver: SCL 0
  15    150.348 ms  SCL 0 SDA 1  driver: SDA 1
  16    150.351 ms  SCL 1 SDA 1  driver: SCL 1
```

- Events 6 and 7 are the repeated START of the driver. SCL is low, so the part sees none.
- From event 10 on the part takes `A1 FF FF FF FF` as data. The driver then makes a proper STOP, and the EEPROM stores them.

## Finding 1 in the bench: are the bridge and the gpio-sim edges right?

`EDGES=1 tools/driver_bench/run.sh vm at24/stretch-25ms at24/stretch-long rtc-ds1307/stretch-long lm75/stretch-long` compares two records of each run ([edges.py](../edges.py)): the kernel's trace events of the two gpio-sim lines, and what the simulated chip saw on its pins.

| Row | Run | Edges made by i2c-gpio | Edges that reached the chip | Levels read by the driver | Read wrong | Lost trace events |
|---|---|---|---|---|---|---|
| at24/stretch-25ms | 1 | 1443 | 1443 | 219 | 0 | 0 |
| at24/stretch-long | 1 | 1468 | 1468 | 229 | 0 | 0 |
| lm75/stretch-long | 1 | 1653 | 1653 | 85 | 0 | 0 |
| rtc-ds1307/stretch-long | 1 | 1327 | 1327 | 170 | 0 | 0 |
| at24/stretch-25ms | 2 | 1468 | 1468 | 229 | 0 | 0 |
| at24/stretch-long | 2 | 1468 | 1468 | 229 | 0 | 0 |
| lm75/stretch-long | 2 | 1653 | 1653 | 85 | 0 | 0 |
| rtc-ds1307/stretch-long | 2 | 1327 | 1327 | 170 | 0 | 0 |

The bytes on the wire, decoded from each record, are the same in all 8 runs. Of the slow SCL polling only the reads that find SCL high are traced.

Window of the row `rtc-ds1307/stretch-long`, run 1. The chip holds SCL in the ACK slot of the register address; the driver's STOP (events 8 to 11) and START (13, 14) fall into the low phase:

```text
event 1   2   3   4   5   6   7   8   9   10  11  12  13  14  15  16  17  18  19  20  21  22  23  24  25  26  27  28  29  30  31  32  33  34  35  36  37  38  39  
SCL   ____/---\_______________________________________________________________________________________________________________________/-----------\_______________
SDA   ________________________/---\_______________/---\___________________/---\_______________________________/---\___/---\_______________________________________
   1     51.352 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
   2     52.509 ms  SCL 1 SDA 0  bridge: pulls SCL 1 SDA 0
   3     52.620 ms  SCL 0 SDA 0  i2c-gpio pulls SCL
   4     52.678 ms  SCL 0 SDA 0  i2c-gpio releases SDA
   5     52.732 ms  SCL 0 SDA 0  i2c-gpio releases SCL
   6     54.252 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
   7     55.106 ms  SCL 0 SDA 1  bridge: pulls SCL 0 SDA 1
   8    153.786 ms  SCL 0 SDA 0  i2c-gpio pulls SDA
   9    153.882 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  10    158.961 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
  11    254.410 ms  SCL 0 SDA 0  i2c-gpio releases SDA
  12    257.658 ms  SCL 0 SDA 1  bridge: pulls SCL 0 SDA 1
  13    436.558 ms  SCL 0 SDA 0  i2c-gpio pulls SDA
  14    436.674 ms  SCL 0 SDA 0  i2c-gpio pulls SCL
  15    436.729 ms  SCL 0 SDA 0  i2c-gpio releases SDA
  16    436.780 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  17    437.642 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
  18    438.476 ms  SCL 0 SDA 1  bridge: pulls SCL 0 SDA 1
  19    537.399 ms  SCL 0 SDA 0  i2c-gpio pulls SDA
  20    537.469 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  21    539.068 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
  22    638.383 ms  SCL 0 SDA 0  i2c-gpio releases SDA
  23    638.605 ms  SCL 0 SDA 0  i2c-gpio pulls SDA
  24    638.715 ms  SCL 0 SDA 0  i2c-gpio pulls SCL
  25    638.777 ms  SCL 0 SDA 0  i2c-gpio releases SDA
  26    638.833 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  27    640.027 ms  SCL 0 SDA 1  bridge: pulls SCL 0 SDA 1
  28    640.545 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
  29    641.691 ms  SCL 0 SDA 1  bridge: pulls SCL 0 SDA 1
  30    739.377 ms  SCL 0 SDA 0  i2c-gpio pulls SDA
  31    739.444 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  32    740.598 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
  33    793.951 ms  SCL 1 SDA 0  bridge: pulls SCL 1 SDA 0
  34    794.092 ms  SCL 1 SDA 0  i2c-gpio releases SDA
  35    794.321 ms  SCL 1 SDA 0  i2c-gpio pulls SDA
  36    794.423 ms  SCL 0 SDA 0  i2c-gpio pulls SCL
  37    794.481 ms  SCL 0 SDA 0  i2c-gpio releases SDA
  38    794.554 ms  SCL 0 SDA 0  i2c-gpio releases SCL
  39    796.234 ms  SCL 0 SDA 0  bridge: pulls SCL 0 SDA 0
```

## Finding 2: wMaxPacketSize 0

| Controller (kernel driver) | wMaxPacketSize | Watched | Resets in the kernel log | Interrupt transfers started |
|---|---|---|---|---|
| QEMU xHCI (`xhci_hcd`) | 8 | 10 s | 0 | yes |
| QEMU xHCI (`xhci_hcd`) | 0 | 30 s | 18 | no |
| QEMU UHCI (`uhci_hcd`) | 8 | 10 s | 0 | yes |
| QEMU UHCI (`uhci_hcd`) | 0 | 30 s | 18 | no |

```text
[   30.309989] usb 2-1: new low-speed USB device number 3 using xhci_hcd
[   30.435148] usb 2-1: config 1 interface 0 altsetting 0 endpoint 0x81 has invalid wMaxPacketSize 0
[   31.793195] usb 2-1: reset low-speed USB device number 3 using xhci_hcd
[   33.417429] usb 2-1: reset low-speed USB device number 3 using xhci_hcd
[   35.041223] usb 2-1: reset low-speed USB device number 3 using xhci_hcd
[   36.665310] usb 2-1: reset low-speed USB device number 3 using xhci_hcd
```

## Finding 3: WAIT without an end

| OpenOCD | The port answers | What happens |
|---|---|---|
| version of the bench, [2024-02-18](https://github.com/openocd-org/openocd/commit/b6ee13720688a9860f3397bb89ea171b0fc5ccce) | OK | value read, exit code 0 |
| the same | 30 times WAIT, then OK | value read, exit code 0 |
| the same | WAIT for ever | 12,753 WAITs in 20 s; SIGTERM does not end it, SIGKILL does |
| [the commit before the fix](https://github.com/openocd-org/openocd/commit/f7f4fa84f146), 2024-03-16 | WAIT for ever | 10,604 WAITs in 15 s; SIGTERM does not end it, SIGKILL does |
| [the fix](https://github.com/openocd-org/openocd/commit/31af18e9d1807d442885d0254ff5b13a66ea3a65), 2024-03-16 | WAIT for ever | error after 0.5 s and 209 WAITs; ends by itself |

## Finding 4: I2C_TIMEOUT

```text
timeout of i2c-gpio default (100 ms), I2C_TIMEOUT not used, SCL held 150 ms: Error: Sending messages failed: Connection timed out
timeout of i2c-gpio default (100 ms), I2C_TIMEOUT 1000 ms, SCL held 150 ms: Error: Sending messages failed: Connection timed out
timeout of i2c-gpio 1000 ms, I2C_TIMEOUT not used, SCL held 150 ms: 0x10 0x11 0x12 0x13
timeout of i2c-gpio default (100 ms), I2C_TIMEOUT 10 ms, SCL held 50 ms: 0x10 0x11 0x12 0x13
```
