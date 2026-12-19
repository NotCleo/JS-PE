; spi_chain.s - daisy-chain SPI device (spi_options_design.md): a WL-bit shift register between DIN and DOUT. CS low:
;               DOUT sends the status word, then DIN delayed by WL clocks; CS high: the last WL bits received are
;               latched and sent to the host
; words: 22 (WL > 8: 24) | clk/bit: external | max SCK: 5 MHz (T 10 clk, ISS data test, ideal pads; DOUT 3..4 clk +
;        pad after the falling edge, so the downstream setup is T / 2 - 4 clk - pad) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = DOUT (uio[2]), p3 = DIN (uio[1], shift input)
; modes: 0 and 3 as written; 1 and 2 with MODE12 = 1 (SCK inverted in BIND01). DOUT changes on the launch edge and is
;        released while CS is high. CSHI = 1: CS active high. WL 2..16, MSB first
; host: sends the status word at any time while CS is high (one byte, or two low first for WL > 8); it is kept until
;       replaced. Per CS frame: the latched word (one byte, or low and high); evt 1 in front of it = CS rose inside a
;       word (the frame was not a multiple of WL clocks; the latched word is the last WL bits all the same)
; rule: CS high >= 40 clk before the next frame; first SCK edge >= 20 clk after CS falls; CS rises >= 8 clk after
;       the last SCK edge. A status word that arrives while CS falls is used by that frame (WL > 8: that frame is
;       skipped and the word serves the next)
; late: a frame is served only if CS was seen inactive and then selecting: one that starts while the engine waits for
;       the host (full FIFO, second status byte) is skipped whole (DOUT released, nothing latched or reported)

.equ MODE12, 0                  ; 1 for SPI modes 1 and 2
.equ CSHI,   0
.equ WL,     8                  ; 2..16
.assert (WL >= 2) & (WL <= 16), "WL"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.pad uio2, p2
.init
        li    R0, #(11 | (MODE12 << 5)) | ((8 | (CSHI << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #9 << 8               ; BIND23: p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x60 | (WL - 1)      ; SHCFG: MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1, abort
        wcfg  CC0, R0
        li    R0, #0x0DF1               ; CC1: guard only: CS low (not p1) or a host byte
        wcfg  CC1, R0
        li    R0, #latch
        wcfg  WV0, R0
        li    R0, #0                    ; R0: status word
.entry idle
.code
.org ORG
idle:   p2 <- z
        watch #0
chk:    jhi   p1, wait                  ; a frame that was not waited for is never joined
        @rise p1 : nop
wait:   @c1   : jlo p1, sel             ; selected, or a new status word
        @hrx  : pull R0
.if WL > 8
        @hrx  : pullh R0
        jmp   chk                       ; the second byte may have waited
.else
        jmp   wait
.endif
sel:    mov   S, R0
        wrst
        p2 <- d                         ; DOUT: the status word's MSB
        watch #1                        ; CS rise -> latch
word:   @rise p0 : shin                 ; first bit of a word (the loop must end on a sampling edge)
        loop {
          @fall p0 : p2 <- d
          @rise p0 : shin
        }
        @fall p0 : p2 <- d
        jmp   word
latch:  p2 <- z
        watch #0
        jnw   full
        @htx  : evt #1                  ; CS rose inside a word
full:   @htx  : push S
.if WL > 8
        @htx  : pushh S
.endif
        jmp   chk
