# 10BASE-T TX/RX block `jspe_eth` — RTL design note (2026-11-30)

Status: design note only, no src/ change. Proposes an opt-in block `jspe_eth` for 10BASE-T frames (802.3 clause 14 MAU signalling, Manchester, frames with FCS); every new configuration bit resets to 0, and with all of them 0 the chip is today's chip (signed-off build of D131). Decisions taken here are measured (ISS, RTL lockstep, yosys) or marked as estimates.

Inputs: ARCH.md, MEMMAP.md, PINS.md, ISA.md, HOSTIF.md; programs lp_tx.s, lp_rx.s, manchester.s, mii_tx.s, programs/eth_design.md; D081, D128–D131, D244–D246. `docs/inputs/eth/` (802.3 clauses 14 and 28, magnetics datasheet) was empty when this note was written: 802.3 figures below are quoted from memory and marked "(802.3, check)"; they must be checked before any RTL work.

Conventions as ARCH.md: clock *k* = interval between rising edges *k* and *k+1*; areas = `make area` (yosys, sg13g2 typical liberty); placed = synthesized x 1.458 (run 10 factor, BACKLOG 3.5); the 60 % limit is 724.9k µm² placed, run 10 = 457.9k (37.9 %).

## 1. No-RTL probe: Manchester from a micro-loop at clk = 20 MHz
(pending)

## 2. TX
(pending)

## 3. RX
(pending)

## 4. Frame storage
(pending)

## 5. Host and engine interface
(pending)

## 6. Timing
(pending)

## 7. Area
(pending)

## 8. Verification plan
(pending)

## 9. Schedule and recommendation
(pending)
