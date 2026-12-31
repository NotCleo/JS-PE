# driver bench: what each run recorded

[Bench](README.md) · [Results in short](../../docs/09_driver_bench.md)

- Written by `report.py` from [results.json](results.json); do not edit.
- First try: the operation while the fault is there. Second try: the same operation after the fault is gone.
- Wire: S start, P stop, A acknowledge, N no acknowledge, bytes in hex; for USB one item per request.

## lm75/probe-nack: no answer while the driver binds

Run 1

```text
first   value not bound, 160 ms
second  value bound, 240 ms
wire    S 90N P S 90N P S 90N P S 90N P
wire2   S 90A 01A S 91A 00N P S 90A 01A S 91A 00N P
log     +0.07 lm75 7-0048: supply vs not found, using dummy regulator
log     +0.23 i2c i2c-7: new_device: Instantiated device lm75 at 0x48
log     +0.34 lm75 7-0048: supply vs not found, using dummy regulator
log     +0.57 lm75 7-0048: hwmon0: sensor 'lm75'
log     +0.67 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 150 ms.

## lm75/nack-once: NACK on the address, once

Run 1

```text
first   value 25500, 160 ms
second  value 25500, 110 ms
wire    S 90N P S 90A 00A S 91A 19A 80N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.63 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 210 ms.

## lm75/nack-ever: NACK on the address, for good

Run 1

```text
first   ENXIO, 160 ms
second  value 25500, 120 ms
wire    S 90N P S 90N P S 90N P S 90N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.62 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 130 ms.

## lm75/nack-write: NACK in the middle of a write

Run 1

```text
first   EIO, 80 ms
second  value None, 100 ms
part    5000, meant 4600
part2   4600
wire    S 90A 03A 46N P
wire2   S 90A 03A 46A 00A P
log     +0.20 i2c i2c-7: sendbytes: NAK bailout.
log     +0.54 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 110 ms.

## lm75/stretch-short: clock stretch below the adapter timeout

Run 1

```text
first   value 25500, 330 ms
second  value 25500, 120 ms
wire    S 90A <SCL low 4133 clk> 00A S 91A 19A 80N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.82 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 300 ms.

## lm75/stretch-long: clock stretch beyond the adapter timeout

Run 1

```text
first   ETIMEDOUT, 290 ms
second  value 25500, 530 ms
wire    S 90A
wire2   S 91A 19A 80N P
log     +0.31 i2c i2c-7: sendbytes: error -110
log     +1.19 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
log     +1.32 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +2.59 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

Run 2: the same result as run 1, 260 ms.

## lm75/sda-chip: SDA stuck low for a while

Run 1

```text
first   value 0, 140 ms
second  value 25500, 120 ms
wire    S 90A 00A 00A 00A 00A
wire2   P S 90A 00A S 91A 19A 80N P
log     +0.62 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 160 ms.

## lm75/sda-short: SDA stuck low for good

Run 1

```text
first   value 0, 200 ms
second  value 25500, 120 ms
wire2   P S 90A 00A S 91A 19A 80N P
log     +0.70 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 170 ms.

## lm75/arb-addr: arbitration lost in the address

Run 1

```text
first   value 25500, 170 ms
second  value 25500, 130 ms
wire    S 80N P S 90A 00A S 91A 19A 80N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.69 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 160 ms.

## lm75/arb-data: arbitration lost in write data

Run 1

```text
first   value None, 110 ms
second  value None, 110 ms
part    0600, meant 4600
part2   4600
wire    S 90A 03A 06A 00A P
wire2   S 90A 03A 46A 00A P
log     +0.59 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 100 ms.

## lm75/range-high: temperature above the part's range

Run 1

```text
first   value 127500, 100 ms
second  value 25500, 150 ms
wire    S 90A 00A S 91A 7FA E0N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.58 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 140 ms.

## lm75/range-low: temperature below the part's range

Run 1

```text
first   value -128000, 100 ms
second  value 25500, 130 ms
wire    S 90A 00A S 91A 80A 00N P
wire2   S 90A 00A S 91A 19A 80N P
log     +0.56 i2c i2c-7: delete_device: Deleting device lm75 at 0x48
```

Run 2: the same result as run 1, 110 ms.

## at24/probe-nack: no answer while the driver binds

Run 1

```text
first   value not bound, 1.1 s
second  value bound, 90 ms
wire    S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P
wire2   S A0A 00A S A1A 00N P
log     +0.06 at24 7-0050: supply vcc not found, using dummy regulator
log     +1.21 i2c i2c-7: new_device: Instantiated device 24c02 at 0x50
log     +1.32 at24 7-0050: supply vcc not found, using dummy regulator
log     +1.41 at24 7-0050: 256 byte 24c02 EEPROM, writable, 1 bytes/write
log     +1.50 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2

```text
first   value not bound, 1.1 s
second  value bound, 80 ms
wire    S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P
wire2   S A0A 00A S A1A 00N P
log     +0.06 at24 7-0050: supply vcc not found, using dummy regulator
log     +1.18 i2c i2c-7: new_device: Instantiated device 24c02 at 0x50
log     +1.28 at24 7-0050: supply vcc not found, using dummy regulator
log     +1.37 at24 7-0050: 256 byte 24c02 EEPROM, writable, 1 bytes/write
log     +1.47 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

## at24/nack-once: NACK on the address, once

Run 1

```text
first   value 10111213, 180 ms
second  value 10111213, 180 ms
wire    S A0N P S A0A 10A S A1A 10A 11A 12A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.73 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 190 ms.

## at24/nack-ever: NACK on the address, for good

Run 1

```text
first   ETIMEDOUT, 1.2 s
second  value 10111213, 140 ms
wire    S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P S A0N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +1.65 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 1.1 s.

## at24/nack-write: NACK in the middle of a write

Run 1

```text
first   value 4, 350 ms
second  value 4, 270 ms
part    a1b2c3d4, meant a1b2c3d4
part2   a1b2c3d4
wire    S A0A 20A A1N P S A0A 20A A1A P S A0A 21A B2A P S A0A 22A C3A P S A0A 23A D4A P
wire2   S A0A 20A A1A P S A0A 21A B2A P S A0A 22A C3A P S A0A 23A D4A P
log     +0.19 i2c i2c-7: sendbytes: NAK bailout.
log     +0.98 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 380 ms.

## at24/stretch-short: clock stretch below the adapter timeout

Run 1

```text
first   value 10111213, 300 ms
second  value 10111213, 180 ms
wire    S A0A <SCL low 4133 clk> 10A S A1A 10A 11A 12A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.86 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 290 ms.

## at24/stretch-long: clock stretch beyond the adapter timeout

Run 1

```text
first   value 10111213, 910 ms
second  value 10111213, 140 ms
wire    S A0A 10A 41A A0A 10A S A1A 10A 11A 12A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.26 i2c i2c-7: sendbytes: error -110
log     +1.38 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
log     +1.43 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +2.18 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

Run 2: the same result as run 1, 900 ms.

## at24/sda-chip: SDA stuck low for a while

Run 1

```text
first   value 0000001f, 140 ms
second  value 10111213, 160 ms
wire    S A0A 00A 00A 00A 00A 00A (0000) P (111111) P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.67 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 120 ms.

## at24/sda-short: SDA stuck low for good

Run 1

```text
first   value 00000000, 140 ms
second  value 10111213, 160 ms
wire2   P S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.65 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 150 ms.

## at24/arb-addr: arbitration lost in the address

Run 1

```text
first   value 10111213, 210 ms
second  value 10111213, 160 ms
wire    S 80N P S A0A 10A S A1A 10A 11A 12A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.71 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 170 ms.

## at24/arb-data: arbitration lost in write data

Run 1

```text
first   value 4, 280 ms
second  value 4, 270 ms
part    21b2c3d4, meant a1b2c3d4
part2   a1b2c3d4
wire    S A0A 20A 21A P S A0A 21A B2A P S A0A 22A C3A P S A0A 23A D4A P
wire2   S A0A 20A A1A P S A0A 21A B2A P S A0A 22A C3A P S A0A 23A D4A P
log     +0.90 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 280 ms.

## at24/stretch-25ms: clock stretch beyond the adapter timeout, driver with its default `write_timeout` of 25 ms

Run 1

```text
first   value 10111213, 870 ms
second  value 10111213, 150 ms
wire    S A0A 10A 41A A0A 10A S A1A 10A 11A 12A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.27 i2c i2c-7: sendbytes: error -110
log     +1.38 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
log     +1.43 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +2.20 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

Run 2: the same result as run 1, 870 ms.

## at24/data: wrong byte in the memory

Run 1

```text
first   value 10110013, 170 ms
second  value 10111213, 150 ms
wire    S A0A 10A S A1A 10A 11A 00A 13N P
wire2   S A0A 10A S A1A 10A 11A 12A 13N P
log     +0.66 i2c i2c-7: delete_device: Deleting device 24c02 at 0x50
```

Run 2: the same result as run 1, 120 ms.

## rtc-ds1307/probe-nack: no answer while the driver binds

Run 1

```text
first   value not bound, 150 ms
second  value bound, 490 ms
wire    S D0N P S D0N P S D0N P S D0N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26A 00N P S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.22 i2c i2c-7: new_device: Instantiated device ds1307 at 0x68
log     +0.83 rtc-ds1307 7-0068: registered as rtc1
log     +0.93 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 170 ms.

## rtc-ds1307/nack-once: NACK on the address, once

Run 1

```text
first   value 2026-12-30 12:34:56, 340 ms
second  value 2026-12-30 12:34:56, 270 ms
wire    S D0N P S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.99 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 300 ms.

## rtc-ds1307/nack-ever: NACK on the address, for good

Run 1

```text
first   ENXIO, 130 ms
second  value 2026-12-30 12:34:56, 240 ms
wire    S D0N P S D0N P S D0N P S D0N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.27 rtc-ds1307 7-0068: read error -6
log     +0.76 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 130 ms.

## rtc-ds1307/nack-write: NACK in the middle of a write

Run 1

```text
first   EIO, 90 ms
second  value None, 300 ms
part    56341204301226, meant 05040301020127
part2   05040301020127
wire    S D0A 00A 05N P S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
wire2   S D0A 00A 05A 04A 03A 01A 02A 01A 27A P S D0A 00A S D1A 05A 04A 03A 01A 02A 01A 27N P
log     +0.21 i2c i2c-7: sendbytes: NAK bailout.
log     +0.21 rtc-ds1307 7-0068: write error -5
log     +1.36 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 100 ms.

## rtc-ds1307/stretch-short: clock stretch below the adapter timeout

Run 1

```text
first   value 2026-12-30 12:34:56, 410 ms
second  value 2026-12-30 12:34:56, 270 ms
wire    S D0A <SCL low 4133 clk> 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +1.08 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 520 ms.

## rtc-ds1307/stretch-long: clock stretch beyond the adapter timeout

Run 1

```text
first   ETIMEDOUT, 310 ms
second  EINVAL, 900 ms
changed 00: 56 -> a1; 01: 34 -> d0; 02: 12 -> 00
wire    S D0A
wire2   S D1A 04A 30A 12A 26A 00A 00A 00N P
log     +0.44 i2c i2c-7: sendbytes: error -110
log     +0.54 rtc-ds1307 7-0068: read error -110
log     +1.86 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
log     +1.95 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +3.71 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

Run 2

```text
first   ETIMEDOUT, 240 ms
second  EINVAL, 480 ms
changed 00: 56 -> d0; 01: 34 -> 00
wire    S D0A
wire2   S D1A 12A 04A 30A 12A 26A 00A 00N P
log     +0.25 i2c i2c-7: sendbytes: error -110
log     +0.35 rtc-ds1307 7-0068: read error -110
log     +1.07 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
log     +1.12 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +1.70 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

## rtc-ds1307/sda-chip: SDA stuck low for a while

Run 1

```text
first   EINVAL, 230 ms
second  value 2026-12-30 12:34:56, 300 ms
wire    S D0A 00A 00A 00A 00A 00A (0000) P FBN FBN FBN (111111) P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.91 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 230 ms.

## rtc-ds1307/sda-short: SDA stuck low for good

Run 1

```text
first   EINVAL, 240 ms
second  value 2026-12-30 12:34:56, 260 ms
wire2   P S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.89 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 280 ms.

## rtc-ds1307/arb-addr: arbitration lost in the address

Run 1

```text
first   value 2026-12-30 12:34:56, 320 ms
second  value 2026-12-30 12:34:56, 300 ms
wire    S 90N P S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +1.00 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 320 ms.

## rtc-ds1307/arb-data: arbitration lost in write data

Run 1

```text
first   value None, 300 ms
second  value None, 240 ms
part    01040301020127, meant 05040301020127
part2   05040301020127
wire    S D0A 00A 01A 04A 03A 01A 02A 01A 27A P S D0A 00A S D1A 01A 04A 03A 01A 02A 01A 27N P
wire2   S D0A 00A 05A 04A 03A 01A 02A 01A 27A P S D0A 00A S D1A 05A 04A 03A 01A 02A 01A 27N P
log     +1.12 workqueue: rtc_timer_do_work hogged CPU for >10000us 4 times, consider switching to WQ_UNBOUND
log     +1.43 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 250 ms.

## rtc-ds1307/bcd-range: invalid BCD time, minutes 7A

Run 1

```text
first   EINVAL, 230 ms
second  value 2026-12-30 12:34:56, 200 ms
wire    S D0A 00A S D1A 56A 7AA 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.79 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 210 ms.

## rtc-ds1307/bcd-digit: invalid BCD digit, minutes 3F

Run 1

```text
first   value 2026-12-30 12:45:56, 210 ms
second  value 2026-12-30 12:34:56, 210 ms
wire    S D0A 00A S D1A 56A 3FA 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.77 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 220 ms.

## rtc-ds1307/month0: month 0

Run 1

```text
first   EINVAL, 200 ms
second  value 2026-12-30 12:34:56, 230 ms
wire    S D0A 00A S D1A 56A 34A 12A 04A 30A 00A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.78 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 200 ms.

## rtc-ds1307/halted: clock-halt bit set

Run 1

```text
first   EINVAL, 200 ms
second  value 2026-12-30 12:34:56, 270 ms
wire    S D0A 00A S D1A D6A 34A 12A 04A 30A 12A 26N P
wire2   S D0A 00A S D1A 56A 34A 12A 04A 30A 12A 26N P
log     +0.85 i2c i2c-7: delete_device: Deleting device ds1307 at 0x68
```

Run 2: the same result as run 1, 210 ms.

## pca953x/probe-nack: no answer while the driver binds

Run 1

```text
first   value not bound, 130 ms
second  value bound, 210 ms
wire    S 40N P S 40N P S 40N P S 40N P
wire2   S 40A 02A 00A P S 40A 03A S 41A FFN P
log     +0.07 pca953x 7-0020: supply vcc not found, using dummy regulator
log     +0.07 pca953x 7-0020: using no auto increment
log     +0.20 pca953x 7-0020: failed writing register: -6
log     +0.20 i2c i2c-7: new_device: Instantiated device pca9554 at 0x20
log     +0.32 pca953x 7-0020: supply vcc not found, using dummy regulator
log     +0.32 pca953x 7-0020: using no auto increment
log     +0.63 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 140 ms.

## pca953x/nack-once: NACK on the address, once

Run 1

```text
first   value 1, 180 ms
second  value 1, 110 ms
wire    S 40N P S 40A 00A S 41A 05N P
wire2   S 40A 00A S 41A 05N P
log     +0.67 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 180 ms.

## pca953x/nack-ever: NACK on the address, for good

Run 1

```text
first   ENXIO, 120 ms
second  value 1, 130 ms
wire    S 40N P S 40N P S 40N P S 40N P
wire2   S 40A 00A S 41A 05N P
log     +0.63 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 190 ms.

## pca953x/nack-write: NACK in the middle of a write

Run 1

```text
first   EIO, 240 ms
second  value None, 230 ms
part    out ef dir ff, meant out ef dir ef
part2   out ef dir ef
wire    S 40A 01A S 41A FFN P S 40A 01A EFN P
wire2   S 40A 01A S 41A EFN P S 40A 03A EFA P
log     +0.36 i2c i2c-7: sendbytes: NAK bailout.
log     +0.84 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 220 ms.

## pca953x/stretch-short: clock stretch below the adapter timeout

Run 1

```text
first   value 1, 290 ms
second  value 1, 140 ms
wire    S 40A <SCL low 4133 clk> 00A S 41A 05N P
wire2   S 40A 00A S 41A 05N P
log     +0.82 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 330 ms.

## pca953x/stretch-long: clock stretch beyond the adapter timeout

Run 1

```text
first   ETIMEDOUT, 280 ms
second  value 1, 550 ms
wire    S 40A
wire2   S 41A 05N P
log     +0.30 i2c i2c-7: sendbytes: error -110
log     +1.22 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
log     +1.27 i2c-gpio i2c-gpio.7: Slow GPIO pins might wreak havoc into I2C/SMBus bus timing
log     +2.19 i2c-gpio i2c-gpio.7: using lines 516 (SDA) and 517 (SCL)
```

Run 2: the same result as run 1, 290 ms.

## pca953x/sda-chip: SDA stuck low for a while

Run 1

```text
first   value 0, 90 ms
second  value 1, 150 ms
wire    S 40A 00A 00A 00A
wire2   P S 40A 00A S 41A 05N P
log     +0.63 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 100 ms.

## pca953x/sda-short: SDA stuck low for good

Run 1

```text
first   value 0, 110 ms
second  value 1, 120 ms
wire2   P S 40A 00A S 41A 05N P
log     +0.61 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 100 ms.

## pca953x/arb-addr: arbitration lost in the address

Run 1

```text
first   value 1, 170 ms
second  value 1, 140 ms
wire    S 00N P S 40A 00A S 41A 05N P
wire2   S 40A 00A S 41A 05N P
log     +0.69 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 150 ms.

## pca953x/arb-data: arbitration lost in write data

Run 1

```text
first   value None, 290 ms
second  value None, 0 ms
part    out 6f dir ef, meant out ef dir ef
part2   out 6f dir ef
wire    S 40A 01A S 41A FFN P S 40A 01A 6FA P S 40A 03A EFA P
log     +0.67 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 290 ms.

## pca953x/data: wrong input level

Run 1

```text
first   value 0, 130 ms
second  value 1, 120 ms
wire    S 40A 00A S 41A 01N P
wire2   S 40A 00A S 41A 05N P
log     +0.60 i2c i2c-7: delete_device: Deleting device pca9554 at 0x20
```

Run 2: the same result as run 1, 80 ms.

## i2c-dev PEC/good: no fault

Run 1

```text
first   value 90, 160 ms
second  value 90, 190 ms
wire    S 90A 00A S 91A 5AA 23N P
```

Run 2: the same result as run 1, 170 ms.

## i2c-dev PEC/bad: wrong PEC

Run 1

```text
first   EBADMSG, 190 ms
second  value 90, 120 ms
wire    S 90A 00A S 91A 5AA 55N P
```

Run 2: the same result as run 1, 210 ms.

## at25/id: wrong ID (FRAM part, RDID)

Run 1

```text
first   value not bound, 190 ms
second  value bound, 290 ms
wire    [05 00 > 00 00] [9F 00 00 00 00 00 00 00 00 00 > 00 7F 7F 7F 7F 7F 7F 3D 22 00]
log     +0.24 at25 spi-node2: Error: unrecognized JEDEC ID format: 7f 7f 7f 7f 7f 7f 3d 22 00
log     +0.71 at25 spi-node2: 32 KByte fm25 fram, pagesize 4096
```

Run 2: the same result as run 1, 130 ms.

## at25/busy-probe: busy bit stuck while the driver binds

Run 1

```text
first   value not bound, 110 ms
second  value bound, 30 ms
wire    [05 00 > FF 03] [05 00 > FF 03]
log     +0.17 at25 spi-node2: Not ready (03)
log     +0.42 at25 spi-node2: 128 Byte at25 eeprom, pagesize 16
```

Run 2: the same result as run 1, 60 ms.

## at25/busy-write: busy bit stuck after a write

Run 1

```text
first   ETIMEDOUT, 220 ms
second  value 4, 210 ms
part    a1b2c3d4, meant a1b2c3d4
wire    [06 > FF] [02 00 00 40 A1 B2 C3 D4 > FF FF FF FF FF FF FF FF] [05 00 > FF 03] [05 00 > FF 03]
log     +0.28 at25 spi-node2: write 4 bytes offset 64, timeout after 25 msecs
```

Run 2: the same result as run 1, 170 ms.

## at25/busy-read: busy during a read

Run 1

```text
first   value ffffffffffffffff, 230 ms
second  value 1011121314151617, 210 ms
wire    [03 00 00 00 00 00 00 00 00 00 00 00 > FF FF FF FF FF FF FF FF FF FF FF FF]
```

Run 2: the same result as run 1, 200 ms.

## at25/miso0-bind: MISO stuck at 0 while the driver binds

Run 1

```text
first   value bound, 40 ms
second  EBUSY, 0 ms
wire    [05 00 > 00 00]
log     +0.09 at25 spi-node2: 128 Byte at25 eeprom, pagesize 16
```

Run 2: the same result as run 1, 30 ms.

## at25/miso0-read: MISO stuck at 0 during a read

Run 1

```text
first   value 0000000000000000, 170 ms
second  value 1011121314151617, 130 ms
wire    [03 00 00 00 00 00 00 00 00 00 00 00 > 00 00 00 00 00 00 00 00 00 00 00 00]
```

Run 2: the same result as run 1, 130 ms.

## at25/miso0-write: MISO stuck at 0 during a write

Run 1

```text
first   value 4, 190 ms
second  value 4, 220 ms
part    a1b2c3d4, meant a1b2c3d4
wire    [06 > 00] [02 00 00 40 A1 B2 C3 D4 > 00 00 00 00 00 00 00 00] [05 00 > 00 00]
```

Run 2: the same result as run 1, 170 ms.

## at25/miso1-bind: MISO stuck at 1 while the driver binds

Run 1

```text
first   value not bound, 90 ms
second  value bound, 40 ms
wire    [05 00 > FF FF] [05 00 > FF FF]
log     +0.15 at25 spi-node2: Not ready (ff)
log     +0.39 at25 spi-node2: 128 Byte at25 eeprom, pagesize 16
```

Run 2: the same result as run 1, 60 ms.

## at25/miso1-read: MISO stuck at 1 during a read

Run 1

```text
first   value ffffffffffffffff, 170 ms
second  value 1011121314151617, 170 ms
wire    [03 00 00 00 00 00 00 00 00 00 00 00 > FF FF FF FF FF FF FF FF FF FF FF FF]
```

Run 2: the same result as run 1, 150 ms.

## at25/miso1-write: MISO stuck at 1 during a write

Run 1

```text
first   ETIMEDOUT, 200 ms
second  value 4, 240 ms
part    a1b2c3d4, meant a1b2c3d4
wire    [06 > FF] [02 00 00 40 A1 B2 C3 D4 > FF FF FF FF FF FF FF FF] [05 00 > FF FF] [05 00 > FF FF]
log     +0.26 at25 spi-node2: write 4 bytes offset 64, timeout after 25 msecs
```

Run 2: the same result as run 1, 200 ms.

## at25/data: one wrong bit in the data (FRAM part)

Run 1

```text
first   value 0001121314151617, 150 ms
second  value 0011121314151617, 140 ms
wire    [03 00 00 00 00 00 00 00 00 00 00 > 00 02 03 00 01 12 13 14 15 16 17]
```

Run 2: the same result as run 1, 140 ms.

## mcp320x/data: wrong data

Run 1

```text
first   value 5, 60 ms
second  value 517, 40 ms
wire    [60 00 00 > 00 01 40]
```

Run 2: the same result as run 1, 40 ms.

## mcp320x/slip: response one bit short

Run 1

```text
first   value 10, 40 ms
second  value 517, 40 ms
wire    [60 00 00 > 00 02 80]
```

Run 2: the same result as run 1, 40 ms.

## mcp320x/miso0: MISO stuck at 0

Run 1

```text
first   value 0, 40 ms
second  value 517, 50 ms
wire    [60 00 00 > 00 00 00]
```

Run 2: the same result as run 1, 70 ms.

## mcp320x/miso1: MISO stuck at 1

Run 1

```text
first   value 1023, 40 ms
second  value 517, 40 ms
wire    [60 00 00 > FF FF FF]
```

Run 2: the same result as run 1, 60 ms.

## mcp320x/busy: never ready (MCP3550 data-ready bit)

Run 1

```text
first   value 703710, 130 ms
second  value 1193046, 130 ms
wire    [no clocks] [00 00 00 00 > 85 5E 6F 7F]
```

Run 2: the same result as run 1, 130 ms.

## mcp320x/miso1-3550: MISO stuck at 1 (MCP3550)

Run 1

```text
first   EIO, 170 ms
second  value 1193046, 140 ms
wire    [no clocks] [00 00 00 00 > FF FF FF FF]
```

Run 2: the same result as run 1, 140 ms.

## usbhid-keyboard/good: none (for comparison)

Run 1

```text
first   value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 6.0 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.9 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; IN nothing; IN 0000040000000000; IN 0000000000000000; IN 0000050000000000; IN 0000000000000000
log     +0.73 usb 1-1: new low-speed USB device number 2 using vhci_hcd
log     +3.78 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +5.64 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0001/input/input5
log     +5.71 hid-generic 0003:1209:0001.0001: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 5.5 s.

## usbhid-keyboard/stall-2: STALL on the first 2 GET_DESCRIPTOR(device)

Run 1

```text
first   value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 8.3 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 6.5 s
wire    GET_DESCRIPTOR(device 64) STALL x2; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; IN nothing; IN 0000040000000000; IN 0000000000000000; IN 0000050000000000; IN 0000000000000000
log     +0.81 usb 1-1: new low-speed USB device number 2 using vhci_hcd
log     +5.37 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +7.74 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0001/input/input5
log     +7.81 hid-generic 0003:1209:0001.0001: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 6.5 s.

## usbhid-keyboard/stall-ever: STALL on every GET_DESCRIPTOR(device)

Run 1

```text
first   value not bound, 7.9 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
wire    GET_DESCRIPTOR(device 64) STALL x12; GET_DESCRIPTOR(device 8) STALL x12
log     +0.65 usb 1-1: new low-speed USB device number 10 using vhci_hcd
log     +1.46 usb 1-1: device descriptor read/64, error -32
log     +2.59 usb 1-1: new low-speed USB device number 11 using vhci_hcd
log     +3.45 usb 1-1: device descriptor read/64, error -32
log     +4.45 usb usb1-port1: attempt power cycle
log     +4.56 usb 1-1: new low-speed USB device number 12 using vhci_hcd
log     +5.30 usb 1-1: device descriptor read/8, error -32
log     +6.35 usb 1-1: new low-speed USB device number 13 using vhci_hcd
log     +7.07 usb 1-1: device descriptor read/8, error -32
log     +8.04 usb usb1-port1: unable to enumerate USB device
```

Run 2: the same result as run 1, 7.3 s.

## usbhid-keyboard/blength-dev: wrong bLength in the device descriptor

Run 1

```text
first   value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; IN nothing; IN 0000040000000000; IN 0000000000000000; IN 0000050000000000; IN 0000000000000000
log     +0.65 usb 1-1: new low-speed USB device number 15 using vhci_hcd
log     +3.48 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +5.24 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.000A/input/input12
log     +5.31 hid-generic 0003:1209:0001.000A: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 5.4 s.

## usbhid-keyboard/blength-ep: wrong bLength in the endpoint descriptor

Run 1

```text
first   value not bound, 3.8 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION
log     +0.66 usb 1-1: new low-speed USB device number 17 using vhci_hcd
log     +3.49 usb 1-1: config 1 descriptor has 1 excess byte, ignoring
log     +3.49 usb 1-1: config 1 interface 0 altsetting 0 has an invalid endpoint descriptor of length 3, skipping
log     +3.49 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +3.79 usbhid 1-1:1.0: couldn't find an input interrupt endpoint
```

Run 2: the same result as run 1, 3.9 s.

## usbhid-keyboard/short-dev: short device descriptor

Run 1

```text
first   value not bound, 5.0 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(device 8); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(device 8); GET_DESCRIPTOR(device 18)
log     +0.62 usb 1-1: new low-speed USB device number 19 using vhci_hcd
log     +1.77 usb 1-1: device descriptor read/all, error -90
log     +1.88 usb 1-1: new low-speed USB device number 20 using vhci_hcd
log     +3.00 usb 1-1: device descriptor read/all, error -90
log     +3.00 usb usb1-port1: attempt power cycle
log     +3.11 usb 1-1: new low-speed USB device number 21 using vhci_hcd
log     +4.05 usb 1-1: device descriptor read/all, error -90
log     +4.17 usb 1-1: new low-speed USB device number 22 using vhci_hcd
log     +5.05 usb 1-1: device descriptor read/all, error -90
log     +5.05 usb usb1-port1: unable to enumerate USB device
```

Run 2: the same result as run 1, 5.9 s.

## usbhid-keyboard/maxpacket0: wMaxPacketSize 0 on the interrupt endpoint

Run 1

```text
first   value , 59 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.9 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR ...
resets  12
log     +0.61 usb 1-1: new low-speed USB device number 24 using vhci_hcd
log     +3.49 usb 1-1: config 1 interface 0 altsetting 0 endpoint 0x81 has invalid wMaxPacketSize 0
log     +3.49 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +5.26 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.000E/input/input16
log     +5.33 hid-generic 0003:1209:0001.000E: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
log     +6.62 usb 1-1: reset low-speed USB device number 24 using vhci_hcd
```

Run 2

```text
first   value , 62 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 6.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; GET_DESCRIPTOR(report 63); SET_IDLE; GET_DESCRIPTOR ...
resets  13
log     +0.63 usb 1-1: new low-speed USB device number 75 using vhci_hcd
log     +3.23 usb 1-1: config 1 interface 0 altsetting 0 endpoint 0x81 has invalid wMaxPacketSize 0
log     +3.23 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.74 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0030/input/input42
log     +4.81 hid-generic 0003:1209:0001.0030: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
log     +6.10 usb 1-1: reset low-speed USB device number 75 using vhci_hcd
```

## usbhid-keyboard/report-cut: truncated report descriptor

Run 1

```text
first   value not bound, 7.0 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63) x4
log     +0.65 usb 1-1: new low-speed USB device number 26 using vhci_hcd
log     +3.58 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +7.04 hid-generic 0003:1209:0001.0010: unknown main item tag 0x0
log     +7.04 hid-generic 0003:1209:0001.0010: unbalanced collection at end of report description
log     +7.04 hid-generic 0003:1209:0001.0010: probe with driver hid-generic failed with error -22
```

Run 2: the same result as run 1, 7.8 s.

## usbhid-keyboard/setcfg-1: STALL on the first SET_CONFIGURATION

Run 1

```text
first   value not bound, 3.8 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 6.3 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION STALL
log     +0.64 usb 1-1: new low-speed USB device number 4 using vhci_hcd
log     +3.51 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +3.79 usb 1-1: can't set config #1, error -32
```

Run 2: the same result as run 1, 3.9 s.

## usbhid-keyboard/setcfg-ever: STALL on every SET_CONFIGURATION

Run 1

```text
first   value not bound, 3.8 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 5.7 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION STALL
log     +0.64 usb 1-1: new low-speed USB device number 30 using vhci_hcd
log     +3.55 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +3.78 usb 1-1: can't set config #1, error -32
```

Run 2: the same result as run 1, 3.3 s.

## usbhid-keyboard/nak: NAK for ever on GET_DESCRIPTOR(device)

Run 1

```text
first   value not bound, 128 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.7 s
wire    GET_DESCRIPTOR(device 64) cancelled x12; GET_DESCRIPTOR(device 8) cancelled x12
log     +0.64 usb 1-1: new low-speed USB device number 32 using vhci_hcd
log     +16.19 usb 1-1: device descriptor read/64, error -110
log     +32.29 usb 1-1: new low-speed USB device number 33 using vhci_hcd
log     +47.94 usb 1-1: device descriptor read/64, error -110
log     +63.92 usb usb1-port1: attempt power cycle
log     +64.03 usb 1-1: new low-speed USB device number 34 using vhci_hcd
log     +79.57 usb 1-1: device descriptor read/8, error -110
log     +95.65 usb 1-1: new low-speed USB device number 35 using vhci_hcd
log     +111.32 usb 1-1: device descriptor read/8, error -110
log     +127.81 usb usb1-port1: unable to enumerate USB device
```

Run 2: the same result as run 1, 127 s.

## usbhid-keyboard/crc-1: CRC16 error on one data stage, once

Run 1

```text
first   value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.8 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.7 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63) {CRC16 error}; SET_REPORT; IN nothing; IN 0000040000000000; IN 0000000000000000; IN 0000050000000000; IN 0000000000000000
log     +0.59 usb 1-1: new low-speed USB device number 37 using vhci_hcd
log     +2.95 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.49 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0015/input/input22
log     +4.56 hid-generic 0003:1209:0001.0015: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 4.7 s.

## usbhid-keyboard/crc-ever: CRC16 error on one data stage, every try

Run 1

```text
first   value not bound, 5.4 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.7 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63) EPROTO {CRC16 error, CRC16 error, CRC16 error} x4
log     +0.58 usb 1-1: new low-speed USB device number 39 using vhci_hcd
log     +2.94 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +5.39 usbhid 1-1:1.0: can't add hid device: -71
log     +5.39 usbhid 1-1:1.0: probe with driver usbhid failed with error -71
```

Run 2: the same result as run 1, 5.4 s.

## usbhid-keyboard/toggle: wrong data toggle on one report

Run 1

```text
first   value KEY_30=1 | KEY_30=0 KEY_48=1 | KEY_48=0, 4.6 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63); SET_REPORT; IN nothing; IN 0000040000000000; IN nothing; IN 0000050000000000; IN 0000000000000000
log     +0.57 usb 1-1: new low-speed USB device number 41 using vhci_hcd
log     +2.91 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.35 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0018/input/input25
log     +4.42 hid-generic 0003:1209:0001.0018: input,hidraw0: USB HID v1.11 Keyboard [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 4.8 s.

## usbhid-keyboard/unplug: unplugged in the middle of a transfer

Run 1

```text
first   value not bound, 4.0 s
second  value KEY_30=1 | KEY_30=0 | KEY_48=1 | KEY_48=0, 4.7 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 63) EPROTO {no answer, no answer, no answer}
log     +0.58 usb 1-1: new low-speed USB device number 43 using vhci_hcd
log     +2.93 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +3.97 vhci_hcd: connection closed
log     +8.51 usb 1-1: enqueue for inactive port 0
log     +8.52 usb 1-1: USB disconnect, device number 43
```

Run 2: the same result as run 1, 4.1 s.

## usbhid-mouse/good: none (for comparison)

Run 1

```text
first   value KEY_272=1 | KEY_272=0 REL_0=5 REL_1=-3, 5.3 s
second  value KEY_272=1 | KEY_272=0 REL_0=5 REL_1=-3, 5.3 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 50); IN nothing; IN 010000; IN 0005fd
log     +0.65 usb 1-1: new low-speed USB device number 4 using vhci_hcd
log     +3.57 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +5.23 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.0003/input/input7
log     +5.23 hid-generic 0003:1209:0001.0003: input,hidraw0: USB HID v1.11 Mouse [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 5.0 s.

## usbhid-mouse/report-garbled: garbled report descriptor

Run 1

```text
first   value not bound, 4.3 s
second  value KEY_272=1 | KEY_272=0 REL_0=5 REL_1=-3, 4.4 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 50)
log     +0.57 usb 1-1: new low-speed USB device number 45 using vhci_hcd
log     +2.95 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.29 hid-generic 0003:1209:0001.001B: unexpected long global item
log     +4.29 hid-generic 0003:1209:0001.001B: probe with driver hid-generic failed with error -22
```

Run 2: the same result as run 1, 4.3 s.

## usbhid-mouse/fast: reports faster than the program reads them

Run 1

```text
first   value 36 of 100 movements SYN_DROPPED, 4.4 s
second  value KEY_272=1 | KEY_272=0 REL_0=5 REL_1=-3, 4.8 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 50); IN nothing; IN 000100 x100
log     +0.58 usb 1-1: new low-speed USB device number 47 using vhci_hcd
log     +2.99 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.32 input: HID 1209:0001 as /devices/platform/vhci_hcd.0/usb1/1-1/1-1:1.0/0003:1209:0001.001D/input/input29
log     +4.32 hid-generic 0003:1209:0001.001D: input,hidraw0: USB HID v1.11 Mouse [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 4.3 s.

## usbhid-generic/good: none (for comparison)

Run 1

```text
first   value 01020304 05060708, 4.7 s
second  value 01020304 05060708, 4.6 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 21); IN nothing; IN 01020304; IN 05060708
log     +0.64 usb 1-1: new low-speed USB device number 6 using vhci_hcd
log     +3.58 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.75 hid-generic 0003:1209:0001.0005: hiddev0,hidraw0: USB HID v1.11 Device [HID 1209:0001] on usb-vhci_hcd.0-1/input0
```

Run 2: the same result as run 1, 4.7 s.

## usbhid-generic/report-garbled: garbled report descriptor

Run 1

```text
first   value not bound, 4.2 s
second  value 01020304 05060708, 4.1 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 21)
log     +0.59 usb 1-1: new low-speed USB device number 49 using vhci_hcd
log     +3.16 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.20 hid-generic 0003:1209:0001.001F: unexpected long global item
log     +4.20 hid-generic 0003:1209:0001.001F: probe with driver hid-generic failed with error -22
```

Run 2: the same result as run 1, 3.8 s.

## usbhid-generic/report-long: report longer than its descriptor says

Run 1

```text
first   EIO, 4.1 s
second  value 01020304 05060708, 4.1 s
wire    GET_DESCRIPTOR(device 64); GET_DESCRIPTOR(device 18); GET_DESCRIPTOR(config 9); GET_DESCRIPTOR(config 34); SET_CONFIGURATION; SET_IDLE; GET_DESCRIPTOR(report 21); IN nothing; IN 0102030405060708
log     +0.60 usb 1-1: new low-speed USB device number 51 using vhci_hcd
log     +3.13 usb 1-1: New USB device found, idVendor=1209, idProduct=0001, bcdDevice= 1.00
log     +4.13 hid-generic 0003:1209:0001.0021: hiddev0,hidraw0: USB HID v1.11 Device [HID 1209:0001] on usb-vhci_hcd.0-1/input0
log     +7.24 usb 1-1: recv xbuf, 0
log     +7.24 usb 1-1: USB disconnect, device number 51
```

Run 2: the same result as run 1, 3.8 s.

## openocd-swd/good: none (for comparison)

Run 1

```text
first   value 0x11111111 0x22222222 0x33333333 0x44444444
second  value 0x11111111 0x22222222 0x33333333 0x44444444
time    383495 clk on the pads, OpenOCD's exit code 0
wire    OK x29
log     Info : SWD DPIDR 0x0c001001
```

Run 2: the same result as run 1.

## openocd-swd/fault: ACK FAULT on one AP read

Run 1

```text
first   read_memory: failed to read memory
second  value 0x11111111 0x22222222 0x33333333 0x44444444
time    443376 clk on the pads, OpenOCD's exit code 0
wire    OK x19 FAULT OK x21
log     Info : SWD DPIDR 0x0c001001
log     Error: Failed to read memory at 0x20000108
```

Run 2: the same result as run 1.

## openocd-swd/parity: parity error on one read

Run 1

```text
first   read_memory: failed to read memory
second  value 0x11111111 0x22222222 0x33333333 0x44444444
time    443817 clk on the pads, OpenOCD's exit code 0
wire    OK x41
log     Info : SWD DPIDR 0x0c001001
log     Error: Wrong parity detected
log     Info : SWD DPIDR 0x0c001001
log     Error: Failed to read memory at 0x2000010c
```

Run 2: the same result as run 1.

## openocd-swd/wait: WAIT for ever

Run 1

```text
first   none: still repeating when the bench ended OpenOCD after 40 WAIT
second  value 0x11111111 0x22222222 0x33333333 0x44444444
time    863063 clk on the pads, OpenOCD's exit code None
wire    OK x19 WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT OK WAIT
log     Info : SWD DPIDR 0x0c001001
```

Run 2: the same result as run 1.

## openocd-swd/dpidr: wrong DPIDR

Run 1

```text
first   value 0x11111111 0x22222222 0x33333333 0x44444444
second  value 0x11111111 0x22222222 0x33333333 0x44444444
time    383495 clk on the pads, OpenOCD's exit code 0
wire    OK x29
log     Info : SWD DPIDR 0x0badc0d1
```

Run 2: the same result as run 1.

## openocd-jtag/good: none (for comparison)

Run 1

```text
first   value 1c1e0001
second  value 1c1e0001
time    127120 clk on the pads, OpenOCD's exit code 0
wire    IDCODE 0x1C1E0001
log     Info : JTAG tap: cleo.tap tap/device found: 0x1c1e0001 (mfg: 0x000 (<invalid>), part: 0xc1e0, ver: 0x1)
log     Warn : gdb services need one or more targets defined
```

Run 2: the same result as run 1.

## openocd-jtag/idcode: wrong IDCODE

Run 1

```text
first   value 1badc0d1
second  value 1c1e0001
time    127120 clk on the pads, OpenOCD's exit code 0
wire    IDCODE 0x1BADC0D1
log     Info : JTAG tap: cleo.tap tap/device found: 0x1badc0d1 (mfg: 0x068 (Convex Computer), part: 0xbadc, ver: 0x1)
log     Warn : JTAG tap: cleo.tap       UNEXPECTED: 0x1badc0d1 (mfg: 0x068 (Convex Computer), part: 0xbadc, ver: 0x1)
log     Error: JTAG tap: cleo.tap  expected 1 of 1: 0x1c1e0001 (mfg: 0x000 (<invalid>), part: 0xc1e0, ver: 0x1)
log     Error: Trying to use configured scan chain anyway...
log     Warn : Bypassing JTAG setup events due to errors
log     Warn : gdb services need one or more targets defined
```

Run 2: the same result as run 1.

## openocd-jtag/tdo0: TDO stuck at 0

Run 1

```text
first   value 00000000
second  value 1c1e0001
time    127960 clk on the pads, OpenOCD's exit code 0
wire    IDCODE 0x1C1E0001
log     Error: JTAG scan chain interrogation failed: all zeroes
log     Error: Check JTAG interface, timings, target power, etc.
log     Error: Trying to use configured scan chain anyway...
log     Error: cleo.tap: IR capture error; saw 0x00 not 0x01
log     Warn : Bypassing JTAG setup events due to errors
log     Warn : gdb services need one or more targets defined
```

Run 2: the same result as run 1.

## openocd-jtag/irlen: wrong IR length

Run 1

```text
first   value 00000000
second  value 1c1e0001
time    127960 clk on the pads, OpenOCD's exit code 0
wire    IDCODE 0x1C1E0001
log     Info : JTAG tap: cleo.tap tap/device found: 0x1c1e0001 (mfg: 0x000 (<invalid>), part: 0xc1e0, ver: 0x1)
log     Error: IR capture error at bit 4, saw 0x21 not 0x...3
log     Warn : Bypassing JTAG setup events due to errors
log     Warn : gdb services need one or more targets defined
```

Run 2: the same result as run 1.
