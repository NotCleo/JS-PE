# Coverage

Numbers only; as of `d1bf59d` (2026-12-02). Sources: formal/RESULTS.md (formal covers), `make cov` (Verilator 5.055 coverage of the 85 system tests and the 58 block tests, all passing; a point counts once over the four engine instances), [spec/protocol_tests.yaml](spec/protocol_tests.yaml) (PROTOCOL_MATRIX DONE rows -> tests), `make rnd` / `make rnd-rtl` (D283; section 3 includes the ten UART-layer generators, 200 seeds on 2026-12-03, and the seven I2C-option generators, 200 seeds on 2026-12-04). Checked by `scripts/doc_lint.py` (D284).

## 1. Blocks: cover points

| Block | Formal covers reached | Line | Branch | Expression | Toggle |
|---|---|---|---|---|---|
| jspe_alu | 36 | 27/27 | 76/76 | 68/68 | 852/852 |
| jspe_arb | 20 | 1/1 | 2/2 | 14/14 | 372/372 |
| jspe_engine | — | 0/0 | 8/8 | 37/37 | 852/852 |
| jspe_epins | 17 | 9/9 | 16/16 | 41/41 | 347/362 |
| jspe_feed | 20 | 7/7 | 14/14 | 33/33 | 250/250 |
| jspe_fifo | 10 | 7/7 | 10/10 | 24/25 | 146/146 |
| jspe_lfsr | 6 | 3/3 | 6/6 | 24/24 | 578/578 |
| jspe_link | 29 | 45/47 | 162/162 | 225/231 | 1476/1554 |
| jspe_mem | 2 | 0/0 | 0/0 | 0/0 | 88/88 |
| jspe_pins | 15 | 7/7 | 10/10 | 28/28 | 760/760 |
| jspe_seq | 83 | 38/38 | 90/90 | 380/380 | 982/984 |
| jspe_shift | 8 | 2/2 | 64/64 | 124/124 | 535/536 |
| jspe_sig | 5 | 4/4 | 0/0 | 2/2 | 198/198 |
| jspe_timer | 16 | 7/7 | 18/18 | 54/54 | 364/364 |
| tt_um_notcleo_jspe | 5 | 1/1 | 4/4 | 7/10 | 1587/1836 |
| Total | 272 | 158/160 | 480/480 | 1061/1071 | 9387/9732 |

## 2. Protocol modes: PROTOCOL_MATRIX DONE rows

| Section | DONE rows | With an ISS test | RTL test, every DONE item | RTL test, some items | No RTL test |
|---|---|---|---|---|---|
| 1. UART | 20 | 20 | 15 | 4 | 1 |
| 2. SPI | 14 | 14 | 11 | 3 | 0 |
| 3. I²C | 13 | 13 | 12 | 1 | 0 |
| 4. USB Low Speed | 13 | 13 | 7 | 5 | 1 |
| 5. 10BASE-T Ethernet | 5 | 5 | 4 | 1 | 0 |
| 6. JTAG (IEEE 1149.1) | 7 | 7 | 3 | 3 | 1 |
| 7. SWD (ADIv5/ADIv6) | 8 | 8 | 4 | 4 | 0 |
| 8. PS/2 | 7 | 7 | 4 | 1 | 2 |
| 9. CAN | 10 | 10 | 9 | 1 | 0 |
| Total | 97 | 97 | 69 | 23 | 5 |

## 3. Random regression (RND2)

| Level | Programs / tests | Seeds | Runs | Pass | Fail |
|---|---|---|---|---|---|
| ISS, every program | 64 | 200 | 12800 | 12800 | 0 |
| RTL lockstep, UART / SPI / I2C | 3 | 20 | 60 | 60 | 0 |
| Total | 67 | — | 12860 | 12860 | 0 |

## 4. Protocol mode rows outside the DONE mapping (P12, 2026-12-09)

Every row of PROTOCOL_MATRIX sections 1-9 with a DONE item is mapped to its tests in [spec/protocol_tests.yaml](spec/protocol_tests.yaml) (section 2). The other rows:

| Rows | Test |
|---|---|
| 2, Target response delay (PART: fixed, one register byte, then the table) | `sw/tests/test_spi.py::test_tgt_modes` (spi_tgt.s register byte then table) |
| 3, Spike filter (PART: the filter removes < 40 ns, the spec asks 50 ns) | `sw/tests/test_modes_cover.py` (i2c_tgt.s with `.filter` on SCL and SDA: 1-clk spikes suppressed; the same spikes break the unfiltered build) |
| 8 rows of sections 1-9 with no DONE or PART item (PROG, HOST, RTL, NO, VERIFY only) | none: nothing is claimed |

Sections 10 and 11: 90 DONE/PART rows of sections 10+ each name a program; every named program is run by a test in `sw/tests` (name search, checked by `scripts/doc_lint.py`). A name match shows the program is exercised, not that every option in the row is.
