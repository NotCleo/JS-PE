; spi_ssi.s - TI synchronous serial (SSI) controller (spi_options_design.md): SCK idle low; a frame-sync pulse one
;             clock before the MSB; data launched on the rising edge and latched on the falling edge; frames of one
;             transfer are back to back (the next frame sync lies on the LSB clock, no clock between frames)
; words: 32 (WL > 8: + 4) | clk/bit: BIT (8) | max: 6.25 MHz (BIT 8, SMP 6: the slave has SMP - 3 clk - 10 ns, ISS data
;        tests) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = FS (uio[0]), p2 = TXD (uio[1]), p3 = RXD (uio[2], shift input)
; host: [n] then n words (1..255), sent as n back-to-back frames; n words come back. WL = 4..16 bits (two bytes, low
;       first, above 8), MSB first
; timing: SCK high SMP, low BIT - SMP inside a word; SCK is held low longer (about 2 periods) before the LSB and before
;       the next MSB. FS rises with the rising edge of its clock and falls in the low phase after it: the first frame
;       sync of a transfer one period after its falling edge (SCK low meanwhile), the LSB's after the received word is
;       passed on (>= 5 clk in every slot map); TXD of the MSB and the LSB changes in the low phase before their
;       rising edge. All of FS and TXD is stable >= 1 clk around every falling edge
; host late: SCK waits low after the LSB of a frame (RX FIFO full or next TX word missing); nothing is lost

.equ CLK_HZ, 50000000
.equ BIT,   8                   ; SCK period, clk
.equ SMP,   6                   ; falling (sampling) edge after the rising edge
.equ WL,    8                   ; 4..16
.assert (WL >= 4) & (WL <= 16), "WL"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    32
.engine ENG
.pad uio3, p0
.pad uio0, p1
.pad uio1, p2
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SMP
        mov   C, R0
        li    R0, #10 << 8              ; BIND23: p3 = uio_in[2]
        wcfg  BIND23, R0
        li    R0, #0x60 | (WL - 2)      ; SHCFG: WL - 1 bits, MSB first, input p3
        li    R2, #0x60 | (WL - 1)      ; SHCFG: the whole word
        p0 <- 0, p1 <- 0
        p2 <- 0
.entry xfer
.code
.org ORG
xfer:   @hrx  : pull R1                 ; frames
        @hrx  : pull S
.if WL > 8
        @hrx  : pullh S
.endif
        wcfg  SHCFG, R0
        shr   S, S                      ; CY = LSB, S = bits WL-1..1
        tsync
        @tick : p0 <- 1, p1 <- 1        ; the frame-sync clock of the first frame
        @tock : p0 <- 0
        tsync
        @tick : p1 <- 0                 ; the slave latches FS: held one period past the falling edge
frame:  p2 <- d, p1 <- 0                ; MSB, frame sync off
        tsync
        loop {
          @tick : p0 <- 1, p2 <- d      ; rising edge: launch
          @tock : p0 <- 0, shin         ; falling edge: latch
        }
        wcfg  SHCFG, R2                 ; S keeps the WL - 1 received bits
        jc    one
        p2 <- 0                         ; LSB
        jmp   lsb
one:    p2 <- 1
lsb:    add   R1, #-1
        jz    last
        tsync
        @tick : p0 <- 1, p1 <- 1        ; LSB clock = frame-sync clock of the next frame
        @tock : p0 <- 0, shin
        @htx  : push S
.if WL > 8
        @htx  : pushh S
.endif
        @hrx  : pull S
.if WL > 8
        @hrx  : pullh S
.endif
        wcfg  SHCFG, R0
        shr   S, S
        jmp   frame
last:   tsync
        @tick : p0 <- 1
        @tock : p0 <- 0, shin
        @htx  : push S
.if WL > 8
        @htx  : pushh S
.endif
        @tick : p2 <- 0
        jmp   xfer
