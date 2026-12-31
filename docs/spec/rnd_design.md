# RND2: seeded random protocol regression (D283)

Goal: every program in docs/spec/programs/*.s runs under randomised payloads, rates and injected errors, checked by
the same independent models as its directed tests. 200 seeds per program in the ISS, 20 seeds on the RTL.

## ISS (sw/tests/test_rnd.py)
- One generator per program `g_<prog>(r)`; `r = random.Random(seed * 1000003 + crc32(name))`, so a seed
  reproduces alone. Each draws: slot phase 0..3, payload (bytes, frames, commands), a rate from the program
  header's in-contract set, sender clock offset within the header tolerance, and an error from the program's
  detected-error list (or none, p = 1/2).
- Expected result comes from the payload and the error, never from the ISS; checked by the existing models and
  runners of the program's directed test file (no new protocol models).
- Programs whose directed runner is a fixed scenario (jtag, swd, ps2, mdio, lp, usb) randomise phase, pad phase,
  rate and the scenario's error variant (`full=True`) plus the stress runner of test_sweep with checks.
- Seeds: `JSPE_RND_SEEDS` (default 2), all marked slow. 200-seed run: `JSPE_RND_SEEDS=200 make swtest-all`
  subset `-k test_rnd`.

## RTL (test/test_rnd.py)
- 3 cocotb tests (UART, SPI, I2C) through the host link, pads == ISS every clock; HOSTIF 6 step 1 (`rst_n`) before each program swap.
  - UART: TX and RX at once, 5-9 data bits, parity, 115 200-2 000 000 baud, TX `INV` / `MSB`, RX `MSB`, +-2 % sender, stop-bit / parity / break errors. SPI: controller (mode, bit order, WL 1-16, BIT/SMP, CSDLY), then target (mode, T 11.25-50 clk, partner phase).
  - I2C: controller (100 / 400 kHz, NACK, other addresses, reads), then target (writes, reads, other addresses). `JSPE_RND_SEEDS` (default 1), `JSPE_RND_SEED0`.

## Commands
`make rnd N=200` (ISS), `make rnd-rtl N=20` (one process per seed, one per CPU at a time, results in build/rnd_rtl).

## Failures
Root cause each; fixes only in programs or tests (src/ soft freeze, D280). A program fix re-runs its directed
tests and the bound sweep (T5/T6). Results and causes: D283.
