; ir_tx.s - infrared transmitter: carrier (38 kHz, duty 1/3) gated by mark / space lengths from the host; NEC, RC5,
;           RC6, Sony or any other envelope is built on the RP2350 (extras_design.md)
; words: 15 | carrier: 36..40 kHz as -D CARRIER, period fraction (+-1 clk), high 1/3 | engines: 1
; pins: p0 = IR LED driver input (uo_out[6]; IPIN 7 = uo_out[7]), high = LED on, idle low
; mem: none
; host: per pair 4 bytes: mark length (carrier periods, >= 1, low byte first), then space length (periods, 0..65535)
;       (host/extras_layers.py ir_stream). Send a whole frame as one write: the 4-byte FIFO plus link flow control
;       keep pace. A late byte only lengthens a space (the output stays low)
; timing: a mark is exactly N carrier pulses, the grid restarted per mark (first pulse up to 5 clk short); a space
;         lasts its length in periods plus <= 25 clk
; bound: no deadline needed: a tick is >= 438 clk after the compare, a space step >= 1315 clk

.equ CLK_HZ,  50000000
.equ CARRIER, 38000
.equ PER,     CLK_HZ / CARRIER
.equ FRAC,    (CLK_HZ % CARRIER) * 256 / CARRIER
.equ HIGH,    PER / 3
.equ IPIN,    6
.assert (HIGH >= 8) & (PER <= 65535), "carrier range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if IPIN == 6
.pad uo6, p0
.else
.pad uo7, p0
.assert IPIN == 7, "IPIN 6 or 7"
.endif
.init
        li    R0, #PER - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #PER - HIGH           ; tock HIGH clk after a tick
        mov   C, R0
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; mark length
        @hrx  : pullh R0
        tsync
        p0 <- 1
mark:   @tock : p0 <- 0
        add   R0, #-1
        jz    space
        @tick : p0 <- 1
        jmp   mark
space:  @hrx  : pull R0                 ; space length
        @hrx  : pullh R0
s:      @tick : nop                     ; the first tick ends the last mark period
        add   R0, #-1
        jc    s                         ; length + 1 ticks
        jmp   idle
