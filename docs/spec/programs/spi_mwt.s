; spi_mwt.s - 93C46-class Microwire EEPROM emulation (spi_options_design.md): READ (dummy zero, sequential), WRITE,
;             ERASE, WRAL, ERAL, EWEN, EWDS, self-timed programming with ready / busy status on DO
; words: 104 (DW = 8: 102) + NW data words | clk/bit: external | max SK: 1.92 MHz (T 26 clk, ISS data test) | engines: 1
; pins: p0 = SK (uio[3]), p1 = CS (uio[0], active high; CSHI = 0: active low), p2 = DO (uio[2]), p3 = DI (uio[1])
; mem: word i at MBASE + i, MBASE = the highest multiple of NW = 1 << ABITS with MBASE + NW <= TOP (with TOP =
;      MEM_DATA: ABITS 6: 320..383, 7: 256..383, 8: 0..255 and the code at ORG 256; MEMMAP.md per-image regions).
;      512-word build only
; host: loads the contents with WRMEM at MBASE (host/spi_layers.py mw_base) and reads them with RDMEM; no host bytes.
;       Contents power up write-disabled (EWEN first). Signal flag G[WENG] = write enabled
; protocol: DI latched on rising SK; DO changes after rising SK: READ drives 0 after the edge that latches A0, then
;       DW bits per word from the following edges, the address advancing while CS stays high. WRITE / ERASE / WRAL /
;       ERAL start when CS falls (write enabled only); then, until the next start bit, DO shows 0 (busy, TWR_US) and 1
;       (ready) while CS is high. Instructions during the busy time are not accepted
; timing: DO = the dummy zero 3..5 clk + pad after the A0 edge, data bits 4..5 clk + pad after their edge (later at
;         the top of the rate); released <= 16 clk after CS goes inactive; busy / ready status valid <= 20 clk after CS
;         goes active (<= 40 clk while the WRAL / ERAL array fill runs, the first NW x 32 clk of those two, which adds
;         to their programming time); busy time TWR_US + 1 us in the default slot map
; rule: CS low >= 30 clk (600 ns) between instructions and before the first status poll; first SK edge >= 10 clk after
;       CS goes active; CS goes inactive >= 10 clk after the last rising edge of an instruction. The ready status is
;       shown in the first selection after programming ends (later ones leave DO released: reads ready with a pull-up)
; options: ABITS 6 / DW 16 (93C46 x16), ABITS 7 / DW 8 (93C46 x8), ABITS 8 / DW 16 (93C66 x16; a 93C56 x16 master
;          also sends 8 address bits, but its part wraps at 128 words); 4..5 and ABITS 7 / DW 16 match no 93Cx6 part.
;          93C66 x8 (512 bytes) does not fit: its array is the whole 512-word memory.
;          TWR_US (<= 15700), TOP, CSHI, WENG

.equ CLK_HZ, 50000000
.equ ABITS,  6
.equ DW,     16
.equ TWR_US, 3000
.equ CSHI,   1
.equ WENG,   4                  ; signal flag: write enabled
.equ HOLD,   7                  ; the .deadline after tset
.equ NW,     1 << ABITS
.equ TICK,   12                 ; clk per pass of the busy loop (default slot map)
.equ TWR,    TWR_US * (CLK_HZ / 1000000) / TICK
.include "cleo_mem.inc"
.equ TOP,    MEM_DATA
.assert TOP <= MEM_DATA, "TOP"
.equ MBASE,  (TOP - NW) / NW * NW
.assert (ABITS >= 4) & (ABITS <= 8) & ((DW == 16) | (DW == 8) & (ABITS < 8)), "ABITS / DW"
.assert (TWR >= 1) & (TWR <= 65535), "TWR_US"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    256 * (ABITS >> 3) ; ABITS 8: the array is words 0 .. 255
.reserve MBASE, NW
.engine ENG
.pad uio2, p2
.init
        li    R0, #11 | ((8 | ((1 - CSHI) << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #(16 + WENG) | (9 << 8)               ; BIND23: p2 input = G[WENG], p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x1A09               ; CC0: fall p1 (deselect), abort
        wcfg  CC0, R0
        li    R0, #idle
        wcfg  WV0, R0
        li    R0, #0x60 | (ABITS - 1)   ; C: SHCFG of the address
        mov   C, R0
        wcfg  SHCFG, R0                 ; input p3
        li    R0, #0x60 | (DW - 1)      ; P: SHCFG of a data word
        mov   P, R0
        li    R2, #NW - 1
        li    R0, #MBASE
        watch #1
.entry idle
.code
.org ORG
idle:   p2 <- z
        @rise p1 : nop                  ; selected
sel:    @rise p0 : jhi p3, start        ; the start bit: DI high on a rising edge
        jmp   sel
start:  p2 <- z                         ; a start bit ends the status output
        @rise p0 : shin                 ; opcode, first bit
        jb    op1
        @rise p0 : shin
        jb    write
        wcfg  SHCFG, C                  ; 00: the top two address bits select
        loop { @rise p0 : shin }
        cmp   S, #3 << (ABITS - 2)
        jc    ewen
        cmp   S, #2 << (ABITS - 2)
        jc    eral
        cmp   S, #1 << (ABITS - 2)
        jc    wral
        sclr  #WENG                     ; EWDS
        @never : nop
ewen:   sset  #WENG
        @never : nop
op1:    @rise p0 : shin
        jb    erase
        wcfg  SHCFG, C                  ; 10: READ
        loop { @rise p0 : shin }
        p2 <- 0                         ; the dummy zero
        add   S, R0
        mov   R1, S
        ld    S, [R1]
        wcfg  SHCFG, P
rd:     loop { @rise p0 : p2 <- out }
        ld    S, [R1+1]!                ; sequential read, wrapping at NW
        tst   R1, R2
        jnz   rd
        mov   R1, R0                    ; past the end: back to the array base
        ld    S, [R1]
        jmp   rd
write:  wcfg  SHCFG, C                  ; 01
        loop { @rise p0 : shin }
        add   S, R0
        mov   R1, S
        wcfg  SHCFG, P
        loop { @rise p0 : shin }        ; the data word
        watch #0
        @fall p1 : nop                  ; programming starts when CS falls
        jlo   p2, off                   ; write disabled
        st    S, [R1]
        jmp   busy
erase:  wcfg  SHCFG, C                  ; 11
        loop { @rise p0 : shin }
        add   S, R0
        mov   R1, S
        watch #0
        @fall p1 : nop
        jlo   p2, off
        li    S, #(1 << DW) - 1
        st    S, [R1]
        jmp   busy
wral:   wcfg  SHCFG, P
        loop { @rise p0 : shin }
        watch #0
        @fall p1 : nop
        jlo   p2, off
        jmp   fill
eral:   watch #0
        @fall p1 : nop
        jlo   p2, off
        li    S, #(1 << DW) - 1
fill:   mov   R1, R0
f1:     st    S, [R1]
        @htx  : jlo p1, f2              ; a guard (always true here) in every pass (T6)
        p2 <- 0                         ; busy shown during the fill too
        jmp   f3
f2:     p2 <- z
f3:     add   R1, #1
        tst   R1, R2
        jnz   f1
busy:   li    R1, #TWR                  ; programming time: DO follows CS as the busy flag
        jlo   p1, brel                  ; (after a fill DO may be driven already: no release glitch)
        p2 <- 0
bhi:    add   R1, #-1
        jz    ready
        @htx  : jhi p1, bhi
brel:   p2 <- z
blo:    add   R1, #-1
        jz    ready
        @htx  : jlo p1, blo             ; guards (always true here): a bound for every pass (T6)
        p2 <- 0                         ; selected: busy
        jmp   bhi
ready:  li    R1, #HOLD
        tset  R1
        .deadline HOLD
        @tick : nop                     ; a waiting clock drops the edges latched while busy (D055)
        watch #1                        ; deselect aborts again
        jlo   p1, low
        p2 <- 1                         ; selected: ready
        jmp   sel
low:    p2 <- z
        @rise p1 : p2 <- 1              ; ready, shown at the next selection
        jmp   sel
off:    watch #1
        jmp   idle
