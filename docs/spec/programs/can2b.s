; can2b.s - CAN 2.0A/B node and monitor (D268-D272, can_design.md 12): can.s plus 29-bit identifiers, ACK
; delimiter / EOF checks and overload frames; options for resynchronisation, triple sampling, listen-only and FD
; monitor. 512-word build only (can.s stays the 128-word program).
; modes (-D), words, minimum BIT in clk (rate at 50 MHz; ISS battery with no loop delay, see limit 10), engines:
;   node (default)                      215   BIT >= 50  (1 Mbit/s on a bench bus; RTL at 50 and 100)  E_TX + E_RX
;   node SJW=n / TRIPLE=1 / both        292 / 254 / 294   BIT >= 64 / 71 / 80 (781 / 704 / 625 kbit/s)
;   node SLOTS=0 (/ all options)        215 (/ 294)       BIT >= 67 (/ 140): default slot map, runs next to others
;   LISTEN=1 (/ SJW + TRIPLE)           106 (/ 185)       BIT >= 50 (/ 64)                 E_RX only, no pad
;   LISTEN=1 SLOTS=0 (/ with SJW)       106 (/ 146)       BIT >= 64 (/ 100; some values below 100 fail)
;   LISTEN=1 FD=1 (/ SJW)               186 / 226         BIT >= 50 (/ 64); SLOTS=0: 64   FD monitor
; options: BIT; SPP sample point % (70; 60 with TRIPLE: first of three reads); SJW clk (0 = hard re-time on every
; falling edge, as can.s); TRIPLE; LISTEN; FD (LISTEN only, not with TRIPLE); SLOTS (1: .slots 0,1,0,1, the other
; engines get no memory; LISTEN: .slots 1,0,1,0 with ENG_RX = 1, engine 0 holds two slots it does not need);
; NOMAP (1: no .slots line, for tests that bring their own map); ENG_TX, ENG_RX, ORG_TX, ORG_RX (code below word 322; no data words claimed, memmap.md unchanged).
; Uses the shared LFSR and signal flags G0..G4; with SJW and SLOTS=1 and neither TRIPLE nor FD (node and LISTEN=1
; monitor, D521) also G5. Not in one image with a program that writes those flags
; or with another LFSR user (the assembler does not check this): can.s, crc32.s, dshot.s, i2c_pec.s, i2c_tgt.s (PEC),
; j1850_pwm.s, j1850_vpw.s, onewire.s, sd_spi.s, sent_rx.s, sent_tx.s, uart_frm.s (CRC=1), uart_gap.s (MODBUS=1),
; usb_hc.s, usb_ls.s, usb_sniff.s.
; pins: bus = uio[4], open-drain, external pull-up (PINS 5); E_TX owns the pad, E_RX reads it. LISTEN: no .pad, so
; the image cannot drive anything.
; XCVR=1 (bus transceiver, external; no extra words): TXD = uio[TXPAD] push-pull, high = recessive; RXD = pad
; source RXPIN (default ui_in[6]), low = dominant. Before the program is loaded, after rst_n and while a reload
; reconfigures the pad, TXD is high-Z: fit an external pull-up on TXD (10 k to 3.3 V). The pin is set high before
; the pad is enabled. A stopped image keeps the last level: the host reloads or resets before leaving it (a
; transceiver's TXD dominant time-out covers the fault). LISTEN=1 XCVR=1: still no .pad, TXD is not driven at all
; (the pull-up, or the transceiver's silent pin, holds it recessive). Widest TXD + RXD delay measured with this
; build (ISS, limit 10): BIT 50: 3 clk, 67: 9, 80: 12, 100: 18 (SJW 17, TRIPLE 15, both 15, SLOTS=0 12), 200: 48,
; all options SLOTS=0 BIT 140: 15. Lockstep CAN-F11.
; RX host, per frame: header, data (min(DLC, 8); none for a remote frame), event. 11 bit, 3 bytes: [x ID10..8]
; [ID7..0] [ID0 RTR IDE=0 r0 DLC]. 29 bit, 6 bytes: [x ID28..26] [ID25..18] [ID18 SRR IDE=1 ID17..13] [ID12..5]
; [ID4..0 RTR r1 r0] [ID0 RTR r1 r0 DLC]. x = left-over bits. Byte 2 bit 5 tells the two apart.
; Events: 1 = frame good (after EOF bit 6; own frames are echoed), 2 = CRC error, 3 = stuff error, 4 = form error
; (CRC / ACK delimiter, EOF bits 1..6, error delimiter), 5 = overload condition (EOF bit 7, intermission bit 1 or
; 2, delimiter bit 8). Errors and overloads send a six-bit flag (LISTEN: none) and an eight-bit delimiter.
; TX host: [NB] [B0] [B1..B_NB]. 11 bit: as can.s. 29 bit: NB | 0x80; B0 = SOF ID28..23 in bits 7:1; B1..B_NB =
; ID22..18 SRR IDE ID17..0 RTR r1 r0 DLC, data (NB = 4 + data bytes). Events: 1 = sent (after EOF bit 7),
; 2 = arbitration lost (ID, SRR, IDE, RTR), 3 = bit error (also a dominant delimiter or EOF bit, or a late byte),
; 4 = ACK error. The host queues the whole frame, also after event 2, 3 or 4 (the rest is read and dropped), and
; keeps ahead of the bits: a byte that is not there when its first bit is due (3 bits after SOF, 29 bit: 7; then
; every 8) gives the frame up (event 3, error flag).
; FD monitor (FD=1, LISTEN): FD frames without bit-rate switching, 0..64 data bytes; no ACK. Stream: 11 bit
; [ID10..8] [ID7..0] [FDF res BRS ESI DLC], 29 bit [ID28..26] [ID25..18] [ID18 SRR IDE ID17..13] [ID12..5]
; [ID5..0 RRS FDF] [FDF res BRS ESI DLC]; data; stuff count + CRC as 5 (CRC-17) or 6 (CRC-21) bytes with four new
; bits each in 3:0, one byte with the last bit in 0; event 6. Fixed stuff bits and delimiters are checked on chip;
; stuff count and CRC are NOT: the RP2350 checks them (host/canfd.py). BRS = 1: event 7, frame abandoned.
; Why no FD CRC on chip, hence no ACK, error flag or FD transmit: one shared LFSR holds one CRC, and classic CRC-15,
; CRC-17 and CRC-21 are told apart only by FDF and DLC, 15..41 bits in; a software CRC-21 step measured 18..46 clk
; per bit and 20 words in the default map, so a full FD node needs two CRC engines beside E_TX and E_RX (not built).
; LIMITS (stated, not hidden):
;   1. E_TX never resynchronises (own grid from SOF). 29-bit arbitration against a node with a different bit time is
;      clean to 0.8 % relative offset (tested); at -1.0 % with this node winning it fails. A foreign SOF just before
;      ours is deferred to or arbitrated against (offsets 0..24 clk at BIT 100).
;   2. SJW > 0: hard sync only in idle, delimiters and from EOF bit 7 on (ISO: from intermission bit 2). Deviations from ISO 11898-1: no
;      resynchronisation in CRC delimiter..EOF bit 6; an edge less than NH = 36 - SJW clk (SLOTS=0: 70 - SJW)
;      before the sample point does not move anything; an edge that arrives while the receiver is still storing the
;      previous bit is measured short: worst chip - ISO model sample clock at BIT 100, SJW 12: late edges 1 (TRIPLE
;      3), early edges 5 (TRIPLE 7), made up on the following edge. Plain SJW build (D521, D524): after an early edge it
;      watches at the end of each field before processing it. A first early edge on a field start is corrected only
;      on the next edge, and a later field-start edge that arrives during the processing is read as late (up to SJW,
;      4 bits). Clock offset passed (ISS, BIT 100, SJW 12, steps of 0.125 %), plain SJW node: all-00 / FF / AA 8-byte
;      frames -2.0..+2.0 %, two mixed frames -2.125..+2.75 %; other variants +-1.75 % on all-00 / FF / AA (mixed frames
;      fail earlier there); the most-stuffed 8-byte frame (3C bytes, an edge only every 10 bits) only -1.25..+1.5 %.
;      Receive margin by sample point: docs/08_verification.md.
;   3. TRIPLE votes only data and stuff bits (SOF, delimiters, ACK, EOF are single reads); reads are 5..7 clk apart
;      (BIT 100): inverted pulses up to 5 clk at any tested offset are voted out with SJW. Without SJW a falling edge
;      still re-times the receiver, so TRIPLE alone does not remove dominant pulses.
;   4. fault confinement on the host: always error-active; TEC / REC, error-passive, bus-off, retransmission.
;      The node build is not FD tolerant: an FD frame draws error flags (as from any 2.0 controller).
;   5. a bit error in an own frame that only E_RX sees (a delimiter or EOF read differently) is reported by E_TX as
;      event 3. An own frame disturbed in EOF bit 7 is echoed good (receiver rule) but reported event 3 by E_TX.
;   6. intermission bit 3 dominant starts reception, but a queued frame does not join that arbitration (it waits
;      for the next idle). A queued frame may itself start up to 24 clk before intermission ends (BIT 100);
;      receivers take that as a start of frame in intermission bit 3.
;   7. host read rate: up to 6 + 8 bytes + events per frame without waiting: read >= 1 byte per 8 CAN bits.
;   8. a stuff-bit mismatch inside the arbitration field is reported as arbitration lost (fault case only).
;   9. ACK and flag edges leave the pad 10..14 clk after the bit boundary (G_DRV relay), to be added to the loop
;      delay as the sender sees it.
;  10. loop delay (this chip's TXD -> bus -> RXD): E_TX reads the CRC CCRC clk before the end of the last data bit
;      and E_RX must have sampled that bit. Widest delay passed (ISS): BIT 50: 3 clk, 67: 9, 80: 12, 100: 18 (SJW
;      17, TRIPLE 15, both 15, SLOTS=0 12); 140 all options SLOTS=0: 14. A transceiver of 250 ns (13 clk) needs
;      about BIT >= 90; 1 Mbit/s is for a bus without transceiver. E_TX's bit check is a single read even with
;      TRIPLE.
;  11. SJW builds compare phase counts as 8 bits: BIT up to about 700 (assembly error above).
;  12. LISTEN: after an error or overload condition it waits for 10 recessive bits, then takes intermission bit 3
;      as above. FD with BRS (event 7): the same wait runs through the data phase (data bit 20, 25, 50 clk tested).
; The reference node of the tests (sw/tests/models.py Can2Node, FD builder) is written from ISO 11898-1 as
; understood here, not checked against the standard text; least certain: FD CRC presets and polynomials, stuff count
; coding, no dynamic stuff bit before the first fixed one, the FD ACK of two bits, triple-sample positions (a
; controller feature, not ISO).

.equ BIT,    100                ; clk per bit
.equ SJW,    0                  ; clk; > 0: resynchronisation limited to SJW, 0: hard re-time on every edge
.equ TRIPLE, 0                  ; 1: three samples per data / stuff bit, majority
.equ SPP,    70 - 10 * TRIPLE   ; sample point (TRIPLE: first sample), % of the bit
.equ LISTEN, 0                  ; 1: E_RX alone, no pad
.equ FD,     0                  ; 1 (LISTEN only): receive FD frames without bit-rate switching
.equ SLOTS,  1                  ; 0: default slot map or another file's
.equ NOMAP,  0                  ; 1: no .slots line here (test sweeps bring their own map)
.equ ENG_TX, 0
.equ ENG_RX, 1
.equ ORG_TX, 0                  ; below 256: `li R1, #arbend` stays one word
.equ ORG_RX, 96
.equ XCVR,   0                  ; 1: bus transceiver: TXD push-pull on uio[TXPAD], RXD = pad source RXPIN
.equ TXPAD,  4                  ; XCVR: uio 4 or 7 (never uo: a uo pad is low = dominant until it is enabled)
.equ RXPIN,  6                  ; XCVR: pad source, 0..7 = ui_in, 8..15 = uio_in
.assert XCVR * ((TXPAD - 4) * (TXPAD - 7)) == 0, "TXPAD 4 or 7"
.assert XCVR * ((RXPIN >= 16) + (RXPIN == 3) + (RXPIN == 8 + TXPAD)) == 0, "RXPIN: a pad other than H_RX and TXD"
.assert FD <= LISTEN, "FD is receive only: set LISTEN = 1"

.equ SPC,    (BIT * SPP) / 100  ; sample point in clk after the bit start
.equ PN,     BIT - 1            ; nominal period
.equ CN,     BIT - SPC          ; nominal tock compare
.equ LAT,    14 + 13 * (1 - SLOTS)  ; late edge: clk from the edge (at lvl) to `sub R0, T`, less 1
.equ KL,     7 + 6 * (1 - SLOTS)    ; clk from `add R0, T` to `tsync`, plus 1
.equ KE,     7 + 6 * (1 - SLOTS)    ; clk from `mov P, T` to `tsync`, plus 1
.equ ELAT,   2 + 2 * (1 - SLOTS)    ; early edge: |phase error| = T captured + ELAT
.equ EM,     6                  ; T within EM of CN: the tock itself
; FE: early-edge watch at the end of a field (its processing is long). Plain SJW build only: with TRIPLE or FD it
; narrows the loop delay and the minimum BIT.
.equ FE,     (SJW > 0) * SLOTS * (1 - TRIPLE) * (1 - FD)
.equ NH0,    36 + 34 * (1 - SLOTS)
.equ NH,     (NH0 - SJW) * (SJW < NH0)  ; a late edge closer than this to the sample point does not move it
.equ TG,     2                  ; nops between triple samples
.equ SPTX,   SPC + 7 + (3 * (SJW > 0) + 14 * TRIPLE) * (2 - SLOTS)  ; E_TX sample point
.equ CCRC,   8 + 6 * (1 - SLOTS) + 12 * NOMAP  ; E_TX reads the CRC with this much of the bit left (loop delay)
.assert (SJW == 0) + (CN + NH <= 255), "SJW builds compare CN + NH as 8 bits: BIT up to about 700"
.assert SJW < CN, "SJW must be shorter than phase segment 2"
.assert FD * TRIPLE == 0, "FD samples its last bits and CRC field once: not with TRIPLE"

.equ BUSPIN, 12 + XCVR * (RXPIN - 12)  ; bind source of the bus: uio_in[4], XCVR: RXD
.equ G_DRV,  0                  ; signal flags: E_RX requests a dominant bit
.equ G_TXA,  1                  ; E_TX is sending a frame
.equ G_IDLE, 2                  ; bus idle (E_RX)
.equ G_MAJ,  3                  ; TRIPLE: voted bit, E_RX's shifter input; FE: field-start edge consumed
.equ G_C21,  4                  ; FD: more than 16 data bytes (CRC-21)
.equ G_FAST, 5                  ; FE: an early edge was seen in this frame (the sender is fast)
.equ EV_OK, 1
.equ EV_CRC, 2
.equ EV_STUFF, 3
.equ EV_FORM, 4
.equ EV_OVLD, 5
.equ EV_FD, 6                   ; FD frame received, CRC not checked on chip
.equ EV_BRS, 7                  ; FD frame with bit-rate switching: abandoned
.equ EV_SENT, 1                 ; TX stream events
.equ EV_LOST, 2
.equ EV_BITERR, 3
.equ EV_ACKERR, 4
.equ HSYNC,  0x0800             ; TCFG: hard sync on the falling edge of p0

.if SLOTS > NOMAP
.if LISTEN
.slots ENG_RX, ENG_RX ^ 1, ENG_RX, ENG_RX ^ 1
.else
.slots ENG_TX, ENG_RX, ENG_TX, ENG_RX
.endif
.endif

; ---------------- receiver ----------------
.engine ENG_RX
.init
        li    R0, #PN
        mov   P, R0
        li    R0, #CN
        mov   C, R0
        li    R0, #HSYNC
        wcfg  TCFG, R0
.if LISTEN
        li    R0, #BUSPIN | ((16 + G_C21) << 8)  ; p0 = bus, p1 = G_C21
.else
        li    R0, #BUSPIN | ((16 + G_TXA) << 8)  ; p0 = bus, p1 = G_TXA
.endif
        wcfg  BIND01, R0
        li    R0, #(16 + G_MAJ) | ((24 - 3 * FE) << 8)  ; p2 = G_MAJ, p3 = 0 or G_FAST (stuff booking, no pad)
        wcfg  BIND23, R0
        li    R0, #0x000F | (TRIPLE << 6)        ; SHCFG: 16 bits, MSB first, input p0 (TRIPLE: p2)
        wcfg  SHCFG, R0
        li    R0, #0x005A               ; TAPCFG: ALT = stuff bit, LFSR step on, run limit 5
        wcfg  TAPCFG, R0
        li    R0, #0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        wcfg  LFCFG, R0                 ; left form
        li    R0, #0x4599 << 1
        wcfg  POLY_HI, R0               ; CRC-15 in LFSR[31:17]
        li    R0, #0x0ED8               ; CC0: fall p0 | tock (intermission bit 3)
        wcfg  CC0, R0
.if SJW
        li    R0, #0x0DD0               ; CC1: ~p0 | tock (edge watch after a recessive sample)
        wcfg  CC1, R0
.endif
        li    S, #0
        tsync
.entry idle
.code
.org ORG_RX
idle:   li    R0, #HSYNC
        wcfg  TCFG, R0
idr:    li    R1, #11                   ; bus integration: recessive samples until idle
idl:    @tock : jlo p0, idr
        add   R1, #-1
        jnz   idl
free:   sset  #G_IDLE
        @fall p0 : sclr #G_IDLE         ; SOF edge (it also re-times the timer)
sof:    wrst
.if FE
        sclr  #G_FAST
        sclr  #G_MAJ                    ; FE: G_MAJ = the field-end watch consumed the next field's first edge
        li    R0, #0x0DC0               ; CC0: ~p0 | tick (early edge at a field end)
        wcfg  CC0, R0
.endif
        li    R0, #0
        wcfg  LFSR_HI, R0
.if SJW
        wcfg  TCFG, R0                  ; no hard sync inside the frame
.endif
.if TRIPLE
        sclr  #G_MAJ
.endif
        @tock : jhi p0, glitch          ; recessive at the sample point
        smp                             ; SOF: booked for stuffing, not shifted
        li    R1, #11
        call  rfld                      ; ID (base)
        pushh S
        push  S
        li    R1, #2
        call  rfld                      ; RTR / SRR, IDE
        li    R0, #1
        tst   R0, S
        jnz   ext
.if FD
        li    R1, #1
        call  rfld                      ; r0 / FDF
        li    R0, #1
        tst   R0, S
        jz    cdlc
        jmp   fdctl
cdlc:   li    R1, #4
        call  rfld                      ; DLC
.else
        li    R1, #5
        call  rfld                      ; r0 DLC
.endif
        jmp   dlc
glitch:
.if SJW
        li    R0, #HSYNC
        wcfg  TCFG, R0
.endif
        jmp   free
ext:    li    R1, #5
        call  rfld                      ; ID17..13
        push  S                         ; ID18 SRR IDE ID17..13
        li    R1, #8
        call  rfld 
        push  S                         ; ID12..5
.if FD
        li    R1, #7
        call  rfld                      ; ID4..0 RTR FDF
        li    R0, #1
        tst   R0, S
        jz    cext
        jmp   fdext
cext:   li    R1, #1
        call  rfld                      ; r0
.else
        li    R1, #8
        call  rfld                      ; ID4..0 RTR r1 r0
.endif
        push  S
        li    R1, #4
        call  rfld                      ; DLC
dlc:    push  S                         ; x RTR x x DLC3..0
        li    R2, #15
        and   R2, S
        cmp   R2, #9
        jnc   rtr
        li    R2, #8                    ; DLC 9..15 = 8 bytes
rtr:    li    R0, #0x40
        tst   R0, S
        jz    data
        li    R2, #0                    ; remote frame: no data field
data:   add   R2, #-1
        jnc   crc
dbyte:  li    R1, #8
        call  rfld 
        push  S
        add   R2, #-1
        jc    dbyte                     ; carry: R2 was not yet 0
crc:    li    R1, #15
        call  rfld                      ; CRC sequence (and a stuff bit after it)
.if SJW == 0
        li    R0, #0                    ; no re-time from here to EOF bit 6: another receiver's early ACK edge
        wcfg  TCFG, R0                  ; must not move the tick that drives ours
.endif
        rcfg  R0, LFSR_HI
        add   R0, #0
        jnz   crcerr
        @tock : jlo p0, ferr            ; CRC delimiter
.if LISTEN
        @tock : nop                     ; ACK slot
.else
        jhi   p1, own                   ; own frame: no ACK
        @tick : sset #G_DRV             ; ACK slot
        @tick : sclr #G_DRV             ; ACK delimiter
        jmp   ackd
own:    @tock : nop
.endif
ackd:   @tock : jlo p0, ferr            ; ACK delimiter
        li    R1, #6
eof:    @tock : jlo p0, ferr            ; EOF bits 1..6
        add   R1, #-1
        jnz   eof
        evt   #EV_OK
tail:   li    R0, #HSYNC
        wcfg  TCFG, R0                  ; hard sync again from here
.if FE
        li    R0, #0x0ED8               ; CC0 back: fall p0 | tock
        wcfg  CC0, R0
.endif
        @tock : jhi p0, ifs             ; EOF bit 7
.if LISTEN
        jmp   ovld
.else
        jlo   p1, ovld
        jmp   dw                        ; own frame: E_TX reports and flags it
.endif
ifs:    li    R1, #2
ifl:    @tock : jlo p0, ovld            ; intermission bits 1, 2
        add   R1, #-1
        jnz   ifl
ifs3:   @c0   : jlo p0, sofj            ; bit 3: a dominant bit is SOF
        jmp   free
sofj:   jmp   sof

serr:   evt   #EV_STUFF
        jmp   errf
ferr:   evt   #EV_FORM
        jmp   errf
ovld:   evt   #EV_OVLD
        jmp   errf
crcerr: evt   #EV_CRC
.if LISTEN
errf:   li    R0, #HSYNC                ; never drives: 10 recessive bits (a falling edge counts again), then
        wcfg  TCFG, R0                  ; intermission bit 3, where a dominant bit is a start of frame
.if FE
        li    R0, #0x0ED8
        wcfg  CC0, R0
.endif
lq:     li    R1, #10
lq1:    @c0   : jlo p0, lq
        add   R1, #-1
        jnz   lq1
        jmp   ifs3
.else
        li    R1, #3                    ; error flag after the ACK delimiter
cw:     @tick : nop
        add   R1, #-1
        jnz   cw
errf:   li    R0, #0
        wcfg  TCFG, R0                  ; no re-time inside the flag
.if FE
        li    R0, #0x0ED8
        wcfg  CC0, R0
.endif
        li    R1, #7                    ; flag: 6 dominant bits from the next tick
ef:     @tick : sset #G_DRV
        add   R1, #-1
        jnz   ef
        sclr  #G_DRV
        li    R0, #HSYNC
        wcfg  TCFG, R0
dw:     @tock : jlo p0, dw              ; delimiter bit 1: first recessive
        li    R1, #6
dl:     @tock : jlo p0, ferr2           ; delimiter bits 2..7
        add   R1, #-1
        jnz   dl
        @tock : jlo p0, ovl2            ; delimiter bit 8
        jmp   ifs
ferr2:  jmp   ferr
ovl2:   jmp   ovld
.endif

.if SJW
; ---- falling edge after a recessive sample: one resynchronisation (timer restarted on the moved grid), then
; the sample. RUN = 5 tells a stuff bit from a data bit.
edge:   mov   R0, T
        cmp   R0, #CN - EM
        jnc   early                     ; after the sample point: the next bit starts early
        cmp   R0, #CN + NH
        jc    late
        jmp   eret                      ; at or just before the sample point: no correction
late:   mov   R0, P                     ; phase error = clk since the bit start
        sub   R0, T
        add   R0, #-LAT
        jc    lt1
        li    R0, #0
lt1:    cmp   R0, #SJW
        jnc   lt2
        li    R0, #SJW
lt2:    add   R0, #-KL
        add   R0, T                     ; new count = count + min(error, SJW) - KL
        mov   P, R0
        jmp   eset
early:
.if FE
        sset  #G_FAST
.endif
        add   R0, #ELAT                 ; |phase error| = clk left to the bit start
        cmp   R0, #SJW
        jnc   er1
        li    R0, #SJW
er1:    add   R0, #KE
        mov   P, T
        sub   P, R0                     ; new count = count - min(error, SJW) - KE, modulo the bit
        jc    eset
        li    R0, #BIT
        add   P, R0
eset:   tsync
        li    R0, #PN
        mov   P, R0
eret:   jnrun edat
        jmp   ssmp
edat:   jmp   dsmp
.endif
; ---- R1 data bits with stuff bits removed. A recessive previous bit (B) selects the edge-watching wait.
.if FE
fskip:  sclr  #G_MAJ
        jmp   dsmp
.endif
rfld:                                   ; entry of a field; no second resync on an edge the field end used
.if FE
        jhi   p2, fskip
.endif
rbits:
.if SJW
        jnb   dsmp
        @c1   : jlo p0, edge            ; falls through at the tock: dsmp takes its latched flag
.endif
.if TRIPLE
dsmp:   @tock : jlo p0, d0
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, d10
d11:    sset  #G_MAJ
        jmp   dsh
d10:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, d00
        jmp   d11
d0:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, d01
d00:    sclr  #G_MAJ
        jmp   dsh
d01:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, d11
        jmp   d00
dsh:    shin
.else
dsmp:   @tock : shin
.endif
rchk:   jrun  stuff
rnext:  add   R1, #-1
        jnz   rbits
.if FE
        jhi   p3, fwin                  ; no early edge yet: processing first, edges as inside a field
.endif
fret:   ret
.if FE
fwin:   jnb   fret
        @c0   : jlo p0, fend            ; falls through at the tick
        ret
.endif
stuff:
.if SJW
        jnb   ssmp
        @c1   : jlo p0, edge
.endif
.if TRIPLE
ssmp:   @tock : jlo p0, s0
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, s10
s11:    sset  #G_MAJ
        jmp   ssh
s10:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, s00
        jmp   s11
s0:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, s01
s00:    sclr  #G_MAJ
        jmp   ssh
s01:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, s11
        jmp   s00
ssh:    p3 <- q                         ; stuff bit: booked as ~B, p3 has no pad
.else
ssmp:   @tock : p3 <- q                 ; stuff bit: booked as ~B, p3 has no pad
.endif
        jmis  serr2                     ; bus = previous bit: stuff error
        jmp   rnext
serr2:  jmp   serr
.if FE
; ---- fast sender: an early edge between the last sample of a field and the nominal bit start
fend:   mov   R0, T
        cmp   R0, #CN
        jc    fret                      ; at or past the bit start
        add   R0, #ELAT
        cmp   R0, #SJW
        jnc   fe1
        li    R0, #SJW
fe1:    add   R0, #KE
        mov   P, T
        sub   P, R0
        jc    fe2
        li    R0, #BIT
        add   P, R0
fe2:    tsync
        li    R0, #PN
        mov   P, R0
        sset  #G_MAJ
        ret
.endif

.if FD
; ---- FD frame (no bit-rate switching): control, data, fixed stuff bits; CRC and stuff count go to the host
fdext:  push  S                         ; ID5..0 RRS FDF
fdctl:  li    R1, #2
        call  rfld                      ; res BRS
        li    R0, #1
        tst   R0, S
        jnz   brs
        li    R1, #4
        call  rfld                      ; ESI DLC3..1
        @tock : shin                    ; DLC0: with no data a fixed stuff bit follows, not a dynamic one
        push  S                         ; FDF res BRS ESI DLC3..0
        li    R2, #15
        and   R2, S
        cmp   R2, #9
        jnc   fdl
        li    R0, #fdlen - 9
        add   R2, R0
        ld    R2, [R2]
fdl:    sclr  #G_C21
        cmp   R2, #17
        jnc   fdl2
        sset  #G_C21
fdl2:   add   R2, #0
        jz    fdcrc
fdd:    li    R1, #1
        call  rchk                      ; stuff bit after the previous data / DLC bit
        li    R1, #7
        call  rfld 
        @tock : shin                    ; bit 0: the stuff check is made only if more data follows
        push  S
        add   R2, #-1
        jnz   fdd
fdcrc:  li    R2, #5                    ; groups of four: stuff count + 16 CRC bits, then the last CRC bit
        jlo   p1, fdg
        li    R2, #6                    ; CRC-21: one group more
fdg:    @tock : p3 <- q                 ; fixed stuff bit = ~previous
        jmis  fderr
        li    R1, #4
fdgb:   @tock : shin
        add   R1, #-1
        jnz   fdgb
        push  S                         ; new bits in 3:0
        add   R2, #-1
        jnz   fdg
        @tock : p3 <- q
        jmis  fderr
        @tock : shin
        push  S                         ; last CRC bit in 0
        @tock : jlo p0, fderr           ; CRC delimiter
        @tock : nop                     ; ACK slot
        @tock : jhi p0, fdeof           ; recessive: ACK delimiter
        @tock : jlo p0, fderr           ; second ACK bit, then the delimiter
fdeof:  li    R1, #6
fde:    @tock : jlo p0, fderr
        add   R1, #-1
        jnz   fde
        evt   #EV_FD
        jmp   tail
fderr:  jmp   ferr
brs:    evt   #EV_BRS
        jmp   errf                      ; wait out the data phase
fdlen:  .word 12, 16, 20, 24, 32, 48, 64
.endif

.if LISTEN == 0
; ---------------- transmitter ----------------
.engine ENG_TX
.if XCVR == 0
.pad uio4, p0, od
.else
.if TXPAD == 4
.pad uio4, p0
.else
.pad uio7, p0
.endif
.endif
.init
        li    R0, #PN
        mov   P, R0
        li    R0, #BIT - SPTX
        mov   C, R0                     ; tock SPTX clk after each bit start; no auto-sync (TCFG 0)
        li    R0, #BUSPIN | ((16 + G_DRV) << 8)   ; BIND01: p0 = bus, p1 = G_DRV
        wcfg  BIND01, R0
        li    R0, #(16 + G_IDLE) | ((16 + G_TXA) << 8)  ; BIND23: p2 = G_IDLE, p3 = G_TXA
        wcfg  BIND23, R0
        li    R0, #0x000F               ; SHCFG: 16 bits, MSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #0x0052               ; TAPCFG: ALT = stuff bit, run limit 5, no LFSR step
        wcfg  TAPCFG, R0
        li    R0, #0x18ED               ; CC0: tock & MIS, abort
        wcfg  CC0, R0
        li    R0, #mis
        wcfg  WV0, R0
        li    R0, #0x2E21               ; CC1: G_DRV | G_IDLE, call (relay; as guard @c1: bus idle)
        wcfg  CC1, R0
        li    R0, #drv
        wcfg  WV1, R0
        p0 <- 1
        li    S, #0
        tsync
        watch #2
.entry tidle
.code
.org ORG_TX
tbits:  @tick : p0 <- out               ; R1 bits from S[15], bytes reloaded from the host, stuff bits added
tsof:   jnrun tnext
        @tick : p0 <- q                 ; stuff bit
tnext:  add   R2, #-1                   ; bits left in this byte
        jnz   tcnt
        cmp   R0, #1                    ; bytes left
        jnc   tret
        jrx   tload
        jmp   starve                    ; the byte is not there: the frame is given up
tload:  watch #1                        ; relay off for the pair: an abort between them would unbalance the drain
        pullh S
        add   R0, #-1
        watch #3
        jhi   p1, drvj                  ; E_RX asked while the relay was off
        li    R2, #8
tcnt:   add   R1, #-1
        jnz   tbits
tret:   ret
drvj:   jmp   drv
starve: evt   #EV_BITERR
        jmp   terr

tidle:  @hrx  : pull R0                 ; NB; bit 7: 29-bit identifier
        li    S, #BIT - SPTX
        mov   C, S                      ; the sample point again (an earlier frame's CRC read moved it)
        @hrx  : pullh S                 ; B0: SOF ID10 ID9, or SOF ID28..23
        li    R2, #3
        li    R1, #14                   ; SOF + ID + RTR, + IDE: a mismatch shows at the tock
        cmp   R0, #0x80
        jnc   tstd
        add   R0, #-128
        li    R2, #7
        li    R1, #34                   ; SOF + ID + SRR + IDE + ID + RTR, + r1
tstd:   wrst
tc1:    @c1   : jhi p1, tc1             ; bus idle, and G_DRV low
        p0 <- out                       ; SOF
        tsync                           ; own bit grid
        sset  #G_TXA
        watch #3
        call  tsof                      ; arbitration field
arbend: call  tbits                     ; R1 = 0: control and data, up to the last byte
        li    S, #CCRC
        mov   C, S                      ; tock late in this bit
        li    R1, #15
        @tock : nop                     ; E_RX has stepped the LFSR with the last data bit
        .deadline CCRC - 1
        rcfg  S, LFSR_HI                ; CRC14 in S[15]
        call  tbits                     ; CRC sequence (and a stuff bit after it)
        li    S, #BIT - SPTX
        mov   C, S
        watch #2                        ; MIS off: the ACK slot is a wanted mismatch
        @tick : p0 <- 1                 ; CRC delimiter
        @tock : jlo p0, berr
        @tock : jhi p0, ackerr          ; ACK slot
        li    R1, #8                    ; ACK delimiter + EOF
teof:   @tock : jlo p0, berr
        add   R1, #-1
        jnz   teof
        evt   #EV_SENT
drain:  watch #2                        ; relay on at once: a lost frame's winner gets its ACK during a slow drain
        sclr  #G_TXA
drl:    add   R0, #-1                   ; drop the rest of an aborted frame
        jnc   tidle
        @hrx  : pull R1
        jmp   drl

mis:    watch #0                        ; bus != own bit at the sample point
        jhi   p0, berr                  ; own dominant bit read recessive: never a lost arbitration
        li    R1, #arbend
        cmp   R1, L
        jnz   berr
        evt   #EV_LOST                  ; arbitration lost: own pin is recessive, E_RX receives the winner
        jmp   drain
berr:   evt   #EV_BITERR
        jmp   terr
ackerr: evt   #EV_ACKERR
terr:   watch #0                        ; relay off: one flag, one event
        li    R1, #6                    ; active error flag from the next bit
te:     @tick : p0 <- 0
        add   R1, #-1
        jnz   te
        @tick : p0 <- 1
        jmp   drain

drv:    jlo   p1, dret                  ; G_IDLE rose: nothing to drive
        p0 <- 0                         ; E_RX asks for a dominant bit (ACK, flag)
        watch #2
dwt:    jhi   p1, dwt
        p0 <- 1
        jhi   p3, own_hit               ; own frame hit by an error flag only E_RX saw
dret:   ret                             ; idle: back to the interrupted wait
own_hit: evt  #EV_BITERR
        jmp   drain
.endif
