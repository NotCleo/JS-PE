; i2s.s - I2S controller, 16-bit stereo: BCLK, WS and SD out, optional receive on the same shift (extras_design.md)
; words: 27 (DUPLEX 31) | HALF = BCLK half period in clk (+ FRAC / 256); 16 + 71/256 = 48.0 kHz | engines: 1
; pins: p0 = BCLK (uo_out[6]), p1 = WS (uo_out[7]), p2 = SD (uo_out[3]), p3 = SDIN (ui_in[6], DUPLEX = 1)
; mem: none
; host: per frame 4 bytes: left word, right word, each low byte first. The I2S one-bit delay is made by the host:
;       word = (previous channel's LSB << 15) | (sample >> 1) (host/extras_layers.py i2s_pack / i2s_unpack).
;       DUPLEX = 1: 4 received bytes per frame in the same form. Send both words of a frame together
; underrun: no byte at a frame start -> a silent frame (both words 0), BCLK and WS keep running; a missing right
;       word stretches BCLK. The last right sample before the silence loses its LSB (it travels with the next word:
;       it arrives as the LSB of the last silent word). DUPLEX: nothing is received during silent frames (whole frames: left / right keep)
; late reader (DUPLEX): a full host FIFO stretches BCLK until there is room; no received byte is lost
; after a stretch (late reader or late right word): the first BCLK low phase may be as short as 4 clk (80 ns at 48 kHz
;         timing, measured); every edge is there, so the slots stay aligned. OVR = ticks were lost meanwhile
; rate: the host link must carry 4 (DUPLEX 8) bytes per frame; sustained audio needs a host DMA / PIO feeder
; timing (ISS): at a word change the BCLK fall comes up to 6 clk late and the rise stays on the grid (low phase >= 9
;         clk at 48 kHz). Shortest HALF without a stretched period: 12 (DUPLEX 16) with the default slot map = BCLK
;         2.08 MHz = 65 kHz frames; 7 (DUPLEX 9) with all slots on this engine = 111 (86) kHz
; codec delay (DUPLEX): the last bit of a word is sampled right after a late BCLK fall. At 48 kHz with the default slot map
;         SDIN must follow the fall within the same clk, which no real codec does: put `.slots 0, 1, 0, 1` in the image
;         (this engine = 0) for up to 8 clk (160 ns). Default map: up to 3 clk at HALF 18, 8 clk at HALF 20 (ISS; D637)
; bound: the work between two words (<= 5 instructions) must fit one half period, else BCLK stretches (no data loss)

.equ HALF,   16
.equ FRAC,   71
.equ DUPLEX, 0
.assert HALF >= 4, "HALF"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.pad uo7, p1
.pad uo3, p2
.init
        li    R0, #24                   ; BIND23: p2 = 0, p3 = SDIN (ui_in[6])
        lih   R0, #6
        wcfg  BIND23, R0
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x006F               ; SHCFG: 16 bits, MSB first, input p3
        wcfg  SHCFG, R0
        p1 <- 1
        p0 <- 1                         ; BCLK idles high: the first tick is a falling edge
        p2 <- 0
        li    S, #0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S
        @hrx  : pullh S
        tsync
left:   p1 <- 0
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
.if DUPLEX
        @htx  : push S
        @htx  : pushh S
.endif
        @hrx  : pull S
        @hrx  : pullh S
        p1 <- 1
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
.if DUPLEX
        @htx  : push S
        @htx  : pushh S
.endif
        jnrx  quiet
        pull  S
        @hrx  : pullh S
        jmp   left
quiet:  li    S, #0                     ; underrun: a silent frame
        p1 <- 0
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
        li    S, #0
        p1 <- 1
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
        jnrx  quiet
        pull  S
        @hrx  : pullh S
        jmp   left
