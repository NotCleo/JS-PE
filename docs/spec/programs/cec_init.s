; cec_init.s - HDMI-CEC initiator: free time, start bit, blocks with EOM and ACK check, arbitration loss
;              (extras_design.md)
; words: 73 | 417 bit/s (2.4 ms bit), timer prescale 16 | engines: 1
; pins: p0 = CEC (uio[CPAD], open drain; external 27 k pull-up and level interface for a real 3.3 V CEC line)
; mem: none
; host: per block 2 bytes (host/extras_layers.py cec_message): bits 9..2 = data, bit 1 = EOM, bit 0 = ACK level that
;       means success (0 directed, 1 broadcast), bit 15 = first block of a message, bit 14 = retry (free time 3 bit
;       periods instead of 7). One event per block sent: 1 = good ACK, 2 = not acknowledged (broadcast: rejected),
;       3 = arbitration lost / bit error, 4 = bus never free (16 windows), 5 = the next block of the message was late.
;       After 2..5 the rest of the message is dropped (up to the next block with bit 15)
; late host: both bytes of a continuation block, and room for the previous block's event, must be there 0.3 ms after
;       its ACK bit ends (queue a whole message at once); else evt 5 and no further block (never a stretched gap)
; bound: first tock guard armed <= 5 clk after its tset

.equ CLK_HZ, 50000000
.equ PRE,    1                  ; timer prescale 0 or 1 (tests at a low CLK_HZ use 0)
.equ MS,     (CLK_HZ / 1000) >> (4 * PRE)               ; timer steps per ms
.equ V105,   MS * 105 / 100 - 1                         ; one-shot to the sample point
.equ T045,   V105 + 1 - MS * 6 / 10                     ; C: tock at 0.6 ms; also 0.45 ms
.equ V090,   MS * 9 / 10 - 1
.equ V135,   MS * 135 / 100 - 1
.equ V03,    MS * 3 / 10 - 1                            ; a next block must be there 0.3 ms after the ACK bit
.equ V37,    MS * 37 / 10 - 1
.equ V08,    MS * 8 / 10 - 1
.equ FREE7,  MS * 168 / 10
.equ FREE3,  MS * 72 / 10
.equ CPAD,   4
.assert (FREE7 <= 65535) & (T045 >= 8), "timer range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if CPAD == 4
.pad uio4, p0, od
.else
.pad uio7, p0, od
.assert CPAD == 7, "CPAD 4 or 7"
.endif
.init
        p0 <- 1                         ; released before the pad is enabled
        li    R0, #8 + CPAD             ; BIND01: p0 = CEC
        wcfg  BIND01, R0
        li    R0, #0x0009               ; SHCFG: 10 bits, MSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #0x0EC8               ; CC0: fall p0, or tick
        wcfg  CC0, R0
        li    R0, #T045
        mov   C, R0
        li    R1, #V105
        li    R2, #V090
.entry drop
.code
.org ORG
nak:    li    R0, #V135
        tset  R0
        @tick : nop                     ; let the ACK bit end
        @htx  : evt #2
        jmp   drop
lost:   p0 <- 1
        @htx  : evt #3
drop:   @hrx  : pull S                  ; blocks of a failed message are dropped
        @hrx  : pullh S
        mov   R0, S
        add   R0, R0
        jnc   drop
first:  add   R0, R0                    ; carry = retry
        jc    retry
        li    R0, #FREE7
        jmp   wset
retry:  li    R0, #FREE3
wset:   mov   P, R0
        li    R0, #16                   ; attempts
quiet:  tset  P
        @c0   : jhi p0, start           ; the window ran out with the line high: free
        add   R0, #-1
        jnz   quiet
        @htx  : evt #4
tod:    jmp   drop                      ; also the way back for the far end of the code
start:  p0 <- 0
        li    R0, #V37
        tset  R0
        @tick : p0 <- 1
        li    R0, #V08
        tset  R0
        @tick : nop
block:  li    R0, #9                    ; 8 data bits and EOM
bit:    p0 <- 0
        tset  R1
        .deadline 5
        @tock : p0 <- out               ; 0.6 ms: a 1 releases here
        @tick : nop                     ; 1.05 ms
        jmis  lost                      ; a released line read low
        tset  C
        @tick : p0 <- 1                 ; 1.5 ms: a 0 releases here
        tset  R2
        @tick : nop                     ; 2.4 ms
        add   R0, #-1
        jnz   bit
        p0 <- 0                         ; ACK bit
        tset  R1
        .deadline 5
        @tock : p0 <- 1
        p1 <- out                       ; no pad on p1: only loads the expected ACK level for jmis
        @tick : nop
        jmis  nak
        li    R0, #V135
        tset  R0
        @tick : nop                     ; end of the ACK bit
        li    R0, #V03
        tset  R0                        ; grace for a continuation block (and for the event below)
        @htx  : evt #1
next:   @hrx  : pull S
        @hrx  : pullh S
        mov   R0, S
        add   R0, R0                    ; carry = first block
        jc    first
        mov   R0, T                     ; continuation block: 0 = the grace time ran out
        cmp   R0, #1
        jc    block                     ; in time: follows at once
        @htx  : evt #5                  ; late: the follower may have left, the message is dropped
        jmp   tod
