; spw_rx.s - SpaceWire bit receiver: clock recovered from D xor S, raw bytes to the host (f12_design.md)
; words: 4 | max: 25 Mbit/s (2 clk per bit; ISS with ideal edges, which still decodes at 1.5 clk: no margin for D / S
;        skew there) | engines: 1
; rate over the host link: one byte per 8 bits must leave: at link bit time 4 clk the raw link carries 10 Mbit/s of
;        line bits (HOSTIF 8, not measured with this program); above that only bursts of a few bytes (4-entry FIFO)
; pins: p0 = D (ui_in[6]), p1 = S (ui_in[5]); the LVDS receivers are external
; mem: none
; host: one byte per 8 line bits, first bit in bit 0, from the first edge after the start; no events. The host finds
;       the first Null, aligns, checks parity and splits characters (host/f12_layers.py spw_parse). The last 1..7 bits
;       of a burst stay in the shifter: the transmitter's trailing Null covers them
; NOT built: character handling, parity and disconnect detection on the chip

.equ ENG,     1                 ; engine and load address: override with -D
.equ ORG,     64
.engine ENG
.init
        li    R0, #6 | (5 << 8)         ; BIND01: p0 = ui_in[6] (D), p1 = ui_in[5] (S)
        wcfg  BIND01, R0
        li    R0, #0x0610               ; CC0: p0 xor p1
        wcfg  CC0, R0
        li    R0, #0x0910               ; CC1: not (p0 xor p1)
        wcfg  CC1, R0
        li    R0, #0x0217               ; SHCFG: 8 bits, LSB first, input p0, auto-push
        wcfg  SHCFG, R0
.entry rx
.code
.org ORG
rx:     loop {
          @c0 : shin                    ; a bit = a change of D xor S
          @c1 : shin
        }
        push  S                         ; host FIFO was full: byte dropped, OVR reports it
        jmp   rx
