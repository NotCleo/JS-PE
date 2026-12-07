; eth_tx.s - 10BASE-T transmitter at clk = 20 MHz (or 40 MHz, -D CLK_HZ=40000000): frames streamed from memory by the feeder (ARCH 2.8, D249),
;            normal link pulses (lp_tx.s timing) between frames (802.3 clause 14; eth_rtl_design 1 and 10)
; words: 18 (24 at 40 MHz) | engines: 1 | needs: the feeder (FEED.eng = ENG), clk = 20 MHz (1 clk per half-bit) or
;       40 MHz (2 clk per half-bit: during a frame the timer runs at 4 clk, head on tock, tail on tick, D428; the
;       first half-bit of the preamble may be up to 2 clk long while the loop is fetched)
; pins: p0 = TXP (uio[0]), TXN (uio[1]) = p0 inverted; z releases both (Pmod pull-downs: idle = both low)
; memory: the host writes preamble (7 x 0x55), SFD 0xD5, frame, FCS (4 bytes, crc32.s / zlib order) as low-first byte
;       words at FBUF (a .reserve of the image, below MEM_DATA), then FADDR = FBUF, FLEN = 8 + frame + 4, FEED = 1 |
;       ENG << 1. Frames start at the next position tick (<= TP clk; <= 2 TP when armed in the tick that ends an NLP
;       period: that tick sends the NLP first); the next frame waits >= TP clk (IFG >= 9.6 us)
; host rules: SEL another stream before arming (H_RDY); re-arm only after the line is idle (uio_oe[1:0] = 0): the
;       done flag rises when the last byte enters the FIFO, up to 4 bytes (64 clk) before the frame ends, and a
;       re-arm in that window would join the next frame to this one with no preamble or gap
; line: head/tail micro-loop with auto-pull, 1 clk per half-bit while the FIFO has a byte (feeder: 2 bytes / 4 clk
;       when the host leg is free); the frame ends when the FIFO is empty at a byte end. The last half-bit is held
;       2 clk (next instruction armed 2 clk after the loop): after a final 0 bit the positive edge is 50 ns after the
;       cell end (DP83848 6.5.1.3.9: at the end) and reads as 1 dribble bit (dropped, < 1 octet; FCS still good)
; TP_IDL: high >= 250 ns by construction, measured 8-9 clk (400-450 ns) after the last bit cell (DP83848 T2.16:
;       min 250, typ 300); then both pads released
; NLP: one PW-clk pulse (100 ns) at the first tick after NTICK positions of TP (16 ms) with no frame
; limits: frame length set by the feeder (FLEN <= 2047, buffer <= MEM_DATA - FBUF words); an empty FIFO mid-frame
;       (host leg starved: other engines' slots, WRMEM/RDMEM traffic) ends the frame early (bad FCS at the receiver)
;       and the rest of the stream would leave at the next tick with no preamble: on underflow write FEED = 0, then
;       FADDR before re-arming

.include "cleo_mem.inc"
.equ CLK_HZ, 20000000
.assert (CLK_HZ == 20000000) | (CLK_HZ == 40000000), "10BASE-T Manchester: 1 clk per half-bit at 20 MHz or 2 at 40 MHz"
.equ HB,    CLK_HZ / 20000000   ; clk per half-bit
.equ TP,    CLK_HZ / 16000      ; position spacing 62.5 us (lp_tx.s)
.equ PW,    CLK_HZ / 10000000   ; NLP width 100 ns
.equ NTICK, 256                 ; positions per NLP period: 16 ms
.equ IDL,   5 * HB - 2          ; TP_IDL: tick IDL + 1 clk after tset, so high >= IDL + 2 clk (250 ns)
.assert (NTICK >= 2) & (NTICK <= 32767), "NTICK 2..32767"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.equ FBUF,   ORG + 18 + 14 * (HB - 1) ; frame buffer: FBUF .. MEM_DATA - 1 (404 words = 8 + 800 bytes at ORG 0, 20 MHz)
.equ FBUF_N, MEM_DATA - FBUF
.engine ENG
.pad uio0, p0
.pad uio1, p0, inv
.reserve FBUF, FBUF_N
.init
        li    R0, #TP - 1
        mov   P, R0
        li    R0, #TP - PW
        mov   C, R0                     ; tock PW clk after each tick
        li    R0, #0x497                ; SHCFG: 8 bits, LSB first, inv (head drives the complement), apull
        wcfg  SHCFG, R0
        li    R1, #IDL                  ; tset value: TP_IDL length
        p0 <- z
        tsync
.entry top
.code
.org ORG
top:    li    R0, #NTICK
gap:    @tick : nop
        jnrx  idle
        pull  S                         ; first byte: the preamble
.if HB == 2
        li    R2, #3
        mov   P, R2                     ; period 4 clk
        li    R2, #2
        mov   C, R2                     ; tock at T = 2, tick at T = 0: 2 clk apart, tock first after tsync
        li    R0, #7                    ; R0 (NLP counter) is reloaded at top after the frame
        tset  R0                        ; one-shot 8 clk: the loop pair is fetched meanwhile
        @tick : tsync
        loop {
          @tock : p0 <- out
          @tick : p0 <- t
        }
        @tick : p0 <- t                 ; last half-bit (the loop ends after the last head)
        @tock : p0 <- 1                 ; TP_IDL
        tset  R1
        li    R2, #TP - 1               ; position period and NLP tock again (the one-shot does not use them)
        mov   P, R2
        li    R2, #TP - PW
        mov   C, R2
.else
        loop {
          p0 <- out
          p0 <- t
        }
        p0 <- t                         ; last half-bit (the loop ends after the last head); held 2 clk
        p0 <- 1                         ; TP_IDL
        tset  R1
.endif
        @tick : p0 <- z                 ; armed <= 5 clk after tset: a tick before that is latched
        tsync                           ; next position TP clk later: inter-frame gap
        jmp   top
idle:   add   R0, #-1
        jnz   gap
        @tick : p0 <- 1                 ; NLP
        .assume armed 8                 ; ticks TP clk apart, <= 8 clk of work since the last one
        .deadline PW - 1
        @tock : p0 <- z
        jmp   top
eot:
.assert eot <= FBUF, "code runs into the frame buffer: raise FBUF"
