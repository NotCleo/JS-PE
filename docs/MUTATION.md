# Mutation check of the formal properties

Run [50354262902](https://github.com/NotCleo/JS-PE/actions/runs/50354262902/job/155339544460) (verify, `mutants` ticked, 2026-12-18) on branch formal-ref before its last rebase (same `formal/`; `src/` equal to tag `rtl-freeze`): `make mutate B=<block>` for all 15 blocks. Each hand-written RTL mutant of `formal/mutants/<block>.yaml` is planted and the block's prove tasks run; *caught* = a prove task fails with a counterexample. No mutant was unproven or ended in a tool error.

**332 mutants: 327 caught, 5 survive, all 5 equivalent (cannot change observable behaviour).**

| block | mutants | caught | survivors |
|---|---|---|---|
| alu | 18 | 18 | 0 |
| arb | 6 | 6 | 0 |
| epins | 26 | 26 | 0 |
| eth_rx | 44 | 43 | 1 |
| feed | 28 | 27 | 1 |
| fifo | 14 | 14 | 0 |
| lfsr | 11 | 11 | 0 |
| link | 44 | 44 | 0 |
| mem | 10 | 9 | 1 |
| pins | 20 | 20 | 0 |
| seq | 49 | 47 | 2 |
| shift | 21 | 21 | 0 |
| sig | 10 | 10 | 0 |
| timer | 20 | 20 | 0 |
| top | 11 | 11 | 0 |
| **total** | **332** | **327** | **5** |

## Surviving mutants

| block | mutant | why it cannot be detected |
|---|---|---|
| eth_rx | `take_d_over_r` | the status-write and data-write requests are never both pending (a_rd), so the extra term is redundant |
| feed | `capture_always` | w is read only while have = 1, and have = 1 blocks the extra captures (fl = 0) |
| mem | `s_ren_on` | write-through only changes A_DOUT in the clock after a write, which the ARCH 2.3 contract leaves undefined |
| seq | `m10_ld_succ_late` | an instruction read in flight implies no ld/st in progress (h_fi, proven), so ~mo_v is 1 whenever arr_f is |
| seq | `w02_vec_prio` | wf1 already contains ~wf0 (jspe_seq.v:102), the watcher fires are exclusive, so the target mux order cannot matter |

The equivalence reasons are arguments written in the mutant files, not machine proofs.

Limits: the mutants were chosen by hand for these properties, so the score shows that the proofs can fail for these faults, not that they would catch any fault. The memory block uses a simulation model of the SRAM macro. The per-mutant result files are in the run's `formal-results` artifact.
