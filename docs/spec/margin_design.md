# Margin (shmoo) framework (A3, D443)

`make margin` sweeps a program on the ISS over two timing parameters, marks every point pass / fail, overlays the predicted boundary and writes docs/08_verification.md with SVGs. ISS first; an RTL backend can bind the same point function later. The programs are not changed: a sweep patches the one constant it varies into a copy of the source.

UART RX (uart_rx.s, 8N1):
- x: sender bit-period error e (sender bit T = BIT·(1+e)); y: sample point s, clk after the start edge is seen (the shipped program has s = BIT/2).
- Point = PASS only if every character is received, with no event and no overrun, for all slot phases 0-3 and both start-edge extremes (just before / just after a clock edge). Traffic: 55 AA 00 FF 55 back to back, one stop bit.
- Derived boundary (δ in [0,1) = start-edge quantization; bit n of 10 sampled at δ + s + n·BIT must lie in [nT, (n+1)T)): s >= 9·BIT·e; s <= BIT·(1+10e) - 1 for e < 0 and s <= BIT·(1+e) - 1 for e >= 0.
- Assembler bounds (isa.md 10), read from the assembled image: the first sample's guard is armed <= b0 clk after the start edge, so s >= b0 is proven; the start guard is armed A clk after the stop sample (`.deadline 1`), so back to back needs s <= BIT·(1+10e) - A.
- Predicted pass region = all of these. Every predicted point must pass (else `make margin` fails); passes outside it are counted and shown.

SPI target (spi_tgt.s, mode 0):
- x: SCK period T (clk); y: CS fall to first sampling edge L (clk). Pass = three register reads correct, 4 slot phases x 2 edge extremes.
- Derived: L >= HOLD + 2 (CS fall seen, tick HOLD + 1 clk later drops earlier SCK edges); T >= 10 (the table byte's first bit is on MISO <= 10 clk after the 8th sampling edge, D081).
- Assembler: `.deadline` HOLD for the tick guard, 14 clk for the sampler re-arm: T >= 14 is the region where the sampler is never late.

CAN receiver (can2b.s, LISTEN=1, SJW=12, BIT 100; D520):
- x: sender bit-period error; y: sample point `SPP` (% = clk). Open-loop sender, three frames with long runs and mixed data; pass = the exact receive stream, 2 slot phases (the map 1,0,1,0 has only two) x 2 edge extremes.
- Theoretical boundary: a continuous-time sampler with hard sync at SOF and jumps <= SJW on recessive-to-dominant edges up to the CRC. No point may pass outside it (else `make margin` fails).
- Assembler: only the SOF sample has a static bound; there is no predicted pass region, and the report says so.

CAN resynchronisation at field ends (D521, closes the gap of D520):
- Cause (ISS trace at -1.5 %): the field processing (up to 39 clk after the DLC) delays the edge watch, an early edge is measured as late and the sample point moves the wrong way. Ordinary resyncs are within 1 clk; sample point placement and hard sync on SOF are not involved.
- Fix: once an early edge is seen in a frame, the receiver watches `~bus | tick` at the end of each field before processing it; until then it behaves as before. Plain SJW build only.
- Rejected: always watching at the field end (on-time edges after the tick were measured late); correcting only early edges there (+2.3 fell to +2.0 %); leaving the mode again on a late edge (the extra instructions raised the lowest usable sample point from 38 to 41 %).
- D524: the field start is skipped only when the field-end watch consumed its edge. Under D521 it was skipped for the rest of the frame, so late edges of a slower sender (arbitration) were never used.
