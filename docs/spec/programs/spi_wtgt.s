; spi_wtgt.s - SPI target for one 24- or 32-bit word per CS frame (spi_options_design.md): full duplex, the response
;              word comes from the host, the received word goes to the host after CS rises
; words: 29 | clk/bit: external | max SCK: 4.16 MHz (T 12 clk, ISS data test) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = MISO (uio[2]), p3 = MOSI (uio[1], shift input)
; modes: 0 and 3 as written; 1 and 2 with MODE12 = 1 (SCK inverted in BIND01). MSB first. CSHI = 1: CS active high.
;        MISO follows the shifter (changes 4-5 clk + pad after each sampling edge), released while CS is high
; word: two shifter halves of BITS / 2 bits, the most significant first
; host: response = 4 bytes (high half low byte, high half high byte, low half low byte, low half high byte), sent
;       while CS is high, kept until replaced (0 after RUN). Per complete frame: the received word in the same 4
;       bytes. evt 1 = CS rose before BITS clocks (nothing else for that frame). Clocks after BITS are ignored
; rule: CS high >= 60 clk before the next frame (with the host FIFOs served); first SCK edge >= 20 clk after CS
;       falls; CS rises >= 8 clk after the last sampling edge
; late: a frame is served only if CS was seen inactive and then selecting: one that starts while the engine waits for
;       the host (result push, response bytes) is skipped whole (MISO released, nothing reported)

.equ BITS,   32                 ; 32 or 24
.equ MODE12, 0                  ; 1 for SPI modes 1 and 2
.equ CSHI,   0
.assert (BITS == 32) | (BITS == 24), "BITS"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.pad uio2, p2
.init
        li    R0, #(11 | (MODE12 << 5)) | ((8 | (CSHI << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #9 << 8               ; BIND23: p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x60 | (BITS / 2 - 1)  ; SHCFG: half words, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1, abort (CS rose early)
        wcfg  CC0, R0
        li    R0, #0x0DF1               ; CC1: guard only: CS low (not p1) or a host byte
        wcfg  CC1, R0
        li    R0, #short
        wcfg  WV0, R0
        li    R0, #0                    ; R0, R2: response, high and low half
        li    R2, #0
.entry idle
.code
.org ORG
idle:   p2 <- z
        watch #0
chk:    jhi   p1, wait                  ; a frame that was not waited for is never joined
        @rise p1 : nop
wait:   @c1   : jlo p1, sel             ; selected, or a new response
        @hrx  : pull R0
        @hrx  : pullh R0
        @hrx  : pull R2
        @hrx  : pullh R2
        jmp   chk                       ; the pulls may have waited
sel:    mov   S, R0
        wrst
        p2 <- f                         ; MISO follows the shifter
        watch #1
        loop { @rise p0 : shin }        ; high half
        mov   R1, S
        mov   S, R2
        loop { @rise p0 : shin }        ; low half
        watch #0
        @rise p1 : p2 <- z              ; CS high: the word is complete
        @htx  : push R1
        @htx  : pushh R1
        @htx  : push S
        @htx  : pushh S
        jmp   chk
short:  p2 <- z
        watch #0
        @htx  : evt #1
        jmp   chk
