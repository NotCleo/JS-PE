; swo_man.s - SWO trace receiver, Manchester form (ARM TPIU): one start bit, then bytes LSB first, no preamble/SFD.
;              Variant of the manchester.s receiver (same windowed clock recovery); NRZ SWO = uart_rx.s (D234, D240)
; words: 6 | clk/bit: BIT = 50 (1 Mbit/s) | max: 4.17 Mbit/s (BIT >= 12, deadline check; ISS-tested 12-200) | engines: 1
; pins: p0 = SWO (ui_in[7]; RXPIN selects another ui_in pad; same pad as the NRZ receiver)
; mem: code only, ORG .. ORG + 5 (below MEM_DATA, cleo_mem.inc); no data words
; code: idle low; 1 = high then low, 0 = low then high (the mid-bit edge of a 1 falls); start bit = 1.
;       POL = 1: the other convention (1 = low then high, idle low) through the BIND invert of p0.
; host: the data bytes, LSB first; no events. A frame ends when no mid-bit edge comes for 1.25 bits (timeout,
;       watcher 0 -> hunt); the bit sampled after the last mid-bit edge is dropped with the partial word.
; hunt: timer stopped, windowed sync on the fall only: the start bit's leading rise is ignored, its mid-bit fall
;       starts the bit grid and wakes the program, which then syncs on both edges (still inside the window)
; RX: as manchester.s: tock 3/4 bit after a mid-bit edge samples the first half of the next bit (= the bit value),
;     edges are ignored until tock, the next mid-bit edge restarts the one-shot
; spacing: mid-bit edges +-BIT/4 (tested to BIT/4 - 2 with +-2 %); idle low from the end of a frame to the next
;          start bit >= 3/4 bit + 8 clk (measured: 17 clk at BIT 12, 46 at BIT 50; the timeout plus the
;          hunt's TCFG write must come before the start bit's leading rise)
; errors: a glitch or a frame cut short gives no partial byte, except a cut right after bit 6 of a byte: the
;         shifter auto-pushes at the 8th sample, so bit 7 is read from the idle line (0; POL = 1: 1) and that
;         byte arrives before the timeout (RND2, D283); a code violation inside a frame ends it at the
;         timeout; the rest of that frame may relock on a later falling mid-bit edge (at most one junk byte per
;         8 bits left), clean again from the next start bit after idle (the ITM decoder resyncs on a sync packet)
; bound: first data tock guard armed <= 9 clk after the start bit's mid-bit fall (<= 3/4 bit: BIT >= 12);
;        data loop exit (host FIFO full) -> next tock guard <= 13 clk
.equ BIT,   50
.equ POL,   0                   ; 1 = 1 is low then high
.equ RXPIN, 7
.include "cleo_mem.inc"
.assert BIT * 5 / 4 <= 65535, "BIT"

.equ ENG,   1                   ; engine and load address: override with -D
.equ ORG,   412
.assert ORG + 6 <= MEM_DATA, "code below MEM_DATA"
.engine ENG
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot length 1.25 bits: timeout
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the mid-bit edge
        li    R0, #RXPIN | (POL << 5)   ; BIND01: p0 = SWO
        wcfg  BIND01, R0
        li    R0, #0x0217               ; SHCFG: 8 bits, LSB first, input p0, auto-push
        wcfg  SHCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (end of frame)
        wcfg  CC0, R0
        li    R0, #hunt
        wcfg  WV0, R0
        li    R1, #0x4800               ; TCFG while hunting: windowed sync on the fall of p0
        wcfg  TCFG, R1
        li    R0, #0x4C00               ; TCFG in a frame: windowed sync on both edges
        watch #1
.entry hunt
.code
.org ORG
hunt:   wcfg  TCFG, R1                  ; the timer has stopped (tick): the next fall starts the grid
        @fall p0 : wrst                 ; start bit, mid-bit: the word starts with data bit 0
        .deadline (3 * BIT) / 4          ; the first tock (3/4 bit) finds its guard armed: BIT >= 12
        wcfg  TCFG, R0                  ; inside the window: both edges from the first data bit on
data:   loop { @tock : shin }           ; completed bytes go to the host without leaving the loop
        push  S                         ; host FIFO was full: byte dropped, OVR reports it
        jmp   data
