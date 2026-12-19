; onewire_dev.s - 1-Wire slot-level responder: answers a reset with presence, then sends host bytes slot by slot and
;                 returns every byte seen on the wire (scripted device: Read ROM, scratchpad; extras_design.md)
; words: 30 | slot: sample 30 us after the fall (standard); -D constants for overdrive | engines: 1
; pins: p0 = DQ (uio[7], open drain; DQPAD selects 2 or 4)
; mem: none
; host: bytes to send, one per byte slot, taken at the byte's first fall (FIFO empty: 0xFF = listen); each byte
;       slot returns the byte on the wire, LSB first. evt 1 = reset seen (presence sent). Queue a reply after evt 1
;       (before the master's first slot): [0xFF for the command byte, reply bytes]. A reset throws away whatever is
;       still queued (read until the link is silent for QUIET clk, before evt 1), so an abandoned read leaves nothing;
;       each leftover byte costs 3.7 us before evt 1: at overdrive (48 us reset high) at most 7 may be left over.
;       A host still sending the old reply more slowly than that must stop at evt 1. Command decode and Search ROM are
;       not done: the master's choices arrive too late for a host answer
; reset: DQ still low TRST after the sample point (total > TSMP + TRST = 300 us, overdrive 30 us) -> presence TPDH
;        after the rise, TPDL long. A shorter low pulse is a slot
; timing: a 0 is driven 2-5 clk + pad after the fall (first slot of a byte: <= 30 clk) and released at TSMP, right after the sample
; replies wait for a free host FIFO; while waiting, slots pass unanswered (the master reads ones)

.equ CLK_HZ, 50000000
.equ MHZ,   CLK_HZ / 1000000
.equ OD,    0
.equ TSMP,  MHZ * 30 / (1 + OD * 9)     ; sample / release: 30 us (overdrive 3 us)
.equ TRST,  MHZ * 270 / (1 + OD * 9)    ; still low this long after TSMP: a reset
.equ TPDH,  MHZ * 30 / (1 + OD * 9)     ; presence delay
.equ TPDL,  MHZ * 120 / (1 + OD * 9)    ; presence length
.equ DQPAD, 7
.equ QUIET, 170                  ; clk: longer than a byte on the host link (160 clk at 16 clk per bit)
.assert (TSMP >= 20) & (TRST <= 65535) & (TPDL <= 65535) & (TPDH >= 8), "timing"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    80
.engine ENG
.if DQPAD == 7
.pad uio7, p0, od
.else
.if DQPAD == 4
.pad uio4, p0, od
.else
.pad uio2, p0, od
.assert DQPAD == 2, "DQPAD 2, 4 or 7"
.endif
.endif
.init
        li    R0, #8 + DQPAD
        wcfg  BIND01, R0
        li    R0, #0x0A00               ; CC0 = level p0 (guard c0)
        wcfg  CC0, R0
        li    R0, #0x1A0C               ; CC1: tick, abort (reset pulse)
        wcfg  CC1, R0
        li    R0, #rst
        wcfg  WV1, R0
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #QUIET                ; L: how long the host link must stay silent after a reset
        mov   L, R0
        li    R0, #TSMP
        li    R1, #TRST
        li    R2, #TPDH
        li    S, #TPDL & 255
        lih   S, #TPDL >> 8
        mov   P, S
        p0 <- 1
.entry byte
.code
.org ORG
byte:   @fall p0 : nop                  ; first slot of a byte: the byte is taken now, not before
        li    S, #0xFF                  ; nothing queued: listen
        jnrx  d0
        pull  S
d0:     p0 <- d                         ; a 0 holds the line low from here
        jmp   s1
slot:   @fall p0 : p0 <- d
s1:     tset  R0
        .deadline 5
        @tick : shin                    ; the wire at the sample point
        p0 <- 1
        tset  R1
        watch #2                        ; still low at the tick: reset pulse
        @c0   : watch #0                ; line high again: a slot
        jw    slot
        @htx  : push S
        jmp   byte
rst:    watch #0
        @c0   : wrst                    ; end of the reset pulse
        tset  R2
        .deadline 5
        @tick : p0 <- 0                 ; presence
        tset  P
        .deadline 5
        @tick : p0 <- 1
        @c0   : nop
drain:  tset  L                         ; reply bytes of an abandoned read are thrown away
        @tick : nop
        jnrx  clean
        @hrx  : pull S
        jmp   drain
clean:  @htx  : evt #1
        jmp   byte
