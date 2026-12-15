# IR drop — hand estimate (VERIF_PLAN §9)

This is a hand estimate, not a signed-off analysis. It covers the shipped SRAM build (D131; power grid as of D370; PSM of Gate 2 run 49389605957). PSM runs on that build again (D129, D370): it reports a worst IR drop of 0.38 mV (0.39 mV VPWR / 0.35 mV VGND in run 47765044466, before Gate 2), but without `VSRC_LOC_FILES` it treats the stripes as ideal sources and sees only rails and vias.

## Inputs
- Power: 10.0 mW (typ corner, 50 MHz, vectorless activity), so I = 8.33 mA. The Gate 2 run reports 10.86 mW (I = 9.05 mA, x 1.086): the tables below keep the 10.0 mW inputs, and the results are scaled in the note under them. The slow corner draws less (P ∝ V²). A 2× margin covers the fast corner and the worst protocol mix.
- Core: 1718.4 × 703.1 µm.
- PDN (TT template, `FP_PDN_MULTILAYER` 0): Metal4 stripes only, 2.1 µm wide at a 67.66 µm pitch (D058), 25 per net. Metal1 rails are 0.44 µm wide.
- Macro grid (D128–D130, D370): the 512x16 SRAM sits at the left edge, 4 rows up (y = 18.90 µm). pdngen stops the core stripes at the macro edges + halo, so src/pdn_cfg.tcl adds one Metal4 strap per macro supply pin box: VSS! and the 4 full-height VDD! columns join the stripes above and below (one die-height pin box each); the 16 split columns join VDD! (top 39 µm) to the stripe above and VDDARRAY! (the rest) to the rows below, never across the Metal4 OBS bar between them. Stripes cut by the macro are not pins. D060's 32 column straps feed the logic over the macro.
- Resistance (sg13cmos5l tech LEF): Metal4 0.103 Ω/□, Metal1 0.135 Ω/□, 20 Ω per via cut.

## Assumptions
- Current is spread evenly over the core and shared equally by the 25 base stripes; the macro straps and D060 straps only add paths, so ignoring them is pessimistic.
- Each stripe is fed from one die edge only (TT harness straps ignored).
- VPWR and VGND behave the same.

## Segments (per net, 1×)
| Segment | R | I | Drop |
|---|---|---|---|
| Metal4 stripe, distributed load, die centre (3/8·IR) | 34.5 Ω | 0.333 mA | 4.3 mV |
| same, far end (½·IR) | | | 5.8 mV |
| Via stack M1→M4 (3 × 20 Ω) | 60 Ω | 2.5 µA | 0.15 mV |
| Metal1 rail, halfway between stripes | 10.4 Ω | 1.3 µA | < 0.02 mV |

## Result (die centre)
| Case | Per net | VDD+VSS | % (per net) |
|---|---|---|---|
| Distributed, 1× | 4.5 mV | 8.9 mV | 0.4 % |
| Distributed, 2× | 8.9 mV | 17.9 mV | 0.7 % |
| Lumped I·R (VERIF_PLAN literal), 2× | 23.3 mV | 46.6 mV | 1.9 % |

At the Gate 2 power (x 1.086, linear in current): distributed 1× 4.9 mV, 2× 9.7 mV (0.8 %); lumped 2× 25.3 mV per net (2.1 %), 50.6 mV VDD+VSS (4.2 %). The power grid is unchanged (`src/pdn_cfg.tcl` is the same as at dc6012e).

**Pass:** VERIF_PLAN §9 allows ≤ 5 % per net (60 mV). Every case passes, and the worst combined VDD+VSS case (46.6 mV = 3.9 %; 50.6 mV = 4.2 % at the Gate 2 power) is also under 5 %. The rail and via terms together are under 0.2 mV, which matches PSM's 0.31 mV.

## Flop fallback (`-DJSPE_MEM_FLOP`, run 44625407065)
- 19.5 mW, 35 stripes per net at a 50 µm pitch: 0.464 mA per stripe.
- Distributed 1× 6.2 mV per net (0.5 %); lumped 2× 32.3 mV per net (2.7 %), 64.6 mV combined (5.4 %, over a 5 % combined reading, inside a 10 % combined budget). PSM: 0.29 mV VPWR / 0.27 mV VGND.

## Limits
- There is no vector-based activity file. A local hotspot at 2–3× average density moves only the rail and via terms, and they stay under 1 mV.
- The macro's internal grid is the vendor's; only its 40 supply columns and their joins to the core grid are ours (PSM: all shapes connected).
- The sheet resistance is the LEF typical value. At +30 % the literal 2× case is 30 mV, still a pass.
- Corners: only the typ-corner power was used; the slow corner runs at 1.08 V and should draw less.
- Static only: no di/dt or decap analysis.
