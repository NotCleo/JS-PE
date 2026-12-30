# Memory map (program convention, D209)

The hardware has no fixed regions (ARCH 10). Programs that keep data the host or another engine reads or writes take it from one chip-wide map, so any set of programs that fits on the engines also fits in memory without collisions. Symbols: `docs/spec/programs/cleo_mem.inc` (`.include "cleo_mem.inc"`); a program claims its region with `.reserve` and the assembler rejects any other file's code, data or `.reserve` there (ISA 9).

## 512-word build (SRAM, shipped)

| Words | Symbol | Owner | Note |
|---|---|---|---|
| 0 … 421 | below `MEM_DATA` | code and `.word` tables of all programs | default `ORG`s as today; word 0 = reset PC (D109) |
| 422 … 454 | `MDIO_BOX`, `MDIO_BOX_N` | mdio_phy | words 0–31 = clause 22 registers (chip-written on a write, RP2350 rewrites for register semantics), 32 = clause 45 read word (RP2350-written); eth_design.md |
| 455 … 464 | `SWD_BOX`, `SWD_BOX_N` | swd_dp (engine 0 at 455, engine 1 at 460) | RDB_L, RDB_H (RP2350-written), ST (both), DL, DH (chip-written); debug_design.md |
| 465 … 474 | `USB_BUF`, `USB_BUF_N` | usb_ls or usb_hc (never in one image) | usb_ls: IN buffer 7, KEY0, BUFKEY, KEY1; usb_hc: token 3 + data 7; RP2350-written |
| 475 … 478 | `FAULT_W` + engine, `FAULT_N` | `-D FAULTS=1` variants | one fault word per engine (programs/fault_design.md) |
| 479 | `BR_MBOX` | bridge_i2c_uart | one-word mailbox |
| 480 … 511 | `BR_RING`, `BR_RING_N` | bridge_uart_spi | ring must end at 511: pointers 0x10000 − N … 0xFFFF wrap on overflow |

Rules: ETH and other feeder buffers (eth_tx.s `FBUF`, ARCH 2.8): per image, `.reserve`d below `MEM_DATA`, never a fixed region (eth_rtl_design 4). A new data region is added here and in `cleo_mem.inc` (directly below the lowest one, `MEM_DATA` moved down), never as a literal address in a program. Code must end below `MEM_DATA`; the `.reserve` check enforces it for every image that loads the region's owner.

Exception: two programs have default load addresses above `MEM_DATA`, and two more reach past it with an option. Alone in an image they are fine; next to an owner of the data region, move them with `-D`. The assembler rejects the overlap if the owner is in the image, but cannot see a host program that writes these words.

| Program | Default | Words used | Runs into | Move with |
|---|---|---|---|---|
| lpc.s | `ORG` 352, `ORG_CK` 496 | 352 … 487, 496 … 503 | `MDIO_BOX` to `BR_RING` | `-D lpc.s:ORG=278 -D lpc.s:ORG_CK=414`, or lower |
| maple.s | `ORG` 320 | 320 … 457 | `MDIO_BOX`, `SWD_BOX` | `-D maple.s:ORG=284`, or lower |
| uart_mon.s with `TS=1` or `TS=2` | `ORG` 400 | 400 … 430, or 400 … 449 | `MDIO_BOX` | `-D uart_mon.s:ORG=372`, or lower |
| spi_tgt.s with `FAULTS=1` | response table right behind its fault word | 476 … 483 | `FAULT_W` of engines 1 to 3, `BR_MBOX`, `BR_RING` | no option: the `table:` line must move in the source |

[scripts/scn_load.py](../../scripts/scn_load.py) `check` builds every program (112 in the submitted set) and 293 scenario images and accepts words above `MEM_DATA` only from these four programs, each alone in its image. It runs in `make check` and in CI.

## Per-image data regions

Not part of the fixed map: the region ends at `-D TOP` (default `MEM_DATA`) and its size follows the options. `.reserve` makes the assembler reject every other file's code or data inside it, so such an image moves code with `-D <file>:ORG=` and a second owner with `-D <file>:TOP=`.

| Words (defaults) | Options | Owner | Note |
|---|---|---|---|
| 158 … 421 | `TOP`, `SIZE`, `PAGE` | i2c_eeprom | array, then the page buffer ending at `TOP` − 1; i2c_tgt's default `ORG` 144 runs into it |
| 358 … 421 | `TOP`, `NREG` | i2c_regs | register map ending at `TOP` − 1 |
| 277 … 421 | `TOP`, `SIZE`, `PAGE` | spi_flash | array 277 … 404, mailbox 405, page buffer 406 … 421; the code (192 words, 208 with `DUAL`, `ORG` 0) stays below the array (`.assert`) |
| 294 … 421 | `TOP`, `NS`, `SW` | 10BASE-T RX ring (rx_ring.inc, eth_rx.md 6) | NS slots of SW words (status word first) ending at `TOP` − 1; the host writes ERXB/ERXS from the image labels and zeroes every status word before ERXCFG `en` |
| 320 … 383 | `TOP`, `ABITS`, `DW` | spi_mwt | array at the highest multiple of 2^`ABITS` that fits below `TOP` (`ABITS` 7: 256 … 383; 8: 0 … 255, code at `ORG` 256); host/spi_layers.py `mw_base` |

With the defaults the two collide (same top, both `ORG` 0). One image with both: `-D i2c_eeprom.s:SIZE=128 -D i2c_regs.s:ENG=1 -D i2c_regs.s:ORG=104 -D i2c_regs.s:TOP=286` (EEPROM 286 … 421, registers 222 … 285), plus a copy of one program with its `.pad` / `BIND01` lines moved to two other `uio` pads (each target owns its pads). A 256-byte EEPROM and a register map do not fit together.

## 128-word build (flop fallback)

Addresses alias modulo 128. usb_ls's 128-word build fills the memory and runs alone (buffer at `USB_BUF_FLOP` = 118…127). The other data programs (bridges, fault variants) are for the 512-word build.
