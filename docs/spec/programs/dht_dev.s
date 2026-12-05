; dht_dev.s - DHT22 sensor emulator: answers the host's start pulse with 40 bits from the RP2350 (extras_design.md)
; words: 32 | engines: 1
; pins: p0 = DATA (uio[7], open drain; DPAD selects 2 or 4)
; mem: none
; host: 5 bytes per read, sent as one write before the start pulse: humidity hi, lo, temperature hi, lo, checksum
;       (host/extras_layers.py dht_frame; a wrong checksum or a short frame is up to the host). The first byte is
;       taken at once, so the write never waits for the start pulse. A missing byte: DATA is released there (the reader
;       times out), the rest is discarded until 1 ms without a byte, then evt 1: send the next whole frame after it;
;       no first byte: the start pulse is ignored
; timing: a start is a low >= TMIN (0.8 ms); TGO (30 us) after the release: low 80 us, high 80 us, per bit low 50 us
;         then high 27 us (0) or 70 us (1), a last low 50 us, release
; bound: every bit guard <= 14 clk after its timer start

.equ CLK_HZ, 50000000
.equ KHZ,    CLK_HZ / 1000
.equ TMIN,   KHZ * 8 / 10       ; 0.8 ms
.equ TGO,    KHZ * 30 / 1000
.equ T80,    KHZ * 80 / 1000
.equ T50,    KHZ * 50 / 1000
.equ T0,     KHZ * 27 / 1000
.equ T1,     KHZ * 70 / 1000
.equ DPAD,   7
.assert (TMIN <= 65535) & (T0 >= 16) & (T1 - T0 >= 16), "timer range"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.if DPAD == 7
.pad uio7, p0, od
.else
.if DPAD == 4
.pad uio4, p0, od
.else
.pad uio2, p0, od
.assert DPAD == 2, "DPAD 2, 4 or 7"
.endif
.endif
.init
        li    R0, #8 + DPAD
        wcfg  BIND01, R0
        li    R0, #0x07                 ; SHCFG: 8 bits, MSB first
        wcfg  SHCFG, R0
        li    R0, #T50
        mov   P, R0
        li    R2, #T1
        li    R0, #T1 - T0
        mov   C, R0                     ; tock T0 after a tset T1
        p0 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull S                  ; first byte taken now: the other four fit the 4-entry FIFO
arm:    li    R0, #TMIN & 255
        lih   R0, #TMIN >> 8
        li    R1, #5                    ; bytes per frame
wt:     @fall p0 : tset R0
        @rise p0 : mov R0, T            ; 0 = the one-shot ran out: long enough
        cmp   R0, #0
        jnz   arm
        li    R0, #TGO & 255
        lih   R0, #TGO >> 8
        tset  R0
        li    R0, #T80 & 255
        lih   R0, #T80 >> 8
        @tick : p0 <- 0                 ; response low
        tset  R0
        @tick : p0 <- 1                 ; response high
        tset  R0
        @tick : p0 <- 0                 ; first bit low
        tset  P
bit:    @tick : p0 <- 1
        tset  R2
        .deadline 5
        @tock : p0 <- out               ; a 0 falls here
        jnb   low                       ; B = the bit just sent
        @tick : p0 <- 0                 ; a 1 falls here
low:    tset  P
        jw    bit
        add   R1, #-1
        jz    done
        jnrx  short
        @hrx  : pull S
        jmp   bit
done:   @tick : p0 <- 1                 ; release after the last low
        jmp   idle
short:  p0    <- 1                      ; a byte is missing: release, the reader times out
drain:  li    R0, #KHZ & 255
        lih   R0, #KHZ >> 8
        tset  R0
        @tick : nop                     ; 1 ms
        jnrx  clean
        @hrx  : pull S                  ; the rest of the short frame, late
        jmp   drain
clean:  @htx  : evt #1
        jmp   idle
