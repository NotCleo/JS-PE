; irig_rx.s - IRIG-B DC level shift receiver: pulse classes, element period check, reference marker, 1PPS (f12_design.md)
; modes: IRIG-B (ELEM_US 10000, default), other IRIG 200 pulse-width rates by ELEM_US
; words: 74 | max: ELEM_US 8 (ISS; IRIG-G needs 100) | engines: 1
; pins: p0 = IRIG in (ui_in[6], high = pulse; level translation external), p1 = 1PPS out (uo_out[7])
; mem: none
; host: one byte per element: 0 = zero / index marker, 1 = one, 2 = position identifier. evt 1 = the next byte is
;       the frame reference Pr (second of two identifiers); evt 2 = bad pulse width or element period (lock lost,
;       that element is not reported); evt 3 = no rise for two elements (lock lost). host/f12_layers.py irig_parse
; classes: width in tenths of the element: 1..3.5 zero, 3.5..6.5 one, 6.5..9.5 identifier; period 9..11
; 1PPS: once Pr has been seen, p1 rises with the input's rise that follows element 99 of the frame if that element
;       was an identifier (3..6 clk after the pad, ISS) and falls with the fall; it is a prediction: it does not
;       wait for Pr to be confirmed
; bound: the work after a fall is <= 200 clk (ISS), the shortest low time is 0.5 tenth

.equ CLK_HZ,  50000000
.equ ELEM_US, 10000
.equ ECLK,    CLK_HZ / 1000000 * ELEM_US
.equ PRE,     (ECLK > 32768) + (ECLK > 16 * 32768)
.equ ESTEP,   ECLK >> (4 * PRE)
.equ UNIT,    ESTEP / 10
.equ WMIN,    UNIT
.equ W01,     35 * ESTEP / 100 - WMIN
.equ W12,     65 * ESTEP / 100 - WMIN
.equ WMAX,    95 * ESTEP / 100 - WMIN
.equ PMIN,    9 * UNIT
.equ PSPAN,   2 * UNIT
.assert (2 * ESTEP <= 65535) & (UNIT >= 4), "ELEM_US"

.equ ENG,     1                 ; engine and load address: override with -D
.equ ORG,     64
.engine ENG
.pad uo7, p1
.init
        li    R0, #2 * ESTEP
        mov   P, R0                     ; wrap = loss of signal
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #6                    ; BIND01: p0 = ui_in[6]
        wcfg  BIND01, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
        li    R0, #lost
        wcfg  WV0, R0
        p1 <- 0
.entry start
.code
.org ORG
start:  li    R1, #255                  ; R1 = element index, 255 = not locked
        li    R2, #0                    ; R2 = previous class
        @rise p0 : tsync                ; first rise: no period to check
        watch #1
        jmp   high
next:   cmp   R1, #99
        jz    pps
        @rise p0 : mov R0, T
        jmp   per
pps:    @rise p0 : p1 <- 1
        mov   R0, T
per:    tsync
        mov   S, P
        sub   S, R0                     ; S = period
        li    R0, #PMIN
        sub   S, R0
        jnc   bad
        li    R0, #PSPAN
        cmp   R0, S
        jnc   bad
high:   @fall p0 : mov R0, T
        p1 <- 0
        mov   S, P
        sub   S, R0                     ; S = width
        li    R0, #WMIN
        sub   S, R0
        jnc   bad
        li    R0, #W12
        cmp   S, R0
        jc    ident
        cmp   R1, #255
        jz    nl
        add   R1, #1
nl:     li    R2, #0
        li    R0, #W01
        cmp   S, R0
        jnc   emit
        li    R2, #1
        jmp   emit
ident:  li    R0, #WMAX
        cmp   S, R0
        jc    bad
        cmp   R2, #2
        li    R2, #2
        jnz   count
        li    R1, #0                    ; two identifiers: this one is Pr
        @htx  : evt #1
        jmp   emit
count:  cmp   R1, #255
        jz    emit
        add   R1, #1
emit:   @htx  : push R2
        cmp   R1, #99
        jz    chk99
        cmp   R1, #100
        jnz   next
        jmp   bad
chk99:  cmp   R2, #2                    ; element 99 must be the identifier P0
        jz    next
bad:    li    R1, #255
        li    R2, #0
        p1 <- 0
        @htx  : evt #2
        jmp   next
lost:   watch #0
        p1 <- 0
        @htx  : evt #3
        jmp   start
