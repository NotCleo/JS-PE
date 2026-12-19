; wiegand_rx.s - Wiegand receiver (panel side): D0 / D1 pulses to bytes, frame end by silence (extras_design.md)
; words: 45 | pulses >= 1 us, bit spacing >= 4 us | engines: 1
; pins: p0 = D0 (ui_in[APIN]), p1 = D1 (ui_in[BPIN]), idle high; 5 V lines need a level divider
; mem: none
; host: per frame count / 8 data bytes (bits MSB first), then one byte with the last count % 8 bits in its low bits
;       (meaningless if 0), the bit count (modulo 256), evt 1. evt 2 = both lines low at once, evt 3 = a line stuck
;       low; both drop the frame (data bytes already sent) and wait for END of silence.
; late host: a data byte that finds the FIFO full is lost (OVR; wiegand_receive reports that frame as "short"). If
;       the end-of-frame report itself has to wait, it is followed by evt 4: pulses of that wait and up to the next
;       END of silence are dropped, so a following frame is lost whole, never delivered in part
;       Decode / parity: host/extras_layers.py wiegand_receive, wiegand_parse
; end: END_US = 5 ms without a new pulse
; bound: no deadline needed: events are pulses >= 1 us, <= 5 instructions after each

.equ CLK_HZ, 50000000
.equ END_US, 5000
.equ PRE,    1                  ; timer prescale 0 or 1
.equ TEND,   END_US * (CLK_HZ / 1000000) >> (4 * PRE)
.equ APIN,   5
.equ BPIN,   6
.assert (TEND <= 65535) & (TEND >= 20), "END_US range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.init
        li    R0, #APIN                 ; BIND01: p0 = D0, p1 = D1
        lih   R0, #BPIN
        wcfg  BIND01, R0
        li    R0, #0x00A7               ; SHCFG: 8 bits, MSB first, input p1, inverted (D1 pulse = 1)
        wcfg  SHCFG, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #0x0710               ; CC0: p0 low or p1 low
        wcfg  CC0, R0
        li    R0, #0x1A0C               ; CC1: tick, abort (silence)
        wcfg  CC1, R0
        li    R0, #fin
        wcfg  WV1, R0
        li    R2, #TEND
.entry idle
.code
.org ORG
idle:   watch #0
        wrst
        li    S, #0
        li    R1, #0                    ; bit count
bit:    @c0   : shin                    ; a line went low: the bit is "D1 is low"
        jlo   p0, zero
        call  book
        @rise p1 : nop                  ; an end that already happened is latched
        jmp   bit
zero:   jlo   p1, both
        call  book
        @rise p0 : nop
        jmp   bit
book:   tset  R2                        ; silence timeout from this pulse
        watch #2
        add   R1, #1
        jw    part
        push  S
part:   ret
fin:    watch #0
        cmp   R1, #0
        jz    idle                      ; end of the silence after an error
        jlo   p0, stuck
        jlo   p1, stuck
        jntx  slow                      ; no room: the host is behind and a frame may start meanwhile
        push  S
        jntx  slow2
        push  R1
        jntx  slow3
        evt   #1
        jmp   idle
slow:   @htx  : push S
slow2:  @htx  : push R1
slow3:  @htx  : evt #1
        @htx  : evt #4
        jmp   drop                      ; whatever is on the lines now is not a whole frame
both:   watch #0
        @htx  : evt #2
        jmp   drop
stuck:  @htx  : evt #3
drop:   li    R1, #0
quiet:  tset  R2                        ; restarted while a line is low; the tick ends the dropped frame
        watch #2
        @c0   : nop
        jmp   quiet
