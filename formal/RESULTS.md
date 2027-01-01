# Formal results

Environment assumptions and where they are discharged (assume-guarantee):
- seq: `gnt` = `req` ∧ own slot of a constant map (jspe_arb, proven); the engine owns ≥ 1 slot (ARCH 2.2).
- seq: EXEC only to a stopped engine without a pending injection; RUN/STEP never while one is pending; at most one pulse kind per clock (HOSTIF 9, D077, D107), discharged by link a_exec, a_rsx, a_one (k-induction with the host bit stream free, so they hold for any host behaviour: no host rule needed).
- link: host bit stream free; engine side only as proven without the link env (seq a_run_up, a_xm_up) and arb a_hgnt (`h_gnt` ⇒ `h_req`); tasks cover and bmc cut the receiver to bytes at most every other clock and free the transmitter's busy flag (proofs keep the real receiver and transmitter).
  - Reply escapes are uninterrupted only under the HOSTIF 3 host rule (one reply at a time): by D085 a new reply drops an owed reply code, which a_esc exempts; notice, stream and event escapes have no exception.
- pins: none, every input free (reset in step 0 only).
- eth_rx: RXD samples, grants and host writes free; at most one host register write per clock (`erx_we` one-hot: link a_erx); the read word granted at symbolic A is D (memory). prove keeps the real decoder (a_one, a_dat prove its contract); prove_cut and cover cut the two decoder steps to free outputs under that contract (frames reachable in < 60 clocks; mutants run on prove_cut).
- epins: none, every input free (reset in step 0 only). Top level: only jspe_link drives `pad_we`/`pad_idx`/`pad_wdata` (no engine path to a PAD register).
- fifo: none except flush (= engine reset, top `eng_rst`) in step 0; W = 8 and 9 (results listed per task).
- top: arbitrary initial state (no initial value assumed for any design flop, so a reset value reached is X-free);
  - prove/cover cut every block but the pins and the top glue to free outputs, so a_rst and a_safe hold for any link, engine, FIFO and memory behaviour (the host's "PAD write with en = 1" is an enabling `pad_we`, tied to the WRREG bytes by link a_reg);
  - idle: whole chip minus the memory, reset 3 clk, then H_RX high, bmc 40. After the host enables a pad or requests data, outputs carry program/link data, undefined only if the program or host reads undefined registers or memory (ARCH 9.1, by design).
- timer: none, every input free (instruction, fire, operand, register writes, pin edges; reset in step 0 only); a_lat checks the ARCH 7 timing formula for pre = 0 with a symbolic start value; a_drift / a_ideal (I-14) check every prescaler and fraction against a ghost ideal time W (P, FRAC and C writes allowed at any time; tracking ends at reset, tstop, a one-shot tick or a prescaler change).
- shift: none, every input free (reset in step 0 only); an S register or ld write-back in the clock of a shift (not possible in the engine) follows the RTL priority (D118).
- sig: none, every input free incl. any bits on the engine request buses (the engines send one-hot requests from sset/sclr; any pattern is checked).
- feed: every input free (register strobes and data, link request/write, grant, FIFO levels; reset in step 0 and at any time); memory = one symbolic word D at a symbolic address A, returned the clock after its grant (jspe_mem/SRAM read latency, ARCH 2.3, the same rule the link's RDMEM relies on; not proven here). Top wiring: `gnt` = arbiter `h_gnt`, the feeder takes it only with its own `req` (which implies no link request, a_host).
- lfsr: none, every input free incl. configuration indices 5-7; LFSR and POLY are not compared in a clock after a reset clock (ARCH 9.1: not reset, undefined until written).
- alu: none, every input free (registers R0-R2 any initial value); the checks hold in clocks with at most one of fire / ld_done / st_done, a done strobe only with its ld / st in IR and no fire on an undefined word; the other clocks do not occur (seq: fire = arm ∧ ¬undef, armed ⇒ ¬mo_v, h_mo, h_fl).
- mem: none, every input free; the property is the ARCH 2.3 contract at one symbolic address (flop build 7 bits, aliasing; SRAM build 9 bits). SRAM build: jspe_mem with formal/fv_sram.v = the PDK wrapper's core instance (test/ihp_sram core model) without its specify block; the macro itself is not proven, only the wrapper and port protocol against the vendor model. abc pdr (unbounded).
- uart_tx (a program, D641): the RX FIFO keeps a waiting byte until it is taken and does not overflow (fifo); `gnt` = `req` ∧ own slot (arb); init words 3 clocks apart, no host command after RUN; program words = the assembled words (`make check`).

Helper invariants (`h_*`) are proven like the properties; they strengthen the induction.

Mutants of `formal/mutants/<block>.yaml` (caught = a prove task fails with a counterexample; equivalent survivors carry their reason in that file):
- alu: 18 tried, 18 caught (2026-12-09)
- arb: 6 tried, 6 caught (2026-12-09)
- epins: 26 tried, 26 caught (2026-12-09)
- eth_rx: 44 tried, 43 caught, 1 survivors (1 equivalent: take_d_over_r) (2026-12-18)
- feed: 28 tried, 27 caught, 1 survivors (1 equivalent: capture_always) (2026-12-09)
- fifo: 14 tried, 14 caught (2026-12-09)
- lfsr: 11 tried, 11 caught (2026-12-09)
- link: 44 tried, 44 caught (2026-12-18)
- mem: 10 tried, 9 caught, 1 survivors (1 equivalent: s_ren_on) (2026-12-09)
- pins: 20 tried, 20 caught (2026-12-09)
- seq: 49 tried, 47 caught, 2 survivors (2 equivalent: m10_ld_succ_late, w02_vec_prio) (2026-12-09)
- shift: 21 tried, 21 caught (2026-12-09)
- sig: 10 tried, 10 caught (2026-12-08)
- timer: 20 tried, 20 caught (2026-12-09)
- top: 11 tried, 11 caught (2026-12-18)
- uart_tx: 26 tried, 25 caught, 1 survivors (1 equivalent: tick_early) (2026-12-30)

## alu (2026-11-30)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_flags | Z, CY per ISA 8.5 / 8.6 | PASS | k-induction k=2 (base 2) | c_flags_adc0@0 c_flags_adc1@0 c_flags_add0@0 c_flags_add1@0 c_flags_and0@0 c_flags_and1@0 c_flags_cmp0@0 c_flags_cmp1@0 c_flags_or0@0 c_flags_or1@0 c_flags_rlc0@0 c_flags_rlc1@0 c_flags_rrc0@0 c_flags_rrc1@0 c_flags_shl0@0 c_flags_shl1@0 c_flags_shr0@0 c_flags_shr1@0 c_flags_sub0@0 c_flags_sub1@0 c_flags_tst0@0 c_flags_tst1@0 c_flags_xor0@0 c_flags_xor1@0 |
| a_flw | Z, CY written by ALU and IM add/cmp only | PASS | k-induction k=2 (base 2) | c_flw_im@0 |
| a_maddr | every clock the memory instruction is in IR | PASS | k-induction k=2 (base 2) | c_maddr@0 |
| a_opb_cfg |  | PASS | k-induction k=2 (base 2) | c_opb_cfg@0 |
| a_opb_gm |  | PASS | k-induction k=2 (base 2) | c_opb_gm@0 |
| a_r0 | R0 next = ISA (write-back, then rd; ld wins) | PASS | k-induction k=2 (base 2) | c_r0@1 |
| a_r1 | R1 next as R0 | PASS | k-induction k=2 (base 2) | c_r1@1 |
| a_r2 | R2 next as R0 | PASS | k-induction k=2 (base 2) | c_r2@1 |
| a_std | st data = rs, read in the completion clock (D066) | PASS | k-induction k=2 (base 2) | c_std@0 |
| a_wb | ld/st write-back rb <- address at completion | PASS | k-induction k=2 (base 2) | c_wb_ld@0 c_wb_st@0 |
| a_wport | write port: ALU, IM, mov, pull, rcfg, ld data | PASS | k-induction k=2 (base 2) | c_wport_pl@0 c_wport_rc@0 |

## arb (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_egnt | e_gnt[i] <=> e_req[i] and slot owner = i | PASS | k-induction k=4 (base 8) | c_egnt@1 |
| a_en | mem_en <=> a grant | PASS | k-induction k=4 (base 8) | c_en@1 |
| a_hgnt | host granted <=> owner not requesting | PASS | k-induction k=4 (base 8) | c_hgnt@1 c_hgnt_blk@1 |
| a_mux_e[0] | engine grant: its access | PASS | k-induction k=4 (base 8) | c_mux_e[0]@1 |
| a_mux_e[1] | engine grant: its access | PASS | k-induction k=4 (base 8) | c_mux_e[1]@1 |
| a_mux_e[2] | engine grant: its access | PASS | k-induction k=4 (base 8) | c_mux_e[2]@1 |
| a_mux_e[3] | engine grant: its access | PASS | k-induction k=4 (base 8) | c_mux_e[3]@1 |
| a_mux_h | host grant: host's access | PASS | k-induction k=4 (base 8) | c_mux_h@1 |
| a_one | at most one grant among engines and host | PASS | k-induction k=4 (base 8) | c_one@1 |
| a_slot | slot = free-running 2-bit counter, 0 at reset | PASS | k-induction k=4 (base 8) | c_slot@5 |
| a_wait[0] | held request granted within G - 1 clk | PASS | k-induction k=4 (base 8) | c_wait[0]@5 c_wait_g[0]@2 |
| a_wait[1] | held request granted within G - 1 clk | PASS | k-induction k=4 (base 8) | c_wait[1]@6 c_wait_g[1]@2 |
| a_wait[2] | held request granted within G - 1 clk | PASS | k-induction k=4 (base 8) | c_wait[2]@7 c_wait_g[2]@2 |
| a_wait[3] | held request granted within G - 1 clk | PASS | k-induction k=4 (base 8) | c_wait[3]@4 c_wait_g[3]@2 |
| a_we0 | no write without a grant | PASS | k-induction k=4 (base 8) | c_we0@1 |

## epins (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_act | pin state = ISA 8.1 step 2 (A, then B wins), ISA 7 follow; 0 after reset | PASS | k-induction k=2 (base 4) | c_act@2 c_act_d@3 c_act_f@2 c_act_q@2 c_act_t@3 |
| a_bnd | BIND01/23 = 0 after reset, written only by their wcfg with opb[5:0], opb[13:8] (ISA 5) | PASS | k-induction k=2 (base 4) | c_bnd@2 c_bnd_01@2 |
| a_bsup | no edge in the clock after a write to the pin's BIND register | PASS | k-induction k=2 (base 4) | c_bsup@2 |
| a_edge | edges = level change vs the previous clock (0 after reset), except after a BIND write | PASS | k-induction k=2 (base 4) | c_edge@3 c_edge_f@3 |
| a_fol | a following pin that no action names takes dcur | PASS | k-induction k=2 (base 4) | c_fol@3 |
| a_lv | level = source ^ invert; sources 0-15 lvl, 16-23 G0-G7, 24 0, 25 1, 26-31 0 (ISA 5) | PASS | k-induction k=2 (base 4) | c_lv@2 c_lv_hi@2 c_lv_sig@2 |
| a_oefol | oe, fol change only when an E action names the pin | PASS | k-induction k=2 (base 4) | c_oefol@3 |
| a_rf | rise and fall never together | PASS | k-induction k=2 (base 4) | c_rf@3 |
| a_val | val changes only by an action naming the pin or by follow | PASS | k-induction k=2 (base 4) | c_val@3 |

## eth_rx (2026-12-18)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_adv |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_adv@14 |
| a_buf |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_buf@30 |
| a_buf0 |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_buf0@30 |
| a_buf1 |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_buf1@30 |
| a_cfg_b |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_cfg_b@4 |
| a_cfg_c |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_cfg_c@4 |
| a_cfg_s |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_cfg_s@3 |
| a_clr |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_clr@7 |
| a_cnt |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_cnt@19 |
| a_crc |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_crc@20 |
| a_dat |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_dat@4 |
| a_data |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_data@30 |
| a_dpll |  | PASS | k-induction k=4 (base 12) | c_dpll@69 |
| a_drop |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_drop@6 |
| a_fin |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_fin@14 |
| a_flag |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_flag@14 |
| a_full |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_full@5 |
| a_gfl |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_gfl@5 |
| a_gv |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_gv@30 |
| a_hs |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_hs@5 |
| a_ki |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_ki@16 |
| a_ki_next |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_ki_next@16 |
| a_len0 |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_len0@4 |
| a_off |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_off@3 |
| a_okw |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_okw@13 |
| a_one |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_one@68 |
| a_open |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_open@6 |
| a_ph |  | PASS | k-induction k=4 (base 12) | c_ph@7 |
| a_quiet |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_quiet@2 |
| a_rd |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_rd@5 |
| a_rdaddr |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_rdaddr@4 |
| a_ring |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_ring@30 |
| a_rst |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_rst@5 |
| a_run |  | PASS | k-induction k=4 (base 12) | c_run@58 |
| a_sb |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_sb@16 |
| a_sclr |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_sclr@3 |
| a_set1 |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_set1@14 |
| a_silent |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_silent@13 |
| a_stat |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_stat@14 |
| a_trunc |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_trunc@13 |
| a_und |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_und@46 |
| a_undh |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_undh@47 |
| a_wa0 |  | PASS PASS | k-induction k=4 (base 16); k-induction k=4 (base 12) | c_wa0@6 |

Other covers: c_bad@3, c_frame@23, c_ign@6, c_runt@13, c_wrap@28

## feed (2026-12-01)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_auto |  | PASS | k-induction k=3 (base 4) | c_auto@4 |
| a_bad |  | PASS | k-induction k=3 (base 4) | c_bad@3 |
| a_buf |  | PASS | k-induction k=3 (base 4) | c_buf@5 |
| a_cfg |  | PASS | k-induction k=3 (base 4) | c_cfg@3 |
| a_done |  | PASS | k-induction k=3 (base 4) | c_done@11 |
| a_fl |  | PASS | k-induction k=3 (base 4) | c_fl@4 |
| a_host |  | PASS | k-induction k=3 (base 4) | c_host@3 |
| a_len |  | PASS | k-induction k=3 (base 4) | c_len@6 |
| a_len_go |  | PASS | k-induction k=3 (base 4) | c_len_go@5 |
| a_off |  | PASS | k-induction k=3 (base 4) | c_off@5 |
| a_order |  | PASS | k-induction k=3 (base 4) | c_order@6 |
| a_ovf |  | PASS | k-induction k=3 (base 4) | c_ovf@5 |
| a_prog |  | PASS | k-induction k=3 (base 4) | c_prog@5 |
| a_ptr |  | PASS | k-induction k=3 (base 4) | c_ptr@9 |
| a_quiet |  | PASS | k-induction k=3 (base 4) | c_quiet@3 |
| a_ref_a |  | PASS | k-induction k=3 (base 4) | c_ref_a@4 |
| a_rst |  | PASS | k-induction k=3 (base 4) | c_rst@2 |
| a_set |  | PASS | k-induction k=3 (base 4) | c_set@3 |
| a_stop |  | PASS | k-induction k=3 (base 4) | c_stop@4 |

Other covers: c_resume@7

## fifo (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_cnt | count + push - pop, limits on the registered levels (D046) | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_cnt@4 |
| a_flush | flush empties the FIFO | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_flush@6 |
| a_lvl | empty, full, free agree with the count | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_lvl@4 |
| a_rempty | a pop of an empty FIFO is ignored, also with a write in that clock | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_rempty@2 |
| a_therm | valid entries form a thermometer from the head (count <= 4) | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_therm@5 |
| a_trk | a pushed word is the head after as many pops as entries were ahead of it | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_trk@8 c_trk_full@5 |
| a_wfull | a write to a full FIFO is ignored, also with a pop in that clock | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_wfull@6 c_wfull_np@6 |
| h_tpos | the tracked word sits at entry `ahead` | PASS PASS | k-induction k=2 (base 6); k-induction k=2 (base 6) | c_tpos@5 |

## lfsr (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_blk | any write (any index, any engine) blocks every step: only a written LFSR half changes | PASS | k-induction k=2 (base 4) | c_blk@1 |
| a_low | of several writes the lowest engine's lands | PASS | k-induction k=2 (base 4) | c_low@2 |
| a_rst | right = 0 after a reset clock | PASS | k-induction k=2 (base 4) | c_rst@1 |
| a_sbit | of several steps the lowest engine's bit is used | PASS | k-induction k=2 (base 4) | c_sbit@2 |
| a_step | next state = ARCH 2.7 for a symbolic LFSR and POLY, left and right form; right reset 0 | PASS | k-induction k=2 (base 4) | c_step@2 c_step_r@3 |

## link (2026-12-18)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_brk | a break returns the parser to the data state | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_brk@7 |
| a_cmd | engine pulses = the command 1 clk after its last byte, with the HOSTIF 9 refusals | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_cmd@5 c_cmd_refuse@8 |
| a_code | notice, stream change, event and literal escapes start with ESC and carry a valid code | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_code@1 |
| a_cur | stream data only from the stream last announced by ESC e, and only when it has data | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_cur@3 |
| a_data | data byte (incl. ESC ESC) to the selected stream only, rx_ovf = toward a full FIFO | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_data@8 |
| a_enc | stream entry: event -> ESC 0x40\|c, data 0x1B -> ESC 0x1B, other data raw | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_enc@3 c_enc_lit@3 |
| a_erx | RX strobes = WRREG ERXCFG/ERXB/ERXS/ERXCMD (eth_rx.md 5), one-hot; a refused write is an error notice | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_erx@10 |
| a_esc | the code byte of an escape is the next byte sent after its ESC (never interleaved; reply code: unless a new reply replaces it, D085) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_esc@2 c_esc_drop@8 c_esc_rp@5 |
| a_exec | EXEC only to a stopped engine without a pending injection (D107) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_exec@9 |
| a_fd | feeder strobes = WRREG FEED/FADDR/FLEN (HOSTIF 5); a refused write is an error notice | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_fd@10 |
| a_mem | a WRMEM word is requested until granted, address and data held (replaced only by the next word: lost write) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_mem@15 c_mem_lost@18 |
| a_one | at most one of RUN, STOP, STEP, EXEC, RST per engine per clock (D107) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_one@5 |
| a_rdhold | a read request not granted stays with its address (a pending write may take the port first) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_rdhold@12 |
| a_rdy | H_RDY high <=> data state or after ESC, stream selected, its RX FIFO < 2 free (D080), registered | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_rdy@5 c_rdy_esc@7 |
| a_reg | WRREG effects (HOSTIF 5); SLOTMAP only with no engine running or with xm | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_reg@10 c_reg_sm@11 |
| a_rpword | SYNC / RDREG reply word: the ID, or the register named by the RDREG byte in its clock (0 if write-only or unlisted) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_rpword_0@7 c_rpword_erx@7 c_rpword_fd@7 c_rpword_sync@5 |
| a_rsx | RUN and STEP never to an engine with a pending injection (D107) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_rsx@5 c_rsx_step@5 |
| a_xword | EXEC word = {hi, lo} of its arguments | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_xword@9 |
| h_b2 | notice/stream escape: its code waits in b2 | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_b2@2 |
| h_pk | command pulse clock: receiver idle, so the next clock has no pulse | PASS | k-induction k=2 (base 8) | c_pk@5 |
| h_pst | parser state = model state (legal; args, words, selection) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_pst@13 |
| h_rp | reply escape: its code is owed by the reply | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_rp@11 |
| h_strm | current stream = last announced one (or the one being announced) | PASS PASS | k-induction k=2 (base 8); bmc depth 16 (byte-level receiver cut (a byte at most every other clock), concrete traces for make mutate) | c_strm@2 |

## mem (2026-11-30)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_rd |  | PASS PASS | pdr (unbounded); pdr (unbounded) | c_rd@2 c_rd_wo@3 |

## pins (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_fchg | filtered level changes only after three equal samples (black box) | PASS | k-induction k=4 (base 6) | c_fchg@2 c_fchg_glitch@3 |
| a_filt | FILT = 1: lvl = the sample after three equal samples, else the previous filter output | PASS | k-induction k=4 (base 6) | c_filt@2 |
| a_fn | pads = ARCH 2.1 function of PAD[j] and only its owner's e_val/e_oe, 1 clk later | PASS | k-induction k=4 (base 6) | c_fn@6 c_fn_inv@3 |
| a_link | uo_out[4], [5] = H_TX, H_RDY 1 clk later whatever PAD holds (reset 1, 0) | PASS | k-induction k=4 (base 6) | c_link@2 c_link_rdy@2 |
| a_mon | en = 0: the pad drives nothing (monitor guarantee) | PASS | k-induction k=4 (base 6) | c_mon@4 |
| a_od | od: uio out 0, so never oe and out (never drives high) | PASS | k-induction k=4 (base 6) | c_od@3 c_od_rel@3 |
| a_pad | PAD[j] = 0 after reset, changes only by its own pad_we and takes pad_wdata (uo: no od; 4, 5: none) | PASS | k-induction k=4 (base 6) | c_pad@2 c_pad_uo@2 |
| a_raw | lvl_raw = pads 2 clk earlier (two flops, no logic between) | PASS | k-induction k=4 (base 6) | c_raw@2 |
| a_unf | FILT = 0: lvl = lvl_raw | PASS | k-induction k=4 (base 6) | c_unf@2 |
| h_held | filter output register = previous filter output, 0 after reset (runs whatever FILT holds) | PASS | k-induction k=4 (base 6) | c_held@3 |

## seq (2026-11-25)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_cell | cell k = lut[{b, a}] of the selected sources (ISA 6) | PASS | k-induction k=3 (base 12) | c_cell@3 |
| a_cfg | CC0/1, WV0/1 only by wcfg, wen only by watch | PASS | k-induction k=3 (base 12) | c_cfg@2 |
| a_cls |  | PASS | k-induction k=1 (base 4) | c_cls@2 c_cls_pull@2 c_cls_watch@2 |
| a_fill | IR filled from memory holds the word read at PC | PASS | k-induction k=7 (base 12) | c_fill@6 |
| a_fire | fires <=> armed, defined, guard true (edge/timer guard: live or latched) | PASS | k-induction k=2 (base 6) | c_fire@4 c_fire_live@3 |
| a_flags | F, D follow ARCH 6 (latch, double, consume, clears) | PASS | k-induction k=2 (base 6) | c_flags@4 c_flags_ab@7 c_flags_t@3 |
| a_fmt | one format per word | PASS | k-induction k=1 (base 4) | c_fmt@2 c_fmt_jp@2 |
| a_fp | FP = PC + 1 unless a jmp is folded or a loop pair is loaded | PASS | k-induction k=7 (base 12) | c_fp@6 c_fp_fold@7 |
| a_halt | halt: stopped, PC on the next instruction (EXEC: kept) | PASS | k-induction k=3 (base 12) | c_halt@7 c_halt_x@3 |
| a_halt_dn | halted falls only by host clear, RUN, STEP, reset | PASS | k-induction k=3 (base 12) | c_halt_dn@4 |
| a_halt_run | RUN/STEP: running, halted cleared (HOSTIF 3) | PASS | k-induction k=3 (base 12) | c_halt_run@4 c_halt_run_same@5 |
| a_halt_up | halted rises only by a fired halt | PASS | k-induction k=3 (base 12) | c_halt_up@3 |
| a_hold | request held until granted, fetch address stable | PASS | k-induction k=7 (base 12) | c_hold@5 |
| a_ht_host | host clear wins over trap/halt set (D065) | PASS | k-induction k=3 (base 12) | c_ht_host@2 |
| a_inact | not active: nothing fires, no request | PASS | k-induction k=2 (base 6) | c_inact@2 |
| a_inact_f | not active: F = D = 0 | PASS | k-induction k=2 (base 6) | c_inact_f@4 |
| a_lat | IR empty <= G + 1 clk (request -> armed <= G + 1) | PASS | k-induction k=7 (base 12) | c_lat@11 c_lat_g@4 |
| a_lat_adv | completion with the successor not prefetched: armed <= f + G + 1 | PASS | k-induction k=7 (base 12) | c_lat_adv@11 |
| a_lat_ld | successor of ld: armed K clk after its data slot + 2 | PASS | k-induction k=7 (base 12) | c_lat_ld@10 c_lat_ld_k@7 |
| a_lat_red | taken jump, call, ret, watcher: target armed <= f + G + 1 | PASS | k-induction k=7 (base 12) | c_lat_red@10 |
| a_nodrop | busy clock: a live event is consumed, latched or doubled | PASS | k-induction k=2 (base 6) | c_nodrop@3 c_nodrop_d@4 |
| a_one_rd | no request in the clock a read arrives, except a redirect | PASS | k-induction k=7 (base 12) | c_one_rd@5 |
| a_ovr | OVR follows ARCH 6 with the D065/D084 priorities | PASS | k-induction k=2 (base 6) | c_ovr@2 |
| a_ovr_dn | OVR falls only by ovclr (no doubled consume), host clear, reset | PASS | k-induction k=2 (base 6) | c_ovr_dn@2 c_ovr_dn_host@2 |
| a_ovr_host | a host clear wins over the engine setting OVR (D084) | PASS | k-induction k=2 (base 6) | c_ovr_host@2 |
| a_ovr_ovd | ovclr whose guard consumes a doubled flag leaves OVR set (D084) | PASS | k-induction k=2 (base 6) | c_ovr_ovd@4 |
| a_ovr_up | OVR rises only on a consumed doubled flag, a FIFO error or rx_ovf | PASS | k-induction k=2 (base 6) | c_ovr_up_dbl@4 c_ovr_up_ovf@2 c_ovr_up_rx@2 c_ovr_up_tx@2 |
| a_pfc | armed >= G clk, no redirect, not ld/st/loop, successor not jmp: armed at f + 1 | PASS | k-induction k=7 (base 12) | c_pfc@9 c_pfc_tight@11 |
| a_pfill | PF filled from memory holds the word read at FP | PASS | k-induction k=7 (base 12) | c_pfill@6 |
| a_red | a redirect empties IR, PF and HR | PASS | k-induction k=7 (base 12) | c_red@8 c_red_arr@5 |
| a_red_t | the read granted in a redirect clock is the target | PASS | k-induction k=7 (base 12) | c_red_t@4 |
| a_rst | reset: PC = 0, FP = PC + 1 (ARCH 9.1, D109) | PASS | k-induction k=7 (base 12) | c_rst@1 |
| a_run_dn | run falls only by halt, trap, STOP, step completion, reset | PASS | k-induction k=3 (base 12) | c_run_dn@5 c_run_dn_stop@3 |
| a_run_up | run rises only by RUN or STEP | PASS | k-induction k=3 (base 12) | c_run_up@2 |
| a_trap | trap: stopped, PC kept; EXEC: injection ends | PASS | k-induction k=3 (base 12) | c_trap@5 c_trap_x@3 |
| a_trap_dn | trap falls only by host clear or reset | PASS | k-induction k=3 (base 12) | c_trap_dn@4 |
| a_trap_nf | an undefined instruction never fires | PASS | k-induction k=3 (base 12) | c_trap_nf@2 |
| a_trap_up | trap rises only when an undefined instruction is armed | PASS | k-induction k=3 (base 12) | c_trap_up@3 |
| a_undef | undefined <=> no isa.yaml instruction matches, or an undefined group | PASS | k-induction k=1 (base 4) | c_undef@2 c_undef_def@2 c_undef_gm@2 c_undef_rx@2 c_undef_sig@2 |
| a_wait | EST waiting: armed instruction with a false guard | PASS | k-induction k=2 (base 6) | c_wait@3 |
| a_waitclr | no flag survives a waiting clock | PASS | k-induction k=2 (base 6) | c_waitclr@4 |
| a_wf | watcher fires iff enabled, abort/call, rising cell, running; 0 wins | PASS | k-induction k=3 (base 12) | c_wf@8 c_wf_both@8 |
| a_wf_blk | watcher clock: no fire, no store written, no ld/st completes | PASS | k-induction k=3 (base 12) | c_wf_blk@8 c_wf_blk_m@9 |
| a_wf_call | call mode: L <- PC of the preempted instruction | PASS | k-induction k=3 (base 12) | c_wf_call@6 c_wf_call_l@8 |
| a_wf_only | fires only enabled, rising, running | PASS | k-induction k=3 (base 12) | c_wf_only@6 |
| a_wf_red | PC <- WV_k; armed instruction and ld/st in progress dropped | PASS | k-induction k=3 (base 12) | c_wf_red@8 |
| a_xm_up | xm rises only by EXEC (link proof assumption, D114) | PASS | k-induction k=3 (base 12) | c_xm_up@2 |
| h_arr | in-flight flag = read granted last clock | PASS | k-induction k=7 (base 12) | c_arr@3 |
| h_fi | instruction read in flight: PF empty, no EXEC, no ld/st | PASS | k-induction k=7 (base 12) | c_fi@5 |
| h_fl | ld data in flight: its ld is in progress | PASS | k-induction k=7 (base 12) | c_fl@3 |
| h_hr | the loop register holds a head or tail (E format) | PASS | k-induction k=7 (base 12) | c_hr@6 |
| h_mo | memory instruction in progress is in IR | PASS | k-induction k=7 (base 12) | c_mo@3 |
| h_pf | PF valid only with IR valid | PASS | k-induction k=7 (base 12) | c_pf@6 |
| h_wprev | wprev <- cell values every clock, also when stopped | PASS | k-induction k=3 (base 12) | c_wprev@4 |
| h_xm | no prefetch or loop pair under EXEC | PASS | k-induction k=7 (base 12) | c_xm@2 |
| h_xmrun | an injected instruction runs only in a stopped engine | PASS | k-induction k=7 (base 12) | c_xmrun@2 |

## shift (2026-11-19)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_above | bits of S above the word are 0 after a shift (no pull, no S write) | PASS | k-induction k=2 (base 4) | c_above@3 |
| a_auto | auto-transfer strobes only at wend with every enabled FIFO able | PASS | k-induction k=2 (base 4) | c_auto@2 c_auto_blk@2 |
| a_nle | bit counter N <= wl | PASS | k-induction k=2 (base 4) | c_nle@3 |
| a_one | out together with shin: one shift (the sampling one) | PASS | k-induction k=2 (base 4) | c_one@2 |
| a_out | outputs = ISA 7 / 8.1 (D, ALT, MIS, run, wend, auto-transfer, LFSR step) | PASS | k-induction k=2 (base 4) | c_out@2 |
| a_smp | smp changes neither S nor N | PASS | k-induction k=2 (base 4) | c_smp@2 |
| a_step | next state = ISA 8.1 step 3 (S, N, B, RUN, PAR incl. stuff tap, LV, LD), wrst/SHCFG side effects, writes, reset | PASS | k-induction k=2 (base 4) | c_step@2 |

## sig (2026-12-08)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_clr | clear wins over an engine set, from any engine | PASS | k-induction k=2 (base 4) | c_clr@2 |
| a_hold | a flag changes only by a set, a clear, a host write or reset | PASS | k-induction k=2 (base 4) | c_hold@2 |
| a_host | a host write replaces the engine result of its clock | PASS | k-induction k=2 (base 4) | c_host@2 |
| a_set | a set without a clear makes the flag 1 | PASS | k-induction k=2 (base 4) | c_set@2 |
| a_upd | G' = ((G \| S) & ~C) \| X, S and C ORed over the engines; a host write replaces the result; reset 0 (ARCH 2.6) | PASS | k-induction k=2 (base 4) | c_upd@2 |
| a_xset | the RX set wins over every clear | PASS | k-induction k=2 (base 4) | c_xset@2 |

## timer (2026-11-30)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_cnt | T counts down by one per enabled clock | PASS | k-induction k=2 (base 6) | c_cnt@3 |
| a_drift | ghost: 256 x clocks to the next tick + d x FA = ideal accumulated time W, every prescaler and fraction (no drift) | PASS | k-induction k=2 (base 6) | c_drift@18 |
| a_ideal | tick exactly when W - d x FA = 256 (ideal time within d x FA / 256 < d clk) | PASS | k-induction k=2 (base 6) | c_ideal@4 |
| a_lat | pre = 0: tick V + 1 clk, tock V - C + 1 clk after a start with value V (ARCH 7) | PASS | k-induction k=2 (base 6) | c_lat@7 c_lat_tock@6 |
| a_one | a one-shot stops after its tick unless restarted in that clock | PASS | k-induction k=2 (base 6) | c_one@3 |
| a_start | a start loads T (tset: rs, else P), clears FA, PSC, skip; wins over the count step and tstop | PASS | k-induction k=2 (base 6) | c_start@2 |
| a_step | next state = ARCH 7 (prescaler, skip, count, one-shot stop, reload with FA carry, starts, D084, writes, reset) | PASS | k-induction k=2 (base 6) | c_step@5 c_step_pre@17 |
| a_tick | tick <=> trun, step enabled, no skip, T = 0 | PASS | k-induction k=2 (base 6) | c_tick@2 c_tick_per@4 |
| a_tock | tock <=> trun, step enabled, no skip, T = C | PASS | k-induction k=2 (base 6) | c_tock@2 |
| a_tstart | t_start = an instruction start (tsync, tset) or an automatic sync | PASS | k-induction k=2 (base 6) | c_tstart@2 |
| a_win | windowed sync only when stopped or T < C | PASS | k-induction k=2 (base 6) | c_win@3 c_win_ok@3 |
| h_trk | tracked start: T = V - clocks since | PASS | k-induction k=2 (base 6) | c_trk@5 |

## top (2026-12-18)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_hport_mux | the granted master's address, write and data reach the memory; the feeder only reads | PASS | k-induction k=4 (base 6) | c_hport_mux@0 |
| a_hport_one | one master granted | PASS | k-induction k=4 (base 6) | c_hport_one@0 |
| a_hport_prio | link > RX > feeder | PASS | k-induction k=4 (base 6) | c_hport_prio@0 |
| a_idle | host silent after reset: no pad driven, H_TX idle high, H_RDY 0, no X | PASS | bmc depth 40 (whole chip minus the memory and the negedge RX sampler (its s_neg free) from an arbitrary state, 3-clock reset, then the host silent) | c_idle@6 |
| a_rst | rst_n low 3 clk earlier (2-FF sync, pad register): reset values from any state | PASS PASS | k-induction k=4 (base 6); bmc depth 40 (whole chip minus the memory and the negedge RX sampler (its s_neg free) from an arbitrary state, 3-clock reset, then the host silent) | c_rst@3 |
| a_safe | after a reset a pad drives nothing (uio oe 0, out 0; uo 0) until the host writes its PAD with en = 1 | PASS PASS | k-induction k=4 (base 6); bmc depth 40 (whole chip minus the memory and the negedge RX sampler (its s_neg free) from an arbitrary state, 3-clock reset, then the host silent) | c_safe@3 c_safe_uo@3 |
| h_en | a PAD en bit is set only by an enabling write since the last reset | PASS PASS | k-induction k=4 (base 6); bmc depth 40 (whole chip minus the memory and the negedge RX sampler (its s_neg free) from an arbitrary state, 3-clock reset, then the host silent) | c_en@2 |
## uart_tx (2026-12-30)

| property | meaning | result | depth | covers (step) |
|---|---|---|---|---|
| a_b2b | a byte waiting at the stop bit follows with no gap | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_b2b@165 |
| a_drive | the pin is driven from RUN on | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_drive@28 |
| a_frame | start bit 0, 8 data bits LSB first, stop bit 1, each exactly BIT clocks | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_frame@164 |
| a_quiet | nothing else is touched | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_quiet@164 |
| a_start | the line falls only for a byte taken from the FIFO | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_start@49 |
| a_take | no byte is taken before the one in front of it is on the line | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_take@41 |
| a_wait | on an idle line a waiting byte starts within WAIT = 21 clocks | PASS PASS PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there); k-induction k=14 (base 14); bmc depth 150 (no induction facts, judges the planted errors; prove has no limit) | c_wait@49 |
| h_conf | configuration registers keep the values of the init words | PASS | k-induction k=14 (base 14) | c_conf@50 |
| h_frm | bit timer, bit counter and shift register follow the bit on the line | PASS | k-induction k=14 (base 14) | c_frm@99 |
| h_ftch | the engine holds and fetches only words of the program, each at its own address | PASS | k-induction k=14 (base 14) | c_ftch@37 |
| h_hav | a taken byte is in S exactly while the start bit is awaited | PASS | k-induction k=14 (base 14) | c_hav@42 |
| h_idle | the wait so far, by program step | PASS | k-induction k=14 (base 14) | c_idle@42 |
| h_pcs | the program counter follows the bit on the line | PASS | k-induction k=14 (base 14) | c_pcs@154 |
| h_pref | the next word is there before the bit ends | PASS | k-induction k=14 (base 14) | c_pref@59 |
| h_run | reset, the 7 init words and RUN leave the engine in the state i_run | PASS | bmc depth 29 (ends at RUN, clock 26 after reset; prove takes over from the state proven there) | c_run@28 |
