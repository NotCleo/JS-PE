; quad.s - quadrature encoder decoder, 4x counting, position read on request (extras_design.md)
; words: 39 | engines: 1
; pins: p0 = A (ui_in[5]), p1 = B (ui_in[6]); APIN, BPIN select other ui_in pads. A leading B counts up
; mem: none
; host: any byte = read: the 16-bit position (low byte first, two's complement, wraps). One read outstanding at a
;       time: send the next byte after both reply bytes arrived. Position 0 at the start
; method: A xor B toggles on every step, so each state waits for the other parity on the condition cell and reads A:
;         the state (position of the code) gives B, A gives the direction. Both inputs changing at once is not a
;         step: it is not seen, and the next step resynchronizes (the count is then off by up to 4)
; limits: edges >= 24 clk apart (about 2 M steps/s); a read holds the decoder (edges then >= 56 clk apart, measured)
; bound: no deadline needed: level guards (a late guard still sees the level)

.equ APIN,  5
.equ BPIN,  6

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.init
        li    R0, #APIN | (BPIN << 8)   ; BIND01: p0 = A, p1 = B
        wcfg  BIND01, R0
        li    R1, #0x10                 ; CC0 values: selA p0, selB p1
        lih   R1, #0x06                 ; R1: A xor B
        li    R2, #0x10
        lih   R2, #0x09                 ; R2: A xnor B
        li    R0, #0x2A0F               ; CC1: level hrx, call
        wcfg  CC1, R0
        li    R0, #rd & 255
        lih   R0, #rd >> 8
        mov   P, R0
        wcfg  WV1, R0
        li    R0, #0                    ; position
        li    S, #0
        watch #2
.entry start
.code
.org ORG
start:  jhi   p0, a1
        jhi   p1, s01
        jmp   s00
a1:     jhi   p1, s11
        jmp   s10
s00:    wcfg  CC0, R1                   ; wait for odd parity
        @c0   : jhi p0, u0              ; A rose: up
        add   R0, #-1
        jmp   s01
u0:     add   R0, #1
s10:    wcfg  CC0, R2                   ; wait for even parity
        @c0   : jhi p0, u1              ; A still high: B rose: up
        add   R0, #-1
        jmp   s00
u1:     add   R0, #1
s11:    wcfg  CC0, R1
        @c0   : jhi p0, d2              ; A still high: B fell: down
        add   R0, #1
        jmp   s01
d2:     add   R0, #-1
        jmp   s10
s01:    wcfg  CC0, R2
        @c0   : jhi p0, d3              ; A rose: down
        add   R0, #1
        jmp   s00
d3:     add   R0, #-1
        jmp   s11
rd:     watch #0                        ; watcher 1: a host byte
        mov   S, L
        cmp   S, P                      ; L inside this routine: a call that came during the way out
        jc    serve
        mov   C, S                      ; the return into the decoder
serve:  pull  S
        @htx  : push R0
        @htx  : pushh R0
        watch #2
        jrx   rd                        ; queued while not watched: no new edge would call for it
        mov   L, C
        ret
