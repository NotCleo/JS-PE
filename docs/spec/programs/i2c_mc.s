; i2c_mc.s - multi-controller I2C controller (i2c_options_design.md): waits for a free bus, clock synchronisation
;            (UM10204 3.1.7), arbitration (3.1.8), clock stretching. Needs i2c_busw.s on another engine
; words: 87 (THD 0: 86) | clk/bit: 132+ with the 400 kHz constants at ideal edges | max: 400 kHz (Fm) and 100 kHz,
;        UM10204 tables checked in the ISS | engines: 1 (+ 1 for i2c_busw.s)
; pins: p0 = SCL (uio[6], open-drain), p1 = SDA (uio[5], open-drain, shift input); p2 = flag GBUSY, p3 = flag GSTK
; host: two bytes per step: flags, data. bit0 START before, bit1 transfer a byte, bit2 ninth bit to drive, bit3 STOP
;       after (as i2c_ctrl.s), bit4 READ (the byte is read), bit5 NEW (first step of a transaction: START from a free
;       bus; bit0 set with it; only after a STOP, an event or the program start). Per byte two bytes back as sampled on
;       the bus: {d6..d0, ack}, {0000000, d7}.
;       Events and replies wait for a free host FIFO: none is dropped. Send a step's two bytes together: with only the
;       flags byte sent SCL stays low until the data byte arrives (a bus found stuck then: event 3).
;       Event 1 = STOP sent (the transaction is complete: a loss can still happen at the STOP after the last reply).
;       Event 4 = arbitration lost, event 3 = SCL held past the deadline or the bus stuck (GSTK). Both release the bus;
;       steps are then read and dropped up to the next NEW step (the host sends the transaction again)
; arbitration: the bus differs from the driven bit in a data bit of a write (address included) or in the ninth bit of a
;       read (a NACK overridden by another reader's ACK); SDA low or SCL low at the end of the repeated-START set-up;
;       SDA released at a STOP rising while SCL is low (or never: deadline). The loser stops at once, the winner's bytes
;       are untouched. UM10204's undefined cases (repeated START or STOP against a data bit) are caught only as listed;
;       of two controllers sending the same message at different speeds the slower may back off at a repeated START
; clock sync: SCL high is timed from the clock it reads high; a call watcher on "SCL low" pulls SCL low as soon as
;       another controller does, then the own timing goes on. Low = the longest, high = the shortest on the bus
; needs from the other devices: SDA held >= 300 ns after SCL falls (UM10204 internal hold), tHIGH >= 260 ns
; SMB = 1: no own deadline (SMBus allows 25 ms of stretching); only i2c_busw.s ends a stuck transfer
; bus free: GBUSY low, then TLOW more with GBUSY low and both lines high (tBUF). The host must answer a held bus within
;       i2c_busw.s's TTO (30 ms)

.equ TLOW,     72
.equ THIGH,    32
.equ THD,      12               ; SDA hold after SCL low, clk; 0 = none
.equ DEADLINE, 50000            ; 1 ms stretch timeout
.equ SMB,      0
.equ GBUSY,    4
.equ GSTK,     5
.assert (THD == 0) | (THD >= 6), "THD is 0 or >= 6"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    96
.engine ENG
.pad uio6, p0, od
.pad uio5, p1, od
.init
        li    R0, #14 | (13 << 8)       ; BIND01: p0 = uio_in[6], p1 = uio_in[5]
        wcfg  BIND01, R0
        li    R0, #(16 + GBUSY) | ((16 + GSTK) << 8)
        wcfg  BIND23, R0                ; p2 = bus busy, p3 = bus stuck
        li    R0, #0x28                 ; SHCFG: 9-bit words, MSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #0x2500               ; CC0: not level p0, call (clock synchronisation)
        wcfg  CC0, R0
        li    R0, #sync
        wcfg  WV0, R0
.if SMB
        li    R0, #0x1A03               ; CC1: level p3, abort (bus stuck)
.else
        li    R0, #0x1E3C               ; CC1: tick or level p3, abort (deadline, bus stuck)
.endif
        wcfg  CC1, R0
        li    R0, #tmo
        wcfg  WV1, R0
        li    R0, #DEADLINE
        mov   C, R0
.if THD
        li    R0, #DEADLINE + THD - 1
        mov   P, R0                     ; hold phase length
.endif
        li    R1, #DEADLINE + TLOW - 1
        li    R2, #DEADLINE + THIGH - 1
        p0 <- 1, p1 <- 1
.entry idle
.code
.org ORG
; bus not owned
idle:   watch #0
        tstop
        @hrx  : pull R0                 ; flags
        @hrx  : pull S                  ; data
        cmp   R0, #32
        jnc   idle                      ; dropped: not the first step of a transaction
        add   R0, #-32
        watch #2                        ; stuck bus ends the wait
wfree:  jhi   p3, tmo
        jlo   p2, wbuf
        @fall p2 : nop                  ; STOP (or the watcher's idle decision)
wbuf:   tset  R1
        @tock : nop                     ; tBUF
        jhi   p2, wfree
        jlo   p0, wfree
        jlo   p1, wfree
        shr   R0, R0                    ; drop the START flag
sta:    p1 <- 0                         ; START: SDA falls while SCL is high
        tset  R2                        ; tHD;STA
        watch #3                        ; another controller may pull SCL low first
        @tock : p0 <- 0
        watch #2
        jmp   nost
sync:   p0 <- 0                         ; watcher 0: another controller pulled SCL low
        ret
lost:   watch #0                        ; before the release: watcher 0 would take SCL again
        p0 <- 1, p1 <- 1
        @htx  : evt #4                  ; a late host never loses an event
        wrst
        jmp   idle
tmo:    watch #0                        ; watcher 1: deadline or stuck bus
        p0 <- 1, p1 <- 1
        @htx  : evt #3
        wrst
        jmp   idle
; bus owned, SCL low
next:   tstop
        @hrx  : pull R0
        watch #0                        ; an abort between the two bytes would shift the step pairs
        @hrx  : pull S
        watch #2
        jhi   p3, tmo                   ; stuck meanwhile
        shr   R0, R0                    ; CY <- repeated START?
        jnc   nost
        p1 <- 1
        call  clk_hi                    ; SCL high; tSU;STA running
        @tock : jlo p1, lost            ; SDA held low: another controller is sending a 0
        jlo   p0, lost
        jmp   sta
nost:   shr   R0, R0                    ; CY <- byte?
        jnc   skip
        shr   R0, R0                    ; CY <- ninth bit
        rlc   S, S                      ; S = {data, ninth}
        cmp   R0, #2                    ; CY <- READ (R0 = STOP | READ << 1)
.if THD
bit:    tset  P                         ; hold: SCL has just been driven low
        @tock : p1 <- d
.else
bit:    p1 <- d
.endif
        tset  R1                        ; low phase
        watch #3                        ; SCL is low now: watcher 0 fires at the next fall
        @tock : p0 <- 1
        @rise p0 : shin                 ; SCL high (stretching, a slower controller): sample SDA
        jmis  mism
back:   tset  R2                        ; high phase
        @tock : p0 <- 0
        watch #2
        jw    bit
        tstop
        @htx  : push S                  ; {d6..d0, ack}
        @htx  : pushh S                 ; {0, d7}
        jmp   stopq
mism:   jw    mdata                     ; CY = READ
        jc    lost                      ; ninth bit of a read: NACK overridden
        jmp   back
mdata:  jnc   lost                      ; data bit of a write: another controller sends a 0
        jmp   back
skip:   shr   R0, R0                    ; drop the ninth-bit flag
stopq:  shr   R0, R0                    ; CY <- STOP?
        jnc   next
        p1 <- 0
        call  clk_hi                    ; SCL high; tSU;STO running
        @tock : p1 <- 1                 ; STOP: SDA rises while SCL is high
        @rise p1 : jlo p0, lost         ; rose with SCL low: another controller was still sending
        watch #0
        @htx  : evt #1                  ; STOP is on the bus
        jmp   idle

clk_hi: tset  R1                        ; low phase
        @tock : p0 <- 1
        @rise p0 : tset R2              ; SCL reads high: high phase
        ret
