; spdif_rx.s - S/PDIF (IEC 60958) receiver: biphase mark, preamble type, slots 4..31 to the host (f12_design.md)
; words: 38 | max: 48 kHz at 50 MHz (UI >= 8, ISS; edge jitter +-1 clk) | engines: 1
; pins: p0 = S/PDIF in (ui_in[6]; coax receiver or optical module external); polarity free
; mem: none
; host: 4 bytes per subframe, LSB first = 32 bits: bits 3:0 the preamble type (0xC = B, 0x3 = M, 0x9 = W), bits
;       31:4 time slots 4..31 (audio LSB first, then V, U, C, P); parity and channel status on the host
;       (host/f12_layers.py spdif_parse, spdif_status);
;       FS x 8 bytes/s (48 kHz: 384 kB/s): the host link must read them as they come
; reply: evt 2 = lock lost (no 3-UI run where a preamble belongs): the 4 bytes before it are to be dropped; the search for a preamble starts again (no event while searching). B and M
;        have a second 3-UI run: a search that ends on it gives one wrong subframe, then evt 2 at the next preamble
;        (W never passes the check then). So a subframe counts only once the next preamble has passed (its first
;        byte follows); evt 2 drops the one before it, and the last subframe of a stream is never confirmed
; RX: the timer restarts at every edge with period UI, so each UI has one tock in its middle (3 UI without an edge
;     inside a preamble included). Search: a change, two tocks without one, a change = a preamble's 3-UI run (three
;     without one also: a tock of the free-running timer can come just after the first edge after silence). Then the change at
;     UI 3, the type from UIs 4..7, and per slot one sample in its second half: `diff` + `inv` against the second
;     half of the slot before (2 edges between them for a 1, 1 for a 0)
; bound: each tock is answered < 2 UI after it comes (a late guard takes it latched); UI >= 8 clk. Below UI 8.9 (48 kHz
;        at 50 MHz) the search loop answers a tock up to 4 clk late: the first lock after a quiet line can land on
;        the second 3-UI run (2 of 96 starts, ISS); then evt 2 and a lock one frame later, no wrong subframe kept

.equ CLK_HZ, 50000000
.equ FS,     48000
.equ UIHZ,   FS * 128
.equ UI,     CLK_HZ / UIHZ
.equ FRAC,   ((CLK_HZ % UIHZ) * 256 + UIHZ / 2) / UIHZ
.assert (UI >= 8) & (UI <= 65536) & (FRAC <= 255), "UI >= 8 clk: lower FS or raise CLK_HZ"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.init
        li    R0, #UI - 1
        mov   P, R0                     ; period 1 UI
        li    R0, #UI - UI / 2
        mov   C, R0                     ; tock half a UI after the edge
        li    R0, #0x0C00 | FRAC        ; TCFG: restart (tsync) at every edge of p0
        wcfg  TCFG, R0
        li    R0, #6                    ; BIND01: p0 = ui_in[6]
        wcfg  BIND01, R0
        li    R0, #0x0197               ; SHCFG: 8 bits, LSB first, input p0, inv, diff
        wcfg  SHCFG, R0
.entry start
.code
.org ORG
lost:   @htx  : evt #2
hunt:   @tock : smp                     ; wait for a change (B = 0)
        jb    hunt
run:    @tock : smp                     ; B = 1: the same level as one UI before
        jnb   run
        @tock : smp
        jnb   run
        @tock : smp                     ; UI 3: the change after the run
        jnb   type
        @tock : smp                     ; or a sample later: a tock just after the first edge after silence
        jnb   type
        jmp   hunt
sub:    @tock : smp                     ; UI 0 of the next preamble
        @tock : smp                     ; UI 1, UI 2: the 3-UI run
        jnb   lost
        @tock : smp
        jnb   lost
        @tock : smp                     ; UI 3
        jb    lost
type:   @tock : shin                    ; UI 4..7: the preamble type
        @tock : shin
        @tock : shin
        @tock : shin
        loop { @tock : nop              ; slots 4..7: first half
               @tock : shin }           ; second half
        @htx  : push S
        loop { @tock : nop              ; slots 8..15
               @tock : shin }
        @htx  : push S
        loop { @tock : nop              ; slots 16..23
               @tock : shin }
        @htx  : push S
        loop { @tock : nop              ; slots 24..31
               @tock : shin }
        @htx  : push S
        jmp   sub
start:  smp                             ; LV <- the line now (no tock while it is quiet)
        jmp   hunt
