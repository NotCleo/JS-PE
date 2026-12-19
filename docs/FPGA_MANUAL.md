# FPGA manuals

Cleo's chip design, unchanged, runs on two Digilent boards. Each manual is complete on its own and written for someone who has never used an FPGA. The first test needs only the USB cable and a serial terminal (115200 baud, 8N1).

| Your board | Manual | Files |
|---|---|---|
| Digilent Arty A7-100T | [FPGA_MANUAL_ARTY_A7](FPGA_MANUAL_ARTY_A7.md) | `fpga/handover/arty_a7_100/` |
| Digilent Arty S7-25 | [FPGA_MANUAL_ARTY_S7](FPGA_MANUAL_ARTY_S7.md) | `fpga/handover/arty_s7_25/` |

Arty S7-25 with Linux and Vivado: [one-page quick start](../fpga/handover/arty_s7_25/QUICKSTART_ARTY_S7.md).

The files for one board do not work on the other, nor on the Arty A7-35T or S7-50. Build facts and checksums: [hand-over page](../fpga/handover/README.md). How the design is put on the FPGA: [fpga/README](../fpga/README.md).

Arty S7-25: run on a board, 11 functions confirmed ([results](FPGA_MANUAL_ARTY_S7.md#tested-on-a-board-arty-s7-25)). Arty A7-100T: not yet run on a board. Each manual ends with a results table to fill in.
