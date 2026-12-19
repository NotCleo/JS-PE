; uart_maj.s - UART receiver with 3-sample majority per bit and a noise flag (uart_options_design.md)
; words: 34 (8N1), 37 (parity), 39 (7-bit parity) | clk/bit: BIT | max: 555 kbaud (BIT >= 90; parity: BIT >= 96; ISS) | engines: 1 + flag G6
; pins: p0 = RXD (ui_in[7]; RXPIN selects another ui_in pad), p1 = signal flag SIGM (the voted bit) | mem: none
; options: DBITS 5..8, PARITY 0/1/2, INV, BAUD (no prescale: >= 763), DELTA (clk from the middle sample to the
;          outer two, default BIT / 16, at least 12), SIGM
; host: no host bytes. Per character: byte [evt 5 noise] [evt 2 parity] [evt 1 framing]. evt 5: in at least one data
;       or parity bit of that character the three samples were not equal (the byte holds the majority)
; samples: each data / parity bit at mid - DELTA, mid, mid + DELTA (each 1..3 clk later by the jump taken before it);
;          start and stop bits: one sample at mid - DELTA. A disturbance shorter than DELTA - 3 clk cannot flip a bit;
;          one that covers a start sample drops the character start (the receiver waits for the next fall)

.equ CLK_HZ, 50000000
.equ BAUD,   115200
.equ BIT,    CLK_HZ / BAUD
.equ FRAC,   (CLK_HZ % BAUD) * 256 / BAUD
.equ DELTA,  (BIT / 16 >= 12) * (BIT / 16) + (BIT / 16 < 12) * 12
.equ INV,    0
.equ DBITS,  8
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd
.equ RXPIN,  7
.equ SIGM,   6
.assert (DBITS >= 5) & (DBITS <= 8) & (PARITY <= 2), "format"
.assert (BIT <= 65535) & (DELTA >= 8) & (4 * DELTA < BIT), "BIT / DELTA"
.equ WL,     DBITS + (PARITY != 0)
.equ MASK,   (1 << DBITS) - 1

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2 + DELTA
        mov   C, R0                     ; tock = DELTA before the middle of a bit
.if FRAC
        li    R0, #FRAC
        wcfg  TCFG, R0
.endif
        li    R0, #(WL - 1) | 0x30      ; SHCFG: LSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #(PARITY == 2) << 2
        wcfg  TAPCFG, R0
        li    R0, #RXPIN | (INV << 5) | ((16 + SIGM) << 8)  ; BIND01: p0 = RXD, p1 = the flag
        wcfg  BIND01, R0
        li    R1, #DELTA
        li    R2, #2 * DELTA
        li    R0, #0
        mov   L, R0                     ; L != 0: noise in this character
.entry rx
.code
.org ORG
rx:     @fall p0 : tsync
        @tock : jhi p0, rx              ; glitch
bit:    li    R0, #0
        @tock : jlo p0, s1
        add   R0, #1
s1:     sub   C, R1                     ; compare value DELTA lower: DELTA later in the bit
        @tock : jlo p0, s2
        add   R0, #1
s2:     sub   C, R1
        @tock : jlo p0, s3
        add   R0, #1
s3:     add   C, R2                     ; back to the first sample
        add   R0, #-2                   ; CY = two or three high samples
        jc    one
        sclr  #SIGM
        jmp   chk
one:    sset  #SIGM
chk:    add   R0, #1                    ; samples - 1
        cmp   R0, #2                    ; CY = 0: one or two high samples (not unanimous)
        jc    clean
        mov   L, R1
clean:  shin                            ; the voted bit, from p1
        jw    bit
.if (PARITY != 0) & (DBITS < 8)
        li    R0, #MASK
        and   R0, S
        push  R0
.else
        push  S
.endif
        mov   R0, L
        tst   R0, R0
        jz    nz
        evt   #5
        li    R0, #0
        mov   L, R0
nz:
.if PARITY
        jpar  perr
.endif
stop:   @tock : jlo p0, ferr
        .assume armed BIT - 2 * DELTA - 62 - 4 * (PARITY != 0)
        .deadline 6
        jmp   rx
ferr:   evt   #1
        jmp   rx
.if PARITY
perr:   evt   #2
        jmp   stop
.endif
