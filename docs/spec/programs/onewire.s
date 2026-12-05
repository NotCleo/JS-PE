; onewire.s - 1-Wire bus master: reset / presence, 1..8 bit slots (read = write 1), CRC-8 on the shared LFSR;
;             standard and overdrive timing set by the host (extras_design.md)
; words: 56 | slot: 70.24 us standard (14.2 kbit/s), 8.64 us overdrive (116 kbit/s) with the host/extras_layers.py
;        timing (ISS; +0.8 us between bytes) | engines: 1
; pins: p0 = DQ (uio[4], open drain, external pull-up; DQPAD selects another uio pad)
; mem: none. The shared LFSR: not with another LFSR user on the chip
; host: command byte, then its bytes; one reply per command except 0x0A:
;   0x00 + TMSP (2), TREST (2): reset pulse of P clk, presence sampled TMSP clk after the release, then TREST clk
;        -> evt 1 presence, evt 2 no presence, evt 3 line stuck low (before the pulse, or still low after TREST)
;   0x01..0x08 + data: that many slots, data LSB first (read: send 1 bits) -> byte of sampled bits, LSB = first slot
;        (n < 8: bits above n are 0)
;   0x09: -> CRC-8 (x^8 + x^5 + x^4 + 1, reflected) of every sampled bit since the last 0x09, then cleared:
;        0 after a ROM or scratchpad followed by its CRC byte
;   0x0A (any command >= 10) + V1, V2, C, P (2 bytes each, low first): slot and reset timing in clk
; slot: fall at t = 0; DQ released at V1 - C if the bit is 1; sampled at V1; released at V1 + V2 - C; next slot from
;       V1 + V2 on (any later is legal: the host may pause anywhere). V1 - C >= 8 clk, C >= 8 clk, V2 > C + 8
;       standard: V1 700, C 400, V2 2800 (release 6 us, sample 14 us, low 62 us), P 24000 (480 us), TMSP 3500,
;       TREST 20500; overdrive: V1 95, C 45, V2 325 (1 us, 1.9 us, 7.5 us), P 3500 (70 us), TMSP 425, TREST 2000
; limits: DQ must read high TMSP / TREST after its release (pull-up rise time); replies wait for a free host FIFO
; bound: tock guard armed <= 5 clk after each tset; no polling loop (every wait is a timer tick or the host)

.equ DQPAD, 4
.equ V1,    700                 ; standard speed defaults (clk at 50 MHz)
.equ TC,    400
.equ V2,    2800
.equ TRSTL, 24000
.assert (V1 - TC >= 8) & (TC >= 8) & (V2 > TC + 8) & (TRSTL <= 65535), "slot timing"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if DQPAD == 4
.pad uio4, p0, od
.else
.if DQPAD == 7
.pad uio7, p0, od
.else
.pad uio2, p0, od
.assert DQPAD == 2, "DQPAD 2, 4 or 7"
.endif
.endif
.init
        li    R0, #8 + DQPAD            ; BIND01: p0 = DQ
        wcfg  BIND01, R0
        li    R0, #0x0A00               ; CC0 = level p0 (guard c0)
        wcfg  CC0, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R0, #0x8C                 ; right-form LFSR, reflected x^8 + x^5 + x^4 + 1
        wcfg  POLY_LO, R0
        li    R0, #1
        wcfg  LFCFG, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_LO, R0
        wcfg  LFSR_HI, R0
        li    R1, #V1
        li    R2, #V2
        li    R0, #TC
        mov   C, R0
        li    R0, #TRSTL
        mov   P, R0
        p0 <- 1                         ; released before the pad is enabled
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; command
        cmp   R0, #1
        jnc   rst
        cmp   R0, #9
        jc    other
        add   R0, #15                   ; SHCFG: LSB first, input p0, word = n bits
        wcfg  SHCFG, R0
        @hrx  : pull S
bit:    p0 <- 0                         ; slot start
        tset  R1
        .deadline 5
        @tock : p0 <- d                 ; a 1 releases here
        @tick : shin                    ; sample (steps the CRC)
        tset  R2
        .deadline 5
        @tock : p0 <- 1                 ; a 0 releases here
        @tick : nop                     ; end of the slot and recovery
        jw    bit
reply:  @htx  : push S
        jmp   idle
other:  cmp   R0, #9
        jnz   timing
        rcfg  S, LFSR_LO
        li    R0, #0
        wcfg  LFSR_LO, R0
        jmp   reply
timing: @hrx  : pull R1
        @hrx  : pullh R1
        @hrx  : pull R2
        @hrx  : pullh R2
        @hrx  : pull C
        @hrx  : pullh C
        @hrx  : pull P
        @hrx  : pullh P
        jmp   idle
rst:    @hrx  : pull R0                 ; TMSP, TREST (all taken before the line moves)
        @hrx  : pullh R0
        @hrx  : pull S
        @hrx  : pullh S
        jlo   p0, stuck
        p0 <- 0
        tset  P
        .deadline 5
        @tick : p0 <- 1
        tset  R0
        .deadline 5
        @tick : jhi p0, none            ; presence = a device holds the line low
        li    R0, #1
        jmp   end
none:   li    R0, #2
end:    tset  S
        .deadline 5
        @tick : jlo p0, stuck
        cmp   R0, #1
        jnz   e2
        @htx  : evt #1
        jmp   idle
e2:     @htx  : evt #2
        jmp   idle
stuck:  @htx  : evt #3
        jmp   idle
