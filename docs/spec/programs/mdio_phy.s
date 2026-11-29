; mdio_phy.s - MDIO PHY / MMD emulator (IEEE 802.3 clause 22, clause 45 with C45 = 1): register file in a memory box
;              served with the RP2350 (register semantics: host/eth.py PhyRegs, eth_design.md)
; words: 45 (C45 = 1: 66) + 33 box | clk/MDC: external | max MDC: 2.5 MHz with C45 = 1 (period >= 20 clk), 3.1 MHz
;        C22 only (16 clk, ISS only); station sampling just before each rise, every slot phase (default map) | engines: 1
; pins: p0 = MDC (uio_in[4]; PINS2 = 1: uio_in[6]), p1 = MDIO (uio[5]; PINS2 = 1: uio[7]; driven only for TA[0] and
;       read data, also the shift input); pull-up on MDIO (Pmod)
; mem: MEMMAP MDIO_BOX (cleo_mem.inc, 33 words): words 0-31 = clause 22 registers, 32 = clause 45 read word
; frames: >= NPRE ones (preamble), then ST OP PHYAD REGAD sampled at MDC rises. Only PHYAD = ADDR is answered;
;       other addresses, C22 OP 00 / 11 and C45 frames with C45 = 0 are ignored: back to the preamble hunt, MDIO
;       never driven. Invalid ST 1x frames are not rejected: their leading ones count as preamble and the rest can
;       alias to a frame 1-3 bits late (measured: ST 11 OP 10 PHYAD 11000 REGAD 001xx = a C22 read of PHYAD 1,
;       driven up to 3 bits into the next preamble). C22 read: TA[0] = 0 and box[REGAD] (16 bits MSB first), each
;       bit driven after a rising edge; MDIO released after the rise that samples D0; not reported to the host
;       (latched-low / latched-high status bits are not emulated: the box value is returned as is). C22 write: TA
;       must be 10 (else ignored), 16 bits -> box[REGAD] and pushed: REGAD, data low, data high. C45 (ST 00,
;       C45 = 1): address / write frames: data -> box word 32, pushed 0x80 | OP << 5 | DEVAD, data low, data high;
;       read / read-increment: answered from box word 32, then 0x80 | OP << 5 | DEVAD pushed. Word 32 is shared by
;       all MMDs: a read must follow an address / write / read frame of the same DEVAD (else it returns the value
;       of the last-addressed MMD)
; rule: the station sends the full 32-bit preamble (no preamble suppression); its bits change at the falling edge
;       (sampled here at the rise); the host keeps the reply FIFO drained (a full FIFO delays the hunt). The host
;       applies read-only / self-clearing bits and refills word 32 (WRMEM) < 45.5 MDC periods + the station's gap
;       between frames after the C45 push (18.2 us at 2.5 MHz back to back, ISS); slower hosts need a slower MDC or
;       a gap. Read data changes 4 clk + pad after each rise (ISS, every slot phase). One instance per chip (one box)
; bound: header steps <= 21 clk, TA[0] armed <= 29 clk after the REGAD[0] rise (C45 read; .deadline lines, T5)

.equ ADDR,   1                  ; PHY / port address
.equ C45,    0                  ; 1: clause 45 frames as well
.equ NPRE,   24                 ; preamble ones before ST (32 sent: 8 to spare after a write's pushes)
.equ PINS2,  0
.equ SHC,    0x20               ; SHCFG: MSB first, input p1
.equ H_RD,   0xC0 | ADDR        ; ST[0] OP PHYAD of a clause 22 read for this PHY
.equ H_WR,   0xA0 | ADDR
.assert (ADDR >= 0) & (ADDR <= 31) & (NPRE >= 17) & (NPRE <= 32), "ADDR 0..31, NPRE 17..32"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    300
.include "cleo_mem.inc"
.equ R45,    MDIO_BOX + 32
.engine ENG
.reserve MDIO_BOX, MDIO_BOX_N
.if PINS2
.equ MDCP,  6
.equ DIOP,  7
.pad uio7, p1
.else
.equ MDCP,  4
.equ DIOP,  5
.pad uio5, p1
.endif
.init
        li    R0, #(8 + MDCP) | ((8 + DIOP) << 8)  ; BIND01: p0 = MDC, p1 = MDIO
        wcfg  BIND01, R0
        li    R0, #SHC | 15
        mov   C, R0                     ; 16-bit words (data); the timer is not used
        li    R0, #SHC | 4
        mov   P, R0                     ; 5-bit word (REGAD / DEVAD)
        p1 <- z
.entry hunt
.code
.org ORG
hunt:   li    R0, #NPRE
h1:     @rise p0 : jlo p1, hunt
        add   R0, #-1
        jnz   h1
h2:     @rise p0 : jhi p1, h2           ; more ones; the first 0 is ST[1]
        li    R0, #SHC | 7
        wcfg  SHCFG, R0
        loop { @rise p0 : shin }        ; ST[0] OP PHYAD
        mov   R1, S
        wcfg  SHCFG, P
        @rise p0 : shin                 ; REGAD[4]
        cmp   R1, #H_RD
        jz    rd
        @rise p0 : shin                 ; [3]
        .deadline 21
.if C45
        .deadline 21, c45
.endif
        cmp   R1, #H_WR
.if C45
        jnz   c45
.else
        jnz   hunt                      ; not for this PHY: silent until the next preamble
.endif
        li    R0, #MDIO_BOX
        @rise p0 : shin                 ; [2]
        li    R1, #0
        @rise p0 : shin                 ; [1]
        @rise p0 : shin                 ; [0]
        .deadline 17
        add   R0, S                     ; box + REGAD
wr:     add   R1, S                     ; push type: REGAD (C22), 0x80 | OP << 5 | DEVAD (C45)
        wcfg  SHCFG, C
        @rise p0 : jlo p1, hunt         ; TA must be 1 0
        @rise p0 : jhi p1, hunt
        loop { @rise p0 : shin }        ; data
        st    S, [R0]
        @htx  : push R1
        @htx  : push S
        @htx  : pushh S
        jmp   hunt

rd:     @rise p0 : shin                 ; [3]
        li    R0, #MDIO_BOX
        @rise p0 : shin                 ; [2]
.if C45
        li    R1, #0                    ; nothing pushed after a C22 read
.endif
        @rise p0 : shin                 ; [1]
        @rise p0 : shin                 ; [0]
        .deadline 17
        ld    S, [R0+S]
rdd:    wcfg  SHCFG, C
        @rise p0 : p1 <- 0              ; TA[0], after the rise of TA[1]
        loop { @rise p0 : p1 <- out }   ; D15..D0, each after a rise
        @rise p0 : p1 <- z              ; the station sampled D0
.if C45
        tst   R1, R1
        jz    hunt
        @htx  : push R1                 ; after a C45 read: its type (read-increment moves the address)
.endif
        jmp   hunt

.if C45
c45:    li    R2, #0x9F
        and   R2, R1                    ; ST[0] PRTAD
        @rise p0 : shin                 ; [2]
        .deadline 21
        cmp   R2, #ADDR
        jnz   hunt
        xor   R1, R2                    ; OP << 5
        li    R2, #0x80
        @rise p0 : shin                 ; [1]
        .deadline 21
        or    R1, R2
        li    R0, #R45
        cmp   R1, #0xC0                 ; CY = OP[1]: read / read-increment
        @rise p0 : shin                 ; [0]
        .deadline 29
        .deadline 17, wr
        jnc   wr                        ; address / write: data -> word 32
        add   R1, S
        ld    S, [R0]
        jmp   rdd
.endif
