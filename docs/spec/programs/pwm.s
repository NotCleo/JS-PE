; pwm.s - PWM and hobby-servo generator: one output, high time updated by the host without glitches
;         (extras_design.md; measure PWM with meter.s)
; words: 19 | engines: 1
; pins: p0 = output (uo_out[6]; OPIN 7 = uo_out[7])
; mem: none
; host: high time per update, 2 bytes low first, in timer steps (clk x 16^PRE): 0 = always low, >= PERIOD = always
;       high (host/extras_layers.py pwm_duty, servo_us). Low until the first update
; PWM: PERIOD 1000, PRE 0 = 50 kHz, 0.1 % steps. Servo: -D PERIOD=62500 -D PRE=1 (20 ms, 320 ns steps)
; update: taken after the pulse end, effective from the next period. Glitch-free while the old high time leaves
;         >= 48 clk of low in the period; after a longer high time one period may be late by <= 48 clk (its pulse that
;         much shorter). A host that pauses between the two bytes holds the output at its level after the pulse end
;         (low; high at 100 % duty) until the second arrives
; limits: high time (0 and PERIOD apart) 8 clk .. PERIOD - 8 clk at PRE 0; PERIOD 64..65535
; bound: end-of-pulse guard armed <= 5 clk after the period start

.equ PERIOD, 1000
.equ PRE,    0                  ; timer prescale 0, 1, 2 = /1, /16, /256
.equ OPIN,   6
.assert (PERIOD >= 64) & (PERIOD <= 65535), "PERIOD 64..65535"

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
        li    R0, #PERIOD - 1
        mov   P, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R1, #PERIOD
        p0 <- 0
        tsync
.entry zero
.code
.org ORG
run:    @tick : p0 <- 1
        .deadline 5
        @tock : p0 <- 0
        jnrx  run
        jmp   upd
full:   @tick : p0 <- 1
        jnrx  full
        jmp   upd
zero:   @tick : p0 <- 0
        jnrx  zero
upd:    @hrx  : pull R0
        @hrx  : pullh R0
        cmp   R0, #1
        jnc   zero                      ; 0
        cmp   R0, R1
        jc    full                      ; >= PERIOD
        mov   R2, R1
        sub   R2, R0
        mov   C, R2                     ; tock R0 steps after the tick
        jmp   run
