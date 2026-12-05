; dht.s - DHT22 / AM2302 reader: start pulse, sensor response, 40 bits, timeouts (extras_design.md)
; words: 45 | engines: 1 | one read per command (sensor: at most one per 2 s)
; pins: p0 = DATA (uio[4], open drain, pull-up; DPAD selects 2 or 7)
; mem: none
; host: any byte = read. Reply: 5 bytes in wire order (humidity hi, lo, temperature hi, lo, checksum = low byte of
;       the sum of the four; checked by host/extras_layers.py dht_parse) then evt 1; or one event alone:
;       evt 2 no response, evt 3 frame broken off (a rising edge missing for TO), evt 4 line low before the start
; timing: start low TSTART (1.1 ms); a bit is read TSMP (48 us) after its rising edge: still high = 1 (0: 26-28 us,
;         1: 70 us); TO (200 us) without a rising edge ends the read. Bits are collected in registers and sent after
;         the frame, so a late host loses nothing (the replies wait)
; bound: sample guard armed <= 5 clk after the rise; the only loops are the bit loops, ended by the watcher timeout

.equ CLK_HZ, 50000000
.equ KHZ,    CLK_HZ / 1000
.equ TSTART, KHZ * 11 / 10      ; 1.1 ms
.equ TSMP,   KHZ * 48 / 1000    ; 48 us
.equ TO,     KHZ * 200 / 1000   ; 200 us
.equ DPAD,   4
.assert (TSTART <= 65535) & (TO <= 65535) & (TSMP >= 12) & (TO > TSMP + 12), "timer range"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if DPAD == 4
.pad uio4, p0, od
.else
.if DPAD == 7
.pad uio7, p0, od
.else
.pad uio2, p0, od
.assert DPAD == 2, "DPAD 2, 4 or 7"
.endif
.endif
.init
        li    R0, #8 + DPAD             ; BIND01: p0 = DATA
        wcfg  BIND01, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
        li    R0, #0x0F                 ; SHCFG values: 16 bits (P), MSB first, input p0
        mov   P, R0
        li    R0, #0x07                 ; 8 bits (L)
        mov   L, R0
        li    R1, #TO
        li    R0, #TO - TSMP
        mov   C, R0                     ; tock TSMP after a tset TO
        p0 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        jlo   p0, stuck
        li    S, #TSTART & 255
        lih   S, #TSTART >> 8
        p0 <- 0
        tset  S
        li    R0, #none
        wcfg  WV0, R0
        wcfg  SHCFG, P
        @tick : p0 <- 1                 ; release
        tset  R1
        watch #1
        @fall p0 : nop                  ; response low
        @rise p0 : tset R1              ; response high
        li    R0, #cut
        wcfg  WV0, R0
b1:     @rise p0 : tset R1
        .deadline 5
        @tock : shin
        jw    b1
        mov   R0, S                     ; humidity
b2:     @rise p0 : tset R1
        .deadline 5
        @tock : shin
        jw    b2
        mov   R2, S                     ; temperature
        wcfg  SHCFG, L
b3:     @rise p0 : tset R1
        .deadline 5
        @tock : shin
        jw    b3
        @rise p0 : nop                  ; the sensor releases the line
        watch #0
        @htx  : pushh R0
        @htx  : push R0
        @htx  : pushh R2
        @htx  : push R2
        @htx  : push S
        @htx  : evt #1
        jmp   idle
none:   watch #0
        @htx  : evt #2
        jmp   idle
cut:    watch #0
        @htx  : evt #3
        jmp   idle
stuck:  @htx  : evt #4
        jmp   idle
