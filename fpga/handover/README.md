# Hand-over: Cleo on an FPGA board

[Root README](../../README.md) · [fpga/](../README.md) · [FPGA_MANUAL](../../docs/FPGA_MANUAL.md)

Start with the manual of your board: [Arty A7-100T](../../docs/FPGA_MANUAL_ARTY_A7.md) or [Arty S7-25](../../docs/FPGA_MANUAL_ARTY_S7.md). It has the equipment list, loading, tests, pin table, troubleshooting and the results table. The first tests need only the board, its USB cable and a PC.

| Board | Status |
|---|---|
| Arty S7-25 | `cleo_arty_s7_25.bit` ran on one board at 50 MHz: a team member's report of 18 Dec, [Tested on a board](../../docs/FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25); no captures in the repo |
| Arty A7-100T | not run on a board; the synthesized netlist runs image 0 in Vivado's simulator (table below) |

Arty S7-25 with Linux and Vivado: the one-page [quick start](arty_s7_25/QUICKSTART_ARTY_S7.md) ([PDF](arty_s7_25/QUICKSTART_ARTY_S7.pdf)) has the two tests that need only the USB cable.

## Files

| File | Arty A7-100T | Arty S7-25 |
|---|---|---|
| Load over USB, gone at power-off | [cleo_arty_a7_100.bit](arty_a7_100/cleo_arty_a7_100.bit) | [cleo_arty_s7_25.bit](arty_s7_25/cleo_arty_s7_25.bit) |
| For the board's flash, loaded at every power-up | [cleo_arty_a7_100.bin](arty_a7_100/cleo_arty_a7_100.bin) | [cleo_arty_s7_25.bin](arty_s7_25/cleo_arty_s7_25.bin) |
| Checksums | [SHA256SUMS](arty_a7_100/SHA256SUMS) | [SHA256SUMS](arty_s7_25/SHA256SUMS) |
| Vivado's reports | [size](arty_a7_100/utilization.txt), [timing](arty_a7_100/timing_summary.txt) | [size](arty_s7_25/utilization.txt), [timing](arty_s7_25/timing_summary.txt) |

On a file's GitHub page press **Download raw file**; "Save link as" saves a web page. The files of one board do not work on the other, nor on the Arty A7-35T or S7-50.

Check the download: the number must equal the one in `SHA256SUMS`.

| System | Command |
|---|---|
| Linux | `sha256sum cleo_arty_a7_100.bit` |
| macOS | `shasum -a 256 cleo_arty_a7_100.bit` |
| Windows | `certutil -hashfile cleo_arty_a7_100.bit SHA256` |

[expected/](expected/) shows what a logic analyzer should record on either board, drawn from simulation: `load.svg` (program load) and `rom0_uart_echo.svg` to `rom3_pwm.svg` (the four images).

## Pins

`ui_in` are the chip's 8 inputs (socket JA), `uo_out` its 8 outputs (JB), `uio` its 8 pins that can be either (JC); JD is for the logic analyzer. The full table with the FPGA pins is in section 6 of each manual, the words are explained in its glossary.

## How these files were built (not needed to run them)

Chip RTL: `src/` as at tag rtl-freeze (2387fee), unchanged. Tool: Vivado 2023.2, `make -C fpga bit BOARD=<board>`.

| Item | arty_a7_100 | arty_s7_25 |
|---|---|---|
| Part | xc7a100tcsg324-1 | xc7s25csga324-1 |
| LUTs | 5 390 of 63 400 (8.5 %) | 5 389 of 14 600 (36.9 %) |
| Flip-flops | 2 820 of 126 800 (2.2 %) | 2 820 of 29 200 (9.7 %) |
| Block RAM tiles | 2 of 135 (1.5 %) | 2 of 45 (4.4 %) |
| DSP | 0 of 240 | 0 of 80 |
| Setup slack at 50 MHz / 40 MHz | 0.878 / 5.875 ns | 0.603 / 5.600 ns |
| Worst hold slack | 0.067 ns | 0.069 ns |
| Synthesized netlist runs image 0 in Vivado's simulator | 21 characters, 0 wrong | 21 characters, 0 wrong |

The wrapper simulation (6 tests: the four images and PC mode) is the same for both boards.
