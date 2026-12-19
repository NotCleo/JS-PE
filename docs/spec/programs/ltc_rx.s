; ltc_rx.s - SMPTE LTC receiver: biphase mark bit recovery, sync word search, 8 bytes per frame (f12_design.md)
; modes: FPS 24, 25 or 30 (default); NTSC = 1: 29.97 frames/s. speed 0.8 .. 1.33 x nominal (ideal edges)
; words: 21 | max: 1 Mbit/s of biphase mark (BIT >= 50, ISS); LTC is 80 x FPS bit/s | engines: 1
; pins: p0 = LTC in (ui_in[6]; level shifter / comparator external); polarity free
; mem: none
; host: per frame bits 0..63 as 8 bytes, LSB first, then evt 1 (sync word 0011 1111 1111 1101 found after them);
;       evt 2 = a frame broken off (no sync word after 64 bits, or no edge for 1.25 bit): its bytes are to be
;       dropped; then the search starts again. Fields, flags, user bits and the parity bit on the host
;       (host/f12_layers.py ltc_parse). Played backwards (sync word reversed) is not decoded
; RX: as psi5_rx.s with the start edge of every bit as the clock: edge-started window, tock 3/4 bit later samples
;     the second half of the bit; `diff` + `inv`: equal levels 1 bit apart = a 1. No edge for 1.25 bit: the next
;     edge is a bit start again, so the search needs no separate hunt
; bound: every guard is armed < 1 bit after the previous sample (BIT >= 50 clk)

.equ CLK_HZ,  50000000
.equ FPS,     30
.equ NTSC,    0
.equ DEN,     1000 + NTSC
.equ RATE,    80 * FPS * 1000
.equ BIT,     (CLK_HZ * DEN + RATE / 2) / RATE
.equ SYNC,    0xBFFC                        ; bits 64..79 as they stand in S after 16 LSB-first samples
.assert (BIT >= 50) & (BIT + BIT / 4 <= 65535) & ((NTSC == 0) | (FPS == 30)), "BIT >= 50 clk, 1.25 BIT <= 65535"

.equ ENG,     1                 ; engine and load address: override with -D
.equ ORG,     64
.engine ENG
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot length 1.25 bit: no bit-start edge
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the bit-start edge
        li    R0, #6                    ; BIND01: p0 = ui_in[6]
        wcfg  BIND01, R0
        li    R0, #0x019F               ; SHCFG: 16 bits, LSB first, input p0, inv, diff
        wcfg  SHCFG, R0
        li    R0, #0x4C00               ; TCFG: windowed sync on both edges
        wcfg  TCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (no bit-start edge)
        wcfg  CC0, R0
        li    R2, #SYNC
        li    R0, #0
        mov   S, R0                     ; the search compares all 16 bits from the first sample on
.entry hunt
.code
.org ORG
lost:   @htx  : evt #2
hunt:   li    R0, #hunt                 ; a missing edge while searching: search on
        wcfg  WV0, R0
        watch #1
search: @tock : shin
        cmp   S, R2
        jnz   search
        li    R0, #lost                 ; in a frame: a missing edge breaks it off
        wcfg  WV0, R0
frame:  wrst
        li    R1, #4
word:   loop { @tock : shin }           ; 16 bits
        @htx  : push S
        @htx  : pushh S
        add   R1, #-1
        jnz   word
        loop { @tock : shin }           ; bits 64..79
        cmp   S, R2
        jnz   lost
        @htx  : evt #1
        jmp   frame
