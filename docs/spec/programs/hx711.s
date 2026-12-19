; hx711.s - HX711 24-bit ADC reader: ready wait with timeout, 25 / 26 / 27 clocks, power-down (f11_design.md)
; words: 46 | SCK: 2 x HALF clk (HALF 50: 500 kHz; HALF >= 10 = 2.5 MHz, the part's 0.2 us minimum) | engines: 1
; pins: p0 = PD_SCK (uo_out[6]), p1 = DOUT (ui_in[6]); a 5 V module needs a level divider on DOUT
; mem: none
; host: 1 byte: 1 / 2 / 3 = wait for data ready, read with 25 / 26 / 27 clocks (next conversion: A gain 128 / B 32 /
;       A 64); 0 = power down (SCK stays high until the next read command)
; reply: 3 data bytes (MSB first, two's complement) then evt 1; or one event alone: evt 2 not ready within TO_US,
;        evt 3 powered down (SCK high for PD_US), evt 4 DOUT still low after clock 25 (stuck), evt 5 bad command
; timing: DOUT sampled at the SCK fall, >= (HALF - 4) clk after the rise at the pads (part: valid after 0.1 us).
;         SCK high is exactly HALF clk (never stretched; the part powers down above 60 us). Replies after the frame
; limits: TO_US <= 335000; after a power-up at 10 SPS the part needs 400 ms: repeat the command after evt 2

.equ CLK_HZ, 50000000
.equ HALF,   50                  ; SCK high and low time, clk
.equ PRE,    2                   ; prescale of the ready timeout: 0, 1, 2 = /1, /16, /256
.equ TO_US,  330000
.equ PD_US,  80
.equ TO,     (TO_US / 1000) * (CLK_HZ / 1000) / (1 << (4 * PRE))
.equ PDT,    PD_US * (CLK_HZ / 1000000)
.assert (HALF >= 10) & (HALF <= 2500), "HALF: 10 clk .. 50 us"
.assert (TO >= 2) & (TO <= 65535) & (PDT <= 65535) & (PD_US > 60), "timer range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.init
        li    R0, #0                    ; BIND01: p1 = DOUT, ui_in[6]
        lih   R0, #6
        wcfg  BIND01, R0
        li    R0, #0x0DC1               ; CC0: not p1, or tick
        wcfg  CC0, R0
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #TO
        mov   C, R0
        li    R0, #0x27                 ; SHCFG: 8 bits, MSB first, input p1
        mov   L, R0
        li    R2, #PRE << 8
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R1
        cmp   R1, #0
        jz    down
        cmp   R1, #4
        jc    bad
        p0 <- 0                         ; wake
        wcfg  TCFG, R2
        tset  C
        @c0   : jhi p1, late            ; DOUT fell, or the wait ran out
        li    S, #0
        wcfg  TCFG, S
        li    S, #0x2F                  ; 16 bits
        wcfg  SHCFG, S
        tsync
        loop  { @tick : p0 <- 1
                @tick : p0 <- 0, shin }
        mov   R0, S                     ; D23..D8
        wcfg  SHCFG, L
        tsync
        loop  { @tick : p0 <- 1
                @tick : p0 <- 0, shin }
extra:  @tick : p0 <- 1                 ; clocks 25..27
        @tick : p0 <- 0
        add   R1, #-1
        jnz   extra
        @tick : jlo p1, stuck
        @htx  : pushh R0
        @htx  : push R0
        @htx  : push S
        @htx  : evt #1
        jmp   idle
down:   li    S, #0
        wcfg  TCFG, S
        li    S, #PDT & 255
        lih   S, #PDT >> 8
        p0 <- 1
        tset  S
        @tick : nop
        @htx  : evt #3
        jmp   idle
late:   @htx  : evt #2
        jmp   idle
stuck:  @htx  : evt #4
        jmp   idle
bad:    @htx  : evt #5
        jmp   idle
