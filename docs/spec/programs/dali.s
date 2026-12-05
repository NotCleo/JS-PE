; dali.s - DALI (IEC 62386) master: 16-bit forward frame, 8-bit backward frame with answer window (extras_design.md)
; words: 54 | 1200 bit/s, TE = 416.67 us (timer prescale 16, fraction) | engines: 1
; pins: p0 = TX (uo_out[6]), p1 = RX (ui_in[RPIN]); both high = bus idle; the DALI bus needs an external interface
; mem: none
; host: per forward frame 2 bytes: data, address (host/extras_layers.py dali_forward; address goes first on the bus).
;       Exactly one answer per frame: byte then evt 2 = backward frame; evt 1 = no backward frame within 12 ms;
;       evt 3 = broken backward frame (code violation, collision); evt 4 = bus low before sending (frame dropped), or held low after that for about 67 ms (also 64 edges without a
;       2.5 TE pause).
;       Host rules: >= 22 TE between forward frames, send-twice commands, retries
; rx: sampled 3/4 bit after each mid-bit edge, edges before that ignored, no edge by 5/4 bit = violation
;     (tolerance measured: TE +-10 %)
; bound: no deadline needed: all spacings >= 1/2 TE = 10 000 clk

.equ CLK_HZ, 50000000
.equ PRE,    1                  ; timer prescale 0 or 1 (tests at a low CLK_HZ use 0)
.equ TEQ,    (CLK_HZ * (16 >> (4 * PRE))) / 150         ; TE in 1/256 timer steps
.equ TE,     TEQ / 256
.equ FRAC,   TEQ % 256
.equ RXV,    TE * 5 / 2 - 1     ; one-shot: no mid-bit edge within 2.5 TE
.equ TOCKC,  RXV + 1 - TE * 3 / 2                       ; sample 1.5 TE after a mid-bit edge
.equ NOANS,  (CLK_HZ / 1000 * 12) >> (4 * PRE)
.equ TPLAIN, (PRE << 8) | FRAC
.equ TSYNC,  0x5C00 | TPLAIN    ; windowed sync on both edges of p1
.equ RPIN,   6
.equ LOWMAX, 64                 ; 64 x 2.5 TE = 67 ms of a bus held low
.assert (NOANS <= 65535) & (TE >= 64), "timer range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.init
        li    R0, #RPIN                 ; BIND01: p1 = RX pad
        lih   R0, #RPIN
        wcfg  BIND01, R0
        li    R0, #1                    ; TAPCFG: q = inverted data bit
        wcfg  TAPCFG, R0
        li    R0, #TOCKC
        mov   C, R0
        li    R0, #0x0EC9               ; CC0: fall p1, or tick
        wcfg  CC0, R0
        li    R0, #0x1A0C               ; CC1: tick, abort (no mid-bit edge)
        wcfg  CC1, R0
        li    R0, #viol
        wcfg  WV1, R0
        li    R1, #TE - 1
        li    R2, #TSYNC
        p0 <- 1
.entry idle
.code
.org ORG
idle:   watch #0
        li    R0, #TPLAIN
        wcfg  TCFG, R0
        li    R0, #0x000F               ; SHCFG: 16 bits, MSB first
        wcfg  SHCFG, R0
        @hrx  : pull S                  ; data
        @hrx  : pullh S                 ; address
        jlo   p1, stuck
        mov   P, R1
        tsync
        @tick : p0 <- 0                 ; start bit
        @tick : p0 <- 1
        loop { @tick : p0 <- q
               @tick : p0 <- out }
        @tick : p0 <- 1                 ; end of the last bit: bus idle (stop bits)
        li    R0, #NOANS
        tset  R0
        @c0   : jhi p1, none            ; start bit fall, or no answer
        li    R0, #RXV
        mov   P, R0
        tset  R0
        watch #2
        @rise p1 : nop                  ; start bit mid edge
        tset  R0
        wcfg  TCFG, R2
        li    R0, #0x00A7               ; SHCFG: 8 bits, MSB first, input p1, inverted
        wcfg  SHCFG, R0
        loop { @tock : shin }
        @tock : jlo p1, viol            ; after the last mid-bit edge: stop bit level
        watch #0
        @c0   : jlo p1, viol            ; one more edge is a violation
        @htx  : push S
        @htx  : evt #2
        jmp   idle
none:   @htx  : evt #1
        jmp   idle
viol:   watch #0
        li    R0, #TPLAIN
        wcfg  TCFG, R0
        li    R0, #RXV
        li    S, #LOWMAX
quiet:  tset  R0                        ; evt 3 once the bus has been high for 2.5 TE
        @c0   : jhi p1, broken
        add   S, #-1
        jnz   quiet                     ; LOWMAX falls or 2.5 TE spans without that: the bus is down
stuck:  @htx  : evt #4
        jmp   idle
broken: @htx  : evt #3
        jmp   idle
