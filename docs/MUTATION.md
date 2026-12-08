# Mutation check of the formal properties

Run 2026-12-09 on commit `df1b87b` (`src/` equal to tag `rtl-freeze`): `make mutate B=<block>` for all 14 blocks, `MUT_J=12`. Each hand-written RTL mutant of `formal/mutants/<block>.yaml` is planted and the block's prove tasks run; *caught* = a prove task fails with a counterexample. No mutant was unproven or ended in a tool error.

**274 mutants: 270 caught, 4 survive, all 4 equivalent (cannot change observable behaviour).**

| block | mutants | caught | survivors |
|---|---|---|---|
| alu | 18 | 18 | 0 |
| arb | 6 | 6 | 0 |
| epins | 26 | 26 | 0 |
| feed | 28 | 27 | 1 |
| fifo | 14 | 14 | 0 |
| lfsr | 11 | 11 | 0 |
| link | 37 | 37 | 0 |
| mem | 10 | 9 | 1 |
| pins | 20 | 20 | 0 |
| seq | 49 | 47 | 2 |
| shift | 21 | 21 | 0 |
| sig | 8 | 8 | 0 |
| timer | 20 | 20 | 0 |
| top | 6 | 6 | 0 |
| **total** | **274** | **270** | **4** |

## Surviving mutants

| block | mutant | why it cannot be detected |
|---|---|---|
| feed | `capture_always` | w is read only while have = 1, and have = 1 blocks the extra captures (fl = 0) |
| mem | `s_ren_on` | write-through only changes A_DOUT in the clock after a write, which the ARCH 2.3 contract leaves undefined |
| seq | `m10_ld_succ_late` | an instruction read in flight implies no ld/st in progress (h_fi, proven), so ~mo_v is 1 whenever arr_f is |
| seq | `w02_vec_prio` | wf1 already contains ~wf0 (jspe_seq.v:102), the watcher fires are exclusive, so the target mux order cannot matter |

The equivalence reasons are arguments written in the mutant files, not machine proofs.

Limits: the mutants were chosen by hand for these properties, so the score shows that the proofs can fail for these faults, not that they would catch any fault. The memory block uses a simulation model of the SRAM macro. This was a local run; its per-mutant files under `build/` are not committed. CI can repeat it (workflow `verify`, manual dispatch with `mutants` ticked).
