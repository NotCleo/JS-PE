; dman_tx.s - differential Manchester transmitter: start bit, data LSB first, frame end by silence (f12_design.md)
; code: an edge in the middle of every bit; ONE = 0 (IEEE 802.5): a 0 has a second edge at its start, a 1 none;
;       ONE = 1: the opposite. Polarity free: the receiver looks at edges only
; words: 15 | max: 3.5 Mbit/s (HALF >= 7, ISS) | engines: 1
; pins: p0 = line out (uo_out[6]; driver or transformer external)
; mem: none
; host: the bytes of one frame back to back, sent LSB first (stream FIFO 4 deep: the next byte must be there when
;       a byte ends, a byte every 8 bit times); the first byte starts the frame
; line: held at its last level between frames; frame = start bit (a 1: no edge before its middle) + 8 bits per
;       byte; the frame ends when no byte is waiting at the end of a byte; then >= 3 bit times of silence (the
;       receiver's end and quiet time) before the next frame
; reply: evt 1 = frame sent (a late byte therefore splits a frame in two, each with its evt 1)
; bound: every guard is armed <= 6 clk after the previous half-bit tick (HALF >= 7 clk)

.equ CLK_HZ,  50000000
.equ BAUD,    1000000
.equ HALF,    CLK_HZ / (2 * BAUD)
.equ FRAC,    (CLK_HZ % (2 * BAUD)) * 256 / (2 * BAUD)
.equ ONE,     0
.assert (HALF >= 7) & (HALF <= 65535) & ((ONE == 0) | (ONE == 1)), "HALF >= 7 clk: lower BAUD or raise CLK_HZ"

.equ ENG,     0                 ; engine and load address: override with -D
.equ ORG,     16
.engine ENG
.pad uo6, p0
.init
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x0517 | (1 - ONE) << 7  ; SHCFG: 8 bits, LSB first, diff (`out` toggles), apull; inv: ONE = 0
        wcfg  SHCFG, R0
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S
        tsync
        @tick : nop                     ; start bit: no edge at its start (the host fills the FIFO)
        @tick : p0 <- t                 ; its middle
        loop {                          ; apull: goes on while the next byte is there at the end of a byte
          @tick : p0 <- out             ; bit start: an edge for a 0 (ONE = 0)
          @tick : p0 <- t               ; middle
        }
        .deadline 6
        @tick : p0 <- t                 ; middle of the last bit
        @tick : nop                     ; 3 bits of silence
        @tick : nop
        @tick : nop
        @tick : nop
        @tick : nop
        @tick : nop
        @htx  : evt #1
        jmp   idle
