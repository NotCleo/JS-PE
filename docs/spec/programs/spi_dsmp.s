; spi_dsmp.s - second line of a dual read (spi_options_design.md): samples IO0 on the rising SCK edges of the read words
;              of spi_hd.s DUAL = 1 and returns them; loaded next to it on another engine
; words: 5 | clk/bit: external (spi_hd.s) | max: BIT 8 (ISS data tests) | engines: 1
; pins (inputs only, no pad): p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = signal flag G[RDG] (read words running),
;       p3 = IO0 (uio[1], shift input)
; modes: as spi_hd.s: pass MODE12 = 1 for modes 1 and 2 (CPOL != CPHA); CSHI = 1 with an active-high CS
; host: one byte per read word of spi_hd.s (its dummy bytes included), IO0 = bits 6, 4, 2, 0 (spi_layers.dual_join)
; flow: spi_hd.s holds SCK after each read word until this byte is pushed (G[RDY]); nothing is lost to a slow host

.equ MODE12, 0
.equ CSHI,   0
.equ RDG,    2                  ; as spi_hd.s
.equ RDY,    3                  ; as spi_hd.s

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    112
.engine ENG
.init
        li    R0, #(11 | (MODE12 << 5)) | ((8 | (CSHI << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #(16 + RDG) | (9 << 8)  ; BIND23: p2 = G[RDG], p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x67                 ; SHCFG: 8 bits, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1 (deselect), abort
        wcfg  CC0, R0
        li    R0, #idle
        wcfg  WV0, R0
        watch #1
.entry idle
.code
.org ORG
idle:   @rise p2 : wrst                 ; the read words start
rd:     loop { @rise p0 : shin }
        @htx  : push S
        sset  #RDY                      ; spi_hd.s may clock the next word
        jmp   rd
