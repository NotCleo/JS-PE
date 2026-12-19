; wiegand_tx.s - Wiegand transmitter (reader side): 50 us pulses on D0 / D1, 2 ms apart, any length (extras_design.md)
; words: 19 | 500 bit/s (INTERVAL_US, PULSE_US) | engines: 1
; pins: p0 = D0 (uo_out[6]), p1 = D1 (uo_out[7]), idle high; a 5 V panel needs open-collector buffers
; mem: none
; host: bit count (1..255), then ceil(count / 8) bytes, bits MSB first (the last byte left-aligned); evt 1 = sent,
;       3 intervals after the last pulse. 26 / 34-bit parity is the host's (host/extras_layers.py wiegand_26 / _34).
;       A late byte delays the next pulse by whole intervals
; bound: no deadline needed: a pulse is >= 20 us = 1000 clk, the host wait does not move the grid

.equ CLK_HZ,      50000000
.equ INTERVAL_US, 2000
.equ PULSE_US,    50
.equ PRE,         1             ; timer prescale 0 or 1
.equ PER,         INTERVAL_US * (CLK_HZ / 1000000) >> (4 * PRE)
.equ PW,          PULSE_US * (CLK_HZ / 1000000) >> (4 * PRE)
.assert (PER <= 65536) & (PW >= 2) & (PER > 2 * PW), "interval / pulse"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.pad uo7, p1
.init
        p0 <- 1
        p1 <- 1
        li    R0, #PER - 1
        mov   P, R0
        li    R0, #PER - 1 - PW         ; tock PW steps after a tick
        mov   C, R0
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #1                    ; TAPCFG: q = inverted data bit
        wcfg  TAPCFG, R0
        li    R0, #0x0007               ; SHCFG: 8 bits, MSB first
        wcfg  SHCFG, R0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; bit count
        cmp   R0, #1
        jnc   idle
        tsync
byte:   wrst
        @hrx  : pull S
bit:    @tick : p0 <- d                 ; a 0 pulses D0
        p1 <- q                         ; a 1 pulses D1 (1 clk later)
        @tock : p0 <- 1, p1 <- 1, shin
        add   R0, #-1
        jz    done
        jw    bit
        jmp   byte
done:   li    R1, #3
gap:    @tick : nop
        add   R1, #-1
        jnz   gap
        @htx  : evt #1
        jmp   idle
