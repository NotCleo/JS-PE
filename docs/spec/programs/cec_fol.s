; cec_fol.s - HDMI-CEC follower: start bit detect, blocks pushed to the host, ACK for its own logical address
;             (extras_design.md)
; words: 50 | 417 bit/s, timer prescale 16 | engines: 1
; pins: p0 = CEC (uio[CPAD], open drain; same wire as the initiator on a one-chip pair)
; mem: none
; host: evt 1 = start bit; then per block 2 bytes low first: data = word >> 1, EOM = word & 1
;       (host/extras_layers.py cec_receive); evt 2 = message broken off (a bit missing for 3 ms). Blocks of a message
;       to ADDR are acknowledged; broadcast and foreign messages are received without ACK (a broadcast is therefore
;       never rejected)
; late host: a start bit with the host FIFO full: that whole message is ignored (no event, no ACK). A block byte that
;       finds it full sets OVR, gets no ACK, and the rest of the message is ignored (no evt 2)
; rx: start bit = low >= 3.5 ms; bits sampled 1.05 ms after their falling edge; ACK driven low until 1.5 ms
; bound: no deadline needed: all spacings >= 0.45 ms

.equ CLK_HZ, 50000000
.equ PRE,    1                  ; timer prescale 0 or 1 (tests at a low CLK_HZ use 0)
.equ MS,     (CLK_HZ / 1000) >> (4 * PRE)               ; timer steps per ms
.equ V35,    MS * 35 / 10 - 1
.equ V30,    MS * 3 - 1                                 ; next bit must start within 3 ms
.equ SMPC,   V30 + 1 - MS * 105 / 100                   ; C: tock 1.05 ms after the fall
.equ V15,    MS * 15 / 10 - 1
.equ ADDR,   4                  ; own logical address 0..14
.equ CPAD,   7
.assert (ADDR >= 0) & (ADDR <= 14) & (V35 <= 65535), "ADDR 0..14"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    96
.engine ENG
.if CPAD == 7
.pad uio7, p0, od
.else
.pad uio4, p0, od
.assert CPAD == 4, "CPAD 4 or 7"
.endif
.init
        p0 <- 1
        li    R0, #8 + CPAD             ; BIND01: p0 = CEC
        wcfg  BIND01, R0
        li    R0, #0x0008               ; SHCFG: 9 bits, MSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #SMPC
        mov   C, R0
        li    R0, #0x1A0C               ; CC1: tick, abort (message broken off)
        wcfg  CC1, R0
        li    R0, #broken
        wcfg  WV1, R0
        li    R1, #V30
.entry idle
.code
.org ORG
idle:   watch #0
        li    R0, #V35
        @fall p0 : tset R0
        @rise p0 : mov S, T             ; time left of the 3.5 ms
        cmp   S, #1
        jc    idle                      ; shorter low: not a start bit
        jntx  idle                      ; host FIFO full: the whole message passes by, unanswered
        evt   #1
        wrst
        li    R2, #2                    ; header block next
        tset  R1
        watch #2
bit:    @fall p0 : tset R1
        @tock : shin
        jw    bit
        ovclr
        push  S
        pushh S
        jovr  idle                      ; a byte is lost: no ACK, the rest of the message passes by
        cmp   R2, #2
        jnz   known
        li    R2, #1                    ; not ours
        li    R0, #0x1E                 ; destination nibble
        and   R0, S
        cmp   R0, #ADDR * 2
        jnz   known
        li    R2, #0                    ; ours
known:  cmp   R2, #0
        jnz   noack
        li    R0, #V15
        @fall p0 : p0 <- 0              ; acknowledge
        watch #0
        tset  R0
        @tick : p0 <- 1
        jmp   eom
noack:  @fall p0 : tset R1              ; ACK bit of someone else
        watch #0
        @tock : nop
eom:    li    R0, #1
        and   R0, S
        jnz   idle                      ; EOM: message complete
        tset  R1
        watch #2
        jmp   bit
broken: watch #0
        p0 <- 1
        @htx  : evt #2
        jmp   idle
