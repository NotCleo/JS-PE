; ltc_tx.s - SMPTE LTC transmitter: biphase mark from host bytes, frames built on the host (f12_design.md)
; modes: FPS 24, 25 or 30 (default); NTSC = 1: 30000 / 1001 frames/s (29.97, with or without drop-frame numbering)
; words: 6 | max: 3.5 Mbit/s of biphase mark (HALF >= 7, ISS); LTC is 80 x FPS bit/s | engines: 1
; pins: p0 = LTC out (uo_out[6]; level shifter / transformer and the rise-time filter external)
; mem: none
; host: 10 bytes per frame, bits 0..79 LSB first, sync word included (host/f12_layers.py ltc_frame); the bytes
;       back to back (stream FIFO 4 deep: a byte every 8 bit times, 3.3 ms at 30 fps)
; line: an edge at every bit start, a second one in the middle of a 1; held at its last level when the host stops
; reply: evt 1 = stream ended (no byte waiting at the end of a byte)
; bound: every guard is armed <= 5 clk after the previous half-bit tick (HALF >= 7 clk)

.equ CLK_HZ,  50000000
.equ FPS,     30
.equ NTSC,    0
.equ DEN,     1000 + NTSC
.equ RATE2,   2 * 80 * FPS * 1000           ; 2 x bit rate x DEN / ... : half bits per DEN seconds
.equ HALF,    CLK_HZ * DEN / RATE2
.equ FRAC,    (CLK_HZ * DEN % RATE2) * 256 / RATE2
.assert (HALF >= 7) & (HALF <= 65535) & ((NTSC == 0) | (FPS == 30)), "HALF >= 7 clk, HALF <= 65535; NTSC only at 30"

.equ ENG,     0                 ; engine and load address: override with -D
.equ ORG,     16
.engine ENG
.pad uo6, p0
.init
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x0517               ; SHCFG: 8 bits, LSB first, diff (`out` toggles on a 1), apull
        wcfg  SHCFG, R0
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S
        tsync
        loop {                          ; apull: goes on while the next byte is there at the end of a byte
          @tick : p0 <- t               ; bit start
          @tick : p0 <- out             ; middle: an edge for a 1
        }
        @htx  : evt #1
        jmp   idle
