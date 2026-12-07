; hx711_dev.s - HX711 ADC emulator: data ready, 24 data bits, gain clocks counted, power-down seen (f11_design.md)
; words: 38 | follows SCK high and low >= 8 clk (3.1 MHz) | engines: 1
; pins: p0 = PD_SCK (ui_in[5]), p1 = DOUT (uo_out[7]; high = not ready)
; mem: none
; host: per conversion 3 bytes, value little endian (D7..0 first). DOUT falls when they are in
; reply: after QUIET_US without an SCK edge: one byte = number of clocks of the frame (25, 26, 27: next gain);
;        evt 1 = SCK high for QUIET_US (power-down; also after the byte if the clocks of a frame came first),
;        evt 2 = frame cut below 24 clocks. DOUT is high again after each; the next conversion needs new bytes
; timing: DOUT changes 3..4 clk (<= 80 ns at 50 MHz) after the SCK rise at the pad (part: <= 0.1 us)
; limits: a frame ends only after QUIET_US, so the master's next read starts >= QUIET_US after the last clock; a
;         power-down while no conversion is queued is reported (evt 1) when the next bytes arrive

.equ CLK_HZ,   50000000
.equ QUIET_US, 62                ; the part powers down above 60 us
.equ QUIET,    QUIET_US * (CLK_HZ / 1000000)
.assert (QUIET <= 65535) & (QUIET >= 40), "timer range"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.pad uo7, p1
.init
        li    R0, #5                    ; BIND01: p0 = SCK, ui_in[5]
        wcfg  BIND01, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
        li    R0, #QUIET - 1
        mov   P, R0
        li    R0, #0x0C00               ; TCFG: restart on both SCK edges
        wcfg  TCFG, R0
        li    R0, #0x07                 ; SHCFG: 8 bits, MSB first
        mov   L, R0
        li    R0, #0x0F                 ; 16 bits
        mov   C, R0
        p1 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; D7..D0
        @hrx  : pull S                  ; D15..D8
        @hrx  : pullh S                 ; D23..D16
        wcfg  SHCFG, C
        li    R2, #cut
        wcfg  WV0, R2
        jhi   p0, off                   ; powered down meanwhile
        p1 <- 0                         ; ready
        @rise p0 : p1 <- out
        watch #1
        loop  { @rise p0 : p1 <- out }
        mov   S, R0
        wcfg  SHCFG, L
        loop  { @rise p0 : p1 <- out }
        @rise p0 : p1 <- 1              ; clock 25
        li    R1, #25
        li    R2, #done
        wcfg  WV0, R2
more:   @rise p0 : nop
        add   R1, #1
        jmp   more
done:   watch #0
        jhi   p0, doff
        @htx  : push R1
        jmp   idle
doff:   add   R1, #-1                   ; the last rise was the power-down
        @htx  : push R1
        jmp   off
cut:    watch #0
        jhi   p0, off
        p1 <- 1
        @htx  : evt #2
        jmp   idle
off:    p1 <- 1
        @htx  : evt #1
        jlo   p0, idle
        @fall p0 : nop
        jmp   idle
