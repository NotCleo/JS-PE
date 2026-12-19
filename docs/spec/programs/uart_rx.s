; uart_rx.s - UART receiver (8N1 default; 5-9 data bits, parity check incl. mark/space, framing error, break)
; words: 8 (8N1), 12 with parity | clk/bit: BIT, sampled BIT/2 after the start edge | max: 3.3 Mbaud (8N1; 2.6 with parity or 9 data bits, 2.1 with both; D100) | engines: 1
; pins: p0 = RXD (ui_in[7]; RXPIN selects another ui_in pad)
; options: INV (inverted line), MSB (MSB first), low baud: BAUD < 763 selects timer prescale 16 (256 below 48);
;          with prescale the sample point and start-edge timing are quantized to one timer step
; mark / space parity: PARITY = 3 (parity bit must be 1), 4 (must be 0): event 2 as above; limits as parity
; RTS = 1 (RTS/CTS): p1 = RTS (uo_out[1], low = send); 5-8 data bits, no parity; words 29; BIT >= 23 (<= 2.1 Mbaud).
;          RTS goes off at the last data sample if that byte fills the 4-byte reply FIFO, and on again when it has
;          room. A partner that looks at CTS before the end of that bit stops after the character; one more character
;          (a partner that is one character late) is still received; any further one is lost
; host: one byte per character (two for 9 data bits). Event 1 = framing error, event 2 = parity error;
;       both refer to the character just before them in the stream. A break arrives as 0x00 + event 1
;       (odd parity: 0x00, event 2, event 1).
; spacing: start edge >= BIT/2 - 0.2 BIT after the stop sample (2 % fast sender)
; bound: start-edge guard armed 1 clk after the stop sample for BIT >= 15 (19 with parity or 9 data bits, 23 with both):
;        the stop guard then waits >= 9 clk, so the folded jmp's target is prefetched (D100)
; input latency cancels: the edge and the samples pass the same synchronizer

.equ CLK_HZ, 50000000
.equ BAUD,   1000000
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)  ; timer prescale 1, 16, 256 (low baud)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)          ; bit time in timer steps (clk when PRE = 0), integer part
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)   ; fraction in 1/256 step (0 at 1 Mbaud)
.equ INV,    0                  ; 1 = inverted line (idle low)
.equ MSB,    0                  ; 1 = MSB first
.equ DBITS,  8                  ; 5..9
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd, 3 mark, 4 space
.equ RTS,    0                  ; 1 = drive RTS
.equ RXPIN,  7                  ; ui_in pad of RXD (1 for the RP2350's UART0 TX on GPIO18, PINS.md 3.1)

.assert PARITY <= 4, "PARITY 0..4"
.assert (RTS == 0) | ((PARITY == 0) & (DBITS <= 8)), "RTS: no parity, at most 8 data bits"
.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if RTS
.pad uo1, p1
.endif
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each bit
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)    ; TCFG: mean bit time = BIT + FRAC/256 steps, prescale
        wcfg  TCFG, R0
.endif
        li    R0, #(DBITS - 1) | ((MSB == 0) << 4) ; SHCFG: word length, bit order, input p0
        wcfg  SHCFG, R0
        li    R0, #(PARITY == 2) << 2   ; parity start value
        wcfg  TAPCFG, R0
        li    R0, #RXPIN | (INV << 5)   ; p0 = ui_in[RXPIN], inverted line: BIND invert
        wcfg  BIND01, R0
.if RTS
        p1 <- 0                         ; RTS on
        li    R0, #0x1A08               ; CC0 = fall p0, abort: a start edge while waiting for room
        wcfg  CC0, R0
        li    R0, #late
        wcfg  WV0, R0
.endif
.entry rx
.code
.org ORG
rx:     @fall p0 : tsync                ; start edge restarts the bit timer
        @tock : jhi p0, rx              ; middle of the start bit: high = glitch
        loop { @tock : shin }           ; data bits, LSB first
.if (PARITY == 1) | (PARITY == 2)
        @tock : smp                     ; parity bit: into PAR, not into the word
.endif
        push  S                         ; never blocks: a full FIFO sets OVR
.if DBITS > 8
        pushh S
.endif
.if (PARITY == 1) | (PARITY == 2)
        jpar  perr                      ; PAR over data + parity bit must be 0
.endif
.if PARITY == 3
        @tock : jlo p0, perr            ; mark parity: the bit must be 1
.endif
.if PARITY == 4
        @tock : jhi p0, perr            ; space parity: the bit must be 0
.endif
.if RTS
        jntx  full                      ; that byte filled the FIFO
.endif
stop:   @tock : jlo p0, ferr            ; stop bit must be high
        .assume armed BIT * DIV - 6 - 4 * (PARITY != 0) - 4 * (DBITS > 8) - 4 * RTS   ; one bit after the last data sample
        .deadline 1                     ; start-edge guard armed 1 clk after the stop sample (jmp target prefetched)
        jmp   rx                        ; folded during the stop wait
.if RTS
ferr:   evt   #1                        ; there was room for it
        jtx   rx
        p1 <- 1
        jmp   hold
full:   p1 <- 1                         ; RTS off before the partner looks at it
        @tock : jlo p0, ferrf
hold:   watch #1                        ; a start edge while there is no room
        @htx  : watch #0
        p1 <- 0                         ; RTS on
        jmp   rx
ferrf:  @htx  : evt #1
        jmp   hold
late:   tsync                           ; the partner was one character late: take it
        watch #0
        @tock : jhi p0, hold
        loop { @tock : shin }
        @tock : jlo p0, lferr
        @htx  : push S
        jmp   hold
lferr:  @htx  : push S
        @htx  : evt #1
        jmp   hold
.else
ferr:   evt   #1
        jmp   rx
.endif
.if PARITY
perr:   evt   #2
        jmp   stop
.endif
