; irig_tx.s - IRIG-B DC level shift (B00x) transmitter: element grid and pulse widths on the chip (f12_design.md)
; modes: IRIG-B (ELEM_US 10000, default), other IRIG 200 pulse-width rates by ELEM_US (A: 1000, G: 100); PPS = 1:
;        the first element of a stream starts at a rising edge of p1
; words: 28 (PPS = 1: 31) | engines: 1
; max: ELEM_US 36 for widths 1..9, 18 for the IRIG widths 2 / 5 / 8 (ISS; IRIG-G needs 100). Below that the width
;      loop (about 20 clk per tenth) overruns the low time and pulses come out wrong with no report
; pins: p0 = IRIG out (uo_out[6], high = pulse; RS-422 or TTL driver external), p1 = PPS in (ui_in[7], PPS = 1)
; mem: none
; host: one byte per element = pulse width in tenths of the element (1..9; IRIG: 2 = zero / index marker, 5 = one,
;       8 = position identifier / reference). host/f12_layers.py irig_frame builds the 100 elements of one second
; reply: evt 1 = the line went idle (end of stream, or the host was late: the next byte starts a new grid)
; timing: element = ELEM_US by the timer (exact at 50 MHz for 10000 / 1000 / 100 us); the next byte must be in the
;         FIFO 200 clk before the element ends, later it moves that rise by up to 200 clk or ends the stream
; bound: every guard is armed before the timer event it waits for (the work between is <= 200 clk, ISS)

.equ CLK_HZ,  50000000
.equ ELEM_US, 10000
.equ ECLK,    CLK_HZ / 1000000 * ELEM_US
.equ PRE,     (ECLK > 65536) + (ECLK > 16 * 65536)
.equ ESTEP,   ECLK >> (4 * PRE)         ; timer steps per element
.equ UNIT,    ESTEP / 10
.equ PPS,     0
.equ LEAD,    15 - 14 * (PRE != 0)    ; first rise 16 clk (PRE >= 1: 2 steps) after the start
.assert (ESTEP <= 65535) & (UNIT >= 16 >> (4 * (PRE != 0))) & (ESTEP == UNIT * 10), "ELEM_US: a tenth must be whole steps"

.equ ENG,     0                 ; engine and load address: override with -D
.equ ORG,     16
.engine ENG
.pad uo6, p0
.init
        li    R0, #ESTEP - 1
        mov   P, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #0x0ECF               ; CC0: a host byte, or tick (the element is over)
        wcfg  CC0, R0
        li    R0, #0x0F00               ; CC1: always true (the guard inside the width loop)
        wcfg  CC1, R0
.if PPS
        li    R0, #7 << 8               ; BIND01: p1 = ui_in[7]
        wcfg  BIND01, R0
.endif
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        call  width
        li    R1, #LEAD                 ; a short first period, so the first rise is a tick like all others
        mov   P, R1
        li    R1, #ESTEP - 1
.if PPS
        li    R2, #8                    ; >= 5 (ISA 4): the guard is armed and waiting before the tick, so a
        tset  R2                        ; PPS edge from before does not count
        .deadline 6
        @tick : nop
        @rise p1 : tsync
.else
        tsync
.endif
        mov   P, R1                     ; the reload after the first tick
        @tick : p0 <- 1
high:   @tock : p0 <- 0
        @c0   : nop
        jnrx  last
        pull  R0
        call  width
        @tick : p0 <- 1
        jmp   high
last:   @htx  : evt #1
        jmp   idle
width:  li    R1, #ESTEP                ; C = ESTEP - n * UNIT: tock n tenths after a tick
        li    R2, #UNIT
w1:     @c1   : nop                     ; one guard per round: a bound per round
        sub   R1, R2
        add   R0, #-1
        jnz   w1
        mov   C, R1
        ret
