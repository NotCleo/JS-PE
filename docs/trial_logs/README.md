# Logs of the flexibility trial from the development machine

[Root README](../../README.md) · [flexibility trial](../05_protocols.md#8-flexibility-trial) · [sigrok cross-check](../08_verification.md#14-sigrok-cross-check) · [log index](../23_log_index.md)

Output of those runs of the [flexibility trial](../05_protocols.md#8-flexibility-trial) that are not CI runs. Only the local folder name was replaced (`<repo>`).

| File | Run |
|---|---|
| `gl_<id>_random.txt` | criterion 4, random power-up, 2026-12-17; the `JSPE_SEED` values are the ones in the trial entries |
| `gl_<id>_x.txt` | the same with X power-up (`GL_RAND=0`) |
| `sigrok_<id>.txt` | criterion 5: RTL run and recorded cases of the full sigrok pass of 2026-12-18 (the five programs and their tests as in the trial). The sigrok output was not kept then, so the decode of the same waveform was repeated on 2026-12-20. `lpc` fails both cases |
| `iss_real_rate.txt` | the slow ISS tests of em4100 and qi at their real bit rate, 2026-12-20, with the review fixes; both pass |

Results in these files. At gate level 3 of 3 tests pass for each protocol, with random and with X power-up:

| Protocol | Gate level, random | Gate level, X | sigrok |
|---|---|---|---|
| tdm | [random](gl_tdm_random.txt) | [X](gl_tdm_x.txt) | [cases](sigrok_tdm.txt): 2 of 2 pass |
| lpc | [random](gl_lpc_random.txt) | [X](gl_lpc_x.txt) | [cases](sigrok_lpc.txt): 0 of 2 pass (the criterion-5 failure) |
| em4100 | [random](gl_em4100_random.txt) | [X](gl_em4100_x.txt) | [cases](sigrok_em4100.txt): 2 of 2 pass |
| qi | [random](gl_qi_random.txt) | [X](gl_qi_x.txt) | [cases](sigrok_qi.txt): 2 of 2 pass |
| maple | [random](gl_maple_random.txt) | [X](gl_maple_x.txt) | [cases](sigrok_maple.txt): 2 of 2 pass |

- [iss_real_rate.txt](iss_real_rate.txt): em4100 and qi pass (220 s and 87 s).

In CI, the same 15 tests pass at gate level with random power-up, as part of 193/193 in [gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/52278803811); the first CI pass was [an earlier gate-level run](https://github.com/NotCleo/JS-PE/actions/runs/50439717436).
