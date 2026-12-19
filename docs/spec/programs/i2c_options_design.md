# I2C options (PROTOCOL_MATRIX 10, items 7.1-7.9)

Program/host only. 50 MHz, default slot map. i2c_ctrl.s / i2c_tgt.s get `.if` options (default builds keep the same words); everything else is a new program. Rules used: UM10204 (3.1.5 ACK, 3.1.7 clock synchronisation, 3.1.8 arbitration, 3.1.9 stretching, 3.1.11 10-bit addressing, 3.1.13 general call, 3.1.15 START byte, 3.1.16 bus clear), SMBus (tTIMEOUT 25-35 ms, PEC = CRC-8 x^8+x^2+x+1, init 0, MSB first, over every byte of the message including the address bytes).

## Programs
| Item | Program (options) | Engines | Words (estimate; built) | Risk |
|---|---|---|---|---|
| 7.1 10-bit | controller: i2c_ctrl.s unchanged + host/i2c_layers.py; target: i2c_tgt.s `TEN=1` | 1 | +25; 53 total | selection must survive Sr and end at STOP / other address |
| 7.2 general call | send: host; target: i2c_tgt.s `GC=1` (default ignores) | 1 | +3; 34 total | 0x01 (START byte) must stay unacknowledged |
| 7.3 START byte | host only (step START, byte 0x01); targets unchanged | - | 0 | - |
| 7.4 arbitration + sync | i2c_mc.s (controller) + i2c_busw.s (bus state) | 2 | 75 + 35; 87 + 25 | call watcher timing; devices must hold SDA after SCL falls |
| 7.5 bus recovery | i2c_ctrl.s `RECOV=1` (step flag 0x10) | 1 | +25; 70 total | target that pulls SDA again during the STOP |
| 7.6 busy / stuck | i2c_busw.s (G4 busy, G5 timeout; evt 1 SCL low, 2 SDA low, 3 released); i2c_mc.s waits on G4 | 1 | 35; 25 | 16-bit timer at /256 |
| 7.7 SMBus PEC | i2c_pec.s (controller); i2c_tgt.s `PEC=1` (target) | 1 | 70, +25; 76, 72 total | one shared LFSR: one PEC user per chip |
| 7.8 EEPROM | i2c_eeprom.s + host/i2c_layers.py | 1 + SIZE words | 95; 98 | stretch while the page buffer is written |
| 7.9 register map | i2c_regs.s + host/i2c_layers.py | 1 + NREG words | 65; 56 | multi-byte values can tear |

## Methods
- 10-bit target: the first byte 11110 A9 A8 R/W is compared like a 7-bit address, the second with `cmp S, #imm8`. Signal flag GSEL (G3 on E0) = "selected": set after both bytes match with W, kept over Sr, cleared at STOP and by any other first byte. A read first byte is acknowledged only while selected.
- Bus state: a separate engine watches START / STOP (watchers) and the SCL low time (timer restarted by each SCL fall, prescale 256, one-shot TTO). It starts as busy; it declares free at STOP, or after both lines were high for the idle time (first time) / TTO (later). Reason for a second engine: the controller needs both condition cells for clock synchronisation and its deadline.
- Clock synchronisation: the high phase ends by our own tock; a call-mode watcher on "SCL low" (enabled only in high phases) drives SCL low in the clocks after another controller does, then returns to the tock wait.
- Arbitration: after the SCL-high sample, `jmis` (bus differs from the driven bit). A mismatch is a loss in a data bit of a write and in the ninth bit of a read (host flag READ); also SDA / SCL low before a repeated START and SDA low after a STOP. On loss both lines are released, evt 4, and steps are dropped until one flagged NEW.
- Recovery: SDA released; while SDA reads low, SCL pulses (at most 9); when SDA reads high a STOP is tried; if SDA is low again after it, pulsing goes on. evt 4 = free, evt 5 = still stuck; SCL stuck = evt 3.
- PEC: LFSR left form, POLY 0x07000000, so the CRC is LFSR[31:24]; `lfen` steps it with every shifted bit (the bus bit; ACK bits are sampled with `smp` or not shifted). A received PEC leaves residue 0. LFSR cleared at STOP.
- PEC target: the first bit of each received byte is shifted at the SCL fall (the clock before a repeated START or STOP must not enter the CRC).
- EEPROM: array and page buffer in chip memory below MEM_DATA; read bytes are fetched during the preceding acknowledge clock; data bytes go to the buffer, the array is written only after STOP (a repeated START discards them), then the address is not acknowledged for TWR (ACK polling). Current / random / sequential read, wrap at SIZE; page write wraps inside the page.
- Register map: first written byte = pointer; reads and writes auto-increment and wrap at NREG; registers below RO ignore bus writes; accepted writes are reported to the host as (register, value).

## Not covered
Hs mode, UFm; SMBus alert / ARP; target-side release on SMBus timeout (the watching engine reports it, the host restarts the target engine); a controller that is also an addressed target after losing arbitration; EEPROMs with two address bytes (more than 256 bytes needs host-backed storage).

## Test plan
ISS: sw/tests/test_i2c_family.py against reference models in sw/tests/models.py (I2cMultiController: clock sync, arbitration, SDA hold, bus-free detection) and new target models; 4 slot phases, UM10204 Fm / Sm checks on the bus, error and negative cases; max rates checked by data tests. RTL lockstep: test/test_i2c_family.py, one representative case per item. Registrations: test_bounds, test_sweep, test_rnd.

## Review fixes (2026-12-04, D304-D307)
- Events: every event of i2c_mc.s, i2c_pec.s, i2c_tgt.s `PEC=1` and the `RECOV=1` reports waits for a free host FIFO (`@htx`); the PEC target turns its START watcher off meanwhile. i2c_busw.s never stalls (flags are the state).
- PEC target: the CRC restarts at every write address (address byte shifted through the LFSR again, eight words: an unguarded loop has no static bound) and at a foreign address.
- A watcher abort between the flags and data byte of a step is masked (i2c_mc.s, i2c_pec.s `SMBT=1`), then the stuck flag is tested by level.
- `GSEL` = 3 - `ENG`; EEPROM / register map data region ends at `-D TOP`.
