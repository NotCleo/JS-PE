# Logs of the flexibility trial from the development machine

[Root README](../../README.md) · [FLEXIBILITY_TRIAL](../protocols.md#8-flexibility-trial) · [SIGROK](../verification.md#14-sigrok-cross-check) · [LOG_INDEX](../log_index.md)

Output of the runs behind [FLEXIBILITY_TRIAL.md](../protocols.md#8-flexibility-trial) that are not CI runs. Only the local folder name was replaced (`<repo>`).

| File | Run |
|---|---|
| `gl_<id>_random.txt` | criterion 4, random power-up, 2026-12-17; the `JSPE_SEED` values are the ones in the trial entries |
| `gl_<id>_x.txt` | the same with X power-up (`GL_RAND=0`) |
| `sigrok_<id>.txt` | criterion 5: RTL run and recorded cases of the full sigrok pass of 2026-12-18 (the five programs and their tests as in the trial). The sigrok output was not kept then, so the decode of the same waveform was repeated on 2026-12-20. `lpc` fails both cases |
| `iss_real_rate.txt` | the slow ISS tests of em4100 and qi at their real bit rate, 2026-12-20, with the review fixes; both pass |

Results in these files, per drawn protocol (`<id>` = tdm, lpc, em4100, qi, maple):

| Files | Result |
|---|---|
| `gl_<id>_random.txt`, `gl_<id>_x.txt` | 3 of 3 tests pass for each of the five, with random and with X power-up |
| `sigrok_tdm.txt`, `sigrok_em4100.txt`, `sigrok_qi.txt`, `sigrok_maple.txt` | 2 of 2 cases pass |
| `sigrok_lpc.txt` | 0 of 2 cases pass (the criterion-5 failure) |
| `iss_real_rate.txt` | em4100 and qi pass (220 s and 87 s) |

In CI, the same 15 tests pass at gate level with random power-up, as part of 191/191 in [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50610213595); the first CI pass was [an earlier gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50439717436).
