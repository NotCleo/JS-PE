; hcsr04.s - HC-SR04 ultrasonic ranger, measuring side: 10 us trigger, echo width (extras_design.md)
; words: 22 | timer prescale 256 at 50 MHz (5.12 us steps = 0.9 mm) | engines: 1
; pins: p0 = TRIG (uo_out[6]), p1 = ECHO (ui_in[EPIN]; a 5 V module needs a level divider)
; mem: none
; host: any byte = one measurement; reply: echo width in steps, 2 bytes low first (host/extras_layers.py sr04_mm),
;       or evt 1 = no echo within NOECHO, evt 2 = echo longer than ECHOMAX (45 ms), evt 3 = echo already high (no
;       trigger sent). Wait >= 60 ms between measurements (sensor rule, host)
; accuracy: width +-1 step; trigger 10.2 us
; bound: no deadline needed: level conditions with a timer tick; every wait ends on a tick

.equ CLK_HZ,  50000000
.equ PRE,     2                  ; timer prescale 0, 1, 2 = /1, /16, /256 (tests at a low CLK_HZ use 1)
.equ STEP,    (1 << (4 * PRE)) * (1000000000 / CLK_HZ)  ; ns per timer step
.equ NOECHO,  5000000 / STEP
.equ ECHOMAX, 45000000 / STEP
.equ TRIG,    10000 / STEP       ; one-shot value: TRIG + 1 steps
.equ EPIN,    6
.assert (ECHOMAX <= 65535) & (NOECHO >= 2), "timer range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.init
        li    R0, #EPIN                 ; BIND01: p1 = ECHO pad
        lih   R0, #EPIN
        wcfg  BIND01, R0
        li    R0, #0x0EC1               ; CC0: p1 or tick
        wcfg  CC0, R0
        li    R0, #0x0DC1               ; CC1: not p1, or tick
        wcfg  CC1, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R1, #NOECHO
        li    R2, #ECHOMAX
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        jhi   p1, stuck
        li    R0, #TRIG + (TRIG == 0)
        p0 <- 1
        tset  R0
        @tick : p0 <- 0
        tset  R1
        @c0   : jlo p1, none            ; echo rose, or the wait ran out
        tset  R2
        @c1   : jhi p1, long            ; echo fell, or too long
        mov   S, T
        mov   R0, R2
        sub   R0, S
        @htx  : push R0
        @htx  : pushh R0
        jmp   idle
none:   @htx  : evt #1
        jmp   idle
long:   @htx  : evt #2
        jmp   idle
stuck:  @htx  : evt #3
        jmp   idle
