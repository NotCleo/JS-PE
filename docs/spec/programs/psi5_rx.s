; psi5_rx.s - PSI5 ECU side: Manchester bit recovery, fixed frame length, code and length errors (f12_design.md)
; modes: BAUD 125000 (default) or 189000; NBITS = data + check bits (9..31), as psi5_tx.s
; words: 37 (NBITS a multiple of 8: 31) | max: 1.85 Mbit/s (BIT >= 27, ISS) | engines: 1
; pins: p0 = demodulated current (ui_in[6], high = sink current; the current comparator is external)
; mem: none
; host: per frame ceil(NBITS / 8) bytes (wire order, LSB first, the last one right aligned), then evt 1 = frame
;       complete; evt 2 = start bit, missing mid-bit edge, short or long frame (bytes of that frame already sent are to
;       be dropped). Parity / CRC-3 on the host (host/f12_layers.py psi5_parse)
; RX: as swo_man.s: windowed clock recovery on mid-bit edges, tock 3/4 bit later samples the first half of the next
;     bit (= its value), no edge for 1.25 bit = error. The first rise after >= 1.5 bit low is start bit 1
; spacing: mid-bit edges +-BIT/4 (tested +-45 clk at BIT 400); frames >= 0.4 bit apart (ISS; PSI5 asks > 1 bit)

.equ CLK_HZ,  50000000
.equ BAUD,    125000
.equ BIT,     (CLK_HZ + BAUD / 2) / BAUD
.equ QUIET,   BIT + BIT / 2
.equ NBITS,   11
.equ NB,      NBITS / 8
.equ REM,     NBITS % 8
.assert (NBITS >= 9) & (NBITS <= 31) & (BIT >= 27) & (QUIET <= 65535), "NBITS / BAUD"

.equ ENG,     1                 ; engine and load address: override with -D
.equ ORG,     64
.engine ENG
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot length 1.25 bit: timeout
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the mid-bit edge
        li    R0, #6                    ; BIND01: p0 = ui_in[6]
        wcfg  BIND01, R0
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (no mid-bit edge)
        wcfg  CC0, R0
        li    R0, #bad
        wcfg  WV0, R0
        li    R0, #0x0EC4               ; CC1: rise p0 or tick
        wcfg  CC1, R0
        li    R1, #QUIET
.entry quiet
.code
.org ORG
bad:    watch #0
        li    R0, #0x17                 ; the word length of an aborted last byte
        wcfg  SHCFG, R0
        @htx  : evt #2
quiet:  li    R0, #0
        wcfg  TCFG, R0
again:  tset  R1
        @c1   : nop
        jhi   p0, again
hunt:   li    R0, #0x4400               ; TCFG: windowed sync on the rise
        wcfg  TCFG, R0
        li    R0, #0x4C00               ; then on both edges
        @rise p0 : wrst                 ; start bit 1, mid-bit
        wcfg  TCFG, R0
        watch #1
        @tock : smp                     ; first half of start bit 2
        jb    bad
.if NB
        li    R2, #NB
byte:   loop { @tock : shin }
        @htx  : push S
        add   R2, #-1
        jnz   byte
.endif
.if REM
        li    R0, #0x10 | (REM - 1)
        wcfg  SHCFG, R0
        loop { @tock : shin }
        @htx  : push S
        li    R0, #0x17
        wcfg  SHCFG, R0
.endif
        @tock : smp                     ; after the last mid-bit edge: the line is idle
        watch #0
        jb    bad
        @c1   : nop                     ; tick, or a further rise
        jhi   p0, bad
        @htx  : evt #1
        jmp   hunt
