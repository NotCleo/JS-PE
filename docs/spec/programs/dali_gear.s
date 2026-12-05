; dali_gear.s - DALI (IEC 62386) control gear side: receive forward frames, send a backward frame (extras_design.md)
; words: 58 | 1200 bit/s, TE = 416.67 us (timer prescale 16, fraction) | engines: 1
; pins: p0 = TX (uo_out[7]), p1 = RX (ui_in[RPIN]); both high = bus idle; the DALI bus needs an external interface
; mem: none
; host: per good forward frame 2 bytes: data, address. To answer, send 1 byte: within 4.5 ms of receiving them it
;       goes out 13.5 TE after the last bit (9.5 TE after the stop bits, inside 7..22 TE counted either way), within
;       7.5 ms at 20.5 TE; later it is dropped when the next good frame has arrived, before that frame is handed over
;       (a reply later still, after that handover, cannot be told from an answer to it). No answer = send nothing.
;       evt 3 = broken forward frame (discarded, reported when the bus is quiet again)
; rx: as dali.s (sample 3/4 bit after a mid-bit edge, no edge by 5/4 bit = violation)
; bound: no deadline needed: all spacings >= 1/2 TE = 10 000 clk

.equ CLK_HZ, 50000000
.equ PRE,    1                  ; timer prescale 0 or 1 (tests at a low CLK_HZ use 0)
.equ TEQ,    (CLK_HZ * (16 >> (4 * PRE))) / 150         ; TE in 1/256 timer steps
.equ TE,     TEQ / 256
.equ FRAC,   TEQ % 256
.equ RXV,    TE * 5 / 2 - 1     ; one-shot: no mid-bit edge within 2.5 TE
.equ TOCKC,  RXV + 1 - TE * 3 / 2                       ; sample 1.5 TE after a mid-bit edge
.equ GAP,    TE * 11            ; from the end-of-frame tick (1.5 TE after the last bit) to the first answer slot
.equ LATE,   TE * 7             ; from the first to the second one
.equ TPLAIN, (PRE << 8) | FRAC
.equ TSYNC,  0x5C00 | TPLAIN    ; windowed sync on both edges of p1
.equ RPIN,   5
.assert (LATE <= 65535) & (TE >= 64), "timer range"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    80
.engine ENG
.pad uo7, p0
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
        li    R0, #RXV
        mov   P, R0
        @fall p1 : tset R0              ; start bit
        watch #2
        @rise p1 : nop                  ; start bit mid edge
        tset  R0
        wcfg  TCFG, R2
        li    R0, #0x00AF               ; SHCFG: 16 bits, MSB first, input p1, inverted
        wcfg  SHCFG, R0
        loop { @tock : shin }
        @tock : jlo p1, viol
        watch #0
        @c0   : jlo p1, viol            ; stop bits good
drop:   jnrx  give                      ; answers still queued are for an earlier frame
        @hrx  : pull R0
        jmp   drop
give:   @htx  : push S                  ; data
        @htx  : pushh S                 ; address
        li    R0, #GAP
        tset  R0
        @tick : nop
        jrx   send
        li    R0, #LATE
        tset  R0
        @tick : nop
        jnrx  idle                      ; no answer
send:   li    R0, #0x0007               ; SHCFG: 8 bits, MSB first
        wcfg  SHCFG, R0
        pull  S
        li    R0, #TPLAIN
        wcfg  TCFG, R0
        mov   P, R1
        tsync
        @tick : p0 <- 0                 ; start bit
        @tick : p0 <- 1
        loop { @tick : p0 <- q
               @tick : p0 <- out }
        @tick : p0 <- 1
        @tick : nop                     ; our own edges are answered before the next start is awaited
        jmp   idle
viol:   watch #0
        li    R0, #TPLAIN
        wcfg  TCFG, R0
        li    R0, #RXV
quiet:  tset  R0                        ; report once the bus has been high for 2.5 TE
        @c0   : jlo p1, quiet
        @htx  : evt #3
        jmp   idle
