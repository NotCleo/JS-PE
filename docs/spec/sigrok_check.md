# sigrok cross-check of the RTL waveforms (D420)

Third-party decoders (sigrok-cli / libsigrokdecode) read the pads of the existing cocotb system tests; their payloads must equal the data the test itself expects. `make sigrok` writes docs/08_verification.md.

- `test/tb.v`: with `JSPE_SIGROK` only the five pad vectors are dumped, to the VCD named by `+vcd=`. Without it the testbench is unchanged.
- `test/sigrok_hook.py`: a test calls `sg.case(...)` after its own assertions, with the values it asserted. It records the time window, channels, decoder and expected payload; it does nothing unless `JSPE_SIGROK_OUT` is set, so `make test` and the lockstep are unaffected.
- `scripts/sigrok_run.py`: one simulation per test module (only tests that record cases), VCD -> one channel per pad, sampled every 10 ns (chip pads change on rising, bench pads on falling edges of the 20 ns clock), `sigrok-cli -I binary`, compare, table.
- Pad level: `uo_out`, `ui_in` as dumped; `uio[n]` = `uio_oe ? uio_out : uio_in` (the benches put the resolved bus on `uio_in`).
- Builds with a scaled clock run a protocol faster than real: the case gives the decoder the matching lower sample rate.
- Verdicts: PASS = payload equal. FAIL = differs, with the root cause recorded in the table: program, bench model, or decoder limit. A decoder limit is only claimed when shown on the waveform or in the decoder source.
- A family without a sigrok decoder is listed as not covered.
