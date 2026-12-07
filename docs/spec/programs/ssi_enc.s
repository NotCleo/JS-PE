; ssi_enc.s - SSI / BiSS-C encoder emulator: sends the host's bit string on the master's rising edges (f11_design.md)
; words: 18 | MA half periods >= 10 clk | frames up to 4 bytes preloaded, longer ones while clocking | engines: 1
; pins: p0 = MA (ui_in[5]), p1 = SLO (uo_out[7], idle high)
; mem: none
; host: per frame the wire bit string, MSB first, zero-padded to bytes (host/f11_layers.py ssi_emu / biss_emu: for
;       BiSS it holds the idle 1, the ACK zeros, the start bit, CDS, data, nE, nW, inverted CRC-6). One frame at a
;       time: send the next after evt 1
; reply: evt 1 = TM_US without a rising edge after a frame began (the timeout / monoflop): SLO high again
; behaviour: rising edge n puts bit n on SLO (3..4 clk later at the pad); after the string SLO is low
; short read: a master that stops before the end of the string leaves bytes; they are dropped before evt 1, until
;       none arrives for TM_US (so evt 1 comes TM_US later). A host slower than TM_US per byte on a long string
;       leaves its tail for the next frame

.equ CLK_HZ, 50000000
.equ TM_US,  20
.equ TM,     TM_US * (CLK_HZ / 1000000)
.assert (TM <= 65536) & (TM >= 40), "timer range"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    128
.engine ENG
.pad uo7, p1
.init
        li    R0, #5                    ; BIND01: p0 = MA, ui_in[5]
        wcfg  BIND01, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
        li    R0, #done
        wcfg  WV0, R0
        li    R0, #TM - 1
        mov   P, R0
        li    R0, #0x0400               ; TCFG: restart on every MA rise
        wcfg  TCFG, R0
        li    R0, #0x0407               ; SHCFG: 8 bits, MSB first, auto-pull
        li    R1, #0x0ECF               ; CC1: a host byte, or tick
        wcfg  CC1, R1
        li    R2, #TM - 1
        li    R1, #8
        p1 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull S
        wcfg  SHCFG, R0
        tset  R1                        ; forget edges seen while idle
        @tick : nop
        @rise p0 : p1 <- out
        watch #1
        loop  { @rise p0 : p1 <- out }
        @rise p0 : p1 <- 0
        @never : nop
done:   watch #0
        p1 <- 1
        jnrx  fin
drop:   @hrx  : pull S                  ; the rest of a string the master did not read
        tset  R2
        @c1   : nop
        jrx   drop
fin:    @htx  : evt #1
        jmp   idle
