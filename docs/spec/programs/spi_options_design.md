# SPI options (PROTOCOL_MATRIX 10, items 8.1-8.9)

Program/host only. 50 MHz, default slot map. spi_ctrl.s / spi_tgt.s get `.if` options (default builds keep the same words); everything else is a new program. Rules used: Motorola SPI modes; Microwire as the 93C46-class EEPROM data sheets and the National Microwire frame (8-bit control, one wait clock, 4-16 data bits); TI synchronous serial frame format (frame-sync pulse one clock before the MSB, launch on the rising edge, latch on the falling edge); JEDEC serial-flash command set (9F, 03, 0B, 05, 06, 04, 02, 20, 3B).

## Programs
| Item | Program (options) | Engines | Method |
|---|---|---|---|
| 8.1 3-wire | spi_hd.s (controller: write words, release, read words); spi_3wt.s (register target) | 1 | SDIO is driven and sampled on one pad |
| 8.2 Microwire | spi_mw.s (93C46-class controller; `NSM=1` National frame); spi_mwt.s (93C46 emulation, x16 / x8) | 1 | DO sampled at the falling edge, so one loop serves both DO launch conventions |
| 8.3 TI SSI | spi_ssi.s (controller); spi_ssit.s (slave; `TX=0` receiver only) | 1 | the controller loops WL-1 bits and sends the LSB (with the next frame sync) by hand |
| 8.4 multi-CS | spi_ctrl.s `NCS=2` (push-pull) or `NCS=4` (open-drain pairs, pull-ups) | 1 | CS number in front of each transfer |
| 8.5 daisy chain | controller: spi_ctrl.s unchanged + host/spi_layers.py; device: spi_chain.s | 1 | the shift register is the chain delay |
| 8.6 24/32 bits | controller: spi_ctrl.s unchanged (2 x 12 / 2 x 16 or 3 x 8 with CS held); target: spi_wtgt.s | 1 | two shifter halves |
| 8.7 active-high CS | spi_ctrl.s / spi_tgt.s / spi_hd.s `CSHI=1` | - | pad invert / binding invert |
| 8.8 dual | spi_hd.s `DUAL=1` (dual write, dual read) + spi_dsmp.s (second line on a second engine); target side in 8.9 | 1 (write) / 2 (read) | one shifter samples one line, so a dual read needs two engines; the host interleaves |
| 8.9 SPI flash | spi_flash.s (bus engine + writer engine), `DUAL=1` for 3B | 2 | contents in chip memory; the writer engine programs / erases and holds WIP while the bus engine keeps answering 05 |

## Methods
- Half duplex: the controller releases the shared line after the sampling edge of the last written bit and before the next clock edge (program order), so the two ends never drive together at any rate.
- Multi-CS: `NCS=4` hangs two uio pads on one logical pin (one inverted, both open-drain): `0` selects one, `1` the other, `z` neither.
- Microwire: command word (start bit, opcode, address) and data words are separate shifter words; the DO bits seen during the command come back as one byte (bit 0 = the dummy zero of a read); ready/busy is polled with a bounded wait.
- TI SSI: SCK is stretched low before the LSB and before the next MSB (the frame stays WL clocks; back-to-back frames add no clock).
- Flash: opcode decided as late as the protocol allows (05 / 9F after the command byte, writes after the first address byte, reads after the second); a page buffer prefilled with FF makes the page program a plain AND with wrap; WIP and WEL are the signal flags G0 / G1; contents are loaded and read back by the host (no host-backed storage: a host round trip is far longer than one dummy byte).

## Not covered
Quad / octal / DDR (RTL); host-backed flash contents; flash with more than 256 bytes (one address byte used); TI SSI LSB first; frame-sync lengths other than one clock; emulated National Microwire device.

## Test plan
ISS: sw/tests/test_spi_family.py against reference models in sw/tests/spi_models.py (written from the rules above, independent of the programs): at least two configurations per program, several slot phases, error and negative cases, max rates by data tests. RTL lockstep: test/test_spi_family.py, one representative case per item. Registrations: test_bounds, test_sweep, test_rnd.
