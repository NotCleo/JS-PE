; stepdir.s - step / direction pulse generator: period, pulse count, direction setup and hold, abort (f11_design.md)
; words: 35 | step period (v + 1) x 16^PRE clk, v from the host; PRE 1 (default): 320 ns steps, 47.7 Hz and up | max
;        step rate with PRE 0: 50 MHz / (HIGH + 14): 781 kHz at 1 us pulses, 438 kHz at 2 us (ISS) | engines: 1
; pins: p0 = STEP (uo_out[6]), p1 = DIR (uo_out[7]), p2 = ESTOP (ui_in[6], high = stop; tie low if unused)
; mem: none
; host: per move 5 bytes: direction (bit 0 = DIR level, bit 1 = re-arm after a stop), count (2 bytes, low first, 0..65535), v = period - 1 in
;       timer steps (2 bytes, low first; v >= HIGH + 13 at PRE 0, >= HIGH + 1 at PRE >= 1: the host checks this,
;       host/f11_layers.py step_move; a smaller v gives short or irregular pulses). A ramp is a list of moves
; reply: evt 1 = move done (one period after the last rise); or 2 bytes pulses not sent (low first) then evt 2: ESTOP
;        was high at a pulse's start. A pulse already started is never cut: latency up to one period
;        The stop latches: every later move without the re-arm bit (a ramp queued ahead) sends nothing and answers
;        with its count and evt 2. The host sets the bit only on the first move it queues after seeing evt 2
; timing: pulse high PULSE_NS rounded up to whole clk at PRE 0 (HIGH clk); at PRE >= 1 (HIGH + 1) steps - 1 clk
;         (2000 ns: 2.22 us); DIR changes >= DIR_NS after the previous move's
;         last fall (hold) and >= DIR_NS before the first rise (setup + one period). Between moves STEP stays low for
;         the command time + 2 x DIR_NS: a ramp built from moves has that pause at each speed change
; bound: fall guard armed <= 9 clk after the pulse's tick, next tick guard <= 13 clk after the fall (no assumption)

.equ CLK_HZ,   50000000
.equ PRE,      1
.equ KHZ,      CLK_HZ / 1000
.equ PULSE_NS, 2000
.equ DIR_NS,   5000
.equ HIGH,     ((PULSE_NS * KHZ + 999999) / 1000000) * (PRE == 0) + (PULSE_NS * KHZ / (1000000 << (4 * PRE))) * (PRE != 0)
.equ DT,       (DIR_NS * KHZ + (1000000 << (4 * PRE)) - 1) / (1000000 << (4 * PRE))
.assert (HIGH >= 1) & (HIGH <= 255) & (DT >= 1) & (DT <= 255), "PULSE_NS / DIR_NS out of range for PRE"
.assert (PRE > 0) | (HIGH >= 10), "PRE 0: pulses >= 10 clk"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.pad uo7, p1
.init
        li    R0, #6                    ; BIND23: p2 = ESTOP, ui_in[6]
        wcfg  BIND23, R0
        li    R0, #0x17                 ; SHCFG: LSB first (the direction bit)
        wcfg  SHCFG, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #HIGH
        mov   L, R0
        li    R2, #DT
        p0 <- 0
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S                  ; direction
go:     @hrx  : pull R0
        @hrx  : pullh R0                ; count
        @hrx  : pull R1
        @hrx  : pullh R1                ; period - 1
        mov   P, R1
        sub   R1, L
        mov   C, R1                     ; tock HIGH steps after a tick
        tset  R2                        ; direction hold
        @tick : p1 <- out
        tset  R2                        ; direction setup
        @tick : nop
        cmp   R0, #0
        jz    done
        tsync
step:   @tick : jhi p2, stop
        .deadline 9
        p0 <- 1
        @tock : p0 <- 0
        .deadline 13, step
        add   R0, #-1
        jnz   step
        @tick : nop                     ; the last low time
done:   @htx  : evt #1
        jmp   idle
stop:   @htx  : push R0
        @htx  : pushh R0
        @htx  : evt #2
        @hrx  : pull S                  ; stopped: only a move with the re-arm bit runs
        li    R1, #2
        tst   S, R1
        jnz   go
        @hrx  : pull R0
        @hrx  : pullh R0
        @hrx  : pull R1
        @hrx  : pullh R1
        jmp   stop
