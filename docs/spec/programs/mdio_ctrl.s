; mdio_ctrl.s - MDIO station (management controller), IEEE 802.3 clause 22 and clause 45 frames (eth_design.md)
; words: 48 | clk/MDC: BIT (20 as written: 2.5 MHz) | max: BIT 6 (8.3 MHz, a PHY driving <= BIT - 4.5 clk after the
;        rising edge at its pin is read; tested) | engines: 1
; pins: p0 = MDC (uio[4]), p1 = MDIO (uio[5], driven or released; also the shift input, uio_in[5]); MDIO needs a
;       pull-up (1.5 kOhm on the Pmod)
; host: header 2 bytes (low first): [13:0] = ST OP PHYAD/PRTAD REGAD/DEVAD (the 14 frame bits, sent MSB first),
;       [14] = 1: no preamble (else 32 ones first). OP[1] = 0 (C22 write, C45 address / write): + 2 data bytes (low
;       first), TA = 10 driven, MDIO released after the frame. OP[1] = 1 (C22 read, C45 read / read-increment): TA
;       released, 16 bits read -> 2 bytes (low first), preceded by evt 1 NOPHY if the second TA bit was not 0
;       (nobody drove it). Frame encoders: host/eth.py
; timing: MDC idles high; station bits change at the falling edge (tick), MDC rises SMP clk later (tock), where the
;       PHY samples and read data is sampled (a PHY drives after the previous rising edge). The clock restarts per
;       word (tsync): all edges inside a word are exact, between words MDC stays high longer (MDIO is static).
;       Frame with preamble: 1400 clk = 28 us at BIT 20 (64 MDC periods + word gaps; ISS); 486 clk at BIT 6
; mem: none (no cleo_mem.inc region) | bound: T5 (.deadline after tsync), T6 sweep

.equ CLK_HZ, 50000000
.equ BIT,   20                  ; MDC period, clk (>= 6; >= 20 for 2.5 MHz at 50 MHz)
.equ SMP,   BIT / 2             ; rising edge after the falling edge, 2..BIT-2
.equ SHC,   0x20                ; SHCFG: MSB first, input p1
.equ E_NOPHY, 1
.assert (BIT >= 6) & (SMP >= 2) & (BIT - SMP >= 2), "BIT >= 6, tick/tock >= 2 clk apart"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    240
.engine ENG
.pad uio4, p0
.pad uio5, p1
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SMP
        mov   C, R0
        li    R0, #13 << 8              ; BIND01: p1 = uio_in[5]
        wcfg  BIND01, R0
        p0 <- 1                         ; MDC high, MDIO released
        p1 <- z
.entry cmd
.code
.org ORG
cmd:    @hrx  : pull R1                 ; header
        @hrx  : pullh R1
        li    R2, #0x4000
        tst   R1, R2
        jnz   hdr
        li    S, #0xFFFF                ; preamble: 2 x 16 ones
        li    R0, #SHC | 15
        call  tx
        li    S, #0xFFFF
        call  tx
hdr:    mov   S, R1
        li    R0, #SHC | 13             ; ST OP PHYAD REGAD
        call  tx
        li    R2, #0x0800
        tst   R1, R2                    ; OP[1]
        jnz   rd
        li    S, #2                     ; TA = 10
        li    R0, #SHC | 1
        call  tx
        @hrx  : pull S
        @hrx  : pullh S
        li    R0, #SHC | 15
        call  tx
        p1 <- z                         ; idle: released
        jmp   cmd
rd:     li    R0, #SHC | 1
        call  rx                        ; TA: released, the PHY drives the second bit 0
        jnb   rdd
        @htx  : evt #E_NOPHY
rdd:    li    R0, #SHC | 15
        call  rx
        @htx  : push S
        @htx  : pushh S
        jmp   cmd

tx:     wcfg  SHCFG, R0                 ; drive WL bits of S
        tsync
        .deadline 5                     ; first falling edge BIT after tsync: BIT >= 6
        loop {
          @tick : p0 <- 0, p1 <- d
          @tock : p0 <- 1, shin
        }
        ret
rx:     wcfg  SHCFG, R0                 ; sample WL bits, MDIO released
        tsync
        .deadline 5
        loop {
          @tick : p0 <- 0, p1 <- z
          @tock : p0 <- 1, shin
        }
        ret
