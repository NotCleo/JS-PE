; spi_hd.s - half-duplex SPI controller (spi_options_design.md): 3-wire (shared SDIO: write words, turn around, read
;            words) or, DUAL = 1, dual SPI (single write words on IO0, dual write bytes, read words on two lines)
; words: 30 (DUAL = 1: 62; CPHA = 1: 26 / 58; WL > 8: + 3; TA > 0: + 6) | clk/bit: BIT (8) | max: 3-wire 6.25 MHz SCK
;        (BIT 8, SMP 6, as spi_ctrl.s); dual read BIT 8 = 6.25 MHz SCK, 12.5 Mbit/s inside a word, 8.7 Mbit/s streamed;
;        dual write DBIT 16 = 3.1 MHz SCK, 4.8 Mbit/s streamed (ISS data tests) | engines: 1 (dual read: + spi_dsmp.s)
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = IO0 / SDIO (uio[1]), p3 = shift input: SDIO (DUAL = 0) or IO1
;       (uio[2], DUAL = 1; p3 also drives it in the dual write)
; host, per CS frame: [ns] then ns words (1..255, written on IO0; the receive side is not reported);
;       DUAL = 1: [nw] then nw bytes (0..255), each written on two lines in 4 clocks, IO1 = bits 7, 5, 3, 1;
;       [nr] (0..255): nr words are clocked in and returned. DUAL = 1: the words returned are the IO1 line (spi_dsmp.s
;       returns IO0; host/spi_layers.py dual_join); dummy clocks go into the first words (single width)
; words: WL = 1..16 bits (two bytes, low first, above 8), MSB first, LSB = 1: LSB first; the dual write is bytes,
;       MSB first, and a dual read needs WL = 8
; modes: CPHA below, CPOL = 1 by `inv` on the SCK pad; CSHI = 1: CS active high. TA > 0: TA clocks with the line
;       released between the written and the read words (turnaround clocks; not with nr = 0)
; turnaround: the line is released after the sampling edge of the last written bit (>= 1 clk hold) and before the
;       next clock edge, in program order: at any rate the two ends never drive together. A device must release IO0 /
;       SDIO and IO1 before CS rises, or by the first clock edge of the next frame
; timing: read edges as spi_ctrl.s (launch at tick, sample SMP clk later; the device has SMP - 3 clk - 10 ns).
;       SCK pauses between words (and for >= 1 period before the turnaround); dual write: DBIT / DSMP, both lines
;       change after the launch edge and are stable by the sampling edge
; DUAL = 1: signal flag G[RDG] is high during the read words (spi_dsmp.s samples then); after every read word SCK
;       waits until spi_dsmp.s has pushed its byte (G[RDY]): a slow host stalls the transfer, nothing is lost. A
;       read (nr > 0) needs spi_dsmp.s running

.equ CLK_HZ, 50000000
.equ BIT,    8                  ; SCK period, clk
.equ SMP,    6                  ; sample edge after the launch edge
.equ DBIT,   16                 ; dual write: SCK period, >= 16
.equ DSMP,   9                  ; dual write: sampling edge after the launch edge, 9 .. DBIT - 7
.equ CPHA,   0
.equ CPOL,   0
.equ LSB,    0
.equ WL,     8
.equ CSDLY,  16
.equ CSHI,   0
.equ DUAL,   0
.equ TA,     0                  ; turnaround clocks, 0..255
.equ RDG,    2                  ; DUAL: read-phase flag
.equ RDY,    3                  ; DUAL: spi_dsmp.s has stored its byte
.assert (DUAL == 0) | (WL == 8), "DUAL: WL = 8"
.assert (DBIT >= 16) & (DSMP >= 9) & (DSMP <= DBIT - 7), "DBIT / DSMP"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    32
.engine ENG
.if CPOL
.pad uio3, p0, inv
.else
.pad uio3, p0
.endif
.if CSHI
.pad uio0, p1, inv
.else
.pad uio0, p1
.endif
.pad uio1, p2
.if DUAL
.pad uio2, p3
.endif
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SMP
        mov   C, R0
        li    R0, #0x60 | (WL - 1) | (LSB << 4)   ; SHCFG: input p3
        wcfg  SHCFG, R0
.if DUAL
        li    R0, #10 << 8              ; BIND23: p3 = uio_in[2] (IO1)
.else
        li    R0, #9 << 8               ; BIND23: p3 = uio_in[1] (SDIO)
.endif
        wcfg  BIND23, R0
.if DUAL
        li    R0, #16 + RDY             ; BIND01: p0 input = G[RDY]
        wcfg  BIND01, R0
        li    R0, #0x0A00               ; CC0: guard only, level p0
        wcfg  CC0, R0
.endif
        li    R2, #CSDLY - 1
        p0 <- 0, p1 <- 1                ; SCK idle, CS high
        p2 <- z
.entry xfer
.code
.org ORG
xfer:   @hrx  : pull R1                 ; ns
        @hrx  : pull S
.if WL > 8
        @hrx  : pullh S
.endif
        tset  R2                        ; CS inactive time
        @tick : p1 <- 0
        tset  R2                        ; CS setup
        @tick : nop
word:   add   R1, #-1                   ; Z: the last written word
        tsync
.if CPHA == 0
        loop {
          @tick : p0 <- 0, p2 <- d
          @tock : p0 <- 1, shin
        }
        jz    wend
        @tick : p0 <- 0
.else
        loop {
          @tick : p0 <- 1, p2 <- d
          @tock : p0 <- 0, shin
        }
        jz    wend
.endif
        @hrx  : pull S
.if WL > 8
        @hrx  : pullh S
.endif
        jmp   word
wend:
.if DUAL
        @hrx  : pull R1                 ; nw
        tst   R1, R1
        jz    rel
        li    R0, #DBIT - 1
        mov   P, R0
        li    R0, #DBIT - DSMP
        mov   C, R0
dw:     @hrx  : pull S
        tsync
.if CPHA == 0
        @tick : p0 <- 0, p3 <- out      ; IO1 = bit 7
        p2 <- out                       ; IO0 = bit 6
        @tock : p0 <- 1
        @tick : p0 <- 0, p3 <- out
        p2 <- out
        @tock : p0 <- 1
        @tick : p0 <- 0, p3 <- out
        p2 <- out
        @tock : p0 <- 1
        @tick : p0 <- 0, p3 <- out
        p2 <- out
        @tock : p0 <- 1
.else
        @tick : p0 <- 1, p3 <- out
        p2 <- out
        @tock : p0 <- 0
        @tick : p0 <- 1, p3 <- out
        p2 <- out
        @tock : p0 <- 0
        @tick : p0 <- 1, p3 <- out
        p2 <- out
        @tock : p0 <- 0
        @tick : p0 <- 1, p3 <- out
        p2 <- out
        @tock : p0 <- 0
.endif
        add   R1, #-1
        jnz   dw
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SMP
        mov   C, R0
        p3 <- z                         ; IO1 released
.endif
rel:    p2 <- z                         ; IO0 / SDIO released: the turnaround
.if CPHA == 0
        tsync
        @tick : p0 <- 0                 ; trailing edge of the last written bit
.endif
        @hrx  : pull R1                 ; nr
        tst   R1, R1
        jz    done
.if DUAL
        sclr  #RDY
.endif
.if TA
        li    R0, #TA
turn:   tsync
.if CPHA == 0
        @tock : p0 <- 1
        @tick : p0 <- 0
.else
        @tick : p0 <- 1
        @tock : p0 <- 0
.endif
        add   R0, #-1
        jnz   turn
.endif
.if DUAL
        sset  #RDG
.endif
rword:  tsync
.if CPHA == 0
        loop {
          @tick : p0 <- 0
          @tock : p0 <- 1, shin
        }
        @tick : p0 <- 0
.else
        loop {
          @tick : p0 <- 1
          @tock : p0 <- 0, shin
        }
.endif
        @htx  : push S
.if WL > 8
        @htx  : pushh S
.endif
.if DUAL
        @c0   : sclr #RDY               ; the second line's byte is stored: no word is lost to a slow host
.endif
        add   R1, #-1
        jnz   rword
.if DUAL
        sclr  #RDG
.endif
done:   tset  R2                        ; CS hold
        @tick : p1 <- 1
        jmp   xfer
