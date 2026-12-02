; iso7816.s - ISO 7816-3 T=0 character layer, terminal or card side: half-duplex I/O, parity, guard time, error
;             signal and bounded repetition, direct or inverse convention (uart_options_design.md)
; words: 64 (GUARD > 0: 68) | clk/etu: BIT | max: 1.08 Mbit/s (BIT >= 46, ISS); card clock and RST come from the RP2350
; engines: 1 | pins: p0 = I/O (uio[4], open drain with a pull-up) | mem: none
; options: BAUD (card clock / (F/D); 9600 = a 3.5712 MHz card at F/D = 372), INVC (1 = inverse convention: A level
;          is 1, MSB first, even parity), NRETRY (repetitions, 1..255), GUARD (extra etu after each sent character),
;          TURN (etu from the command's arrival to the first character: >= 16 etu between directions)
; host: per block n (1..255), n bytes -> evt 6 sent, or evt 7: a character was refused NRETRY + 1 times, the rest of
;       the block is read and dropped. Received characters: one byte each. A parity error is answered with the error
;       signal (I/O low from 10.5 to 12 etu) and the byte is not forwarded; after NRETRY error signals in a row the
;       next bad character is not signalled: evt 8. Framing of ATR / APDU / procedure bytes: host (T=0 layer)
; TS: a card of the other convention gives a parity error, no byte: no TS (0x3B, INVC = 1: 0x3F) after reset: the
;     host loads the other build and resets the card
; character: start A, 8 bits, parity, 2 etu guard (12 etu); the sender looks for the error signal at 11 etu and
;            repeats from 13 etu

.equ CLK_HZ, 50000000
.equ BAUD,   9600
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ INVC,   0
.equ NRETRY, 3
.equ GUARD,  0
.equ TURN,   7
.assert (NRETRY >= 1) & (NRETRY <= 255) & (GUARD <= 255) & (TURN >= 1) & (TURN <= 255), "counts"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.pad uio4, p0, od
.init
        p0 <- 1                         ; released
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each etu
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #(0x17 | (INVC << 7)) ^ (INVC << 4) ; SHCFG: 8 bits; direct LSB first, inverse MSB first + invert
        wcfg  SHCFG, R0
        li    R0, #INVC << 2            ; TAPCFG: parity start value (inverse: q drives the complement)
        wcfg  TAPCFG, R0
        li    R0, #12                   ; BIND01: p0 = uio4
        wcfg  BIND01, R0
        li    R0, #0x1A0F               ; CC0: a host byte, abort (waiting for a start edge)
        wcfg  CC0, R0
        li    R0, #tx0
        wcfg  WV0, R0
        li    R0, #0
        mov   L, R0                     ; L: bad characters in a row
.entry idle
.code
.org ORG
idle:   watch #1
        jrx   tx0
        @fall p0 : tsync
        watch #0
rxs:    @tock : jhi p0, idle            ; glitch
        loop  { @tock : shin }
        @tock : smp                     ; parity
.if INVC
        jnpar perr
.else
        jpar  perr
.endif
        push  S
        li    R1, #0
        mov   L, R1
        jmp   idle
perr:   mov   R1, L
        cmp   R1, #NRETRY               ; CY = NRETRY signals already sent in a row
        jc    giveup
        add   R1, #1
        mov   L, R1
        @tock : p0 <- 0                 ; 10.5 etu: error signal
        @tick : nop                     ; 11
        @tick : p0 <- 1                 ; 12
        jmp   idle
giveup: li    R1, #0
        mov   L, R1
        @htx  : evt #8
        jmp   idle
tx0:    watch #0
        jlo   p0, late                  ; a character is starting: receive it first
        pull  R2                        ; block length
        tsync
        li    R1, #TURN
tw:     @tick : nop
        add   R1, #-1
        jnz   tw
byte:   jrx   got
        @hrx  : nop                     ; late byte
        tsync
got:    pull  R1
        li    R0, #NRETRY               ; repetitions left
try:    mov   S, R1
        @tick : p0 <- 0                 ; start
        loop  { @tick : p0 <- out }
        @tick : p0 <- q                 ; parity
        @tick : p0 <- 1                 ; guard time
        @tick : jlo p0, nack            ; 11 etu: error signal?
.if GUARD > 0
        li    R0, #GUARD
gd:     @tick : nop
        add   R0, #-1
        jnz   gd
.endif
        add   R2, #-1
        jnz   byte
        @tick : nop                     ; 12 etu
        @htx  : evt #6
        jmp   idle
nack:   add   R0, #-1                   ; CY = 0: no repetition left
        jnc   fail
        @tick : nop                     ; 12: the signal has ended or ends now
        jmp   try                       ; next start at 13 etu or later
fail:   add   R2, #-1
        jz    fev
drain:  @hrx  : pull R0
        add   R2, #-1
        jnz   drain
fev:    @tick : nop
        @tick : nop
        @htx  : evt #7
        jmp   idle
late:   tsync
        jmp   rxs
