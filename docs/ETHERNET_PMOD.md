# Cleo 10BASE-T Ethernet Pmod: external parts

Design note, 2026-12-16. **Not built and not tested**: no board exists, and every Cleo result quoted here is simulation ([LIMITS](LIMITS.md)). Chip: Cleo, Tiny Tapeout, IHP 130 nm, 3.3 V digital I/O.

Scope. Cleo does the MAC and the digital PHY on chip: Manchester encode/decode, framing, CRC, link pulses. The Pmod holds only analog line parts: RJ45 + magnetics, TX line driver and resistor network, RX line receiver (comparator with hysteresis), termination, bias and ESD. There is no RMII/MII PHY chip and no MAC chip on the Pmod.

Marks used below:
- **[verify]**: number taken from a secondary source or an estimate. Check it against the primary datasheet or IEEE 802.3 before release.
- **[bench]**: value to confirm or trim on the first board.

What Cleo itself does, checked against the RTL and the programs, is in section 5.

---

## 1. Block diagram and pin table

### 1.1 Block diagram

```mermaid
flowchart LR
  subgraph CLEO["Cleo on TT demo board (uio Pmod)"]
    TXP["uio[0] TXP"]
    TXN["uio[1] TXN"]
    RXD["uio[2] RXD"]
  end

  subgraph PMOD["Ethernet Pmod"]
    PD["R10, R11 1 kΩ<br/>pull-downs"]
    BUF["U1 line driver<br/>SN74LVC125A<br/>2 gates per leg"]
    RG["R1-R4 15 Ω<br/>(one per gate)"]
    CBLK["C1, C2 1 µF<br/>DC block"]
    ESD["U3 ESD array<br/>TPD4E05U06"]
    TERM["R5, R6 2 x 49.9 Ω<br/>RX termination"]
    BIAS["VBIAS 1.65 V<br/>R7, R8 1 kΩ + 1 µF"]
    NET["Rin, Rf, Ra, Rb<br/>hysteresis network"]
    CMP["U2 comparator<br/>TLV3501"]
    RS["R9 33 Ω"]
  end

  subgraph JACK["J1 RJ45 MagJack LPJ0011FBNL"]
    XTX["TX transformer 1CT:1CT<br/>+ CMC"]
    XRX["RX transformer 1CT:1CT<br/>+ CMC"]
    RJ["RJ45 pins 1,2 (TX)<br/>3,6 (RX)"]
  end

  TXP -->|"① CMOS 0/3.3 V"| BUF
  TXN -->|"① CMOS 0/3.3 V"| BUF
  PD -.- BUF
  BUF -->|"② ±3.3 V diff"| RG
  RG -->|"③"| CBLK
  CBLK -->|"④ TD+/TD-"| XTX
  XTX -->|"⑤ 2.2-2.8 V pk on 100 Ω"| RJ
  RJ -->|"⑥ 0.585-2.8 V pk"| XRX
  XRX -->|"⑦ RD+/RD-"| TERM
  BIAS -.->|"⑧ 1.65 V via CT"| TERM
  TERM -->|"⑨"| NET
  NET -->|"⑩"| CMP
  CMP -->|"⑪ 3.3 V CMOS"| RS
  RS -->|"⑪"| RXD
  ESD -.- RG
  ESD -.- TERM

  classDef tx fill:#dbeafe,stroke:#1d4ed8,color:#1e3a8a;
  classDef rx fill:#dcfce7,stroke:#15803d,color:#14532d;
  classDef bias fill:#fef3c7,stroke:#b45309,color:#78350f;
  classDef prot fill:#fee2e2,stroke:#b91c1c,color:#7f1d1d;
  classDef mag fill:#ede9fe,stroke:#6d28d9,color:#4c1d95;
  class TXP,TXN,PD,BUF,RG,CBLK tx;
  class RXD,TERM,NET,CMP,RS rx;
  class BIAS bias;
  class ESD prot;
  class XTX,XRX,RJ mag;
```

Legend

| Colour | Path |
|---|---|
| Blue | TX data path (Cleo to line) |
| Green | RX data path (line to Cleo) |
| Amber, dashed | Bias (DC level, no data) |
| Red, dotted | ESD protection (shunt to GND) |
| Purple | Magnetics and connector (inside the MagJack) |

Steps

1. Cleo drives TXP and TXN as complementary 3.3 V CMOS. Between frames and link pulses it releases both pins, and R10 and R11 pull them low.
2. U1 buffers each pin into two paralleled gates, so the chip pads carry no line current.
3. One 15 Ω resistor per gate sets the source resistance and therefore the line amplitude (section 3).
4. 1 µF in each leg blocks DC so a stuck TXP ≠ TXN can never short the buffer through the winding.
5. The MagJack's 1:1 TX transformer puts 2.2–2.8 V peak differential on RJ45 pins 1/2.
6. The link partner's signal arrives on RJ45 pins 3/6 (0.585 V peak minimum at 100 m, about 2.5 V on a short cable).
7. The RX transformer passes it to RD+/RD−.
8. The RX centre tap and the termination midpoint sit at VBIAS = 1.65 V, so the comparator sees a signal centred mid-rail.
9. 2 × 49.9 Ω terminate the line in 100 Ω.
10. The resistor network sets the comparator window: RXD goes high above +400 mV, low below +130 mV (section 4).
11. U2 drives RXD (uio[2]) through 33 Ω. Cleo samples it on both edges of 40 MHz.

### 1.2 Pin table

Checked against the tt-demo-pcb layout (J15, a 2×6 female socket, footprint PinSocket_2x06_P2.54mm_PMODHost1A): pads 1–4 = uio[0..3], 5 = GND, 6 = 3V3, 7–10 = uio[4..7], 11 = GND, 12 = 3V3, which is the standard Pmod numbering. The Pmod therefore needs a male 2×6 right-angle header. From the placement coordinates, pins 1–6 are the row farther from the board edge, with pin 1 at the right-hand end seen from the top with the edge toward you. Confirm against the silkscreen when you first plug in.

| Pmod pin | Cleo pin | uio_oe | Pmod net | Function |
|---|---|---|---|---|
| 1 | uio[0] | 1 while sending, else 0 | TXP | TX positive, to U1 gates A1, A2 |
| 2 | uio[1] | 1 while sending, else 0 | TXN | TX negative, to U1 gates A3, A4 |
| 3 | uio[2] | 0 (in) | RXD | Comparator output via 33 Ω |
| 4 | uio[3] | n/a | NC | Spare. Can carry TX_OE_N to U1 /OE in a later revision (not needed for this design) |
| 5 | n/a | n/a | GND | Ground |
| 6 | n/a | n/a | 3V3 | Pmod supply |
| 7–10 | uio[4..7] | n/a | NC | Left free for other protocols |
| 11 | n/a | n/a | GND | Ground |
| 12 | n/a | n/a | 3V3 | Pmod supply |

Board-level notes:
- On tt-demo-pcb, uio[0..2] also go straight to the RP2350 (pins 26/27/28, GPIO25/26/27) and to the 1×3 header J6. There are **no series resistors** on any uio net. Keep RP2350 GPIO25–27 as high-Z inputs while the Pmod is in use, and leave J6 unconnected.
- RJ45 wiring is MDI (a NIC, not a switch): TX on pins 1/2, RX on 3/6. Cleo has no auto-MDIX. Use a straight cable to a switch, or to a PC whose NIC does auto-MDIX.

---

## 2. Bill of materials

Two build variants. **A (recommended)**: MagJack with integrated magnetics, which is the choice already made for this Pmod (LPJ0011FBNL). **B**: discrete transformer + plain RJ45, only if the MagJack can't be sourced.

Stock was read on 16 Dec 2026 from DigiKey and LCSC product pages. Several pages were cached copies from late Nov to mid Dec 2026. Mouser stock was read on 16 Dec 2026 where its pages loaded (some were cached copies from late Oct 2026): J0011D01BNL 3,331; H1102NLT 23,148; SN74LVC125APWR 21,825; TLV3501AIDBVR 9,825; LMV7219M5X/NOPB 2,899; SP3012-04UTG shows "restricted availability" with no count. Recheck everything before ordering.

### 2.1 Active parts and magnetics

| Ref | Part | Option 1 (stock seen) | Option 2 (stock seen) | Key spec | Why |
|---|---|---|---|---|---|
| J1 (A) | RJ45 + 10/100 magnetics | LINK-PP **LPJ0011FBNL**, LCSC C49274774 (49 pcs) | HanRun **HR911105A**, LCSC C12074 (34k+ pcs). DigiKey alternate: Pulse **J0011D01BNL** (2,062 pcs) | 1CT:1CT TX and RX, IL ≤ 1 dB, RL ≥ 20 dB 1–10 MHz, 350 µH OCL, 1500 Vrms, Bob Smith network inside (LPJ0011FBNL) | Magnetics, CMC and chassis termination in one footprint. 1:1 is what all common MagJacks offer. Pinouts differ between options: check each footprint. LPJ0011FBNL's datasheet labels the centre taps only as P4 and P5; P4 = TX CT, P5 = RX CT is likely but **[verify]** by continuity on a sample or with LINK-PP |
| T1 (B) | 10/100 transformer | Pulse **H1102NLT**, LCSC C18584 (64,270), DigiKey (15) | Pulse **HX1188NLT**, LCSC C9363 (65,890) | 1CT:1CT, 350 µH, 1.5 kV | Only for variant B |
| J1 (B) | RJ45, no magnetics | Amphenol **RJHSE-5380** (DigiKey 0, 1,440 due 22 Feb 2027) | Amphenol **RJHSE-5381**, LCSC C599446 (out of stock) | Shielded, THT | **Stock not confirmed for either.** Another reason to stay with variant A |
| U1 | TX line driver | TI **SN74LVC125APWR**, LCSC C7813 (40,015), DigiKey (41,572) | Nexperia **74LVC125APW,118**, LCSC C6059 (6,770) | Quad buffer, ±24 mA, tpd 2.5 ns typ at 3.3 V, abs max ±50 mA per output | Keeps line current off Cleo's pads. Two gates per leg halve the driver resistance and the current per gate |
| U2 | RX comparator | TI **TLV3501AIDBVR**, LCSC C193413 (8,390), DigiKey (10,972) | TI **LMV7219M5X/NOPB**, LCSC C283912 (18,836), DigiKey (10,651) | TLV3501: 4.5 ns, 2.7–5.5 V, push-pull, rail-to-rail in, 6 mV internal hysteresis, offset ±6.5 mV max. LMV7219: 7 ns typ, 2.7–5 V, push-pull, 7 mV hysteresis, input common mode only up to VCC − 1 V typ | Fast enough that its delay spread (a few ns) is well under one 12.5 ns sample of Cleo. Push-pull output drives RXD directly. TLV3501 has a shutdown pin (DBV pin 6, active high): tie SHDN to GND to enable. Enabled below (V+) − 1.7 V, shut down above (V+) − 0.9 V |
| U3 | ESD array | TI **TPD4E05U06DQAR**, LCSC C138714 (stock not shown on page) | Littelfuse **SP3012-04UTG**, LCSC C151304 (8,990) | 4 ch, 0.5 pF, 5.5 V standoff | Low capacitance, so it doesn't load the 10 MHz signal. Place it only on nodes that stay within 0–3.3 V (see 2.3) |

### 2.2 Passives (generic 1 % 0603 thick film, X7R ceramics; stock not checked, any major brand)

| Ref | Value | Qty | Where | Why |
|---|---|---|---|---|
| R1–R4 | 15 Ω 1 % | 4 | One per U1 gate output | Sets TX amplitude (section 3). Trim 10–22 Ω **[bench]** |
| R10, R11 | 1.0 kΩ 1 % | 2 | TXP to GND, TXN to GND, at the U1 inputs | Cleo releases both pins when idle and in reset. Without pull-downs U1's inputs float (section 3.5) **[bench]** |
| C1, C2 | 1 µF X7R 16 V | 2 | In series with TD+ and TD− | DC block (section 3.4) |
| C3 | 220–470 pF C0G, **DNP** | 1 | Across TD+/TD− at the transformer | Optional edge softening for EMI. Leave unfitted at first |
| C4 | 100 nF | 1 | TX centre tap to GND | AC reference for the TX winding |
| R5, R6 | 49.9 Ω 1 % | 2 | RD+ to mid, mid to RD− | 100 Ω line termination |
| R7, R8 | 1.00 kΩ 1 % | 2 | 3V3 to VBIAS, VBIAS to GND | 1.65 V bias, 500 Ω Thevenin |
| C5, C6 | 1 µF + 100 nF | 2 | VBIAS to GND | Holds VBIAS steady against feedback current |
| Rin+, Rin− | 1.00 kΩ 1 % | 2 | RD+ to U2 IN+, RD− to U2 IN− | Isolate the line from the feedback network, limit input clamp current |
| Rf | 13.0 kΩ 1 % | 1 | U2 OUT to IN+ | Positive feedback (window width) |
| Ra | 5.11 kΩ 1 % | 1 | 3V3 to IN− | Window offset (upward) |
| Rb | 41.2 kΩ 1 % | 1 | IN− to GND | Trims the offset |
| R9 | 33 Ω | 1 | U2 OUT to Pmod pin 3 | Damps the fast (1.5 ns) comparator edge on the trace |
| C7–C9 | 100 nF, 100 nF, 1 µF | 3 | U1 VCC, U2 VCC, Pmod 3V3 entry | Decoupling. Put U2's 100 nF right at the pin |
| P1 | 2×6 right-angle male header, 2.54 mm | 1 | Pmod plug | Standard Pmod |
| (B only) | 75 Ω × 2 + 1 nF 2 kV | 3 | Line-side centre taps to chassis | Bob Smith termination (inside the MagJack in variant A) |

### 2.3 ESD placement rule

U3 diodes clamp to GND, so a node that swings below 0 V would forward-bias them.

| Node | DC level and swing | ESD here? |
|---|---|---|
| U1 side of C1/C2 (after R1–R4) | 0 to 3.3 V | Yes, 2 channels |
| Transformer side of C1/C2 | About 0 V ±1.25 V | **No** (goes negative) |
| RD+, RD− | 1.65 V ±1.4 V max (0.25–3.05 V) | Yes, 2 channels |

Rule of thumb: the magnetics' 1500 Vrms isolation handles cable-side ESD. U3 protects the PHY-side parts against what gets coupled through and against handling.

---

## 3. TX: driving 10BASE-T from 3.3 V CMOS

### 3.1 Target (IEEE 802.3 clause 14)

| Parameter | Requirement | Source |
|---|---|---|
| Peak differential output into 100 Ω | 2.2 V to 2.8 V | 14.3.1.2.1 (UNH-IOL MAU test suite; TI DP83848: 2.2/2.5/2.8 V) |
| Harmonics, all-ones pattern | Each ≥ 27 dB below the 10 MHz fundamental | 14.3.1.2.1 |
| Transmitter return loss, 5–10 MHz | ≥ 15 dB | 14.3.1.2.2 |
| Idle (silence) level | 0 mV ± 50 mV | 14.2.1.1 |
| Link test pulse (NLP) | About 100 ns wide, every 16 ± 8 ms when idle, must fit Fig. 14-12 template | 14.2.1.1, TI DP83848 / DP83825 |

### 3.2 Calculation

Model: each leg is a Thevenin source swinging 0 or VCC through its resistance. With TXP and TXN complementary, the differential source is ±VCC with total resistance R_src = R_leg+ + R_leg−. With two gates in parallel per leg:

R_leg = (R_g + R_o) / 2, so R_src = R_g + R_o

where R_g is the per-gate resistor and R_o is one LVC gate's output resistance. With a 1:1 transformer into a 100 Ω line:

**V_line,pk = VCC × 100 / (100 + R_src) × 10^(−IL/20)**

Step 1, what R_src the spec allows (VCC = 3.3 V, IL = 0):

| Target V_line,pk | R_src = 100 × (3.3 / V − 1) |
|---|---|
| 2.8 V (max) | 17.9 Ω |
| 2.5 V (centre) | 32 Ω |
| 2.2 V (min) | 50 Ω |

Step 2, the driver's own R_o (SN74LVC125A datasheet, −40 to 85 °C):

| Datasheet point | Implied R_o |
|---|---|
| VOH ≥ 2.2 V at −24 mA, VCC = 3.0 V | ≤ 33 Ω (high side) |
| VOL ≤ 0.55 V at 24 mA, VCC = 3.0 V | ≤ 23 Ω (low side) |
| Typical at 25 °C, 3.3 V | about 10–15 Ω **[verify]**: neither TI's nor Nexperia's datasheet gives a typical figure, and the TI IBIS model couldn't be downloaded from here. The bench trim below covers it |

Step 3, choose R_g. Corners: typ = 3.3 V, R_o 12 Ω, IL 0.5 dB. Low = 3.135 V, R_o 33 Ω, IL 1 dB. High = 3.465 V, R_o 6 Ω, IL 0 dB.

| R_g per gate | V_line,pk typ | Low corner | High corner | Peak current per gate (typ) | R_src typ | Return loss typ |
|---|---|---|---|---|---|---|
| 10 Ω | 2.55 V | 1.95 V | 2.99 V | 13.5 mA | 22 Ω | 3.9 dB |
| **15 Ω** | **2.45 V** | **1.89 V** | **2.86 V** | **13.0 mA** | **27 Ω** | **4.8 dB** |
| 22 Ω | 2.32 V | 1.80 V | 2.71 V | 12.3 mA | 34 Ω | 6.2 dB |

**Pick: R_g = 15 Ω (4 resistors).** Typical 2.45 V sits in the middle of 2.2–2.8 V. Each gate carries about 13 mA peak, about half its 24 mA rating.

The corners fall outside 2.2–2.8 V because the datasheet R_o limits are wide. Real parts sit near the typical column. **[bench]** Put a 100 Ω resistor across RJ45 pins 1/2 (through a breakout), send all-ones, and measure peak differential with a differential probe. Move R_g within 10–22 Ω to land 2.4–2.6 V.

### 3.3 Why not drive straight from Cleo's pads

| Option | Problem |
|---|---|
| Cleo pins straight into resistors and transformer | Needs about 25 mA per pin at 3.3 V. TT's GPIO page rates the SKY130 pad at 4 mA. The IHP SG13G2 IO library has 4, 16 and 30 mA pad variants; which one ttihp uses for uio is **[verify]**. Even a 30 mA pad would run at its limit, so the buffer stays. The pad would sag and the amplitude would be unpredictable |
| 1:√2 step-up transformer, matched source | Matched gives 3.3/2 × 1.414 = 2.33 V with a proper 50 Ω reflected match, but no stocked 10/100 MagJack is 1:√2. A possible later improvement for return loss |
| **Buffer + 1:1 MagJack (chosen)** | Cleo's pads see only CMOS inputs. The amplitude is set by parts on the Pmod |

### 3.4 DC block and line states

| Item | Value and reason |
|---|---|
| C1, C2 = 1 µF per leg | Without them, a static TXP ≠ TXN (reset, bug, RP2350 fighting) puts 3.3 V across only R_src ≈ 27 Ω plus the winding's sub-ohm resistance. That's about 120 mA, over the 50 mA abs max per output. With them, DC current is zero. High-pass corner = 1 / (2π × 127 Ω × 0.5 µF) ≈ 2.5 kHz, far below 5–10 MHz. Rule: never DC-couple a CMOS driver into a transformer primary |
| Idle | Cleo releases TXP and TXN, R10 and R11 pull both to 0 → 0 V differential. Matches the 0 ± 50 mV silence requirement |
| NLP | TXP = 1, TXN = 0 for 100 ns (4 clocks at 40 MHz), then both released. Every 16 ms (8–24 ms allowed) while not sending frames |
| End of frame (TP_IDL) | Hold the positive level for at least 250 ns after the last bit (225 ns if measured down to 585 mV), then return to 0 V and stay within ±50 mV. Per 802.3 14.2.1.1 / 14.3.1.2.1, Fig. 14-10, as quoted in TI's DP83924B datasheet. Typical is 300 ns. Cleo holds it longer at 40 MHz (section 5) |
| Bit-rate accuracy | 10 Mb/s ± 0.01 % (±100 ppm) **[verify]**: TI's DP83924B specifies its 20 MHz reference at 0.01 %, but the 802.3 text itself wasn't readable from here. The 40 MHz clock must come from a crystal-derived source (RP2350 PLL from its crystal is fine). An RC oscillator won't do |

### 3.5 Pull-downs on TXP and TXN

`eth_tx.s` drives the pair only during a frame or a link pulse. One engine pin drives TXP and its inverse drives TXN, so the program cannot drive both low. It releases them instead, and the Pmod has to pull them down.

The pull-down also sets how fast a pulse ends. Estimate for about 30 pF on the net (two U1 inputs, the Cleo and RP2350 pads, connector and trace) **[verify]** and a U1 switching point near 1.4 V:

| R10, R11 | Pulse end delayed by | Current while driven high | Verdict |
|---|---|---|---|
| 10 kΩ | about 260 ns | 0.3 mA | No: a 100 ns link pulse would last about 360 ns |
| **1.0 kΩ** | **about 26 ns** | **3.3 mA** | **Start here.** Below the 4 mA of the weakest pad variant |
| 470 Ω | about 12 ns | 7 mA | Only if the pad strength is confirmed |

The falling edge is slow for an LVC input (about 20 ns/V at 1 kΩ). Check U1's input edge-rate limit **[verify]** and look for double edges at the end of a link pulse **[bench]**. A buffer with Schmitt-trigger inputs would remove the question.

### 3.6 Harmonics and return loss (not met, by design)

- A square ±V drive has its 3rd harmonic only about 9.5 dB below the fundamental. The spec wants 27 dB. Real PHYs shape the edge internally. C3 (DNP, 220–470 pF) adds a gentle pole near 16 MHz with 470 pF (R_src ∥ 100 Ω ≈ 21 Ω). It trims EMI but won't reach 27 dB.
- Source resistance 27 Ω against 100 Ω gives about 5 dB return loss vs the 15 dB required. In practice this matters little on short cables, because the far-end receiver is matched and there's little energy to re-reflect.

---

## 4. RX: line receiver, threshold, squelch, link pulses

### 4.1 Requirements (IEEE 802.3 clause 14)

| Parameter | Requirement | Source |
|---|---|---|
| Accept | Peak differential 585 mV to 3.1 V | 14.3.1.3.1; Intel 82555 datasheet |
| Reject (squelch) | Peak differential < 300 mV treated as no signal | 14.3.1.3.2; Intel 82555 datasheet |
| Jitter tolerance | Accept 13.5 ns jitter (wide pulses 73–127 ns, narrow 23–77 ns between zero crossings) | 14.3.1.3.1 (UNH-IOL) |
| link_test_min | 2–7 ms | 14.2.1.7 |
| link_test_max | 25–150 ms | 14.2.1.7 |
| link_loss | 50–150 ms | 14.2.1.7 |

### 4.2 Comparator choice

| | TLV3501 (Option 1) | LMV7219 (Option 2) |
|---|---|---|
| Propagation delay | 4.5 ns typ (20 mV overdrive), 7.5 ns at 5 mV | 7 ns typ |
| Supply | 2.7–5.5 V | 2.7–5 V |
| Output | Push-pull, 1.5 ns edges | Push-pull, 1.3 ns edges |
| Input range | (V−) − 0.2 V to (V+) − 0.2 V, so up to 3.1 V at 3.3 V. Worst IN+ peak here is about 3.07 V, just inside | Down to 0.2 V below GND, up to VCC − 1 V typ (VCC − 1.2 V min), about 2.1–2.3 V at 3.3 V |
| Internal hysteresis | 6 mV | 7 mV typ (2.7 V), 7.5 mV (5 V) |
| Verdict | **Use this.** Fastest, best-characterised | Fallback only with VBIAS lowered to about 1.1–1.2 V and the window resistors re-solved, because large signals at VBIAS 1.65 V exceed its input range (SOT-23-5, different pinout) |

Rule of thumb: pick a comparator whose delay spread over overdrive is well under one sample period. Here that's 12.5 ns (40 MHz, both edges). Both parts qualify. Slower "fast" comparators (40 ns class) add data-dependent delay and should be avoided.

### 4.3 Why an offset window (idle = low)

| Window type | Behaviour | Problem |
|---|---|---|
| Symmetric, ±V_th around 0 | Rises at +V_th, falls at −V_th. Clean timing (both edges delayed equally) | Every frame ends with a positive TP_IDL, so RXD stays **high** in idle. The next NLP is also positive, so it produces **no edge** and Cleo can't see link pulses |
| **Offset, both thresholds positive (chosen)** | Rises above +400 mV, falls below +130 mV. Returning to 0 V always brings RXD low | Some duty-cycle distortion on weak signals (4.5). Fine for short cables |

So in idle RXD = 0, a frame is a burst of edges, and an NLP is a clean, isolated high pulse about 100 ns wide.

### 4.4 Threshold calculation

Network:
- IN+ = RD+ through Rin (1.00 kΩ), plus output feedback through Rf (13.0 kΩ).
- IN− = RD− through Rin (1.00 kΩ), plus Ra (5.11 kΩ) to 3.3 V and Rb (41.2 kΩ) to GND.
- RD± = VBIAS ± V_d/2, with VBIAS = 1.65 V.

Node equations (comparator input current about 2 pA, ignored):

- V_IN+ = (V_RD+/Rin + V_out/Rf) / (1/Rin + 1/Rf)
- V_IN− = (V_RD−/Rin + VCC/Ra) / (1/Rin + 1/Ra + 1/Rb)

Solve V_IN+ = V_IN− for V_d with V_out = 0 (rising threshold) and V_out = VCC (falling threshold):

| Case | Rising (RXD 0→1) | Falling (RXD 1→0) | Window |
|---|---|---|---|
| Nominal, VCC 3.3 V | **+400 mV** | **+130 mV** | 270 mV |
| VCC −5 % (3.135 V) | +380 mV | +124 mV | ratiometric |
| VCC +5 % (3.465 V) | +420 mV | +137 mV | ratiometric |
| VBIAS 100 mV high | +388 mV | +118 mV | small CM sensitivity |

For reference, the plain symmetric version (Rf to IN+, IN− fed back to VBIAS through an equal Rf) gives V_th = ±(VCC/2) × Rin/Rf.

Check against the spec:

| Check | Result |
|---|---|
| Squelch: noise < 300 mV peak must not toggle RXD | Rising threshold ≥ 380 mV at worst VCC, so 80 mV margin |
| Accept ≥ 585 mV | Crosses 400 mV, so 165 mV margin |
| Idle returns low | Falling threshold +124 to +137 mV, above 0 V |
| Comparator offset (±6.5 mV max) | Under 2 % of the window, negligible |

Side effects (all small):

| Effect | Size |
|---|---|
| Input RC (Rin∥Rf ≈ 0.93 kΩ with about 7 pF pin + stray) | About 6 ns, corner about 25 MHz. Keep Rin within 1 kΩ |
| Signal attenuation at the pins (Rf/(Rin+Rf)) | 0.93, cancels in the threshold maths |
| DC current from Ra and Rf into the RD nodes | About 0.28 mA steady + 0.13 mA following RXD. Through the 500 Ω VBIAS divider this moves the common mode about 140 mV, which shifts the rising threshold by under 20 mV. That's why the bias divider is 1 kΩ/1 kΩ with 1 µF, not 10 kΩ |
| Input overdrive | RD± stay within 0.25–3.05 V. Rin limits clamp current far below the 10 mA the TLV3501 allows |

### 4.5 Timing distortion vs signal size

Rising edges are detected late (at +400 mV) and falling edges early (at +130 mV), so high pulses shrink. Estimate with a 10 MHz sine of peak A: t = asin(V_th/A) / (2π × 10 MHz).

| Received peak A | Rising delay | Falling advance | High pulse shortened by | vs 12.5 ns sample |
|---|---|---|---|---|
| 2.5 V | 2.6 ns | 0.8 ns | 3.4 ns | well inside |
| 1.5 V | 4.3 ns | 1.4 ns | 5.7 ns | inside |
| 1.0 V | 6.5 ns | 2.1 ns | 8.6 ns | inside |
| 0.75 V | 9.0 ns | 2.8 ns | 11.7 ns | about one sample |
| 0.585 V | 12.0 ns | 3.6 ns | 15.5 ns | over one sample |

Against Cleo's receiver: it accepts up to 12 ns of peak edge displacement, counted as half the pulse distortion plus the jitter ([LOG_INDEX](LOG_INDEX.md)). At 0.585 V the distortion alone takes 7.8 ns and leaves about 4 ns for jitter; at 1.0 V it takes 4.3 ns and leaves about 7 ns.

Rough cable estimate (Cat5e horizontal cable, 6.5 dB/100 m at 10 MHz per TIA/EIA-568-B.2 Table 5, 20 °C; patch cords and heat add loss; 2.45 V launch): 10 m ≈ 2.3 V, 30 m ≈ 2.0 V, 50 m ≈ 1.7 V, 100 m ≈ 1.2 V before inter-symbol effects. **Design target: ≤ 30 m.** Rule of thumb: keep the edge distortion under one sample of the receiver clock.

The decoder in Cleo follows the mid-bit edges with a slow loop (gain 1/8) and takes the bit from the edge direction, so it does not depend on a fixed sample point ([eth_rx.md](spec/eth_rx.md), section 3).

### 4.6 Squelch split: analog vs Cleo

| Layer | What it rejects |
|---|---|
| Analog window (this Pmod) | Anything under about 380 mV peak, so crosstalk and noise never toggle RXD |
| Cleo RTL | A frame starts only after 16 mid-bit edges in a row with alternating bits, then the start-of-frame delimiter. A single pulse never starts a frame |

### 4.7 Link pulse handling (needed for a link at all)

| Item | Note |
|---|---|
| Cleo sends NLPs | `eth_tx.s` sends one every 16 ms between frames. Without them the switch or NIC declares link fail and sends nothing |
| Checking the partner's NLPs | The receive block ignores them. `lp_rx.s` on another engine reports link up after 3 pulses spaced 4 to 100 ms and link down after 100 ms of silence. It has not been run together with `eth_tx.s` and the receive block |
| Fast link pulses (FLP) from autoneg partners | Bursts of 17–33 pulses (17 clock + up to 16 data), 62.5 ± 7 µs between pulse positions, every 16 ± 8 ms (clause 28, UNH-IOL). Treat as link activity, not data. The partner sees Cleo's plain NLPs and falls back to 10BASE-T half duplex by parallel detection |
| Duplex | Expect **half duplex** from a partner that autonegotiates. Cleo sends and receives independently and does not detect collisions, so a frame can be lost when both sides send at once |

---

## 5. What Cleo does today

Checked on 2026-12-16 against the RTL, the programs and their tests. Nothing here needs a change to the chip.

| Assumption of this design | Cleo | Where |
|---|---|---|
| Sends link pulses of about 100 ns every 16 ± 8 ms | Yes: 100 ns, every 16.06 ms when no frame is sent | `eth_tx.s`, `test_eth_tx.py` |
| Holds TP_IDL for at least 250 ns | Yes. The last high level lasts 400 to 500 ns at 20 MHz and **800 to 900 ns at 40 MHz** (up to one half-bit of the last data bit included). That is longer than the typical 300 ns, and an upper limit in 802.3 was not checked | simulator, `eth_tx.s` at both clocks |
| TXP and TXN both low when idle | **Only with R10 and R11**: the program releases both pins | `eth_tx.s`, section 3.5 |
| Receives with a comparator output that idles low | Yes | [eth_rx.md](spec/eth_rx.md), section 1 |
| Ignores isolated link pulses | Yes: no frame and no drop count | `test_eth_rx_iss.py` (RX4) |
| Samples RXD on both edges of 40 MHz | Yes. Receive works only at 40 MHz, so transmit must use its 40 MHz build (`CLK_HZ=40000000`). Both edges need a 50 % duty cycle: the RP2350's system clock must be an even multiple of 40 MHz (for example 80 MHz ÷ 2), which `host/examples/eth_arp.py` asserts. An odd divider such as 120 MHz ÷ 3 moves the falling edge by 4.17 ns and shortens the half-cycle path from 12.5 to 8.33 ns, a third of the receiver's 12 ns edge budget (not simulated: the models use a 50 % clock) | `jspe_eth_smp.v` |
| Corrects a swapped receive pair | No: there is no polarity correction. RD+ and RD− must be wired as in section 1 | `jspe_eth_dpll.v` |
| Detects collisions | No | [LIMITS](LIMITS.md) |
| Watches the partner's link pulses while frames run | Not tested together | `lp_rx.s`, section 4.7 |

---

## 6. Risks and limits

| # | Risk | Effect | Mitigation |
|---|---|---|---|
| 1 | **Compliance not claimed** | Harmonics (≥27 dB), TX return loss (≥15 dB) and the TX template are not met by design. 100 m reach not guaranteed | State "10BASE-T compatible, not compliant" in the docs. Demo on short cables |
| 2 | Cable length | Timing distortion grows as the signal shrinks (4.5) | Target ≤ 30 m Cat5e. Demo with 1–3 m |
| 3 | U1 inputs float when Cleo is idle or in reset | Random line drive, no clean silence | R10 and R11 (3.5). Cleo's link pulses are done in `eth_tx.s` |
| 4 | Clock accuracy | Over ±100 ppm, partner rejects frames; an uneven duty cycle eats the receiver's edge budget | Crystal-derived 40 MHz from an even divider (50 % duty) |
| 5 | Half duplex and collisions | Frames lost on a busy shared segment | Point-to-point to a switch port or PC. Cleo has no collision detection |
| 6 | No auto-MDIX | Link fails with the wrong cable to a non-MDIX peer | Straight cable to a switch. Most PC NICs auto-MDIX |
| 7 | Buffer R_o spread | Amplitude 1.9–2.9 V over datasheet corners | Trim R_g on the bench (3.2) |
| 8 | Demo-board sharing of uio pins | RP2350 fighting TXP/TXN, or series resistors slowing RXD | No series resistors on uio (checked). Keep RP2350 GPIO25–27 high-Z and J6 unconnected |
| 9 | Part supply | LPJ0011FBNL showed only 49 pcs at LCSC; some pages were cached copies | Footprint-check HR911105A / J0011D01BNL as drop-in fallbacks. Recheck stock before ordering |
| 10 | MagJack pin details | TX/RX centre-tap pins (P4/P5) not named TX/RX in the datasheet | Continuity-check a sample or ask LINK-PP before layout |

---

## 7. Sources

Standard and test references
- IEEE 802.3 clause 14 (10BASE-T), via UNH-IOL MAU Test Suite v5.2: https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/MAU_Test_Suite_v5.2.pdf
- UNH-IOL 10BASE-Te MAU Test Suite v1.1: https://www.iol.unh.edu/sites/default/files/testsuites/ethernet/CL14_MAU/10BASE-Te_MAU_Test_Suite_v1.1.pdf
- Intel 82555 datasheet (585 mV–3.1 V accept, <300 mV reject): https://www.manualslib.com/manual/77778/Intel-82555.html?page=26
- TI DP83848C electrical specs (10M TX 2.2/2.5/2.8 V, NLP 100 ns / 16 ms): https://www.ti.com/document-viewer/DP83848C/datasheet/specifications
- TI DP83924B datasheet (TP_IDL hold 250 ns, 225 ns to 585 mV; 0.01 % reference): https://media.digikey.com/pdf/Data%20Sheets/Texas%20Instruments%20PDFs/DP83924B.pdf
- UNH-IOL Clause 28 auto-negotiation knowledgebase (FLP timing): https://www.iol.unh.edu/services/testing/ethernet/knowledgebase/Clause_28_Auto-Negotiation.pdf
- TIA/EIA-568-B.2, Table 5 (Cat5e cable insertion loss)
- TI DP83825I datasheet (squelch timing qualification, NLP): https://www.ti.com/document-viewer/lit/html/SNLS638B/GUID-02EC4A6A-B7D7-45B8-AEAE-909D4E617FB9

Parts
- LINK-PP LPJ0011FBNL datasheet: https://m.rj45-modularjack.com/photo/rj45-modularjack/document/71925/LPJ0011FBNL.pdf
- LPJ0011FBNL at LCSC: https://www.lcsc.com/product-image/C49274774.html
- HanRun HR911105A at LCSC: https://lcsc.com/product-detail/Ethernet-Connectors-Modular-Connectors-RJ45-RJ11_HANRUN-Zhongshan-HanRun-Elec-HR911105A_C12074.html
- Pulse J0011D01BNL at DigiKey: https://www.digikey.ca/en/products/detail/pulse-electronics/J0011D01BNL/1036891
- Pulse H1102NLT at LCSC: https://www.lcsc.com/product-detail/C18584.html and DigiKey: https://www.digikey.com/en/products/detail/pulse-electronics/H1102NLT/2265467
- Pulse HX1188NLT at LCSC: https://www.lcsc.com/product-detail/C9363.html
- TI SN74LVC125A datasheet: https://www.ti.com/lit/gpn/SN74LVC125A ; LCSC: https://www.lcsc.com/product-detail/C7813.html ; DigiKey: https://www.digikey.com/en/products/detail/texas-instruments/SN74LVC125APWR/13499369
- Nexperia 74LVC125APW at LCSC: https://www.lcsc.com/product-detail/C6059.html
- TI TLV3501 datasheet: https://www.ti.com/lit/gpn/TLV3501 (specs incl. SHDN levels: https://www.ti.com/document-viewer/TLV3501/datasheet/specifications ; pins: https://www.ti.com/document-viewer/TLV3501/datasheet/pin_configuration_and_functions) ; LCSC: https://www.lcsc.com/product-detail/C193413.html ; DigiKey: https://www.digikey.cn/en/products/detail/texas-instruments/TLV3501AIDBVR/1669420
- TI LMV7219 datasheet: https://www.ti.com/document-viewer/LMV7219/datasheet/specifications ; LCSC: https://www.lcsc.com/product-image/C283912.html ; DigiKey: https://www.digikey.cn/en/products/detail/texas-instruments/LMV7219M5X-NOPB/367501
- TI TPD4E05U06: https://www.ti.com/product/TPD4E05U06 ; JLCPCB/LCSC: https://jlcpcb.com/partdetail/TPD4E05U06DQAR/C138714
- Littelfuse SP3012-04UTG at LCSC: https://lcsc.com/product-detail/TVS_Littelfuse_SP3012-04UTG_Littelfuse-SP3012-04UTG_C151304.html
- Mouser search pages (stock): https://www.mouser.com/c/?q=SN74LVC125APWR , https://www.mouser.com/c/?q=TLV3501AIDBVR , https://www.mouser.com/c/?q=LMV7219M5X%2FNOPB , https://www.mouser.com/c/?q=J0011D01BNL , https://www.mouser.com/c/?q=H1102NLT , https://www.mouser.com/c/?q=SP3012-04UTG
- Amphenol RJHSE-5380 at DigiKey: https://www.digikey.com/en/products/detail/amphenol-cs-commercial-products/RJHSE5380A1/4891457

Board
- Tiny Tapeout pinouts (uio rows): https://www.tinytapeout.com/specs/pinouts
- Tiny Tapeout GPIO (SKY130 pad 4 mA; no IHP figure): https://tinytapeout.com/specs/gpio
- Tiny Tapeout demo PCB files (layout and RP2350 sheet read at commit bbf3dd1): https://github.com/TinyTapeout/tt-demo-pcb
- IHP SG13G2 IO drive strengths: https://ihp-open-pdk-docs.readthedocs.io/en/latest/contents/io_library/02_drive_strength.html
