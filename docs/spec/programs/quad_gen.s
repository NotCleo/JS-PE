; quad_gen.s - quadrature signal generator: whole cycles (4 edges) in either direction (extras_design.md)
; words: 21 | engines: 1
; pins: p0 = A (uo_out[6]), p1 = B (uo_out[7]); both low between commands
; mem: none
; host: one byte per command: bit 7 = direction (0: A leads B, quad.s counts up), bits 6..0 = cycles (0: nothing).
;       Commands queued back to back continue after one extra pause
; timing: one edge every STEP clk (periodic timer; STEP 100 = 500 k edges/s)
; bound: no deadline needed: edges are timer ticks, a late one only moves that edge (STEP >= 20 keeps the grid)

.equ STEP,  100
.assert (STEP >= 20) & (STEP <= 65536), "STEP 20..65536"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    48
.engine ENG
.pad uo6, p0
.pad uo7, p1
.init
        li    R0, #STEP - 1
        mov   P, R0
        p0 <- 0
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        li    R1, #127
        and   R1, R0
        jz    idle
        tsync
        cmp   R0, #128
        jc    down
up:     @tick : p0 <- t
        @tick : p1 <- t
        @tick : p0 <- t
        @tick : p1 <- t
        add   R1, #-1
        jnz   up
        jmp   idle
down:   @tick : p1 <- t
        @tick : p0 <- t
        @tick : p1 <- t
        @tick : p0 <- t
        add   R1, #-1
        jnz   down
        jmp   idle
