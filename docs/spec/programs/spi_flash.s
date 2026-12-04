; spi_flash.s - SPI serial-flash personality (spi_options_design.md): 9F JEDEC ID, 03 read, 0B fast read (one dummy
;               byte), 05 read status (WIP, WEL), 06 / 04 write enable / disable, 02 page program (wraps in the page,
;               AND only), 20 sector erase; DUAL = 1: 3B dual output read
; words: 192 (DUAL = 1: 208) + SIZE + PAGE + 1 data words | clk/bit: external | max SCK (ISS data tests): 1.61 MHz
;        (T 31 clk) for 03 / 0B reads that wrap from the last byte to the first, 2.08 MHz (T 24) for everything else;
;        DUAL = 1: 3B 1.72 MHz (T 29), 3.4 Mbit/s inside a byte | engines: 2 (bus + writer)
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = MISO / IO1 (uio[2]), p3 = MOSI (uio[1], shift input; DUAL: IO0 out)
; modes: 0 and 3 as written; 1 and 2 with MODE12 = 1. MSB first. 24-bit addresses; only the bits below SIZE are used
; mem: array MBASE .. MBASE + SIZE - 1 (one byte per word, low byte), mailbox MBASE + SIZE, page buffer PBUF .. TOP - 1;
;      TOP = MEM_DATA; defaults 277..404, 405, 406..421 (MEMMAP.md per-image regions). 512-word build only
; host: loads the contents with WRMEM at MBASE (host/spi_layers.py flash_words) and reads them with RDMEM at any time;
;       no host bytes. Signal flags G0 = WIP, G1 = WEL, G2 = erase, G3 = discard
; protocol: reads advance and wrap at SIZE. 06 / 04 act when CS rises after exactly 8 clocks (a select without clocks
;       does nothing). 02 acts when CS rises on
;       a byte boundary after >= 1 data byte; 20 when CS rises right after the address; both need WEL and clear it when
;       done. While WIP = 1 (TPP_US / TSE_US) only 05 is answered. A 02 that is refused (no WEL, partial byte) shows
;       WIP while the buffer is cleared (under 25 us)
; timing: MISO follows the shifter as in spi_tgt.s: it changes after the sampling edge
; rule: CS high >= 100 clk (2 us); first sampling edge >= 8 clk after CS falls; CS rises >= 16 clk after the last
;       sampling edge of a 06 / 04 / 02 / 20; the first command >= 10 us after RUN (the writer clears the buffer)
; options: SIZE 64 / 128, PAGE 8 / 16, SECT, TPP_US, TSE_US (<= 335000), MFR / MTYPE / CAP, TOP, DUAL, CSHI

.equ CLK_HZ, 50000000
.equ SIZE,   128
.equ PAGE,   16
.equ SECT,   32
.equ TPP_US, 700
.equ TSE_US, 45000
.equ MFR,    0x42
.equ MTYPE,  0x20
.equ CAP,    6 + (SIZE >> 7)    ; log2(SIZE)
.equ DUAL,   0
.equ MODE12, 0
.equ CSHI,   0
.equ HOLD,   5                  ; the .deadline after tset
.equ WIP,    0                  ; signal flags
.equ WEL,    1
.equ ERQ,    2
.equ DSC,    3
.equ TPP,    TPP_US * (CLK_HZ / 1000000) / 256 - 1
.equ TSE,    TSE_US * (CLK_HZ / 1000000) / 256 - 1
.include "cleo_mem.inc"
.equ TOP,    MEM_DATA
.assert TOP <= MEM_DATA, "TOP"
.equ PBUF,   TOP - PAGE
.equ MB,     PBUF - 1           ; mailbox: the address of the pending program / erase
.equ MBASE,  MB - SIZE
.assert (SIZE == 64) | (SIZE == 128), "SIZE"
.assert (PAGE == 8) | (PAGE == 16), "PAGE"
.assert (SECT == 16) | (SECT == 32) | (SECT == 64), "SECT"
.assert (TPP >= 1) & (TPP <= 65535) & (TSE >= 1) & (TSE <= 65535), "TPP_US / TSE_US"

.equ ENG,    0                  ; engines and load address: override with -D
.equ ENG_W,  1
.equ ORG,    0
.reserve MBASE, SIZE + PAGE + 1

.engine ENG
.pad uio2, p2
.if DUAL
.pad uio1, p3
.endif
.init
        li    R0, #(11 | (MODE12 << 5)) | ((8 | (CSHI << 5)) << 8)  ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #(16 + WIP) | (9 << 8)        ; BIND23: p2 input = G[WIP], p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x67                 ; SHCFG: 8 bits, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #0x1A05               ; CC0: rise p1 (deselect), abort
        wcfg  CC0, R0
        li    R0, #idle
        wcfg  WV0, R0
        li    R0, #MBASE
        mov   L, R0
        li    R0, #SIZE - 1
        mov   C, R0
        li    R0, #HOLD
        mov   P, R0
        li    S, #0
        watch #1
.entry idle

.code
.org ORG
; ---------------- bus engine
cs8:    jw    idle                      ; not a whole number of bytes
        jhi   p2, idle                  ; busy
        cmp   S, #0x06
        jz    wren
        cmp   S, #0x04
        jnz   idle
        sclr  #WEL
        jmp   idle
wren:   sset  #WEL
        jmp   idle
idle:   p2 <- z
.if DUAL
        p3 <- z
.endif
        li    S, #0                     ; a select without clocks must not repeat 06 / 04
        li    R2, #cs8                  ; until the first address byte, a CS rise looks for 06 / 04
        wcfg  WV0, R2
        li    R2, #idle
        mov   R0, L                     ; R0: array base
        li    R1, #(1 << WIP) | (1 << WEL)      ; R1: status mask
        wrst
        @fall p1 : nop                  ; CS low
        tset  P
        .deadline HOLD
        @tick : nop                     ; one waiting clock drops SCK edges latched while CS was high (D055)
        loop { @rise p0 : shin }        ; command
        cmp   S, #0x9F
        jz    jedec
        cmp   S, #0x05
        jz    status
        jhi   p2, bsy                   ; busy: only 05 is answered
        mov   R1, S
        loop { @rise p0 : shin }        ; address bits 23..16
        wcfg  WV0, R2                   ; from here a CS rise only ends the frame
        cmp   R1, #0x02
        jz    pp
        cmp   R1, #0x20
        jz    se
        loop { @rise p0 : shin }        ; address bits 15..8
        li    R2, #MBASE + SIZE         ; R2: end of the array
        cmp   R1, #0x03
        jnz   other
        loop { @rise p0 : shin }        ; address bits 7..0
        and   S, C
        ld    S, [R0+S]!
        p2 <- f
rd:     loop { @rise p0 : shin }
        ld    S, [R0+1]!
        cmp   R0, R2
        jnz   rd
        mov   R0, L
        ld    S, [R0]
        jmp   rd
status: p2 <- 0                         ; bits 7..2 are zero: valid at once
        rcfg  S, SIG
        and   S, R1                     ; bit 0 WIP, bit 1 WEL
        p2 <- f
        wcfg  WV0, R2
sl:     loop { @rise p0 : shin }
        rcfg  S, SIG
        and   S, R1
        jmp   sl
bsy:    wcfg  WV0, R2                   ; the busy time may end before CS rises: this command stays ignored
        jmp   ign
jedec:  jhi   p2, bsy
.if MFR & 0x80
        p2 <- 1                         ; bit 7 first: it is a constant
.else
        p2 <- 0
.endif
        li    S, #MFR
        p2 <- f
        loop { @rise p0 : shin }
        wcfg  WV0, R2
        li    S, #MTYPE
        loop { @rise p0 : shin }
        li    S, #CAP
        loop { @rise p0 : shin }
        jmp   ign
other:  cmp   R1, #0x0B
        jz    fast
.if DUAL
        cmp   R1, #0x3B
        jz    dout
.endif
ign:    p2 <- z
        @never : nop                    ; until CS rises
se:     loop { @rise p0 : shin }        ; address bits 15..8
        li    R0, #MB
        li    R1, #sec
        loop { @rise p0 : shin }        ; address bits 7..0
        st    S, [R0]
        wcfg  WV0, R1                   ; a CS rise now erases
        @rise p0 : nop
        wcfg  WV0, R2                   ; a further clock cancels
        jmp   ign
sec:    rcfg  S, SIG
        li    R0, #1 << WEL
        tst   S, R0
        jz    s1
        sset  #ERQ
        sset  #WIP
s1:     jmp   idle

pp:     loop { @rise p0 : shin }        ; address bits 15..8
        li    R0, #MB
        li    R2, #PAGE
        loop { @rise p0 : shin }        ; address bits 7..0
        st    S, [R0]                   ; mailbox
        li    R1, #PAGE - 1
        and   R1, S
        add   R0, R1                    ; R0 + 1: the first byte's place in the buffer
        sub   R2, R1                    ; R2: bytes up to the page end
        li    R1, #ppc
        loop { @rise p0 : shin }        ; first data byte
        wcfg  WV0, R1                   ; a CS rise now programs
pl:     st    S, [R0+1]!
        add   R2, #-1
        jnz   pm
        add   R0, #-PAGE
        li    R2, #PAGE
pm:     loop { @rise p0 : shin }
        jmp   pl
ppc:    jw    disc                      ; CS rose inside a byte
        rcfg  S, SIG
        li    R0, #1 << WEL
        tst   S, R0
        jz    disc
        sset  #WIP
        jmp   idle
disc:   sset  #DSC
        sset  #WIP
        jmp   idle
fast:   loop { @rise p0 : shin }
        and   S, C
        add   R0, S
        loop { @rise p0 : shin }        ; dummy byte
        ld    S, [R0]
        p2 <- f
        jmp   rd
.if DUAL
dout:   loop { @rise p0 : shin }
        and   S, C
        add   R0, S
        loop { @rise p0 : shin }        ; dummy byte
        ld    S, [R0]
dl:     loop {
          @fall p0 : p2 <- out          ; IO1: bits 7, 5, 3, 1
          p3 <- out                     ; IO0: bits 6, 4, 2, 0
        }
        ld    S, [R0+1]!
        cmp   R0, R2
        jnz   dl
        mov   R0, L
        ld    S, [R0]
        jmp   dl
.endif
.engine ENG_W
.init
        li    R0, #16 + WIP             ; BIND01: p0 = G[WIP]
        wcfg  BIND01, R0
        li    R0, #0x0200               ; TCFG: prescale 256
        wcfg  TCFG, R0
        li    R0, #TOP - 1
        mov   C, R0                     ; C: last buffer word
.entry boot

.code
; ---------------- writer engine
boot:   li    R0, #MB                   ; page buffer := FF
        li    S, #0xFF
b1:     st    S, [R0+1]!
        cmp   R0, C
        jnz   b1
main:   @rise p0 : nop                  ; WIP set
        rcfg  S, SIG
        li    R0, #MB
        li    R1, #1 << DSC
        tst   S, R1
        jnz   clr
        ld    R1, [R0]                  ; address
        li    R2, #1 << ERQ
        tst   S, R2
        jnz   erase
        li    S, #(SIZE - 1) & ~(PAGE - 1)
        and   R1, S
        li    S, #MBASE
        add   R1, S                     ; R1: the page in the array
w1:     @htx  : nop                     ; a guard (always true here) in every pass of these loops (T6)
        ld    S, [R0+1]!                ; buffer byte
        ld    R2, [R1]
        and   S, R2                     ; program: bits only clear
        st    S, [R1]
        li    S, #0xFF
        st    S, [R0]
        add   R1, #1
        cmp   R0, C
        jnz   w1
        li    R2, #TPP
        jmp   busy
erase:  li    S, #(SIZE - 1) & ~(SECT - 1)
        and   R1, S
        li    S, #MBASE
        add   R1, S
        li    R2, #SECT
        li    S, #0xFF
e1:     @htx  : nop
        st    S, [R1]
        add   R1, #1
        add   R2, #-1
        jnz   e1
        li    R2, #TSE
busy:   tset  R2
        @tick : nop
        sclr  #WEL
        sclr  #ERQ
        sclr  #WIP
        jmp   main
clr:    li    S, #0xFF
c1:     @htx  : nop
        st    S, [R0+1]!
        cmp   R0, C
        jnz   c1
        sclr  #DSC
        sclr  #WIP
        jmp   main
cend:
.assert cend <= MBASE, "the code runs into the array"

