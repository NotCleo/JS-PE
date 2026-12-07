; spdif_tx.s - S/PDIF (IEC 60958) transmitter: preambles and biphase mark on the chip (f11_design.md)
; words: 34 | solo slot map (no other engine runs) | UI = CLK_HZ / (128 FS), fraction on the timer | engines: 1
; pins: p0 = S/PDIF out (uo_out[6]; coax or optical driver external)
; mem: none
; host: 16-bit words, low byte first: A0, then per subframe n: A(n+1), B(n); A = preamble mask (bits 3:0: B 0x3,
;       M 0xC, W 0x6) + time slots 4..15 in bits 15:4; B = time slots 16..31 (V, U, C, P included). The host builds
;       preambles, status and parity (host/f11_layers.py spdif_stream); the A after the last subframe is 0 (no preamble):
;       the end of the stream. Sending in chunks: f11_layers SpdifStream, which closes only on end().
;       4 bytes per subframe = 8 x FS bytes/s (48 kHz: 384 kB/s)
; reply: evt 1 = stream ended (the closing 0 word held and no byte waiting); evt 2 = underrun, inside a subframe (OVR)
;        or at its end: the rest of the bytes is dropped until QUIET clk pass without one, then a new stream (from A0)
; rates (ISS, host link, f11 tests): 48 kHz needs link B <= 8 at 50 MHz; 32 kHz runs at B = 16
; jitter: edges lie on the clk grid. Fractional UI (48 kHz at 50 MHz: 8 + 35/256 clk, -165 ppm): 1 clk peak to peak
;         = 0.12 UI. 0 only with an integer UI: CLK_HZ = 43000000, FS = 47991 (7 clk, -186 ppm from 48 kHz)
; bound: every guard is armed <= 6 clk after the previous tick (UI >= 7 clk)

.equ CLK_HZ, 50000000
.equ FS,     48000
.equ UIHZ,   FS * 128
.equ UI,     CLK_HZ / UIHZ
.equ FRAC,   ((CLK_HZ % UIHZ) * 256 + UIHZ / 2) / UIHZ
.equ QUIET,  4000                ; clk without a byte that ends the drain after an underrun
.assert (UI >= 7) & (UI <= 65536) & (FRAC <= 255), "UI >= 7 clk"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.slots ENG, ENG, ENG, ENG
.pad uo6, p0
.init
        li    R0, #UI - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x011F               ; SHCFG: 16 bits, LSB first, differential (a 1 bit toggles)
        wcfg  SHCFG, R0
        li    R0, #0x0ECF               ; CC0: a host byte, or tick
        wcfg  CC0, R0
        li    R1, #QUIET
        p0 <- 0
        ovclr
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; A0
        @hrx  : pullh R0
        tset  R1                        ; let the host fill the FIFO
        @tick : nop
        tsync
sub:    @tick : p0 <- t                 ; UI 0
        .deadline 6
        @tick : mov S, R0               ; UI 1
        .deadline 6
        @tick : pull R0                 ; UI 2: the next A
        .deadline 6
        pullh R0
        @tick : p0 <- t                 ; UI 3
        .deadline 6
        @tick : p0 <- out               ; UI 4..7: preamble mask
        .deadline 6
        @tick : p0 <- out
        .deadline 6
        @tick : p0 <- out
        .deadline 6
        @tick : p0 <- out
        .deadline 6
        loop  { @tick : p0 <- t         ; slots 4..15
                @tick : p0 <- out }
        .deadline 6
        pull  S                         ; B
        pullh S
        loop  { @tick : p0 <- t         ; slots 16..31
                @tick : p0 <- out }
        .deadline 6, sub
        jovr  under
        jrx   sub
        cmp   R0, #0                    ; the A held: 0 = the closing dummy
        jnz   under                     ; a real A: the host is only late
        @htx  : evt #1
        jmp   idle
under:  ovclr
        @htx  : evt #2
drain:  tset  R1
        @c0   : nop
        jrx   more
        jmp   idle
more:   pull  S
        jmp   drain
