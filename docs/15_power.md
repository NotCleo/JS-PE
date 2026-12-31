# Power

Power figures from simulated activity on the post-layout netlist, for whole workloads and per scenario, and the IR drop of the supply grid.

- The flow gives 10.86 mW at 50 MHz in the typical corner; nothing was measured on silicon.
- The first part is measured by the [power workflow](../.github/workflows/power.yaml); the last section is OpenROAD's analysis of the IR drop, by the [irdrop workflow](../.github/workflows/irdrop.yaml).

- [What a workload is, and how a figure is made](#what-a-workload-is-and-how-a-figure-is-made)
- [Three workloads (D453, D566)](#three-workloads-d453-d566)
- [Per scenario](#per-scenario)
- [Method](#method)
- [Scripts](#scripts)
- [Checks](#checks)
- [Limits](#limits)
- [IR drop (VERIF_PLAN 9)](#ir-drop-verif_plan-9)

## What a workload is, and how a figure is made

A chip uses power mostly when its signals change, so a power figure is only as good as the list of changes behind it.

- A workload is a recorded run: a program on the chip and its traffic on the pins, for example a UART that sends and receives while an SPI controller reads.
- The recording says how often every signal changed. This is the activity, and it goes into the power tool.
- Without a recording the tool assumes the same default activity everywhere. The flow's 10.86 mW is such a figure.

From a program to milliwatts:

1. The program runs in the simulator with a partner model, and every input of the chip is recorded, clock by clock.
2. The same inputs go into the final netlist: every standard cell of the layout, with its real connections. The outputs must equal those of the simulator in every clock, or the run fails.
3. During a window of 10 000 clocks, a change of any cell pin is written to a file with its time (VCD).
4. OpenSTA reads the netlist, the resistance and capacitance of every wire (SPEF), the clock, the power tables of the cells and the SRAM (liberty files), and the VCD.
5. It counts the changes of every pin and adds up the power of every cell. This is repeated for three corners: slow, typical and fast.

- The file format is VCD only. The shorter SAIF format, which holds counts without times, is not used.

What the tool adds up for each cell:

| Part | What it is | How it is computed | Typical corner, flow figure |
|---|---|---|---|
| Internal power | charge moved inside a cell when its<br>inputs or its output change, the<br>clock pin of a flip-flop included | energy per change from the<br>liberty file, times changes<br>per second | 8.95 mW |
| Switching power | charging the wire and the input pins<br>that a cell drives | half of capacitance times<br>voltage squared, times<br>changes per second | 1.86 mW |
| Leakage power | current through transistors that are<br>off | a fixed value per cell and<br>corner | 0.05 mW |

- Most of the internal power is the clock pins of the 2 573 flip-flops. They change twice in every clock, whatever the program does.

What is left out:

- Glitches: the simulation has no gate delays, so the short extra changes inside a clock do not appear.
- The pads, the Tiny Tapeout multiplexer and the board.
- Measured silicon: there is none yet.

## Three workloads (D453, D566)

- All corners, the program load and the [scenarios](#per-scenario): [power run 52238820059](https://github.com/NotCleo/JS-PE/actions/runs/52238820059).
- Netlist, PDK and tool versions: [notes](24_misc.md#counts-and-runs).

The flow's 10.86 mW uses OpenSTA's default switching activity, not a workload. Here the activity comes from gate-level simulation of three workloads.

| Workload (clock) | Slow, 1.08 V 125 °C | Typical, 1.20 V 25 °C | Fast, 1.32 V −40 °C |
|---|---|---|---|
| flow figure, default activity (50 MHz) | 8.63 mW | 10.86 mW | 13.50 mW |
| idle: out of reset, link synchronised, no<br>program running (50 MHz) | 8.72 mW | 10.78 mW | 13.39 mW |
| program load: UART TX and RX programs over the<br>host link at 4 clocks per bit (50 MHz) | 8.74 mW | 10.83 mW | 13.45 mW |
| busy: UART TX + RX at 1 Mbaud and SPI controller<br>at 6.25 MHz, three engines (50 MHz) | 9.11 mW | 11.32 mW | 14.07 mW |
| Ethernet: 10BASE-T reception into the RX ring<br>(40 MHz) | 7.08 mW | 8.76 mW | 10.90 mW |

Against the flow's 10.86 mW, idle is 0.7 % lower and busy 4.2 % higher; the Ethernet row has another clock.

Typical corner, by group (mW):

| Scenario | Registers | Logic | Clock tree | SRAM | Leakage (in the groups) |
|---|---|---|---|---|---|
| flow figure | 6.960 | 0.278 | 3.575 | 0.048 | 0.047 |
| idle | 7.166 | 0.026 | 3.575 | 0.015 | 0.047 |
| busy | 7.213 | 0.408 | 3.575 | 0.124 | 0.047 |
| Ethernet, 40 MHz | 5.765 | 0.104 | 2.868 | 0.023 | 0.047 |

- The flow figure is representative but not an upper bound: the busy case is 0.46 mW higher.
- Power hardly depends on the workload. Clock tree and register clock pins are over 95 % of it, because there is no clock gating (a project rule); idle costs 95 % of busy.
- SRAM: the busy case reads it in 11.1 % of the clocks.
- A program mix that reads it in every clock would add about 0.85 mW (19.57 pJ per read from the liberty file × 50 MHz = 0.98 mW instead of 0.12); this is a calculation, not a run.

<!-- per scenario: written by scripts/pwr_doc.py -->

## Per scenario

- Gate level, [power run 52238820059](https://github.com/NotCleo/JS-PE/actions/runs/52238820059): 55 scenario workloads (+1 load workload, 8 check runs) stand for the 286 scenarios of [timing 5](06_timing.md#5-cycle-counts-per-scenario) that have a recorded run.
- At 50 MHz the typical corner lies between 10.79 mW (`i2c-tgt-400k`) and 11.27 mW (`lpc`).

### Brief: UART

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `uart-tx-8n1-1m` | 8.71 mW | 10.80 mW | 13.41 mW |
| `uart-rx-8n1-1m` | 8.73 mW | 10.82 mW | 13.43 mW |
| `uart-tx-8n1-115200` | 8.71 mW | 10.79 mW | 13.40 mW |
| `modbus-rtu` | 8.76 mW | 10.86 mW | 13.49 mW |
| `uart-maj-even` | 8.94 mW | 11.07 mW | 13.75 mW |

### Brief: SPI

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `spi-ctrl-mode0` | 9.00 mW | 11.17 mW | 13.88 mW |
| `spi-tgt-mode0` | 8.71 mW | 10.80 mW | 13.40 mW |
| `spi-tgt-cshi` | 8.74 mW | 10.83 mW | 13.45 mW |
| `spi-mon-mode0` | 8.74 mW | 10.82 mW | 13.44 mW |
| `microwire-93c46` | 8.88 mW | 11.01 mW | 13.68 mW |
| `microwire-tgt` | 9.10 mW | 11.27 mW | 14.00 mW |
| `spi-word-24` | 8.73 mW | 10.81 mW | 13.42 mW |
| `spi-dual-read` | 8.96 mW | 11.12 mW | 13.81 mW |
| `qspi-read` | 9.03 mW | 11.19 mW | 13.90 mW |
| `spi-hd-mode2` | 8.91 mW | 11.06 mW | 13.74 mW |
| `spi-chain` | 8.82 mW | 10.92 mW | 13.57 mW |
| `ti-ssi-tgt` | 8.81 mW | 10.92 mW | 13.56 mW |
| `spi-word-32` | 8.80 mW | 10.90 mW | 13.54 mW |
| `ti-ssi-ctrl-wl16` | 8.99 mW | 11.15 mW | 13.86 mW |
| `spi-ctrl-ncs2` | 8.92 mW | 11.07 mW | 13.75 mW |
| `spi-ctrl-wl16` | 8.92 mW | 11.06 mW | 13.74 mW |

### Brief: I2C

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `i2c-ctrl-400k` | 8.86 mW | 10.98 mW | 13.64 mW |
| `i2c-tgt-400k` | 8.71 mW | 10.79 mW | 13.40 mW |
| `i2c-mc-400k` | 8.83 mW | 10.94 mW | 13.59 mW |

### Others: CAN

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `can-2a-500k` | 8.88 mW | 11.02 mW | 13.69 mW |
| `can-xcvr` | 8.96 mW | 11.10 mW | 13.80 mW |

### Stretch: USB low speed

Clock 48 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `usb-dev-in` | 8.66 mW | 10.74 mW | 13.35 mW |
| `usb-host-out` | 8.89 mW | 11.03 mW | 13.72 mW |
| `usb-sniff` | 8.42 mW | 10.44 mW | 12.96 mW |
| `usb-dev-setup` | 8.56 mW | 10.62 mW | 13.20 mW |

### Stretch: 10BASE-T Ethernet (and its management bits)

Clock 50 MHz unless the row says otherwise.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `eth-tx-40m` (40 MHz) | 7.14 mW | 8.86 mW | 11.03 mW |
| `eth-tx-20m` (20 MHz) | 3.58 mW | 4.44 mW | 5.58 mW |
| `mii-tx` | 8.85 mW | 10.97 mW | 13.62 mW |
| `mdio-phy-c45` | 8.86 mW | 10.99 mW | 13.65 mW |
| `crc32` | 8.97 mW | 11.12 mW | 13.82 mW |
| `mdio-phy-c22` | 8.94 mW | 11.09 mW | 13.78 mW |
| `mdio-ctrl-c45` | 8.82 mW | 10.94 mW | 13.58 mW |

### Others: Debug and programming

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `swo-nrz` | 8.77 mW | 10.87 mW | 13.50 mW |
| `swim-high` | 8.91 mW | 11.04 mW | 13.72 mW |
| `jtag-tap` | 8.77 mW | 10.86 mW | 13.48 mW |
| `swd-host` | 8.95 mW | 11.10 mW | 13.80 mW |
| `jtag-ctrl-4m17` | 8.87 mW | 11.01 mW | 13.67 mW |

### Others: Pulse, LED and motor

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `apa102` | 8.90 mW | 11.03 mW | 13.70 mW |

### Others: Other buses and links

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `spdif-tx-32000` | 8.82 mW | 10.92 mW | 13.56 mW |
| `spdif-tx-44100` | 8.86 mW | 10.97 mW | 13.62 mW |
| `spw-rx` | 8.82 mW | 10.92 mW | 13.56 mW |
| `spw-tx-25m` | 8.88 mW | 11.02 mW | 13.69 mW |

### Others: Flexibility trial (drawn 17 Dec 2026)

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `tdm` | 8.81 mW | 10.90 mW | 13.54 mW |
| `lpc` | 9.09 mW | 11.27 mW | 14.01 mW |

### Several engines at once

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `multi-can-uart` | 8.97 mW | 11.14 mW | 13.85 mW |
| `multi-meter-freq` | 8.90 mW | 11.01 mW | 13.67 mW |
| `multi-mdio-pair` | 8.91 mW | 11.07 mW | 13.75 mW |
| `multi-swd-pair` | 8.84 mW | 10.96 mW | 13.62 mW |

### Brief: Bridges (UART / SPI / I2C)

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `bridge-uart-spi-14` | 9.04 mW | 11.21 mW | 13.93 mW |

### Others: Manchester

Clock 50 MHz.

| Workload | Slow | Typical | Fast |
|---|---|---|---|
| `manch-802.3` | 8.80 mW | 10.91 mW | 13.55 mW |

### What each workload stands for

Scenarios with similar activity share a workload: pad edges, instructions and memory reads within 200 per 10 000 clocks, or within 25 % of the workload's value where that is more; host bytes count as 5; same clock ([activity.csv](scenarios/activity.csv), measured on the ISS).

| Workload | Also stands for |
|---|---|
| `uart-tx-8n1-1m` | `dman-tx-one0`, `multi-uart-mon`, `multi-uart-echo`, `dman-tx-one1` |
| `uart-rx-8n1-1m` | `multidrop-rx`, `dmx512`, `updi-225k`, `i2c-ctrl-100k`, `i2c-mc-100k`, `smbus-pec-100k`,<br>`dshot150`, `hx711`, `sent-tx-3us`, `j1850-pwm`, `uart-hd-1m`, `fault-uart-tx`,<br>`stepdir-pre1`, `dman-rx-one0`, `ssi-enc-ctrl`, `i2c-mon-400k`, `uart-tx-9bit`, `uart-tx-even`,<br>`uart-tx-odd`, `uart-tx-mark`, `uart-tx-space`, `uart-tx-stop1.5`, `uart-tx-stop2`, `uart-tx-inv`,<br>`uart-tx-msb`, `uart-rx-9bit`, `uart-rx-even`, `uart-rx-odd`, `uart-rx-mark`, `uart-rx-space`,<br>`uart-rx-stop2`, `uart-rx-8n1-921600`, `uart-rx-inv`, `uart-rx-msb`, `rs485-tx`, `dman-rx-one1`,<br>`uart-rx-7bit`, `uart-rx-6bit`, `uart-rx-5bit`, `quad-gen`, `uart-rx-rts`, `uart-mon-ts1`,<br>`uart-mon-ts2`, `spi-mon-ts` |
| `spi-ctrl-mode0` | `spi-ctrl-ncs4` |
| `spi-tgt-mode0` | `swd-dp`, `spi-tgt-mode1`, `spi-tgt-mode3`, `spi-tgt-mode2`, `spi-3wt`, `spi-3wt-nsm`, `spi-flash-dual` |
| `i2c-ctrl-400k` | `i2c-ctrl-10bit`, `ws2812`, `sk6812`, `multi-listen-uart`, `i2c-ctrl-stretch`, `multi-i2c-pair` |
| `i2c-tgt-400k` | `sd-spi`, `i2c-tgt-gc`, `i2c-tgt-pec`, `i2c-regs`, `swd-dp-mdrop`, `hx711-dev`,<br>`bridge-i2c-uart-50`, `i2c-tgt-ten`, `ti-ssi-tgt-rx`, `fault-i2c-tgt`, `i2c-eeprom`, `spi-ctrl-1m`,<br>`swo-man`, `swo-man-pol` |
| `can-2a-500k` | `can-2b-500k`, `can-1m`, `can-sjw`, `can-triple`, `dshot600`, `fault-can` |
| `usb-dev-in` | `usb-dev-opts`, `usb-host-in` |
| `eth-tx-40m` | `arp-udp-tx` |
| `uart-tx-8n1-115200` | `uart-tx-8n1-300`, `uart-tx-cts`, `uart-rx-8n1-115200`, `autobaud-9600`,<br>`autobaud-115200`, `uart-mon-ts0`, `uart-gap-modbus`, `uart-brk`, `uart-brk-even`, `irda-tx-9600`,<br>`irda-rx-9600`, `irda-tx-115200`, `irda-rx-115200`, `lin-resp-19200`, `lin-resp-125000`, `lin-ctrl`,<br>`sdi12-1200`, `midi`, `sbus`, `i2c-tgt-100k`, `i2c-mon-100k`, `bridge-uart-spi-434`, `eth-nlp`, `eth-lp-rx`,<br>`ps2-dev`, `ps2-host`, `meter-pre0`, `meter-pre1`, `meter-ext`, `freq`, `nec-rx`, `pwm-50k`, `servo`, `ppm`,<br>`stepdir-pre2`, `ir-tx-36k`, `ir-tx-38k`, `ir-tx-40k`, `ir-rx-nec`, `ir-rx-rc5`, `ir-rx-rc6`, `ir-rx-sony`,<br>`hcsr04`, `hcsr04-dev`, `onewire-std`, `onewire-od`, `onewire-dev`, `dht22`, `dht22-dev`, `ssi-enc-dev`,<br>`sent-rx-3us`, `sent-rx-90us`, `sent-tx-90us`, `psi5-tx-125k`, `psi5-rx-125k`, `psi5-tx-189k`,<br>`psi5-rx-189k`, `wiegand-tx`, `wiegand-rx`, `dali`, `dali-gear`, `cec-init`, `cec-fol`, `j1850-vpw`,<br>`tm1637`, `irig-tx`, `irig-rx`, `ltc-tx-24`, `ltc-rx-24`, `ltc-tx-25`, `ltc-rx-25`, `ltc-tx-30`,<br>`ltc-rx-30`, `ltc-tx-30df`, `ltc-rx-30df`, `em4100`, `em4100-inv`, `qi`, `multi-ps2-pair`, `multi-lp-crc`,<br>`iso7816-direct`, `iso7816-inverse`, `uart-tx-8n1-921600`, `uart-tx-5bit`,<br>`uart-tx-6bit`, `uart-tx-7bit`, `eth-flp`, `psi5-tx-sync`, `uart-gap-idle` |
| `modbus-rtu` | `profibus`, `spi-flash`, `can-listen`, `can-fd-listen`, `dshot300`, `autobaud-1000000`, `quad-dec` |
| `spi-tgt-cshi` | `i2s-tx`, `microwire-nsm` |
| `spi-mon-mode0` | `spi-mon-mode1`, `spi-mon-mode2`, `spi-mon-mode3` |
| `microwire-93c46` | `bridge-uart-spi-50` |
| `microwire-tgt` | itself only |
| `spi-word-24` | itself only |
| `i2c-mc-400k` | `smbus-pec-400k`, `bridge-i2c-uart-434`, `maple`, `swim-low`, `multi-jtag-pair`, `i2c-ctrl-recov` |
| `usb-host-out` | `usb-host-setup` |
| `usb-sniff` | itself only |
| `eth-tx-20m` | itself only |
| `mii-tx` | itself only |
| `mdio-phy-c45` | itself only |
| `can-xcvr` | `can-legacy` |
| `swo-nrz` | `spi-ctrl-mode2`, `spi-ctrl-lsb` |
| `swim-high` | `multi-i2c-mon` |
| `apa102` | itself only |
| `spdif-tx-32000` | `spdif-rx-32000` |
| `spdif-tx-44100` | `spdif-rx-44100`, `spdif-tx-48000`, `spdif-rx-48000`, `multi-uart-spi`, `multi-spi-pair-mon` |
| `tdm` | `i2s-duplex`, `spw-tx-10m` |
| `lpc` | itself only |
| `multi-can-uart` | `multi-can2b-uart` |
| `multi-meter-freq` | `stepdir-pre0` |
| `multi-mdio-pair` | itself only |
| `spw-rx` | itself only |
| `crc32` | itself only |
| `mdio-phy-c22` | itself only |
| `bridge-uart-spi-14` | itself only |
| `multi-swd-pair` | `i2c-mon-1000k` |
| `jtag-tap` | `multi-c2-full`, `fault-spi-tgt` |
| `swd-host` | itself only |
| `usb-dev-setup` | `usb-dev-out` |
| `spi-dual-read` | `spi-hd-ta2`, `ti-ssi-ctrl-wl8` |
| `jtag-ctrl-4m17` | `jtag-ctrl-6m25` |
| `qspi-read` | `swd-host-8m3` |
| `spw-tx-25m` | itself only |
| `uart-maj-even` | `uart-maj-500k` |
| `mdio-ctrl-c45` | `mdio-ctrl-c22` |
| `manch-802.3` | `manch-inv`, `manch-cvchk`, `spi-ctrl-5m`, `spi-ctrl-wl4`, `uart-rx-8n1-3m`, `uart-tx-8n1-4m5` |
| `spi-hd-mode2` | `spi-hd-mode1`, `spi-hd-mode0`, `spi-hd-mode3` |
| `spi-chain` | itself only |
| `ti-ssi-tgt` | itself only |
| `spi-word-32` | `spi-ctrl-mode3` |
| `ti-ssi-ctrl-wl16` | `spi-ctrl-mode1` |
| `spi-ctrl-ncs2` | `spi-ctrl-cshi` |
| `spi-ctrl-wl16` | `max7219` |

What the sharing costs: the eight scenarios farthest from their workload were run as well.

| Scenario | Own run, typical | Its workload, typical | Difference |
|---|---|---|---|
| `spi-ctrl-wl4` | 10.85 mW | 10.91 mW (`manch-802.3`) | +0.6 % |
| `spi-ctrl-mode2` | 10.86 mW | 10.87 mW (`swo-nrz`) | +0.1 % |
| `spi-ctrl-lsb` | 10.86 mW | 10.87 mW (`swo-nrz`) | +0.1 % |
| `multi-uart-spi` | 10.98 mW | 10.97 mW (`spdif-tx-44100`) | -0.1 % |
| `ti-ssi-ctrl-wl8` | 11.15 mW | 11.12 mW (`spi-dual-read`) | -0.3 % |
| `multi-jtag-pair` | 10.90 mW | 10.94 mW (`i2c-mc-400k`) | +0.3 % |
| `i2s-tx` | 10.91 mW | 10.83 mW (`spi-tgt-cshi`) | -0.7 % |
| `bridge-uart-spi-50` | 11.04 mW | 11.01 mW (`microwire-93c46`) | -0.2 % |

Largest difference: 0.7 %.

<!-- end of per scenario -->

## Method

1. [test/power_gl.py](../test/power_gl.py) runs each workload on the netlist with the instruction-set simulator in lockstep, so the activity belongs to correct operation.
   - Program load is outside the window. Windows: 10 000 clocks (idle, busy), 9 529 clocks = two 126-byte frames (Ethernet).
   - In the busy window the SPI moves 99 words and the UART 20 characters each way.
2. tb.v writes a VCD of every cell pin; OpenSTA reads netlist, SPEF, the flow's SDC, liberty files and the VCD ([scripts/power.tcl](../scripts/power.tcl)).
3. Scenarios ([design note](spec/power_matrix_design.md)): the ISS runs the scenario's test with the program and every host byte sent over the host link.
   - [test/power_replay.py](../test/power_replay.py) puts the same inputs on the netlist and compares all 24 outputs with the ISS on every clock.
   - The window is 10 000 clocks from the first traffic, or the whole run if it is shorter ([activity.csv](scenarios/activity.csv) has the lengths).
4. CI: [power.yaml](../.github/workflows/power.yaml).

## Scripts

| Name | What it does |
|---|---|
| [power.yaml](../.github/workflows/power.yaml) | the CI workflow that runs all of the steps below |
| [power-setup](../.github/actions/power-setup/action.yml) | fetches the netlist, wire data and clock of the sign-off run, and the PDK |
| [power_gl.py](../test/power_gl.py) | the first three workloads on the netlist, with the simulator in lockstep |
| [power_scn.py](../scripts/power_scn.py) | the scenario workloads: records them, groups scenarios that act alike, replays them, makes the<br>table |
| [pwr_rec.py](../scripts/pwr_rec.py) | records the pins of a scenario's test, with all host traffic on the real link |
| [pwr_calls.py](../scripts/pwr_calls.py) | longer traffic for scenarios whose own test is too short |
| [power_replay.py](../test/power_replay.py) | puts a recording on the netlist and compares all outputs |
| [tb.v](../test/tb.v) | the test bench; writes the VCD while the window is open |
| [vcd_window.py](../scripts/vcd_window.py) | cuts the VCD to the window |
| [gds_file.py](../scripts/gds_file.py) | downloads single files of a layout run |
| [power_sta.sh](../scripts/power_sta.sh) | starts OpenSTA once for each corner |
| [power.tcl](../scripts/power.tcl) | the OpenSTA commands: read everything, check the coverage, report the power |
| [power_table.py](../scripts/power_table.py) | the table of the first workloads; fails if the flow's own figure does not come back |
| [pwr_doc.py](../scripts/pwr_doc.py) | puts the results per scenario into this page |

## Checks
- Without a VCD the same script returns the flow's 8.627 and 10.861 mW (the job fails above 1 % difference).
- VCD activity reaches 102 866 of 102 866 pins in every scenario (the job fails below 99 %). The first run passed with only the 43 ports annotated; its numbers were discarded and this check added.
- SRAM by hand: idle 0.3077 pJ × 50 MHz = 15.4 µW, reported 15.5; busy 1 111 reads in 10 000 clocks on the RTL = 122.4 µW plus address pins, reported 124.5.

## Limits
- Zero-delay simulation: glitches are not counted, so logic power (at most 0.41 mW here) is a lower bound.
- Nominal parasitics only. Output load is the SDC's 6 fF per pin: the Tiny Tapeout multiplexer, pads and board are not included.
- Fast corner: the SRAM's liberty file is for −55 °C, the cells' for −40 °C (the PDK has no common one).
- Traffic is that of the tests, at their data and gaps; a scenario with a short window is one or a few transactions.
- Of the 303 scenarios, 286 have a workload here. The other 17 are start-up, load and idle cases, covered by the program load and idle rows, and the hardwired Ethernet receiver, covered by the Ethernet row.
- Simulation, not silicon.

## IR drop (VERIF_PLAN 9)

OpenROAD's power-grid analysis (PSM) of the final layout, [gds run 52238805297](https://github.com/NotCleo/JS-PE/actions/runs/52238805297). It replaces the hand estimate of D061.

| Tile fed by | VPWR | VGND | both at one cell | of 1.2 V |
|---|---|---|---|---|
| every stripe node ideal (the flow's own check) | 0.383 mV | 0.285 mV | 0.585 mV | 0.05 % |
| stripes fed at one die edge only | 5.909 mV | 4.983 mV | 10.831 mV | 0.90 % |
| **TopMetal1 straps as on the chip** | 0.805 mV | 0.595 mV | 1.371 mV | 0.11 % |

- The limit is 5 % per net (60 mV). Every case passes, also the edge case with both nets added.
- The drop grows in proportion to the current. The table is for 9.05 mA (10.86 mW at 1.2 V, the flow's typical corner and default activity).
- The largest current of all recorded workloads on this page is 10.66 mA (14.07 mW at 1.32 V, fast corner). That is 1.18 times as much: 0.95 mV on VPWR, 1.61 mV for both nets.
- The first row equals the figures in the flow's report, so the tool, the layout and the power are the same as there. The command fails if they differ by more than 1 %.

### Where the tile is fed

The tile has no supply pads of its own. Tiny Tapeout's multiplexer draws straps on TopMetal1 across it and joins them to our Metal4 stripes. The positions come from its source ([tt-multiplexer 7c96bba](https://github.com/TinyTapeout/tt-multiplexer/tree/7c96bba11fcc9f0926e276c397cb2293961ed35d), `ol2/tt_top/odb_route.py` and `build.py`), for a gated tile of 8x4. They are the same for its three die sizes in this process.

| Net | Straps | Width | Centre above the lower tile edge | Ideal source in the analysis |
|---|---|---|---|---|
| VPWR | 8 | 27 µm | 77.49 µm, then every 79.38 µm | left end of each strap, where the power gate is |
| VGND | 9 | 12 µm | 37.80 µm, then every 79.38 µm | both ends of each strap, where it enters the tile |

- The straps cross 26 VPWR and 42 VGND stripes. Each crossing has two columns of via cuts, 0.84 µm apart.
- The edge case has one source at the lower end of each stripe. No strap helps there, so it is the worst way to feed this grid.

### Inputs
- Layout, nominal parasitics and clock constraints of the run, read by range request; liberty files at 1.2 V and 25 °C.
- Resistances from the technology file: Metal4 0.103 Ω/□, TopMetal1 0.021 Ω/□, Metal1 0.135 Ω/□, 4 Ω for a cut between Metal4 and TopMetal1, 20 Ω for the lower cuts.
- The current of each cell comes from OpenROAD's power report of the same layout. The SRAM is one block with its current at its supply pins.

### Run it
```sh
make gl-fetch RUN=52238805297   # the PDK of the run
make ir-drop RUN=52238805297    # needs Docker and gh
```
- [ir_drop.sh](../scripts/ir_drop.sh) fetches the files and starts OpenROAD once for each net, [ir_drop.tcl](../scripts/ir_drop.tcl) holds the three cases, [ir_table.py](../scripts/ir_table.py) makes the table.
- CI: [irdrop.yaml](../.github/workflows/irdrop.yaml).

### What it leaves out
- The power gate, the chip's own supply grid, pads, bond wires and the board. The tile leaves 59 mV of the 60 mV to them, or 6.5 Ω in series at 9.05 mA.
- Everything that changes with time: no di/dt, no decoupling. The current is an average with default activity, not that of a recorded workload.
- The SRAM's internal grid.
- Resistances are the typical values of the technology file. With 30 % more, the largest drop on one net is 1.05 mV.
- Simulation, not silicon.

The hand estimate had 4.9 to 6.2 mV per net for stripes fed at one edge. The tool gives 5.9 mV for the same case.
