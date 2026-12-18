; dman_rx.s - differential Manchester receiver: clock recovery on middle edges, bytes, frame end by silence
;             (f12_design.md)
; code: as dman_tx.s (ONE = 0: IEEE 802.5, a 0 has an edge at its start); polarity free
; words: 28 | max: 1.85 Mbit/s (BIT >= 27, ISS) | engines: 1
; pins: p0 = line in (ui_in[6]; receiver or transformer external)
; mem: none
; host: every whole byte of a frame (LSB first in time), then evt 1 = frame end after a whole byte; evt 2 = a
;       middle edge missing inside a byte (the bytes of that frame already sent are to be dropped). A middle edge
;       missing at the first bit of a byte looks like a frame end: length or check bytes are the host's
;       (a missing start edge turns a 0 into a 1, as in any differential code)
; RX: a frame starts with the first edge after the end of the last frame or, after an error or at start-up, after
;     >= 1.5 bit of silence: the middle of a start bit (a 1). As psi5_rx.s:
;     edge-started window, tock 3/4 bit after a middle edge samples the first half of the next bit; no middle edge
;     for 1.25 bit = end. That last sample is silence: a clean end leaves exactly it in the shifter
; bound: the first sample is armed <= 17 clk after the start bit's middle edge (3/4 bit: BIT >= 23)
; start: a frame whose first edge comes < 10 clk after the 1.5 bit of quiet ends is taken from a later edge (error)
; spacing: middle edges +-BIT/4; frames >= 1.25 bit + 30 clk apart (dman_tx.s leaves 3 bit)

.equ CLK_HZ,  50000000
.equ BAUD,    1000000
.equ BIT,     (CLK_HZ + BAUD / 2) / BAUD
.equ QUIET,   BIT + BIT / 2
.equ ONE,     0
.assert (BIT >= 27) & (QUIET <= 65535) & ((ONE == 0) | (ONE == 1)), "BIT >= 27 clk: lower BAUD or raise CLK_HZ"

.equ ENG,     1                 ; engine and load address: override with -D
.equ ORG,     64
.engine ENG
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot length 1.25 bit: no middle edge
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the middle edge
        li    R0, #6                    ; BIND01: p0 = ui_in[6]
        wcfg  BIND01, R0
        li    R0, #0x0117 | ONE << 7    ; SHCFG: 8 bits, LSB first, input p0, diff (inv for ONE = 1)
        wcfg  SHCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (no middle edge)
        wcfg  CC0, R0
        li    R0, #end
        wcfg  WV0, R0
        li    R0, #0x1E84               ; CC1: rise or fall p0, abort (an edge while waiting for quiet)
        wcfg  CC1, R0
        li    R0, #quiet
        wcfg  WV1, R0
        li    R1, #QUIET
.entry hush
.code
.org ORG
end:    watch #0
        tst   R2, R2
        jz    bad
        @htx  : evt #1
        smp                             ; 1.25 bit without a middle edge: the next edge starts a frame
        jmp   start
bad:    @htx  : evt #2
hush:   li    R0, #0
        wcfg  TCFG, R0
quiet:  watch #2
        tset  R1
        @tick : smp                     ; 1.5 bit without an edge: the level before the start bit
        watch #0
        li    R0, #0x4C00               ; TCFG: windowed sync on both edges
        wcfg  TCFG, R0
start:  jhi   p0, high
        @rise p0 : wrst                 ; middle of the start bit
        .deadline 17
        jmp   go
high:   @fall p0 : wrst
        .deadline 17
go:     watch #1
byte:   li    R2, #1                    ; at a byte boundary
        @tock : shin                    ; bit 0, or the silence after the frame
        @tock : shin
        li    R2, #0
        loop { @tock : shin }
        @htx  : push S
        jmp   byte
