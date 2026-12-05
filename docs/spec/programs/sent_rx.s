; sent_rx.s - SENT (SAE J2716) receiver: sync pulse calibration, nibble values, CRC-4 (extras_design.md)
; words: 77 | tick 3..90 us (TICK_NS selects the timer prescale) | engines: 1
; pins: p0 = SENT (ui_in[RPIN], idle high; a 5 V sensor needs a level divider)
; mem: none. The shared LFSR: not with another LFSR user on the chip (so not with sent_tx.s)
; host: per frame the nibbles as bytes (status, NIB data, CRC), then evt 1 = CRC good or evt 2 = CRC bad; evt 3 = a
;       pulse outside 12..27 ticks (frame dropped; if that pulse is itself a sync it is used)
; rules: sync accepted from 42 to 70 ticks of the nominal TICK_NS (+-25 %); tick unit = sync / 56 of the same frame
;        (tested: tick error +-20 %, pulse jitter +-0.2 tick); CRC: seed 5, x^4 + x^3 + x^2 + 1, data nibbles only,
;        with the 4 augmenting zeros (J2716 recommended form); a pause pulse is skipped by the sync search
; bound: no deadline needed: the work after a fall is <= 540 clk (default slot map, measured) and a pulse is >= 12
;        ticks (1800 clk at 3 us and 50 MHz; so a slowed clock needs >= 57 clk per tick at -20 %)
; long pulses: whatever does not fit 16 bits as 8 * length + 4 ticks is a bad pulse (valid ones fit: SMAX < 16600)
; pause: a legal pause pulse of 42..70 ticks passes the sync test; the real sync after it then reads as a bad pulse:
;        one spurious evt 3, then that sync is used and no frame is lost
; late host: a byte left unread while the next pulses end (H_TX full) delays a capture: that frame fails (evt 2 / 3,
;        except for a CRC collision); the receiver recovers at the next sync

.equ CLK_HZ,  50000000
.equ TICK_NS, 3000
.equ PRE,     (TICK_NS > 4500) + (TICK_NS > 70000)     ; timer /1 up to 4.5 us, /16 up to 70 us, else /256
.equ STEP,    (1 << (4 * PRE)) * (1000000000 / CLK_HZ)  ; ns per timer step
.equ SMIN,    42 * TICK_NS / STEP
.equ SMAX,    70 * TICK_NS / STEP
.equ NIB,     6                 ; data nibbles 1..6
.equ RPIN,    6
.assert (NIB >= 1) & (NIB <= 6) & (TICK_NS / STEP >= 7) & (SMAX < 16600), "NIB / tick range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.init
        li    R0, #RPIN                 ; BIND01: p0 = SENT pad
        wcfg  BIND01, R0
        li    R0, #0x0003               ; SHCFG: 4 bits, MSB first
        wcfg  SHCFG, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R0, #0                    ; left-form LFSR, x^4 + x^3 + x^2 + 1 in the top nibble
        wcfg  LFCFG, R0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        li    R0, #0xD000
        wcfg  POLY_HI, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #0xFFFF
        mov   P, R0                     ; free-running: pulse length = difference of two readings
        li    R1, #0
.entry start
.code
.org ORG
start:  tsync
hunt:   @fall p0 : mov R0, T
        mov   S, R1
        mov   R1, R0
        sub   S, R0                     ; S = pulse length in steps
chk:    li    R0, #SMIN
        cmp   S, R0
        jnc   hunt
        li    R0, #SMAX + 1
        cmp   S, R0
        jc    hunt
        mov   R2, S                     ; sync: R2 = 8 ticks = sync / 7 (1/8 + 1/64 + 1/512 + 1/4096)
        shr   S, S
        shr   S, S
        shr   S, S
        add   R2, S
        shr   S, S
        shr   S, S
        shr   S, S
        add   R2, S
        shr   S, S
        shr   S, S
        shr   S, S
        add   R2, S
        add   R2, #4                    ; round
        shr   R2, R2
        shr   R2, R2
        shr   R2, R2
        li    R0, #NIB + 2              ; status, data, CRC
        mov   L, R0
nib:    @fall p0 : mov R0, T
        mov   S, R1
        mov   R1, R0
        sub   S, R0
        mov   C, S                      ; kept: this pulse may be the next sync
        add   S, S
        jc    bad                       ; 8 * length leaves 16 bits only far above 27 ticks
        add   S, S
        jc    bad
        add   S, S
        jc    bad
        shr   R0, R2                    ; half of 8 ticks, for rounding
        add   R0, S                     ; 8 * length + 4 ticks
        jc    bad
        li    S, #0
        add   S, #-13
k:      @htx  : nop
        add   S, #1
        sub   R0, R2
        jc    k                         ; S = length in ticks - 12
        cmp   S, #16
        jc    bad
        @htx  : push S
        mov   R0, L
        add   R0, #-1
        mov   L, R0
        cmp   R0, #NIB + 1
        jz    preset                    ; the status nibble is not in the CRC
        loop { @htx : p1 <- out }       ; no pad on p1: steps the LFSR with the nibble
        cmp   R0, #1
        jc    nib
        rcfg  S, LFSR_HI                ; 0 after the CRC nibble of a good frame
        cmp   S, #1
        jc    crcbad
        @htx  : evt #1
        jmp   hunt
crcbad: @htx  : evt #2
        jmp   hunt
preset: li    R0, #0x3000               ; T[5]: the seed behind 4 augmenting zeros
        wcfg  LFSR_HI, R0
        jmp   nib
bad:    @htx  : evt #3
        mov   S, C
        jmp   chk
