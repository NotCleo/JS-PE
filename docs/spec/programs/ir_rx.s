; ir_rx.s - infrared receive: mark / space lengths of a demodulating receiver module, frame end by silence; RC5, RC6,
;           Sony SIRC and NEC are decoded on the RP2350 (extras_design.md; nec.s decodes NEC on the chip)
; words: 15 | engines: 1 | timer prescale 256 at 50 MHz (5.12 us steps)
; pins: p0 = receiver module output (ui_in[IPIN], active low; BIND invert: mark = 1; INV = 0 for active high)
; mem: none
; host: per segment 2 bytes, low first: T; length = (SIL - T) steps. Segments alternate mark, space, mark, ... and a
;       frame ends with evt 1 (silence of SIL steps = 12 ms after a mark; the silence itself is not reported) or evt 2
;       (the mark itself lasted SIL: stuck input; the next frame starts after the input releases).
;       Decoders: host/extras_layers.py ir_frames, ir_decode
; limits: segments >= 2 steps; lengths +-1 step (+-5 us). The 4-byte FIFO holds one mark / space pair: with the link
;         at B = 16 segments >= 0.1 ms never fill it; a host that stops reading loses segments (OVR notice)
; bound: no deadline needed: edges are >= 100 us apart, <= 4 instructions follow each

.equ CLK_HZ, 50000000
.equ PRE,    2                  ; timer prescale 0, 1, 2 = /1, /16, /256 (tests at a low CLK_HZ use 1)
.equ STEP,   (1 << (4 * PRE)) * (1000000000 / CLK_HZ)  ; ns per timer step
.equ SIL,    12000000 / STEP    ; end of frame: 12 ms (longer than the 9 ms NEC leader mark)
.equ INV,    1
.equ IPIN,   6
.assert (SIL >= 16) & (SIL <= 65535), "SIL range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.init
        li    R0, #IPIN | (INV << 5)    ; p0 = pad, mark = 1
        wcfg  BIND01, R0
        li    R0, #SIL
        mov   P, R0
        li    R0, #0x0C00 | (PRE << 8)  ; TCFG: restart on both edges of p0, prescale
        wcfg  TCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (end of frame)
        wcfg  CC0, R0
        li    R0, #fin
        wcfg  WV0, R0
.entry start
.code
.org ORG
start:  watch #0                        ; a re-RUN after a STOP mid-frame
idle:   @rise p0 : watch #1             ; first mark: silence watcher on (the edge restarted the timer)
seg:    @fall p0 : mov R1, T            ; mark length
        push  R1
        pushh R1
        @rise p0 : mov R1, T            ; space length
        push  R1
        pushh R1
        jmp   seg
fin:    watch #0
        jhi   p0, stuck
        @htx  : evt #1
        jmp   idle
stuck:  @htx  : evt #2
        jmp   idle
