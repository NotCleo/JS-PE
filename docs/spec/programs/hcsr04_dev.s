; hcsr04_dev.s - HC-SR04 sensor emulator: answers a trigger pulse with an echo of the width set by the host
;               (extras_design.md)
; words: 14 | timer prescale 256 at 50 MHz (5.12 us steps) | engines: 1
; pins: p0 = TRIG (ui_in[TPIN]), p1 = ECHO (uo_out[7])
; mem: none
; host: echo width in steps - 1, 2 bytes low first (host/extras_layers.py sr04_echo); 0 = no echo (also the start
;       value). A new value is taken at the next trigger and kept until replaced
; timing: triggers shorter than 5.12 us are ignored; ECHO rises DELAY (450 us) + <= 2 steps after the 5.12 us check;
;         triggers during an answer are ignored
; bound: no deadline needed: level conditions and timer ticks

.equ CLK_HZ, 50000000
.equ PRE,    2                  ; timer prescale 0, 1, 2 = /1, /16, /256 (tests at a low CLK_HZ use 1)
.equ STEP,   (1 << (4 * PRE)) * (1000000000 / CLK_HZ)  ; ns per timer step
.equ DELAY,  450000 / STEP
.equ MINW,   5000 / STEP        ; trigger check: MINW + 1 steps
.equ TPIN,   5

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.pad uo7, p1
.init
        li    R0, #TPIN                 ; BIND01: p0 = TRIG pad
        wcfg  BIND01, R0
        li    R0, #0x0DC0               ; CC0: not p0, or tick
        wcfg  CC0, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #MINW
        li    R1, #DELAY
        li    R2, #0                    ; no echo
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @rise p0 : nop
        tset  R0
        @c0   : jlo p0, idle            ; too short
        tset  R1
        @tick : nop                     ; response delay
        jnrx  go
        pull  R2
        @hrx  : pullh R2
go:     cmp   R2, #1
        jnc   idle                      ; 0: no echo
        p1 <- 1
        tset  R2
        @tick : p1 <- 0
        jmp   idle
