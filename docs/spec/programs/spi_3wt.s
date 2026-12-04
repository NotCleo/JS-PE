; spi_3wt.s - 3-wire SPI target, register device on a shared data line (spi_options_design.md): byte 1 = R/W (bit 7,
;             1 = read) | register; read: the following clocks return register, register + 1, ... (the start register is
;             taken modulo NREG, a power of two; the read wraps at NREG);
;             write: the following bytes are stored from that register on (registers >= NREG are ignored)
; words: 28 + NREG data words | clk/bit: external | max SCK: 1.85 MHz (T 27 clk, ISS data test) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = SDIO out (uio[1]), p3 = SDIO in (uio[1], shift input)
; modes: 0 and 3 as written; 1 and 2 with MODE12 = 1 (SCK inverted in BIND01). MSB first. CSHI = 1: CS active high
; turnaround: SDIO is driven from the first launch edge after the command byte (4-5 clk + pad after it, later at the
;             top of the rate) and released while CS is high. The controller releases it by that edge
; host: loads the registers with WRMEM at label table and reads them with RDMEM at any time; no host bytes
; rule: CS high >= 30 clk (600 ns); first sampling edge >= 8 clk after CS falls; CS rises >= 20 clk after the last
;       sampling edge of a write

.equ MODE12, 0
.equ CSHI,   0
.equ NREG,   16
.equ HOLD,   5                  ; the .deadline after tset
.assert (NREG >= 1) & (NREG <= 128) & ((NREG & (NREG - 1)) == 0), "NREG: a power of two"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    128
.engine ENG
.pad uio1, p2
.init
        li    R0, #(11 | (MODE12 << 5)) | ((8 | (CSHI << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #9 << 8               ; BIND23: p3 = uio_in[1] (SDIO)
        wcfg  BIND23, R0
        li    R0, #0x67                 ; SHCFG: 8 bits, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1 (deselect), abort
        wcfg  CC0, R0
        li    R0, #idle
        wcfg  WV0, R0
        li    R0, #table - 128          ; L: so that table + reg = L + command byte of a read
        mov   L, R0
        li    R0, #table + NREG
        mov   C, R0                     ; C: end of the table
        li    R0, #HOLD
        mov   P, R0
        li    R2, #0x80 | (NREG - 1)    ; R2: mask of a read command
        watch #1
.entry idle
.code
.org ORG
idle:   p2 <- z
        mov   R0, L
        wrst
        @fall p1 : nop                  ; CS low
        tset  P
        .deadline HOLD
        @tick : nop                     ; one waiting clock drops SCK edges latched while CS was high (D055)
        loop { @rise p0 : shin }        ; R/W + register
        cmp   S, #0x80
        jnc   wr
        and   S, R2                     ; the start register modulo NREG
        ld    S, [R0+S]!                ; R0 = table + register
rd:     loop { @fall p0 : p2 <- out }   ; drive and shift: 8 launch edges per register
        ld    S, [R0+1]!
        cmp   R0, C
        jnz   rd
        add   R0, #-NREG
        ld    S, [R0]
        jmp   rd
wr:     add   S, R0
        add   S, #64
        add   S, #64                    ; S = table + register
        mov   R1, S
wl:     loop { @rise p0 : shin }
        cmp   R1, C
        jc    wl                        ; past the table: ignored
        st    S, [R1]
        add   R1, #1
        jmp   wl
table:  .space NREG
.assert table >= 128, "ORG: the table starts at or above 128"
