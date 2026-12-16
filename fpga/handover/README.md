# Hand-over: Cleo on an FPGA board

Start with the manual of your board: [Arty A7-100T](../../docs/FPGA_MANUAL_ARTY_A7.md) or [Arty S7-25](../../docs/FPGA_MANUAL_ARTY_S7.md). It has the equipment list, loading, tests, pin table, troubleshooting and the results table. Not yet run on a board.

| File, in `<board>/` | Use |
|---|---|
| `cleo_<board>.bit` | load over USB, gone at power-off |
| `cleo_<board>.bin` | write to the board's flash, loaded at every power-up |
| `SHA256SUMS` | checksums: `sha256sum -c SHA256SUMS` in the folder (Windows: `certutil -hashfile <file> SHA256`) |
| `utilization.txt`, `timing_summary.txt` | Vivado's reports of this build |

`expected/` holds what the logic analyzer should show on either board, drawn from simulation.

## Build

Chip RTL: `src/` as at tag rtl-freeze (2387fee), unchanged. Tool: Vivado 2023.2, `make -C fpga bit BOARD=<board>`.

| Item | [arty_a7_100](arty_a7_100/) | arty_s7_25 |
|---|---|---|
| Part | xc7a100tcsg324-1 | xc7s25csga324-1 |
| LUTs | 5 390 of 63 400 (8.5 %) | not built; the A7 number is 36.9 % of 14 600 |
| Flip-flops | 2 820 of 126 800 (2.2 %) | not built; 9.7 % of 29 200 |
| Block RAM tiles | 2 of 135 (1.5 %) | not built; 4.4 % of 45 |
| DSP | 0 of 240 | not built; 0 of 80 |
| Setup slack at 50 MHz / 40 MHz | 0.878 / 5.875 ns | not built |
| Worst hold slack | 0.067 ns | not built |
| Synthesized netlist runs image 0 in Vivado's simulator | yes, 21 characters, 0 wrong | not run |

The wrapper simulation (6 tests, all four images and PC mode) is the same for both boards.
