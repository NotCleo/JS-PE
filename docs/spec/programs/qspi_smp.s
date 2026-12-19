; qspi_smp.s - three of the four lines of a quad SPI read (f12_design.md): samples IO0, IO2, IO3 on the rising SCK edges
;              of the read words of spi_hd.s DUAL = 1 (which clocks, sends command / address / dummy and samples IO1)
; words: 24 | clk/bit: external (spi_hd.s) | max: SCK 8.3 MHz (BIT 6, SMP 5; BIT 5 fails, ISS) | engines: 3 (4 with spi_hd.s)
; rate: 29 clk per data byte at BIT 8 (1.72 MB/s at 50 MHz), 25 at BIT 6, with a host that always reads; over the
;       host link the four streams change on every byte, so the link is the limit and SCK stops between words
; pins (inputs only): p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = signal flag G[RDG], p3 = IO0 (uio[1], engine ENG0),
;       IO2 (uio[4], ENG2), IO3 (uio[5], ENG3). IO1 = uio[2] is spi_hd.s's. IO2 / IO3 are WP / HOLD while the command
;       is sent: pull them up on the board
; host: one stream per line, one byte per 8 SCK clocks (4 data bytes), first clock in bit 7: engine 0 (spi_hd.s) IO1,
;       ENG0 IO0, ENG2 IO2, ENG3 IO3; join with host/f12_layers.py qspi_join. Read words: nr = ceil(bytes / 4)
; flow: ENG3 raises spi_hd.s's ready flag only after ENG0 and ENG2 have stored their bytes, so a slow host stops
;       SCK and nothing is lost
; flags: G2 RDG, G3 RDY (spi_hd.s), G4 / G5 used here

.equ RDG,     2                 ; as spi_hd.s
.equ RDY,     3                 ; as spi_hd.s
.equ F0,      4
.equ F2,      5
.equ MASK,    (1 << F0) | (1 << F2)

.equ ENG0,    1                 ; engines and load address: override with -D
.equ ENG2,    2
.equ ENG3,    3
.equ ORG,     112

.engine ENG0
.init
        li    R0, #11 | (8 << 8)        ; BIND01: p0 = uio_in[3] (SCK), p1 = uio_in[0] (CS)
        wcfg  BIND01, R0
        li    R0, #(16 + RDG) | (9 << 8)    ; BIND23: p2 = G[RDG], p3 = uio_in[1] (IO0)
        wcfg  BIND23, R0
        li    R0, #0x67                 ; SHCFG: 8 bits, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1 (deselect), abort
        wcfg  CC0, R0
        li    R0, #i0
        wcfg  WV0, R0
        watch #1
.entry i0
.engine ENG2
.init
        li    R0, #11 | (8 << 8)
        wcfg  BIND01, R0
        li    R0, #(16 + RDG) | (12 << 8)   ; p3 = uio_in[4] (IO2)
        wcfg  BIND23, R0
        li    R0, #0x67
        wcfg  SHCFG, R0
        li    R0, #0x1A05
        wcfg  CC0, R0
        li    R0, #i2
        wcfg  WV0, R0
        watch #1
.entry i2
.engine ENG3
.init
        li    R0, #11 | (8 << 8)
        wcfg  BIND01, R0
        li    R0, #(16 + RDG) | (13 << 8)   ; p3 = uio_in[5] (IO3)
        wcfg  BIND23, R0
        li    R0, #0x67
        wcfg  SHCFG, R0
        li    R0, #0x1A05
        wcfg  CC0, R0
        li    R0, #i3
        wcfg  WV0, R0
        li    R1, #MASK
        watch #1
.entry i3
.code
.org ORG
.engine ENG0
i0:     sclr  #F0
        @rise p2 : wrst                 ; the read words start
r0:     loop { @rise p0 : shin }
        @htx  : push S
        sset  #F0
        jmp   r0
.engine ENG2
i2:     sclr  #F2
        @rise p2 : wrst
r2:     loop { @rise p0 : shin }
        @htx  : push S
        sset  #F2
        jmp   r2
.engine ENG3
i3:     @rise p2 : wrst
r3:     loop { @rise p0 : shin }
        @htx  : push S
w3:     @htx  : nop                     ; one guard per round: a bound per round
        rcfg  R0, SIG
        and   R0, R1
        cmp   R0, #MASK
        jnz   w3
        sclr  #F0
        sclr  #F2
        sset  #RDY                      ; spi_hd.s may clock the next word
        jmp   r3
