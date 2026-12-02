; uart_brk.s - UART receiver with a length-qualified break: DMX512 receiver, LIN bus listener
;              (uart_options_design.md)
; words: 21 (8N1), 25 (parity) | clk/bit: BIT | max: 1.72 Mbaud (BIT >= 29; parity: BIT >= 39; ISS) | engines: 1
; pins: p0 = RXD (ui_in[7]; RXPIN selects another ui_in pad) | mem: none
; options: BRKB (break threshold, bit times), DBITS 5..8, PARITY 0/1/2, INV, BAUD (prescale as uart_rx)
; host: no host bytes. Per character: byte [evt 1 framing] [evt 2 parity]. A break (stop bit low, word 0, line
;       still low once per bit up to BRKB - 0.5 bit after the start edge) gives evt 3 and no byte; the next start
;       is looked for after the line has risen. A shorter all-low character is 0x00 + evt 1
; late host: a break that finds the TX FIFO full sets OVR; the next character is kept if the FIFO gets room
;          before its start edge, and may be lost or wrong if later
; presets: DMX512 BAUD=250000 (BRKB 22: seen from 86 us, the receiver must accept 88 us; slots 8N2, the second stop
;          bit is not checked; start code and slots in the stream, host/uart_layers.py dmx_parse);
;          LIN listener BAUD=19200 BRKB=11 (seen from 10.5 bit; a controller sends 13 or more)

.equ CLK_HZ, 50000000
.equ BAUD,   250000
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ INV,    0
.equ DBITS,  8
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd
.equ BRKB,   22
.equ RXPIN,  7
.equ EXT,    BRKB - 2 - DBITS - (PARITY != 0)   ; extra low samples after the stop sample
.assert (EXT >= 1) & (EXT <= 255), "BRKB: DBITS + 3 (+1 with parity) .. DBITS + 257"
.assert (DBITS >= 5) & (DBITS <= 8) & (PARITY <= 2), "format"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each bit
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #(DBITS - 1) | 0x10   ; SHCFG: LSB first
        wcfg  SHCFG, R0
        li    R0, #(PARITY == 2) << 2
        wcfg  TAPCFG, R0
        li    R0, #RXPIN | (INV << 5)
        wcfg  BIND01, R0
.entry rx
.code
.org ORG
rx:     @fall p0 : tsync
        @tock : jhi p0, rx              ; glitch
        loop  { @tock : shin }
.if PARITY
        @tock : smp
.endif
stop:   @tock : jlo p0, low
        .assume armed BIT * DIV - 6 - 4 * (PARITY != 0)   ; one bit after the last sample
        .deadline 14                    ; byte pushed before the next start-edge guard
        push  S
.if PARITY
        jpar  perr
.endif
        jmp   rx
low:    tst   S, S
        jnz   ferr
        li    R1, #EXT
ext:    @tock : jhi p0, ferr            ; high before the threshold: not a break
        add   R1, #-1
        jnz   ext
        jtx   brk
        push  S                         ; TX FIFO full: a 0x00 is dropped so that OVR reports the late host
brk:    @htx  : evt #3                  ; break
        jhi   p0, rx                    ; ended already: after a blocked evt the rise is gone
        @rise p0 : nop                  ; its end
        jmp   rx
ferr:   push  S
        evt   #1
        jmp   rx
.if PARITY
perr:   evt   #2
        jmp   rx
.endif
