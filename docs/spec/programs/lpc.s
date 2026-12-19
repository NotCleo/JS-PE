; lpc.s - Low Pin Count bus host: I/O read and I/O write cycles with wait states. Flexibility trial, pool row 13
;         (lpc_design.md). Not designed in.
; words: 136 + 8 | engines: 2 (E0 LAD, E1 LCLK and LFRAME#), each with every second memory slot: E2, E3 stay stopped
; pins: E0 p0..p3 = LAD[0..3] (uio[0..3]), driven or released, external pull-ups; E1 p0 = LCLK (uio[4]), p1 = LFRAME#
;       (uio[5]). LRESET# is a host GPIO
; rate: PER clk per LCLK, 64 = 781 kHz at 50 MHz; LCLK never stops
; timing: LAD and LFRAME# change 4..9 clk after a rising LCLK edge; LAD is read 5..17 clk after one (a peripheral
;       drives it <= 11 ns behind the edge and holds it for the whole clock)
; host, per cycle: 4 bytes = two words, low byte first, 8 nibbles in wire order (host/trial_layers.py lpc_read,
;       lpc_write): START 0, cycle type, address high nibble first, then for a write the data low nibble first
; reply: read: the data byte with its nibbles swapped; then event 1 if the SYNC was 1010 (error); then event 0 = cycle
;       done. Event 2 = no SYNC in 3 clocks, event 3 = the 262nd wait clock: cycle aborted (LFRAME# low for 4 clocks,
;       LAD 1111). A host that does not read holds back the next cycle, never a running one
; limit (ISS, all 4 slot phases): PER 44 = 1.14 MHz is the shortest tried, and works. PER must be even

.equ PER,    64
.assert PER % 2 == 0, "PER must be even: LCLK is made of two halves"
.equ LIMIT,  0x2FFF             ; a wait clock costs 0x2F, a clock without SYNC 0x1000

.equ ENG,    0                  ; engines and load addresses: override with -D
.equ ENG_CK, 1
.equ ORG,    352
.equ ORG_CK, 496
.slots ENG, ENG_CK, ENG, ENG_CK

; ---------------- LAD ----------------
.engine ENG
.pad uio0, p0
.pad uio1, p1
.pad uio2, p2
.pad uio3, p3
.init
        li    R0, #PER - 1
        mov   P, R0
        li    R0, #12                   ; BIND01: p0 = LCLK (uio_in[4]), for the first edge only
        wcfg  BIND01, R0
        li    R0, #0x0B0A               ; BIND23: p2 = uio_in[2], p3 = uio_in[3]
        wcfg  BIND23, R0
        li    R0, #0x0F                 ; SHCFG values: 16 bits, MSB first; input p0
        mov   L, R0
        wcfg  SHCFG, R0
        li    R1, #0x4F                 ; input p2
        li    R2, #0x2F                 ; input p1
        p0 <- z
        p1 <- z
        p2 <- z
        p3 <- z
        sclr  #0
.entry lad
.code
.org ORG
lad:    @rise p0 : nop
        @rise p0 : tsync                ; from here a tick follows every rising LCLK edge
        li    R0, #0x0908               ; BIND01: p0 = uio_in[0], p1 = uio_in[1]
        wcfg  BIND01, R0
idle:   @hrx  : pull S
        @hrx  : pullh S
        @hrx  : pull C
        @hrx  : pullh C
        sclr  #1
        sclr  #2
        li    R0, #0x0200
        tst   R0, S
        jz    go
        sset  #1                        ; a write
go:     @tick : sset #0                 ; LFRAME# low from the next edge on
        @tick : p3 <- out               ; START
        p2 <- out
        p1 <- out
        p0 <- out
        sclr  #0
        @tick : p3 <- out               ; cycle type and direction
        p2 <- out
        p1 <- out
        p0 <- out
        @tick : p3 <- out               ; address
        p2 <- out
        p1 <- out
        p0 <- out
        @tick : p3 <- out
        p2 <- out
        p1 <- out
        p0 <- out
        mov   S, C
        @tick : p3 <- out
        p2 <- out
        p1 <- out
        p0 <- out
        @tick : p3 <- out
        p2 <- out
        p1 <- out
        p0 <- out
        li    R0, #LIMIT                ; flags of `tst` stay
        mov   C, R0
        jz    tar
        @tick : p3 <- out               ; write data, low nibble first
        p2 <- out
        p1 <- out
        p0 <- out
        @tick : p3 <- out
        p2 <- out
        p1 <- out
        p0 <- out
tar:    @tick : p3 <- 1, p1 <- 1        ; turn-around: one clock high, one released
        p2 <- 1, p0 <- 1
        @tick : p3 <- z
        p2 <- z
        p1 <- z
        p0 <- z
sync:   li    S, #0
        li    R0, #0x6F                 ; SHCFG: input p3
        @tick : nop
        wcfg  SHCFG, R0
        shin
        wcfg  SHCFG, R1
        shin
        wcfg  SHCFG, R2
        shin
        wcfg  SHCFG, L
        shin
        cmp   S, #0                     ; ready
        jz    ready
        cmp   S, #5                     ; short wait
        jz    wait
        cmp   S, #6                     ; long wait
        jz    wait
        cmp   S, #10                    ; done, with an error
        jz    err
        li    S, #0x1000                ; nobody drives LAD (or a reserved value)
        sub   C, S
        jc    sync
        @htx  : evt #2
        jmp   abort
wait:   sub   C, R2
        jc    sync
        @htx  : evt #3
abort:  @tick : sset #0
        @tick : nop
        @tick : nop
        @tick : p3 <- 1, p1 <- 1
        p2 <- 1, p0 <- 1
        @tick : sclr #0
        @tick : nop
        @tick : p3 <- z
        p2 <- z
        p1 <- z
        p0 <- z
        jmp   idle
err:    sset  #2
ready:  rcfg  R0, SIG
        shr   R0, R0
        shr   R0, R0                    ; carry = flag 1: a write has no data here
        jc    end
        li    R0, #0x6F
        li    S, #0
        @tick : nop                     ; low nibble
        wcfg  SHCFG, R0
        shin
        wcfg  SHCFG, R1
        shin
        wcfg  SHCFG, R2
        shin
        wcfg  SHCFG, L
        shin
        @tick : nop                     ; high nibble
        wcfg  SHCFG, R0
        shin
        wcfg  SHCFG, R1
        shin
        wcfg  SHCFG, R2
        shin
        wcfg  SHCFG, L
        shin
        @htx  : push S
end:    @tick : nop                     ; the peripheral's turn-around clocks
        @tick : nop
        rcfg  R0, SIG
        li    S, #4
        tst   R0, S
        jz    ok
        @htx  : evt #1
ok:     @htx  : evt #0
        jmp   idle

; ---------------- LCLK, LFRAME# ----------------
.engine ENG_CK
.pad uio4, p0
.pad uio5, p1
.init
        li    R0, #PER / 2 - 1
        mov   P, R0
        li    R0, #0x1000               ; BIND23: p3 = flag G0
        wcfg  BIND23, R0
        p0 <- 0, p1 <- 1
.entry ck
.code
.org ORG_CK
ck:     tsync
rise:   @tick : p0 <- 1
        jhi   p3, frame
        p1 <- 1
        jmp   fall
frame:  p1 <- 0
fall:   @tick : p0 <- 0
        jmp   rise
