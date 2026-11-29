; mii_tx.s - MII 10 Mb/s transmit (IEEE 802.3 clause 22.2): frame from memory, nibbles on the PHY's TX_CLK
; modes: MII 10 Mb/s TX (TX_CLK 2.5 MHz from the PHY); the frame bytes include preamble, SFD and FCS (host/eth.py
;        mii_frame); any length, low nibble first; no RX, no collision handling (full duplex)
; words: 24 (ENGA) + 20 (ENGB) + 2 x NW buffer (NW 18: 80) | TX_CLK: 2.5 MHz (20 clk, duty 35-65 %); the static
;        bound guarantees a period >= 16 clk (reload <= 14 clk after the loop tail, tail <= 2 clk after the head);
;        measured: 16 clk works every slot phase with the host gap, k = 2..8, 12 fails; without the gap (next start
;        bytes queued before SENT) >= 18 clk, else OVR from a doubled stale edge (ISS) | engines: 2 (ENGA: TX_EN, TXD0, TXD1; ENGB:
;        TXD2, TXD3); slots ENGA, ENGB, ENGA, ENGB (the other two engines get no slots: the default map's reload
;        bound is 25 clk, over the 20-clk TX_CLK period)
; pins: TX_CLK uio_in[7] (both engines), TXD0..TXD3 uio[0..3], TX_EN uio[6] (pull-down on the Pmod: undriven while
;       an image loads); outputs change <= 8 clk by the bound (measured 3-5 clk, 60-100 ns) after the TX_CLK rise at the pin, the PHY samples them at the next rise (setup >= 240 ns at 2.5 MHz, hold
;       >= 60 ns); TX_EN and TXD driven 0 between frames
; mem: no MEMMAP region; the frame buffers are this file's tables bufa / bufb (NW words each), written by the host
;      (WRMEM); NW = 18 holds 72 bytes (minimum frame + preamble / SFD); the largest frame is set by NW and ORG
; host: (host/eth.py mii_load) WRMEM bufa / bufb with the two bit streams (ENGA: nibble bits 0, 1; ENGB: bits 2, 3;
;       LSB first, 8 nibbles per word, the last word k = 2, 4, 6 or 8 nibbles: byte frames), then 2 bytes (n - 1 = full words, SHCFG of the last
;       word = 0x10 | (2k - 1)) to ENGB and the same 2 bytes to ENGA. ENGA starts at the next TX_CLK fall
;       (signal flag G, after ENGB's GR), both send from the following rise; after the last nibble TX_EN and TXD return to 0 and
;       ENGA sends evt 1 SENT. Inter-frame gap: the host waits for SENT, then >= 9.6 us
; rule: 2 <= n <= NW (host/eth.py takes NW from the image and rejects others); ENGB raises GR when loaded, ENGA waits for GR high
;       (level guard @c0: any byte order and timing); signal flags G, GR (0, 1) belong to this program
; bound: GR set to G wait armed <= 3 clk (G rises >= 4 clk after GR: ENGA's two waits, ISS), G wait to loop head <= 5 clk (bound 3), reload into the last-word loop <= 14 clk after the last pass (bound 13;
;       the taken jnz reload is checked per step by test_mii_tx_bounds)

.equ NW,     18                 ; buffer words per engine: 18 = 72 bytes = minimum frame + preamble / SFD
.equ G,      0                  ; signal flag ENGA -> ENGB (frame start)
.equ GR,     1                  ; signal flag ENGB -> ENGA (ENGB ready)
.equ H_SENT, 1
.equ ENGA,   0
.equ ENGB,   1
.equ ORG,    300
.include "cleo_mem.inc"
.assert (NW >= 2) & (ENGA != ENGB), "NW >= 2, two engines"
.slots ENGA, ENGB, ENGA, ENGB

.engine ENGA
.pad uio6, p1
.pad uio0, p2
.pad uio1, p3
.init
        li    R0, #15 | ((16 + GR) << 8) ; BIND01: p0 = TX_CLK, p1 (TX_EN pad) reads GR
        wcfg  BIND01, R0
        li    R0, #0xA01                ; CC0 = level p1 (GR)
        wcfg  CC0, R0
        sclr  #G                        ; a reload without rst_n keeps the signal flags
        sclr  #GR
        li    R0, #0x1F
        wcfg  SHCFG, R0                 ; LSB first, 16-bit words
        p2 <- 0, p1 <- 0
        p3 <- 0
.entry fra
.engine ENGB
.pad uio2, p2
.pad uio3, p3
.init
        li    R0, #15 | ((16 + G) << 8) ; BIND01: p0 = TX_CLK, p1 = G
        wcfg  BIND01, R0
        li    R0, #0x1F
        wcfg  SHCFG, R0
        p2 <- 0
        p3 <- 0
.entry frb
.code
.org ORG
.engine ENGA
fra:    @hrx  : pull R1                 ; n - 1 full words
        @hrx  : pull R2                 ; SHCFG of the last word
        li    R0, #bufa - 1
        ld    S, [R0+1]!
        @c0   : nop                     ; GR high (level): ENGB armed for G
        @fall p0 : nop                  ; these two may fire on stale events (D055); the third waits
        @rise p0 : nop
        @fall p0 : sset #G              ; at a fall: ENGB arms for the same rise
        .deadline 5
wa:     loop {
          @rise p0 : p2 <- out, p1 <- 1
          p3 <- out
        }
        .deadline 14
        ld    S, [R0+1]!
        add   R1, #-1
        jnz   wa
        wcfg  SHCFG, R2                 ; the last word: k nibbles
        loop {
          @rise p0 : p2 <- out, p1 <- 1
          p3 <- out
        }
        .deadline 14
        @rise p0 : p2 <- 0, p1 <- 0
        p3 <- 0
        sclr  #G
        li    R0, #0x1F
        wcfg  SHCFG, R0
        @htx  : evt #H_SENT
        jmp   fra
ea:
bufa:   .space NW

.engine ENGB
frb:    @hrx  : pull R1
        @hrx  : pull R2
        li    R0, #bufb - 1
        ld    S, [R0+1]!
        sset  #GR
        .deadline 3
        @rise p1 : sclr #GR             ; G set by ENGA at a TX_CLK fall
        .deadline 5
wb:     loop {
          @rise p0 : p2 <- out
          p3 <- out
        }
        .deadline 14
        ld    S, [R0+1]!
        add   R1, #-1
        jnz   wb
        wcfg  SHCFG, R2
        loop {
          @rise p0 : p2 <- out
          p3 <- out
        }
        .deadline 14
        @rise p0 : p2 <- 0
        p3 <- 0
        li    R0, #0x1F
        wcfg  SHCFG, R0
        jmp   frb
eb:
bufb:   .space NW
.assert bufb + NW <= MEM_DATA, "code below MEM_DATA"
