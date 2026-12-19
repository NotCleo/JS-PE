; ppm.s - RC pulse-position modulation (PPM sum signal) generator: fixed pulses, channel values from the host
;         (extras_design.md; decode: meter.s PRE = 1 + host/extras_layers.py ppm_decode)
; words: 8 | step 320 ns (timer prescale 16) | engines: 1
; pins: p0 = PPM output (uo_out[6]; OPIN 7 = uo_out[7]), pulse = high, idle low
; mem: none
; host: per pulse 2 bytes, low first: the gap after it in steps (host/extras_layers.py ppm_frame: one gap per channel
;       = channel time - pulse, then the sync gap; any channel count). A pulse is PW steps; a frame is closed by the
;       first pulse of the next one. A late host only lengthens a gap (reads as a sync gap)
; timing: pulse (PW + 1) steps (300 us as written); channel = pulse + (gap + 1) steps + <= 1 step
; bound: no deadline needed: every wait is a timer tick or the host

.equ CLK_HZ, 50000000
.equ PW_US,  300
.equ PW,     PW_US * (CLK_HZ / 1000000) / 16 - 1
.equ OPIN,   6
.assert (PW >= 2) & (PW <= 65535), "pulse length"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if OPIN == 6
.pad uo6, p0
.else
.pad uo7, p0
.assert OPIN == 7, "OPIN 6 or 7"
.endif
.init
        li    R0, #0x0100               ; TCFG: prescale 16
        wcfg  TCFG, R0
        li    R1, #PW
        p0 <- 0
.entry go
.code
.org ORG
go:     @hrx  : pull R0                 ; gap after this pulse
        @hrx  : pullh R0
        p0 <- 1
        tset  R1
        @tick : p0 <- 0
        tset  R0
        @tick : nop                     ; end of the gap
        jmp   go
