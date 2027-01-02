# Design decisions log

Every design choice, with its date, its reason and the option that was rejected.

- One section per decision, in the order of the numbers. Numbers were given out in ranges, so the dates are not always in order; some numbers are unused.
- Rejected is the option that was not taken. Cost is in cells, area, words or pins. Affects names the protocols or parts.
- Entries are a record: a later decision that replaces an older one says so, and the older one stays. Names of files are those of the day.
- A new entry goes to the end, in the same form.

| Decisions | Dates |
|---|---|
| [D001 to D050](#d001-to-d050) | 2026-11-14 to 2026-11-16 |
| [D051 to D131](#d051-to-d131) | 2026-11-16 to 2026-11-25 |
| [D200 to D250](#d200-to-d250) | 2026-11-25 to 2026-11-30 |
| [D251 to D300](#d251-to-d300) | 2026-11-30 to 2026-12-04 |
| [D301 to D350](#d301-to-d350) | 2026-12-04 to 2026-12-05 |
| [D351 to D400](#d351-to-d400) | 2026-12-05 to 2026-12-07 |
| [D401 to D450](#d401-to-d450) | 2026-12-07 to 2026-12-15 |
| [D451 to D500](#d451-to-d500) | 2026-12-08 to 2026-12-20 |
| [D501 to D550](#d501-to-d550) | 2026-12-08 to 2026-12-22 |
| [D551 and later](#d551-and-later) | from 2026-12-22 |

## D001 to D050

### D001

2026-11-14

- Host link ≤4 pins (prefer ≤3), on ui_in/uo_out only; all 8 uio reserved for protocols
- Rejected: host on uio; >4 pins
- Reason: RP2350 is wired to every pin so host pins are lost to protocols; uio is the only bidir/open-drain group
- Cost: 2–4 pins
- Affects: all

### D002

2026-11-14

- Runtime host data ≥250 KB/s, target ≥1 MB/s; program load speed unconstrained (≤1 KB)
- Rejected: per-transaction buffering only
- Reason: UART 1 Mbaud full duplex (≈200 KB/s) must stream without overrun
- Cost: link bandwidth + FIFO cells
- Affects: UART, monitor, WS2812, pattern-gen

### D003

2026-11-14

- Program memory = one 1 KB IHP SRAM macro; architecture must also run from a ≤256 B flop fallback with stated cell cost
- Rejected: flops only; latches
- Reason: macro ≈ order-of-magnitude denser; fallback de-risks flow/precheck failure
- Cost: ≈80k µm² macro or fallback cells (TBD in ARCH)
- Affects: all

### D004

2026-11-14

- UART full duplex at ≤1 Mbaud is MUST
- Rejected: SHOULD
- Reason: everyday use case; proves concurrency in v1
- Cost: ≥2 concurrent engines/contexts
- Affects: UART

### D005

2026-11-14

- External pull-ups on documented Pmod (4.7 kΩ, I2C 400 kHz); RP2350 internal pull-ups for 100 kHz demos only
- Rejected: on-chip pull-ups (unavailable)
- Reason: no analog/pull-up pads; internal pull-ups give slow tr
- Cost: 0 cells
- Affects: I2C, PS/2, CAN bench

### D006

2026-11-14

- Not-designed-in demos = WS2812 + Manchester TX/RX, post-freeze, zero RTL diff; stretch showcase CAN 2.0A vs RP2350
- Rejected: PS/2, JTAG as demo
- Reason: WS2812 tests cycle-exact output, Manchester tests edge-based clock recovery, CAN tests stuffing + arbitration
- Cost: 0 dedicated cells (by definition)
- Affects: WS2812, Manchester, CAN

### D007

2026-11-14

- Timing must close at 50 MHz (CLOCK_PERIOD 20); 60 MHz only if slack allows
- Rejected: commit to 60 MHz
- Reason: margin for SRAM read path and hold fixing
- Affects: all rate limits scale with clk

### D008

2026-11-14

- RP2350 is the default bus partner for all hardware demos/tests; v1 needs no external devices
- Rejected: external sensor/EEPROM boards
- Reason: zero BOM, reproducible by judges with only the demo board
- Cost: host firmware effort
- Affects: all

### D009

2026-11-14

- APPROVED 2026-11-15 (D017): architecture = Candidate B Cleo: 4 identical reactive engines, every 16-bit instruction is `guard : operation` held until the guard fires, 2 watchers per engine (LUT2 condition cells: abort or call), 1–2-instruction fetch-free micro-loop
- Rejected: A LANES (hardware bit lanes + per-field sequencer); C CONDUCTOR (one event-driven CPU + timed pin channels); eFPGA fabric (≈160 LUT sites)
- Reason: only candidate where un-anticipated bit behaviour is plain instructions while the edge response is still hardware-armed; all six roles and error injection are pure software; one engine verified once, instantiated ×4
- Cost: ≈8.7K synth / 10.9K placed + memory; reaction 2–3 clk
- Affects: all

### D010

2026-11-14

- APPROVED 2026-11-15 (D017) except the fixed-priority clause, superseded by D018; refines D003: program+table memory = one 1P 512x16 macro (1 KB, 45.3k µm², clk→DOUT 6.3 ns slow), single port shared by all engines with fixed priority E0>E1>E2>E3; fallback = 128x16 flops with registered read address (same 1-cycle interface)
- Rejected: 1024x8 (two reads per instruction); 256x32; dual-port 2P 512x16 (88.5k µm²); two macros; round-robin fetch
- Reason: one read = one instruction; smallest 1 KB macro; E0 never waits and the bound for E1–E3 is static (assembler reports longest unguarded run)
- Cost: 1.45 tiles, or ≈4.8K cells fallback; fetch loop has 12.8 ns of logic at 50 MHz
- Affects: all

### D011

2026-11-14

- APPROVED 2026-11-15 (D017): host link H1 = async serial with bit time ratio-locked to clk (16 clk at reset, 8 or 4 selectable), pins H_RX (ui), H_TX (uo), H_RDY (uo → host CTS); push model, escape-multiplexed streams, in-band events, no IRQ pin; program load by write-memory command
- Rejected: H2 SPI on 3–4 pins (pull model: needs 100s of bytes of on-chip FIFO or continuous host polling; H_MISO limited by the reaction floor); 2-pin link without ready (cannot stream 100 KB/s into a small FIFO from MicroPython)
- Reason: push + hardware back-pressure keeps FIFOs at 4 bytes and survives MicroPython GC pauses
- Cost: 3 pins; ≈0.6K link + 0.8K FIFOs; 312/625/1250 KB/s per direction
- Affects: all; UART FD streaming, WS2812, monitor

### D012

2026-11-14

- APPROVED 2026-11-15 (D017), events amended by D019: timing primitive = per-engine 16-bit down-timer with period reload, tick and tock (compare) events, one-shot tset, 8-bit fractional period, ÷1/16/256 prescale, optional hard-sync on a chosen edge; one clk = one instant for every engine
- Rejected: per-engine clock dividers with cycle-counted delays; global timebase with compare/capture channels (Candidate C)
- Reason: events instead of counted cycles give asymmetric waveforms, mid-bit sampling and clock recovery without protocol blocks
- Cost: ≈300 cells/engine
- Affects: UART, SPI/I2C controller, WS2812, Manchester, CAN, USB LS

### D013

2026-11-14

- APPROVED 2026-11-15 (D017): bit plane = taps on the engine shift stream (parity, run-length with limit, differential in/out) + one shared 32-bit programmable LFSR + timer capture; no line-code, stuffing or framing engines
- Rejected: fixed NRZI/Manchester/stuffing/CRC pipeline per lane (Candidate A)
- Reason: new protocols stay program-only; a tap costs one branch per bit instead of a hardware mode
- Cost: ≈150 cells/engine + ≈200 shared
- Affects: parity: UART, PS/2, SWD; run: CAN, USB, HDLC; LFSR: CAN, USB, Modbus, SMBus PEC, Ethernet; capture: IR RX, autobaud, monitor

### D014

2026-11-14

- APPROVED 2026-11-15 (D017): pin model = 4 logical pins per engine bound to any synchronized input; each physical output has exactly one owner (engine, logical pin) and a mode (push-pull / open-drain / inverted); host-only drive-enable mask
- Rejected: engine-side output binding with OR/priority resolution; fixed pin roles
- Reason: no drive conflict by construction; pin-relocatable programs; the mask is the hardware no-drive guarantee for monitor mode
- Cost: ≈500 cells pin plane + ≈110/engine
- Affects: all; monitor

### D015

2026-11-14

- APPROVED 2026-11-15 (D017), corrects the fallback cost in D010: plan the 128x16 flop fallback at ≈7.7K cells; logic cap ≤14K placed cells
- Rejected: keep the 4.8K hand estimate (2.3 cells/bit)
- Reason: measured beats estimated; Cleo + fallback = 11.4K + 7.7K = 19.1K, still ≤ 22K
- Cost: headroom 2.9K instead of 6.3K
- Affects: all

### D016

2026-11-14

- APPROVED 2026-11-15 (D017): host-link block capped by area only, 24.0k µm² excluding FIFOs (D079; the original 1.0K-cell cap dropped 2026-11-18, user decision: area is the criterion): load, read-back, stream mux, halt/run/step, register read; no CRC-framed protocol and no breakpoints in v1; load integrity by read-back or a checksum from the shared LFSR
- Rejected: feature-rich framed controller
- Reason: cells go to engines, not to the loader
- Cost: ≤ 24.0k µm² (measured 23 770, 1 539 cells)
- Affects: all

### D017

2026-11-15

- User approved Candidate B Cleo (D009) with changes D018–D020.
- Approved as proposed: D011–D016, and D010 except its fixed-priority clause (→ D018).
- Confirmed: 4 engines; 1P 512x16 macro + 128x16 flop fallback; 3-pin host link (H_RX, H_TX, H_RDY); v1 exclusions of docs/history/arch_candidates.md §7; 16- vs 8-bit data path settled in 2b with numbers
- Rejected: A LANES, C CONDUCTOR (as D009); fixing the data-path width now
- Reason: user decision closing phase 2a
- Cost: ≈9.7K synth / 12.1K placed, 19.8K with fallback (was 9.1K / 11.4K / 19.1K)
- Affects: all

### D018

2026-11-15

- Supersedes the fixed-priority clause of D010.
- Memory port = strict time division: free-running 2-bit slot counter, engine Ei owns every clock with slot = i (one fetch or table access per engine per 4 clk; an unused slot may serve the host, never another engine); 1-instruction prefetch buffer per engine; instructions execute only from the instruction register.
- Guaranteed on every engine regardless of the others: prefetched successor armed 1 clk after a guard fires (always if the firing instruction was armed ≥4 clk); otherwise request → armed in 2–5 clk, worst case 5 = 3 slot wait + 2 read; j un-prefetched words ≤ 4j+1 clk; table access 2–5 clk
- Rejected: fixed priority E0>E3 (bound for E1–E3 depends on other engines' programs; E0 special); work-conserving round-robin (same worst case, better average, but an engine's timing would depend on its neighbours' activity: no per-program bound, no isolation); execute-from-SRAM bypass (saves 1 clk, puts 6.3 ns back on the execute path); dual-port macro
- Reason: fixed latency → the assembler bound is static per program (4 clk per un-prefetched word + 1) and the grant is provable as grant_i ⇔ slot = i; engines are timing-isolated, so a program verified alone stays valid in any mix
- Cost: ≈60 cells/engine; unguarded code 1 instruction per 4 clk (E0 was 1 per clk); execute path ≈14 → ≈8 ns
- Affects: all; figures for SPI target, UART RX, I2C target in docs/history/arch_candidates.md §10.5

### D019

2026-11-15

- Guard events are latched (amends D012, closes the "instantaneous vs latched" question): per engine one sticky flag per event (rise/fall of 4 logical pins, tick, tock); set while the engine is busy (fetching, executing, memory access), consumed by the guard that names it, held clear while a guard is armed and waiting; a late instruction answers late, never misses.
- Each flag records a second event; a guard consuming such a flag sets the engine's sticky overrun flag (host-visible, program-testable).
- Host data = FIFO level, a byte at a full FIFO sets the same flag.
- Timer restart clears the tick/tock flags
- Rejected: instantaneous events (an edge is lost if its guard is not loaded yet); flags that also latch while a guard waits (data edges of one UART frame fire the next start guard and raise overrun every frame; a program flush races with a real edge); overrun raised on arrival (false alarms from events the program is not waiting for)
- Reason: fetch latency (D018) may delay a response but must not drop an edge; overrun is the run-time witness of the assembler's static bound
- Cost: ≈80 cells/engine (21 flops)
- Affects: all edge- and timer-driven roles: SPI/I2C target, UART RX, Manchester RX, monitor

### D020

2026-11-15

- Phase 2b evaluates a minimal shift-on-edge assist (S shifts one bit on a selected edge of a selected logical pin with no instruction fetch) to raise SPI target above 4 MHz; adopt only if ≤500 cells for all four engines together and protocol-agnostic, otherwise log the rejection reason here.
- The evaluation includes launching MISO from the sampling edge and overlapping word-boundary work with shifting, because the micro-loop is already fetch-free and the 4 MHz limit is the synchronizer + pad round trip (50–70 ns vs a half period)
- Rejected: adopt now without numbers; an SPI-specific shifter
- Reason: user request; SPI target 4 MHz is a SHOULD and must not be bought with protocol-specific RTL
- Cost: 0 now; ≤500 cells if adopted
- Affects: SPI target; any edge-clocked serial role (I2C target, PS/2, JTAG TAP, SWD)

### D021

2026-11-15

- Extends D020's 2b evaluation scope: also evaluate a load-time solo-mode bit that gives one active engine every memory slot (other engines halted), set only at program load so the fetch bound stays static per configuration (solo: no slot wait, request → armed 2 clk instead of ≤5); adopt only if cheap, otherwise log the rejection reason.
- Also recorded: user confirmed D019's latch scope (flags latch only while busy, overrun on consuming a doubled event) and D020's reading of ≤500 cells as all four engines together
- Rejected: adopting it now without numbers; run-time slot donation (work-conserving, rejected in D018: timing would depend on other engines' state)
- Reason: a single-protocol configuration should not pay the 4-clk slot period; a load-time bit keeps the D018 guarantee (static, provable per configuration)
- Cost: 0 now; 2b states cells and any new timing path
- Affects: SPI target register lookup; any single-engine high-rate program

### D022

2026-11-15

- Data path = 16 bit (S, R0–R2, ALU); closes the 8- vs 16-bit question left open in D017
- Rejected: 8-bit data path with only the timer at 16 bit
- Reason: 9-bit addresses, 16-bit timer constants, 9-bit UART and I2C words and 16-bit SPI words fit one register; the execute path is ≈8 ns either way since D018, so only area argued for 8 bit
- Cost: +≈290 synth cells/engine (1.45K placed, 7 % of the total); I2C controller would grow from 38 to ≈50 words at 8 bit
- Affects: all; UART 9-bit, I2C 9-bit word, SPI 16-bit, CRC-16

### D023

2026-11-15

- Instruction formats: E (pin/shift instant: two pin actions, sample, loop bits), JP (pin-level jump, rel7) and GM (move, stream, timer, control) carry a 4-bit guard in bits [3:0]; JF (flag jump, rel7), IM (8-bit immediate) and RX (ALU, memory, configuration, absolute jump/call) have no guard field and behave as `always`
- Rejected: 4-bit guard + 4-bit operation + 8-bit operand in every word (2a sketch: two words where one was assumed); guarded jumps with absolute targets (18 bits); one pin per instruction
- Reason: an instant that must be cycle-exact (pin action, sample, capture, timer start, pin-level branch) keeps its guard; pure computation never waits
- Cost: decode ≈170 cells/engine as budgeted; conditional jumps reach ±64 words
- Affects: all

### D024

2026-11-15

- Micro-loop = 2 loop bits inside the E instruction (rep / head / tail), ended by the shifter's bit counter at the word boundary; no loop header word and no count operand
- Rejected: `loop n {…}` header word (one more un-prefetched fetch on every turnaround); an iteration counter separate from the bit counter
- Reason: loop entry costs no fetch; the exit lands on the word boundary on either instruction of a pair (SPI target must leave after the sample, not after the launch)
- Cost: ≈15 cells/engine; an instruction that does not shift repeats until a watcher or the host stops it
- Affects: all bit loops

### D025

2026-11-15

- The prefetcher follows unconditional jumps (folded in the buffer, never executed); prefetch depth stays 1 as in D018
- Rejected: depth-2 prefetch queue (≈45 cells/engine); a loop cache that re-arms the last loop instruction without a fetch (stale-copy hazard)
- Reason: folding plus D024 keeps every MUST turnaround inside the bound with one buffer; depth 2 only helps SPI target multi-byte reads at 4 MHz in the four-engine slot map, which the solo map covers
- Cost: ≈40 cells/engine (9-bit target adder shared with jumps)
- Affects: UART RX (start guard armed 1 clk after the stop sample up to 3 Mbaud); every loop closed by jmp

### D026

2026-11-15

- Outcome of D020: adopt the follow pin state with sample-before-drive order inside an instant, and word-boundary auto-transfer (apush/apull keep a micro-loop running); reject a separate autonomous shift-on-edge unit
- Rejected: autonomous shifter armed by one instruction (≈60–75 cells/engine, a second mechanism for what the micro-loop does, S would change under a running instruction); a table read with a fused pin action
- Reason: the micro-loop already shifts on an edge without a fetch; the limits were the pad round trip and the word boundary; both adopted features are protocol-agnostic (any shifted stream, controller or target, edge- or timer-paced)
- Cost: ≈35 cells/engine, 140 total (limit 500); SPI target 4 MHz with command lookup, ≈6 MHz in solo, 6.25–8 MHz streaming
- Affects: SPI target and controller, Manchester, I2C target, any stream

### D027

2026-11-15

- Outcome of D021: host register SLOTMAP (4 x 2 bit, slot → engine), writable only while all engines are stopped; default one slot per engine, 0x00 = solo
- Rejected: a single solo bit (no two-engine maps); run-time slot donation (rejected in D018)
- Reason: same cost as a solo bit plus one 4:1 mux; the grant stays a function of the counter and a load-time constant, so the fetch bound is static per configuration: 2 + (largest slot gap − 1) clk
- Cost: ≈30 cells; +0.5 ns on the address path
- Affects: SPI target lookup, single-engine high-rate programs, two-engine UART full duplex

### D028

2026-11-15

- Timer refined (D012): tock = programmable phase, tick = zero; `tsync` periodic, `tset r` one-shot; sync rule in two forms: hard sync on every selected edge, or windowed (an edge starts a one-shot only when the timer is stopped or past tock).
- Program idiom: tock ends a phase, tick is its deadline and goes to a watcher
- Rejected: a second timer per engine for timeouts; a dedicated non-retriggerable one-shot or line-code block
- Reason: one timer gives phase timing and a watchdog together (I2C stretch timeout, Manchester end of frame); the windowed sync is bi-phase clock recovery without protocol hardware
- Cost: ≈240 cells/engine (was 300)
- Affects: I2C controller, Manchester RX, UART RX, CAN, USB LS

### D029

2026-11-15

- Shifter model (D013 refined): S holds a right-aligned word of 1–16 bits, zero above; direction and input pin are configuration; taps B, PAR (per word), RUN with limit, differential, shared-LFSR step; the `q` pin action drives a configured alternate source (parity, inverted data, stuff bit, last sampled bit); `mis` = input level ≠ last driven data bit
- Rejected: fixed MSB alignment with byte selects on push/pull; one pin-action opcode per source
- Reason: any word length is right-aligned for push and compare without shift code (UART 5–9 bits, I2C 9-bit word); one action code covers four sources
- Cost: ≈190 cells/engine
- Affects: all; UART parity; CAN/USB stuffing; CAN/I2C arbitration

### D030

2026-11-15

- Configuration and start go through the ISA: `wcfg` writes engine/shared configuration from a register, the host injects instructions into a stopped engine (EXEC), initialisation code is not stored in memory
- Rejected: a host configuration bus with read-back muxes; initialisation code in program memory
- Reason: no second access path to engine state, the host link stays small, the 128-word fallback is spent on steady-state code; baud rate, address and pins change without reassembly
- Cost: ≈40 cells/engine for exec; 0 memory words for initialisation
- Affects: all

### D031

2026-11-15

- Host link details (D011): 8N1, 16/8/4 clk per bit; H_RX = ui_in[3], H_TX = uo_out[4], H_RDY = uo_out[5] active low (RP2350 UART1 TX/RX/CTS in the demo-board GPIO map); ESC = 0x1B; SEL/STOP/RUN/STEP/RST with 4-bit engine masks, EXEC, WRMEM, RDMEM, WRREG, RDREG, SYNC; events travel in the engine's TX FIFO (9th bit); a break resets the parser
- Rejected: link on ui_in[7]/uo_out[0] (kept for the UART demo, RP2350 UART0); length-prefixed packets
- Reason: TT-recommended UART pins with hardware CTS on the same host UART; escape framing keeps single-stream efficiency ≈100 %
- Cost: 3 pins; link ≤1.0K cells (D016)
- Affects: all

### D032

2026-11-15

- Watchers fire on the rising edge of their condition cell (LUT2 of two of 16 signals: 4 levels, 4 rises, 4 falls, tick, tock, mis, hrx); modes off / abort / call (L ← preempted PC); watcher 0 wins a tie; a cell also serves as level guard c0/c1 and jump condition
- Rejected: level-triggered watchers with re-arm instructions (livelock on level conditions, a window where a second START is missed); sticky flags for c0/c1 guards (stale levels)
- Reason: edge trigger needs no arm/disarm protocol
- Cost: ≈130 cells/engine
- Affects: I2C target START/STOP, SPI target CS abort, timeouts, CAN

### D033

2026-11-15

- Pin plane details (D014): 5-bit bind source (16 pads, 8 signal flags, constants) plus input invert per logical pin; pad configuration {en, od, inv, engine, logical pin} is host-only; optional three-equal-samples filter per input; host-link pads fixed
- Rejected: signal flags as a separate guard class; per-engine output binding
- Reason: signals reuse the pin level/edge/guard machinery; SPI modes 0–3 and UART inversion become configuration bits
- Cost: ≈520 cells pin plane, ≈150 cells/engine
- Affects: all; monitor; SPI modes

### D034

2026-11-15

- Table access: `ld`/`st` with base R0–R2 or S and modes [rb], [rb+1]!, [rb+S], [rb+S]! (pre-indexed, optional write-back); all effects at completion; no absolute-address form
- Rejected: post-increment; an absolute 9-bit address operand (12 bits of encoding)
- Reason: one adder serves address and write-back; `ld S,[R1+S]!` followed by `ld S,[R1+1]!` is the whole register-device turnaround
- Cost: 0 extra cells (ALU adder)
- Affects: SPI target register device, lookup/EEPROM emulation, capture buffers

### D035

2026-11-15

- `smp` (sample without shifting) also adds its bit to PAR, without restarting it; the bit does not enter S, N or the LFSR
- Rejected: shifting the parity bit into a longer word and masking it in software (+3 words, no 9 data bits + parity); a dedicated parity-sample opcode
- Reason: UART RX parity check is `@tock : smp` + `jpar` for every word length; the same sample serves ACK and stuff bits
- Cost: ≈2 cells/engine, 0 words
- Affects: UART RX parity; I2C ACK, CAN/USB stuff bit sampling

### D036

2026-11-15

- Assembler bound check per path: `.deadline n` = straight-line path after a guarded instruction, `.deadline n, label` = path taking the first conditional jump to `label`; several lines may follow one instruction; n is the claimed bound, events must be spaced ≥ n + 1 clk.
- Also: comparison operators in expressions, `loop { }` may span lines
- Rejected: one `.deadline` covering every path (cannot say "next bit 6 clk, next byte 14 clk")
- Reason: every turnaround path of a paper program carries its own static bound
- Cost: assembler only, 0 cells
- Affects: all programs with a host-data branch (UART TX, WS2812, Manchester)

### D037

2026-11-15

- An engine's `wcfg SIG` is a set request for the 1 bits and a clear request for the 0 bits, merged with the other engines by the jspe_sig rule (clear beats set, toggle last); lowest-engine-wins applies to LFSR/POLY/LFCFG only
- Rejected: a write-all port with engine priority in jspe_sig
- Reason: isa.md 8.9 and arch.md 2.6 disagreed; one resolution rule, no extra port
- Cost: 0 cells
- Affects: inter-engine signals

### D038

2026-11-15

- Manchester RX end-of-frame deadline = 2 bit times after the last accepted edge (was 1.5).
- Timer rule made explicit: a start replaces the count step of its clock
- Rejected: 1.5-bit deadline; requiring every frame to begin with a 1
- Reason: a frame whose first edge is a bit-boundary edge (first bit 0, line idle low) locks half a bit off; the correcting edge then arrives exactly 1.5 bits later, in the deadline's own clock, and reported a false end of frame (shown with a timer-level model for the 0x55 preamble); with 2 bits the receiver re-locks inside the preamble
- Cost: program constants only, 0 cells
- Affects: Manchester RX

### D039

2026-11-15

- UART TX 1.5 stop bits = `@tock : tsync` half a bit into the stop bit: the bit grid moves by half a bit and the next start bit begins exactly 1.5 bits after the stop edge, frames stay back to back
- Rejected: timer at half-bit period with two ticks per bit (twice the tick instructions, half the maximum baud rate)
- Reason: one word, same program structure, all three stop lengths are options of one file
- Cost: 1 word
- Affects: UART TX

### D040

2026-11-15

- UART timing is specified by three criteria (user decision): mean baud error ≤ ±1 % over a frame; every bit within 1 clk of the nominal bit time; stop-bit sample point drift within ±(BIT/2 − 2 clk), for TX against a nominal-rate receiver and for RX against senders at −2 %, 0, +2 %.
- Replaces "generated bit time within ±1 % of nominal" and "samples near bit centre" in requirements.md 4; tests U1, U4, U5, U9
- Rejected: ±1 % on every single bit (not reachable at 50 MHz for non-integer ratios: 921 600 baud = 54.25 clk gives bits of 54 and 55 clk, −0.5 / +1.4 %); every edge within 1 clk of an ideal grid (rounding of `frac` can exceed it by 0.02 clk)
- Reason: states what a UART partner needs: rate accuracy, bounded per-bit jitter, and a stop sample inside the stop bit with 2 clk of synchronizer margin; all three hold in a timer-level model at 1 200 baud–1 Mbaud and at 3 Mbaud
- Cost: 0 cells. With the prescaler (300 baud, SHOULD) the per-bit limit is one timer step (16 clk)
- Affects: UART TX, RX

### D041

2026-11-15

- i2c_ctrl.s keeps no arbitration-lost check (Phase 3 review, docs/history/review.md 3)
- Rejected: `jmis` after `shin` (1–2 words: wrong, MIS is also true in the ACK slot of every write and on every 0 bit of a read); a flag-qualified check (5–6 words, +12 clk in the SCL-high path, no free condition cell)
- Reason: multi-controller arbitration is out of scope for v1 (REQUIREMENTS 7) and a stretch primitive (REQUIREMENTS 6); MIS/`jmis` exist for it; the host already detects a lost arbitration as "returned byte ≠ written byte"
- Cost: 0 words
- Affects: I2C controller

### D042

2026-11-15

- I2C SDA hold is a program constant, no hardware: i2c_ctrl.s gets `THD` (default 12): `tset P` + `@tock : p1 <- d` delays each data change to THD + 3..6 clk (300–360 ns) after SCL is driven low; `TLOW` 80 → 72 keeps tLOW at 91–94 clk and the bit period at 126–144 clk; `THD` 0 restores the short form (needed for 1 MHz).
- The target keeps its fused change (2–3 clk after an external SCL fall); a held form exists (windowed timer sync on SCL fall, `@tick` data edges, +3 words) and is left to the user (docs/history/review.md 7)
- Rejected: a configurable hold in jspe_epins or the pad plane (protocol-specific delay line, ≈ 20 cells per engine); leaving 60–120 ns (legal by tHD;DAT ≥ 0 but below the 300 ns internal hold UM10204 asks of a transmitter; a device with a lower SCL threshold can see START/STOP on a slow SCL fall)
- Reason: the timer one-shot already provides it; P is unused in this program
- Cost: +1 word (41), 0 cells
- Affects: I2C controller

### D043

2026-11-15

- i2c_tgt.s `TSU` default 13 → 20: SCL is released TSU + 4 clk = 480 ns after the first bit of a read byte is put on SDA (was 340 ns, less than the 300 ns bus rise + 100 ns tSU;DAT of Fm; 60 for Sm with a 1 µs rise). i2c_ctrl.s returns its two bytes with `tstop`, `@htx : push`, `@htx : pushh` instead of unguarded pushes
- Rejected: keeping 13 (a released 1 is still rising when SCL is released); dropping the byte with OVR when H_TX is busy
- Reason: setup must include the rise time of a released line; SCL is low at the byte end, so waiting for the host costs nothing and the stopped timer cannot raise a false deadline
- Cost: +1 word in i2c_ctrl, 0 cells
- Affects: I2C target, I2C controller

### D044

2026-11-15

- Host link receive: after a stop-bit error the receiver waits for H_RX high before it accepts a start bit.
- H_RDY switches to the new stream at the stop sample of the `SEL` byte; the host leaves one byte time (or repeats `SEL`) before the first data byte; a host with hardware CTS switches flow control off to send `ESC STOP` to a blocked stream
- Rejected: restart in the next clock (the tail of an 11-bit break arrives as 0xFF in the selected stream); a "select none" operation; flow control that also covers commands
- Reason: break + `SYNC` is the documented recovery and must not inject data; a stream can be left full, so the first byte after `SEL` needs a valid H_RDY
- Cost: ≈ 3 cells in jspe_link
- Affects: all (host link)

### D045

2026-11-15

- `STOP` cancels an injected instruction that has not completed (`xm ← 0`, `irv ← 0`); `EXEC`, `RUN`, `STEP` to an engine with one pending are ignored and reported as a link error
- Rejected: leave it to `RST` (wipes the configuration that the injected sequence was building); let `RUN` override a pending injection (two meanings for one completion)
- Reason: an injected `@hrx : pull` or `@never` otherwise locks the engine
- Cost: ≈ 5 cells per engine
- Affects: all (load and debug)

### D046

2026-11-15

- Sequencer and FIFO corner rules fixed before the ISS is written:
- (1) PC = address of the instruction in IR or, IR empty, of the word being fetched for it; every advance does PC ← FP, FP ← FP + 1;
- (2) a watcher cancels an `ld`/`st` in any clock up to and including its completion clock;
- (3) a granted memory access finishes even if the engine is stopped meanwhile, an ungranted request is withdrawn and raised again after `RUN`;
- (4) a timer start clears the tick/tock flags including a pulse live in that clock, an abort clears events live in its clock;
- (5) FIFO limits follow the registered levels (write to full ignored even with a pop in the same clock, pop of empty ignored even with a write);
- (6) a following pin does not update LD
- Rejected: leaving each to the ISS author (RTL and ISS would then agree with each other but not with a second reading of arch.md)
- Reason: docs/history/review.md finding 8: each case had two defensible readings
- Cost: 0 cells
- Affects: all

### D047

2026-11-15

- Assembler builds one image from several source files: labels and `.equ` names are file-local; `-D [file.s:]NAME=expr` overrides `.equ`; `--mem n` rejects words at addresses ≥ n; address or pad overlaps are errors; `.pad PIN, pK` takes the current engine.
- Every paper program defines `ENG` and `ORG` (manchester: `ENG_TX/RX`, `ORG_TX/RX`)
- Rejected: one file per image with all programs pasted together (labels `idle`, `BIT`, `stop` clash; variants by editing); relocation by a linker step
- Reason: the concurrency demo needs UART TX/RX and the SPI target on E1–E3, the fallback build needs i2c_tgt below 128 (144 aliased onto uart_rx at 16), and VERIF_PLAN A4 needs every variant from unchanged sources
- Cost: assembler only, 0 cells, 0 words
- Affects: all programs; concurrency demo C1; fallback build

### D048

2026-11-16

- ISA trimmed after the Phase 3 review (user decision): `stgl`, `sbc`, `swap`, `not` and `wcfg SIG` are removed; their encodings are undefined and trap (GM sub 2 k = 4; ALU ops 3, 13, 14; `wcfg` index 21).
- Kept: `adc`, `halt`, `rcfg SIG`. 67 instructions, 3 416 undefined words.
- `jspe_sig` becomes `G' = (G | S) & ~C` with no toggle term and no engine write port; isa.yaml gains an `undefined:` list for words inside a listed instruction.
- Supersedes D037 (the `wcfg SIG` merge rule)
- Rejected: keeping all 71 (no paper program uses the five; cost sits in the datapath: 16-bit result-mux inputs, the toggle XOR tree, an 8-bit value path per engine); renumbering the ALU operations (churn in every table for no gain); also dropping `adc`, `halt`, `rcfg SIG` (user keeps them)
- Reason: replacements exist: `sset` + `sclr` or a memory mailbox for signalling, `push`/`pushh`/`pull`/`pullh`/`lih` for byte order, `xor` with a constant, 16-bit arithmetic is enough
- Cost: measured on the ALU proxy: 938 → 935 cells, −260 µm² per engine (abc had already shared most of it); `jspe_sig` and the engine signal ports ≈ −50 cells in total (estimate). The trim simplifies the ISA more than it saves area
- Affects: none of the eight programs; inter-engine signalling

### D049

2026-11-16

- i2c_tgt.s holds SDA after an external SCL fall, on by default (user decision): windowed timer sync on the falling edge of SCL starts a one-shot of `THD` clk (default 13) at every fall; the ACK, the end of the ACK bit, the data bits and the release for the controller's ACK wait for its tick (`@tick` instead of `@fall p0`): THD + 2..3 clk = 300–320 ns after the fall at the pad.
- The SCL hold stays fused to the fall (2–3 clk + pad).
- C = 255 keeps T < C so that every fall restarts the one-shot
- Rejected: fused SDA change 40–60 ns after the fall (docs/history/review.md finding 6: a device with a lower SCL threshold can see START/STOP on a slow fall); a delay in the pad plane (protocol-specific RTL); the hold as an option that is off by default
- Reason: UM10204 asks a transmitter for ≥ 300 ns internal hold; the timer already provides an edge-started one-shot (D028)
- Cost: +3 words (30), 0 cells; data valid 320 ns + rise after the fall (tVD;DAT 0.9 µs Fm)
- Affects: I2C target

### D050

2026-11-16

- i2c_ctrl.s constants confirmed (user decision): `THIGH` stays 32, because the high phase is timed from the clock in which SCL reads high (`@c0`) and so absorbs the rise; `THIGH` 40 is documented as the option for slow buses.
- `THD` = 12 stays the default (41 words)
- Rejected: THIGH 40 as the default (max rate ≈ 373 kHz for margin only needed on slow-rise buses); the 39-word form without hold as the default
- Reason: docs/history/review.md 7 items 3 and 5
- Cost: 0
- Affects: I2C controller

## D051 to D131

### D051

2026-11-16

- Area limit restated as cell area (user decision): placed standard-cell area (`make area LIB=…` x 1.2) + SRAM macro with halo ≤ 60 % of the 1.0 mm² die; ARCH 11 re-baselined from the Phase 3 proxies (SRAM build 388k µm² = 38.7 %, at the caps 42.0 %; fallback build 52.0 %).
- The SRAM macro is the primary build.
- If Phase 5 exceeds the limit, in this order:
- (a) further ISA trims,
- (b) the flop fallback only if the macro fails precheck (never as an area measure),
- (c) three engines as the last resort.
- Replaces the rule "1K cells per tile, 70 %" in REQUIREMENTS 1 and the cell caps of ARCH 11
- Rejected: keeping cell counts (the proxies measure 2.09x the 2b block budgets with the `make area` flow while the cell area stays at 39–52 % of the die: the count rule and the area rule disagree, and only area decides whether it hardens); cutting engines or the data path before any hardening result
- Reason: docs/history/review.md finding 1
- Cost: 0 cells; margin to the limit 180k µm² at the caps (SRAM build)
- Affects: all

### D052

2026-11-16

- Phase 4: i2c_ctrl.s `.assert` written with `|` over parenthesised comparisons; the assembler keeps the operator list of isa.md 9 (no `||`, `&&`)
- Rejected: adding logical operators to the assembler
- Reason: comparisons already yield 0/1, so `|` is the logical or; one source line, no new syntax
- Cost: 0
- Affects: I2C controller

### D053

2026-11-16

- manchester.s RX clears S at `hunt` (`li S, #0`, RX 10 → 11 words).
- Found by the Phase 4 ISS (VERIF M3, frames 3 bits apart): S keeps the bits of the previous frame (and is undefined after reset); the first edge of a frame that starts with a 0 bit is a bit-boundary edge, so the first sample is taken half a bit off and reads 1; with a stale 1 in front, the preamble 0x55 completes `11010101` and the real SFD is delivered as a data byte
- Rejected: comparing more than 8 bits (needs a 16-bit compare and a second word of state); requiring frames to start with a 1 bit (breaks 802.3 preambles)
- Reason: one word, the compare then only matches inside the frame: with S = 0 a single garbage 1 cannot form the `11` that the SFD needs
- Cost: +1 word, 0 cells. A single junk sample less than 2 bits before a frame (noise, the pad-enable edge of an inverted line) can still complete a false SFD; the header states the spacing
- Affects: Manchester RX

### D054

2026-11-16

- Static arming bound for non-uniform slot maps (user decision after the Phase 4 ISS): first access G + 1 clk (G = largest gap between the engine's slots), each further access K = max over own slots s of (first own slot ≥ s + 2) − s, because a chained access is requested 2 clk after a grant; bound = 1 + (G + 1) + (j − 1)·K.
- Found by T1/T5: on 0x90 (slots 0, 0, 1, 2) the ws2812 byte path measured 13 clk against the old bound 11; 0x24 chains at 4 clk per access
- Rejected: keeping "largest gap" (unsound on maps with adjacent own slots); a per-map table in the assembler (same result, less general)
- Reason: the ISS slot model is exact; K = G on uniform maps, so every default-map bound and every paper-program `.deadline` is unchanged
- Cost: assembler only, 0 cells
- Affects: any program on a non-default slot map

### D055

2026-11-16

- Stale latched edges (user decision on docs/history/review.md finding 14, found failing in Phase 4: 26/84 cases): spi_tgt.s gets `tset R2` + `@tick : nop` after `@fall p1` (one-shot HOLD = 5 ≥ G + 1, proved by `.deadline HOLD + 1`), so the engine has one waiting clock after CS falls and SCK/MOSI edges latched while CS was high are dropped. isa.md 4 gains the general rule and this idiom.
- Cost: +2 words (12 + table); first sampling edge ≥ 7 clk after CS falls and ≥ 31 clk (was 27) after the previous CS rise (ISS: 576/576 cases with SCK pulses anywhere while CS is high).
- Other programs checked: every other guard follows a timer start (`tset`/`tsync` clear tick/tock), is a level (`@hrx`, `@htx`, `@c0`), follows a watcher abort (i2c_tgt START/STOP, manchester end of frame), or counts only real line events (uart_rx start edge, manchester RX)
- Rejected: a spacing rule "no SCK activity in the 27 clk after CS rise" (user: shared SPI buses toggle SCK while our CS is high); a watcher abort on CS fall (clears all events, but MISO would be driven 2–5 clk later, breaking ST2's ≤ 3 clk); clearing flags in hardware when a guard is armed (cells, and changes ARCH 6 for every program)
- Reason: the waiting-clock rule of ARCH 6 already gives the clear; the timer is free in this program
- Cost: +2 words, 0 cells
- Affects: SPI target; any program waiting after a busy stretch with an unrelated input active

### D056

2026-11-16

- i2c_ctrl.s fastest setting is stated as measured, 0.89 MHz (56 clk/bit with TLOW 20, THIGH 16, THD 0 and a 120 ns rise; Fm+ tLOW ≥ 25 and tHIGH ≥ 13 clk met), instead of "1 MHz" (user decision after Phase 4 IC6)
- Rejected: shortening TLOW/THIGH to reach 50 clk (tLOW would drop toward the Fm+ minimum with no margin)
- Reason: the header formula left out the SCL read-back through the synchronizer; a measured figure is what the datasheet should carry
- Cost: 0 words, 0 cells
- Affects: I2C controller (Fm+)

### D057

2026-11-16

- uart_tx.s / uart_rx.s options (user decision, VERIF U9): `INV` = inverted line, `MSB` = MSB first (SHCFG `lsb` = 0), low baud by the timer prescaler: `PRE` is derived from `BAUD` (16 when the bit exceeds 65 536 clk, i.e. below 763 baud; 256 below 48 baud), `BIT`/`FRAC` are then in timer steps.
- Inversion uses the pad `inv` bit (TX) and the BIND invert bit (RX), not SHCFG `inv`: SHCFG `inv` flips only data bits, so idle, start and stop would keep their polarity and the frame would be wrong
- Rejected: SHCFG `inv` (as first suggested; data bits only); a separate inverted program (duplicate code)
- Reason: the pad and BIND inverters act on the whole line at no cost; code words unchanged (8 / 12), init grows by at most 1 word; at 300 baud the start edge and sample points are quantized to one timer step (16 clk), measured within it
- Cost: 0 code words, 0 cells
- Affects: UART at any rate down to 48 baud (prescale 256 below), inverted RS-232-style lines, MSB-first serial

### D058

2026-11-16

- SRAM macro in the stock TT IHP flow (ttihp27a action, LibreLane): `RM_IHPSG13_1P_512x16_c2_bm_bist` instantiated in jspe_mem as `u_mem.u_sram`;
  - synthesis sees a `(* blackbox *)` port list (src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v, `ifndef SIM`; filename exception to the module=file rule, the macro name is IHP's), simulation the PDK behavioural model vendored in test/ihp_sram (Apache-2.0, `-DSIM -DFUNCTIONAL`).
  - src/config.json: `MACROS` (gds/lef/cdl/3 libs via `pdk_dir::`, instance at (3.36, 3.78) FS, pins up), `PDN_MACRO_CONNECTIONS` for VDD! and VDDARRAY!, `PDN_CFG` = src/pdn_cfg.tcl (LibreLane's script without the macro grid, which is empty with one Metal4 layer and fails PDN-0233),
  - Metal4 grid pitch 67.66 / offset 17.39 / spacing 3.52 so the 4 stripe pairs crossing the macro sit inside its supply columns (pdngen draws straps through macros uncut; the 50 µm template grid and the 44.96 grid of the published 512x32 method put a stripe on the macro's irregular middle band = on OBS metal),
  - Magic DRC off + `ERROR_ON_ILLEGAL_OVERLAPS` 0 (LEF OBS bar at the VDD!/VDDARRAY! break, no metal in the GDS) with KLayout DRC on
- Rejected: a LibreLane plug-in step that moves stripes onto columns (needs a local hardening + custom_gds action, not the stock action); pitch 44.96/50 with stripes over OBS; 11.24 pitch (stripes over the band too); copying the macro views into the repo (binary files; first try the PDK path)
- Reason: method from Ken Pettit's walkthrough of the IHP SRAM macro (Apache-2.0), adapted to the 512x16 column map (LEF: arrays at 4.26+11.24k and 151.05+11.24k, band 92–148 µm irregular); feasible uniform pitches were searched exhaustively (67.43–67.90, 78.67–79.37, 89.89–91.30)
- Cost: 45.3k µm² macro; std-cell stripe pitch 67.66 instead of 50 (more Metal1 rail length per stripe); risks for Phase 5: the action's PDK must contain sg13cmos5l_sram gds/cdl, LVS of the macro, IR drop
- Affects: all

### D059

2026-11-16

- Phase 5 skeleton scope: jspe_link implements framing, SYNC, WRMEM, RDMEM, RDREG (ID, LINK, PINS; others read 0), WRREG LINK, the link-error notice, break handling; engine ops are parsed with their argument bytes and ignored; RDMEM reads one word ahead of the transmitter (byte stream as the ISS, no 512-word buffer).
  - jspe_pins = 2-FF sync + registered pads with a fixed map (uo_out[0] = E0.p0, H_TX/H_RDY); pad configuration comes in Phase 6. jspe_stub (E0.p0 = sync ui_in[7]) stands in for the engines; the host is granted every memory clock
- Rejected: building the full link/pin plane now (Phase 6 blocks, test-first)
- Reason: the phase proves flow, macro and I/O, and every implemented register and the memory read path reach a pad (H_TX), so synthesis keeps them
- Affects: none (temporary)

### D060

2026-11-16

- Phase 5 GDS run 43840785645 failed in OpenROAD.IRDropReport with PSM-0069 on VPWR and VGND (every shape "unconnected"; the grid itself was complete: 52 stripes, via stacks at every rail crossing).
- PSM (LibreLane 3.1.0.dev4) runs its connectivity BFS from one node on the top layer and treats each macro pin polygon as its own node, so a supply column of the SRAM that no stripe touches is an island; starting there fails the whole net.
- Fix: src/pdn_cfg.tcl adds one full-height Metal4 strap (`add_pdn_stripe -number_of_straps 1 -nets`) on every Metal4 supply column of each BLOCK instance not already on the base grid, read from the macro's pins and placement (no hard-coded coordinates): 32 straps, all 20 VDD!/VDDARRAY! and 20 VSS! columns covered, min Metal4 gap 3.05 µm (checked with OpenROAD on the run's pre-PDN DEF).
- Supersedes the "4 pairs" part of D058
- Rejected: `ERROR_ON_PDN_VIOLATIONS` 0 + `RUN_IRDROP_REPORT` 0 with LVS as the only verdict (loses IR drop and grid checking for the whole tile); straps only over the macro (they would be islands too)
- Reason: the macro is fed on every column (the published "all columns" mode, which also had the lowest IR drop) and both checks stay on
- Cost: 40 Metal4 straps through the 240 µm-wide column of the die above the macro (routing capacity there)
- Affects: all

### D061

2026-11-16

- Corrects D060's cause.
- GDS run 43844057572 (straps on all 40 SRAM columns) failed exactly as before: PSM-0069 on VPWR and VGND, every stripe, rail and via unconnected (1.06M violations, more shapes, same pattern).
- So the BFS start is not an untouched column but the SRAM's pin polygons themselves: they lie on Metal4, the top layer of this single-layer grid, and PSM does not join them to the overlapping straps, so the check is meaningless whenever a macro has pins on the stripe layer.
- Decision: `ERROR_ON_PDN_VIOLATIONS` false and `RUN_IRDROP_REPORT` false; Netgen LVS (`ERROR_ON_LVS_ERROR` stays on) is the connectivity verdict, as in the published CMOS5L SRAM method.
- The all-column straps of D060 stay: every VDD!/VDDARRAY!/VSS! column fed, no reliance on the macro's internal mesh joining columns
- Rejected: the old IR-drop check (impossible with this macro on this layer stack); going back to 4 stripe pairs (keeps the macro fed only through its internal mesh, untested); a second PDN layer (TT tiles stop at Metal4, TopMetal belongs to the harness)
- Reason: the two failing checks only measure PSM's own model; LVS checks every std-cell and macro supply pin against the netlist
- Cost: no IR-drop number for the tile until Phase 8 (a probe with the macro excluded, or the TT top-level analysis)
- Affects: all

### D062

2026-11-16

- Program memory switches to the 128x16 flop build (D051 contingency (b), user rule: GDS run 3 was the last attempt on the macro).
- Run 43845628155 with the SRAM: routing DRC 0, KLayout DRC 0, antenna 0, setup WS 11.81 ns (slow), hold WS 0.099 ns (fast), then Netgen LVS failed: the extracted macro supplies are `VDD!`/`VSS!`/`VDDARRAY!` while the netlist side has `VDD`/`VSS`/`VDDARRAY` (1938 vs 1935 nets, "Netlists do not match"), and LibreLane 3.1.0.dev4 then crashed parsing netgen's JSON (`"\VDD!"`, invalid escape).
  - jspe_mem builds the flops by default; `-DJSPE_MEM_SRAM` keeps the macro path (blackbox, vendored model, `make -C test JSPE_DEFINES=-DJSPE_MEM_SRAM JSPE_MEM_WORDS=512` passes); src/config.json is the template's again (pitch 50, stock PDN, PSM checks on); the macro flow settings of D058, D060, D061 are in commit 6896dd8
- Rejected: a 4th macro run with a pin-name fix (needs a netgen setup/LVS name map or a renamed LEF/CDL, i.e. edits to PDK views or flow internals; out of the stock action); disabling LVS
- Reason: the flop build is the specified fallback, has no macro, and uses the template flow that passed before; every program fits the 128-word build (D047, pins.md 3.7)
- Cost: +133k µm² placed vs the macro (`make area`: jspe_mem 4 990 cells, 165.8k µm²); memory 128 words, addresses alias modulo 128
- Affects: all (program size ≤ 128 words)

### D063

2026-11-16

- Area limit measured on the core, not the nominal die (user decision, supersedes the die figure of D051): limit = 60 % of `design__core__area` reported by the GDS flow = 0.6 x 1 208 173 µm² ≈ 724.9k µm² (was ≈ 601k from "1.002 mm²"; the 8x4 die is 1724.16 x 710.64 µm = 1.225 mm²).
- ARCH 11 percentages restated: SRAM build 32.1 % (caps 34.9 %), flop build 43.1 % (caps 45.9 %).
- The rest of D051 (placed = synthesized x 1.2 until measured, order of measures) stands
- Rejected: nominal die area 1.225 mm² (includes the margins no cell can use)
- Reason: the core is what the placer can fill; the figure comes from the flow
- Cost: 0
- Affects: all

### D064

2026-11-16

- Phase 5 closed on the flop build: GDS run 43849101041 green (gds, precheck 10/10, gl_test 5/5, LVS 0 errors, Magic DRC 0, routing DRC 0, antenna 0, setup WS 8.48 ns slow / hold WS 0.097 ns fast, 0 violations).
- Measured placement factor 1.42 (placed std-cell area 262.4k µm² / `make area` 184.3k) replaces the assumed 1.2 of D051 for budget checks; at 1.42 the flop build at the ARCH 11 caps is ≈ 656k µm² = 54.3 % of the core (limit 60 %), margin ≈ 69k
- Rejected: keeping 1.2 until the full design hardens (would hide 18 % of placed area)
- Reason: first real figure; it includes hold buffers that a memory of 2 048 flops attracts, so it may fall for the full design
- Cost: 0
- Affects: all

### D065

2026-11-16

- jspe_engine ports beyond the ARCH 3.2 table (user decision): inputs `clr_ovr`, `clr_ht` (the link's `e_clr` pulses) and `tx_empty` (EST bit 15); state `stepm` and `waiting` (EST bit 10) added to ARCH 3.3.
- Priority in one clock: `rx_ovf` set > `clr_ovr` > the engine's own set/`ovclr`; `clr_ht` > trap/halt set
- Rejected: composing the clears and EST[15:14] in the top (flags could not be cleared until that glue exists; EST split over two blocks)
- Reason: HOSTIF ECLR and EST need them and the ISS already behaves so
- Cost: 3 wires, 2 flops per engine
- Affects: all (host status)

### D066

2026-11-16

- `st` reads rs in its completion (grant) clock, as ISA 8.8 words it; the ISS captured it at fire (user decision).
- Differs only for `st T`
- Rejected: a 16-bit store-data register per engine to keep the fire-time value
- Reason: no paper program stores T; `mov rd, T` is the capture
- Cost: saves 16 flops + mux per engine (≈ 1k µm² x 4); ISS 2 lines
- Affects: none of the paper programs

### D067

2026-11-16

- `EXEC` to a stopped engine drops an `ld`/`st` that is still waiting for its slot (user decision).
- The ISS kept the old access, completed it under the injected word, dropped the word, and the refetch after `RUN` executed the `ld`/`st` a second time (double write-back)
- Rejected: latching address, kind, registers and write-back value of the access (≈ 30–45 flops per engine) so that it survives the IR overwrite
- Reason: ARCH 9.2: EXEC replaces IR and the program is refetched from PC; all effects of `ld`/`st` are in the completion clock, so dropping is clean
- Cost: 0 cells (address and data are recomputed from the held IR); ISS 1 line
- Affects: host debug (STOP, EXEC, RUN)

### D068

2026-11-16

- jspe_engine structure: one 16-bit adder serves the ALU, the IM forms and the memory address / write-back (`rb + 0/1/S`; IR is held while an access is pending, so the operands are stable); memory FSM is three flags (`mo_v`, `fl_v`, `fl_ld`), the request is combinational from state and never depends on `gnt`; sub-blocks receive `ir` + `fire` and decode locally
- Rejected: a separate 9-bit address adder (ARCH 3.1 wording; ≈ 9 full adders more, same carry depth on the address bits); an encoded IDLE/REQ/RD FSM with a kind register (4 flops, a held request that a redirect must retarget)
- Reason: area is tight (D064); the ISS computes the request per clock the same way
- Cost: −≈ 250 µm² per engine vs a second adder
- Affects: all

### D069

2026-11-17

- Host-control corners found by the reviewer of jspe_engine (RTL and ISS agreed with each other, not with ARCH 9.2):
- (1) `EXEC` sets `FP ← PC + 1`: with a loop pair loaded FP pointed behind the tail, so STOP / EXEC / RUN refetched the head and took the word after the tail as its partner;
- (2) a trap and `RUN` clear step mode (STEP onto an undefined word left it set, and the next `RUN` stopped after one instruction);
- (3) `STOP` cancels the memory access of a pending injected `ld`/`st` as well (it completed later with `xm` = 0, wrote memory and advanced PC)
- Rejected: re-deriving FP at `RUN` (a second place that touches FP); leaving step mode to `STOP` only; letting a granted injected load finish
- Reason: stop / inspect / resume (HOSTIF 6) must not change the program
- Cost: ≈ 15 cells per engine; ISS 4 lines
- Affects: host debug

### D070

2026-11-17

- After the jspe_engine block (user decisions):
- (1) ARCH 4.2 corrected to what RTL and ISS do: the successor of an `ld`/`st` is never prefetched, so a `jmp` behind one is fetched into the empty IR and executes there (one fetch, target requested the clock after it arrives); the two table rows that promised a prefetched successor are replaced by the measured ones (successor requested in g + 2 after `ld`, g + 1 after `st`; armed g + 6 in the default map).
- The assembler bound already uses this rule (`ld`/`st` = 2 accesses, a `jmp` that is not directly behind the guard = 1 access); checked against the ISS in 4 maps x 16 phases (T4).
- The reviewer's case "jmp in PF during a load" does not occur: 0 of 1.45M ISS clocks have PF valid while an access is in progress.
- (2) ARCH 12 gets path P8 (fire → request → grant → `st_done` → IR/PC/FP), estimate 8.1 ns.
- (3) ARCH 11 engine caps re-split as measured (seq 19.5k, alu 12.7k, timer 8.4k, shift 6.8k, epins 5.25k, glue 0.85k = 53.5k unchanged, x 4 ≤ 214.0k); the ALU / shifter operand-mux structure is logged as a Phase 8 area lever (VERIF_PLAN 9)
- Rejected: folding a `jmp` behind `ld` by letting the prefetch run during the data access (a second read in flight, D025 keeps depth 1); keeping the proxy split (three blocks permanently over a cap that the engine total meets)
- Reason: spec follows the verified behaviour; the engine total, which is what the area limit sees, is unchanged
- Cost: 0 cells; no bound, program or `.deadline` changes
- Affects: all (documentation), area ledger

### D071

2026-11-16

- jspe_arb as built: the only state is the 2-bit slot counter; grants and the port mux are combinational.
- The 4x buses are flat ports, engine i at `e_addr[9i +: 9]`, `e_wdata[16i +: 16]` (Verilog-2005 has no array ports; the same packing is to be used for every 4x bus of ARCH 2).
- `mem_we`, `mem_addr`, `mem_wdata` are a one-hot AND-OR over the five grants, so they are 0 when nothing is granted
- Rejected: owner 4:1 mux then engine/host 2:1 mux, outputs don't-care when idle (1 789 µm², +11 %); a registered one-hot owner (4 more flops, and SLOTMAP would act one clock late, against ARCH 2.2)
- Reason: smallest of six codings under the `make area` flow; a defined idle value costs nothing in the AND-OR form
- Cost: 150 cells, 1 612 µm² (budget 2 400, cap 2 800); 2 flops
- Affects: all

### D072

2026-11-16

- jspe_fifo as built: shift-register FIFO, head always in entry 0 (`rdata` straight from flops, as ARCH 12 P5 assumes), thermometer valid bits `v[3:0]` instead of a counter and pointers, `parameter W` (8 RX, 9 TX).
- No `rst_n` port: `flush` is the only clear and the top drives it with reset OR engine reset (as the engine's `rst`).
- An entry loads `wdata` when it is at or behind the write position, so entries behind the tail also take it (they are invalid).
- `test/unit/Makefile`: an optional `test/unit/<module>/tb_<module>.v` becomes the toplevel (here: both widths in one run)
- Rejected: write/read pointers + counter + 4:1 read mux (3 121 / 3 420 µm² for W = 8 / 9, +5 %); load not gated by `wr` (2 974, and invalid entries would follow `wdata` every clock). Measured but not adopted, user decision: write at entry 0, shift up on push, head picked by a one-hot AND-OR from `v` (2 706 / 2 997 µm², −8.5 % = −2.1k for the eight): `rdata` then has two gate levels behind the flops, which ARCH 2.4 "registered" and P5 "FIFO head 0.45" do not describe
- Reason: smallest coding that keeps the spec's registered head
- Cost: 137 cells, 2 959 µm² (W = 8), 151 cells, 3 273 µm² (W = 9); x 4 + x 4 = 24 929 µm² (budget 26 904, cap 28 500); 36 / 40 flops
- Affects: all streams

### D073

2026-11-16

- jspe_sig as built: 8 flops, `sig_we ? sig_wdata : (sig | S) & ~C`, synchronous reset to 0.
- The engine request buses are the ports `e_set[31:0]`, `e_clr[31:0]` (engine i at `[8i +: 8]`, D071 packing), not `set` / `clr` as ARCH 2.6 names them in prose
- Rejected: ports named `set`, `clr` (verilator -Wall SYMRSVDWORD: `set` matches a C++ word, lint must be clean)
- Reason: lint rule of CLAUDE.md; the `e_` prefix matches jspe_arb
- Cost: 57 cells, 862 µm² of the shared ARCH 11 row "jspe_sig, top, reset" (budget 1 800, cap 2 200)
- Affects: inter-engine signals

### D074

2026-11-16

- jspe_lfsr as built: 65 flops (LFSR 32 and POLY 32 without reset, `right` reset to 0).
- Ports `e_step[3:0]`, `e_bit[3:0]`, `e_we[3:0]`, `e_idx[11:0]`, `e_wdata[63:0]` (D071 packing; `e_idx` = configuration index − 16, as the engine's `lf_idx`), `lfsr[31:0]`.
- Lowest-engine one-hot selects pick the write word and the step bit; any write blocks the step.
- The LFSR next state is one 4-term one-hot AND-OR per bit (shift left, shift right, hold, write) XOR `fb & POLY`.
- A write with `e_idx` 5–7 changes nothing (the engine never sends one)
- Rejected: ports `step`, `bit` as ARCH 2.7 names them in prose (`bit` is a SystemVerilog keyword, the area flow reads the sources with `-sv`); write as a separate 2:1 mux behind the shift (6 654 µm², 154 over the budget); mux form `step ? shifted : hold` (6 966)
- Reason: smallest of four codings, same function
- Cost: 366 cells, 6 310 µm² (budget 6 500, cap 7 500)
- Affects: CRC users: CAN, USB, Modbus, SMBus PEC

### D075

2026-11-18

- FIFO head stays registered (user decision): jspe_fifo keeps the D072 coding, `rdata` straight from flops as ARCH 2.4 and P5 say; the shift-up coding with a head AND-OR (−2.1k µm² over the eight) is logged as a Phase 8 area lever (VERIF_PLAN 9)
- Rejected: adopt the shift-up coding now (two gate levels behind the flops on `rdata`, spec change)
- Reason: spec unchanged, timing assumption kept
- Cost: 0 cells
- Affects: all streams

### D076

2026-11-18

- jspe_pins as built: extra output `lvl_raw[15:0]` (= FF2, unfiltered) next to the filtered `lvl`, because ARCH 2.5 feeds the link `lvl[3]` unfiltered and the PINS register reads unfiltered levels (as the ISS: `lvl_raw`); the VERIF 6 property "two flops, no logic between" applies to `lvl_raw`.
- Filter = two history flops + one held flop per input, updated every clock whatever FILT holds (ISS changed to match: it used to freeze the history while FILT = 0, so enabling FILT could differ from RTL for 2 clk); `held` resets to 0, synchronizer and history do not.
- No flops for PAD[4], PAD[5] and for `od` of the uo pads.
- ISS: filter and pad logic moved into `pin_filter` / `pad_outputs` (unit-test reference).
- Interim until the real link: the skeleton link drives FILT and PAD_* writes, the top test enables PAD_UO0
- Rejected: `lvl` filtered for the link too (H_RX would pass the filter when FILT[3] = 1); filter history frozen while FILT = 0 (the old ISS)
- Reason: ARCH 2.5 and the ISS already use unfiltered levels for the link; a gated history costs an enable per flop
- Cost: 750 cells, 17 545 µm² (budget 19 000, cap 22 000); 196 flops
- Affects: all (pin plane)

### D077

2026-11-18

- Link sees the injected-instruction state (user decision): engine output `xm` (the existing sequencer flop) and link input `e_xm[3:0]`, so the HOSTIF 9 checks (`EXEC` to a running or `xm` engine, `RUN` / `STEP` to an `xm` engine) are implementable; ARCH 2.5 and 3.2 updated.
- The link sees every engine output as registered, i.e. the state at the start of the clock (status, flags, `xm`); the ISS link now reads a snapshot taken before the engines step (it used to read the state after the step, one clock ahead of any RTL)
- Rejected: drop the `xm` checks (HOSTIF 9 weaker, host must wait blindly); a pending bit tracked inside the link (no completion signal, approximate)
- Reason: the checks the host relies on stay exact for 0 cells
- Cost: 0 cells in the engine (port only), ≈ 4 gates in the link
- Affects: host link (all protocols)

### D078

2026-11-18

- jspe_link as built (real link, replaces the Phase 5 skeleton):
- (1) pending notices are 13 flags (ovr x4, halt x4, trap x4, link error), sent lowest code first; a flag that rises again before its notice is sent gives one notice (HOSTIF: "once per setting"; order unspecified).
- (2) RDMEM buffers one word: the next read is requested only after both bytes of the previous word went to the transmitter (no 2n-byte buffer); the reply header is sent without waiting for the first word.
- (3) H_TX / H_RDY are registered in the link (ARCH 2.5) and again in the pad register: two flops from the decision to the pad.
- (4) A reply starts in the clock of its stop sample, and a LINK write applies to a byte that starts in that clock (as the ISS).
- (5) e_clr, sig_we, pad_we (not for PAD[4], PAD[5]), rx_wr, rx_ovf, tx_rd are combinational in the clock of the stop sample / transmitter load; run/stop/step/rst/exec pulses, slotmap, filt are registered.
- ISS changed to match (1)–(3)
- Rejected: a notice FIFO in arrival order (13 x 4 bits); a full 512-byte reply buffer; H_TX straight from the link's next state (would need an ARCH 2.5 change, not made)
- Reason: smallest coding that meets HOSTIF; ISS and RTL agree every clock
- Cost: see ledger
- Affects: host link (all protocols)

### D079

2026-11-18

- jspe_link cap raised to the measured block (user decision): 24 000 µm² (ARCH 2.5, ARCH 11; supersedes the 1.0K-cell cap of D016).
- Area merges first, all exact against the ISS: `exec_word` = {last byte, a0} combinationally (valid while `e_exec` is high, the next data sample is ≥ 1.5 B later); engine pulses from a registered kind (op[6:4]) + 4-bit mask instead of 20 pulse flops;
  - `rp_cnt` dropped (the reply ends at the high byte when `rd_left` = 0); reply code and both bit-time latches as 2-bit codes; `a0` holds the low byte of a WRMEM word.
  - 26 728 → 23 770 µm², 290 → 243 flops, 1 636 → 1 539 cells (above the 1.4K cells the user expected; cells are not an ARCH 11 criterion).
- ARCH 11 totals not re-summed (re-baseline at integration)
- Rejected: sharing the WRMEM and RDMEM address/count counters (proposed earlier, −1.8k): rejected, HOSTIF allows a WRMEM while an RDMEM reply is still transmitting; three engines' worth of other trims
- Reason: die has room (≈ 52.5 % at x1.42)
- Cost: 1 539 cells, 23 770 µm²
- Affects: host link

### D080

2026-11-18

- H_RDY also high in the ESC state (user decision): found in the ISS while writing the top-level test: at B = 4 a host is one byte late by design (byte in the FIFO 10B + 3 clk after its start), and with H_RDY forced ready after an `ESC` the late byte plus an escaped 0x1B used both reserve entries, so the next byte was dropped (OVR).
- Now H_RDY = (parser data or ESC state) & stream selected & free < 2; ISS Link, jspe_link (`p_st_n == P_OP` added, ≈ 1 cell), HOSTIF 1.
- Needed by every protocol that streams host data (UART TX, SPI, I2C writes).
- Rejected: a 3-entry reserve (H_RDY at free < 3: the FIFO would never use its last entry at B = 16)

### D081

2026-11-18

- Pads load the registered pin state (user decision): GDS run 44184771880 failed setup in the slow corner only, WNS −1.17 ns, TNS −72.5 ns at 504 endpoints, all on ARCH 12 P3 (signal flag / pin level → engine guard, fire, shift, out tap, pin value → jspe_pins owner mux → pad register, 24 logic cells + 14 buffers; ≈ 7 ns in three long weakly driven nets).
- The owner mux is now fed from the engine's existing val/oe register (jspe_epins `val_q`/`oe_q`, no new flops), so every pad output is one clock later: reaction floor 3–4 clk + pad, timer events still cycle-exact one clock later, follow 4–5 clk.
- ISS `pad_outputs` takes the pin state at the start of the clock.
- Robustness over a marginal flow-side fix (resizer settings or lower density might recover 1.2 ns, without a guarantee and with no margin for 60 MHz).
- Effects: SPI target MISO edge t + 8, setup 25 / 50 / 300 ns at 4.4 / 4 / 2 MHz; SPI controller answer window (SMP − 3) clk − 10 ns = 50 ns at 6.25 MHz; I2C target SCL hold 3–4 clk, SDA THD + 3…4 clk; all REQUIREMENTS MUSTs hold.
- Rejected: duplicating the signal flags per engine (≈ 1.4 ns only), 45 MHz clock (breaks the 50 MHz target)

### D082

2026-11-18

- Flow-side design repair (src/config.json, user-editable section only): `DESIGN_REPAIR_MAX_WIRE_LENGTH` 500 µm and `RUN_POST_GRT_DESIGN_REPAIR` 1, against the 17 max-slew (slow corner) and 9 max-cap violations of run 44184771880; the worst setup paths show long nets driven by x1 cells (fanout buf_1 at 0.30 pF, 1.9 ns slew).
- Cost: a few hundred buffers, longer run.
- Rejected: tightening `MAX_TRANSITION_CONSTRAINT` (repairs everything harder instead of the long nets)

### D083

2026-11-18

- Placement factor x 1.56 (replaces x 1.42 of D064) and area freeze (user decision): GDS run 44246474825 placed the full top at 697.1k µm² final std-cell area (57.7 % of core) from 445.5k synthesized, incl. 6 627 timing-repair, 4 242 hold and 445 clock buffers; only ≈ 27.8k µm² placed (≈ 17.8k synthesized) is left under the 60 % limit (D051).
- From Phase 7 on, RTL changes are bug fixes only, every RTL commit reports the `make area` delta, an increase > 2k µm² synthesized needs user approval, program/ISS fixes are preferred.
- Rejected: keeping x 1.42 (under-estimates by 63k µm²)

### D084

2026-11-18

- Same-clock cases are defined by the current RTL + ISS behaviour and the spec follows (user decision on docs/history/rtl_review.md J1–J4, no RTL change under the area freeze):
- (1) an automatic timer sync in the clock a `tstop` fires restarts the timer;
- (2) an `ovclr` whose own guard consumes a doubled flag leaves OVR set;
- (3) a host ECLR clear wins over a flag the engine sets in the same clock, that setting is lost (confirms D065);
- (4) any LFSR / POLY / LFCFG write blocks every step of that clock (confirms D074).
- ARCH 2.7, 3.2, 6, 7; ISA 8.4, 8.9; HOSTIF 5
- Rejected: `tstop` winning (≈ 2 cells per engine); an engine set surviving a host clear (≈ 3 cells per engine); blocking steps only on LFSR_LO/HI writes (≈ 4 cells)
- Reason: area freeze (D083); 1-clk windows; RTL and ISS already agree clock for clock
- Cost: 0 cells
- Affects: all (timer, OVR, host status, CRC users)

### D085

2026-11-18

- A reply operation (RDMEM, RDREG, SYNC) that arrives while a reply is still in progress replaces it, as jspe_link already does: the byte on H_TX and the second byte of a notice or stream escape complete, the rest of the old reply is dropped, including words not yet read and a read in flight, and the new reply starts.
- The ISS Link now clears `rd_queue` / `rd_flight` on a new reply (it kept reading and appended stale words, so lockstep broke on host misuse); HOSTIF 3; tests `reply_replaced` (jspe_link unit, RTL vs ISS every clock) and `test_d085_reply_op_replaces_reply_in_progress` (ISS), both failing on the old ISS (user decision on docs/history/rtl_review.md J5)
- Rejected: leaving the ISS as it was; queueing the second reply (cells, area freeze)
- Reason: lockstep must hold when the host breaks the one-reply rule; HOSTIF still asks for one reply at a time
- Cost: 0 cells, ISS 3 lines
- Affects: host link

### D086

2026-11-18

- Spec text after the RTL review (user approval of docs/history/rtl_review.md F2, F6–F11):
- (1) an undefined word injected by `EXEC` traps and ends the injection (`xm`, `irv` ← 0, PC unchanged; ARCH 5, 9.2, ISA 8.10);
- (2) both one-clock STOP races are defined behaviour (HOSTIF 3, ARCH 9.2): an injected instruction that fires in the STOP pulse clock completes with all its effects; an injected `ld` granted in that clock is dropped, an injected `st` granted in that clock is written with its base write-back (not reachable through the link: granted ≤ 4 clk after the EXEC pulse or never);
- (3) VERIF 6: the link property is on entries written into a full FIFO (`rx_wr` toward a full FIFO is ignored and raises `rx_ovf`), and `halt` stops with PC on the next instruction;
- (4) host → FIFO latency 9.5 B + 3 clk (HOSTIF 8; corrects the "10 B + 3" quoted in D080); ARCH 2.7 LFSR wording is in D084
- Rejected: gating the STOP pulse into the memory request (cells under the area freeze, unreachable case); gating `rx_wr` by full (≈ 4 cells for no behaviour change)
- Reason: the spec follows the verified RTL + ISS behaviour; no RTL change
- Cost: 0 cells
- Affects: host debug, host link, verification plan

### D087

2026-11-18

- UART system tests (test/test_uart.py): U2/U5 at R run a pairwise set by default (15 formats, each data-bits x parity pair once, stop = (i + p) mod 3, five at 115 200 covering every value), the full 90-format cross with JSPE_UART_FULL=1 (also 4 KB duplex, 1 000-character U4); RX drift at R uses the sender's stop bit narrowed to ±(BIT/2 − 2 clk) on characters ending in a 0 bit (`UartSender(narrow=, win=)`).
- Rejected: full cross in every `make test` (≈ 25 min at ≈ 4k clk/s lockstep).
- Host demo partner = PIO UART on GPIO24/33 (pins.md fallback; RP2350 UART0 TX on GPIO24 is unconfirmed).

### D088

2026-11-18

- Reload next to running engines (user decision after the UART review): while any engine runs, the load read-back uses RDMEM of ≤ ⌊(200/B − 3)/2⌋ words (4 / 11 / 23 at B = 16 / 8 / 4), so a reply plus the byte already on H_TX holds H_TX < 2 000 clk, the time a 1 Mbaud receiver needs to fill its 4-entry TX FIFO (HOSTIF 8). host/jspe.py and the test loader read EST0–3 before a load and apply it; B = 4 is not used on the board (hardware UART ≤ 3 Mbaud, PINS 2).
- Protocols: UART RX (any byte stream ≤ 1 byte / 500 clk).
- Cells 0.
- Rejected: skipping the read-back (D016 load integrity), one 256-word read-back (U8-style overflow, ≈ 5.8 characters lost per 16-word reply at B = 16).

### D089

2026-11-18

- `.bin` record 0x06 CLK (clk_hz u32), emitted first when the sources define CLK_HZ (files must agree, else assembly error); the host loader stops when its `clk` differs, so an image assembled for 50 MHz is never run at 48 MHz.
- Version byte stays 1 (only loader is host/jspe.py; ISS play_bin skips it).
- Cells 0.
- Rejected: a CLK_HZ check by naming convention or a sidecar file (not enforced).

### D090

2026-11-18

- Board pin map and clock checked against sources: TT `GPIOMapTTDBv3` (tt-micropython-firmware main, gpio_map_dbv3.py) matches PINS 1; pico-sdk io_bank0.h shows GPIO24 = UART1 TX, not UART0 TX, so the UART demo's RXD partner is a PIO UART TX on GPIO24 (hardware UART0 TX only on GPIO18 = `ui_in[1]` via F11, `uart_rx.s -D RXPIN=1`).
- MicroPython machine.freq(f) leaves clk_peri at 48 MHz, so 3.125 Mbaud is out of reach by default: demo clk = 48 MHz (TT firmware picks sys 96 MHz), link 3 Mbaud = B 16, programs with -D CLK_HZ=48000000.
- Cells 0.

### D091

2026-11-18

- SPI bring-up (Phase 7): spi_ctrl.s gets `.equ CPOL` (selects the SCK pad `inv` by `.if`), `LSB` and `WL` (SHCFG fields; WL > 8 adds `pullh`/`pushh`, host words low byte first), so SC1's mode x bit order x word-length cross runs from one unchanged source with -D.
- CS times recorded from the ISS instead of one fixed overhead: setup = CSDLY + BIT (+ SMP for CPHA 0) + 2, exact from CSDLY 9 (the `tset` after CS low is then prefetched, D018), up to 8 clk more below (measured + 2..3 at CSDLY 6);
  - hold = CSDLY + 11..16 (WL > 8: ..20), the push / add / jz fetch path after the last edge depends on the slot phase of that edge; inactive = max(CSDLY + 8, 20) (+ 4 for WL > 8) with host bytes waiting.
  - test/test_spi.py defaults (≤ 5 min): SC1 takes each value once, not pairwise (8 configs: 4 modes x both orders, WL 1/4/7/8/9/12/16, every SC1 BIT/SMP, n 1/2/16/255), ST1 runs modes 0-3 at 4.44 / 4 / 2 MHz with one random partner phase, mode 0 also at 1 and 0.1 MHz;
  - JSPE_SPI_FULL=1 runs the cross (13 min) and the ISS runs the rest of SC1 (slow-marked); ST2: a CS fall during the idle path is latched, MISO then driven ≤ 25 clk after the previous CS rise (VERIF ST2, spi_tgt.s);
  - target tests fill memory with random words first (spi_tgt loads table[c + n], past the table for c + n > 7: X in RTL, garbage on silicon)
- Rejected: starting each `tset` right after its reference edge (exact hold and inactive time; rejected: a tick that fires while the engine waits at `@hrx`/`@htx` is not latched, D019, so the controller would hang when host data is late); CPOL by host PAD write after load (not in the image, demo would need it too)
- Reason: the program, not the RTL, carries the format; area freeze
- Cost: +3 words for WL > 8, 0 cells
- Affects: SPI controller

### D092

2026-11-18

- Assembler: a `-D [file.s:]NAME` that matches no `.equ` in any file is an error; spi_ctrl.s defines `CLK_HZ` (50 MHz default; BIT is in clk) so `-D CLK_HZ=…` emits the `.bin` CLK record (D089); spi_tgt.s stays clocked from outside, without a record.
- Found by the SPI review: the demo's -D CLK_HZ was silently ignored and a misspelt mode define assembled
- Rejected: warn only (a build log nobody reads); keep silent
- Reason: a define that does nothing is always a mistake; the CLK check is only as good as the record
- Cost: assembler only, 0 cells
- Affects: all programs and loaders

### D093

2026-11-18

- spi_tgt minimum CS inactive time (user decision on the ST2 relaxation of D091): CS high ≥ 21 clk (420 ns at 50 MHz) gives MISO driven ≤ 4 clk + pad after CS falls in all modes and partner phases (ISS: worst 4.0 clk at 21, 5.0 clk at 20 in modes 0/2, independent of the slot phase; R shows it in mode 3 too); shorter CS-high times are legal, the fall is latched and MISO is driven ≤ 25 clk + pad after the CS rise, the first sampling edge stays ≥ 31 clk after the CS rise.
- Stated in spi_tgt.s, PINS 3.3, REQUIREMENTS, VERIF ST2; boundary tests at I (all modes, 4 slot x 8 partner phases) and R (modes 0 and 3, 8 partner phases).
- VERIF SC2 reworded to the D091 ranges (user decision)
- Rejected: ST2's unqualified ≤ 4 clk (wrong for short CS-high times); a CS-fall watcher (MISO 2–5 clk later, D055)
- Reason: the limit is the idle path (abort, z, wrst, mov, li) before `@fall p1` is armed
- Cost: 0 cells, 0 words
- Affects: SPI target

### D094

2026-11-19

- I2C two-engine test (Phase 7): E1's i2c_tgt.s is the same source with its `.pad` and BIND01 lines moved to `uio[2:1]` (bind 10 / 9), both pad pairs wired to one bus by the test (pins.md 3.4 already names this edit)
- Rejected: `.equ` pad parameters in the programs (assembler change: `.pad` takes a pad name, not an expression); one engine owning the pads and the other reading only (ARCH 2.1: one owner per pad, both roles must drive)
- Reason: test-only text edit, programs unchanged
- Cost: 0
- Affects: I2C controller + target on one bus

### D095

2026-11-19

- i2c_tgt.s read setup stated as measured (user decision): SCL released TSU + 2..5 clk after bit 7 of a read byte is on SDA (was "TSU + 4"; RTL and ISS 22–25 clk with TSU 20 in all slot phases, the spread is the fetch of `tset R2` after the host pull); ≥ 440 ns ≥ 400 ns (300 ns rise + Fm tSU;DAT).
- VERIF IT5 asserts ≥ TSU + 2
- Rejected: keeping TSU + 4 and adding a word to pad the fetch
- Reason: the requirement is the ns figure, which holds
- Cost: 0
- Affects: I2C target

### D096

2026-11-19

- i2c_ctrl.s Fm+ rate restated (user decision): 60 clk/bit = 0.83 MHz with TLOW 20, THIGH 16, THD 0, 120 ns rise (supersedes the 56 clk / 0.89 MHz of D056; the extra clock per pin action came with D081, pads load the registered pin state); RTL and ISS agree in all slot phases; Fm+ table met.
- The 400 kHz header figures are restated as measured too (period 128 clk at rise 0, tHIGH ≥ 36, tSU;STA = tSU;STO = 36, tHD;STA 33, tLOW ≥ 92)
- Rejected: shortening TLOW/THIGH to win back 4 clk (less Fm+ margin)
- Reason: datasheet carries the measured figure
- Cost: 0
- Affects: I2C controller (Fm+)

### D097

2026-11-19

- i2c_tgt.s ACK setup without relying on the SCL rise (user decision): after each ACK and its host push, `tset R2` + `@tick : p0 <- 1` keeps SCL stretched TSU + 3..6 clk (≥ 460 ns with TSU 20; `.assert TSU >= 13` keeps ≥ 320 ns) before releasing it, at both rates (≥ 300 ns at 100 kHz, ≥ 150 ns at 400 kHz asked).
- The one-shot starts after the push because a waiting `@htx` clears a latched tick (ARCH 6).
- Was 7–10 clk (140–200 ns), Sm 250 ns met only through ≥ 60 ns of SCL rise.
- VERIF IT8
- Rejected: a separate `.equ ASU` (needs a fourth register: R0 address, R1 compare, R2 TSU are taken); starting the one-shot before the push (tick lost behind a blocked H_TX: hang)
- Reason: reuses the read-setup one-shot, program only
- Cost: +2 words (32), 0 cells
- Affects: I2C target

### D098

2026-11-19

- Not-designed-in bring-up test criteria (Phase 7, reviewer): Manchester RX jitter is cycle to cycle (each mid-bit edge ≤ BIT/4 − 2 clk off one bit after the previous one), tested random and at alternating extremes with ±2 %;
  - a missing mid-bit transition is an M3 row: bytes before it intact, then ≤ 4 junk bytes and ≤ 2 event 4, next frame complete (program has no code-violation check: event 4 at once only when the line is then quiet ≥ 2 bits);
  - W1 runs 256 LEDs at link B = 16 (covers W3 at R)
- Rejected: jitter as independent ±(BIT/4 − 2) per edge (consecutive edges up to BIT/2 − 4 apart: past the 3/4-bit tock, no windowed-sync receiver meets it); a code-violation check in manchester.s (window edge test per bit, more words; not asked, D038 needs the 2-bit deadline)
- Reason: the receiver's window is relative to the last accepted edge; the requested error case needs a stated criterion before it is relied on
- Cost: tests and comments only, 0 cells, 0 words
- Affects: Manchester RX, WS2812

### D099

2026-11-19

- manchester.s RX code-violation check `.equ CVCHK` (user request, default 1: +3 words, RX 14): deadline 1.25 bits (P = BIT + BIT/4, C keeps tock at 3/4 bit) instead of 2; watcher 1 (tick → `hunt`, no event) while hunting, watcher 0 (tick → `eof`, event 4) inside a frame, one `watch #n` per phase; the frame-phase `watch #1` follows a separate first-data-bit `@tock : shin` (on the SFD path it made that bound 18 clk > 14, losing BIT 15).
- A missing mid-bit transition puts the next edge ≥ 1.5 bits after the last one → tick → event 4, partial byte dropped.
- Hunting timeouts are silent, so the D038 half-bit-off lock of a 0x55 preamble relocks by abort without an event, and a burst without SFD gives no event
- Rejected: swapping P/C per phase (IM cannot target P/C: 8 words); `watch #1` right after the SFD match (+2 words, bound 18 clk: RX max 2.6 Mbit/s); a per-bit `tset` window (races the next edge under jitter); keeping event 4 for hunting timeouts (D038 false event at the start of every first-bit-0 frame)
- Reason: the 1.25-bit deadline is the latest legal edge (BIT·1.02 + BIT/4 − 2) rounded up; violations with extreme jitter on the same bits may still slip one edge (header)
- Cost: +3 words, 0 cells
- Affects: Manchester RX

### D100

2026-11-19

- Static arming bound made sound (user decision after D099): G's successor counts as prefetched only if G was armed ≥ G clk before firing (a `jmp` successor's target: ≥ G + 1 + K; a taken guarded jump: never); the wait is credited only where the program states it with `.assume armed m` (a precondition in protocol terms), else the step costs (G + 1) + (x − 1 + j)·K.
- `.deadline` may follow an unguarded instruction (wait 0); `ret` paths take the trace's return point in T6.
- VERIF T6: every step of every paper program, 4 slot maps x 4 phases, random pads/host with spacing down to 0 plus out-of-rate protocol stress, bound ≥ measured at the measured wait (0 violations); every `.assume` and `.deadline` holds in the in-contract worst cases.
- Consequences (claims tightened, no words changed): uart_rx 1-clk stop→start bound needs BIT ≥ 15 / 19 / 23 (max 3.3 / 2.6 / 2.1 Mbaud, was 3 / 2.7 / 2.2); manchester RX BIT ≥ 18 (2.7 Mbit/s, was 3.3); spi_tgt D055 deadline moved after `tset` (HOLD 5 kept), first sampling edge ≥ 32 clk after CS rise and ≥ 7 after CS fall (≥ 11 when CS was high < 25 clk; was 31 / 7: the CS guard fires at once, `tset` not prefetched, measured 8 > the old claim 6)
- Rejected: keeping the printed ≥ 4 clk assumption (unsound: manchester first data bit 7 > 6, spi_tgt 8 > 6); inferring waits from `.deadline` spacing (only covers entries along claimed paths; watcher and entry paths unknown); not-prefetched everywhere with no `.assume` (8 of 11 paper deadlines fail although their events are a bit apart)
- Reason: the guarantee must hold without a hidden assumption; stated preconditions are checked against the in-contract runs
- Cost: assembler + ISS trace only, 0 cells, 0 words
- Affects: all programs with `.deadline`

### D101

2026-11-19

- spi_tgt timing stated as one rule everywhere (REQUIREMENTS, PINS, VERIF ST2, header; user request): CS high ≥ 25 clk, first sampling edge ≥ 7 clk after CS falls, SCK ≤ 2 MHz MUST (4 MHz default slots, 6 MHz solo) → MISO ≤ 4 clk + pad after CS falls, all bytes correct. 25 = the D100 limit at which the CS guard has waited ≥ 4 clk (idle path 21 + 4), so it also covers D093's 21 clk and implies ≥ 32 clk from CS rise to the first edge
- Rejected: three separate statements (D093 21 clk MISO, D100 32 / 7 / 11 first edge); CS high ≥ 21 with first edge ≥ 11 (a rule with a second case)
- Reason: a reader needs one condition; the shared-bus cases stay as ST4 robustness
- Cost: docs only, 0 cells, 0 words
- Affects: SPI target

### D102

2026-11-19

- CAN 2.0A program design (docs/spec/programs/can_design.md, step 1, pending user review): two engines (E_RX always receives + owns LFSR CRC; E_TX drives, owns the bus pad, relays E_RX dominant requests via signal flag G_DRV + watcher); WL 16 + register counters because SHCFG/wrst zero RUN; RX stuff error via `q` on a padless pin + `jmis`; MIS watcher for arbitration; fault confinement in host
- Rejected: one engine (single S cannot hold TX and RX bits across an arbitration loss); two jumpered pads (kept as 0-word fallback); host-computed CRC
- Reason: stays program-only under rtl-freeze-v1; flagged RTL gaps: no SJW-limited resync, RUN cleared by SHCFG write, one owner per pad, TX CRC read window (≈ 700 kbit/s cap)
- Cost: est. ≈ 93 words, 0 cells, 2 engines, 1 uio pad
- Affects: CAN

### D103

2026-11-19

- can.s TX refinements of D102: watcher 1 (G_DRV relay) in call mode (idle returns to the interrupted wait, keeping a pulled NB/B0; inside an own frame it ends the frame), release by polling G_DRV (call mode keeps stale edge flags); lost vs bit error by the `call` return address in L instead of rewriting WV0 (3 words vs 5); E_RX clears G_IDLE at the SOF edge, not at its sample (75-clk race window at 500 k)
- Rejected: abort-mode relay with pulls after the idle check (+~30 clk race window); WV0 rewrite
- Reason: correctness of the idle path, fewer words
- Cost: RX 66 + TX 60 = 126 words: does not fit next to uart_tx + uart_rx (142 > 128), cuts needed (design estimate was 93)
- Affects: CAN

### D104

2026-11-19

- can.s fixes found by test_can / T6 (step 3):
- (1) arbitration `call` counts 14 bits (to IDE): a mismatch on RTR is seen at its tock, after the 13-bit call had returned, and was reported as a bit error;
- (2) `mis` turns both watchers off (`watch #0`, `tidle` re-enables the relay): E_RX saw E_TX's own error flag as a stuff error and its relayed flag made the node drive 12 dominant bits;
- (3) the bus-idle wait is the level guard @c1 with CC1 = G_DRV | G_IDLE (G_DRV only rises while G_IDLE is low, `drv` returns at once on a G_IDLE rise) instead of a `jlo` poll loop, which T6 cannot bound (a stale-edge `@rise` guard was rejected: up to ~30 clk late start > the 18-clk arbitration window)
- Rejected: harness exception for poll loops (denied: weakens the checker); `jhi`+`@rise`
- Reason: correctness, T6 bound >= measured on every step (4 maps x 4 phases, all G reached)
- Cost: +2 words: 128/128, runs alone on the flop build; glitch result: 8-clk glitch at 28..72 clk into a recessive bit -> CRC error (flagged, retried)
- Affects: CAN

### D105

2026-11-19

- can.s reviewer fixes, 0 net words (128/128):
- (1) `tc1: @c1 : jhi p1, tc1` waits out a G_DRV raised while the relay was off (after a bit error E_TX sent a queued frame inside the error flags);
- (2) relay on and G_TXA cleared at the head of `drain`, not in `tidle` (a slow host after a lost arbitration made E_RX skip the winner's ACK);
- (3) byte counter decremented after `@hrx : pullh S` (`cmp R0, #1` first; `li R0, #0` before the CRC dropped): an abort during a late-byte wait left one byte and misaligned the TX stream for good.
- Stated as limits (no words left): ACK delimiter / EOF unchecked (SENT and OK at the ACK slot), extended frames error-flagged, rate <= 625 kbit/s (was ~700), host read rate >= 1 byte per 8 bits, arbitration-field stuff mismatch reported as lost; CanNode model: 11 recessive after any dominant (was 17 after its own flag)
- Rejected: EOF check paid by the DLC clamp (-3, would flag legal DLC 9..15 frames network-wide) + CRC wait unroll (-1); extended-frame tolerance (+3)
- Reason: ISO behaviour where words allow, honest limits elsewhere
- Cost: 0 words, 0 cells; regression tests for (1)-(3) fail on the old program
- Affects: CAN

### D106

2026-11-19

- Formal method (Phase 8, formal/PLAN.md): property wrappers `formal/fv_<block>.v` around the unmodified RTL; internal signals reached with yosys `expose` and abstractions with `cutpoint` in the .sby script; engines abc pdr (prove), smtbmc yices (bmc/cover); tools ~/tools/oss-cad-suite (sby/yosys 0.70; system yosys 0.33 too old).
- Rejected: `ifdef FORMAL` asserts in src/ (RTL freeze), `bind` (needs Verific, not in open yosys)

### D107

2026-11-19

- Formal seq fetch (formal/fv_seq_fetch.v): gnt from the proven arbiter's slot model with a symbolic map, phase and engine; link guarantees assumed (EXEC only to a stopped engine without a pending injection, RUN/STEP not while one is pending, one pulse kind per clock) and owed by the link proof; latency stated per cause (redirect and completion ≤ G, ld successor ≤ K, any IR-empty episode ≤ G + 1) because a single G + 1 bound misses a late request after a completion.
- Rejected: bmc fallback (user), one umbrella bound (too weak, see mutants)

### D108

2026-11-19

- Formal seq events/OVR (formal/fv_seq_evt.v): F, D, OVR, fire and waiting checked against a transcription of ARCH 6 with the D065/D084 priorities (clock class inputs irv, mo_v, wf/wabort, undef, cv0/cv1 taken from the DUT, proven in sub-steps 1, 3, 4); proven with free gnt and without the link guarantees (stronger), covers reached under the link guarantees (realistic); .sby scripts expose internals after `proc`, before optimisation.
- Rejected: VERIF_PLAN wording only (a model catches wrong priorities the wording allows)

### D109

2026-11-19

- Engine reset FP = 1 (= PC + 1), was 0 (user decision (b), correctness bug found by formal seq sub-step 3, zero area): with PC = FP = 0 a RUN straight after reset or RST with no EXEC prefetched word 0 as its own successor and ran it twice.
- ARCH 9.1, jspe_seq reset, ISS Engine.reset; regression at ISS (sw/tests/test_iss.py), cocotb (test/test.py) and formal (fv_seq_fetch a_rst, a_fp).
- Bug fix after rtl-freeze-v1, unrelated to protocol bring-up.
- Rejected: HOSTIF host rule only (leaves a trap for any host that skips the EXEC)

### D110

2026-11-19

- Formal decoder check (formal/fv_seq_dec.v): the isa.yaml predicate is generated by `sw/gen_isa.py` into formal/jspe_fv_isa.vh (one line per instruction, then the `undefined:` groups; covered by `--check`); jspe_seq's undef, format and class decodes are compared with it for any IR word (combinational, k = 1).
- Rejected: a hand-written predicate in the wrapper (could drift from isa.yaml)

### D111

2026-11-19

- Formal pins + epins (formal/fv_pins.v, fv_epins.v): all inputs free, no environment assumptions, so no new link obligations; jspe_pins' PAD registers sit in generate blocks and are reached by `rename` + `expose` in pins.sby;
  - ownership stated as equality of every pad register with the ARCH 2.1 function of PAD[j] and only its owner's e_val/e_oe bit; epins pin state checked against a transcription of ISA 8.1 step 2 and the ISA 7 follow rule (D108 precedent);
  - action and wcfg fields decoded in the wrapper from isa.yaml/ISA 5 numbers, not jspe_isa.vh.
- Rejected: a two-copy non-interference miter for ownership (same claim, twice the state), VERIF_PLAN wording only (a model catches a wrong A/B priority)
- Affects: pins, epins: all protocols

### D112

2026-11-19

- Formal fifo (formal/fv_fifo.v): any pushed word can be the tracked one (free input `trk`); it must be the head after exactly as many pops as entries were ahead of it, which with the count and limit properties is full FIFO correctness; W = 8 and 9 by `hierarchy -chparam` per task, the wrapper does not override W (a derived module would lose the exposed ports); no environment assumption except flush (= engine reset) in step 0.
- Rejected: a reference queue model (same claim as the free-choice tracked word, more state)
- Affects: fifo: all protocols

### D113

2026-11-19

- Formal mutant runs are reproducible (user request): `make mutate B=<block>` (scripts/mutate.py) plants every mutant of `formal/mutants/<block>.yaml` (exact old/new text, optional task, depth, reason for an equivalent survivor), runs the block's prove task(s), prints tried / caught / survivors with reason and regenerates the block's line in the Mutants list of formal/RESULTS.md;
  - caught = a prove task fails with a counterexample (an induction-only failure is reported as unproven).
  - arb and seq lists recovered from the 2026-11-19 scratch runs; seq reproduces as 47/49 caught with 2 equivalent (the earlier note said 46/49, 3 equivalent: miscount).
- Rejected: a random mutation generator (unreadable mutants, equivalents not explained)
- Affects: formal: all blocks

### D114

2026-11-19

- Formal link (formal/fv_link.v): the host bit stream is a free input, so a proven link property holds for any host behaviour and the D107 obligations need no host rule if they prove;
  - engine-side inputs are constrained only by seq guarantees proven without the link env (a_run_up; a_xm_up added to fv_seq_wch.v), so the assume-guarantee chain with D107 is not circular;
  - framing is checked against an independently coded byte-level HOSTIF 2–3 parser model whose input is the receiver's accepted bytes (receiver kept, not cut).
- Rejected: bmc with the UART cut (PLAN draft; weaker than k-induction, and the obligations rest on receiver timing: a command clock is never followed by another)
- Affects: link: all protocols

### D115

2026-11-19

- SLOTMAP acceptance wording (user decision): HOSTIF 5, HOSTIF 9, ARCH 2.2 (and VERIF_PLAN 6) now say "accepted only while all engines are stopped and none has an injected instruction pending", which is what the RTL (`busy_any` = any run or xm) and the ISS (`run or xm`) already do and what formal link a_reg proves;
  - an engine with an injected instruction pending is stopped (ARCH 9.2) but its ld/st may wait for a slot, so a map change then could break the fetch/access bounds proven under a constant map
- Rejected: keep "stopped" (did not match RTL/ISS)
- Cost: 0 cells (text only)
- Affects: all

### D116

2026-11-19

- Formal top (formal/fv_top.v): no initial value assumed for any design flop (models X);
  - unbounded part with every block but jspe_pins and the top glue cut to free outputs (a_rst: rst_n low 3 clk earlier => uo_out 0x10, uio_out = uio_oe = 0; a_safe: after a reset a pad drives nothing until an enabling PAD write; k=4), so it holds for any behaviour of link, engines, FIFOs, memory;
  - the silent-host claim (H_RX idle after a 3-clk reset => all pads at reset values) by bmc 40 on the whole chip minus the memory (needs engine inactivity, not stated as engine properties).
- "No X after reset" is claimed for these windows only: afterwards outputs carry program/link data, undefined only if undefined registers or memory are read (ARCH 9.1).
- Rejected: whole-chip k-induction for the idle claim (needs engine-internal invariants), xprop-based X checking (false by design once undefined data is read)
- Affects: top: all

### D117

2026-11-19

- Formal timer (formal/fv_timer.v): every input free (instruction, fire, operand, register writes, pin edges);
  - next state checked against a transcription of ARCH 7 as a one-step relation from the registered state (as fv_epins), the VERIF_PLAN wording as separate named properties, and the ARCH 7 timing formula (pre = 0: tick at k + V + 1, tock at k + V − C + 1) with a symbolic start value;
  - PSC is compared only while running (unobservable while stopped: every restart clears it); decodes from isa.yaml numbers.
- Rejected: the VERIF_PLAN wording only (a model catches wrong priorities, e.g. tstop against an edge sync, D084)
- Affects: timer: all programs

### D118

2026-11-19

- Formal shift (formal/fv_shift.v): every input free; next state and outputs checked as a one-step relation against a transcription of ISA 7 and ISA 8.1 steps 1-3 (as D117);
  - a q action in the instant of a shin sees B/PAR after the sample's tap update (ISA 8.1 step 1 marks the sample tapped, RTL and ISS agree);
  - the only unspecified case, an S register or ld write-back in the clock of a shift (cannot happen in the engine: one instruction fires per clock and an ld completes in a clock with no fire), follows the RTL priority (register write, then write-back, then shift);
  - loop_end and the auto-transfer strobes are compared in E fire clocks, where they are used.
- Rejected: VERIF_PLAN wording only
- Affects: shift: all programs

### D119

2026-11-19

- Flow-side area (src/config.json, user section, user decision): `SYNTH_STRATEGY` "AREA 0" (default DELAY 4 runs ABC `buffer -N 10` + upsize: 9 615 synth buffers ≈ 99k µm², 7 013 of them one per flop-Q net) and `MAX_FANOUT_CONSTRAINT` 16 (was 10; fanout is not a signoff check, slew/cap still repaired).
- Run rule: if slow-corner setup WNS goes negative, drop AREA 0 and keep fanout 16; never touch clock uncertainty or hold margins
- Rejected: T1 lower `CLOCK_UNCERTAINTY_CONSTRAINT` 0.25→0.10 / hold slack margin 0.1→0.05 (−35..−60k): rejected, unmeasured silicon, no OCV derate in the flow, hold failure is unrecoverable post-silicon while setup is not; T4 drop `DESIGN_REPAIR_MAX_WIRE_LENGTH` (−2..−4k): would undo D082 slew fix
- Reason: run 5 diagnosis (PROGRESS): 4 242 hold cells ≈ 69k µm² stay by choice
- Cost: est. −70..−110k µm² placed (57.7 % → ~49–52 %)
- Affects: none (no RTL change)

### D120

2026-11-20

- D119 run rule applied: GDS 44563418098 (AREA 0 + fanout 16) failed slow-corner setup, WNS −4.983 ns, TNS −6 983.9 ns, 2 257 reg-reg endpoints (typ WS 4.282, fast 9.690; hold WS fast 0.101 / typ 0.285 / slow 0.604, 0 slew, 0 cap; DRC, LVS, antenna pass).
- Drop `SYNTH_STRATEGY` AREA 0 (back to default DELAY 4), keep `MAX_FANOUT_CONSTRAINT` 16; clock and hold margins untouched
- Rejected: retry AREA 2 or DELAY 0: not tried, this run did not separate the AREA 0 and fanout-16 setup effects
- Reason: user rule in D119
- Cost: area saving now only from fanout 16 (est. −10..−20k µm²)
- Affects: none (no RTL change)

### D121

2026-11-20

- D120 run rule applied: GDS 44600383906 (fanout 16 only) failed slow-corner setup, WNS −0.499 ns, TNS −35.78 ns, 220 reg-reg endpoints (typ WS 7.077, fast 11.473; hold WS fast 0.100 / typ 0.275 / slow 0.587; max slew 6 slow / 3 typ, 0 cap); placed std-cell area 693 473 µm² = 57.4 % (run 5: 697 098, 57.7 %), i.e. fanout 16 saved 3.6k µm² only (GPL repair 3 305 buffers vs 2 385, hold cells 4 321 vs 4 242).
- `MAX_FANOUT_CONSTRAINT` removed: src/config.json back to the run-5 (known-green) content; area 57.7 % accepted
- Rejected: further flow tuning (other strategies, margins): stopped per user, margins never relaxed (D119)
- Reason: user rule
- Cost: none (config identical to run 5)
- Affects: none (no RTL change)

### D122

2026-11-20

- Local GL sim (`make gl-fetch RUN=<id>`, `make gl-local [T=<test>]`, no RTL): PDK ihp-sg13cmos5l via ciel 3.2 (in .venv) under ~/.ciel at the flow`s PDK_VERSION from tt_submission/pdk.json (run 8: 89d42ee), netlist from the 20 MB tt_submission artifact only.
  - Simulator = OSS iverilog 14 devel through a build/ivl shim, not system iverilog 12: the PDK flop models have no FUNCTIONAL branch and clock only via $setuphold delayed_CLK/delayed_D, which iverilog 12 never drives (all flops X, uo_out X at 290 ns); CI uses TT iverilog 13.
  - The OSS vvp wrapper sets PYTHONHOME/its loader and breaks cocotb embedding, so the shim runs libexec/vvp on system libs with only libvvp.so.1 from OSS. FST off (-none), separate sim_build/gl_local.
  - Rejected: extracting TT iverilog 13 .deb (hard-coded /usr/lib/ivl, would mix with system 12 vpi modules).

### D123

2026-11-20

- GL sign-off runs all 45 top-level tests (phase8-signoff gls step 2, user request): every `skip=GL` (26 tests: runtime only, none needs internal hierarchy; test_random_system_vs_iss reads u_link only with JSPE_SYS_DBG) removed; the GL-reduced parameters inside tests (fewer rates/sizes/frames under GATES=yes) are kept.
- Local runner `make gl-all [M=<module>] [J=8] [GL_TMO=s]`: one compile, then one sim per test in parallel (scripts/gl_all.py, filter `^<module>.<test>$` because test/Makefile pins COCOTB_TEST_MODULES (an env value is ignored, so a name-only filter ran test_ctrl_tgt_two_engines of SPI and I2C together), results/logs `<module>.<test>`, a timeout or crash writes a failure xml; GL_TMO default 3000 s, the slowest test u2_u5 needs 529 s at J=8), merged summary by test_summary.py on the results dir.
- Cost: the template CI gl_test job now runs the whole set serially (est. ~100 ms sim at ~17.7 µs sim/s ≈ 1.6 h, under the 6 h job limit).
- Rejected: keeping the skips (19/45 at GL is not a sign-off).

### D124

2026-11-25

- v2 freeze (user decision on ROADMAP_V2 §4.1): rtl-freeze-v1 stays for step 1 (programs + host only).
- SRAM retry allowed only as a flow/config change on the existing `JSPE_MEM_SRAM` path, max 2 GDS attempts, deadline 2026-12-10, else stay on flops.
- RTL v2 (ROADMAP_V2 §3 A+B, optional C) not approved; go/no-go 2026-12-10 only if SRAM is green and step 1 is done; hard cut-off for any src/ change 2026-12-20.
- The pending src/ comment rename (JS-PE → Cleo, tt_um_notcleo_jspe.v:6) rides on the next src/ commit
- Rejected: lift the freeze now for A/B/C; unbounded SRAM attempts
- Reason: protects the signed-off run 8 design; SRAM fits the existing build switch with no RTL edit
- Cost: 0 cells now; SRAM −133k µm² placed if green
- Affects: all

### D125

2026-11-25

- v2 scope (b) (user decision on ROADMAP_V2 §4.2): USB LS program, 10BASE-T link pulses, PIO host link, SRAM retry.
- Full 10BASE-T out of scope; the write-up documents the measured gap of ROADMAP_V2 §2 (Manchester max TX 2.27 / RX 2.78 Mbit/s vs BIT = 4–6 clk needed, no gap-free shifter↔memory path)
- Rejected: (a) without SRAM; (c) + accelerators A/B/C (+D/E); (d) full 10BASE-T
- Reason: (c)/(d) need the freeze lifted (D124); (b) is programs, host software and flow work only
- Cost: 0 RTL cells
- Affects: USB LS, 10BASE-T (link pulses), host link

### D126

2026-11-25

- v2 clocks (user decision on ROADMAP_V2 §4.3): sign-off stays 50 MHz; USB LS demo runs at 48 MHz (32 clk/bit); every demo assembles with `-D CLK_HZ=<f>` so the .bin CLK record (D089) matches the host clock
- Rejected: one clock for all demos; 40/60 MHz Ethernet grid
- Reason: 48 MHz gives an integer USB LS bit; full 10BASE-T is out of scope (D125), so no Ethernet clock is needed
- Cost: 0
- Affects: USB LS; all demos

### D127

2026-11-25

- v2 re-verification rule (user decision on ROADMAP_V2 §4.4): any src/ change after D124 counts only after isa.yaml → gen_isa → ISS → RTL → formal (affected blocks) → lockstep → bound sweep → GDS → GLS, all green
- Rejected: per-block checks only
- Reason: the run 8 sign-off (D121–D123) must hold for the shipped src/
- Cost: schedule: last src/ change 2026-12-20 (D124)
- Affects: all

### D128

2026-11-25

- Corrects the cause in D058, D061, D062 (user decision on docs/history/sram_retry.md): run 3's LVS failure was a physical open, not the supply names.
  - pdngen cuts stdcell-grid shapes at a hard macro, so every Metal4 strap (D060's 32 column straps included) ended at the macro edge + halo (y = 195.60 µm) and the macro's VDD!/VSS!/VDDARRAY! pins were never connected (no merge in the extracted .ext, 3 floating nets, 1938 vs 1935; PDN log `PSM-0039 Unconnected instance u_mem.u_sram/VDD!`).
- D061's PSM-0069 reported that open correctly; it was not a PSM limitation, and D058's "straps run through macros uncut" was wrong.
- Netgen already pairs `VDD!` with `VDD`; LibreLane's JSON crash comes only from netgen's mismatch section.
- Retry fix: a macro grid in src/pdn_cfg.tcl with straps on all 40 supply columns, joined to the core grid
- Rejected: netgen equate or renamed CDL/LEF (Netgen.LVS never reads the macro CDL, names already pair); disabling LVS
- Reason: evidence from run 3's GDS_logs artifact (LVS report, Magic .ext, PDN log)
- Cost: 0 cells; flow only
- Affects: all

### D129

2026-11-25

- SRAM supply straps (refines D128's fix, local LibreLane 3.1.0.dev4 container on the run's pre-PDN database): src/pdn_cfg.tcl wraps `pdngen`; after the stock grid is built it adds one Metal4 special wire (STRIPE) per macro supply column, all 40, from the macro's bottom edge into the core strap at the same x that ends at macro top + halo (1 µm overlap, the core strap's own x-range, so base-pitch stripes continue straight).
- D060's column straps above the macro stay.
- Local check: 40/40 columns joined, 56/56 Metal4 pin rects covered, PSM "All shapes on net VPWR/VGND are connected" (no PSM-0039/0069), so ERROR_ON_PDN_VIOLATIONS and RUN_IRDROP_REPORT return to the template defaults
- Rejected: a pdngen macro grid (tried: its straps are limited to the macro box, trimmed for having no vias → PDN-0232/0233; with PDN_SKIPTRIM they would still stop short, because pdngen cuts core straps at the macro's own pins bloated by spacing + halo); macro halo 0 (same spacing gap, cells against the macro's pin edge)
- Reason: pdngen joins macro pins only by vias from a layer above; the TT tile stops at Metal4, the macro's pin layer, so the join has to be drawn
- Cost: 0 cells; 40 Metal4 straps over the macro (inside its supply columns)
- Affects: all

### D130

2026-11-25

- SRAM retry attempt 2 (GDS attempt 1, run 45493556558: LVS/DRC/STA/GL green, precheck pin check failed): pdngen promotes Metal4 stripes to VDPWR/VGND pins as drawn, so the 40 stripes cut above the macro became pins starting at y = 195.60 µm and TT's pin check rejects any power pin more than 10 µm from the tile's bottom edge (40 LEF errors).
  - src/pdn_cfg.tcl now replaces each such pin box with one box covering pin + D129 strap, same x-range, from the macro's bottom (3.78 µm) to the top (a second, overlapping box reached the DEF but Magic's LEF kept one label per stripe: local TT pin check still failed)
- Rejected: remove the 40 short pins (passes, but the logic above the macro loses its direct top-level supply taps) / drop the D060 straps (the 8 base-pitch stripes over the macro fail the same way)
- Reason: the precheck pin rule holds for every stripe, including those that cross a macro
- Cost: none (flow only)
- Affects: SRAM build

### D131

2026-11-25

- SRAM build adopted as the shipped build (supersedes D062/D063 as the default; user decision): sram-retry merged into main; `jspe_mem` builds the 512x16 macro by default and `-DJSPE_MEM_FLOP` selects the 128x16 flop fallback (`make lint/test/area MEM=flop`, kept linting and passing make test); `VERILOG_DEFINES` dropped from src/config.json, `JSPE_MEM_WORDS` defaults to 512 in the testbenches and CI, the assembler's default `--mem` is isa.yaml's 512.
- Evidence: run 45553919240 precheck/LVS/DRC/antenna clean, setup WS 2.68 / 9.08 / 12.66 ns, hold WS 0.602 / 0.284 / 0.105 ns (slow/typ/fast), 37.9 % placed incl. macro, GLS 45/45.
- The D058/D061/D062 cause corrections of D128 stand (D130).
- One max-cap left: macro pin `A_DOUT[13]` 0.081 vs 0.064 pF (its net runs ≈ 405 µm to a placement long-wire buffer; GRT estimates 0.042 pF, so post-GRT repair misses it); no one-line flow fix: `GRT_DESIGN_REPAIR_MAX_CAP_PCT` 40 flags the net but inserts no buffer (macro driver), `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` 300 inserts 1 108 buffers in 925 nets (local replay of the post-GRT step); left as a README known issue
- Rejected: keep the flop build as default (57.3 %, 128 words, CAN runs alone)
- Reason: the SRAM build is green on every sign-off check with 4x the memory and ≈ 19 % less placed area
- Cost: synthesized std cells 445 560 → 283 014 µm² (−162.5k) + 45.3k macro; 0 pins, 0 cycles
- Affects: all (512 words: CAN + UART TX + RX fit together)

## D200 to D250

### D200

2026-11-25

- USB LS program (usb_ls.s, not designed in) step 2 choices: token check = 16-bit LFSR key per (address, endpoint) computed by the RP2350 instead of CRC5 or a byte table; IN readiness/STALL in memory (BUFKEY, 16-bit STALL buffer) instead of signal flags; TX CRC via a per-PID LFSR preset in the buffer; no RX stuff-error check; chip disarms the buffer on IN-ACK and on SETUP/OUT; `OWNCHK` option (1 = 127 words, 0 = 120)
- Rejected: CRC5 on chip (needs a second POLY), host-written G_RDY/G_STL (WRREG SIG replaces all eight flags and races engine flags), 0xFFFF reload after word 0 (no free clock at that bit boundary)
- Reason: fits the 128-word flop build with all of USB LS framing and both CRC16s on chip

### D201

2026-11-25

- USB LS step 5: PID checks (SETUP/OUT token, DATA PID) as option PIDCHK (+8 words, only with OWNCHK=0 → 128); default stays OWNCHK=1/PIDCHK=0 (127) with RP2350 rules instead: fence (BUFKEY 0 before any re-arm after SETUP/OUT), re-arm after a corrupted-token disarm, STALL after a bad-PID SETUP; image holds address-0 keys, E_RX presets LFSR_LO 0xFFFF; reset = SE0 on reads < 1.3 µs apart over ≥ 2.5 µs on RP2350 GPIOs
- Rejected: PID checks always on (135 words, over budget); dropping OWNCHK silently
- Reason: correctness choice left to the user with both builds tested

### D202

2026-11-25

- USB LS step 6 (user decisions): builds by `MEMWORDS` (128 default; `-D MEMWORDS=512 --mem 512`), each option overridable: 128 = OWNCHK 1, PIDCHK 0, EOPCHK 1, TXJK 0 (128 words); 512 = OWNCHK 1, PIDCHK 1, EOPCHK 3, TXJK 1 (142).
- EOPCHK n: watcher 0 in call mode, n flag-free `ld`/`jnc0` SE0 checks, `ret` on a crossover (the per-line `.filter` passes crossover SE0; any SE0 ≥ 1 clk ended a packet before);
  - byte loop inlined (call-mode watcher owns L), push two instructions after the last `shin`, ACK tested on S, E_RX sample point SAMPLE 13 clk after the D+ edge (was 16) so an early EOP (crossover skew) cannot preempt the last push; TXJK 1: J/K state in E_TX's C;
  - TXJK 0: D+ read with `@tock` 6 clk before the drive (was ~16 clk after the last one); `ecrc` before `hunt` (−1).
- Assembler: mnemonics may contain digits (`jc0`/`jnc0`, ISA 8.3, were rejected)
- Rejected: flop default TXJK 1 without SE0 confirm (128 words, but any crossover SE0 ends a packet); poll loop with `add`/`jnz` (changes Z/CY under a preempted `cmp`); timer-based confirm (`@c1` on tock: free-running phase at the first SYNC edge)
- Reason: ISS: 512 words pass SE0 skew ≤ 10 clk (210 ns), SE1 ≤ 12; 128 words SE0 ≤ 8, SE1 ≤ 12; read-back ≤ 20 clk; 300 ns random edges with crossover at every transition pass
- Cost: 0 cells; program 128/128 (flop), 142/512
- Affects: USB LS

### D203

2026-11-25

- Read-before-write lint (user request): sw/jspe_lint.py, one hook per engine clock in the ISS (no semantic change), tracks per bit from reset/.init the state the RTL does not reset (R0–R2, S, P, C, T, shared LFSR/POLY; jspe_alu/shift/timer/lfsr have no reset on them) plus L;
  - reads by instruction operands, `@tock` (C), timer starts/reloads (P), `out`/`d`/`f` taps (S bit), `rcfg LFSR`; shifts make S defined bit by bit (a full word shifted in is defined), `lih`/`pullh` write the high byte only.
- `JSPE_LINT` = warn (default, once per site) / error / off; make swtest and swtest-all run with error.
- Result over all programs in all tested `-D` variants: only usb_ls tripped (S at the first EOP, C by `xor C, C`; fixed by .init writes in D202); 20 instruction-level unit tests that preset registers directly are marked `nolint`
- Rejected: tagging values (lost through arithmetic); diffing state after each clock (misses writes of the same value)
- Reason: ISS-level only; cocotb lockstep (X in RTL) remains the backstop for state the lint does not model (memory, pins)
- Cost: 0 cells
- Affects: all

### D204

2026-11-25

- usb_ls.s default build = 512 words (follows D131): `MEMWORDS` defaults to 512, so the option defaults are OWNCHK=1 PIDCHK=1 EOPCHK=3 TXJK=1 (142 words); the 128-word set is `-D MEMWORDS=128 --mem 128` for the flop fallback; sw/tests pin MEMWORDS=128 where they test that build; host/examples/usb_hid.py defaults to the 512 image
- Rejected: keep 128 as the default (D202)
- Reason: the shipped chip has 512 words, so the default image should use all checks
- Cost: 0 cells, 0 pins; +14 words vs the 128 build
- Affects: USB LS

### D205

2026-11-25

- Bridges (BACKLOG rank 1, program-only): UART→SPI uses a 32-slot ring with a per-slot state bit instead of shared WP/RP words (4 registers cannot hold two pointers + mask + address): free = bit 15 set (ring initialised 0x8000), a stored byte has bit 15 = 0 (no lih before the stop sample);
  - pointer work interleaved with the first data samples (both needed to reach UBIT 14); overrun = drop newest + evt #2; G0 level wait with clear-then-reload (edge guard rejected: sset on a set flag gives no edge).
- I2C→UART: 1-word mailbox + SCL stretch.
- Buffers at the top (ring 512−N…511, mailbox at BR_MBOX = 479 since D209 (was 511, overlapped the ring), .space + .assert code end below; word 0 = halt, not data: reset PC = 0, D109); pointers 0x10000−N…0xFFFF wrap on add #1 overflow. docs/spec/programs/bridge_design.md

### D206

2026-11-25

- bridge_uart_spi.s samples EARLY = 3 clk before the bit middle (reviewer: at UBIT 14 a 2 %-fast sender failed; start edges are answered late after st + sset, the lateness built up).
- EARLY 2-3 pass -2/0/+2 % at UBIT 14 in 4 phases (4-5 lose +2/3 %); max stays UBIT 14 (13 fails at -2 %).
- Alternative rejected: restate max as UBIT 16.

### D207

2026-11-25

- make swtest / swtest-all run pytest-xdist (-n auto, pinned 3.8.0 in test/requirements.txt), with PYTEST_DISABLE_PLUGIN_AUTOLOAD=1 + -p xdist.plugin so every shell behaves alike (autoload on would double-register xdist; off also keeps ROS plugins out); harness.record appends with one O_APPEND write. swtest 17 min -> 3 min 27 s on 16 cores.
- Alternative rejected: per-file sharding in the Makefile.

### D208

2026-11-25

- Fault injection (BACKLOG rank 2, program-only): `-D FAULTS=1` variants of uart_tx, i2c_tgt, spi_tgt, can (TX) read one fault word per engine at FAULT_W + ENG = 475…478 (D209; was 508 + ENG, overlapped the bridge ring) (ARMED[15] TYPE[14:12] POS[11:8] ARG[7:0]) once per transaction and write 0 when the fault is done (fires once, host confirms by RDMEM); default images byte-identical; random campaigns from a seeded host PRNG; hot-unplug = PAD en 0, no program.
- Design: docs/spec/programs/fault_design.md
- Rejected: one shared word at a single address (two faulted engines in one campaign would collide); on-chip LFSR randomness (shared with CRC users, not host-reproducible); controller-side CS glitch (spi_ctrl) deferred, not in the user's step list
- Cost: words estimated: uart_tx ≈ +18, i2c_tgt ≈ +28, spi_tgt ≈ +14, can ≈ +7 (SRAM build only); 0 cells; fault words 512-word build only
- Affects: EI1; UART, I2C, SPI, CAN; any variant program

### D209

2026-11-25

- Chip-wide data map (user request, after the fault words at 508–511 overlapped the bridge ring 480–511 and mailbox 511): docs/spec/memmap.md + docs/spec/programs/cleo_mem.inc (.equ): ring 480–511 (stays: branch-free wrap needs it to end at 511), BR_MBOX 479, FAULT_W 475–478 (+ ENG), USB_BUF 465–474, code below MEM_DATA = 465; 128-word build: usb_ls alone, buffer USB_BUF_FLOP = 118.
- Assembler: `.include "file"` (relative to the includer, nesting ≤ 8, symbols per file) and `.reserve addr, n` (no other file may store or reserve there; stores already collide word by word).
- Bridges and usb_ls use the symbols; usb_ls 512-word build +3 words (145: three li of a buffer address ≥ 256), 128-word image byte-identical
- Rejected: USB buffer left at 246 (< 256, one-word li; in the middle of code space, collides with CAN TX code range); fault words in a separate low band; a separate image-build overlap tool (the assembler already sees every file of an image)
- Reason: one rule for every data region, overlaps caught at assembly
- Cost: 0 cells; usb_ls 512 +3 words
- Affects: bridges, usb_ls, fault variants, any program with a data region

### D210

2026-11-26

- Fault step 2 as built: uart_tx FAULTS reads FW in the start bit (stop→start path unchanged), decode laid out so each fault path takes one conditional jump and gets its own `.deadline` → BIT ≥ 46 clk (break path 45);
  - low stop bit is followed by a normal stop bit (else the line stays low into idle);
  - break needs ARG ≥ 2. i2c_tgt FAULTS checks FW in a `call` at each ACK slot it gives (SCL held, so only stretching: ≈ 40 clk unarmed), POS = ACK slots to pass (counted down in FW), CY = 0 on return = slot handled; R2 (TSU − 1) is borrowed and reloaded;
  - stuck SDA clears TCFG during the hold so SCL falls do not re-time the timer.
- `.include` falls back to docs/spec/programs (tests assemble program text under bare names).
- I2cControllerModel records `errs` (SDA 0 while released)
- Rejected: POS per transfer (needs a byte counter: no free register); a check on the stop→start path (−2 Mbaud more)
- Cost: uart_tx 29 + FW, i2c_tgt 99 + FW words; 0 cells
- Affects: EI1; UART, I2C

### D211

2026-11-26

- Fault step 3 as built (can: only an armed word is applied, pending form 0x8000 | ARG, unarmed words ignored; 150 + FW words): spi_tgt FAULTS decodes FW once after CS falls (R0 = POS << 4 counted down by `add #-16`, R2 = XOR mask or SHCFG value, handler address in L via `mov L`), the per-byte path adds `add` + `jnc` (+8 clk) and a firing byte enters its handler by `ret`;
  - the change lands ≈ 30 clk after the 8th edge, so SCK ≤ 1 MHz (tested to 1.67 MHz) and the first edge ≥ 160 clk after CS falls (armed decode, static 141 + HOLD). can FAULTS: armed FW → pending mask ARG << 1 at NB pull, XORed (ARG << 1, from pending 0x8000
- Rejected: ARG) into LFSR_HI after the last data tick and before E_RX's step, so the CRC delta is one LFSR step of it (bits 8..1 without a trailing stuff bit; reviewer), so the 13-clk CRC read window is untouched (rates unchanged, 625/500/125 tested); the own E_RX shares the LFSR and reports OK; receivers give no ACK → E_TX event 4 → host retry
- Reason: spi: decide one byte ahead (cannot cover POS 0), check after each `ld` with in-line decode (90 clk: ≤ 400 kHz); can: XOR S inside the CRC window (+1–2 instr: ≤ 446 kbit/s)
- Cost: spi_tgt 68 + 8 + FW, can 147 + FW words; 0 cells
- Affects: EI1; SPI, CAN

### D212

2026-11-26

- Fault reviewer fixes: spi_tgt FAULTS idle rewrites SHCFG (8 bits, also the wrst) so a short/long word cut by CS cannot shift later frames (+1 word, 69 + 8 + FW);
  - i2c_tgt TYPE 1 returns Z = 1 and a NACKed address goes to idle (a NACKed read address used to keep SCL held as transmitter), stretch path has its own Z = 0 exit, stuck SDA clears FW before re-enabling the watchers (111 + FW; bus-visible unarmed ACK stretch now +10–17 clk at 400 kHz);
  - can CRC wording = one LFSR step of ARG << 1; uart break ARG < frame bits is a corrupted character, not a break (documented); spi_tgt clears FW at frame start (lost if the frame is shorter than POS, documented);
  - undefined TYPEs alias, so host/fault.py check() refuses TYPE 0 / not in SPEC; assembler records the included file for listings / errors and owns words by program;
  - tests: read-address NACK, cut-short SPI words, ARG 7/8, two faulted engines, digest over .init/.entry/.pad
- Rejected: per-program TYPE[2] decode in every variant (words in all four for a host-side rule)
- Cost: 0 cells
- Affects: EI1

### D213

2026-11-26

- Monitor design (programs/monitor_design.md): UART = 2 x uart_rx as is; SPI = 2 engines (MOSI, MISO) with apush micro-loop + CS-rise abort; I2C = 1 engine, START/STOP found by a per-bit CC0 guard (SCL fall or SDA edge away from the sampled bit) so CC1/watcher 1 stays free for the timestamp wrap event (evt 62); in-band LOST evt 63 at frame end on OVR (plus the chip notice); ACK implied, NACK = event; no MEMMAP region
- Rejected: I2C START/STOP on two abort watchers as i2c_tgt (no cell left for the wrap → ambiguous timestamps); raw logic-analyser stream (link-bound); per-line I2C engines
- Reason: decoded stream fits the link; every loss marked in order
- Cost: program only, est. UART 16, SPI 24, I2C 35 words
- Affects: UART, SPI, I2C monitors (MON1)

### D214

2026-11-26

- Monitor step 2 as built (spi_mon.s, 14 words shared by both engines; TS 40): CS rise = watcher 0 abort, fin straight-line for whole bytes (17 clk) → CS high ≥ 25 clk (40 after partial/loss);
  - full FIFO ends the frame (pull from the empty RX FIFO sets OVR, @never until CS rise) instead of a retry push, since a late re-arm samples the next edge late (silent bit flip found in the ISS);
  - TS: watcher-1 wrap call races the capture, so captures ≤ 40 clk before / ≤ 32 clk after a wrap wait for its evt 62 (exact host rule: W − 1 for T < TSW), and a CS-rise abort that cuts the wrap call is flagged by evt 61 (host repairs via end < start);
  - TS rules CS high ≥ 240 clk, first edge ≥ 160 clk, data hold ≥ 14 clk.
- Burst-to-memory mode not built (≈ +16 words + 2 buffers, SCK ≈ 2.9 MHz; PIO link gives the sustained gain)
- Rejected: retry push (silent late sample); @htx-blocking LOST event (clears next frame's latched edges); wrap count from T comparison at frame end (needs frames < 1 wrap, misses ticks in fin); TS < 256 heuristic (wrong after long idle)
- Reason: every loss marked or the rule is stated; exact timestamps
- Cost: program only
- Affects: SPI monitor (MON1)

### D215

2026-11-26

- Monitor step 3a as built (i2c_mon.s, 39 words, 1 engine): START/STOP on two abort watchers as i2c_tgt instead of the per-bit CC0 guard of D213 (simpler, no unlatched-cell race at 1 MHz); hence no I2C timestamps (no cell for the wrap watcher).
- Sr = START while C (flag) ≠ 0; ACK implied, NACK evt 4; stretch = low phase before/after each ACK ≥ TLOW steps (timer free-running /16, ±1 step, modulo 21 ms), evt 5 + lo, hi; unfinished bytes at START/STOP dropped without an event (the Sr/STOP setup bit looks like a first data bit)
- Rejected: per-bit CC0 guard (cell is a live pulse: an SCL fall before the guard arms is lost); measuring every low phase (no micro-loop: too slow for 1 MHz)
- Reason: bus history identical with/without the chip, decode exact at 100 k/400 k/1 MHz
- Cost: program only
- Affects: I2C monitor (MON1)

### D216

2026-11-26

- Monitor step 3b as built (uart_mon.s, 30 words, 2 engines, shared code): timestamped UART monitor as a new program (uart_rx restarts its timer per character, so it stays the no-TS monitor, unchanged);
  - samples by tock from the start-edge capture (C -= BIT), record [evt 63] [evt 60] lo hi byte [evt 1] pushed after the stop sample with one T read deciding both the wrap wait (TSW 64 / TSH 16) and evt 60 (wrap since capture);
  - LOST before the record so the host resyncs on a partly dropped record; rule stop sample → next start ≥ 160 clk (back to back ≤ 156 kbaud)
- Rejected: TS pushed at the start edge (wrap wait would delay the first samples); per-record event prefix (2 link bytes per character); second T read before the push (latency > TSW: wrap error found in the ISS sweep)
- Reason: exact timestamps and resync after loss
- Cost: program only
- Affects: UART monitor with timestamps (MON1)

### D217

2026-11-26

- uart_mon speed modes (user request): TS=0 (default) = uart_rx timing on both engines + in-band LOST (12 words, 2.63 Mbaud back to back, BIT ≥ 19); TS=2 = timestamp only the first character after a span ≥ 2^IDLE bits (or a wrap call seen via L, cleared each stop), pushed as evt 58/60 + lo, hi in the first data-bit gap outside the wrap window, byte pushed during the stop bit (49 words, 1 Mbaud back to back ±2 %).
- Bug found by the widened sweep and fixed in TS=1/2: a wrap call right after the start edge delayed the start-middle C write past T → tock missed, engine deaf 65536 clk; start path now 2 instructions after the capture (S = BIT/2, previous stop in R1 prepared before the edge)
- Rejected: TS=2 with a skip event when in the window (loses timestamps); burst timestamps pushed at the burst end (needs a wrap counter, no register)
- Reason: fast default, timestamps at burst granularity at 1 Mbaud
- Cost: program only
- Affects: UART monitor (MON1)

### D218

2026-11-26

- Monitor reviewer fixes: spi_mon TS adds a @tock wait (TSK steps after a T read, modulo TSP + 1) after the CS-fall timestamp, so SCK edges latched during a wrap call at CS fall are dropped (silent stale bit found by the reviewer; TS rules now first edge ≥ 240 clk, CS high ≥ 280 clk, CS rise ≥ 32 clk after the last edge; 48 words);
  - evt 61 repair = no evt 62 since the later of the start TS and the last data byte, or end < start (end < start alone missed frames starting just after a wrap);
  - TS variants start both engines' timers with a shared entry `boot: tsync` in the common RUN (was per-engine .init: A/B offset = EXEC gap, can exceed a wrap);
  - host/monitor.py: time epochs after LOST, SPI frames closed at evt 2 with dropped evt 1/2 kept as lost frames (pairing stays aligned), cut I2C stretch records skipped, UART TS 1/2 evt 63 flags the next record and TS 2 flags the ≤ 2 bytes before it (possible timestamp fragments)
- Rejected: rule-only fix "no SCK edge 16 clk before CS falls" (another target's traffic is the use case); reverting to end < start only
- Reason: no silent stale bit or wrap error inside the stated rules
- Cost: program + host only
- Affects: SPI/UART monitors (MON1)

### D219

2026-11-26

- PIO host link clocking (docs/spec/pio_link_design.md): sys 96 MHz, clk = sys/2 = 48 MHz, PIO 8 cycles/bit at div 1 = 12 Mbaud (B = 4); 50 MHz option sys 100 MHz; TX word carries a per-byte force flag so command bytes bypass H_RDY (HOSTIF 1) without switching flow control; RX by DMA into a 16 KB ring with lap count.
- Protocols: all host traffic, monitors (×4 sustained).
- Cells 0.
- Rejected: sys 144 MHz (clk ÷3 duty 33/67 %), hardware UART (≤ 3 Mbaud, D090).

### D220

2026-11-26

- PIO model validation (user request): sw/pio_emu.py and the link programs are both ours, so the model is checked against independent references by scripts (not CI): pico-examples uart_tx/uart_rx reproduce their documented timing (8-cycle bits, 80-cycle bytes, first sample 12 cycles after the edge, irq on break) and our forced-byte TX equals the pico TX waveform (scripts/pio_check_pico.py);
  - our TX/RX give identical waveform, issue trace and RX FIFO on rp2040-pio-emulator 0.88.0 in its own venv (pytest 9 pin), scripts/pio_check_xemu.py; an injected delay bug fails 24 checks.
- Differences of rp2040-pio-emulator (not of ours): no in_base (WAIT PIN / IN PINS read absolute GPIO n), WAIT source ignored, no input synchronizer, no side-set opt, delays skip clock. pio_emu gained side-set (opt), IRQ set/clear, trace.
- Cells 0.

### D221

2026-11-26

- Measurement programs design (docs/spec/programs/measure_design.md, BACKLOG rank 4): timestamps from a free-running timer with a tick call watcher emitting wrap events (host reconstructs time, D218 pattern);
  - frequency counter = 16-rise shin loop gated by a one-shot tset + abort watcher (fixed dead time per gate, calibrated); NEC decoded on chip by sampling 1.125 ms after each mark end (shin + SHCFG inv), complements checked on the host;
  - autobaud self-configures uart_rx timing from 8 bit times of 0x55 (BIT + FRAC + PRE) with host re-EXEC as fallback.
- Protocols: pulse/PWM/tach, frequency, NEC IR, UART at unknown rate.
- Cells 0.
- Rejected: host-side NEC decode from raw edges (link rate, ~100 records per frame), autobaud from the start bit alone (±1 clk on 1 bit = 2 % at 1 Mbaud), reciprocal counter in (b) (needs memory scratch; (a) with AVG covers low frequencies).

### D222

2026-11-26

- Measurement step 2 (user-approved change of D221 for the meter): meter.s restarts the timer in hardware on both edges (TCFG sedge = both, swin = 1, C = P = 0xFFFF, one-shot saturating), each capture = the phase that just ended, 7 words; the free-running timer + wrap events of D221 could not tell high-phase from low-phase wraps (rise pushed after the fall).
- EXT = 1 (user option, ≤ 4 words: +2): periodic hard sync + tick call watcher `evt #1; ret`, each capture pushed before the next edge so a phase's wraps precede its record; same-clock edge + tick verified (watcher preempts, capture re-executes: no double count); edge 0–13 clk after a wrap −12…+13.5 clk (measured).
  - freq.s: shin input = p1 bound to constant 1 (a late-answered rise shifted the pin's 0: popcount undercount, found on the ISS), pass = `add S, #1` + `adc R0, R2` (S = 0xFFFF clears, CY counts; each unguarded instruction costs ~4 clk), window = tock to tick of one tset (the @tock wait ≥ 1 clk drops handler-latched rises, which made OVR fire every window), OVR → evt 2;
  - 17 words; measured ≤ 7.1 MHz, pulses ≥ 1 clk.
- Host rule: meter while f ≤ link record rate (50 kHz B = 16 / 200 kHz B = 4; error 20 ns / T at any f), freq above (1 edge / window).
- Protocols: pulse/PWM/tach/frequency.
- Cells 0.
- Rejected: apush counting (link-bound, 5 MHz at B = 16), 32-bit pass counter (+1 instruction per pass = lower max f), wrap-window waits as in spi_mon (min phase ≥ 50 clk near wraps).

### D223

2026-11-26

- Measurement step 3: nec.s (29 words) samples each bit 0.84 ms after the mark end (D221's 1.125 ms is exactly the end of a 0-bit's next mark: no margin), one-shot timers for leader mark ≥ 6.75 ms and space classes, tick abort watcher only inside a frame, complements on the host;
  - CLK_HZ/PRE parameters so fast ISS tests run the same code at 781.25 kHz (one slow test at 50 MHz).
  - autobaud.s (75 words, D221 est. 30): the edge-restart idea of D222 (TCFG sedge = falls) replaces tsync + free wrap count, so no tick can fall between a capture and its 32-bit sum (the wrap race); FRAC from the 3 bits below BIT;
  - the stop/bit-8 validity check of D221 dropped (the rate is still being computed then at 1 Mbaud; rule: next start ≥ 140 clk after the last sync fall, measured), a wrong sync shows as framing errors and the host re-RUNs; BIT < 15 → evt 3 and re-measure.
- Protocols: NEC IR, UART at unknown rate.
- Cells 0.
- Rejected: free-running timer + R0 wrap read after the capture (tick between the two reads = +65536), timer-sampled stop check (needs ~3 bits after the sync at 1 Mbaud).

### D224

2026-11-26

- Measurement step 4: host/measure.py (meter/stats/freq/gate_for/nec/autobaud decoders, choose(): meter while f ≤ 0.64 × link record rate, EXT below 200 Hz, step_up on over range).
- MEAS-R lockstep (meter E0 + freq E1 on one pin) found three real-link defects hidden by ISS direct mode: meter read T before any start (T not reset, ARCH 11: .init tset 0), freq pushed 5 bytes non-blocking into the 4-entry FIFO (@htx, 4 bytes), autobaud lock record 5 entries (4 bytes, no marker); meter rule per record: falls ≥ one record's link time (40·B, ≤ 100·B with escapes + stream change, + other streams).
- Reviewer fixes: freq gate tick between add S/adc R0 lost 16 edges unreported (gate: adc R0, R2 first; 17 words; swept regression test), meter 1-clk low reads 21–22 (swin T = C window) → host flags readings ≤ the minimum, PRE > 0 short (≤ 1 step) + suspect next phase, nec `start: watch #0` entry (30 words), autobaud `wrst` at ab, host record resync, autobaud wrap-call bound documented. nec.s joins the T6 sweep with structured IR stimulus (bound = measured on every step).
- Cells 0.
- Rejected: blocking meter pushes (a late capture is wrong, not late), evt marker for the autobaud record (5 entries > FIFO).

### D225

2026-11-26

- Scenario runner design (docs/spec/scenario_design.md, BACKLOG rank 5): one YAML file (programs + -D, engines, lfsr_share, gpio.drive, stimulus, expects with tolerances, timeout) runs on ISS, cocotb RTL and the board with one verdict; conflict check before load (engines, pad owners incl. host GPIO, MEMMAP .reserve, .slots agreement, LFSR users, CLK_HZ); board cold start = all RP2350 GPIOs inputs without pulls, drive only ui_in[3] + the scenario's gpio.drive.
- Protocols: all (bring-up, repeatable demos).
- Cells 0 (host/docs only).
- Rejected: a new .bin record for the GPIO plan (chip never needs it; BACKLOG §1 row 1).

### D226

2026-11-26

- Board cold start uses the TT firmware's RPMode.ASIC_MANUAL_INPUTS (tt-micropython-firmware @15ba5ce, src/ttboard/mode.py, pins.py begin_asic_manual_inputs), not the default ASIC_RP_CONTROL that makes every ui_in an RP output (begin_asiconboard), so a Pmod may drive ui_in;
  - clk via project_clk_driven_by_RP2(True) + clock_project_PWM, pulls cleared per pin (firmware default PULL_DOWN, gpio_map_dbv3 default_pull), then only ui_in3 + scenario gpio.rp switched to Pin.OUT after a contention read.
  - config.ini [DEFAULT] mode = ASIC_MANUAL_INPUTS so boot (main.py DemoBoard.get()) never drives ui_in.
- Cells 0.
- Rejected: RP_CONTROL then per-pin release (every ui_in driven between boot and release).

### D227

2026-11-26

- Scenario step 3: one Run loop drives the ISS (direct, or `link: wire` with the HostLink model) and the RTL (test/test_scenario.py, lockstep Bench over the real link, uart_echo in make test; can_uart also passes on RTL);
  - partners are pad models from sw/tests (UartSender, CanNode, usb_host) plus square / wire; pin mode `:shared` lets a protocol model share a chip push-pull pad (USB D+/D-);
  - expects reuse the host decoders (host/monitor.py, measure.py) so the board judges the same way.
- Board backend = PC export (JSON + .bin) + host/scenario_board.py, NOT RUN ON HARDWARE.
- Finding: usb_ls 512-word build counts E1 late = 14 per enumeration in test_usb_enum (own=2) too, never asserted there; usb_enum.yaml leaves late out of `clean` (no program/RTL change, host-only task).
- Cells 0.
- Rejected: a separate runner per backend (verdicts would drift).

### D228

2026-11-26

- usb_ls 512-word build: E1 `late` = 14 per enumeration was the IN-to-EP0 NAK guard (`inak: @rise p1`) fired 3–4 clk after SE0 → J from its latched flag (EOPCHK 3 confirmations + ACK test first + taken jz ein + 2-word li S, #KEY0 = 64 clk = the SE0).
- Fix (program only, +2 words, 147): with EOPCHK > 1 the IN test runs first and falls through to the key checks, KEY0 fallback uses `add S, #-2`; 128-word build keeps its order (full, never late). late = 0 in both builds, 4 phases; margins and the ≤ 131 clk (4.1 bit) turnaround bound for SE0 ≥ 21 clk in usb_ls_design.md §13; test_usb_enum and usb_enum.yaml assert late = 0.
- Protocols: USB LS.
- Cells 0.
- Rejected: proving harmless only (cheap fix existed), KEY0 copy after KEY1 (MEMMAP + RP2350 change).

### D229

2026-11-26

- Scenario reviewer fixes: gpio.rp pins are push-pull (`:od`/`:shared` only in gpio.pmod); partners without an on-board model are exported as operator steps on pins the RP2350 leaves as inputs;
  - cold start drives H_RX high before reset release (no break / 0x8C), teardown = STOP + RST + reset_project(True) before pins are released; board verdict INCOMPLETE on any SKIP or operator step; ISS reads released chip-od / gpio-od lines high;
  - `link: wire` boots stopped, RUN after the 800-clk break drain (t0 = RUN in both ISS modes); RTL backend keeps the stream selected during load; fault stimuli need a reserved FAULT_W + e and an armed defined word; two partners on one pin rejected;
  - SPI frames that are not whole words fail; timeout adds a FAIL line; `clean` gains halt, notes marked n/a on direct ISS; `backends` enforced; spec example fixed and run.
- Open (reviewer): no test combines SE0 21–30 clk with the minimum SETUP→DATA gap for usb_ls (est. ~10 clk margin).
- Cells 0.

### D230

2026-11-27

- JTAG controller (PROTOCOL_MATRIX 1.1, program-only, jtag_ctrl.s 23 words, 1 engine): one command = header (held level, TMS or TDI, n 1–8) + data byte, one TDO byte back; host/debug.py walks the TAP (BFS on the 16-state graph) and splits scans (n − 1 bits TMS 0, last bit TMS 1).
- SPI-mode-0 timing from spi_ctrl (tick fall + launch, tock rise + sample): BIT ≥ 6, TDO window (SMP − 3) clk − 10 ns, 6.25 MHz at BIT 8 / SMP 6.
- TRST is an RP2350 GPIO.
- Rejected: a (TMS, TDI) pair per TCK from the host (2x link bytes, software bit loop).
- Design: programs/debug_design.md.

### D231

2026-11-27

- JTAG TAP emulator (PROTOCOL_MATRIX 1.2, program-only, jtag_tap.s 94 words, 1 engine per TAP): one `@rise p0 : jhi/jlo p1` per TAP state; Shift-xR = shin loop with TDO following S[0] (exact shift register ≤ 16 bits, IDCODE swaps S/R2 per 16 bits); exit edge = watcher 0 (rise & TMS, abort; handler shifts the last bit); TRST = watcher 1 via p2's input bind (p2's output is TDO); IR decoded at Update-IR into P = Capture-DR routine (decoding at Capture-DR failed at TCK 36 clk).
- Measured (ISS): TCK period ≥ 36 clk (1.39 MHz) default slot map, ≥ 18 clk (2.78 MHz) solo; 32 fails.
- Chains: one engine per TAP (TDIPIN/TDOPAD), tested E0 → E1.
- Rejected: a state register decoded per edge (3–5 instructions per edge).

### D232

2026-11-27

- SWD host (PROTOCOL_MATRIX 1.3, program-only, swd_host.s 68 words, 1 engine): the transaction (request, turnaround, ACK, data or turnaround only; write bytes dropped when not OK) is on chip so the data phase needs no host round trip; parities, WAIT retries, line reset, JTAG-to-SWD and TARGETSEL (raw command with a released window) are host/debug.py.
  - tx/rx subroutines restart the clock per word (tsync), all edges inside a word exact; target answer window BIT − 4 clk (tested; BIT − 2 fails), BIT ≥ 6 (8.3 MHz).
- Rejected: ACK branching on the host (one round trip per access); parity on chip (+8 words; the host computes the request parity anyway).

### D233

2026-11-27

- SWD DP emulator (PROTOCOL_MATRIX 1.4 + 1.5, program-only, swd_dp.s 189 + 5 box words, MDROP = 1: 209 + 5, 1 engine per DP): request dispatched by a 16-entry table while the stop and park edges pass (`@rise : jhi/jlo`), so the reply costs one `ret` after the park edge;
  - state code = C (WDATAERR, reset state) | ST read between stop and park (moving it out of idle took back-to-back writes from failing at 60 clk);
  - DPIDR/CTRL-STAT/ABORT/RDBUFF on chip, AP + SELECT through a 5-word box per engine (MEMMAP SWD_BOX 455–464, MEM_DATA 465 → 455), posted AP reads, WAIT while the box is busy, host AP error → STICKYERR → FAULT;
  - released turnaround cycles skipped (they float high); parity of read data by chaining TAPCFG podd across the two 16-bit words.
- Measured (ISS, host sampling at the falling edge): SWCLK period ≥ 64 clk back to back (781 kHz; ABORT after an AP error is the longest path), ≥ 48 clk with ≥ 2 idle cycles.
- MDROP: TARGETSEL after a line reset without ACK selects/deselects (two DPs on one bus tested); a DPIDR read right after a line reset is still answered.
- RTL: DBG-R2 swd_host ↔ swd_dp.
- Rejected: AP data through the 4-entry RX FIFO (a 4-byte value can be split across the reply decision); one copy of the code for two DPs (no free register for a per-engine box base).

### D234

2026-11-27

- SWO (PROTOCOL_MATRIX 1.6): NRZ = uart_rx.s unchanged (ITM stream 115.2 k–3.125 Mbaud ±2 %, host/debug.py itm_decode; > 3.3 Mbaud is refused by the assembler's deadline check).
- Manchester SWO stays PROG: manchester.s locks on a 0x55 preamble + 8-bit SFD and shifts MSB first, SWO Manchester frames start with one start bit and send LSB first; needs a hunt-for-start variant (not written in this run).

### D235

2026-11-27

- Debug reviewer fixes: jtag_tap swaps the IDCODE halves in the exit handler when the exit edge completes a 16-bit word (Pause/Exit2 resume at bit 16/32 sent wrong TDO), TRST checked in both exit handlers (a TRST fall in the exit-edge clock lost to watcher 0) → 94 words;
  - swd_dp: TARGETSEL with a data parity error deselects (both DPs answered the next DPIDR, two pads driven), CTRL/STAT write WAITs while the box is busy, DPIDR RES0 bits [19:17] cleared (0x0C001001), jump trampolines start with a real instruction (a jump target that is a bare jmp fires and confused arm_steps) → 189 + 5 (MDROP 209 + 5);
  - headers: swd_host BIT 6 needs SMP 3, answer window as tested, swd_dp line-reset counts and DAPABORT stated;
  - tests: two-DP clash counted, IDCODE pause at bits 15/16/17/32, TAP 32-clk and solo 16-clk negatives + 18-clk solo pass, CSW-while-busy, TARGETSEL parity.
- Not changed: DAPABORT (documented), box write ordering exercised only between requests in ISS.

### D236

2026-11-27

- PS/2 device (PROTOCOL_MATRIX 2.1, program-only, ps2_dev.s 67 words, 1 engine): timer periodic HALF (tick = CLK edge, tock = mid-phase); DATA changes and the host-inhibit check (CLK read low while released) at the tock of CLK high;
  - request-to-send = watcher 0 (rise CLK & DATA low) in idle + level check on entry; bus-idle window opened by a level condition cell (CLK high & host byte), checked at both ends;
  - one byte in flight with evt SENT/ABORT, received bytes preceded by DROP/PERR, FERR clocks on until DATA is released.
- Keyboard/mouse command models on the host (host/ps2.py).
- Rejected: per-bit host round trip (inhibit check and ACK must land inside a CLK phase), software parity (PAR/q), a sniffer (third engine, optional).

### D237

2026-11-27

- PS/2 host (PROTOCOL_MATRIX 2.2, program-only, ps2_host.s 47 words, 1 engine): frame start = watcher 1 on the CLK fall (idle only); frames read as a 9-bit word (start + data, SHCFG kept in L), parity/stop by smp, start via shr CY;
  - timer prescaler 16 with TCFG hard sync on every CLK fall = per-bit timeout watcher (TBIT 200 µs) and, via tsync, the inhibit (the own CLK fall restarts it with the same period, so no wait for CLK low); TFIRST 15 ms for the first device clock;
  - commands 0x00/0x01/0x02+byte, results evt ACK/NACK/TMO.
- Rejected: a spin-wait for CLK low + separate TINH one-shot (unbounded loop in the static bound, 110 µs instead of 200 µs saved nothing), drain-until-quiet after a start error (swallowed back-to-back frames: all 11 bits are read instead).

### D238

2026-11-27

- PS/2 reviewer fixes: ps2_dev reads CLK at the start-bit tock (a 100 µs inhibit right after the idle check ended before the first check, frame lost with SENT) and at the 11th fall (inhibit between the stop check and the last fall lost the byte with SENT) → 70 words;
  - FERR clocking loop checks the inhibit and reports after DATA is released (no stale tick from a blocked evt);
  - ps2_host holds CLK low from the 0x02 on (a frame passing while the data byte came was lost) and from the last fall of a frame until idle (a full host FIFO lost the next frame) → 49 words; TDSU rounded up (≥ 5 µs); host/ps2.py transact asks FE on TMO.
- Tests: inhibit in CLK high incl. the pre-11th-fall window, 100 µs inhibits around the start, RABORT at parity/stop, split 0x02, send TMO mid-command, FIFO full; PS2-R1 now inhibit + DROP (a mid-frame inhibit from ps2_host is no longer possible by design).
- Not changed (documented): ~5 clk DROP window, unlimited FERR clocking, 0x00 watcher gap.

### D239

2026-11-28

- PS/2 host framing-error retry bounded (PROTOCOL_MATRIX 2.2, program-only, ps2_host.s 57 words, +8): a start-1 / stop-0 frame is answered on chip by Resend 0xFE through the normal send path (CLK already held low = the inhibit), up to 3 per byte; the 4th framing error in a row → evt 4 FERR (code kept, meaning now "3 Resends failed"), lines released, count back to 3.
- Count in R0 (free after .init): reset by a good frame and by a host 0x02; R0 < 3 at pulse 11 marks the program's own Resend, whose ACK gives no event (NACK / TMO are reported); cmp before tsync (flags survive to the jnc) keeps the result-event bound at 21 clk. host/ps2.py transact: no host resend on FERR, its own parity/TMO resends bounded by `tries`.
- Rejected: host-side retry only (the old unbounded loop in transact; host round trip per frame), a new event code (4 would have become unused).
- ISS only (PS2-R1 lockstep unchanged and passing; it has no framing errors).

### D240

2026-11-28

- SWO Manchester (PROTOCOL_MATRIX 1.6, program-only): swo_man.s 6 words, 1 engine, separate file (manchester.s RX needs preamble + SFD, MSB first; a `.equ SWO` option would have changed its hunt, SHCFG and pin and gained nothing).
- Hunt = timer stopped + TCFG windowed sync on the fall only: the start bit's leading rise is ignored, its mid-bit fall starts the grid and wakes `@fall p0 : wrst`, then TCFG both edges (still inside the window); data = manchester.s loop with auto-push, LSB first, first half = bit value; timeout (1.25 bits) aborts to hunt, no events.
- Convention 1 = high then low, idle low; POL = 1 via BIND invert.
- Limits measured: BIT ≥ 12 (4.17 Mbit/s; `.deadline (3 * BIT) / 4`: first tock guard armed ≤ 9 clk), idle between frames ≥ 3/4 bit + 8 clk (17 clk at BIT 12, 46 at BIT 50); a code violation can give a junk byte until idle.
- Rejected: quiet-line detection before each hunt (+3 words, ≥ 1.5 bits idle needed).
- ISS only (VERIFY on RTL).

### D241

2026-11-28

- CRC-32 on the shared LFSR (PROTOCOL_MATRIX 3.3, program-only): crc32.s 19 words, 1 engine, right form POLY 0xEDB88320, preset 0xFFFFFFFF per message, each byte shifted out LSB first on padless p3 with TAPCFG lfen, reply = LFSR xor 0xFFFFFFFF (= zlib.crc32, FCS bytes in wire order); check mode = frame + FCS gives the residue 0x2144DF1C.
- The bit loop is guarded `@htx` (an unguarded loop has no static bound, so T6 had none; @htx is true unless the 4-byte reply FIFO is full, where holding is harmless). 20 clk/byte default map, 14 solo (ISS); the host link is the limit
- Rejected: table CRC in memory (256 words); auto-pull stream (cannot count bytes in the loop)
- Cost: 0 cells
- Affects: Ethernet FCS, any CRC-32 user (not together with can.s / usb_ls.s: shared LFSR)

### D242

2026-11-28

- MDIO station (PROTOCOL_MATRIX 3.4, program-only): mdio_ctrl.s 48 words, swd_host's tx/rx routines MSB first: header 2 bytes = the 14 frame bits + [14] no-preamble flag; write: TA 10 driven + 16 data bits; read: TA released, 16 bits sampled at the rise, evt 1 NOPHY before the data when the second TA bit is not 0.
- MDC 2.5 MHz as written (BIT 20), BIT 6 (8.3 MHz) tested with a PHY driving <= BIT - 4.5 clk after the rise; frame with preamble 1400 clk = 28 us at BIT 20.
- Default ORG 252 (lp_rx ends at 248).
- Models (sw/tests/models.py): MdioPhy (C22 + C45 MMD, read-increment, address match, preamble need) and MdioStation (continuous-time, samples before each rise)
- Rejected: frame encoding on chip (host builds the 14 bits in 2 bytes)
- Cost: 0 cells
- Affects: MDIO clause 22/45

### D243

2026-11-28

- MDIO PHY emulator (PROTOCOL_MATRIX 3.5, program-only): mdio_phy.s 45 words (C45 = 1: 66) + MEMMAP MDIO_BOX 422-454 (32 C22 registers + C45 read word).
- Header split: ST[0] OP PHYAD in an 8-bit loop, REGAD as five single `@rise : shin` with the dispatch between them (cmp H_RD / H_WR, C45: PRTAD mask, push type built from OP), the read path loads box[REGAD] while TA[1] passes, drives TA[0] and 16 bits from a micro-loop (4 clk + pad after each rise), releases after the rise that samples D0.
- Writes need TA 10, go to the box and are pushed (type, lo, hi) for the host's register semantics (host/eth.py PhyRegs: read-only, self-clearing reset, C45 address registers, read-increment; WRMEM back); other addresses / invalid ST or OP: silent, back to the preamble hunt (NPRE 24 of the 32 ones: room for the pushes).
- Measured (ISS, every slot phase): MDC period >= 20 clk with C45 = 1 (2.5 MHz), >= 16 C22 only; 12 fails.
- MEMMAP: MEM_DATA 455 -> 422; default ORGs ps2_dev 300 -> 295, ps2_host 370 -> 365, swo_man 428 -> 412 so all code ends below 422
- Rejected: register values per read from the host (no round trip fits between REGAD and the data); 16-register box (C22 16-31 are vendor registers but in use)
- Cost: 0 cells; 33 data words
- Affects: MDIO PHY / MMD emulation

### D244

2026-11-29

- RMII-10 / MII TX (PROTOCOL_MATRIX 3.6), measured in the ISS (sw/tests/test_eth.py): one engine cannot do it (an E instruction drives one data pin: TXD1 1 clk after TXD0; the default map's word reload stretches a dibit to 12 + 8 clk).
- Two engines can: MII-10 TX built as mii_tx.s (D245); RMII-10 data path also works with two timer-locked engines started by one external pin and slots 0,1,0,1 (every dibit 10 clk, skew 0; default map stretches at reloads) but is not built: the chip clock must be the PHY's REF_CLK with 4 ns setup / 2 ns hold at the PHY (TT clock from the RP2350, ~10 ns pad round trip of a 20 ns period: not provable before silicon), and it needs an external start pin.
- Both: frames from memory only (1518-byte frame = 763 words > 512; the host link cannot stream 1.25 MB/s: 3 Mbaud UART ~0.3 MB/s, PIO 12 Mbaud ~1.2 MB/s raw, D219)
- Rejected: single-engine RMII/MII (skew, reload), streamed frames (host rate)
- Cost: 0 cells
- Affects: Ethernet PHY-chip routes

### D245

2026-11-29

- MII 10 Mb/s TX (PROTOCOL_MATRIX 3.6, program-only): mii_tx.s 24 + 20 words + 2 x NW buffer, ENGA = TX_EN + TXD0/1, ENGB = TXD2/3, TX_CLK uio_in[7] to both;
  - frame (preamble + SFD + data + FCS) in the file's own .space tables written by WRMEM, the last word k nibbles by its own SHCFG; slots ENGA,ENGB,ENGA,ENGB (default map reload bound 25 clk > 20-clk TX_CLK; this map 13);
  - start: ENGB raises GR when loaded, ENGA waits GR as a level (@c0 = level of p1 bound to GR: a latched @rise was cleared while ENGA waited on @hrx, found on the RTL in ETH-R3), then two stale-clearing waits (@fall, @rise: a rise latched before @c0 put ENGA one nibble ahead at 14-15 clk, reviewer) and G at a TX_CLK fall;
  - both send from the next rise; .init clears G / GR (a reload without rst_n keeps the flags); host takes NW from the image.
- Outputs <= 8 clk after the rise (measured 3-5), period >= 16 clk by the bound = measured with the host gap (>= 18 without: a doubled stale edge sets OVR)
- Rejected: MII RX; a MEMMAP buffer region (would move MEM_DATA again); a jlo spin on GR (arming delay not bounded)
- Cost: 0 cells
- Affects: Ethernet MAC TX to a PHY chip

### D246

2026-11-29

- Ethernet family reviewer fixes: mdio_phy header/CAPABILITY now state the measured limits instead of claims: invalid ST 1x frames alias 1-3 bits late (ST 11 OP 10 PHYAD 11000 = C22 read of PHYAD 1, driven up to 3 bits into the next preamble; test),
  - C45 word 32 refill < 45.5 MDC periods + gap after the push (18.2 us at 2.5 MHz; test both sides), word 32 shared by all MMDs (read must follow a frame of the same DEVAD; test), latched status bits not emulated, 3.1 MHz C22 rate ISS only;
  - eth_design.md NPRE/TA/ORG text corrected; matrix 3.1/3.3 split into R and I parts.
- Default-ORG overlaps of unrelated programs left as they are (documented combos disjoint)
- Rejected: a C22 read push for latched bits (+3 words on the TA critical path)
- Cost: 0 cells
- Affects: MDIO

### D247

2026-11-30

- ACCEPTED by the user 2026-11-30 (no jspe_eth; build the feeder instead, D249): 10BASE-T TX/RX block `jspe_eth` (docs/spec/eth_rtl_design.md) not built for this tapeout.
- Measured: the existing head/tail micro-loop + auto-pull emits Manchester at 1 clk per half-bit (clk 20 MHz; 2 clk at 40 MHz timer-paced, clean in solo map) on ISS and RTL (ETH-P1 lockstep); the only missing piece is the byte supply (link <= 1 byte / 40 clk vs 1 / 16 needed; ld reload holds 8-18 clk).
- RX needs a dual-edge 4x sampler (posedge only loses frames at 0 jitter) with a gain-1/8 DPLL: +-12 ns worst case / +-13.5 uniform vs the 802.3 +-13.5 ns (check); sg13g2 has no negedge flop (clock inverter, flow risk).
- Frame storage (a) program memory via the arbiter's host path (24 clk worst gap measured with 4 eth programs, <= 3 clk with one engine stopped) chosen over (b) a second 512x16 macro (D128-D130 risk, link change, no engine access).
- Proxy area 1 988 cells / 33.1k synth -> ~42.0 % placed.
- TX + RX = 9.5 days after the 12-10 gate vs 7 working days to 12-20
- Rejected: TX + RX `jspe_eth` (does not fit, sampler risk); TX only (fits with no GDS retry margin, designed in); a fifth PAD owner; bind sources 26-31 for eth levels (isa.yaml bind_src change)
- Reason: schedule (BACKLOG gate table; the G1-G4 gate plan not in the repo) and the primary axis: a memory -> RX FIFO feeder (4.5k synth, ~5 days after the gate) would make 10BASE-T TX a program and is the only RTL candidate from this study, against the second LFSR
- Cost: 0 cells now (proposal: +33.9k synth / +49.4k placed)
- Affects: Ethernet 10BASE-T

### D248

2026-11-30

- `make equiv [REF=signoff-v1]` (user request; eth_rtl_design 8 row): sequential equivalence of src/ at REF (gold, info.yaml source list at REF) vs working src/ (gate) with the nets of formal/equiv_ties.txt tied (gate only, yosys `connect -set` after flatten, no RTL ifdef; empty today).
- Both sides flattened, SRAM macro everted to ports (read data a shared free input, all macro inputs compared).
- (1) yosys equiv_make (registers matched by name) + equiv_simple -seq 5 + equiv_induct + equiv_status -assert = unbounded from any equal state;
- (2) SBY miter (formal/equiv.sby, fv_equiv.v) bmc 40 with abc bmc3 from rst_n low 3 clk, all flops zero-init on both sides, x constants zeroed identically; bmc only reaches what 40 clk after reset can (no program load), so (1) is the real check.
- CI: test workflow job `equiv` (OSS CAD Suite).
- Rejected: SBY k-induction on the miter (gold/gate states independent, does not converge without matched-state invariants, which (1) provides); MEM=flop build (2 x 2048 memory flops, no gain)
- Affects: verif: all blocks

### D249

2026-11-30

- Memory → engine RX FIFO feeder `jspe_feed` (user request after D247; eth_rtl_design 10): host registers FEED/FADDR/FLEN (0x0C–0x0E, isa.yaml host.regs +3, reset 0), host-path-only memory reads (link first, jspe_arb unchanged), one shared FIFO write-data mux (link wins), writes only a non-full FIFO, done = FLEN 0 clears `en` + optional signal flag.
- Needed by: 10BASE-T TX at 20 MHz (eth_tx.s), memory-streamed WS2812/UART TX.
- Est. 282 cells / 4.5k µm² synth (> 2k: approved by the user's request).
- Rejected: jspe_eth (D247); engine-armed feeder (needs an ISA change); feeder priority over the link (WRMEM write loss); per-FIFO data muxes (32 mux cells for no gain: the link writes ≤ 1 byte per 40 clk).

### D250

2026-11-30

- `make equiv` with the feeder (D249): ties = link strobes `u_link.fd_we` (bmc 40 from reset PASS with that tie alone) + `u_feed.en` and the link read-back inputs fd_cfg/fd_ptr/fd_len (needed by equiv_induct, which cannot see the unmatched feeder state; justified by formal feed a_quiet: no write since reset → reset state).
- Host-leg address mux selects on `f_req` (not `l_hreq`) so the matched net u_arb.h_addr equals gold when the feeder is off.
- Result: induct PROVEN (11 371 $equiv), bmc 40 PASS.

## D251 to D300

### D251

2026-11-30

- eth_tx.s (feeder user, eth_rtl_design 10): default slot map (solo map measured: no gain, the 2-clk post-loop tail is the arming pipeline, not slots);
  - TP_IDL by `tset` with IDL 3 = static floor 250 ns, measured 400–450 ns (DP83848 T2.16: min 250, typ 300, no max); final-0 positive edge 50 ns late = 1 dribble bit, accepted (rejected: an extra pad instruction pair, cannot be 1 clk after a micro-loop);
  - frame buffer `.reserve` FBUF..MEM_DATA−1 = 404 words → largest frame 800 B incl. FCS at ORG 0; FCS from crc32.s (ISS and RTL ETH-F1).
- Datasheet check of eth_rtl_design "(802.3, check)" items: 2 PHY datasheet, rest unverified (802.3 not available).

### D252

2026-11-30

- Feeder reviewer fixes (no RTL change): the assembler emits REG FEED = 0 right after every image's RST record (a reload or RST could otherwise keep the feeder reading memory being rewritten and refill a just-flushed FIFO with stale bytes; rejected: RTL clear on engine reset, an RTL change after the area freeze);
  - host rules in HOSTIF 5/7/9 and ARCH 2.8: arm always with FADDR, SEL another stream before arming (H_RDY), refusal row in the error table; eth_tx.s re-arm/underflow rules and frame-start latency ≤ 2 TP; formal: top.sby reads jspe_feed, link a_fd, feed a_prog;
  - RTL test U11 (feeder state RTL == ISS every clock under traffic); ISS counts feeder undefined reads.
- Area +5.4k synth vs the 4.5k estimate (+0.9k: link read-back mux + top glue), reported to the user.

### D253

2026-11-30

- I-15 ALU proof (formal/fv_alu.v, alu.sby; no RTL change): reference written from ISA 3/8.4-8.6/8.8/8.9 with its own decode from the ISA 2 formats; checked in clocks with at most one of fire/ld_done/st_done and a done strobe only with its ld/st in IR (the others cannot occur by seq fire = arm ∧ ¬undef, armed ⇒ ¬mo_v, h_mo, h_fl), so no environment assumption. 11 asserts k=2, 36 covers, 18/18 mutants.
- Rejected: assuming strobe exclusivity (would be an obligation on seq).

### D254

2026-11-30

- I-15 memory proof (formal/fv_mem.v, mem.sby; no RTL change): one ghost word at a symbolic address checks the ARCH 2.3 contract (rdata in the clock after en & ~we = last write) on both builds by abc pdr (k-induction would need the whole array as an invariant).
- SRAM build: formal/fv_sram.v re-instantiates the PDK core model without the wrapper's specify block (yosys cannot read $setuphold delayed nets), so the wrapper tie-offs (BIST off, BM all ones, MEN/WEN/REN) are checked against the vendor model; 9/10 mutants, A_REN tied 1 equivalent (write-through is outside the contract). formal_summary.py now prints pdr proofs and fails on an errored task.

### D255

2026-11-30

- I-14 timer ghost proof (formal/fv_timer.v a_drift/a_ideal; no RTL change): ghost W = ideal time to the next tick in 1/256 clk (start 256·d·(V+1), −256 per running clock, +d·(256(P+1)+frac) per periodic tick with the P/frac of that clock) and the invariant 256·(clocks to tick) + d·FA = W, k=2 for d = 1/16/256 and every frac, P/FRAC/C writes at any time.
- W stays bounded, so ticks never drift from the ideal d(P+1+frac/256) grid (error < d clk).
- With every other timer assert disabled the ghost alone catches 14/18 mutants (the 4 left are tock/one-shot/C); +2 fraction mutants, 20/20.
- Rejected: unbounded elapsed/target counters (wrap; W is their bounded difference).

### D256

2026-11-30

- I-13 CI (.github/workflows/verify.yaml): job swtest = make swtest's selection called as plain pytest (make's | tail hides the exit status; ~9 min on 16 cores locally);
  - job formal = make formal for every formal/*.sby (14 blocks incl. feed, alu, mem; ~2.5 min locally, so none goes to manual dispatch), a planted false assert in fv_timer a_tick that must turn the step red, and make equiv vs signoff-v1 (moved from test.yaml, which now runs cocotb only);
  - make mutate for every block only on workflow_dispatch with mutants = true.
- Triggers: src, sw, host, formal, scenarios, docs/spec, scripts, Makefile.
- Not pushed, so the red-on-planted-assert check on a branch is not yet observed in CI.

### D257

2026-11-30

- I-11 doc lint (scripts/doc_lint.py, CI job docs/doc_lint): repo paths cited in README, docs/*.md, docs/spec (links, relative links, backticked paths) exist; run IDs exist on GitHub (--runs, gh);
  - counts in README §1/§8, VERIFICATION §2 and the ARCHITECTURE block table equal their sources (formal/RESULTS.md sections and mutant list, @cocotb.test in test/ and test/unit, pytest --collect-only); info.md step 2 and HOSTIF 6 keep the load order;
  - README §8 and VERIFICATION §2 carry 'as of `<commit>`'.
- A pattern that stops matching is a finding. 22_decisions.md is skipped (dated log).
- Fixed: 55->66 RTL system tests (README and VERIFICATION 45/45 'make test' resolved; 45/45 stays the GL count of the sign-off netlist), 149->183 properties, 211->244 covers, 213->274 mutants (270 caught, 4 equivalent), swtest 1 337 + 85 slow (slow ones not run today: 'pass' only claimed for 1 337), timer/link rows; README 'Not claimed' line.
- Not done: running the doc shell blocks.

### D258

2026-11-30

- I-34 SDK UART path in CI (sw/tests/test_uart_link.py, fake_rp2.py UART/PWM/Pin/ttboard; no host/ change): a PL011-like fake UART (8N1, CTS = H_RDY checked before each byte, sys = 2 x clk) runs host/jspe.py's UART Link: sync, set_rate 16/8/4, load with read-back, 1 Mbaud loopback with CTS back-pressure;
  - rejects a bad header, an unknown record, a CLK record of 50 MHz with a 48 MHz host, and a WRMEM byte flipped on the wire (read-back).
  - host/scenario_board.py runs all 7 scenarios with coldstart.py on a fake DemoBoard; the operator-attached devices are the ISS backend's partner models (square = the board's PWM; usb_host omitted: needs the RP2350 SETUP stand-in); every non-skip expect PASSes, verdict INCOMPLETE as designed; uart_echo without its partner FAILs; usb_enum is slow (4 min).
- Findings, open (no fix without a decision):
- (1) UartPort.cmd_noflow switches CTS off with held data still queued ahead of the command, so those bytes overrun the blocked stream (OVR; HOSTIF 1 says only 'switch flow control off for that command'); whether MicroPython UART.init() keeps or drops the queue needs a bench check; test xfail(strict).
- Proposed: drop held bytes first (deinit/re-init after the line is idle, as PioPort does) and say so in HOSTIF 1.
- (2) Link.load() returns with up to txbuf bytes (incl. RUN) still queued (~5 000 clk at B = 16), so scenario_board's t0 and its PWM/send step times start early by that much; proposed: flush the port at the end of load().
- Counts: 1 337 passed in one run today + the 14 new (13 passed, 1 xfail) in another; a combined run exceeded the 10-min foreground limit.

### D259

2026-11-30

- D258 decisions (user):
- (1) UartPort.cmd_noflow first lets the queued data drain under CTS (txdone), then sends the command with flow off; no data dropped; a stream that never drains raises OSError after drain_ms (200) instead of hanging; HOSTIF 1 wording kept.
- Tests: queued data (uart_tx 1 Mbaud slower than the link) then a no-flow SYNC: all 60 bytes looped back, no OVR, reply; blocked stopped engine: raises, queue intact, no OVR.
- PioPort.cmd_noflow unchanged (still restarts the TX SM, dropping held data).
- (2) Link.load() waits for port.txdone() at the end, so it returns with RUN on the wire; test: engines run and nothing queued when load() returns; the scenario_board harness asserts it instead of flushing itself. xfail removed.

### D260

2026-11-30

- D259 on the PIO port (user): PioPort.cmd_noflow no longer restarts the TX SM (which dropped held data); it waits until the TX FIFO is empty and no pulled byte waits for H_RDY (SMx_INSTR at PIO base + 0x0D8 + 0x18 x sm = the tx program's wait 0x2020, read twice 1 µs apart), then one byte time, then the forced command; OSError after drain_ms (200) if it never drains.
- Register offset from the RP2350 datasheet, bench check pending (as gpio_base). fake_rp2 machine.mem32 serves SMx_INSTR from the emulated SM.
- Tests: queued data then no-flow SYNC (60 bytes looped back, no OVR, reply), blocked stopped engine raises with FIFO + held byte intact; test_b4_blocked_stream_noflow_command (asserted the old drop) replaced.

### D261

2026-11-30

- Family 4.1: usb_ls.s -D CRC5=1 (512 words, default build byte-identical): token CRC-5 on the shared LFSR, POLY_LO 0x14 written while PID bits 2..7 arrive (branch on PID bit 1), preset 0xFFFF as for data so a good token leaves 12, POLY back to 0xA001 at the EOP and in hunt; exact PID check, b1 in R0, key 0x100 | b1 in R2 once both bytes are in; KEY words become address words. 198 words.
- ISS: turnaround 2.7-3.4 bits (IN guard up to 4 clk late: harmless, <= 4.6 bits at a 26-clk SE0), SE0 confirm unchanged (21-22 clk), slow edges and enumeration pass, bound >= measured.
- Alternative rejected: an idle helper that computes CRC-16 keys from the address (no free memory slot for a third engine, and the received CRC-5 would still not be computed).

### D262

2026-11-30

- Family 4.2: usb_ls.s -D RSTDET=1 (default build byte-identical): hunt tests the SE0 cell and E_RX counts bit ticks in a loop that leaves on @c1 = D- | tick (a plain @tick loop lost the SYNC that follows an EOP by one bit: 7 host timeouts in the enumeration);
  - RSTT 5 (SE0 >= 4.8 us) default, 15000 = 10 ms; at the threshold the chip writes the address-0 keys and BUFKEY 0 and sends evt 4. 172 words, 221 with CRC5. eop delay loads target T in the new variants (a returned glitch must not clobber R0).
- Alternative rejected: a monitor engine (the two USB engines take all four memory slots).

### D263

2026-11-30

- Family 4.3: usb_ls.s -D PWR=1 (needs RSTDET; default byte-identical; 222 words, 271 with CRC5; 221 / 270 after D266): E_RX hunt waits @c1 = D+ | tick and counts ticks in S (0x10000 - n, never 0xD2, so the ACK test that reads S stays safe after a keep-alive);
  - evt 5 / 6; remote wake-up is a host byte to E1 accepted >= 2 ms after evt 5, the chip writes bit count 0 and BUFKEY 0 and sets G_DAT, E_TX sees count 0 and drives K 10 ms (2 words on the DATA path: turnaround +0.15 bit).
- Resume has no debounce beyond the input filter.
- Alternative rejected: wake-up on a host byte to E_TX (both condition cells of E_TX are in use; a host-byte abort would kill a transmission).

### D264

2026-11-30

- Family 4.4: usb_sniff.s (74 words, one engine, no .pad): usb_ls's receiver with every byte pushed, one verdict event per packet (CRC-5 / CRC-16 chosen after PID bits 0-1; a handshake is good iff the LFSR still holds the preset), SE0 measured by the same D- | tick loop to tell keep-alive (evt 3) from reset (evt 4), LOST (evt 63) retried until delivered; SLOTS = 0 for the sweep and for images that bring their own map. 50 MHz usable for receive only (CLK_HZ option).
- Alternative rejected: two engines (stream + timestamps): one is enough at 16 clk per link bit.

### D265

2026-11-30

- Family 4.5: usb_hc.s fits: 150 words (E0 TX 94, E1 RX 56) + USB_BUF (10 words, shared with usb_ls.s: same pads and engines, never in one image), 2 engines, slots 0,1,0,1; E_TX = usb_ls's bit loop behind call / ret, E_RX = the sniffer's receiver with a reply window (@c1 = D+ | tick) and auto-ACK by a flag.
- Token CRC-5 comes from the RP2350 through the preset: the chip sends the "CRC16" of the 16-bit SYNC | PID with a preset that makes it equal the two token bytes (0 chip words).
- Command 1 / 2 names one or two packets (flag G_TWO) so the buffer needs no terminator.
- Scope: one directly attached device, no hub / PRE / SOF, attach detect and remote wake-up on the RP2350 pins.
- Alternatives rejected: packet bytes streamed over the host link (underrun risk with ESC bytes at 16 clk per link bit); a new data region (would move MEM_DATA for a program that cannot share the chip with usb_ls).

### D266

2026-11-30

- Family 4 RTL lockstep is one module, test/test_usb_family.py (usb_ls all options, usb_ls RSTDET alone, usb_sniff, usb_hc); ISS bound sweep (test_sweep) covers usb_sniff, usb_hc and the all-options device (SLOTS = 0 option added to those programs; default images byte-identical).
- The PWR drain loop became one pull per tick because a guard-free loop has no static bound.

### D267

2026-11-30

- Family 4 reviewer findings fixed in programs: CRC5 token path keeps sampling after the second byte (one dribble bit passes, more invalidates the token: overlong tokens and a lost EOP no longer answer on a later EOP), a token arriving where DATA was expected reports the expected PID with EV_CRC before it is served (+8 words: CRC5 206, +RSTDET 229, all 278); usb_hc ends a reply without EOP by a stuff-error check and a JTMO = 200 idle-tick limit (158 words).
- Documented, not changed: handshake / token length is the host's check (sniffer, host); RSTDET host rule (rewrite address-0 keys on evt 4); an SE0 starting before the J of a token to us is not counted; a keep-alive ends suspend without evt 6; usb_hc command range, keep-alive suppression under traffic, root-port reset by repetition.
- RTL cases USB-F5 (RSTDET + PWR) and F6 (CRC5 alone) added; cocotb modules must not import a pytest module (harness puts sw/tests first on sys.path and shadows test/ modules: 70 of 70 failed to load), so the traffic helpers live in models.py.

### D268

2026-11-30

- Family 5 (CAN completion, program/host only): new can2b.s for the 512-word build (187 words node, 277 with SJW + TRIPLE, 91..219 listen-only / FD), options SJW, TRIPLE, LISTEN, FD, SLOTS; 29-bit, EOF checks and overload always on; can.s and its FAULTS / 128-word uses byte-identical.
- Reference: models.Can2Node + FD frame builder, written from ISO 11898-1 rules, not checked against the text.
- Two-engine node runs the slot map 0,1,0,1 (1 Mbit/s tested; SLOTS = 0: default map, 746 kbit/s, next to UART TX + RX).
- Alternative rejected: -D options in can.s (128 / 128 words; two receivers' timing in one file).

### D269

2026-11-30

- 29-bit: header 6 bytes with byte 2 bit 5 = IDE as in the 3-byte form; TX marks it by NB | 0x80 and moves the arbitration call from 14 to 34 bits (SRR, IDE become "lost").
- EOF / overload: E_RX valid after EOF bit 6, E_TX sent after EOF bit 7; own frames: E_TX reports and flags, its relay off from the first error (one flag, one event); a frame error only E_RX sees ends the frame with TX event 3.
- Alternative rejected: E_TX leaving delimiter checks to E_RX (no TX event for the host).

### D270

2026-11-30

- SJW resync in software: hard sync off from SOF to EOF bit 6; after a recessive sample the wait is @c1 = bus low or tock, falling through into the @tock sample (consumes the latched tock); an edge restarts the periodic timer on the moved grid (tsync with the new count).
- Measured vs the ISO node at BIT 100, SJW 12: late edges <= 1 clk, early <= 5 (byte boundary).
- Rejected: moving C / P and restoring them every bit (five more instructions per bit push the next edge wait toward the bit boundary, where edges are measured short); auto-sync window mode (unlimited jump).

### D271

2026-11-30

- Triple sampling: three jlo / jhi reads 5..7 clk apart, the vote written to flag G3 which is the shifter's input pin, so stuffing and CRC see it; first read at 60 %.
- Pulses <= 5 clk voted out (with SJW).
- Rejected: hardware FILT (2-clk spacing only); a sampler engine (third engine, a second grid to keep in step).

### D272

2026-11-30

- CAN FD: receive only, no bit-rate switching (LISTEN = 1 FD = 1, 170 words): header, 0..64 bytes, dynamic and fixed stuff bits on chip; stuff count and CRC-17 / CRC-21 checked by the RP2350 (host/canfd.py).
- Not built: ACK, error flags, FD transmit.
- Reason (measured): one LFSR holds one CRC and CRC-15 / 17 / 21 are told apart only 15..41 bits after SOF; a software CRC-21 step takes 18..46 clk per bit and 20 words on one engine in the default map, so an acknowledging FD node needs two CRC engines beside E_TX and E_RX (all four).

### D273

2026-11-30

- CAN review fixes in can2b.s (+17..+28 words): hard sync off from the CRC field to EOF bit 6 and inside flags for every build (a second receiver's early ACK re-timed E_RX and put our ACK over the delimiter);
  - E_TX reads the CRC CCRC clk before the end of the last data bit (loop delay 4 -> 18 clk at BIT 100); a byte not there when due aborts the frame, the pull / count pair runs with the relay off (stream desync); own dominant bit read recessive is a bit error;
  - listen-only and BRS recovery counts 10 recessive bits restarted by every edge, then intermission bit 3; host/canfd.py rejects a recessive reserved bit.
- The same four first points are open in can.s (frozen, 128 / 128 words): documented there and in CAPABILITY row 9, not fixed; fixing them needs a user decision.

### D274

2026-11-30

- GL suite budget ≤ ~2 h at the CI rate (~18 000 sim-ns/s): U11's feeder compare resolves u_feed once (the per-clock failed VPI lookup at GL cost 1786 s -> 77 s); CU1 uses n = 56 at RTL and GL (n = 16 at GL ended UART TX 15.4k clk before the CAN RX, failing at signoff-v1 too; RTL n = 48 had 422 clk margin, n = 56 has 4422).
- Skipped at GL, run at RTL (program coverage on the same RTL): CAN-F1..F6, F8..F10, USB-F1, F2, F4..F6, U2-U5, M3; kept at GL: CAN-F7 (1 Mbit/s), USB-F3.
- Estimate 66 + 2 tests ≈ 6 800 s; all 16 at GL would be ≈ 10 100 s.
- Rejected: shrinking every family test at GL (diverges from the RTL stimulus).

### D275

2026-12-01

- CI fixes, no RTL change: fv_feed.v gets a paired cover for the 17 asserts that had none (formal_summary exits 1 on NO COVER; c_refused renamed c_bad); a partial `T=` run without the cover task no longer counts NO COVER, and the planted-false-assert step requires `a_tick FAIL` (it exited non-zero even unplanted); doc_lint fails on a private raw-input path in any tracked md/yaml/json/txt
- Rejected: relaxing the NO COVER rule for full runs: vacuity would go unseen

### D276

2026-12-01

- VERIFICATION 3 table rebuilt from formal/RESULTS.md (14 blocks + Total) and checked by doc_lint; doc_lint's cover count now includes indexed covers (c_x[i]), 260 -> 272; local input locations live in the gitignored CLAUDE.local.md
- Rejected: headline-only check: the table went stale unnoticed

### D277

2026-12-01

- Flow sweep on 96f02de (docs/spec/flow_sweep.md): keep the main config (50 MHz).
- Slow setup / fast hold: main +0.598 / +0.096 ns (all green, GL 66 pass); A 18 ns −1.402, B 16.67 ns −2.732, C B + SRAM x 544.64 −3.477 (also route DRC 41, KLayout 64), D B + DELAY 1 −13.314.
- A/B area and wirelength equal main: CLOCK_PERIOD alone changed no layout, likely because setup repair sees only the typ corner. flow-a..d pushed, not merged.
- Rejected: any variant as the new config (none meets 0.3 ns slow setup at its target); trying `RSZ_CORNERS` with the slow corner (outside the four requested variants, untested)
- Cost: none (no RTL change)
- Affects: all

### D278

2026-12-01

- Slow setup +2.68 (signoff-v1, run 45553919240) -> +0.598 ns (main, run 46595517421) root cause, no src/ change.
- Single report files read by HTTP range request; local OpenSTA on main's netlist + SPEF reproduces 0.598.
- Top 10 slow paths on both builds are one RTL path class: pin level -> `lvl` (pins filter mux) -> jspe_epins bind mux -> jspe_seq jump-on-pin / redirect `addr` -> jspe_arb AND-OR -> SRAM A_ADDR.
- Main: 8 end at A_ADDR, 2 at g_eng[3].u_tx flops, all start at lvl_raw[3].
- Signoff-v1: 9 end at A_ADDR / A_WEN from u_pins.h1[9], 1 g_eng[1] bnd -> flop.
- None is new.
- Depth fell (41-44 vs 44-46 cells) but data delay rose 17.2 -> 19.3 ns: worst routed length 2 404 -> 3 165 µm.
- Pins sit at x ≈ 340, g_eng[3] moved to x ≈ 1 185 (was 1 092), the SRAM is at the origin, so two nets of ~490 / ~440 µm hang on an a221oi_1 / a21oi_1 (2.58 + 1.41 ns, 3.15 ns slew, slow-corner max-slew violators); 2.15 ns of hold buffers sit on the same path.
- Feeder and host-leg mux are not involved: they are on none of the 1 000 reported paths; worst path from a u_feed flop has 12.4 ns slack (14.2 to the SRAM), from u_link 5.25.
- The feeder's +268 cells changed slack only through a different placement.
- Corrects D277 finding 1: ResizerTimingPostCTS loads all three corners, finds no setup violation on placement parasitics, then adds 2 433 hold buffers; ResizerTimingPostGRT never runs (RUN_POST_GRT_RESIZER_TIMING unset).
- Proposed fix (flow only, src/config.json, not applied): `"RUN_POST_GRT_RESIZER_TIMING": 1`.
- Estimate: OpenROAD repair_design + repair_timing -setup on main's placed DEF, slow corner, wire RC calibrated to the SPEF slack (0.596): +2.87 ns, 37 + 7 buffers / resizes, ≈ +0.8k µm² placed; fast hold not re-checked (fast hold slack is 0.096).
- ISS, formal, make equiv ties, engine-visible timing: unchanged (no RTL change)
- Rejected: register the feeder request or the host-mux select (0 gain, on no critical path);
  - registered `lvl` computed one stage early from s1 / h1 / h2 / fout / next filt (cycle-identical, ISS unchanged, but 16 flops ≈ +0.8k µm², a link filt-next port, a pins assert and an equiv tie, RTL after the freeze; OpenSTA with the pin-filter flops cut gives 1.997 ns, so +1.4 ns: next limit is the engine-internal g_eng[0] sig[5] -> sig[0] path with a nand4_1 on a 3.0 ns slew net);
  - SRAM move (flow-c, worse); yosys pre-layout STA (cannot see the wires that cause the loss)
- Reason: placement noise exposed long wires that no step repairs at the slow corner after routing; one post-GRT setup repair covers every such net without RTL
- Cost: 0 RTL cells; ≈ +0.8k µm² buffers (estimate)
- Affects: all

### D279

2026-12-01

- D278 fix rejected: flow-e (1ffedb6, `RUN_POST_GRT_RESIZER_TIMING` 1), gds run 46637839189 failed setup.
- Slow / typ / fast setup -0.133 / 7.234 / 11.598 ns, fast hold +0.069 (below 0.08), 1 violating endpoint, max slew 26, max cap 3; route DRC 0, KLayout 0, LVS 0, antenna 0; precheck and gl_test skipped.
- ResizerTimingPostGRT logs "No setup violations found": its global-route parasitics are optimistic, so it changed nothing on the path, and detailed routing then made it worse.
- Same path as main, same placement: lvl_raw[3] -> SRAM A_ADDR[6]; a221oi_1 _27441_ now drives 0.185 pF (2.92 ns), a second a221oi_1 drives 0.133 pF (2.13 ns).
- The D278 +2.87 ns estimate assumed slack visible to the resizer, and the resizer did not see it. main keeps its config (+0.598 / +0.096). flow-e pushed, not merged
- Rejected: merging flow-e (fails setup and hold limits)
- Cost: none (no RTL change)
- Affects: all

### D280

2026-12-01

- Last setup-margin flow attempt rejected: flow-f (6f0fc49) = flow-e + `GRT_RESIZER_SETUP_SLACK_MARGIN` 2.0 + `PL_RESIZER_SETUP_SLACK_MARGIN` 1.0 (hold margins as main), gds run 46671486685 failed setup.
- Slow / typ / fast setup -0.1328 / 7.2342 / 11.5976 ns, fast hold +0.0692, slow hold +0.5707, 1 violating endpoint, max slew 26, max cap 3; route DRC 0, KLayout DRC 0, LVS 0, antenna 0; precheck and gl_test skipped.
- Every metric matches flow-e to the last digit: ResizerTimingPostCTS (margin 1.0) and ResizerTimingPostGRT (margin 2.0) both log "No setup violations found", so on placement and global-route parasitics the worst slow path already has > 2 ns, and the -0.133 appears only with detailed-route SPEF.
- Acceptance (slow setup >= +1.5, fast hold >= +0.08) not met.
- Variance: main (+0.598 / +0.096) vs flow-e/flow-f (-0.133 / +0.069) is 0.73 ns on the same path, lvl_raw[3] -> SRAM A_ADDR.
- Through CTS the two runs are identical (same 2 433 hold buffers), so this is not random run-to-run placement noise.
- Two runs with the same effective config give identical results, so the flow is deterministic.
- The swing comes from the post-GRT step's extra re-route: +33 cells, +218 µm², routed wire +16.8k µm (1 768 253 -> 1 785 046).
- Slow-setup slack therefore moves by ~0.7 ns for any change to src/ or config, and main's +0.598 is one sample, not a margin.
- The freeze (tapeout) gds run must be re-checked against the slow-setup / fast-hold limits before submission; it is not covered by this run. verify run 46671486682: formal failed in "Install OSS CAD Suite" (CI setup, same as main 46629079939), swtest pass. main keeps its config; flow-f pushed, not merged
- Rejected: merging flow-f (fails setup and hold, identical to flow-e); larger margins (the resizer sees no violation at any margin up to 2 ns, so more margin cannot help); further flow knobs (D277 sweep a-d and e/f all fail slow setup)
- Cost: none (no RTL change)
- Affects: all

### D281

2026-12-01

- CI formal job failed at "Install OSS CAD Suite" (runs 46598171527, 46629079939, 46671486682): `YosysHQ/setup-oss-cad-suite@v3` looks up the release over the unauthenticated GitHub API and the shared runner IP was rate-limited. verify.yaml now fetches pinned release 2026-11-30 (the one the preceding green runs used) by asset URL with curl retries, checks its SHA-256 and caches the tarball.
- Rejected: passing `github-token` to the action (keeps an unpinned "latest" tool set and has no cache).

### D282

2026-12-02

- Full GL suite locally: `GL_ALL=1` (test_uart.py `GL_SKIP`) turns off the D274 GL skips (16 tests) without changing the GL subsets; CI keeps D274.
- `GL_ALL=1 make gl-all J=16` on gds 46595517421 (main 96f02de, src/ unchanged since): PASS 82, FAIL 0, SKIP 0, wall 3 314 s (VERIFICATION 8).
- Test-only change, no src/.

### D283

2026-12-02

- RND2 random regression (docs/spec/rnd_design.md): one seeded generator per program, all 36 (sw/tests/test_rnd.py: payload, rate, slot phase, line errors drawn per seed, checked by the directed tests' models), and test/test_rnd.py on the RTL (UART incl. TX INV/MSB and RX MSB, SPI ctrl + tgt, I2C ctrl + tgt; `rst_n` before each program swap, HOSTIF 6).
- ISS 200 seeds: first run 7168/7200;
  - 32 failures root-caused: test side 29 (usb_ls RP2350 GPIO poll < 34 clk sees a 64-clk EOP SE0 as bus reset; swd_dp last posted AP write not yet served; uart_mon empty offset list for all-break lines; earlier tuning runs: header rules on gaps, rates, latency, MDIO refill, USB model without clock recovery),
  - program headers 3 (nec: a frame broken right after bit 15 sends 2 bytes, bit 15 = 1; manchester CVCHK 1: the rest of a frame after a code violation can relock as a junk frame), plus swo_man (cut after bit 6: byte delivered, bit 7 = idle line), uart_rx (break with odd parity also gives event 2) found while tuning.
- Header text only, images bit-identical; no program logic or src/ change.
- Rerun of the 5 programs: 1000/1000; total 7200/7200.
- RTL 20 seeds x 3 tests: 60/60 (3 I2C seeds first failed in the test: a target script with only other addresses has no chip drive to time, now `active=False`). sw/tests/test_eth_tx.py run_frame budget 2 TP (eth_tx header: start <= 2 TP after arming, measured 2 475 clk).
- `make rnd`, `make rnd-rtl`.

### D284

2026-12-02

- Functional coverage report docs/COVERAGE.md (numbers only, checked by doc_lint):
- (1) per block formal covers (formal/RESULTS.md, 272) and simulation cover points from `make cov` = Verilator 5.055 `--coverage` under the venv cocotb, every system test (85) and block test (58) in its own run, points counted once over the engine instances: line 158/160, branch 480/480, expression 1061/1071, toggle 9387/9732 (unhit: SLOTMAP write refused while busy, bad SLOTMAP value, notices 7 and 11, feeder to E1-E3, unreachable FIFO / link decode terms, upper pad toggles);
- (2) PROTOCOL_MATRIX DONE rows -> tests in docs/spec/protocol_tests.yaml (83 rows: 83 with an ISS test, RTL 56 every item, 21 some, 6 none);
- (3) RND2 totals.
- Found on the way, test-only fixes: block tests jspe_lfsr (8 failing since 601dac2: hand-built ISS state lacked Chip.lint) and jspe_link (4 failing since D249: fd_* inputs undriven, X in Icarus, 0 in Verilator); CI runs no block tests, so neither was seen.
- Rejected: cocotb-coverage bins in every test (no per-block meaning, large edit); Icarus has no coverage.

### D285

2026-12-02

- Cleanup, no behaviour change (src/ untouched): block tests run in the CI test workflow (`make unit-all`, own job; trigger paths add sw/, Makefile, scripts/test_summary.py) because lfsr / link had broken unnoticed (D284).
- `make test`, `swtest`, `swtest-all`, `formal` require this repo's .venv active (VIRTUAL_ENV); the CI formal job creates one.
- Rejected: block tests in verify.yaml (does not trigger on test/**); accepting any virtual environment
- Cost: none
- Affects: all

### D286

2026-12-02

- UART options in the existing programs: `CTS=1` (uart_tx), `RTS=1` (uart_rx), `PARITY` 3 mark / 4 space (both), as `.if` blocks; the default builds assemble to the same words (23 variants compared).
- Needed by flow control and mark/space (matrix 6.1, 6.4)
- Rejected: command bytes in the raw TX stream; RTS toggled per character (the partner pauses every character)
- Cost: none (program)
- Affects: uart

### D287

2026-12-02

- Framed transmit in one new program uart_frm.s (break, MAB, RS-485 driver enable, gap, CRC-16 on the shared LFSR, host sends break length + count): RS-485, LIN controller, DMX512 and Modbus RTU transmit.
- The CRC high byte is obtained by sending the low byte through the LFSR
- Rejected: options in uart_tx.s (changes its raw byte stream); CRC computed per byte on the host (Modbus stays possible without it)
- Cost: none (program)
- Affects: uart

### D288

2026-12-02

- Receivers as separate small programs: uart_gap.s (idle timeout; Modbus t1.5 / t3.5 / CRC, one-shot timers + watcher), uart_brk.s (break by length: DMX512, LIN listener), uart_md.s (9-bit address match), uart_maj.s (3 samples by moving the compare value, vote through signal flag G6; ≤ 555 kbaud)
- Rejected: one receiver with all options (rate and words); three shifter samples (PAR would count all three)
- Cost: none (program)
- Affects: uart

### D289

2026-12-02

- Half duplex single wire = uart_hd.s: every sent character is read back and compared (collision: event 5, rest of the frame dropped); SDI-12 is a build preset (1200 7E1, inverted, push-pull and released)
- Rejected: TX and RX programs switching the pad between engines
- Cost: none (program)
- Affects: uart

### D290

2026-12-02

- IrDA SIR = irda_tx.s (tick starts, tock ends the 3/16 pulse) + irda_rx.s (call watcher on the pulse edge clears flag G7, one `shin` of the flag per bit window)
- Rejected: pulse shaping on the RP2350 PIO (the chip would not speak SIR)
- Cost: none (program)
- Affects: uart

### D291

2026-12-02

- LIN: controller = uart_frm.s + host/uart_layers.py (PID, checksum); responder lin_resp.s answers from 4 records in memory (PID, count, data + checksum written by WRMEM), other frames go to the host; no autobaud; record search unrolled so the assembler bounds the step, ≤ 277 kbaud
- Rejected: responder on the host (response space against MicroPython latency); checksum added on chip
- Cost: none (program)
- Affects: uart

### D292

2026-12-02

- ISO 7816 T=0 = iso7816.s: error signal and repetition bounded by `NRETRY` in both directions, convention chosen by build (`INVC`): a card of the other convention only produces parity errors, the host then loads the other build and resets the card; card clock, reset and PPS on the RP2350
- Rejected: automatic convention switch on chip (words; a card reset is needed anyway if it stops repeating)
- Cost: none (program)
- Affects: uart

### D293

2026-12-02

- MIDI needs no new program: uart_tx / uart_rx at `BAUD=31250`, running status and system exclusive in host/uart_layers.py
- Rejected: on-chip running status
- Cost: none
- Affects: uart

### D294

2026-12-02, corrected 2026-12-03

- Finding, fixed by D297 (was: assembler and isa.md unchanged, user decision pending): the first-step rule of the static arming bound (isa.md:316-321, "a successor that is an unconditional `jmp` has its target there only after >= G + 1 + K clk", x = 1 from wait G) is 1 clk short when a guard fires exactly G clk after it is armed (G = largest slot gap) and a `jmp` follows: the jmp's word arrives in the fire clock, goes to IR and not to the prefetch buffer, and is not folded.
- Minimal repro `a: @rise p0 : nop` / `jmp b` / `b: @fall p0 : nop` / `jmp a`, BIND01 = 7, random ui_in[7]: maps 0x24 and 0x90 (G 3) wait 3 measures 5, bound 4; solo map 0x00 (G 1) wait 1 measures 3, bound 2; none seen on 0xE4 / 0x44. uart_rx.s `PARITY=1` with `.assume` / `.deadline` removed, BIT 6..21: over on 0x24 and 0x00, not on 0xE4 / 0x44 (out of contract).
- Published in-contract bounds with `.assume armed` >= 4 (> any G) are unaffected, as are bounds without `.assume` (both accesses counted); every Family 6 `.assume` at its stated maximum rate is >= 4. uart_maj.s with parity is swept on maps E4 / 00 / 44 only (`test_maj_parity_sweep`)
- Rejected: changing jspe_asm.py or isa.md inside the UART family (shared tool and spec: a separate decision)
- Cost: none
- Affects: uart

### D295

2026-12-03

- uart_frm.s `GAP` is 16 bit (one word more above 255) and the Modbus preset above 19 200 baud is `GAP = BAUD * 7 / 4000 + 1` (`modbus_gap`, 1.75 ms); uart_gap.s times the gap after a framing error only once the line is high, and `STOP2=1` adds one bit to t1.5 / t3.5
- Rejected: the fixed Modbus silence is 202 bit times at 115 200; a stuck line is one error, not a train of characters; rejected: the host waiting between frames
- Cost: none
- Affects: uart

### D296

2026-12-03

- Review fixes in the receivers: irda_rx.s uses abort watchers (a bounce restarts the handler, no link register), a second one for the stop window with no blind time, and pushes the byte after it;
  - uart_brk.s tests the line level after a blocked break event and sets OVR when the reply FIFO was full; lin_resp.s finds a break in every header state, threshold 10.5 bit, and releases a response when the bus is dominant at a stop bit it sends (evt 5);
  - an empty smart-card block is refused by the host
- Rejected: `.filter` on RXD (still hangs at 3-4 clk), comparing every response bit (the stop-bit check covers any 13-bit break)
- Cost: none
- Affects: uart

### D297

2026-12-04

- Static arming bound, first step (fixes D294): a `jmp` successor of G is folded only if its word arrived before G fired; at a wait of exactly G it arrives in the firing clock and executes, so its first access costs max(G, K₁) + 1, K₁ = chained step from a slot that ends a gap of G (`slot_lead`; 1 clk more than G + 1 on 0x00, 0x24, 0x90 and every map with K₁ > G).
- Proof: all 256 SLOTMAPs x 8 path shapes x every wait 0-13 and slot phase in the ISS, 0 steps over, the case attained wherever it exceeds G + 1 (`test_first_step_every_slot_map`); RTL lockstep on 0x00 / 0x24 / 0x90 (`test_first_step_slot_maps`).
- Every program variant on maps E4 / 00 / 44 / 24 / 90: no deadline newly fails, no published rate changes (uart_md `.deadline 6` bound +1 at BIT 43-45, still met)
- Rejected: K for K₁ (sound, 1 clk loose on three-slot maps); treating the jmp as never folded at wait G (G + 2, loose when K₁ < G + 1); loosening the check
- Cost: none (assembler, isa.md 10)
- Affects: all

### D298

2026-12-04

- I2C 10-bit (`TEN=1`) and general call (`GC=1`) are `.if` options of i2c_tgt.s (default builds keep their words); controller side of 10-bit, general call and START byte is host-only (host/i2c_layers.py on i2c_ctrl.s unchanged). 10-bit "selected" = signal flag G3 read through p2 (all registers are taken); both address bytes reach the host only after both match
- Rejected: a second target program; the selection kept in a register or memory; pushing the first byte at its ACK (another target's address would look like ours)
- Cost: none (program)
- Affects: i2c

### D299

2026-12-04

- I2C bus clear on chip = i2c_ctrl.s `RECOV=1` (step flag 0x10): SCL pulses while SDA reads low (at most 9), STOP attempt when it reads high, pulsing again if the STOP does not appear; evt 4 / 5
- Rejected: a separate recovery program (needs a reload while the bus is stuck); 9 blind pulses then one STOP (a target that pulls SDA again at the STOP stays stuck)
- Cost: none (program)
- Affects: i2c

### D300

2026-12-04

- Multi-controller I2C = i2c_mc.s + bus watcher i2c_busw.s on a second engine (flags G4 busy, G5 stuck; clock-low timeout 30 ms for SMBus tTIMEOUT): both condition cells of the controller are needed for clock synchronisation (call watcher on SCL low) and its deadline.
- Arbitration by `jmis` after the SCL-high sample, in data bits of writes and the ninth bit of reads (host flag READ); evt 4, further steps dropped up to a NEW step; evt 1 after a STOP, because a loss can still occur there
- Rejected: one engine tracking START / STOP in idle (reconfigures both cells around every transaction, no stuck-bus timer while it owns the bus); retry on chip (needs the transaction in memory)
- Cost: 1 engine, 25 + 83 words
- Affects: i2c

## D301 to D350

### D301

2026-12-04

- SMBus PEC: controller i2c_pec.s (8-bit words, ACK by `smp`, so only data bits step the LFSR; PEC sent from LFSR_HI, checked by residue 0), target i2c_tgt.s `PEC=1` (first bit of each received byte shifted at the SCL fall: the rise before a repeated START or STOP would otherwise enter the CRC; report at STOP, the PEC byte is not NACKed)
- Rejected: PEC in software on the RP2350 only; target NACKing a bad PEC (needs the message length per command)
- Cost: none (program)
- Affects: i2c

### D302

2026-12-04

- EEPROM personality = i2c_eeprom.s: array and page buffer in chip memory below MEM_DATA (one byte per word), commit after STOP only, write cycle = a prescaled timer wait with the watchers off (address not acknowledged), SCL stretched while a written byte is stored; read bytes fetched during the preceding acknowledge clock so bit 7 meets tVD;DAT
- Rejected: host-served bytes (no ACK polling or current-address read without the host); two bytes per word (a page commit needs read-modify-write)
- Cost: none (program)
- Affects: i2c

### D303

2026-12-04

- Register-map sensor = i2c_regs.s: registers in chip memory below MEM_DATA, pointer in R0, registers below RO read-only for the bus (acknowledged, ignored), accepted writes reported as (register, value) with SCL held on a full FIFO; the host updates values by WRMEM at any time, no latching of multi-byte values
- Rejected: a double buffer with commit (cannot be switched atomically between two bytes of a running burst without a second engine); NACK on a read-only register (common sensors accept and ignore)
- Cost: none (program)
- Affects: i2c

### D304

2026-12-04

- Family 7 events wait for the host (`@htx : evt`, deadline timer stopped first).
- The PEC target turns its watchers off while the verdict waits, so a message that starts then is not acknowledged and no verdict is lost. i2c_busw.s events stay unguarded (flags are the state); i2c_ctrl.s event 3 changes only in `RECOV=1` builds
- Rejected: watchers on during the wait (a START drops the verdict, data goes unreported); a stalling watcher
- Cost: +1 i2c_mc, +1 i2c_pec, +2 i2c_tgt PEC, +3 RECOV words
- Affects: i2c

### D305

2026-12-04

- PEC target restarts the CRC at every write address (shared LFSR cleared, address byte shifted out again to unused p2) and at a foreign address; left: abandoned message then directly a Receive Byte gives one wrong PEC
- Rejected: clearing only at STOP plus a host rule (the target cannot be told by the abandoning controller); recomputing a constant (breaks an injected address); an unguarded `loop` for the eight shifts (no static bound, T6)
- Cost: +10 i2c_tgt PEC words
- Affects: i2c

### D306

2026-12-04

- i2c_tgt.s `GSEL` = 3 - `ENG`, so instances on different engines never share the 10-bit selection flag; EEPROM and register-map data regions end at `-D TOP` (memmap.md per-image regions, one tested pair set)
- Rejected: a fixed default with a documented -D duty; fixed rows in cleo_mem.inc (264 words reserved from every image)
- Cost: none
- Affects: i2c

### D307

2026-12-04

- i2c_mc.s and i2c_pec.s `SMBT=1` mask the watcher between a step's two bytes, then test the stuck flag by level (a still-stuck bus raises no new edge); host sends both bytes together and a STOP step after an i2c_pec.s timeout (host/i2c_layers.py stop())
- Rejected: one-byte steps; a resync marker in the byte stream (data bytes are arbitrary)
- Cost: +3 i2c_mc, +4 i2c_pec SMBT words
- Affects: i2c

### D308

2026-12-04

- i2c_ctrl.s event 3 waits for TX FIFO room in every build (`tstop`, `@htx : evt #3`), after the bus is released; supersedes the D304 note that only `RECOV=1` builds changed.
- A host that never reads stalls the controller with both lines released
- Rejected: posting unguarded with OVR documented (the host would have to poll status to learn of a timeout)
- Cost: default build +1 word (42; 41 with THD 0), `RECOV=1` unchanged (70 / 68), 0 cells
- Affects: i2c

### D309

2026-12-04

- Family 8 multi-CS is `spi_ctrl.s NCS=2` (p1 and p3 outputs, push-pull) or `NCS=4` (two open-drain uio pads per logical pin, one inverted: 0 selects one, 1 the other, z neither; pull-ups, active low); the host sends the CS number in front of each transfer.
- Active-high CS is `CSHI=1` (pad invert in spi_ctrl.s, binding invert in spi_tgt.s).
- Default builds are word-identical
- Rejected: rewriting PAD registers from the host per transfer (no engine selection, two link writes); a 2-to-4 decoder (external part); a second engine for CS
- Cost: none
- Affects: spi

### D310

2026-12-04

- Daisy chain: the controller is `spi_ctrl.s` unchanged (words of all devices under one CS, host/spi_layers.py orders them); the device emulation spi_chain.s shifts one WL-bit register, drives DOUT on the falling edge and latches at CS rise (evt 1 for a frame that is no multiple of WL).
- Max 5 MHz (ISS, ideal pads)
- Rejected: DOUT following the shifter (changes right after the rising edge the next device samples on); auto-push per word (a chain device keeps only the last word)
- Cost: none
- Affects: spi

### D311

2026-12-04

- 24 / 32-bit target spi_wtgt.s: two half words in R1 / S, response preloaded in R0 / R2, one word per CS frame, report after CS rises; `BITS=24` uses two 12-bit halves so SHCFG stays constant. 24 / 32-bit controller = spi_ctrl.s with 2 or 3 words under one CS (SCK pauses between them)
- Rejected: a gapless 32-bit controller loop (FIFO-fed auto-transfer ends on FIFO emptiness, which the host cannot time); back-to-back words under one CS in the target (4 report bytes do not fit between two edges)
- Cost: none
- Affects: spi

### D312

2026-12-04

- Half duplex is a new controller spi_hd.s (header [ns] words, [nr]): the shared line is released after the last sampling edge and before the next clock edge in program order, so there is no contention at any rate; `TA` extra released clocks.
- CPHA 0 restarts the timer before that edge (no doubled tick)
- Rejected: `.if` blocks over most of spi_ctrl.s; spi_ctrl.s with an open-drain MOSI and 0xFF reads (pull-up rise limits the rate, no push-pull writes)
- Cost: none
- Affects: spi

### D313

2026-12-04

- Dual SPI: `spi_hd.s DUAL=1` writes two lines with `out` on IO1 then IO0 (unrolled, DBIT >= 16) and reads IO1 itself; IO0 is sampled by spi_dsmp.s on a second engine, the host interleaves; flag handshake per word (G2 read phase, G3 byte stored) holds SCK for a slow host
- Rejected: one engine reading both lines (one shifter tap: a branch per line and clock, slower than single SPI); spi_mon.s as the second sampler (no flow control, event stream to filter)
- Cost: none
- Affects: spi

### D314

2026-12-04

- 3-wire target spi_3wt.s: register device on one pad; command bit 7 = read; the read pointer is made by `ld S, [R0+S]!` with R0 = table - 128 (one instruction after the command), so the table sits at or above word 128; writes past the table are ignored.
- Max 1.92 MHz (ISS)
- Rejected: a `.if` option of spi_tgt.s (shared pad, write path and turnaround change most of its words and its D101 timing rule)
- Cost: none
- Affects: spi

### D315

2026-12-04

- TI SSI controller spi_ssi.s: the micro-loop shifts WL-1 bits and the LSB is sent by hand so that its rising edge can also raise FS (back-to-back frames add no clock); SCK is held low longer before the LSB and the next MSB, and those two TXD bits change in the low phase.
- Slave spi_ssit.s (`TX=0` receive only) loads its TX word when its frame begins.
- Max: controller 6.25 MHz, slave 1.56 / 1.25 MHz full duplex, 4.5 / 3.57 MHz receive (WL <= 8 / > 8)
- Rejected: FS on a second engine (two engines, word hand-over); a full-word loop with FS outside it (no instruction slot on the LSB edge: 2 pin actions only)
- Cost: none
- Affects: spi

### D316

2026-12-04

- Microwire controller spi_mw.s: command (<= 16 bits) and data words are separate shifter words, DO is sampled at the falling edge (serves rising- and falling-edge launch), ready / busy is a bounded level poll (12 clk per pass, TSV before the first sample); `NSM=1` is the National frame (one wait clock)
- Rejected: `.if` blocks on spi_ctrl.s (start bit, dummy, poll and two word lengths change most of it)
- Cost: none
- Affects: microwire

### D317

2026-12-04

- 93C46 emulation spi_mwt.s: ready / busy is a counted loop that polls CS and drives DO (12 clk per pass), one waiting clock before the next start bit drops edges latched while busy; WRAL / ERAL fill the array first and drive busy during the fill (status <= 40 clk there).
- Array at the top of data memory, ABITS <= 7
- Rejected: call-mode watchers + timer for busy (more words, edge races on short CS low times)
- Cost: none
- Affects: microwire

### D318

2026-12-04

- Serial-flash personality spi_flash.s: contents in chip memory (64 / 128 bytes, page 8 / 16), a bus engine and a writer engine with flags G0 WIP, G1 WEL, G2 erase, G3 discard, so 05 is answered during program / erase; the page buffer is prefilled FF (program = AND, page wrap), a refused page program shows a short busy while the buffer is cleared.
- Max 2.08 MHz, 1.61 MHz for a read wrapping past the end (accepted: a mirror word would add writer and host duties for a rare case); `DUAL=1` 3B 1.72 MHz
- Rejected: host-backed contents (a host round trip exceeds a dummy byte); one engine (no status read while busy); 256 bytes (code and array do not fit)
- Cost: none
- Affects: spi flash

### D319

2026-12-04

- SPI family loops that poll (spi_mw ready poll, spi_mwt busy loop, spi_flash writer loops): a guard in every pass (a level guard before a pin jump, or `@htx : nop`), so the T6 bound covers one pass; measured pass length and busy time unchanged
- Rejected: changing the harness's loop bound
- Cost: none
- Affects: spi

### D320

2026-12-04

- TI SSI slave spi_ssit.s waits for nothing inside a back-to-back run: a word with no room is dropped (WL > 8: evt 1 or ovr) and an empty TX FIFO sends 0; where it must wait it hunts for the next frame sync.
- WL <= 8 uses an unguarded push (a `jntx` check would lower the rate).
- Supersedes the slave rates of D315: TX 1.85 / 1.06 MHz, receive 5 / 2.77 MHz
- Rejected: push, then resynchronise (loses more frames); a stall followed by `jmp frame` (delivered never-sent words)
- Cost: TX=1 18 / 34, TX=0 9 / 16 words
- Affects: ssi

### D321

2026-12-04

- spi_chain.s and spi_wtgt.s never join a frame that is already running after waiting for the host: after the wait they require CS inactive, or its select edge, before shifting
- Rejected: `jlo p1` straight into the frame (shifted from a random bit, chain drove status mid-frame)
- Cost: +2 words each
- Affects: spi

### D322

2026-12-04

- spi_ssi.s holds the first frame sync of a transfer one bit period past its falling edge, so both ends of the family meet the slave's FS rule at every rate
- Rejected: stating a 1 clk hold and requiring the slave to resolve it (the LSB's frame sync already holds >= 5 clk)
- Cost: +2 words
- Affects: ssi

### D323

2026-12-04

- spi_flash.s: a command received while busy restores the abort vector before ignoring the rest, so it cannot act if busy ends before CS rises
- Rejected: clearing the opcode in the writer engine
- Cost: +2 words
- Affects: spi

### D324

2026-12-04

- spi_mwt.s builds for 93C66 x16 (`ABITS=8`): array at word 0, code at `ORG` 256, sequential read wraps by reloading the base; `ABITS=7` is x8 only (93C46); 93C66 x8 does not fit
- Rejected: splitting `add R1, #-NW` into two adds (1 word more, 2 clk slower at the wrap)
- Cost: 0 words
- Affects: microwire

### D325

2026-12-04

- spi_3wt.s takes the start register of a read modulo NREG (a power of two); writes past the table stay ignored.
- Max 1.85 MHz
- Rejected: returning memory past the table; a compare and branch (more clk on the turnaround)
- Cost: +1 word
- Affects: spi

### D326

2026-12-04

- spi_ctrl.s `NCS=2`: CS numbers from 2 up select nothing, as with `NCS=4`
- Rejected: host-side validation only (a bad byte would select CS0)
- Cost: +1 word, NCS=2 only
- Affects: spi

### D327

2026-12-04

- National Microwire device = spi_3wt.s `NSM=1` (read-only register device, DI and DO separate, one wait clock, DW 4..16)
- Rejected: a new program; an NSM option of spi_mwt.s (93C46 instruction set, nothing in common)
- Cost: 17 (DW != 8: 21) + NREG words
- Affects: microwire

### D328

2026-12-04

- TI SSI options: LSB first is a host word reversal (spi_layers.reverse); the controller's frame sync stays one clock (probe: no free action in the bit pair, `unencodable action combination`); the slave already takes pulses up to WL clocks
- Rejected: an `LSB` option (the controller's hand-sent last bit would need a second structure); unrolling the first bit for a longer pulse
- Cost: none
- Affects: ssi

### D329

2026-12-04

- Dual input at a target is received with spi_mon.s (two lanes, host join); a dual-I/O (BB) answer is not added to spi_flash.s: probe 31 words + 16 table words, data byte 56..60 clk after the last address edge of 4.5 SCK periods available, but it needs a third engine and a second lane in the flash image
- Rejected: building BB into the flash personality now
- Cost: none (probe only)
- Affects: spi

### D330

2026-12-05

- New protocol 1-Wire master (onewire.s): touch-bit slots of 1..8 bits with CRC-8 on the shared LFSR, all slot and reset timing sent by the host (standard / overdrive switch at run time); Search ROM on the host with 1-bit slots.
- Need: matrix 9.1.
- Est. cells 0 (program, 56 words)
- Rejected: a Search ROM triplet on chip (+words; a 1-Wire master may pause between any two slots); fixed standard-speed constants (no switch after Overdrive Skip)
- Cost: 56 words, 1 engine, shared LFSR
- Affects: extras

### D331

2026-12-05

- 1-Wire device (onewire_dev.s) is a scripted responder (reset / presence, host bytes taken at each byte's first slot); command decode, Match and Search ROM not emulated
- Rejected: on-chip ROM commands and search (about +30 words, ROM bits in registers); a host answer between the command byte and the first read slot (too slow)
- Cost: 25 words
- Affects: extras

### D332

2026-12-05

- New protocol DHT22 (dht.s reader, dht_dev.s sensor emulator): 48 us sample after each rising edge with the same one-shot as the 200 us timeout; bits kept in registers and sent after the frame.
- Need: matrix 9.2.
- Est. cells 0 (programs, 45 / 31 words)
- Rejected: meter.s captures decoded on the host (no start pulse, no timeout event); pushing bytes during the frame (a late host would stall the receive)
- Cost: 45 / 31 words
- Affects: extras

### D333

2026-12-05

- New protocol DShot150/300/600 (dshot.s): CRC-4 on the chip as the nibble XOR (x^4 + 1, right-form LFSR pass over the 16-bit word before the frame), T0H / T1H by moving the timer compare inside a bit.
- Need: matrix 9.3.
- Est. cells 0 (program, 22 words)
- Rejected: CRC on the RP2350 (frees the LFSR but the chip then only shapes bits); CRC by eight ALU shifts; three ticks per bit (T0H : T1H is 3 : 6 eighths)
- Cost: 22 words, shared LFSR
- Affects: extras

### D334

2026-12-05

- SK6812: option `QUAD=1` of ws2812.s (four 15-clk ticks per bit, exact 0.3 / 0.6 / 0.9 / 0.6 us; 10 words); the default build stays word-identical.
- Need: matrix 9.4 (RGBW = 4 host bytes per LED).
- Est. cells 0
- Rejected: a tighter THIRD in the three-tick form (T0H = T1L needs 0.45 us and then T1H = 0.9 us); a separate program
- Cost: +1 word, QUAD only
- Affects: extras

### D335

2026-12-05

- New protocol APA102 / SK9822 (apa102.s): 16-bit word loop on a periodic tick restarted per word, start frame and count / 32 + 3 end words of zeros made on the chip for any LED count.
- Need: matrix 9.5.
- Est. cells 0 (program, 34 words)
- Rejected: spi_ctrl.s with host-built frames (255-word CS frames, host must compute the end clocks); end clocks of ones (a longer chain reads them as an LED header)
- Cost: 34 words
- Affects: extras

### D336

2026-12-05

- New protocol IR transmit (ir_tx.s): periodic timer makes the 36..40 kHz carrier (duty 1/3), the host sends mark / space lengths in carrier periods; NEC, RC5, RC6, Sony envelopes built on the RP2350.
- Need: matrix 9.6.
- Est. cells 0 (program, 15 words)
- Rejected: one encoder program per protocol on chip; carrier from the RP2350 PWM with the chip sending only envelopes
- Cost: 15 words
- Affects: extras

### D337

2026-12-05

- New protocols RC5 / RC6 / Sony receive (ir_rx.s): the chip captures mark / space lengths of a demodulating receiver (hard-synced timer, 12 ms silence ends a frame), the host decodes.
- Need: matrix 9.7.
- Est. cells 0 (program, 15 words)
- Rejected: per-protocol chip decoders (3 programs, no unknown remotes); meter.s (no frame end, 4 bytes per segment)
- Cost: 15 words
- Affects: extras

### D338

2026-12-05

- PWM / servo (pwm.s): periodic tick sets, tock clears, new high time loaded into C after the pulse; 0 and 100 % are separate loops.
- Glitch-free only when the old low time is >= 48 clk (stated).
- Need: matrix 9.8.
- Est. cells 0 (program, 19 words).
- Measuring side: meter.s and freq.s unchanged (PWM, servo, PPM, tachometer tests)
- Rejected: a late-tick repair path (+6 words); new capture programs
- Cost: 19 words
- Affects: extras

### D339

2026-12-05

- New protocol RC PPM generate (ppm.s): fixed pulse, per-channel gap from the host, one-shot timer; decode is meter.s PRE=1 + host ppm_decode.
- Need: matrix 9.8.
- Est. cells 0 (program, 8 words)
- Rejected: frame length kept on chip (needs a channel sum)
- Cost: 8 words
- Affects: extras

### D340

2026-12-05

- New protocol quadrature decode (quad.s): 4x count by waiting for the A xor B parity flip on CC0 (reloaded per state), read by a host byte through a CC1 call watcher.
- Need: matrix 9.8.
- Est. cells 0 (program, 31 words)
- Rejected: edge guards on A and B (one armed guard cannot wait on both); position pushed on every step (FIFO limits the step rate)
- Cost: 31 words
- Affects: extras

### D341

2026-12-05

- Quadrature generate (quad_gen.s): timer-paced toggles, signed cycle count per byte.
- Need: matrix 9.8, loop-back source for quad.s.
- Est. cells 0 (program, 21 words)
- Rejected: single-edge steps (4x the code)
- Cost: 21 words
- Affects: extras

### D342

2026-12-05

- New protocol HC-SR04 measuring side (hcsr04.s): 10 us trigger, echo width from a one-shot timer, both waits as level conditions "echo or tick" so no watcher is needed.
- Need: matrix 9.9.
- Est. cells 0 (program, 22 words)
- Rejected: meter.s (no trigger, no timeout)
- Cost: 22 words
- Affects: extras

### D343

2026-12-05

- HC-SR04 sensor emulator (hcsr04_dev.s): trigger check of 5 us, 450 us delay, echo width from the host.
- Need: matrix 9.9.
- Est. cells 0 (program, 14 words)
- Rejected: answering from the trigger fall (no gain, one more wait)
- Cost: 14 words
- Affects: extras

### D344

2026-12-05

- New protocol DALI master (dali.s): periodic TE tick for the 16-bit forward frame (q / out pairs), backward frame received with windowed edge sync and a tick watcher for code violations, one answer per frame (byte+evt 2, evt 1/3/4).
- Need: matrix 9.10.
- Est. cells 0 (program, 51 words)
- Rejected: manchester.s (fixed 8-bit stream, no answer window, no stop check)
- Cost: 51 words
- Affects: extras

### D345

2026-12-05

- DALI control gear (dali_gear.s): receives forward frames, answers with a host byte at 9.5 TE after the stop bits (second chance at 16.5), stale bytes dropped at the next start.
- Need: matrix 9.10 (both sides), loop-back for dali.s.
- Est. cells 0 (program, 58 words)
- Rejected: answer table on chip (needs addressing logic and data memory)
- Cost: 58 words
- Affects: extras

### D346

2026-12-05

- New protocol HDMI-CEC initiator (cec_init.s): one-shot timer with two time points per bit, bit error / arbitration with jmis, expected ACK level loaded into LD by a data action on an unbound pin, free time as "no fall for N ms", failed messages dropped up to the next first-block mark.
- Need: matrix 9.11.
- Est. cells 0 (program, 67 words)
- Rejected: one program for both roles (does not fit the watcher / register budget); ACK judged on the host (the next block would start before the host answers)
- Cost: 67 words
- Affects: extras

### D347

2026-12-05

- HDMI-CEC follower (cec_fol.s): start bit by low length, bits sampled on a tock with a 3 ms tick abort, ACK for one assemble-time address, none when the host FIFO overflowed.
- Need: matrix 9.11, loop-back for cec_init.s.
- Est. cells 0 (program, 49 words)
- Rejected: address set by host bytes (an edge wait cannot also wait on the host)
- Cost: 49 words
- Affects: extras

### D348

2026-12-05

- New protocol SENT receive (sent_rx.s): free-running timer, unit calibrated on every sync pulse (8 ticks = sync/7 by shifts, rounded), nibble value by repeated subtraction, CRC-4 on the shared LFSR (left form, preset T[5]), a bad pulse is re-examined as sync.
- Need: matrix 9.12.
- Est. cells 0 (program, 73 words)
- Rejected: meter.s capture with host decode (4 bytes per pulse exceeds the link at 3 us ticks); multiply/divide hardware
- Cost: 73 words
- Affects: extras

### D349

2026-12-05

- New protocol SENT transmit (sent_tx.s): tick counted pulses from a periodic timer, CRC-4 on the LFSR, pause pulse stretched until the next frame.
- Need: matrix 9.12, source for the receiver.
- Est. cells 0 (program, 48 words).
- Not on one chip with sent_rx.s (one LFSR)
- Rejected: CRC from the host (the chip can make it)
- Cost: 48 words
- Affects: extras

### D350

2026-12-05

- New protocol Wiegand transmit (wiegand_tx.s): periodic interval tick starts the pulse, tock ends it, D0 = data bit and D1 = inverted bit via d / q, any length 1..255.
- Need: matrix 9.13.
- Est. cells 0 (program, 19 words)
- Rejected: fixed 26 / 34-bit frames with parity on chip
- Cost: 19 words
- Affects: extras

## D351 to D400

### D351

2026-12-05

- New protocol Wiegand receive (wiegand_rx.s): level condition "either line low" shifts in "D1 low", frame end and stuck line by a tick watcher, parity on the host.
- Need: matrix 9.13.
- Est. cells 0 (program, 37 words)
- Rejected: an edge guard per line (one armed guard cannot wait on two edges)
- Cost: 37 words
- Affects: extras

### D352

2026-12-05

- New protocol I2S controller (i2s.s): one 16-bit shift register for SD out and SDIN in (as SPI), BCLK from the periodic timer in a two-word micro-loop, WS on a third pin, silent frame on underrun, the standard one-bit delay made by host packing.
- Need: matrix 9.14 (probe: shortest BCLK half 12 clk default map, 7 with all slots).
- Est. cells 0 (program, 27 / 31 words)
- Rejected: one-bit delay on chip (needs a second register per channel); WS on a second engine
- Cost: 27 words
- Affects: extras

### D353

2026-12-05

- dht_dev.s takes the first data byte before the start pulse (32 words): with all 5 queued, the 5th blocked the single host link until a start pulse, so a command for another engine could not pass (found in lockstep X2). sent_rx.s header: work after a fall is <= 540 clk, not < 200 (found in lockstep X13 at a slowed clock); a late host fails the frame, no false good seen (ISS test).
- Need: matrix 9.2, 9.12.
- Est. cells 0
- Rejected: 5 bytes held in the FIFO until the start pulse
- Cost: 32 words
- Affects: extras

### D354

2026-12-05

- RND2: one generator per extras program in sw/tests/test_rnd.py (23, now 87), reusing the runners and reference models of the test_extras_*.py files; ws2812 QUAD=1 stays covered by its directed tests.
- Need: rnd_design.md goal (every program).
- Est. cells 0
- Rejected: directed tests only
- Cost: 0 words
- Affects: extras

### D355

2026-12-05

- 1-Wire overdrive at 50 MHz: ow_timing keeps C (sample - write-1 release, which is also the recovery) at >= 1 us less the 6-clk loop, so the sample moves to 1.9 us and tREC is 1.00 us (was 0.92); slot 8.64 us.
- The slow 50 MHz overdrive test failed: also a bus-model fault (speed taken at the rise, so the last 0 of Overdrive Skip ROM read as a reset).
- Est. cells 0
- Rejected: a padding instruction in onewire.s
- Cost: 56 words
- Affects: extras

### D356

2026-12-05

- sent_rx.s (review): any carry while forming 8 * length + 4 ticks makes the pulse bad (a 70-tick pulse at 3 us read as nibble 3, CRC good); SMAX < 16600 so valid pulses fit; a pause of 42..70 ticks costs one spurious evt 3, no frame (documented, tested).
- Est. cells 0
- Rejected: a range test against 32 ticks (6 words, wraps itself at the longest ticks)
- Cost: 77 words
- Affects: extras

### D357

2026-12-05

- cec_fol.s (review): no blocking push of the start event (host FIFO full: the whole message is ignored) and a lost block byte ends the follower's part in the message; before, it joined a running frame, could drive ACK into data bits or take a later block for the header.
- Est. cells 0
- Rejected: resynchronise inside the running message
- Cost: 50 words
- Affects: extras

### D358

2026-12-05

- cec_init.s (review): a continuation block (and room for the previous event) must be there 0.3 ms after the ACK bit (one-shot read back as T), else evt 5 and the message is dropped; before, it was sent after any delay with no start bit.
- Est. cells 0
- Rejected: watcher abort around the two pulls (race between them)
- Cost: 73 words
- Affects: extras

### D359

2026-12-05

- dali_gear.s (review): the reply queue is drained after the stop-bit check, just before the new frame is pushed (was: at its start bit), so a reply to frame N that arrives during frame N+1 is not sent as N+1's answer; one later than that handover cannot be told apart (header).
- Est. cells 0
- Rejected: a sequence tag in the reply byte
- Cost: 58 words
- Affects: extras

### D360

2026-12-05

- wiegand_rx.s (review): if the end-of-frame report has to wait for the host it ends with evt 4 and the program waits for silence, so a frame running then is dropped whole; before, it was joined mid-way and reported good with fewer bits.
- Est. cells 0
- Rejected: resynchronise on the next gap without telling the host
- Cost: 45 words
- Affects: extras

### D361

2026-12-05

- onewire_dev.s (review): after a reset the host queue is read away until the link is silent for 170 clk, then evt 1; bytes left by an abandoned read no longer land in the next command.
- Overdrive limit: 7 leftover bytes.
- Est. cells 0
- Rejected: a reply length byte from the host (the master can abandon anywhere)
- Cost: 30 words
- Affects: extras

### D362

2026-12-05

- sent_tx.s (review): a data byte not queued when the pulse before it ends spoils the frame: CRC nibble bit 0 inverted and evt 1 (before: stretched status pulse read as another status with a good CRC).
- TICK >= 80 clk (measured; the old >= 40 was never true).
- Est. cells 0
- Rejected: pre-load the whole frame (7 bytes exceed the 4-entry FIFO and the free registers)
- Cost: 58 words
- Affects: extras

### D363

2026-12-05

- i2s.s DUPLEX (review): received bytes pushed under @htx (a reader that stalls 1 100 clk lost one byte and swapped L / R for good); BCLK stretches instead, a phase after a stretch may be 4 clk (header); silent frames receive nothing (documented).
- Est. cells 0
- Rejected: tsync after a stall (12 more words and a longer shortest HALF)
- Cost: 31 words
- Affects: extras

### D364

2026-12-05

- dali.s (review): the wait for a quiet bus after a violation is bounded (64 rounds, about 67 ms of a low bus), then evt 4; before, a bus held low mid-frame gave no event at all.
- Est. cells 0
- Rejected: a second one-shot of 67 ms (the register for it is taken)
- Cost: 54 words
- Affects: extras

### D365

2026-12-05

- quad.s (review): the read watcher is off while a read is served, queued read bytes re-enter it, and a call that lands on the way out keeps the first return address; before, two bytes queued left the watcher dead (or the decoder looping).
- Edges around a read >= 56 clk (was 48).
- Est. cells 0
- Rejected: jrx before ret only (a byte arriving while a reply waits overwrites L)
- Cost: 39 words
- Affects: extras

### D366

2026-12-05

- dht_dev.s (review): a byte missing at a byte boundary releases DATA, the rest of that read is discarded until 1 ms of quiet, then evt 1; before, DATA stayed low until the byte came and later frames were offset.
- Est. cells 0
- Rejected: stall with the line released (the offset stays)
- Cost: 43 words
- Affects: extras

### D367

2026-12-05

- extras review, documentation and host fixes: ppm_frame raises ValueError for a gap over 65536 steps (it wrapped); headers corrected (pwm.s level while half an update is pending, i2s.s HALF 16 + 71/256 and the LSB lost at an underrun, dshot.s DShot150 124 / 249 clk).
- Est. cells 0
- Rejected: clamp the PPM gap silently
- Cost: 0 words
- Affects: extras

### D368

2026-12-05

- Corrects D119: the flow does apply an OCV derate, ±5 % (`set_timing_derate -early 0.95 -late 1.05`, generic LibreLane base.sdc, docs/spec/sdc_review.md #3); D119's conclusion (keep clock uncertainty and hold margins) stands.
- VERIF_PLAN 9 (inputs nominally constrained at 4 ns) and ARCHITECTURE 9 (run 46595517421) updated to match
- Rejected: editing D119 in place (log lines are kept)
- Reason: sdc_review finding 5
- Cost: none (docs only)
- Affects: all

### D369

2026-12-06

- Slew fix attempt rejected (config only, soft-freeze exception): run 46595517421 counted the violations (`design__max_slew_violation__count` 15, all slow corner, 5 nets; cap 2: fanout1608 0.335 / 0.3 pF, SRAM A_DOUT[0] 0.074 / 0.064 pF), but the max-slew checker runs on no corner (`MAX_SLEW_VIOLATION_CORNERS` ['']), so the run passed.
- Post-GRT `repair_design` (margins 10 %, max wire length 0) saw 2 slew + 1 cap violations on global-route parasitics and changed nothing (0 resized, 0 buffers);
  - the worst net reads 3.15 ns only with detailed-route SPEF. flow-g (db61755) = main + `GRT_DESIGN_REPAIR_MAX_SLEW_PCT` / `MAX_CAP_PCT` 50, gds run 47642044996: post-GRT repair again 0 resized, 0 buffers (4 slew violations seen);
  - slow / fast setup +0.652 / +11.962 ns, fast hold +0.103 ns, slow-corner slew 2 (one net, 2.73 ns, not on the worst path, whose max slew is 1.51 ns), cap 0, route DRC 0, antenna 0;
  - then IRDropReport failed (PSM-0069, VPWR unconnected at SRAM Metal4 supply pins), so KLayout DRC, LVS, precheck and gl_test did not run.
- Acceptance (0 slew/cap, all checks clean) not met.
- The run used PDK e73adb4 (main's sign-off used 89d42ee); the rtl-freeze tag's gds run 47531657533 (same src/ and config as main) fails the same step, so the PDK update in the TT action breaks main's build independently of this change. main and tag rtl-freeze unchanged; rated clock 48 MHz (20.83 ns: 0.598 + 0.833 = 1.43 ns slow setup slack covers the extrapolated delay of the table-less path; derived); flow-g deleted
- Rejected: merging flow-g (slew not zero, flow incomplete); larger margins (the post-GRT repair inserts nothing at 10 % or 50 %); a tighter `MAX_TRANSITION_CONSTRAINT` (changes every repair step, needs a new full run)
- Cost: none (no RTL change)
- Affects: all

### D370

2026-12-07

- Build fixed for the TT action as it now stands (config/PDN only, soft-freeze exception, no RTL change).
- `ttihp27a` was moved on 2026-12-03 to LibreLane 3.1.0.dev8 + PDK e73adb4 (tt-gds-action aa2bd97/c3bc88b), so pinning 89d42ee is not possible.
- The SRAM views are byte-identical in both PDKs (sg13cmos5l_sram links to sg13g2_sram); the break is the newer PSM short check: the D129 VPWR straps crossed the LEF Metal4 OBS bar between VDD! (local y 0-38.825) and VDDARRAY!
  - (45.465-191.34), giving PSM-0043, then PSM-0069.
  - src/pdn_cfg.tcl: one strap per macro supply pin box, joined to the core stripe past the macro edge it touches (VDD! up, VDDARRAY! down, VSS! and the 4 full-height VDD! columns both ways); stripes cut by the macro lose their pin boxes, full chains keep one die-height box (TT precheck).
  - src/config.json: SRAM moved 4 rows up to y 18.9, so the rows below can feed VDDARRAY! (CutRows removes a 2-row gap).
- Workflows synced with the template (ubuntu-26.04, checkout/setup-python v7, test-summary v2.6, docs `pdk` input; cocotb pin left at 2.0.1). gds run 47765044466 all green: PSM all shapes connected, IR drop 0.39 / 0.35 mV;
  - setup WS 1.752 / 8.531 / 12.379 ns, hold WS 0.591 / 0.278 / 0.102 ns (slow/typ/fast), TNS 0; max slew 12 pins slow / 1 typ / 1 fast (4 nets, none on the worst setup path), max cap 0; route/KLayout DRC 0, LVS 0, antenna 0; precheck pass;
  - gl_test 104 pass / 0 fail / 41 skip; 38.7 %, 10.24 mW.
- Rated clock back to 50 MHz (user decision, supersedes the D369 rating): the slow-corner worst path (1.752 ns slack) has no slew violator and stays inside the library tables (largest slew ≈ 1.6 ns); 48 MHz stays the TT host demo default
- Rejected: pinning PDK 89d42ee (TT builds with e73adb4); Metal5/TopMetal1 bridge (cmos5l projects stop at Metal4, TopMetal1 is TT's); strap across the bar (PSM short); macro 2 rows up (rows cut, VDDARRAY! floating); turning off IR-drop/PSM checks
- Cost: 0 cells (no RTL change)
- Affects: all

### D400

2026-12-07

- 11.4 HX711 in two programs: the reader sends the sample only after the whole frame (SCK high is never stretched: the part powers down above 60 us); the emulator ends a frame on 62 us of quiet SCK (the clock count is only final then), so it can report 25 / 26 / 27 and a power-down.
- Rejected: reader pushing between the words (a full FIFO would stretch a clock phase).

## D401 to D450

### D401

2026-12-07

- 11.10 MAX7219 needs no new program: spi_ctrl.s `WL=16` holds CS for the whole chain and its rise is the LOAD pulse (checked against the pulse minima); tm1637.s is separate (LSB first with an ACK clock and start / stop on one data line; i2c_ctrl.s is MSB first).
- Key codes stay raw (wiring-dependent).

### D402

2026-12-07

- 11.11 stepdir.s tests ESTOP at each pulse's tick instead of using a watcher: no STEP pulse is ever cut and the remaining count is exact (latency up to one period).
- The period check stays on the host (`step_move`).
- Rejected: on-chip acceleration (no multiply).

### D403

2026-12-07

- 11.8 S/PDIF: biphase mark is the pair loop `toggle ; out` with SHCFG `diff`; preamble = two toggles + four transition bits from word A, so the host sends 4 bytes per subframe (384 kB/s at 48 kHz) instead of 8 half-cell bytes; solo slot map because the word change inside a subframe needs two pulls within one UI.
- Classified PART: fractional-timer jitter 1 clk p-p at 50 MHz; an integer UI needs clk 43.0 MHz (-186 ppm).

### D404

2026-12-07

- 11.3 SSI and BiSS-C share one master core (clock k bits, sample before the next rise, check the slave's timeout), k per command; the master always returns three words (one code path); CRC-6, gray code and flags on the host (the shared LFSR stays free).
- The emulator replays a host-built bit string, so it serves both protocols in 13 words.

### D405

2026-12-07

- 11.7 Profibus-DP needs no new program: uart_frm `LEAD` carries the SYN time (34) and minimum T_SDR (13) so neither depends on host timing; uart_gap `MODBUS=1` with `C15`/`C35` overridden gives a gap mark and a SYN mark (CRC verdict ignored).
- C35 = 30 bit, not 33: the timeout handler needs about 1.5 bit at 1.5 Mbit/s and a start at exactly 33 bit must be clean.
- Rejected: a Profibus receiver with on-chip FCS (the host sees every byte anyway).

### D406

2026-12-07

- 11.1 UPDI needs no new program: uart_hd.s gets `STOP2` (the second stop bit the target requires) and `BRKU` (a break of up to 24.6 ms from one byte count); default builds keep their words.
- The target emulator is the same program with the instruction set on the host.
- Rejected: one record per byte to fake the second stop bit (3 link bytes and an event per character, break still too short); a chip-side UPDI target (the replies are data the host owns).

### D407

2026-12-07

- 11.2 SWIM host: the bit cell is the periodic timer with the compare moved between the '1' and the '0' release; loop control sits in the long interval, so only one `mov` is between the late release and the next fall (12 clk).
- Chip resends a NACKed frame (the byte is in a register); SRST / ROTF / WOTF are host strings with the receive count queued ahead, so no host latency falls between the address and the reply.
- One image per speed.
- Rejected: runtime speed switching (all registers are in use); a target emulator.

### D408

2026-12-07

- 11.9 SD card gets its own program: spi_ctrl.s releases CS after at most 255 words, a block read needs CS low from the command through an unbounded token wait and 515 bytes. sd_spi.s keeps CS as a pin state across host records; the chip does both waits and CRC-16 (shared LFSR: sampled bits on reads, shifted-out bits on writes); CRC-7 and the init sequence stay on the host.
- Rejected: poll loops on the host (one round trip per byte); CS as a separate GPIO of the RP2350 (the token wait would still be host polling).

### D409

2026-12-07

- 11.12 CAN transceiver pins are a build option of can2b.s (`XCVR`, `TXPAD`, `RXPIN`): only the pad line and the bus binding change, no words.
- TXD only on `uio` 4 or 7: a `uo` pad is low = dominant from reset until it is enabled, a `uio` pad is high-Z and takes a pull-up.
- `LISTEN=1` keeps no `.pad`.
- Rejected: a separate program (a second copy of 294 words to keep in step)

### D410

2026-12-07

- 11.5 / 11.6 J1850: two engines, the receiver owns the shared LFSR and sees every frame (own ones too), the transmitter only drives and arbitrates, so the host appends the transmit CRC.
- Edges, not a fixed grid, time the transmitter (VPW times each pulse from the observed edge; PWM starts a bit on its own tick or another node's rise).
- Rejected: one engine for both (cannot receive the winner's frame after losing)

### D411

2026-12-07

- J1850 in-frame response is the host's decision: header bytes reach it while the frame runs, it queues `[0x80 | n]`, the chip waits for the next end-of-data window and sends only if that frame's CRC was good.
- Rejected: address match on the chip (needs the rules of every header type in the program)

### D412

2026-12-07

- J1850: a queued in-frame response never outlives its frame.
- The receiver drops it (end-of-data pulse with the CRC flag clear, evt 5) on a bad symbol / break, at the end of data that closes a response, and when its FIFO was full at one of the frame's bytes; the window is raised before the CRC event. +11 words each.
- Rejected: a host cancel record (the transmitter is waiting, not reading), only skipping the second window (the late command would go into the next unrelated frame)

### D413

2026-12-07

- spdif_tx.s: at a subframe end with no byte waiting, the A already held tells the two cases apart (0 = the closing dummy, a preamble mask = the host is late: evt 2 and drain). +2 words, no timing window.
- Host: `SpdifStream` holds the newest B until the next A, the dummy only at `end()`.
- Rejected: waiting QUIET clk for a late byte before evt 1 (+3 words, a stall longer than QUIET still swaps A / B silently)

### D414

2026-12-07

- stepdir.s: ESTOP latches in the program (a second command loop); every later move answers [count, evt 2] until one carries the re-arm bit, so a ramp queued ahead cannot restart at speed. +8 words, step loop and rate unchanged.
- Rejected: a host rule (reset the engine), draining until the link is quiet (a window, and it can cut a move in half)

### D415

2026-12-07

- swim.s: communication reset record [0, 0] (activation low, no entry pulses, sync pulse back); entry becomes [0, 8]. +2 words.
- It is the only way back after the reply NACK limit, where the target keeps resending.
- Rejected: documenting a target reset; sending it automatically after evt 2 (the host decides, and a silent target would add a second timeout)

### D416

2026-12-07

- ssi_enc.s drops the unread tail of a string after the frame timeout (until no byte for TM_US), only when a byte is waiting: +5 words, normal frames unchanged.
- Rejected: documenting that the master must read the whole string

### D417

2026-12-07

- Profibus `PbRx` holds tokens and SC (no FCS of their own, nobody replies within T_SDR) until the next item; SD1..SD3 stay immediate.
- Rejected: holding all (the responder would learn of a request about 30 bit later)

### D418

2026-12-07

- 10BASE-T RX verification kit, test side only (docs/spec/eth_rx_kit.md): expected frames from the stimulus, reference decoder in continuous time.
- Rejected: extending eth_rx_model.py (tied to one 12.5 ns sampler; a reference must not share the grid of the design under test).

### D419

2026-12-07

- CI `freeze` (A13): pushes to main fail if src/ (config.json included) differs from tag rtl-freeze; other branches are not checked; a bug fix moves the tag before the push.
- Rejected: a path filter on src/ (a moved tag or a merge could slip through).

### D420

2026-12-07

- sigrok cross-check (A1, docs/spec/sigrok_check.md): cases recorded by the cocotb tests that already assert the data, pads-only VCD.
- Rejected: re-deriving expected data outside the tests (would drift from what they check).

### D421

2026-12-08

- rtl-v2 (10BASE-T RX, `pfm`, floorplan): every new host register resets to 0, and with ERXCFG `en` = 0 and MODE = 0 the design is sequentially equivalent to tag rtl-freeze (`make equiv`) under the input constraint "no WRREG to 0x07 or 0x20–0x24" (those writes are the only way to turn a feature on; a MODE write to running engines now gives the error notice, ERXB/ERXS read back).
- Rejected: enabling new features at reset (breaks the equivalence evidence and every existing test).

### D422

2026-12-08

- 10BASE-T RX in hardware (docs/spec/eth_rx.md): jspe_eth_rx + jspe_eth_crc decode Manchester, framing and CRC into a slot ring in program memory over the arbiter's host leg, order link > RX > feeder; protocols: 10BASE-T RX (ARP, ping), any Manchester frame at 10 Mb/s; est. 18k µm² synthesized.
- Rejected: second SRAM macro (D128–D130 risk, no engine access), program-only RX (a 40 MHz engine samples 2 per half-bit, below the jitter tolerance).

### D423

2026-12-08

- jspe_eth_smp: the only falling-edge flops (2-FF synchronizer on RXD plus a rising-edge retiming flop), an exception to the single-edge rule of CLAUDE.md, giving 2 samples per clock (8 per bit at 40 MHz).
- Proven separately in GDS (CTS of the inverted branch, half-cycle paths, GL).
- Rejected: rising edge only (4 samples per bit fails ±12 ns jitter, eth_rtl_design 3).

### D424

2026-12-08

- jspe_sig gets a set input that wins over clears (`sig <= ((sig | s) & ~c) | x`), used by the RX status write, so a frame event is never lost to an engine `sclr` in the same clock; a host SIG write still replaces all flags; with x = 0 the block is unchanged.
- Rejected: ORing into the engine set vector like the feeder (clear wins, events lost).

### D425

2026-12-08

- Branch-target prefetch mode `pfm` (MODE[0], docs/spec/prefetch.md) takes pins out of the memory request path (slow-corner critical path of the signed-off build: pin → guard → fire → request → arbiter → host leg / SRAM, WS 1.752 ns at 20 ns).
- Rated 50 MHz at defaults and ≈ 57 MHz with `pfm` = 1, signed off by a second STA with case analysis on the `pfm` flop; ≈ 20 flops per engine, 6k µm² synthesized approved 2026-12-08.
- Rejected: `pfm` on at reset (D421), registering the arbiter grant (adds a clock to every access).

### D426

2026-12-08

- Floorplan: SRAM macro from bottom-left to bottom-centre (location 743.52, 18.9, FS), FP_PDN_VOFFSET 17.39 → 13.29 so the vertical straps keep the D370 supply columns; pdn_cfg.tcl unchanged (bbox-relative).
- Engines sit between the top-edge pins and the macro.
- Rejected: keeping bottom-left (critical path crosses ≈ 3.4 mm of wire).

### D427

2026-12-08

- Ethernet pins: TXP `uio[0]`, TXN `uio[1]`, RXD `uio[2]`; the Pmod carries RJ45 with magnetics, TX resistor network and RX line receiver (PINS 5).
- Rejected: RXD on `ui_in[4]` (the Manchester demo pin; RX shares the uio row with TX on one Pmod).

### D428

2026-12-08

- eth_tx.s `-D CLK_HZ=40000000`: 2 clk per half-bit, the timer runs at 4 clk during a frame (head on tock, tail on tick) after a one-shot wait that lets the loop pair be fetched; P and C are restored after TP_IDL; 31 words.
- Protocols: 10BASE-T TX in the 40 MHz Ethernet scenario (TX + RX block).
- Rejected: ticks every 2 clk with both on tick (the tail is fetched after the second tick: doubled flag, overrun notice).

### D429

2026-12-08

- Equivalence gold = commit dc6012e (rtl-freeze before rtl-v2), not signoff-v1: with the feeder and RX ties, equiv_induct against signoff-v1 leaves engine u_rx write nets unproven (BMC 40 passes); against dc6012e it is PROVEN, and main's CI proved dc6012e = signoff-v1, so the chain holds.
- A SHA because tag rtl-freeze moves at the rtl-v2 merge.
- Protocols: all (features-off guarantee).
- Cells: 0.
- Rejected: deeper equiv_simple -seq (runtime, not complete either)

### D430

2026-12-08

- D426 floorplan not adopted: SRAM at bottom-centre fails signoff twice (gds-fp 47908081007: DRT 1195 + PSM-0069 VPWR shorts on Metal4 at the macro top edge, 4 h 20; gds-fp2 47968427731 with macro halos 10 µm: DRT 822, same shorts, 4 h).
- The macro stays bottom-left (3.36, 18.9), FP_PDN_VOFFSET 17.39; the 50 / 57 MHz rating rests on pfm alone.
- Cells: 0.
- Rejected: a third retry (PDN re-grid around a centred macro = pdn_cfg.tcl change, schedule)

### D431

2026-12-08

- pfm area approved by the user: +10.7k µm² synthesized (4 × 2.7k, jspe_seq 18 918 → 21 595; BT word in HR, `~hrv` gate), time-boxed: formal in both modes, 256-map sweep, integration GDS incl. the 57 MHz case-analysis STA and GL green by 2026-12-13, else pfm is removed from rtl-v2 (separate commits) and RX ships at 50 MHz; outcome gets its own D-number.
- Protocols: all (timing rating).
- Rejected: a separate BT register (+16 flops per engine)

### D432

2026-12-08

- The image carries its mode: the assembler always emits REG MODE (= `--pfm`) after SLOTMAP; hosts write MODE only if it differs and refuse the load if it differs under running engines (reviewer P1: a non-`--pfm` image after a pfm session would run unchecked at pfm = 1, a `--pfm` image rated 57 MHz could run at pfm = 0).
- Alternative rejected: header flag (needs a .bin version bump and every loader change); mode left to the user (silent bound mismatch).

### D433

2026-12-08

- Integration flow config (rtl-v2 = RX + pfm, no RTL change): `PL_TIMING_DRIVEN` 1 and slew/cap repair margins 50 % (`DESIGN_REPAIR_MAX_SLEW_PCT`/`_CAP_PCT`, `GRT_DESIGN_REPAIR_MAX_SLEW_PCT`/`_CAP_PCT`; defaults 20/20/10/10).
- Default config: slow setup -2.683 ns / 180 endpoints (gds 48022639828; RX alone +1.782): pin -> epins bind -> condition cell -> watcher -> wv -> seq addr -> arbiter -> SRAM, weak X1 drivers (a221oi_1 0.25 pF, 3.74 ns; nand3_1 0.23 pF, 2.42 ns) that setup repair never touched (placement parasitics optimistic, D279).
- Sweep: timing-driven alone -1.298 (38); + density 70 -1.699 (136); + setup margin 4 ns PL/GRT + post-GRT timing -0.134 (2); timing-driven + slew/cap 50 % **+0.509, 0 violators**, typ 6.04, fast hold +0.092, route DRC 0, util 40.2 % (gds-ptd-s 48056753344); margin + slew/cap together crashed in global placement (RSZ-2001).
- Rejected: an RTL split of the pfm = 0 request cone (seq-level OpenSTA typ: addr arrival 11.42 RX / 11.94 pfm / 12.30 split, no gain); dropping pfm now (time-box D431 runs to 2026-12-13).
- Soft freeze: config fix of a real setup failure, full GDS + GL on rtl-v2.

### D434

2026-12-08

- `EXTRA_EXCLUDED_CELLS` ["sg13cmos5l_IOPad*"] in src/config.json.
- TT action @ttihp27a moved LibreLane 3.1.0.dev8 -> 3.1.0rc1 (Yosys 0.70 -> 0.71) between gds-ptd-s (48056753344) and rtl-v2 abd1dc2 (48069663713): with identical src and config, synthesis changed (66 430 -> 67 324 netlist cells) and mapped 3 logic buffers onto `sg13cmos5l_IOPadOut16mA`; timing-driven global placement then stopped with RSZ-2001 "failed bnet construction for _35988_/pad" (also the cause of the gds-ptd-ms crash).
- IO pads never belong inside a TT tile, so they are excluded from synthesis and PnR.
- D433 timing (measured on dev8) is re-measured on rc1 by this run.
- Rejected: pinning LibreLane (the action owns the version; precheck and GL use the same action).

### D435

2026-12-08

- pfm request select in its own module `jspe_pfsel` (req/we/addr = pfm ? *_p : *_0); in synthesis only (`VERILOG_DEFINES` JSPE_PFSEL_CELLS) it is 11 library `sg13cmos5l_mux2_1` cells with S = pfm, which ABC cannot merge; sim, formal, equiv and lint (`LINTER_DEFINES`) use the RTL mux.
  - rtl-v2 3eb1f90 (gds 48081582419): the first real sta_case run reported pfm = 1 setup -0.463 ns at 17.5 ns on a false path (pin lvl_raw[3] -> condition cell -> guard/fold_pre -> engine 1 addr -> SRAM A_ADDR[7]): flattened, ABC folded the scattered `pfm ?` selects into reconvergent logic and the only cell on the path that pfm = 1 reaches is an a21o (A1 = 1, pfm = 0 term on B1), so cell-by-cell case analysis cannot cut it.
  - jspe_seq now builds addr_0/req_0/we_0 (rtl-freeze expressions) and addr_p/req_p/we_p apart.
- Functionally identical (yosys equiv_induct old vs new seq: every output and flop proven; only the internal req_0 differs, unused at pfm = 1); cone check PASS; engine unit 12/12 at pfm = 0 and 1; OpenSTA on a mux2 with S = 1: no path through A0; engine-level synthesis keeps all 11 cells and case analysis leaves no input -> req/addr/we/wdata path.
- Synthesized +186 µm² per engine (4 x 21 780.7 vs 18 917.7 = +11.45k, over the D431 +10.7k approval by 0.75k). sta_case: report_worst_slack prints `worst slack max|min`, the parser expected a prefix -> exit 2 instead of 1; fixed.
- Rejected: the module kept as a synthesis block (`SYNTH_KEEP_HIERARCHY_MODULES`, 020c81f, gds 48099646577): OpenROAD kept the hierarchy, post-GRT parasitics were missing on the block pins (EST-0026 x1000) and the pfm = 0 slow setup went +1.142 -> -0.995 ns through the block; set_false_path exceptions (names change per run, unproven on the netlist); a separate pfm = 1 netlist (not the silicon).

### D436

2026-12-08

- `DESIGN_REPAIR_MAX_WIRE_LENGTH` and `GRT_DESIGN_REPAIR_MAX_WIRE_LENGTH` 200 µm.
- On LibreLane rc1 (gds 48081582419) the post-route STA showed max slew on SRAM A_WEN 1.12 / A_DIN[1] 0.99 / A_MEN 0.80 ns against the 0.595 ns limit (slow; also typ and fast; dev8 runs had 0): X1 nand2/o21ai drivers 100-250 µm from the pins passed the GRT-estimate repair and failed after detailed routing and antenna diodes.
- Experiment gds-wl (48099660345, with the D435 kept block): 0 slew, 0 cap violations, slow setup unchanged within 3 ps (-0.998 vs -0.995 ns).
- Flow-only, independent of pfm (stays if pfm is removed).
- Rejected: waiving SRAM-pin slew (the macro timing tables end at the limit).

### D437

2026-12-09

- pfm request side built from its own watcher fire `wq` (ccq only, = wf at pfm = 1): rtl-v2 c3d9eac (gds 48120352923, Build GDS PASS, slow setup +0.275 ns at 20 ns, slew/cap 0) still showed pfm = 1 -1.546 ns at 17.5 ns, entering the jspe_pfsel cell on A1 = req_p:
  - req_p/addr_p used wf, whose condition is `cw = pfm ? ccq : cv`, and ABC merged that inner select as well.
  - make cone now also proves that req_p/we_p/addr_p contain no pfm, pin or flag input with pfm left free (inputs: maddr, rst; maddr and wdata are flop-only).
- Equiv vs 9aa1532: every output and flop proven (only the internal *_p nets differ, unused at pfm = 0).
- CI: precheck, GL and the viewer run whenever the GDS built (job output `built`), so a failing pfm case analysis no longer hides them; an information-only case analysis at 18.18 ns (55 MHz) is reported beside the 17.5 ns gate.
- Local OpenSTA on the c3d9eac netlist + SPEF with the 44 pfsel cells disabled: the worst true pfm = 1 path is pin -> condition/fire -> engine 0 LFSR step -> lfsr[29] at -0.260 ns (6 endpoints < 0), present in both modes: 57 MHz is not reached on this netlist (about 56 MHz at most).

### D438

2026-12-09

- Prefetcher (MODE `pfm`, D425/D431-D432/D435/D437) removed from rtl-v2 before its 2026-12-13 time box; rtl-v2 ships RX only, rated 50 MHz.
- Reason: rtl-v2 d6f5d8d (gds 48153335233, LibreLane rc1) failed slow setup -1.215 ns at 20 ns on the default path (lvl_raw[9] -> E0 request -> pfm select -> jspe_arb -> g_eng[2].u_tx FIFO; same class +1.75 ns at rtl-freeze, +0.275 ns on c3d9eac), so the default rating moved with placement noise once the pfm logic was in;
  - pfm = 1 by case analysis (local OpenSTA on that run's SPEF) -0.142 ns at 17.5 ns on 4 g_eng[0].u_eng.lfsr endpoints (true path in both modes: pin -> fire -> LFSR), +0.538 ns at 18.18 ns, so 57 MHz not reached;
  - area +11.45k µm² synthesized against the +10.7k approved.
- Removed: the 20 pfm-only commits (d8260ae..d6f5d8d incl. jspe_pfsel, sta_case/pfm_cone, unit_pfm, 57/55 MHz CI steps, B1 bounds, prefetch.md) reverted, plus the pfm parts of mixed commits (MODE 0x07 in jspe_link/ISS/HOSTIF/isa.yaml, ISS pfm branch, JSPE_PFM conftest).
- Kept: RX (D421-D424, D426-D430), flow D433, D434, D436. 0x07 is unmapped again as in dc6012e. make equiv vs gold dc6012e: induct PROVEN + bmc 40 PASS with RX-only ties (u_link.erx_we = 0, u_erx en/loop/rxg/rxb/sw/ns/ki/und/drop/d at reset).
- Result rtl-v2 ab5abb0 (gds 48230954600, LibreLane 3.1.0rc1): slow setup +2.059 ns at 20 ns (rtl-freeze dc6012e on dev8: +1.752), typ 6.194, fast 6.045, hold 0.601/0.283/0.104, slew/cap 0, KLayout DRC 0, antenna 0, utilization 41.1 %, precheck PASS.

### D439

2026-12-10

- Gate-level "got X" lockstep divergences are a simulation artefact, not an RTL bug; no RTL change.
- Local gl-all on rtl-v2 ab5abb0 (gds 48230954600 netlist, range-read): 159/161, X in test_eth_r3_mii_tx (cycle 64149) and test_ctrl_tgt_two_engines (cycle 70101); both pass on the rtl-freeze dc6012e netlist, but src-identical commit 0c7382c showed the same class (I2C-target tests, test_dbg_r2_swd_host_to_dp), so it depends on the mapping.
- Trace: X enters at power-up from X-initialised state that silicon has as random 0/1 (PDK flop UDP state, SRAM model read register `dr_r` before its first read), e.g. engine 1 R1 X from cycle 3, then mapped mux logic holds R1[4] at X through a defined write (`shr R1, S`, ISS R1 = 0x42) and `cmp` makes Z X.
- Random power-up check (seeded): GL with every flop, the SRAM array and `dr_r` random: 32/32 pass (both tests x 8 seeds, SWD x 4, the 6 other I2C-target tests x 2), no X ever appears; with flops random but `dr_r` X, seed 4 still fails with X only (never a defined mismatch).
- RTL Verilator --x-initial unique, +verilator+rand+reset+2: 104/104 (11 I2C + MII + SWD tests x 8 seeds).
- No register is read before written in any outcome-changing way, so no reset added (area and equiv unchanged).

### D440

2026-12-10

- Review fixes on rtl-v2, no src/ change. scripts/equiv.py: the tie-survival check matches both RTLIL wire forms (yosys 0.33 `wire $pub@N  # \name`, newer `wire width W \name`) and prints how many ties it proved (10 of 11; `u_link.erx_we` is optimised away).
  - host/eth.py erx_recv: RDMEM in chunks of at most 256 words (one-byte length field, rings with SW ≥ 258); a TRUNC frame with L within the slot can only come from an underrun, whose written length is unknown, so it returns (status, None) instead of a tail of stale words (slot-end TRUNC still returns the first 2(SW − 1) bytes).
- Link formal a_erx (ERX strobes = WRREG 0x20/0x21/0x22/0x24, one-hot, data, refused write → error notice) discharges the eth_rx one-hot assumption; link mutants fd_bad_silent re-anchored, erx_bad_silent and erx_addr_swap added (39/39 caught).
- ISS EthRx skips its reset while already idle. src/config.json: the stale duplicate DESIGN_REPAIR_MAX_WIRE_LENGTH 500 (D082 block) removed, 200 (D436) applies as before; the D082 comment points to D436; GDS re-run on rtl-v2 e5fdadb (gds 48488557905) matches ab5abb0: slow setup +2.059 ns, typ 6.194, fast 6.045, hold 0.601/0.283/0.104, slew/cap 0, DRC 0, antenna 0, utilization 41.1 %, precheck and CI GL pass.

### D441

2026-12-10

- Gate-level simulation starts from random power-up state by default (test-only, no src/ change): test/Makefile (GATES=yes, GL_RAND ?= 1) builds the cell library with the PDK UDP ihp_dff_r replaced by test/gl_rand.v jspe_gl_dff_r (same pins, 0/1 behaviour as the UDP, X-pessimistic on an X clock or reset), and the vendored SRAM model fills its array and read register `dr_r`;
  - every value comes from one $random stream in tb.v seeded by +JSPE_SEED (a fresh random seed per make run unless `JSPE_SEED=<n>` is given), printed at time 0.
- Reason: the models' X power-up is not what silicon does (random 0/1), and with mapping-dependent mux X pessimism it gave lockstep "got X" divergences that are not design bugs (D439: random power-up GL 32/32, RTL random init 104/104).
- The build fails if the netlist has a latch or set flop the rewrite does not cover.
- GL_RAND=0 keeps the PDK X power-up (X-propagation check).
- Rejected: forcing state from cocotb (UDP state cannot be deposited), editing the PDK copy (CI's gl_test uses the action's PDK).

### D442

2026-12-08

- (D421 on main before the rtl-v2 merge) Flexibility trial (A5, docs/FLEXIBILITY_TRIAL.md): 25-protocol pool, 5 drawn with drand quicknet round 34901812 (2026-12-17 12:00 UTC) by sw/trial/draw.py, fixed bar per protocol, 72 h, no redraws.
- Rejected: choosing the protocols ourselves (proves nothing about unseen ones).

### D443

2026-12-08

- (D422 on main before the rtl-v2 merge) Margin framework (A3, docs/spec/margin_design.md): ISS shmoo with the derived and assembler-proven boundaries overlaid, program constant patched in a copy.
- Rejected: adding sweep options to the shipped programs (changes what is being measured).

### D444

2026-12-10

- Gate 2 freeze points: annotated tag rtl-freeze-g1 = dc6012e (the freeze before Gate 2, gds 47765044466, D370), pushed; tag rtl-freeze moves to the Gate 2 PR head (src/ = e5fdadb, gds 48488557905, D438-D441) right before that PR merges, so freeze.yaml passes on the merge push. full.yaml default netlist 47765044466 -> 48488557905.
- Equivalence gold stays dc6012e (D429).
- Rejected: reusing the name rtl-freeze-v1 (a local tag on pre-squash history, never pushed); a SHA file for the guard in place of the tag (D419).

### D445

2026-12-10

- CI push triggers of docs, gds, test and verify list `branches: ['**']` next to their path filters, so a tag push (rtl-freeze-g1, the Gate 2 rtl-freeze move) starts no run: path filters do not apply to tags, and the rtl-freeze-g1 push started gds, verify and test on dc6012e (cancelled). full (dispatch/schedule), interop and freeze (branch main) had no tag trigger.
- Rejected: `tags-ignore: ['**']` (same effect; the branch filter states what runs).

### D446

2026-12-14

- gds.yaml `gl_test` in 6 shards (`GL_SHARD=k/6`, `make gl-all J=4`, each test its own sim, 150 min per shard) plus `gl_summary`, which fails unless every shard succeeded and prints the merged counts.
- Every test runs, the D274 skips included: gl_all.py picks each test with COCOTB_TEST_FILTER and cocotb runs a test picked that way despite `skip=` (first run, 4 shards: 165 pass, 0 fail, 0 skip in 46-73 min per shard, against 104 pass / 61 skip in the old job); random power-up (D441); iverilog from the pinned OSS CAD Suite (D281) as in full.yaml.
- Reason: the single TT `gl_test` job took 3-3.6 h and on slow runners reached GitHub's 6 h job limit (gds#74 cancelled after 6 h with 102 tests reported); 6 shards leave room for a runner ~1.8x slower (as on gds#74).
- Rejected: one job with a longer timeout (6 h is the ceiling for hosted runners); restoring the skips (they pass, and full.yaml runs them anyway).

### D447

2026-12-15

- Ultrareview of PR #15: the equiv tie check of D440 was vacuous (it ran `sat -prove` on gate.il after `connect -set` had already cut each tied net's driver, so it compared a constant with itself; the "10 of 11 proven" of D440 proved nothing) and is removed.
- The ties of formal/equiv_ties.txt are discharged in the block instead: fv_eth_rx a_quiet (with no host register write since reset, cfg, ERXB, ERXS, ki, RXUND, RXDROP and d are at their reset values; k-induction, cover c_quiet), mutants rst_drop and rst_rxb added.
- `u_link.erx_we` = 0 stays the condition of the claim (no WRREG to 0x20-0x24; link a_erx says exactly which writes raise it).
- Rejected: `sat -tempinduct` on a netlist with only the strobe tie (the block proof covers the same and runs in make formal / CI).

### D448

2026-12-15

- Ultrareview of PR #15, host side, no src/: host/eth.py erx_recv reads a slot in RDMEMs of (200 // B - 3) // 2 words while any engine runs, 256 otherwise, as load() does (HOSTIF 8, D088; a 126-byte slot was one 63-word read that held H_TX ~20 000 clk at B = 16). eth_tx.s header: 31 words at 40 MHz (was 24; FBUF already reserved 32).

### D449

2026-12-15

- Host rule for TRUNC frames (ultrareview finding on PR #15, user choice): an underrun in a frame longer than the slot gives the same status word as a slot-end TRUNC, and RXUND is sticky without a frame index, so a TRUNC frame's data are kept only if L > 2(SW − 1) and RXUND reads 0 after its status word (eth_rx.md 4, HOSTIF ERXST);
  - host/eth.py erx_recv returns (status, None) otherwise and leaves RXUND for the caller to clear at a quiet point (ERXCMD 2, which also clears RXDROP).
- Sound: an underrun sets RXUND before its frame's status write.
- Rejected: clearing RXUND in erx_recv (a later underran frame in the same window could return stale words); a status bit per frame (src/ is frozen).

### D450

2026-12-15

- Gate 2 done: rtl-v2 (10BASE-T RX, 50 MHz) merged into main as 0171235 (PR #15, merge commit, final head 2387fee; src/ = e5fdadb = 451bfdc).
- Tag rtl-freeze moved to 2387fee before the merge (no CI on the tag push, D445); rtl-freeze-g1 = dc6012e keeps the old point (D444).
- GDS run 49389605957 on 451bfdc: setup slack +2.059 / 6.194 / 6.045 ns (slow / typ / fast), hold 0.601 / 0.283 / 0.104 ns, slew/cap 0, DRC/LVS/antenna clean, precheck pass; gate level 167/167 there (6-shard gl_test, D446) and 167/167 x 3 random power-up seeds in full run 48608906344; freeze guard green on 0171235.

## D451 to D500

### D451

2026-12-15

- RX -> Linux ARP interop (docs/spec/arp_tap_design.md): TAP bridge in a cocotb RTL test, host = host/eth.py (new arp_answer, etx_send), TX = eth_tx.s at 40 MHz; the CI job raises tap0's kernel ARP retry timer because the RTL + ISS bench needs seconds per exchange.
- No RTL, 0 cells.
- Rejected: a userspace test client as the Linux end in CI (kept only for local runs without sudo)

### D452

2026-12-15

- verify.yaml swtest timeout 120 -> 150 min: on slow runners the not-slow pytest takes ~2 h (run 49528396266: 3 491 passed in 7 194 s, then cancelled at the 120-min limit; usual 81 min).
- CI only, no src/.
- Rejected: sharding swtest (more jobs and runner time for the same tests)

### D453

2026-12-16

- A8 power from activity (docs/17_power.md, power.yaml): three gate-level windows (idle, UART + SPI busy, Ethernet RX) dumped at cell pins into OpenSTA of the sign-off image on the Gate 2 netlist + SPEF, slow and typical corners.
- Typical 10.78 / 11.32 / 8.76 mW (RX at 40 MHz) against the flow's 10.86; the job fails if the no-activity run differs from the flow by more than 1 % or fewer than 99 % of the pins have activity.
- No src/ change.
- Rejected: SAIF (no Icarus writer), net-level VCD (OpenSTA matches pins: 43 of 102 866 annotated), SDF-timed activity (glitches; hours per window).

### D454

2026-12-16

- A7 gate-level simulation with the slow-corner SDF (docs/SDF_SIM.md, sdf.yaml, scripts/sdf_prep.py, test/sdf_check.v): Icarus applies INTERCONNECT and IOPATH delays but ignores every TIMINGCHECK, so setup, hold and pulse width are checked by separate modules generated from the same SDF; directed cases of known delay run before each test. 10 runs (reset, SRAM, UART, SPI, I2C, CAN, Ethernet RX), 0 violations.
- Bench rules under SDF: inputs change 4 ns after the clock edge (the SDC input delay), the clock starts after 40 ns so the first edge does not load X into the random power-up state, a register that captures X after 150 ns fails the job.
- No src/ change.
- Rejected: the whole suite (0.1 to 1.5 h per test), the typical and fast corners (STA covers them), Verilator (no SDF).

### D455

2026-12-16

- Post-route netlist = RTL (docs/NETLIST_EQUIV.md, scripts/neteq.py, neteq.yaml): one combinational proof per output and register with ABC cec, registers paired by name, SRAM macro black-boxed, clock pins traced; the four state machines yosys re-encoded are paired by the synthesis log's code table, kept as an induction hypothesis and established by reset in a second proof.
- Full proof closes (2 691 + 18 functions), so nothing is partitioned to simulation; 20 of 20 netlist mutants fail.
- No src/ change.
- Rejected: eqy and yosys equiv_make / equiv_induct (pair by name only, so the re-encoded state machines would need hand-written gold-side recoding; cec closes in seconds).

### D456

2026-12-16

- CI takes iverilog / vvp from the pinned, cached OSS CAD Suite (D281) in every workflow: the composite action .github/actions/oss-cad now also puts a small iverilog / vvp shim on PATH (the suite's vvp on system libraries, as the Makefile's build/ivl), test.yaml, full.yaml and interop.yaml drop `apt-get install iverilog`, and verify.yaml's own copy of the download steps becomes the action.
- Reason: test run on e932d79 failed with a 403 from the apt mirror.
- Left on apt, with 5 tries: linux-tools / usbutils and iputils-arping / libcap2-bin in interop.yaml (not in the suite, must match the runner's kernel).
- Rejected: caching .deb files (a second pin to maintain).

### D457

2026-12-16

- Ethernet Pmod design note (docs/ETHERNET_PMOD.md): LVC125 buffer + 15 Ω per gate + 1:1 MagJack, TLV3501 with an offset window; added 1 kΩ pull-downs on TXP / TXN because eth_tx.s releases both pins when idle (10 kΩ would stretch a 100 ns link pulse to about 360 ns).
- Docs only, no src/ change.
- Rejected: driving both pins low from the program (one engine pin drives both through the inverted bind)

### D458

2026-12-16

- docs/images/floorplan.jpeg = the labelled layout render of GDS run 49389605957 (read from its `gds_render` artifact), replacing the block diagram that still carried an old project name.
- Rejected: the flow's own 1000 x 412 render (cells not readable)

### D459

2026-12-16

- withdrawn: FPGA work moved to tag archive/fpga-v1 (D557)

### D460

2026-12-16

- withdrawn: FPGA work moved to tag archive/fpga-v1 (D557)

### D461

2026-12-16

- withdrawn: FPGA work moved to tag archive/fpga-v1 (D557)

### D462

2026-12-16

- ARCHITECTURE section 2: one SVG of the data paths (docs/images/architecture.svg, plain text boxes and lines, editable by hand) with 15 numbered steps and a module map (lines, purpose); colour plus line style per path kind, so it reads without colour.
- The text diagram with signal names and register addresses stays below it, folded.
- Rejected: a bitmap; Mermaid (no control over alignment or arrow numbers)

### D463

2026-12-16

- sw/tests/test_header_words.py: the word count in every program header (default build and the `OPTION = value: N` builds) equals the assembler, after dht_dev, swim and lin_resp were found stale (comments only).
- Trial pool ids are skipped: no new gate on the trial the night before the draw.
- Counted with the post-freeze tests (D538).
- Rejected: generating the headers from the assembler

### D464

2026-12-16

- withdrawn: FPGA work moved to tag archive/fpga-v1 (D557)

### D465

2026-12-17

- docs/DEMO_BOARD.md + host/examples/tt_demoboard/cleo_uart_echo.py (UART0 partner on GPIO18 / 33).
- Two board faults found by reading MicroPython and the pico-sdk, fixed in the scripts:
- (1) `machine.freq(f)` leaves the UART clock at 48 MHz, so the link is 4 % off at 50 MHz and 0.26 % at 40 MHz: `machine.freq(f, f)` in eth_arp.py and host/coldstart.py;
- (2) uart.py, bridge.py and manchester.py put a PIO input on GPIO33 / 36 without `PIO.gpio_base`, which fails with no exception: `gpio_base(Pin(16))` added. fake_rp2.py models both, so the tests fail on the old scripts.
- Rejected: all examples at 50 MHz (48 MHz is exact without the call); a UART0 partner in uart.py (its image and pin map stay as documented).
- Not run on a board

### D466

2026-12-17 06:19 UTC, before the draw (12:00 UTC)

- Trial template fix: `level(t)` in sw/trial/template/iss.py.txt and ref.py.txt returned 1 before the first edge, but a pad is low until the program drives it; it now returns 0, so a protocol that idles low is not misread.
- Checked in sw/tests/test_trial_template.py with a pad that stays low.
- Rules, pool and draw unchanged; no protocol is known yet

### D467

2026-12-17

- cleo_uart_echo.py sends the STOP and the RST of a load with the UART's flow control off (queued data first, 200 ms limit): with CTS on, a reload while the selected stream is full never gets through, and STOP alone is not enough, because H_RDY stays high until RST empties the FIFO.
- The script itself resets the chip before its one load, so only a second `load()` met this.
- Tested on the simulator with H_RDY = 1

### D468

2026-12-17

- host/jspe.py fixes, found by review, no src/ change.
- (1) `Link.load()` runs with the UART's CTS off from the first byte to RUN: H_RDY of a full stream held back its RDREG, RST and, when the full stream belongs to an engine that is not reloaded, every later command.
- CTS is switched by UARTCR.CTSEN, not by `UART.init()`: init resets the PL011, so the reply to a command sent with CTS off was lost (rejected: sending the RDREG through the old `cmd_noflow`).
- (2) PIO ring: CHAIN_TO = own channel means no chaining on the RP2350, so the DMA stopped after 2^28 - 1 bytes (about 3.6 min at full rate); now TRANS_COUNT mode TRIGGER_SELF; the test model had the same mistake and is corrected.
- (3) The .bin structure is checked before anything is sent; address / length checks; bounded waits; late replies and stream bytes before any SEL are dropped.
- Simulated, not run on a board.

### D469

2026-12-17

- Checks that could pass without checking, found by review.
- `make lint` returns an error on any Verilator warning or error (it always returned 0). test.yaml also runs for docs/spec/programs/, host/ and scenarios/, which the system tests assemble and import.
  - fresh_clone_check.sh looks at the newest run of each workflow on main, started by hand too, and compares info.yaml with rtl-freeze as well as src/.
  - test/sdf_check.v: for data going to X or Z the setup / hold limit was 0.0 (`?:` with an X condition on reals), so it was never checked; now the longer limit, with four directed cases.
  - uart_md.s and swim.s name their lowest clock in an `.assert`; assembled images unchanged at 47 valid settings.

### D470

2026-12-18

- uart_md.s: the `.assume armed` value is 0 below BIT 47, so a clock too slow for the baud rate ends in the BIT assert's message (the assembler checks `.assume` in its first pass and `.assert` only in the second); images identical at 6528 settings. test_spi ST4/ST5: noise pulses end at least 1 clk before CS falls, so sigrok's `spi` no longer counts their last edge as bit 0 (SPI 182/182, sigrok 352/362, no bench-model failure left)
- Rejected: an `.assert` before the `.assume` alone (never reached: first pass); an assembler change (frozen during the trial)
- Cost: 0 cells
- Affects: UART multidrop, SPI target tests

### D471

2026-12-18

- Differential Manchester (matrix 12.8, after the trial draw; not drawn, no pool protocol touched): dman_tx.s 15 words (start bit, then `loop { p0 <- out ; p0 <- t }` with `diff` + `inv` and `apull`: the frame is the bytes that arrive back to back, 3 bits of silence after it)
  - and dman_rx.s 28 words (psi5_rx.s clock recovery on middle edges, `diff` sampling of the first half of the next bit; the one silent sample after the last bit marks a clean end, R2 = 1 at a byte boundary; after a clean end the next edge starts a frame, after an error 1.5 bit of quiet first).
- Reference: independent line model / decoder in f12_models.py; RTL Z7, Z8 also at gate level
- Rejected: a length byte before each frame (per-byte bookkeeping: HALF >= 26 instead of 7); a quiet wait after every frame (frames 3.25 bit apart, dman_tx.s leaves 3)
- Cost: 0 cells
- Affects: Differential Manchester

### D472

2026-12-18

- SMPTE LTC (matrix 12.9, after the trial draw; not drawn): ltc_tx.s 6 words (biphase mark, `loop { p0 <- t ; p0 <- out }` with `diff` + `apull`; the host builds whole 80-bit frames, sync word included)
  - and ltc_rx.s 21 words (psi5_rx.s clock recovery on bit-start edges, tock 3/4 bit samples the second half, `diff` + `inv`; sync search by `cmp S, R2` on a 16-bit window, 4 x 16 bits pushed per frame, sync checked after them; a missing edge needs no hunt because the next edge is always a bit start).
- Layout of SMPTE 12M from memory; independent model in f12_models.py; RTL Z9, Z10 also at gate level
- Rejected: sync search on the host (byte alignment lost on the link); a 12-ones run detector (sync is the only run of 12, but the 16-bit compare also checks the 0 1 after it)
- Cost: 0 cells
- Affects: SMPTE LTC

### D473

2026-12-18

- S/PDIF receive (matrix 12.10, after the trial draw; not drawn): spdif_rx.s 38 words.
- Timer hard-synced at every edge with period 1 UI, so every UI has a tock; search = a change, 2 (or 3: a free-running tock just after the first edge after silence) UIs without one, a change; then the type from UIs 4..7 and one `diff` + `inv` sample per slot (second half against second half), 4 bytes per subframe; preamble UIs 0..3 checked every subframe.
- A subframe counts once the next preamble passed (the host holds one); parity and channel status on the host. 48 kHz at 50 MHz: the search loop answers a tock up to 4 clk late, so the first lock after a quiet line can be a frame late (ISS: 2 of 96 starts), never a wrong subframe kept
- Rejected: sampling both halves of each slot (shifts twice the bits, the host would pair them); checking the preamble on the host only (the chip could not find the lock again)
- Cost: 0 cells
- Affects: S/PDIF receive

### D474

2026-12-18

- Formal gaps closed without touching src/ (review batch 2: REF-01, REF-02, REF-03).
  - eth_rx: a_stat checks the status word against harness reference counters (bits in the byte, saturating byte count, CRC residue at the last byte boundary, a_cnt ties them to the RTL), a_ki_next the slot pointer step.
  - top: the host-leg mux between the cut link, RX and feeder (a_hport_one / prio / mux) under the feeder's and link's proven contracts (feed a_host, link a_mem) as assumptions.
  - link: a_rpword checks the SYNC / RDREG reply word against a register map written from HOSTIF 5 (0 for write-only and unlisted).
  - 225 -> 232 properties, 319 -> 329 covers; 16 mutants aimed at the new properties (eth_rx 6, link 5, top 5), all caught: 327/332, the same 5 equivalents
- Rejected: a_stat as a copy of the RTL `status` expression (would prove nothing about len / CRC); proving the mux with real blocks (state explosion)
- Cost: 0 cells
- Affects: 10BASE-T RX, host link

### D475

2026-12-18

- CI in parallel, same tests (runs: test 50268099720, verify 50268105999). test.yaml: `make test-par`, each system test its own simulation, 4 shards x 4 jobs, no waveform file (94 -> 16 min for the workflow); verify.yaml: pytest in 4 shards, xdist worksteal (66-84 -> 33 min), `make formal-all` with one job server for all blocks (10-12 -> 9 min); `make unit-all` 4 blocks at a time (17 -> 15 min, jspe_engine alone is 14).
- Summary jobs fail if a test of the files or of the pytest collection did not run. test_rnd is left out there: sw/tests/test_rnd.py hides test/test_rnd.py, so the serial run never ran it either; full.yaml does (`make rnd-rtl`). interop.yaml runs only for the files it uses.
- The PDK steps are one action, .github/actions/ihp-pdk: ciel runs only on a cache miss, and the enabled version is checked
- Rejected: more shards (the engine block test sets the time); renaming test_rnd now
- Cost: 0 cells
- Affects: none (CI)

### D476

2026-12-18

- scripts/gl_all.py (OPT-03): each simulation imports only its own test module (`COCOTB_TEST_MODULES=<m>`), the longest tests start first, and `GL_SHARD` gives each test to the lightest shard, by gate-level seconds measured in gds run 50288910338 (70 tests listed, 187 s for the others); gds.yaml `gl_test` in 8 shards instead of 6.
- Measured: the longest shard 46 min instead of 51 (gds run 50362275545, 187/187); the rest of the spread, 21 to 46 min, is the speed of the runners.
- The same code shards test.yaml. sw/jspe_lint.py (SBG-06): `apull` marks S as written at the end of a word, not after its first bit; CC0 / CC1 that select tock need C written before the timer runs, as `@tock` did (guards `@c0` / `@c1` and watchers; only if the table depends on tock).
- Negative tests in sw/tests/test_lint_gaps.py (apart from the headline count).
- Rejected: a hook in the ISS for the reload (at a word end every bit of S has been shifted anyway)

### D477

2026-12-18

- withdrawn: FPGA work moved to tag archive/fpga-v1 (D557)

### D478

2026-12-19

- Ultrareview of the host, script and CI changes since sign-off (PR #82), 5 findings, all confirmed and fixed; no src/ change.
- (1) host/scenario_board.py: when queued host data never drains, `op_noflow` still raises (D259, data is never dropped), but the runner now prints a FAIL, releases the pads through the chip reset and gives a verdict.
- (2) host/jspe.py counts commands and replies: a reply that timed out is waited for (at most `timeout_ms`) before the next command, where one poll could miss it and return the old value.
- (3) `make rnd-rtl` and `make cov` print their summary after a failed run; a run without a results file counts as a failure (rejected: `|| true`, which hides a crash). (4, 5) cleo_uart_echo.py imports host/jspe.py: its own copy of the loader had missed D468, so a reload could lose bytes from the chip.
- Simulated, not run on a board

### D479

2026-12-20

- Artwork preview (user): Metal4 artwork in the empty right part of the die, kept only as the picture docs/images/art_preview.jpeg (1280 x 528, quality 65, 103 kB, so that all images stay under the limits of D535; the 2.3 MB PNG is removed).
- Basic Metal4 checks only, no sign-off DRC; the scripts that made the picture were removed on the same day.
- The submitted GDS, src/ and info.yaml do not change.
- Rejected: art in the submitted GDS (breaks the freeze)

### D480

2026-12-20

- Final-review code and CI items. gds.yaml no longer starts on a change of the workflow file itself: the sign-off run is started by hand on the final commit, and gl_summary now fails when a test of the files did not run (as test.yaml does).
  - freeze.yaml also checks info.yaml and runs on pull requests that touch src/ or info.yaml. fresh_clone_check.sh wants freeze and gds green on HEAD itself.
  - doc_lint checks image sizes, table columns, heading links and the random-test and property counts; its NEW_TESTS is the number of tests newer than the shared counts line and goes back to 0 with it.
- `Link.send` raises ValueError for an engine that is not 0-3: ESC + any other code is a command.
- Rejected: a gds run per workflow edit (1 h 40 min, says nothing about the final commit).

### D500

2026-12-08

- Family 12 (docs/spec/programs/f12_design.md): IRIG-B, PSI5, S.BUS, SpaceWire, quad SPI read, ARP / UDP, USB full speed probe.
- Differential Manchester, SMPTE LTC and S/PDIF receive held until after the 2026-12-17 draw (biphase mark is a pool line code); pool protocols not touched.
- Rejected: building them now.

## D501 to D550

### D501

2026-12-08

- IRIG-B: one host byte per element (width in tenths), fields built on the host.
- Rejected: BCD encoding on the chip (words; the host has a second to do it).

### D502

2026-12-08

- PSI5: parity and CRC-3 on the host, program takes any NBITS.
- Rejected: CRC on the chip (the shared LFSR has one user; frames are at most 28 data bits).

### D503

2026-12-08

- S.BUS: presets of uart_tx.s / uart_gap.s plus a host layer.
- Rejected: a new program.

### D504

2026-12-08

- SpaceWire: D in follow mode and S toggled by one engine from the same shifter, host packs parity and Nulls, RX = raw bits with the clock D xor S.
- Rejected: an external XOR gate for the strobe; two engines in lockstep.

### D505

2026-12-08

- Quad SPI: 6Bh only; spi_hd.s `DUAL=1` clocks and samples IO1, qspi_smp.s adds three one-line samplers (one shifter tap per engine).
- Rejected: EBh (address on 4 driven lines); one engine for 4 lines (one bit per instruction).

### D506

2026-12-08

- Ethernet ARP / UDP: host layer only.
- Rejected: building headers or checksums on the chip.

### D507

2026-12-08

- USB full speed not built: 14 clk per bit to encode on the chip, 5 to receive, 4 available; 50 MHz cannot place 12 Mbit/s edges within the jitter limit (sw/tests/test_f12_usbfs.py).
- Rejected: a transmit-only replay program (no receive, no handshake: not a USB device).

### D508

2026-12-08

- irig_tx.s width loop and qspi_smp.s flag poll got one guard per round so the assembler's bound covers them (T6).
- Rejected: exempting them from the sweep.

### D520

2026-12-08

- CAN margin (docs/MARGIN.md): theoretical boundary and assembler bound only, no predicted pass region; the can2b.s clock-offset claim narrowed to the frames its test uses (mixed frames fail from -1.25 %).
- Rejected: a model tuned until every predicted point passed (it would restate the program, not predict it); changing can2b.s (not part of this task).

### D521

2026-12-08

- can2b.s plain SJW build: after the first early resynchronisation of a frame the receiver watches for the next edge at the end of each field, before processing it (closes the D520 gap at the default sample point; +34 words, flag G5).
- Cost: a first early edge on a field start waits for the next edge (test_can2b states it).
- TRIPLE, FD and default-map builds unchanged (loop delay / minimum BIT got worse with it).
- Rejected: always watching at the field end; correcting only early edges there; lowering the test tolerances globally.

### D522

2026-12-08

- .devcontainer/ (A12): Ubuntu 24.04 devcontainer base, system iverilog / verilator / sigrok-cli, OSS CAD Suite pinned as in verify.yaml (D281) and appended to PATH, .venv in a named volume so a host .venv is not overwritten.
- Checked by config only (JSON, shell syntax, pin against the release digest, package names); the image was not built.
- Rejected: prepending the suite to PATH (its tools would replace the system simulator the tests use).

### D523

2026-12-08

- Flexibility trial: run checklist, results template and PROTOCOL_MATRIX section 12 (one row per pool id) added before the draw; pool, rules, pass criteria and draw.py unchanged.

### D524

2026-12-08

- can2b.s (fixes D521): after an early edge the receiver ignored every later field-start edge, so a slow arbitration winner behind a fast loser was lost.
- It now skips only the edge the field-end watch consumed (flag G3 = G_MAJ, unused without TRIPLE; +3 words).
- Cost: a field-start edge that arrives during the field processing is read as late (<= SJW, 4 bits; offsets measured: -2.0..+2.0 % long-run frames, -2.125..+2.75 % mixed).
- Tests: test_sjw_arbitration_fast_loser_slow_winner, test_sjw_early_edge_then_slow_sender (both fail on the D521 program).
- Found with them, older than D521: the most-stuffed 8-byte frame passes only -1.25..+1.5 % (test_sjw_max_stuff_clock_offset).
- Rejected: testing the bus level at the field start (still fails both new tests); a fixed SJW/2 or SJW/3 correction for that edge (fails them and loses fast-side margin).

### D525

2026-12-08

- Allowed exceptions to the light-file-type rule: .devcontainer/Dockerfile and devcontainer.json (D522; the format is fixed by the tool) and docs/images/margin_*.svg (generated by `make margin`, D443).
- Rejected: bitmaps (binary, no diffs) or no plot.

### D526

2026-12-10

- A4 interop: jtag_tap.s option MEM=1 (default 0, image unchanged) adds IR MADR/MDAT over the 16-bit DR so a JTAG host (OpenOCD) reads and writes Cleo SRAM; needed by JTAG only, no hardware, 0 cells.
- Rejected: an ADIv5 JTAG-DP program (35-bit DPACC/APACC, far larger); memory only over SWD.
- OpenOCD reaches the RTL sim through its remote_bitbang adapter (test/interop_openocd.py), RTL == ISS every clock.

### D527

2026-12-10

- swd_dp.s implements ADIv5 overrun detection (ORUNDETECT, STICKYORUN, ORUNERRCLR, data phase after WAIT / FAULT): OpenOCD sets ORUNDETECT and always clocks the data phase, so a WAIT desynchronised the DP and the session failed.
- Program only, 0 cells.
- Rejected: requiring the host to answer within the debugger's idle cycles.

### D528

2026-12-10

- full.yaml runs gate level with random power-up on fixed seeds 1, 2, 3 (D441) and once with X start-up (GL_RAND=0); the X job is reported in the summary and LOG_INDEX but does not fail the run (10 known pessimism cases).
- Rejected: dropping the X job (hides it) or letting it keep every weekly run red.

### D529

2026-12-14

- A5 readiness: sw/trial/new_protocol.py writes the per-protocol work folder (program, design note, ISS test with a partner model, RTL lockstep test, sigrok case or reference decoder) from sw/trial/template/ and refuses a pool id before the draw (D421); a UART stub carries every step of the run checklist, tested end to end (ISS, RTL, gate level, sigrok) on a non-pool id and in sw/tests/test_trial_template.py.
- `make gl-fetch` reads the netlist by range requests (scripts/gl_netlist.py), not the whole artifact.
- Rejected: stubs committed per pool id (D421).

### D530

2026-12-15

- Gate 2 figures and numbers (docs only, no src/ change): info.md sign-off from GDS run 49389605957 (metrics.json read by range requests; same numbers as 48488557905, same `src/`);
  - full.yaml default netlist = 49389605957 (src/ checked equal to tag rtl-freeze with `git diff`);
  - the Ethernet RX block added to the three block diagrams (02_architecture.md, spec/arch.md as text, floorplan.jpeg as an added strip drawn with ImageMagick, noted in README and AI_USAGE);
  - the floorplan was not redrawn from scratch because no drawing tool or source file exists in the repository.
- Affects: docs only
- Rejected: reviewing every figure again

### D531

2026-12-15

- Docs after the ARP-over-TAP merge (no src/ change): the README claims Ethernet 10BASE-T RX and TX in simulation with the INTEROP and CI links (it said not supported);
  - all current-state citations move from the earlier Gate 2 run 48488557905 and the pre-Gate 2 run 47765044466 to 49389605957 (same `src/`, 41.1 %, setup 2.059 ns, 0 slew/cap);
  - the IR-drop hand estimate is kept at its 10.0 mW inputs and scaled x 1.086 to the 10.86 mW of the Gate 2 run;
  - docs/images/ethernet_concept.jpeg (MAC + RMII PHY chip) replaced by docs/images/ethernet.jpeg (MAC + digital PHY on the chip, analog parts on the Pmod), drawn with ImageMagick because no source file exists
- Rejected: keeping the RMII drawing as 'concept'; removing the figure
- Cost: docs only
- Affects: Ethernet, README, INTERFACING

### D532

2026-12-16

- FILELIST/ (docs only): one folder per ASIC flow step, renumbered without the DFT / UPF / synth-vs-CTS LEC steps; links into the repo, artifact paths of GDS run 49389605957, small text reports copied by range reads (~0.9 MB); GDS / DEF / ODB / SPEF not copied.
- Rejected: copying src/ (second source of truth)

### D533

2026-12-16

- docs/ai/LLM_FAILURES.md: the 25 most significant LLM failures (18 Claude Code + 7 planner), one category each, evidence per row; candidates extracted from the session logs by script.
- Rejected: an exhaustive list; citing commits from before the 11-20 history squash

### D534

2026-12-16

- FILELIST/ folder names and order follow our team's ASIC-flow template, renumbered; each step maps every template file to a link, a CI artifact path or a reason; no folder for RTL-vs-synth LEC, DFT, ATPG, post-DFT STA, synth-vs-CTS LEC.
- Rejected: empty folders for steps not run

### D535

2026-12-16

- docs/images JPEGs re-encoded at quality 80, same pixel size (floorplan 477 -> 250 kB, ethernet 244 -> 146 kB): all images now 821 kB, under the TT limits (each < 512 kB, together < 1 MB).
- Rejected: shrinking the pixel size or removing margin plots

### D536

2026-12-16

- FILELIST/ renamed to files/ (supersedes the layout of D532 / D534): one table per step (file, what it is, repo copy or direct link, size); text files <= 2 MB copied, including small PDK files; liberty, full cell LEF, layout binaries and files over 2 MB linked (PDK at commit e73adb4, run 49389605957 artifacts).
- Gate-level results as one extracted report, not 170 XML files.
- Rejected: link-only pages (artifacts expire 2027-03-14)

### D537

2026-12-16

- Reader docs name only tags that exist on GitHub (signoff-v1, rtl-freeze-g1, rtl-freeze), defined once in README section 8; the 18 Nov freeze is referred to by date (local tag rtl-freeze-v1 was never pushed).
- Verbatim records (this log, the prompt list, LLM_FAILURES) keep the old name.
- The no-protocol-hardware claim now names the 10BASE-T receive block and the feeder.
- Rejected: renaming rtl-freeze-v1 to rtl-freeze-g1 in rows dated before g1

### D538

2026-12-16

- doc_lint headline test counts stay as frozen: trial tests (`test_trial_<pool id>`) and the tests listed in POST_FREEZE are counted and printed apart.
- Rejected: editing the headline numbers during the trial (docs frozen) or skipping the count check

### D539

2026-12-16

- Host examples need no extra board: can.py uses two RP2350 PIO state machines as the second CAN node (ACK + one frame), eth_arp.py reads its own request back through ERXCFG loop (LOOP = 0: Ethernet Pmod, ARP reply).
- Rejected: external CAN adapter or network as the default

### D540

2026-12-17

- .devcontainer/Dockerfile (supersedes the PATH part of D522; audit BUG-09): no apt iverilog, so nothing shadows the suite's iverilog 13+ (PDK flops need `$setuphold`, Makefile line 35); iverilog / vvp shims (suite vvp binary on system libraries, as .github/actions/oss-cad and the Makefile's build/ivl) first on PATH, then the suite (yosys, sby, verilator, openocd), then the system; openocd added for `make interop`.
- Rejected: the bare suite first (its vvp wrapper swaps in its own Python and breaks cocotb).
- Image still not built.

### D541

2026-12-17

- A5 trial result (docs/FLEXIBILITY_TRIAL.md): tdm, em4100, qi, maple PASS; lpc FAIL on criterion 5 only, because sigrok `lpc` reads neither I/O writes nor wait states.
- The own reference decoder reads both cycles but does not change the verdict (rule of criterion 5).
- Rejected: changing the decoder, or the row, after the draw.
- No hardware block, instruction or assembler change

### D542

2026-12-18

- test/test_eth_rx.py appends sw/tests to sys.path instead of putting it first (ultrareview of PR #64): first, it made every later test/ module with a twin in sw/tests load the pytest file, so the 3 RND2 tests of test/test_rnd.py never ran in `make test` or CI (only `make rnd-rtl`), and the trial modules needed to stand first.
- Now `make test` and CI run them, one seed each (~1 min); test.yaml's "no test lost" counts test_rnd. test_rnd skips at gate level also with GL_ALL=1 (full.yaml), as before in effect; seeds at RTL stay in `make rnd-rtl`.
- Rejected: renaming modules (breaks links and logs)

### D543

2026-12-19

- Headline counts are the totals of the CI runs, trial and later tests included (supersedes the split of D538): README, VERIFICATION, WRITEUP and FLEXIBILITY_TRIAL share one "Counts as of `<commit>`" line with the run ids; doc_lint checks that the four lines are equal and match the collected tests and formal results.
- Sign-off runs on branches stay cited, with branch and commit in LOG_INDEX.
- Rejected: keeping 176 / 3 562 beside 191 / 4 044 (two counts for one run)

### D544

2026-12-20

- Host helpers (tm_write, ssi_read, sd_clocks, sd_read, sd_write, over-long ir_stream marks) raise ValueError for counts the programs would wrap to 65536; programs unchanged because the trial and sign-off evidence is for this code.
- An assembler check for two LFSR users or code above `MEM_DATA` is left for after submission.
- Rejected: a zero test in each program (words, and a rerun of its evidence)

### D545

2026-12-20

- docs/images/floorplan.jpeg = a capture of the Tiny Tapeout GDS viewer, border trimmed, quality 40 to keep all images under 1 MB (supersedes D458).
- The published `tinytapeout.oas` (gds run 50584068298) is byte-identical to the one of run 49389605957, so the caption names that run.
- Rejected: keeping the labelled render (the reader cannot open the same view)

### D546

2026-12-21

- Art preview removed from README, 21 Dec: docs/images/art_preview.jpeg deleted with its README embed, caption and image credits (README, docs/20_ai_usage.md); D479 stays as history.
- The layout picture (D545) and the GDS viewer link stay.
- Rejected: deleting D479

### D547

2026-12-21

- `make struct`: yosys `check -assert` plus `select -assert-none` on latch cells after `proc; flatten`, SRAM (macro as blackbox) and flop builds; in `make check` and the verify workflow's formal job. 10_verification.md 2 and VERIF_PLAN cited yosys `check -assert` but nothing ran it; both builds pass, and a planted latch and loop fail.
- No src/ change.
- Rejected: dropping the claim (it holds)

### D548

2026-12-21

- Numbered flow diagrams live in top-level diagrams/, not docs/: the TT template counts images in docs/ (each < 512 kB, together < 1 MB, D535) and only 9 kB is left.
- Exception to the CLAUDE.md light file types, for diagrams/ only: generated .svg (light + dark) are committed; 2x PNGs go to diagrams/build/ (gitignored) published in a separate gallery repo.
- Generator diagrams/gen (Python, Pillow, Inter font, rsvg-convert); how-to in .claude/skills/numbered-flow-diagram.
- Rejected: docs/diagrams (image limit), committed PNGs (24 MB)

### D549

2026-12-22

- Judge review of the README (PR #95): one baseline, the final runs on 50c9b86 (gds 50610213595, sdf 50610217136, neteq 50610219945, power 50610223642, verify 50610209062, test 50610226424), in the shared Counts line, LOG_INDEX, VERIFICATION 4, SDF_SIM, POWER, NETLIST_EQUIV, WRITEUP and info.md; older runs kept as history. sdf, neteq and power read the Gate 2 netlist (run 49389605957, same `src/`), and the docs say so.
- README detail moved, not deleted: parts per protocol to INTERFACING 5, modes to ISA_REFERENCE 11, the change table to AI_USAGE 5; 7.2 links each family into PROGRAMS_BY_PROTOCOL (new fam-* anchors).
- Rejected: re-citing the newer confirmation runs

### D550

2026-12-22

- README 5.2 rewritten as an ISA card in the style of the RV32I summary: scripts/isa_card.py generates the formats figure (diagrams/isa/, light + dark, outside docs/ for the D535 image limit), docs/ISA_CARD.md (all 67 instructions by opcode, guards, registers, modes, notation), docs/03_isa_card.pdf (one landscape page, reportlab, DejaVu fonts because reportlab cannot embed Inter's CFF fonts) and the README 5.2 block between markers, all from isa.yaml.
- Bits, opcodes, fields, flags and enums come from isa.yaml; short descriptions are per-mnemonic text in the script, which fails if one is missing or left over.
- `--check` (make check, docs workflow) compares the text outputs byte for byte and finds a hash of them in the PDF's keywords, so CI needs no reportlab.
- Exception to the light file types for docs/03_isa_card.pdf (user request).
- Rejected: hand-written tables (drift from isa.yaml), comparing PDF bytes (reportlab versions differ)

## D551 and later

### D551

2026-12-22

- External audit, review fixes (no src/, info.yaml or Criterion 6 file): README review of an outside tool's edits (PR #97: only checked rows kept); WRITEUP ARP rows -> run 49995903953;
  - DIAGRAMS.md table cells escape `|` in diagrams/gen/package.py (the SVG text keeps the plain `|`);
  - diagrams/gen/dg.py finds Inter in INTER_DIR, /usr/share/fonts/opentype/inter/, ~/.local/share/fonts/[inter/], else DejaVu Sans with a warning (output byte-identical when Inter is found); diagrams/gen/runs.py on the 50c9b86 runs;
  - doc_lint DOCS + diagrams/*.md, docs/history/README.md, docs/ai/prompt-list/prompts.md, src_hardcaml/README.md, CLAUDE.md; NETLIST_EQUIV gate-level count 191/191 on 50c9b86.
- Wording on the 1-word prefetch and jump folding stays (in the RTL, D018, D025); D438 removed only the pfm mode.
- Rejected: escaping in protocols.py (would draw a backslash in the SVG); linting .claude/, sw/trial/template/ and the other history docs (tool configs, a template with placeholders, dated records).
- Why: the audit found a split table row and a dead path that doc_lint did not read.
- Cost 0 cells, no protocol affected

### D552

2026-12-22

- Review of c92ac3c (docs only): README quick start runs `make formal B=arb T="prove cover"` (both tasks, summary printed, formal/RESULTS.md untouched, so the tree stays clean);
  - snapshot table captioned "As of 50c9b86, src/ = tag rtl-freeze", power and netlist-equivalence rows marked Gate 2 netlist, process name sourced to gds.yaml;
  - the Counts line stays as it is (doc_lint needs it equal in the four COUNT_DOCS, and FLEXIBILITY_TRIAL cites the final runs only there); test/README 191 in 32 files, test-par needs .venv, log locations;
  - LOG_INDEX hardcaml run 50610249968 (50c9b86, manual dispatch).

### D553

2026-12-22

- Gource video of the whole JS-PE history (2x speed, 20 s, usernames hidden) lives in cleo-gallery (video/cleo_history.mp4 + 480 px GIF, section #history); README section 1 shows the GIF from the gallery URL and links the section; no video file in JS-PE.

### D554

2026-12-22

- Beamer walkthrough of Cleo (docs/slides/cleo.tex, TikZ figures in docs/slides/fig/, numbers only from docs/slides/facts.md with file:line sources, PDF committed as docs/slides/cleo.pdf); README links it under the gallery link; README stage 13 now names the pfm mode as removed and the 1-word prefetch as kept (D018/D025); the "65 logged judgement calls" count is not on the slides because 22_decisions.md does not reproduce it.

### D555

2026-12-22

- Count of our team's logged decisions: 66 over D001–D554 by the docs/20_ai_usage.md section 2 rule (three marker phrases, minus D273, D294, D438; recount command given there), 65 at cab1038 before D550; README, AI_USAGE, WRITEUP and slide 33 now say 66 (corrects D554: the rule does reproduce the old count; the 55 recount had dropped one phrase).
- README 9.1 names `make formal B=<block>` without T as the run that updates formal/RESULTS.md.
- Review of c92ac3c items: already fixed on main by D552; the shared Counts line stays whole because doc_lint requires it equal in four docs.

### D556

2026-12-22

- doc_lint check_decisions recounts our team's logged decisions with the docs/20_ai_usage.md section 2 rule (three marker phrases, minus D273, D294, D438, over the whole 22_decisions.md) and fails if README, AI_USAGE (4 places), WRITEUP, facts.md F252, docs/slides/cleo.tex or the committed cleo.pdf (its text streams read with zlib, as CI has no pdftotext) give another number or lose the sentence; AI_USAGE 2 no longer ties the count to D554 or to a row total.
- A new row with one of the phrases now fails doc_lint until the docs and the slide PDF are updated.

### D557

2026-12-23

- FPGA port and board results removed from main to be redone; archived under tag archive/fpga-v1 (user request).
- Withdrawn rows: D459, D460, D461, D464, D477.
- No src/ or info.yaml change; program table 131 -> 130 rows, diagrams 60 -> 59, slides 46 -> 45.
- The decision count of AI_USAGE section 2 goes from 66 to 65 (D459 and D460 out, this row in).

### D558

2026-12-23

- READMEs name no commit id, CI run id or PR number in their text: runs are plain links (`[gds run](URL)`), dates and the tag `rtl-freeze` say which design.
- The ids stay in docs/10_verification.md, 01_writeup.md, FLEXIBILITY_TRIAL.md and 24_log_index.md. doc_lint: no "as of `<commit>`" stamp wanted in README.md, its "Counts as of" line must equal the other three with the ids taken out, and an id in any README is a finding.

### D559

2026-12-23

- Labelled layout diagrams/layout/layout_map.png (one PNG, outside docs/ for the D535 limit): scripts/layout_map.py reads the final DEF of gds run 50610213595 (range read), takes a cell's block from the hierarchical name of the net it drives (2 570 of 2 573 flip-flops; the other 3 by their host-link fan-in) and gives the anonymous cells to blocks by a weighted vote over shared nets; test with 10 % of the flip-flops hidden: 249 of 257 in the right block.
- Background = docs/images/floorplan.jpeg, registered to the die by the 44 Metal4 stripes, the cell row pitch and the SRAM edges (largest error 1.96 µm).
- Region = 20 µm tiles, each to the block with the most cells; pieces under 5 tiles join their neighbour; LFSR, feeder, arbiter and flags form one region; the empty area on the right is one region "Filler and decap cells" (36 of 33 016 placed logic cells are strays in it).
- Architecture diagram diagrams/01_concepts/architecture.*.svg drawn from the instances in src/ (diagrams/gen/arch.py) replaces docs/images/architecture.svg (D462), which is deleted.
- Exception to the light file types: this PNG.
- Rejected: rectangles per block (blocks interleave); smooth outlines with number badges (first version, hard to read); numpy / matplotlib (Pillow is enough)

### D560

2026-12-23

- README top: section 1 is now "Cleo: a programmable protocol emulator ASIC" (old anchor #1-summary kept); one table links gallery, GDS viewer, challenge and slides, and the same links elsewhere in the README are gone, the history GIF of D553 too (it stays in the gallery).
- README names its CI runs in words (final sign-off run, gate-level run); doc_lint compares the "Counts as of" lines by numbers and run links, not by link text.
- New diagram diagrams/03_protocols/ethernet_10baset.*.svg (diagrams/gen/ethernet.py) replaces docs/images/ethernet.jpeg, which is deleted: transmit is a program, the four jspe_eth_* modules are receive only, jspe_feed is generic (spw_tx.s uses it too).
- Rejected: keeping the bitmap (no numbered steps, no dark version)

### D561

2026-12-23

- README 7.4: pin table by header (INPUT, BIDIR, OUTPUT) under a drawing of the demo board's three Pmod headers (diagrams/layout/pmod_pins.*.svg, diagrams/gen/pinout.py; not counted as a flow diagram).
- Pin to bit from the pad nets of J14 (ui_in), J15 (uio), J16 (uo_out) in TinyTapeout/tt-demo-pcb at babd080: 1-4 = bits 0-3, 7-10 = bits 4-7, 5 and 11 GND, 6 and 12 3.3 V.
- Protocol defaults from pins.md and the program headers. docs/info.md links to the table.
- Rejected: the table in info.md (24 rows of pins in its hardware section, a second copy to maintain)

### D562

2026-12-24

- README links Tiny Tapeout's GDS Explorer on the published tinytapeout.oas, with four steps for Cleo; the address is viewer?file=...&pdk=... (the site's root ignores file).
- Checked in headless Chrome: 326 644 transistors extracted, ena and rst_n at 1 with Auto Clock give uo_out = 0x10 (H_TX idle high, H_RDY 0).
- README 4.6 is a tree printed by scripts/repo_tree.py from git ls-files, one comment per line; a tracked file without a line is an error, and doc_lint compares the README with it.
- PROGRAMS_BY_PROTOCOL family count corrected: UART 22 rows (was 23), total 130, as its table has.
- Rejected: a tree with every file (over 1 000 lines)

### D563

2026-12-24

- docs/scenarios/scenarios.csv: one row per scenario (303) for the cycle, power and waveform runs.
- Every row of PROGRAMS_BY_PROTOCOL has at least one (column program_rows); mode axes are varied one at a time from the program's default at values the tests use, not crossed; every image assembles.
- Brackets in the options column = set by the host or a pad move, not -D.
- Left out: what the programs do not do (DShot telemetry, SENT slow channel, UART-to-SPI bridge MISO, FD frames sent by the chip)

### D564

2026-12-24

- Cycle counts per scenario (docs/spec/cycles_design.md): scripts/cycles.py records the ISS while an existing test or test helper runs, after checking that the booted image equals the scenario's image byte for byte; loading is measured apart through the host-link model with the real image.
- Rejected: a second set of bus partners for the counts (about 100 programs, unchecked)

### D565

2026-12-24

- docs/CYCLES.md from docs/scenarios/cycles.csv (1 208 measures) and loading.csv (293 images at 3 link speeds), both ISS.
- Test cases that no test file has are in scripts/scn_calls.py, outside test/ and sw/tests, so the documented test counts stay.
- `make cycles-rtl` steps RTL and ISS with the same inputs for five scenarios (20 measures, equal) and measures the reset on the RTL.
- Corrected in scenarios.csv: updi-225k lacked BRKU=22 (uart_hd.s header), the smallest load is ws2812.s (83 bytes), not dshot.s.
- Rejected: ranges from stress cases; comparing the RTL with a recording of another stimulus

### D566

2026-12-24

- Power per scenario (docs/spec/power_matrix_design.md): the ISS runs a scenario's test with program and host bytes over the host link, the netlist gets the same inputs and must give the same 24 outputs on every clock; three corners from one VCD. 286 scenarios share 54 workloads by measured activity, the eight farthest members are run too, so the error of the sharing is in docs/17_power.md.
- Rejected: one gate-level run per scenario (CI time), RTL activity (no cell pins), assumed toggle rates; one CI workflow, no src/ change

### D567

2026-12-24

- One CRC/LFSR user per chip in every scenario: scripts/scn_load.py finds the users in the built words and refuses an image with two (`scn_load.py check` builds all 303).
- One was affected: modbus-rtu, uart_frm.s and uart_gap.s in loop-back, sent CRC 05 97 instead of C5 CD; it is now the sender alone (GAP=1751, the 1.75 ms rule), checked against the CRC-16 of the tests. uart-gap-modbus now receives whole frames with CRC (it had cut-off ones), profibus sends an SD2 telegram and a slave answers (it had Modbus bytes).
- Cycles, activity, workload groups (56) and power are new for these.
- Rejected: a build option that lets two users take turns

### D568

2026-12-24

- `make check` stays green after `new_protocol.py --dry <name>`: doc_lint leaves a reader's own protocols out of its test counts, that is `test_trial_<name>` files with a program and a name outside the trial pool, and the test_header_words case of that program.
- Pool ids and test files without a program still count
- Rejected: telling readers to expect a red check
- Reason: the first command after the template should not fail
- Cost: 0 cells
- Affects: any new protocol

### D570

2026-12-24

- The organisers' two use cases have their own tests: sw/tests/test_usecases.py (ISS, 14), test/test_usecases.py (RTL, 2), device models in sw/tests/usecase_models.py, scenarios/i2c_sensor_stretch.yaml with a new `i2c_ctrl` partner in host/scenario.py (reads a register N times, measures the extra SCL low of each read).
- No program, assembler, ISS or RTL change.
- Found: a load does not touch pads the new image does not name, so a second program on the same engine also drives the old program's pads.
- Host rule for a reload: STOP all, then WRREG the old pads: uo_out[0] and CS parked high (0x5C: pin 0 of unused engine 3, inverted), the others 0.
- A UART image loaded later still gives its device one break (uo_out[0] low during the load).
- Host rule now automatic: D571.

### D571

2026-12-24

- host/jspe.py load() takes the program before it off the pins (HOSTIF 6): STOP all engines, uio pads released, uo_out pads that idle high held by a pin at 0 of an engine the new image does not use (pad inverted), SLOTMAP and SIG as after reset, RST of the engines the image does not name.
- The idle level is read from the image's .init words, so no table is needed. keep=True keeps the engines the image does not name running (D088).
- Cause of the break on a second UART load: the image writes PAD en = 0 before .init and a uo_out pad with en = 0 is 0; load() now leaves that write out for a held pad, so the line goes from the held 1 to the program's idle 1 in one clock.
- Left for 12_limits.md, as it would need RTL: 0 from reset to the first load, and images on all four engines. uio pads are released, not parked: the new program may use the pin as an input, so CS needs a pull-up.
- A fresh chip gets the same bytes as before (loading.csv unchanged).
- The RTL test drives the unchanged jspe.py through cocotb's bridge / resume.

### D572

2026-12-24

- External parts: one data file (diagrams/gen/parts.py) gives the README 4.4 and INTERFACING 5 table, 37 schematics (schemdraw) and 39 wiring guides (own isometric drawing, board outline and headers from tt-demo-pcb at babd080); diagrams/gen/check.py compares every drawn pin with README 7.4.
- Shop links and stock numbers removed from the docs.
- README 7.4 gained the rows of the protocols that need parts.
- Values only where pins.md, INTERFACING.md or a program header states them; else the part is named without a value.
- Rejected: hand-drawn pictures (pins drift from the docs), vendor photos

### D573

2026-12-24

- Three SPICE questions, extra (diagrams/schematics/spice/): I2C rise time (4.7 kΩ meets 300 ns up to about 75 pF, 2.2 kΩ up to about 160 pF), 10BASE-T level (2.45 V typical, corners 1.88 and 2.86 V outside 2.2 to 2.8 V, as in ETHERNET_PMOD section 3), WS2812 level (3.3 V is below 0.7 x 5 V). ngspice is not a repo dependency: the plots are committed and gen/check.py does not rerun them

### D574

2026-12-24

- Annotated tag `submission-v1` = 6fdf0da is the version to judge, with a GitHub release; `src/` and `info.yaml` equal rtl-freeze.
- Final set on it, all green: gds 51531819193 (gate level 193/193, precheck), sdf 51531825346 (10/10), neteq 51531831098, power 51531837112, test 51531811787, verify 51531811624.
- The TT action had moved to LibreLane 3.1.0 (from 3.1.0rc1, same PDK): setup 2.061 / 6.195 / 6.046 ns, hold 0.601 / 0.283 / 0.102 ns (slow / typ / fast), against 2.059 / 6.194 / 6.045 and 0.601 / 0.283 / 0.104 in the runs the docs cite. sdf, neteq and power read the Gate 2 netlist.
- Rejected: re-stamping the docs with the new numbers before the tag (needs another final set)

### D575

2026-12-25

- Polish round after an outside audit, no `src/`, assembler, simulator or ISA change.
- `.deadline` scope stated: 44 of 112 programs carry 118 checks, 60 of the other 68 are in the arming sweep.
- Power workloads: 55 scenario workloads (+1 load workload, 8 check runs). diagrams/gen/check.py reads the committed files with the standard library alone and runs in make check and the docs workflow; `--regen` draws everything again. doc_lint: every run id under docs/ has a line in 24_log_index.md, two more local-only file names, the test counts of info.md.
- Four workflows get `contents: read` and time limits.
- Rejected: the check for two CRC users in the assembler (toolchain frozen; the limit stays stated); running the diagram generator in CI (needs the Inter font and schemdraw)

### D576

2026-12-25

- Hardcaml copy proven equal to `src/` (PR #118): scripts/hardcaml_equiv.sh compares all 19 modules in both memory builds with Yosys and ABC, registers paired one to one, induction plus a miter from zero; 57 of 57 planted errors found; three system tests pass on the generated top (hardcaml run 51658051646).
- The SRAM macro is a black box, and the layout is still built from `src/`.
- Every text that said "not simulated, not checked for equivalence" now states this.
- Rejected: only a bounded check (no claim beyond its depth); running every system test on the copy (the proof covers all inputs)

### D577

2026-12-25

- README trimmed from 1 060 to 426 lines, judge-first, in 8 sections.
- Moved: ISA encoding tables to ISA_CARD.md; deliverables, file tree and tools to REPO_MAP.md (new; repo_tree.py and doc_lint follow); external parts and pins to INTERFACING.md (check of the drawn pins follows); cycle tables to CYCLES.md; cells per block to 02_architecture.md; GDS Explorer steps and board hardware to DEMO_BOARD.md; strengths and limitations to 12_limits.md; method details to 10_verification.md; stage timeline to 20_ai_usage.md.
- One scorecard and one verification table stay; the "Counts as of" line is unchanged.
- Old anchors that other files used still work.
- Rejected: deleting instead of moving; a README without the protocol tables (they are what is judged first)

### D578

2026-12-25

- Slides removed; the README and docs/ are the presentation. docs/slides/ (cleo.tex, cleo.pdf, facts.md, fig/) is deleted with its README link, its line in the file tree and the slide part of the doc_lint decision count; D554 and D556 stay as the record.
- Rejected: keeping the PDF without its checks (its numbers would go stale)

### D579

2026-12-25

- No em dash (U+2014) in tracked files: replaced by a colon, comma, semicolon, parentheses or full stop, a lone one in a table cell by "-"; doc_lint fails on a new one, except in the frozen files (NO_DASH_CHECK).
- En dashes stay in number ranges. files/README.md lists every tracked file of the step folders (contents, size), written by scripts/files_index.py from a table of name patterns; `--check` runs in make check and the docs workflow and fails on a file without a description.
- Rejected: descriptions by hand in the README (they would miss new files)

### D580

2026-12-25

- docs/ has a few complete pages instead of many small ones; text, tables, figures and links moved, none dropped.
- New file <- old files: PROTOCOLS <- PROTOCOL_MATRIX, PROGRAMS_BY_PROTOCOL, PROGRAMS, CAPABILITY, FLEXIBILITY_TRIAL; WAVEFORMS <- new; WIRING <- INTERFACING, ETHERNET_PMOD; ARCHITECTURE <- ARCHITECTURE, DESIGN_RATIONALE, HOST_INTERFACE (chip side);
  - ISA <- ISA_REFERENCE, ISA_CARD; SOFTWARE <- new; host side of HOST_INTERFACE; VERIFICATION <- VERIFICATION, COVERAGE, MUTATION, NETLIST_EQUIV, SDF_SIM, SIGROK, INTEROP, MARGIN; IMPLEMENTATION <- new; tools table of REPO_MAP; POWER <- POWER, IR_DROP;
  - TIMING <- new; CYCLES; AREA <- new; cell tables of ARCHITECTURE; AI_USAGE <- AI_USAGE, ai/LLM_FAILURES, ai/PROMPTING_GUIDE; APPLICATIONS <- new; applications part of CAPABILITY; GETTING_STARTED <- new; DEMO_BOARD;
  - README.md <- deliverables and file tree of REPO_MAP.
- Unchanged: DECISIONS, LOG_INDEX, LIMITS, WRITEUP, info.md, spec/, history/, trial_logs/, scenarios/, images/.
- Older rows here and in history/ keep the old names.
- Generated parts sit between markers (scripts/mdblock.py). doc_lint now checks every relative link and #anchor of every tracked .md file. scripts/ai_tokens.py adds tokens per terminal and model, totals only, from 2026-11-21 on (the older local logs are gone; the table of 20 Nov stays).
- Rejected: redirect stubs under the old names (they would keep the small files)

### D581

2026-12-25

- README rewritten as the entry page: what the chip does, its three strongest points with conditions and what is untested, protocols, verification and LLM use in short bullets; then team and submission table, contents, links, file tree, power / timing / area, deliverables, reproduce.
- Detail stays in the pages of D580; the paragraph on what was designed in moved to PROTOCOLS 8, the brief to WRITEUP, the glossary to ARCHITECTURE 15.
- The judged version is named as tag submission-v2, its date was open until the release of 28 December 2026. doc_lint: README count patterns follow the new text, the submission table may show the commit of a tag. fresh_clone_check.sh runs every sh block of the README.
- Rejected: keeping the method and design-choice tables in the README (they are in VERIFICATION 2 and ARCHITECTURE 11)

### D582

2026-12-25

- README and docs say "our team" for the people behind the project, without names outside the Team section; the links row and the sentences about the manufacturing run are gone, and so are remarks about designs from outside.
- The rule that counts our decisions is the same, only the wording it looks for changed
- Rejected: keep the earlier wording
- Reason: one voice in all pages, and only statements about this project
- Cost: text, doc_lint
- Affects: docs

### D583

2026-12-25

- AI_USAGE is one short page: who did what, how the results were checked, one token table for the whole project, the failure log as one table. scripts/ai_tokens.py adds the snapshot of 14 to 20 Nov to the logs from 21 Nov; no session is in both
- Rejected: keep a table per interval and per stage
- Reason: a reader wants the total and the failures; the prompts stay in docs/ai/prompt-list
- Cost: text, 1 script
- Affects: docs

### D584

2026-12-25

- No Mermaid block in any tracked .md file, checked by doc_lint: each is replaced by a drawing of diagrams/ with a components table, or by a table alone.
- Two new drawings: demo_board_echo, eth_pmod
- Rejected: keep Mermaid next to the drawings
- Reason: one drawing style, light and dark, readable outside GitHub
- Cost: 2 drawings, doc_lint
- Affects: docs

### D585

2026-12-25

- README starts with the layout, the labelled layout and the architecture drawing; the repository structure lists only the top level, and scripts/repo_tree.py fails if a top-level folder or file has no line (changes D562)
- Rejected: the full tree
- Reason: the reader sees the chip first; each folder has its own index
- Cost: README, 1 script
- Affects: docs

### D586

2026-12-25

- template/ is the start-here guide: README.md from clone to board, protocol/ explains the files new_protocol.py copies, verification/ has skeletons for a bus model, an RTL test, a sigrok check and a property.
- It replaces docs/GETTING_STARTED.md; the board reference moved to WIRING 7. scripts/fresh_clone_check.sh runs its quick commands
- Rejected: keep the guide in docs/
- Reason: easy to find from the top level, and its commands cannot rot
- Cost: 3 pages, 1 script
- Affects: docs

### D587

2026-12-25

- docs/ai/prompt-list/prompts.md is the list of typed prompts, by day and time, written by scripts/prompt_list.py from the local session logs and the typing history; the earlier page was the intended sequence by phase, kept in git.
- Taken out before writing: personal data, names and notes we chose not to publish, private file names and quotes from them, dumps over 40 lines; the page counts each kind.
- The words are as typed, so doc_lint does not check its paths, run ids or em dashes, but fails on private text there.
- Rejected: a hand-made list (not complete, not repeatable)

### D588

2026-12-25

- Prompts that quote notes we chose not to publish, or deal with which days the token count covers, are left out of docs/ai/prompt-list/prompts.md whole (by content, so a new run does not bring them back).
- The page no longer calls itself every prompt and says how many are left out.
- Rejected: marks in their place

### D589

2026-12-25

- AI_USAGE has one token row per model over one period, 14 Nov to today, every day counted (changes D583).
- README names the start: 14 Nov 2026, when the repository was created and the first CI run started; main begins on 20 Nov because the history was squashed that day (D533). doc_lint compares every stated number of numbered diagrams with diagrams/DIAGRAMS.md
- Rejected: write that 14 to 20 Nov was planning only
- Reason: spec, simulator, RTL blocks and the first layouts date from that week
- Cost: text, 2 scripts
- Affects: docs

### D590

2026-12-25

- README review: plain sentences without bold lead-ins or slogans, in README, template/ and the docs intros; no notice line, the team table names the judged version; both layout pictures in 1.1, the architecture drawing at the end of 1;
  - protocols listed by class; section 1.5 is a table of who did what; viewer tips checked against the tools' source; top level as a `tree -L 1` code block from scripts/repo_tree.py; separate sections for running, licence, Tiny Tapeout terms and credits.
- No commands in README: they are in template/README.md, whose sections 3 and 4 now cover any existing protocol and its wiring.
- Headings stop at the third level and tables have no inline HTML; docs/19_waveforms.md has one row per signal
- Rejected: keep the quick start in README (two copies of the same commands)
- Reason: asked for by our team after reading the page

### D591

2026-12-25

- Every file and folder under docs/ has a lower-case name, README.md files excepted (38 files and docs/ai/prompt-list/); links, scripts, workflows and tests follow.
- Comments in src/jspe_link.v, sw/jspe_asm.py, sw/jspe_iss.py and docs/spec/isa.yaml keep the old names because those files are frozen; the prompt list and the CI logs in files/ keep them as records
- Rejected: redirect pages under the old names
- Reason: one naming rule, and links that work on file systems that ignore case

### D592

2026-12-25

- docs/spec/programs/README.md lists words, .bin bytes and load time of all 112 programs in the default build, written by scripts/program_sizes.py (`--check` in `make check` and the docs workflow).
- The time is counted from the bytes that load() of host/jspe.py moves both ways, at 16 and 4 clocks per bit
- Rejected: times typed by hand; only the simulator's figures of docs/15_timing.md, which cover scenarios and not every default build
- Reason: the table follows the assembler and the loader

### D593

2026-12-25

- Dockerfile at the root: Ubuntu 24.04 by digest, apt packages by version from Ubuntu's snapshot archive of one day (the normal archive drops a version when an update comes), Python packages from requirements.lock with hashes, OSS CAD Suite 2026-11-30 by SHA-256 from tools/oss-cad-suite.lock (the release CI uses since D456; it has x64 and arm64 builds).
- The image holds the tools, not the repository.
- Any user id can work in it, and its Python environment stands in for .venv (CLEO_VENV in the Makefile), so a mounted clone gets no files of the image.
- Simulator in it: Ubuntu's Icarus 12; gate level keeps the suite's Icarus through build/ivl.
- Replaces .devcontainer/Dockerfile (D522, D540)
- Rejected: the devcontainers base image (more in it, not pinned); one image per platform; a named user made at start by a root entrypoint
- Reason: same tools on Linux, macOS and Windows
- Cost: no cells
- Affects: docs

### D594

2026-12-25

- Routes to a workspace in template/README.md section 1: Codespaces, Docker on Linux, macOS and Windows, dev container, native Ubuntu.
- A route is called tested only with a passing CI job or a recorded run by hand.
- The workspace workflow takes the commands out of the page and runs them (scripts/guide_steps.sh), on native x86-64 and ARM64 machines; scripts/workspace_check.sh is the one check for all routes. ghcr.io/notcleo/cleo:latest moves only when every job passes, from main; until main has an image, from the pull request that adds it
- Rejected: commands typed a second time in the workflow (the page and the test drift apart); emulated ARM (slow, and not what a reader has)
- Reason: a reader outside the team can follow it
- Cost: no cells
- Affects: docs

### D595

2026-12-26

- All folders of diagrams/ have a number: 06_schematics, 07_wiring, 08_isa and 09_layout replace schematics, wiring, isa and layout. diagrams/README.md replaces DIAGRAMS.md: a table per folder with files and gallery link, the program index, the steps; run.py writes it, check.py compares it with the files and refuses a normal space between a number and its unit in a table.
- PLAN.md is now a list in docs/25_misc.md; its program index is diagrams/gen/program_index.txt. diagrams/template/ has seven scripts to start a drawing from, run by the docs workflow.
- Older rows of this log keep the old paths
- Rejected: redirect pages under the old names; the templates in `make check`, which would need Pillow and schemdraw in every workspace

### D596

2026-12-26

- README title "Cleo: Semper Mutans, Semper Idem", an intro of three sentences, a code block of three real instructions in 1.1, and a tip box after 1.3 that points to template/README.md.
- Results and verification are bullets of one line
- Rejected: one paragraph per topic as before, which hid the way to run the chip

### D597

2026-12-26

- Guides for formal/, scenarios/ and scripts/, and a new test/README.md: what the folder is for, then a table with every file. doc_lint fails if a tracked file has no entry or a test count differs.
- The READMEs of files/ keep only what a reader needs
- Rejected: a list per file type without a check, which goes stale

### D598

2026-12-26

- No table cell can wrap between a number and its unit: U+00A0, written by scripts/mdblock.py in every generator and by `mdblock.py --write` in the other pages; doc_lint refuses a normal space there.
- Reference tables of docs/ with long cells stay wide
- Rejected: HTML tables with nowrap, which cannot be edited as text

### D599

2026-12-26

- docs/info.md has the sections of a Tiny Tapeout project page (Introduction, How it works, How to test, External hardware, IO), and the README has a table that points to them.
- The IO table has the pin names of info.yaml; doc_lint compares them
- Rejected: the pins only in docs/18_wiring.md, away from the datasheet

### D600

2026-12-26

- docs/25_misc.md holds which run a number or file came from, older layout runs, notes on the trial and the origin of the files/ copies.
- The line "Counts as of" (D543) is only there.
- Long paragraphs in README, template/, docs/*.md and the folder READMEs are bullets.
- The rules of the flexibility trial keep their wording
- Rejected: run ids and history in the reading pages

### D601

2026-12-26

- One requirements.txt at the root with every Python package and its version; requirements.lock is made from it. test/requirements.txt is the line `-r ../requirements.txt`, because the Tiny Tapeout gate-level action reads that path. diagrams/gen/requirements.txt is gone. rp2040-pio-emulator needs a newer pytest than our tests and stays in its own environment
- Rejected: one file per folder, installed separately

### D602

2026-12-27

- The ISA page starts with the reasons for the instruction set, says how bytes and bits are ordered, and ends with a tutorial of three programs and a table of 27 common mistakes. scripts/tutorial_check.py takes the programs out of the page, runs them on the ISS and compares the printed output, in `make check` and the docs workflow.
- Tables of the pages touched fit about 110 characters: scripts/mdblock.py breaks long cells with `<br>` and joins numbers and units.
- Rejected: programs that are only text (they go stale); HTML tables with nowrap
- Reason: a reader outside the team can write a program from the page alone
- Cost: 0 cells
- Affects: docs

### D603

2026-12-27

- docs/03_isa_card.pdf is a reference card of two landscape pages, grouped by instruction format, with bit fields, opcodes, guards, registers and directives.
- Sentences that name the generator of a page are gone; the markers in comments stay.
- Rejected: one long table on several pages
- Reason: fits on one sheet, both sides
- Cost: 0 cells
- Affects: docs

### D604

2026-12-27

- The architecture page explains why the engines are not pipelined: one memory port feeds four engines, one word is prefetched and `jmp` is folded already (D018, D025), and the longest path ends at the SRAM.
- Rejected: leaving it to D438, which covers only the removed prefetcher
- Reason: a common question of readers
- Cost: 0 cells
- Affects: docs

### D605

2026-12-27

- The timing page explains 16, 8 and 4 clocks per bit on the host link: sampling, the switch after reset, baud rates and the error budget.
- The limits were checked on the ISS 0.1 % inside and outside.
- Rejected: numbers from the formula alone
- Reason: the link is the first thing a new host has to get right
- Cost: 0 cells
- Affects: host link

### D606

2026-12-27

- The implementation page answers what we changed in the layout flow, shows the calculation behind the clock and rate of each kind of protocol, and lists how CI is split, cached and started.
- Rejected: a separate page for the calculations
- Reason: one place for questions about the build
- Cost: 0 cells
- Affects: docs

### D607

2026-12-27

- The power page says in plain words what a workload is, how activity becomes milliwatts, what is left out, and which script does what.
- Rejected: pointing to the design note only
- Reason: the figures cannot be judged without it
- Cost: 0 cells
- Affects: docs

### D608

2026-12-27

- The limits page answers three questions (no proof of programs, MBIST, the flip-flop memory) and rates every limit: fixable before 18 January 2027 or not, effort, frozen files.
- Nothing is fixed in this change.
- Rejected: fixing the quick ones at once
- Reason: the list is for our team to choose from
- Cost: 0 cells
- Affects: docs

### D609

2026-12-27

- This log has one section per decision instead of one long line.
- The change was made by a script that compared every entry word by word. doc_lint counts decisions per section now, with the same result.
- Rejected: one table (cells of up to 2 600 characters)
- Reason: readable on GitHub, and every entry has a link
- Cost: 0 cells
- Affects: docs

### D610

2026-12-27

- docs/21_story.md (51 steps in time order, with every step back) and docs/23_bugs.md (108 rows by cause: our team, Claude as coding agent, Claude in chat planning, tools, CI, public references).
- The failure log of 20_ai_usage.md stays and each of its IDs links to its row.
- README 1.7 has the short form
- Rejected: moving the failure log into 23_bugs.md (AI usage must stand alone), one long text without a table
- Reason: a reader sees the path and what each fault cost
- Cost: 0
- Affects: none

### D611

2026-12-27

- docs/ci/runs.csv holds every CI run (workflow, branch, commit, event, result, minutes, date); scripts/ci_stats.py writes the tables of 24_log_index.md and three SVG charts from it.
- `--fetch` is run by hand, `--check` is offline and in `make check`.
- Branches and workflows of removed work appear as "other" and "removed"
- Rejected: asking GitHub in CI (slow, and the log would change with each push), a chart library
- Reason: results of CI can be counted, not only cited
- Cost: 0
- Affects: none

### D612

2026-12-27

- Prompt list: a paste mark of the first days is filled with the planned prompt of the same place and the same number of lines, from the list in the git history, and says so under the prompt; a project command is followed by the text of its file on that day; a table shows the set-up of Claude Code
- Rejected: leaving the marks, filling them without a note
- Reason: the first prompts can be read
- Cost: 0
- Affects: none

### D613

2026-12-27

- 10_verification.md 19 and 20: the methods in the order they were added with the gap each closed, one table of all methods with coverage, the blind spots.
- README.md in docs, docs/scenarios, docs/spec, host, sw and tools, a longer one in scenarios; doc_lint refuses a tracked file there that its folder guide does not link
- Rejected: a second page for verification
- Reason: one place per question
- Cost: 0
- Affects: none

### D614

2026-12-27

- Scripts take folders, CPU count, PDK place, port and repository name from the machine they run on, not from ours.
- claude_logs.py finds our session logs from `git worktree list`; the log folders come from `--logs` or CLEO_CLAUDE_LOGS. prompt_list.py and ai_tokens.py refuse to write a list or a total that would shrink.
- `J` and every `-j` start from the number of CPUs; margin.py says when it stays at its cap of 12.
- power_sta.sh reads PDK_ROOT, the USB/IP attach test takes a free port, doc_lint and fresh_clone_check.sh work in a fork.
- The prompt list shows our working folder as `<workdir>` and extra working copies as `<worktree>`; pages no longer say which script wrote them.
- Rejected: one settings file for all scripts
- Reason: a fresh clone on another computer works without edits
- Cost: 0
- Affects: none

### D615

2026-12-27

- Every external circuit of docs/18_wiring.md has an LTspice schematic (.asc), an ngspice netlist (.cir) and a plot in diagrams/06_schematics/spice: 39 circuits for the 37 rows of the parts table, Ethernet has three.
- One source, diagrams/gen/spice_circuits.py: parts, hand formulas, limits and reasons. spice.py writes both files from it, reads them back, extracts the nets of the schematic from its wires and compares them with the netlist.
- Workflow spice.yaml runs every netlist and compares each value with its formula (one tolerance per value) and its limit. ngspice comes from apt with 5 tries, as it is not in the OSS CAD Suite.
- Generic models only; a Cleo pad is 3.3 V behind 100 Ω (0.4 V at 4 mA).
- Found by it: 2.2 kΩ meets the 120 ns of 1 MHz I2C only up to 64 pF, 1 kΩ up to 142 pF; RS-485 at 3.3 V needs a bias of 390 Ω; a PS/2 device with its own pull-up to 5 V lifts the pad to 3.84 V; the edges of USB low speed are faster than 75 ns.
- Rejected: schematics drawn by hand (two files per circuit to keep equal), vendor models (most may not be redistributed), LTspice in CI (no Linux version)
- Reason: a reader can open, change and run each circuit, and no value stands without its calculation
- Cost: 0, no chip change
- Affects: replaces the three plots of D573

### D616

2026-12-27

- workspace_check.sh has --quick (every part, but a small set of simulator and system tests) and --full (all of `make swtest`, the default and what CI runs). The guide names --quick first.
- Outside the image a tool passes with a minimum version: Python 3.11, Icarus 12, Verilator 5, Yosys 0. Inside the image the versions must be exact.
- Rejected: exact versions everywhere (a working own installation failed), only one mode
- Reason: a reader knows in about a minute if the installation works
- Cost: 0
- Affects: D593

### D617

2026-12-27

- doc_lint reads every tracked .md file; the dated pages in docs/history/ and .claude/ are read for links, em dashes and private names only.
- New checks: scenario workload counts against workloads.yaml, the number after a link to a test file against that file, link labels in the capitals of old file names, and the folder guides of docs/history, docs/trial_logs, host/examples and src_hardcaml.
- files_index.py writes and checks the size column of the 44 guides in files/.
- Found by them: four wrong test counts in 10_verification.md and two in 02_architecture.md.
- Rejected: a list of pages kept by hand
- Reason: a new page or a changed count cannot be missed
- Cost: 0
- Affects: D597, D598

### D618

2026-12-27

- scn_load.py check also refuses code at or above word 422 (MEM_DATA) when another program is loaded with it, for all scenario images. Programs that reach these words alone are named in 12_limits.md and memmap.md.
- Rejected: a check in the assembler (frozen)
- Reason: the fixed data words of other programs start there; an overlap gives wrong data and no error
- Cost: 0
- Affects: D209, D567

### D619

2026-12-27

- fresh_clone_check.sh runs `make check` and each index check by itself, and reads the newest run of every workflow, not of six.
- Rejected: a second list of checks beside `make check`
- Reason: a red workflow or an old table is seen before a release
- Cost: 0
- Affects: none

### D620

2026-12-27

- 10_verification.md: one table of all methods, in section 2. 14_implementation.md: the changes for Tiny Tapeout are section 5, their details sit in sections 3, 4 and 6. 02_architecture.md: one module table.
- Every page numbers all its H2 headings or none; the old anchors stay.
- README: a quick start under the tip box and eight milestones instead of a table. docs/README.md: three reading tracks.
- Rejected: a new page for the overview
- Reason: one place per fact; a reader with ten minutes has a path
- Cost: 0
- Affects: D581, D613

### D621

2026-12-27

- src_hardcaml/opam accepts dune from 3.11 to below 4.0 instead of one version.
- Rejected: no upper limit
- Reason: dune-project asks for 3.11, and an exact version clashes with other packages of a reader's switch
- Cost: 0
- Affects: none

### D622

2026-12-27

- The SPICE model of a Cleo pad comes from the pad cell of the Tiny Tapeout chip: 53 Ω typical, 82 Ω slow, 37 Ω fast. All 40 circuits run again, those with a pad at the typical and the slow corner. The value of D615 (100 Ω) was a guess.
- That chip uses the 30 mA cells for uo_out and uio (tt-multiplexer 7c96bba, ol2/tt_top/tt_ihp_wrapper.v; the netlist of its build of 2026-12-27 agrees). The resistance is the slope of the output transition over the load in the Liberty files, divided by 2.2.
- 10BASE-T: one SN74LVC1G17 per leg in front of the line driver, whose inputs allow 8 ns/V while the pull-down gives 23 ns/V. A second output stage with six gates per leg, 56 Ω 1 % and a 1 % regulator stays inside 2.2 to 2.8 V at every corner.
- USB low speed: a transceiver for a compliant device, with a program change. 47 Ω and 270 pF per line meet 75 to 300 ns by calculation with the 30 mA pad only; with 220 pF the falling edge of a fast pad would take 74 ns.
- PS/2: one BSS138 level shifter per line, always. LPC: 15 kΩ on LAD.
- I2C: 1 MHz with 1 kΩ up to 142 pF; 2.2 kΩ is for 400 kHz.
- Rejected: the 4 mA cell as a safe assumption (the source shows another cell, and the parts would be chosen for a pad that the chip does not have)
- Reason: limits and parts have to follow from the real pad
- Cost: 0, no chip change; two small parts on the Ethernet Pmod
- Affects: I2C, USB, PS/2, LPC, 10BASE-T; replaces the pad model of D615

### D623

2026-12-28

- README and template/README.md link the demo video on the gallery page. README section 8 names an issue form for a ready-made virtual machine: .github/ISSUE_TEMPLATE/vm_image_request.md.
- docs/18_wiring.md: the last twelve link labels in capitals are words now, and doc_lint checks this page like the others (D617).
- Rejected: a virtual machine image in the release (several GB, one per processor type, and the Docker image already holds every tool)
- Reason: a reader sees the chip at work first, and one without Docker has a way to ask
- Cost: 0
- Affects: D593, D617

### D624

2026-12-28

- Release submission-v2: every count and run link names the final set on one commit, `68f2f6f`. NEW_TESTS in doc_lint is 0.
- The copied reports in files/ come from the final gds run (LibreLane 3.1.0) instead of the sign-off run of 15 December. File names follow its step numbers.
- The sdf, neteq and power workflows still read the layout of 15 December. Its netlist equals the final one byte for byte; the slack differs by at most 0.002 ns, stated in 25_misc.md.
- The gds workflow runs again on the tagged commit. That commit changes documents, report copies, host scripts, tests and the Hardcaml package, not src/ or info.yaml.
- The team table in the README has one row, for submission-v2. submission-v1 stays as a tag and in 25_misc.md.
- Rejected: new links with the old report copies (the numbers and the files would not agree); a change of the three workflows (all power and delay figures measured again for a difference in the last digit)
- Reason: a reader finds one run per claim, and the files of that run beside it
- Cost: 0, no chip change
- Affects: D549, D574

### D625

2026-12-28

- Two reviews of the release candidate. Start-up order of the host examples: mode, project, reset, pins, then clock, as in cleo_uart_echo.py. A test checks the order in every script.
- The board export of a scenario names a square-wave pin with its bank ("uio4"), not with its bit alone: uio[4] used to become ui_in[4].
- The sigrok check also reads the warnings of spi and i2c and the error classes of usb_packet; any of them fails a case. Two USB packets carry a wrong CRC-16 on purpose: their tests mark them with the value sent, and the check then needs exactly that error line.
- The parts lists in info.md, pins.md, usb_hid.py and the program index have the values of parts.py (D622). hostif.md: send() selects the stream twice (D044), and the four RDREG at the start of a reload are named.
- The devcontainer and the README use the image tag submission-v2. The native route installs sigrok-cli and the build tools of tools/build.lock first, like the Dockerfile.
- src_hardcaml/ is an opam package (jspe_hardcaml.opam, public names), and CI installs it. Its equivalence script runs check -assert on both sides.
- The rules for names that the published prompt list leaves out are in a private file; the public script has only the generic ones (mail, key, phone, home path).
- Rejected: the tag latest for the submitted version (it moves with main)
- Reason: a reader who follows the submitted version gets the same tools and the same values on every page
- Cost: 0, no chip change
- Affects: D593, D622

### D626

2026-12-29

- README is an entry page of short parts: name, badges, two pictures, team and submission, introduction, architecture drawing, protocol classes and highest rates, one table of all pages with their gallery section, `cleo.sh`, folder tree, three small tables, licence, terms and credits. The write-up is one text to read from start to end, in the order why, what it makes possible, how to add a protocol, trial, flows, evidence, limits.
- Each table is in one file. Moved from the README: deliverables and folder guides to docs/README.md, tips for the layout viewers to 14_implementation.md 10, tips for the website to 19_waveforms.md 1. Moved from the write-up: prefetcher, floorplan and flow experiments to 25_misc.md.
- Dropped because another page has them: the results table (01_writeup.md), the use of LLMs (20_ai_usage.md), the dates (21_story.md), the datasheet sections (info.md), the interop, trial, sign-off and Ethernet receiver tables of the write-up (10_verification.md 15, 07_protocols.md 8, 15_timing.md, spec/eth_rx.md).
- The repository tree lists folders only. doc_lint: no run id as text in the write-up either, the runs that README links have a line in 24_log_index.md, and the figures of the three small tables must be on the pages they link.
- Rejected: a separate badge for the proofs (they are a job of the verify workflow, which has a badge); the README tables kept next to the pages they repeat
- Reason: a reader finds each topic from one table, and a number is corrected in one place
- Cost: README, write-up, 2 scripts, no chip change
- Affects: D581, D585, D590, D600

### D627

2026-12-29

- One entry point, `cleo.sh`, for every task of a user or a reviewer. Its TASKS lines are the only list of tasks: `list`, `help` and the CI job read them from the file. Every task calls the make targets and scripts that exist already.
- The tests of a program come from the tables in 07_protocols.md (scripts/program_tests.py), not from a second list.
- The docs workflow runs on every push now and has a job with the quick tasks in the published image.
- Rejected: more make targets for the same tasks (no place for explanations and settings that a reader switches on by hand)
- Reason: a reader needs one command to find and run everything
- Cost: 2 scripts, one CI job of a few minutes on every push, no chip change
- Affects: D593, D594

### D628

2026-12-29

- Placeholders such as `<name>` are in backticks on every page: GitHub drops them in plain text as an unknown HTML tag. The scripts that write diagrams/README.md and formal/RESULTS.md do the same, and doc_lint fails on a new one.
- Rejected: `&lt;name&gt;` in the text (hard to read in the source, and commands belong in backticks anyway)
- Reason: a command without its placeholder is wrong when a reader copies it
- Cost: 3 scripts, no chip change
- Affects: D595

### D629

2026-12-30

- Two more rules of a whole image, in host/image_rules.py: open drain on a uo_out pad, and a program with times for 50 MHz in an image for another clock. The scenario runner and `scn_load.py check` refuse both.
- The second rule needs a table: which constants of the 40 programs without CLK_HZ set a time. `scn_load.py check` fails when a new program without CLK_HZ is not in it. Delays that may be longer than the default are not asked for.
- Rejected: a check in the assembler (frozen); CLK_HZ in all 40 programs (changes tested programs)
- Reason: both mistakes gave a wrong signal without a message
- Cost: 1 file, no chip change
- Affects: D225, D567

### D630

2026-12-30

- More runs on the RTL: plan case C1 (four engines, every partner active for 200 000 clocks, 20 000 at gate level), a slow host for each trial program, lp_rx.s next to Ethernet frames, four more scenario files, and em4100 and qi at their real rate (`make real-rate`, a job of the weekly full run, not part of `make test`).
- C1 compares each engine with a run of its program alone in the ISS: same inputs, same slot phase, same pads in every clock.
- lp_rx.s stays as it is: it reports a group of frames as "bad" and sets its overrun flag, and the link stays up.
- The arming sweep covers the five trial programs too, with their .s files unchanged. The sweep's bookkeeping kept one decision per branch and judged a loop of several passes with the last one; it now follows them in order. No bound of the assembler was wrong.
- New system tests are counted apart (NEW_SYSTEM and NEW_SLOW in doc_lint) until the counts line in 25_misc.md is renewed with a final run.
- Rejected: the real-rate runs in `make test` (15 minutes for two tests)
- Cost: 3 test files, no chip change
- Affects: D100, D538, D565

### D631

2026-12-30

- The prompt list leaves out six more prompts, those about the work that D557 withdrew, and the page now says how many prompts are left out as a whole.
- A clone of this repository beside the checkout counts as the project in the log scripts, as a worktree does.
- Rejected: removing single sentences about it from other prompts (a prompt is shown as typed or not at all)
- Cost: 0, no chip change
- Affects: D557, D587

### D632

2026-12-30

- The driver bench (tools/driver_bench) runs unmodified drivers of a stock Ubuntu kernel in a QEMU guest against Cleo on the simulator, one fault per run, and OpenOCD against the RTL.
- I2C runs over gpio-sim and i2c-gpio, edge by edge. SPI needs our own GPIO chip, which holds each edge until Cleo has answered, because spi-gpio leaves no time between its edges.
- USB runs over USB/IP: our server is the host controller, so the kernel sees only its verdict on a wire fault.
- tools/driver_bench is outside the folders of CLAUDE.md: it is no test of the chip but of outside drivers, and needs its own container.
- PyPy runs the simulator there, with three slow lines replaced in memory; both give the same pads, memory and waveforms.
- Rejected: an I2C adapter module that passes whole transfers (the wire timing would come from our model); a TAP network or a USB gadget on the host (needs root)
- Reason: the applications page said that no real driver had met Cleo's programs
- Cost: one container, one CI job of under 30 minutes, no chip change
- Affects: D393, D451, D527

### D633

2026-12-30

- Every finding of the driver bench carries a confidence: confirmed (a small program without Cleo shows it), likely (bench and source lines) or bench-only.
- The programs are in tools/driver_bench/repro: an I2C part inside the kernel at normal bus speed, a keyboard of fixed descriptors behind QEMU's host controllers, a debug port of a few lines.
- Two statements of the first report were wrong and are corrected. The at24 row overwrote the EEPROM only because our model of the part stored a write without its STOP; other moments of the hold do overwrite it. The missing WAIT limit of OpenOCD has been fixed upstream since 2024-03-16.
- `./cleo.sh driver-bench` no longer asks for a .venv: it needs Docker only.
- Rejected: a test on a board (none here), a report upstream (left to the owner of the project)
- Reason: a finding about other people's code has to hold without our harness
- Cost: about 700 lines of test code, no chip change
- Affects: D632

### D634

2026-12-30

- Joybus, controller side, is added as a worked example of a protocol the chip was not made for: docs/spec/programs/joybus_dev.s, 90 words, 1 engine, 0 cells, no change to src/, the assembler, the simulator or isa.yaml.
- Needed by: nothing else in the repository; docs/05_demo_new_protocol.md follows it from the description to the RTL, `./cleo.sh demo-joybus` and a job of the docs workflow replay it.
- The counts of the submitted set (112 programs, 130 rows, tests) stay as they are; doc_lint leaves out a protocol made with `new_protocol.py --dry` also when its program is named `<name>_<role>.s`.
- The generator puts a new RTL test module in front of the list in test/Makefile, as the comment there asks; it was appended, and a full run would then have imported the file of the same name in sw/tests.
- A scenario partner `joybus` in host/scenario.py; `make scenario BACKEND=rtl VCD=<file>` records the pads for a decoder of one's own.
- Rejected: two engines, one per direction (one has the time: the longest path takes 69 of 99 clocks); waiting for the low line only (a host byte at the wrong moment would hide the 1 µs low of a first bit that is 1, so the program looks at the timer)
- Reason: the trial's protocols were drawn from a list; a reader can follow this one from an empty file
- Cost: 90 of 512 words while loaded; one CI job of under 10 minutes
- Affects: D421, D568, D627

### D635

2026-12-30

- The driver bench after a review: every row names the layer that saw the fault first and what came after it. Rows whose fault only our USB/IP server judges are marked as USB/IP-only.
- The guest's packages come from the Ubuntu snapshot of 2026-12-25, with `linux-headers-7.0.0-48-generic` named. Of the image, the locked SHA-256 decides; the signed sums are checked as well while the server has them.
- The second try of the JTAG rows runs with the healthy program, and MCP3550 "never ready" hands out an old value that differs from the healthy one, so both rows show what they claim.
- The RTL part locks `CLEO_LOCK` (default /tmp/driver-bench.lock), not a file name of ours.
- Rejected: "SCL held for at least two adapter timeouts" as the only condition of finding 1 (before a repeated START, 1.5 timeouts overwrite the memory in the repro)
- Reason: a reader must be able to repeat each row and see what it does not show
- Cost: no chip change
- Affects: D632, D633

### D636

2026-12-30

- Functional coverage of the instruction-set simulator, as planned in verif_plan.md 10: 686 bins in 13 groups, recorded by a wrapper around `Engine.step` in sw/tests/iss_cover.py. The simulator itself is unchanged.
- The software tests record it in CI. The summary job adds the shards up and fails on an empty bin that has no written reason.
- New directed tests in sw/tests/test_cover.py: every guard on every guarded instruction, every event kept or overrun during a store, all 3 416 undefined words, every pin action on every pin, every conditional jump against its flag, the FIFO limits. With them all 686 bins are reached.
- Rejected: counters inside sw/jspe_iss.py (frozen, and slower for every user); bins filled by random programs only (they show that a case ran, not that its result was checked)
- Reason: closes the open item "ISS functional coverage bins" of 10_verification.md 7
- Cost: about 540 lines of test code, about 9 % more time for the software tests in CI, no chip change
- Affects: -

### D637

2026-12-30

- The IR drop comes from OpenROAD's power-grid analysis on the final layout, with the ideal sources at the TopMetal1 straps of the Tiny Tapeout multiplexer: 0.805 mV on VPWR, 0.595 mV on VGND. It replaces the hand estimate.
- Two more cases bound it: every stripe node ideal, which must return the flow's own figures, and stripes fed at one die edge (5.909 mV).
- Rejected: the flow's figure alone (it treats every stripe as ideal); modelling the power gate and the chip's grid (not ours, no data for the finished chip)
- Reason: the hand estimate did not know where the tile is fed and spread the current evenly
- Cost: a script, a CI job of a few minutes, no chip change
- Affects: D061

### D640

2026-12-30

- Revisits D454, which left the fast corner of the SDF simulation to STA. sdf.yaml now runs the same 10 tests at `nom_fast_1p32V_m40C` too, from the layout run that signs off (its files expire on 2027-03-14).
- The fast corner reads the smallest delay of each min:typ:max triple and the fastest SRAM output bit (`SDF_COL=min`); the limits stay the largest.
- Result: 10 of 10 tests pass with 0 violations; least simulated margins 0.350 ns hold and 9.915 ns setup (sdf run 52761953508). STA gives 0.102 ns hold slack over all paths
- Rejected: the typical corner (both extremes are now run), other power-up seeds
- Reason: hold is judged at the fast corner, and a slower clock does not cure a hold fault. STA rests on one tool and one set of constraints; the simulation uses other code for the checks (test/sdf_check.v). D454 rejected the corner because STA covers it, not because a run would add nothing
- Cost: 10 more jobs per sdf run, no chip change
- Affects: D454

### D641

2026-12-30

- One protocol program is proven on the assembled engine: uart_tx.s, 8N1, BIT = 11 (formal/uart_tx.sby, formal/fv_uart_tx.v). The byte, the host timing, the slot map and the slot phase are free.
- Planned as a bounded proof; it closes by k-induction, so it has no limit in time. `init` proves from reset that RUN finds the engine in a known state, `prove` starts there. The helper invariants tie program counter, prefetch, bit timer and shift register to the bit on the line.
- WAIT = 21 clocks from a waiting byte to its start bit is exact for one slot in four: 20 fails, and a cover reaches 21.
- formal/uart_tx_prog.vh is written by the assembler (scripts/formal_prog.py), and `make check` fails if it is stale.
- Planted errors are judged by a bounded run without the invariants, so "caught" means a wrong waveform and not a broken helper. The three in init words are caught by `init`: the state at RUN is not the expected one. scripts/mutate.py takes `rtl` per mutant, so that program words can be changed too.
- Its numbers stay apart from those of the 15 RTL blocks (scripts/doc_lint.py).
- A planted error in the folded-jump path survived even the induction. The solver showed why: no jump of this program is folded, because `jrx` ends before the next word is there. The error now sits in the jump path that runs.
- Rejected: BIT as a free value (the bit clock is a load value in the program, each one is its own proof), the whole chip (link, FIFO and arbiter have their own proofs), btormc, bitwuzla and boolector (slower than yices here)
- Reason: until now the proofs covered blocks only, and nothing showed that they are enough to make a program right
- Cost: about 3 minutes in the formal job, no chip change
- Affects: D106, D109

### D642

2026-12-30

- Revisits D116, which rejected X checking, for three gate-level tests only: test_eth_r3_mii_tx, test_z6_arp_udp_mii and test_ctrl_tgt_two_engines, which fail from an X power-up (D439).
- Result: the failing pads do not depend on the unknown bits. They have the expected value for every power-up state, with the inputs of these tests (scripts/x_sat.py, `make x-sat`, job x-sat of neteq.yaml).
- Method: the netlist runs from an unknown power-up in three-valued logic. An unknown register input that is equal in 64 random power-ups is decided over all values of the unknown bits in its cone; a SAT solver checks every such decision again.
- The first plan, one clock before the failure with the X bits free, says "can differ" for all three. That is no finding: an unknown bit of the models was a known bit of the chip since an earlier clock.
- What D116 says stays true: a program that reads undefined data does put it on a pad. These three do not.
- Rejected: xprop on the RTL (says nothing about the mapped gates), the same check for every test (190 pass from X), a reset for the registers (src/ is frozen, and nothing needs it)
- Reason: "a simulation artefact" rested on random power-ups (D439), which is evidence and not a proof
- Cost: one CI job, no chip change
- Affects: D116, D439, D441

### D643

2026-12-31

- The Hardcaml port runs in Cyclesim against the ISS: scripts/hardcaml_sim.sh, `./cleo.sh hardcaml-sim`, job `cyclesim` of the hardcaml workflow. Five recorded system tests, all 24 output pad bits in every clock.
- The recorder sits in front of the unchanged cocotb tests. It writes the inputs of the chip and the pads of the ISS, not those of the RTL, so the comparison does not go through the Verilog.
- src_hardcaml/sim/ compiles the files of src_hardcaml/src/ unchanged and gives only the SRAM macro a body: 512 x 16, one port, registered output.
- The Ethernet receiver is left out: Cyclesim updates falling-edge registers with all others. The recorder refuses a test that switches the receiver on or has half-clock inputs.
- Rejected: the flop memory (128 words, the chip has 512); an SRAM body in src_hardcaml/src/ (the printed Verilog must keep the black box); recording with a stand-in for cocotb (a second bench to maintain)
- Reason: the equivalence proof compares printed Verilog. This is the first run of the port in its own language
- Cost: no chip change, one CI job of a few minutes
- Affects: D576

### D644

2026-12-30

- Host: `icmp_answer` and `net_answer` in host/f12_layers.py answer an ICMP echo request beside ARP; the interop job runs Linux's `ping` against the RTL over 10BASE-T with a long wait (`CLEO_PING_WAIT`).
- RTL tests for the five protocol rows that had a simulator test only, and for plan cases H3 and MON1 (UART, I2C): test/test_rows.py. H6, 100 KB of echo, is 16 million clocks: test/long_echo_rtl.py runs in Verilator without the simulator beside it, `make long-echo` and weekly in full.yaml.
- Rejected: H6 in Icarus with lockstep (hours); an IP stack on the host (only ping is asked for)
- Reason: "simulator only" was the largest hole in the protocol table
- Cost: 14 system tests, 3 long tests, no chip change
- Affects: D451, D627

### D645

2026-12-30

- test/edge_delay.py: `JSPE_EDGE_DELAY=<seed>` holds each input edge back by 0 or 1 clock at random, the same for RTL and simulator, on every bench of the system tests that drives pads through a line function. `make edge-delay SEED=<n>`.
- It is harsher than silicon: there, only an edge that falls on the sampling clock edge can go either way; here every edge can.
- Where a test compares with an exact number of clocks, that bound gets one clock more while the option is on (`edge_delay.SLACK`); what still fails is listed in docs/10_verification.md section 22 with its reason.
- spi_tgt.s: 7 clocks from CS fall to the first SCK edge are enough only if no edge is seen late; its header now advises 8.
- spi_mon.s: CS must rise 2 clocks or more after the last SCK edge; new line in its rule.
- 10BASE-T receive samples on both clock edges, so there an edge moves by 0 or 1 sample (12.5 ns), the same for both samplers.
- i2s.s with `DUPLEX=1` at 48 kHz has no time to spare for a codec's output delay with the default slot map; its header now asks for two memory slots.
- Rejected: X values in the synchronizer (they do not resolve in a 4-state simulation); a lower chance per edge (hides what is rare)
- Reason: the synchronizer was checked for structure only
- Cost: test code, no chip change
- Affects: D091, D456

### D646

2026-12-30

- `Link.fresh()` in host/jspe.py reads what has arrived before a command with a reply, waits for an unfinished reply at most `timeout_ms`, then drops the piece of it that is left.
- Before, one lost byte in a reply made that command fail and the next one return a wrong value without an error.
- Rejected: a checksum on the link (chip change); a SYNC before each command (doubles the traffic)
- Reason: the random-byte test sw/tests/test_link_noise.py found it
- Cost: 5 lines of host code
- Affects: D468, D629

### D647

2026-12-30

- `make micropython` runs the files of host/ in the MicroPython Unix build against the simulator; `machine`, `rp2`, `ttboard` and the clock are stubs that forward each call to the board model in CPython. A job in verify.yaml.
- `sorted()` is not stable in MicroPython: scenario_board.py and monitor.py sort by time and position now.
- Rejected: the interpreter built for the RP2350 in an emulator (none models its PIO and DMA); a pytest (CI compares collected with passed tests, and a machine without micropython would skip it)
- Reason: the board's code had never run in the board's language
- Cost: about 500 lines of test code, one CI job
- Affects: D226, D260

### D648

2026-12-31

- Two detailed drawings in docs/11_driver_bench.md: how Linux reads a real LM75, and the same read on the bench. Their scripts are in scripts/diagrams/, each label checked against Linux 6.12 and 7.0, the sensor's data sheet and the bench's files.
- The SVGs are in diagrams/02_applications/, where the page has its other drawing.
- Rejected: docs/images/ (over the limit of 1 MB for all images there); a rewrite with diagrams/gen/dg.py (its drawings are flow charts of one page width)
- Reason: a reader has to see which parts of the real path the bench replaces
- Cost: about 900 lines of drawing scripts, 370 kB of SVG
- Affects: D535, D632

### D649

2026-12-31

- Hot-swap demo: UART, SPI, I2C and Joybus loaded, started, stopped and replaced while other engines run (docs/08_demo_hotswap.md, sw/tests/hotswap.py, test/test_hotswap.py, `./cleo.sh demo-hotswap`, a job of the docs workflow).
- Pass rule: the pads of each program equal those of the same program alone, in every clock, with a live partner in both runs. The start is aligned to the memory slot phase (clock modulo 4).
- host/jspe.py: `start()`, `stop()`, `remove()` and `load(..., run=False)`. The chip had the commands; the library had no names for them.
- Rejected: replaying recorded pins in the run alone (hides a partner that reacts to another answer); a UART in both directions (needs a fourth engine for nothing new); `i2c_tgt.s` and `spi_ctrl.s` (idle while a load holds the host link)
- Reason: reload next to running engines was tested with one stream, never as a sequence and never clock for clock
- Cost: about 700 lines of test code, 25 lines in the host library, one CI job, no chip change
- Affects: D088, D571

### D650

2026-12-31

- [docs/09_budgets.md](09_budgets.md): engines, pads, words, slot share, clock, tightest deadline margin and possible neighbours of every program, written by scripts/budgets.py from the assembler; `--check` in `make check` and docs.yaml.
- scripts/fit.py (`./cleo.sh fit`): says whether programs fit together. It moves engines and addresses, never pads, and assembles the result. It also finds what the assembler does not: two users of the CRC unit, of a signal flag or of the feeder, a program that listens to a pad another one drives, and a slot map with longer waits than the program was written for.
- Rejected: the same checks in the assembler (its file is frozen, and it cannot know that a shared pad is wanted); a list of partners in each cell of the table (112 names); all groups of three and four (millions)
- Reason: the numbers were spread over 113 headers, and several clashes showed up only as wrong data
- Cost: about 1 000 lines of Python and tests, half a minute more in `make check`
- Affects: D567, D618, D627

### D651

2026-12-31

- FPGA prototype in fpga/: Cleo from src/, unchanged, on an Arty A7-100T and a Nexys Video that test each other over 12 wires. Labelled a functional prototype, not the chip. Written new; nothing is taken from tag archive/fpga-v1 (D557).
- One wrapper for both boards. The host is a microcoded player: `Link.load()` of host/jspe.py runs in the generator, and its bytes and the expected answers become the ROM.
- The IHP macro is replaced by block RAM under the same name and ports, proven equal to IHP's simulation model.
- Outputs stay off until the MMCM is locked and frames with a CRC have come from the other board. The demo number goes in these frames instead of on wires of its own.
- MMCM at VCO 900 MHz: 600 MHz is the lower limit in both speed grades.
- The ILA stores a sample only when a pad changes, with a clock number, so fpga/tools/check_ila.py can replay a whole demo in the ISS.
- Rejected: a soft CPU as host (software and a bus to verify); USB low speed between the boards (needs pull-downs, no external parts); 10BASE-T (receives on both clock edges, a capture cannot be replayed)
- Reason: a first run of the RTL outside simulation, against real parts: display, codec, Ethernet PHY, keyboard, card
- Cost: no chip change; one CI workflow; Vivado 2023.2 for a rebuild
- Affects: D557, D571

### D652

2026-12-31

- `./cleo.sh setup` finds out what a computer has and installs the rest; every task checks what it needs and offers to install it. Files: scripts/cleo_lib.sh, scripts/cleo_setup.sh; versions and package names only in tools/setup.conf.
- Python 3.12 (a pinned build), Icarus, Verilator, Yosys and the solvers (the pinned OSS CAD Suite) go to `.tools/`, the same on every system. Only compiler, make, git and sigrok-cli come from the package manager, each command shown and confirmed.
- `vvp` of the suite starts with the suite's own loader and C library: Ubuntu 22.04 and Debian 12 have an older one. The Makefile's gate-level shim does the same.
- docs/spec/entry_points.md lists every script, make target, board example and workflow with its task; sw/tests/test_cleo_sh.py keeps it complete.
- setup.yaml runs setup and check in a fresh Ubuntu 24.04 container on every push, and shellcheck.
- Rejected: the Python and Icarus of each distribution (Ubuntu 22.04 is too old, the newest Fedora too new for cocotb 2.0.1); conda or nix (one more tool to install first); a package with everything (a new download for each change)
- Reason: on a new computer `./cleo.sh check` stopped with a pointer to the manual steps
- Cost: about 700 lines of shell, 0.8 GB of downloads per computer, no chip change
- Affects: D593, D594, D627

### D653

2027-01-01

- The pages of docs/ have two-digit numbers in the order a reader most likely opens them; [docs/README.md](README.md) lists them. Tables of data, folders, README.md and info.md keep their names: the Tiny Tapeout template reads docs/info.md.
- Order: what it is (01 to 05), the questions that follow with parts and timing (06, 07), evidence and demos (08 to 12), the layout and its figures (13 to 15), reference and background (16 to 24). The printed card has the number of the instruction set.
- scripts/rename_docs.py did it and rewrote the references here and in the website. It resolves each one, so docs/spec/isa.md and links to a tag or commit are untouched.
- The prompts in docs/ai/prompt-list/ name the pages as they were called at the time.
- Rejected: folders per topic (every link one level longer, and the order inside a folder still by alphabet)
- Reason: GitHub lists files by name, so the write-up stood last
- Cost: links from outside to the former names end; the website sends its former addresses on
- Affects: D562, D579, D652

### D654

2027-01-01

- Every count and figure on the pages comes from one generated file, docs/numbers.json (user request): scripts/page_numbers.py makes it from the tests, proofs, programs, scenarios, the metrics of the final layout and docs/ci/results.yaml, and writes it into the pages, README's three tables and the drawing scripts.
- docs/ci/results.yaml holds the results that only a run can give, each with its run id or command.
- `./cleo.sh refresh-docs` writes everything that is generated and takes the place of `regenerate`. CI (docs.yaml) and doc_lint fail on a stale number, on a rule that matches nothing, and on a count that no rule covers.
- Counts of tests on the pages are those of the tree, and link to the runs on main. Results on the netlist keep the number and the run they were measured in.
- Records of a day (decisions, bugs, story, log index, 25_misc.md, design notes) keep the numbers of their day.
- Rejected: hidden marks around each number (unreadable source, and the Tiny Tapeout datasheet would carry them); offsets for new tests in doc_lint.py (they hid the difference instead of removing it)
- Reason: the same count was typed in up to 12 places
- Affects: D543, D589, D626

### D655

2027-01-01

- Style of all pages (user request): tables and bullets over paragraphs, no paragraph or list item over 480 characters (4 lines), no slogans, a fact once with links to it, every result with its file, test or run.
- Statements that the chip is not manufactured stand once, in docs/12_limits.md and docs/10_verification.md, and not on every page. Each result still says whether it comes from simulation, proof, layout or the FPGA.
- Long entries of this log and of the design notes were split into sub-items; their words are the same. doc_lint checks the length.
- README has the order of the user: title, badges, layout, table of pages, then the design, one use, evidence, area, timing and power, limits, how to try it, licence, terms, acknowledgements, team.
- Rejected: shortening the old entries (they are a record)
- Affects: D585, D626

### D656

2027-01-01

- The website gets a simulator of the chip: src/ unchanged, compiled with Verilator 5.020 and Emscripten 4.0.10 to WebAssembly. Source in web/sim/, design in [websim_design.md](spec/websim_design.md).
- sim.yaml records cocotb system tests with Icarus and replays them in the WebAssembly build. One different pad before one clock edge fails the run; planted errors must be found.
- The falling edge is evaluated too, because the Ethernet receiver samples on it.
- Board parts are JavaScript ports of the Python models, checked against them clock for clock with random traffic; the host's bytes for a load come from host/jspe.py.
- The editor runs sw/jspe_asm.py, scripts/fit.py and host/jspe.py unchanged, in Pyodide 314.0.8 served from our own site. A port to JavaScript would be a second assembler to keep equal.
- The website's build compiles the page from the JS-PE commit it shows, so no binary is in git.
- Rejected: CXXRTL of Yosys (same pads, about a third of the speed); sw/jspe_iss.py in the browser (a model of the chip and not the RTL); simulation on a server (the page would need one)
- Reason: a reader can try the chip without installing anything
- Cost: no chip change; Docker to build the page; one CI workflow
- Affects: D643, D652

### D657

2027-01-01

- The final layout has one run: gds run 52278803811, on the tag `submission-v2`. The run one commit earlier (52238805297) is named only in the log pages, as part of the sign-off set. The netlist, the timing, the area and the power of both are the same; the copied reports in files/ are now all from the tag's run.
- The weekly `full` workflow tests the netlist of that run with every system test of main, so RTL and gate level have the same list of tests. Two of its jobs, real-rate and long-echo, had never run in CI and failed on the missing environment; the import order of sw/tests/hotswap.py stopped plain `make test`. Both are mended.
- The gds badge is a fixed link to that run. GitHub's own badge showed the last push that touched the layout, 19 December.
- Interoperability has one run as well, 53067001058 on main: OpenOCD, Linux USB, Linux ARP and `ping`.
- Diagrams are counted one way: the 69 with a number. Schematics, wiring guides, instruction formats and layout pictures are named beside them and not counted in.
- Links from the protocol table into test files had drifted from their test; 26 were moved back.
- Simulator: a change of the example empties the terminal and the bytes that the host still held.
- Rejected: two rows with two counts and an explanation (a reader has to work out the difference)
- Cost: no chip change
- Affects: D624, D627, D653, D656

### D658

2027-01-01

- The FPGA prototype moves to one Nexys Video with two Cleos in one FPGA (user request): one cable and no wires. Design: [fpga_one_board_design.md](spec/fpga_one_board_design.md).
- It is a normal Vivado project with a block design. Clock A is 0.2 % slower than clock B, the smallest offset one MMCM gives.
- The console is read over JTAG (AMD's JTAG-to-AXI and a text buffer), so that it works beside the ILAs in one session.
- The simulation runs the netlist that Vivado writes for the block design, with our models of AMD's IPs; `bd_netlist.py --check` fails when the block design script is newer.
- The two-board version leaves main and stays at the tag fpga-two-boards-final.
- One script, [run.tcl](../fpga/vivado/run.tcl), runs the board over SSH or in Vivado's window. It sets a remote bit over JTAG, so that switches, buttons and people at the board do not matter.
- The project archive of a release holds no HDL or checkpoints generated by AMD's tools: their licence does not allow passing them on.
- Rejected: BSCANE2 for the console (needs raw JTAG, which shuts out the ILA); VIO (no buffer, text gets lost); both versions side by side on main
- Reason: there is one board with one cable, in a lab that is only reached over SSH
- Lost: signals on real wires between two boards, two crystals, the wiring check; they stay simulated at the tag
- Cost: no chip change
- Affects: D651

### D659

2027-01-02

- `./cleo.sh setup` fetches the tags when `rtl-freeze` is missing: a clone with `--depth 1`, a CI checkout and a Codespace have none, and `make check` compares `src/` with that tag. In a shallow clone it fetches the tagged commits only, not the history.
- `make freeze-check` is the comparison as a target of its own. Without the tag it says so and names the command; before, the message of git and a hint about versions sent the reader the wrong way.
- In a source ZIP there is no git. The comparison, the index of files/ and doc_lint are skipped there, with a note and the word SKIPPED in the result; all other checks run.
- doc_lint does not look up the commits named in the pages when the clone is shallow, and says so. Full clones and the docs workflow still do.
- The setup workflow runs both kinds of clone on a fresh computer.
- `check` prints its table once, at the end; until then the names of the checks as they start.
- Rejected: a copy of the frozen checksums in the repository, so that the ZIP can be compared too (a second source beside the tag)
- Cost: no chip change; one more CI job of about 5 minutes
- Affects: D445, D652

### D660

2027-01-02

- The simulation of the FPGA prototype runs the ROMs, texts, counts and host times of the board. Shorter texts for the simulation hid that nobody emptied a host's queue during a long text. [test_same.py](../fpga/sim/test_same.py) fails when the two differ.
- It uses Verilator: with the real times Icarus Verilog would need hours.
- D3 empties the queue of engine 1 while it talks, and checks the events it takes out. Its last text has 16 words, so that one recording holds the demo from its first step to its end. D12 is the same demo with 1000 words.
- D9 fails only on a wrong answer. The board's converter acknowledges a command also when no keyboard answers, so silence after that is SKIP.
- The Ethernet chip is read 40 ms after its reset ends (its datasheet asks for 30 ms), with up to 5 tries before the last, checked one.
- The first self-test waits up to 15 s for the script, so that it is recorded too.
- Cleo B's recorder holds 65 536 samples, twice as many as A's: the parts of the board are on its side. A start time in the control register records the middle of D8's tone, now 0.4 s long.
- `run.tcl` runs all demos once with recordings, D15 three times and D3 for 60 s, lists every run, and keeps no .ila files: they repeat the CSV and hold paths of the machine.
- Rejected: a flag that shortens texts in the simulation (the cause of the miss); a deeper recorder for both Cleos (block RAM for samples A does not need)
- Cost: no chip change; more block RAM in the FPGA
- Affects: D658

### D661

2027-01-02

- Two runs of the FPGA prototype are published together: run 1 (rc2) with its failures in D3, D9 and the automatic self-test, run 2 (rc3) without one. A first run that is left out would hide what the simulation had missed.
- The failures are in our test set-up: the RTL is the same in both runs, and the recorded pads equal the simulator in both. Causes and fixes: [fpga/README.md](../fpga/README.md#results-on-the-board).
- The recordings are files of the release fpga-nexys-results, one archive per run. Git has their checksums, the tables and the replay reports in [fpga/board_runs/](../fpga/board_runs); `page_numbers.py` reads the numbers of the pages from there and stops if a replay has a FAIL.
- fpga-nexys-v1 has the files of rc3, unchanged, so that the checksum of its bitstream is the one in the results.
- The word for it is FPGA prototype: the function of the RTL, not a result of the chip.
- Rejected: the recordings in git (120 MB unpacked); a new build for v1 (it would not be the one that ran); the results of D9 in run 1 counted as SKIP (the script said FAIL)
- Cost: no chip change
- Affects: D658, D660

### D662

2027-01-02

- `doc_lint.py` fails on a merge conflict marker in any tracked text file, the frozen ones too. The job conflict_markers of the docs workflow runs the same rule on every push, and `make check` has it.
- Reason: README.md on main had markers in its evidence table after a merge, and every check was green.
- `=======` counts only on a line of its own: the reports under files/ have longer lines of equals signs.
- Rejected: a second rule written in the workflow (two rules can differ); `git diff --check` (it sees only the lines of a change)
- Cost: no chip change
- Affects: D284

### D663

2027-01-02

- User decision: the pages of docs/ get the order in which a judge reads: architecture, instruction set, tools, the new protocol and the flexibility trial come first, wiring and timing tables after the verification. The trial is a page of its own, [06_flexibility_trial.md](06_flexibility_trial.md); it stood at the end of the protocols page.
- User decision: `web/sim/` is now `simulator/` at the top, where a reader looks for it. No other folder is renamed; the tree in the README explains the names that are easy to confuse.
- The website finds a page by its name without the number, so a new order does not break it or its old addresses.
- Rejected: a list "judge path" next to the old numbers (two orders in one index); new names for template/, files/ and docs/scenarios/ (many links from outside, little gain)
- Cost: no chip change
- Affects: D653, D656

### D664

2027-01-02

- User request: one page lists every test file with what it checks, why, how to run it and its time, and a section "Not tested, and why": [test_index.md](test_index.md). `test_index.py --check` runs in CI and fails for a test file without a line.
- The times come from CI: the workflows test and verify keep their result files, and `test_index.py --fetch` adds them up per file in [test_times.csv](ci/test_times.csv).
- formal/README.md has one table with one row per block, written by `page_numbers.py` from the job files and RESULTS.md. Before, the sequencer's property files stood in a second table.
- Rejected: the texts taken from the first comment of each file (they name plan items that a reader does not know); times from a laptop (they depend on what else runs)
- Cost: no chip change
- Affects: D538, D654

### D665

2027-01-02

- User request: a newcomer writes, assembles, fits, simulates, tests and loads a program in 15 minutes, on one path: [first program](../template/README.md#first-program-in-15-minutes). `tutorial_check.py` runs its commands in CI and compares the output with the page.
- `./cleo.sh assemble` and the new `./cleo.sh simulate` wrap the frozen assembler and simulator ([program.py](../scripts/program.py)): help text, a hint after a typing error, a picture of the pads. The quirks of the tools themselves are in the [limits](12_limits.md#firmware-and-toolchain).
- The programs of the tutorial are files in [template/first/](../template/first), with a general template that shows every common part. The other ways to install moved to the end of the guide.
- Rejected: a change to `jspe_asm.py` or `jspe_iss.py` (every result was made with them); a second tutorial page (the same facts twice)
- Cost: no chip change
- Affects: D602, D652

### D666

2027-01-02

- User request: the README in a judge's reading order: what Cleo is, team and submission, layout, a table of references, introduction, program structure with a full template, flexibility, protocols, evidence as questions, area / timing / power, get started, repository, AI use.
- The README has a six-block overview; the full block drawing with names on its lines stays in [architecture](02_architecture.md#2-data-paths). Five drawings are new ([overview.py](../diagrams/gen/overview.py)), five moved to the page whose text they explain.
- The AI-use bullets, die and core size are generated. `tutorial_check.py` compares the template in the README with its file.
- The terminal picture is a recording of a new Ubuntu container ([terminal.py](../scripts/diagrams/terminal.py)), an animated SVG drawn by our own script.
- Rejected: a GIF (several MB, text not sharp); renaming more folders than `web/sim/` (every link and CI path changes; the README explains the names instead)
- Cost: no chip change
- Affects: D578, D581, D590, D663
