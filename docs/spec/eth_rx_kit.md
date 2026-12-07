# 10BASE-T RX verification kit (test side only, D418)

Files: `sw/tests/eth_rx_stim.py` (stimulus, golden frames, reference decoder), `sw/tests/test_eth_rx_stim.py`.
No RTL, ISS or harness import: the same module serves pytest and cocotb.

- Chip side: one RXD pin, idle 0 (comparator output). The kit gives transition times in ns (`Wave.edges`) or samples at any step; the binding to a simulator is the user's.
- Line: 10 Mb/s Manchester (1 = low then high), bytes LSB first, preamble + SFD, TP_IDL high, NLP 100 ns.
- Impairments: TX clock offset (ppm), independent per-edge jitter (uniform or alternating extremes), glitches (level inverted for a given width), idle gaps with NLPs.
- Ground truth: expected results come from what was put on the line, never from the decoder.
- Reference decoder: continuous time (no sampling grid), pulses < 15 ns removed, carrier on alternating preamble edges, bit clock averaged over the last 32 edges. Noise may open its carrier; fragments under one byte are not reported.
- Frame rules: FCS judged on the last whole octet (dribble bits ignored); `align` = bad FCS and dribble bits; `runt` = length < 64 B incl. FCS; `trunc` = longer than `max_len`.
- Glitch inside a frame: a receiver may lose or reject that frame, never accept wrong bytes.
- Not covered: analogue squelch and levels, polarity inversion, collisions, 802.3 receive jitter mask (clause text not available).
