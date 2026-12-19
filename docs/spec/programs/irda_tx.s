; irda_tx.s - IrDA SIR transmitter: a pulse of 3/16 bit for every 0 bit, nothing for a 1 (uart_options_design.md)
; words: 10 | clk/bit: BIT, pulse PULSE | max: SIR 115200 baud as written; 1.78 Mbaud (BIT >= 28, PULSE >= 5, ISS)
; engines: 1 | pins: p0 = TXD (uo_out[0], to the LED driver of an SIR transceiver, pulse high; idle low) | mem: none
; options: BAUD (>= 763), PULSE (clk; default 3/16 of a bit), INV
; format: 8N1 as SIR: start bit pulse, 8 data bits LSB first, no pulse in the stop bit
; host: one byte per character; characters back to back while the host keeps up
; timing: a pulse starts on the bit grid (timer tick) and ends PULSE clk later (tock)

.equ CLK_HZ, 50000000
.equ BAUD,   115200
.equ BIT,    CLK_HZ / BAUD
.equ FRAC,   (CLK_HZ % BAUD) * 256 / BAUD
.equ PULSE,  (BIT * 3 + 8) / 16
.equ INV,    0
.assert (BIT <= 65535) & (PULSE >= 4) & (PULSE < BIT / 2), "BIT / PULSE"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.if INV
.pad uo0, p0, inv
.else
.pad uo0, p0
.endif
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - PULSE
        mov   C, R0                     ; tock = PULSE clk after a tick
.if FRAC
        li    R0, #FRAC
        wcfg  TCFG, R0
.endif
        li    R0, #0x97                 ; SHCFG: 8 bits, LSB first, inverted (a 0 bit drives the pulse)
        wcfg  SHCFG, R0
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : nop
        tsync
tx:     pull  S
        @tick : p0 <- 1                 ; start bit pulse
        loop  {
          @tock : p0 <- 0               ; end of the pulse
          @tick : p0 <- out             ; next data bit
        }
        @tock : p0 <- 0
        @tick : nop                     ; stop bit: no pulse
        .assume armed BIT - PULSE - 6
        .deadline 10, tx
        jrx   tx
        jmp   idle
