# Logs of the flexibility trial from the development machine

Output of the runs behind [FLEXIBILITY_TRIAL.md](../FLEXIBILITY_TRIAL.md) that are not CI runs. Only the local folder name was replaced (`<repo>`).

| File | Run |
|---|---|
| `gl_<id>_random.txt` | criterion 4, random power-up, 2026-12-17; the `JSPE_SEED` values are the ones in the trial entries |
| `gl_<id>_x.txt` | the same with X power-up (`GL_RAND=0`) |
| `sigrok_<id>.txt` | criterion 5: RTL run and recorded cases of the full sigrok pass of 2026-12-18 (commit 4728ac9, the five programs and their tests as in the trial). The sigrok output was not kept then, so the decode of the same waveform was repeated on 2026-12-20. `lpc` fails both cases |
| `iss_real_rate.txt` | the slow ISS tests of em4100 and qi at their real bit rate, 2026-12-20 on main 37c9c72, with the review fixes; both pass |

In CI, the same 15 tests pass at gate level in [gds run 50439717436](https://github.com/NotCleo/JS-PE/actions/runs/50439717436) (random power-up).
