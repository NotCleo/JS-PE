; tm1637.s - TM1637 LED driver / keyscan, two-wire: start, bytes LSB first, ACK from the chip, stop (f11_design.md)
; words: 62 | CLK: 4 x Q clk per bit (Q 125: 100 kHz; Q 25: 500 kHz, the part's limit) | engines: 1
; pins: p0 = CLK (uo_out[6]), p1 = DIO (uio[4], open drain, pull-up to 3.3 V)
; mem: none
; host: header, then bytes: header = n (1..127), + 0x80 to read one byte (the keys) after them; one frame per header
;       (START, n bytes, [key byte], STOP). The commands and addresses are the host's (host/f11_layers.py tm_*)
; reply: [key byte if header bit 7] then evt 1; evt 2 = a byte was not acknowledged (the rest of the frame is
;        dropped, STOP sent); evt 3 = DIO low before START (no pull-up, stuck), header and bytes dropped
; timing: DIO changes Q clk after the CLK fall, Q clk before the rise; DIO sampled Q clk after the rise. A late host
;         stretches the CLK high phase (allowed). The DIO pull-up rise time must be below Q clk
; bound: every in-frame wait is a tick of the quarter timer; the next one is armed in time for Q >= 12

.equ CLK_HZ, 50000000
.equ Q,      125                 ; quarter bit, clk
.assert (Q >= 12) & (Q <= 65536), "Q >= 12"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.pad uio4, p1, od
.init
        li    R0, #0                    ; BIND01: p1 = DIO, uio_in[4]
        lih   R0, #12
        wcfg  BIND01, R0
        li    R0, #Q - 1
        mov   P, R0
        li    R0, #0x37                 ; SHCFG: 8 bits, LSB first, input p1
        wcfg  SHCFG, R0
        p0 <- 1
        p1 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull R1
        mov   C, R1                     ; header
        cmp   R1, #0x80
        jnc   go
        add   R1, #-128                 ; byte count
go:     @hrx  : pull S
        tsync
        @tick : jlo p1, stuck           ; DIO had Q clk to rise after the last STOP
        @tick : p1 <- 0                 ; START
bit:    @tick : p0 <- 0
        @tick : p1 <- out
        @tick : p0 <- 1
        @tick : nop
        jw    bit
        @tick : p0 <- 0                 ; ACK clock
        @tick : p1 <- 1
        @tick : p0 <- 1
        @tick : jhi p1, nak
        add   R1, #-1
        jz    last
        @hrx  : pull S
        tsync
        jmp   bit
last:   mov   R0, C
        cmp   R0, #0x80
        jnc   wend
rbit:   @tick : p0 <- 0                 ; key byte
        @tick : nop
        @tick : p0 <- 1
        @tick : shin
        jw    rbit
        mov   R2, S
        @tick : p0 <- 0                 ; ninth clock, DIO released
        @tick : nop
        @tick : p0 <- 1
        @tick : nop
        call  stop
        @htx  : push R2
        jmp   ok
wend:   call  stop
ok:     @htx  : evt #1
        jmp   idle
nak:    add   R1, #-1
        jz    nstop
drop:   @hrx  : pull S
        add   R1, #-1
        jnz   drop
        tsync
nstop:  call  stop
        @htx  : evt #2
        jmp   idle
stuck:  add   R1, #-1                   ; one byte already taken
        jz    sev
        @hrx  : pull S
        jmp   stuck
sev:    @htx  : evt #3
        jmp   idle
stop:   @tick : p0 <- 0
        @tick : p1 <- 0
        @tick : p0 <- 1
        @tick : p1 <- 1                 ; STOP
        ret
