; uart_gap.s - UART receiver that times the gaps: RX idle timeout, or Modbus RTU framing with CRC-16
;              (uart_options_design.md)
; words: 21 (idle), 46 (MODBUS = 1, 8N1), 51 (8E1) | clk/bit: BIT | max: 1.72 Mbaud (BIT >= 29; MODBUS = 1: BIT >= 32; ISS)
; engines: 1 | pins: p0 = RXD (ui_in[7]; RXPIN selects another ui_in pad)
; mem: none (MODBUS = 1 uses the shared LFSR: not with another LFSR user at the same time, uart_frm.s CRC = 1 is the
;      half-duplex pair)
; options: DBITS 5..8, PARITY 0/1/2/3 mark/4 space, STOP2 (MODBUS: sender uses 2 stop bits, the times grow by one
;          bit; the second stop bit is not checked), INV, BAUD, IDLEB (idle time in bit times), MODBUS
; host: no host bytes. Per character: byte [evt 1 framing] [evt 2 parity]. MODBUS = 0: evt 3 after IDLEB bit times
;       from the middle of a stop bit with no new start bit (once per burst).
;       MODBUS = 1: evt 6 a character started more than 1.5 character times after the one before it; at 3.5 character
;       times: evt 4 frame good (CRC residue 0, no error in it) or evt 5 frame bad. The two CRC bytes are forwarded
; gaps (from the middle of the stop bit; 11-bit characters): BAUD <= 19200: t1.5 at 17.5 bit, t3.5 at 38 bit (a gap
;       of 16.5 bit between stop and start passes, 17.5 or more is flagged, 37.5 or more ends the frame); above 19200:
;       750 us + 1 bit and 1750 us. The prescaler (16, 256) is chosen so each time fits the 16-bit timer
; framing error: the gap is timed once the line is high again (mid stop bit or the later release); a line held
;         low gives one character 0x00 + evt 1, then the gap events after the release
; timing: next start-edge guard armed <= 14 clk after the stop sample; a glitch (start bit high at its middle)
;       restarts the gap; a start edge in the clock a gap expires is taken from the line level, a few clk late

.equ CLK_HZ, 50000000
.equ BAUD,   19200
.equ MODBUS, 0
.equ IDLEB,  20                 ; MODBUS = 0: idle time in bit times
.equ CPB,    CLK_HZ / BAUD      ; clk per bit, integer
.equ SLOW,   BAUD <= 19200
.equ STOP2,  0
.equ C15,    SLOW * (CPB * 35 / 2) + (1 - SLOW) * (CLK_HZ / 1000000 * 750 + CPB) + STOP2 * CPB
.equ C35,    SLOW * (CPB * 38) + (1 - SLOW) * (CLK_HZ / 1000000 * 1750) + STOP2 * CPB
.equ G1,     MODBUS * C15 + (1 - MODBUS) * IDLEB * CPB      ; first gap timer, clk
.equ G2,     MODBUS * (C35 - C15) + (1 - MODBUS) * CPB      ; rest of t3.5, clk
.equ PRE,    ((G1 > 65536) | (G2 > 65536) | (CPB > 65536)) + ((G1 > 16 * 65536) | (G2 > 16 * 65536))
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ V1,     G1 / DIV - 1
.equ V2,     G2 / DIV - 1
.assert (V1 <= 65535) & (V2 <= 65535) & (V1 > BIT / 2) & (V2 > BIT / 2), "gap out of the timer range"
.equ INV,    0
.equ DBITS,  8
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd, 3 mark, 4 space
.equ RXPIN,  7
.assert (DBITS >= 5) & (DBITS <= 8) & (PARITY <= 4), "format"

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
        li    R0, #RXPIN | (INV << 5)
        wcfg  BIND01, R0
.if MODBUS
        li    R0, #0xA001               ; CRC-16/MODBUS: right form
        wcfg  POLY_LO, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        li    R0, #1
        wcfg  LFCFG, R0
.endif
        li    R0, #((PARITY == 2) << 2) | (MODBUS << 3)  ; TAPCFG: odd start value, data bits step the LFSR
        wcfg  TAPCFG, R0
        li    R0, #0x1A0C               ; CC0, CC1: tick, abort (a gap time has passed)
        wcfg  CC0, R0
        wcfg  CC1, R0
        li    R0, #tmo
        wcfg  WV0, R0
.if MODBUS
        li    R0, #eof
        wcfg  WV1, R0
.endif
        li    R2, #V1
.entry first
.code
.org ORG
first:  @fall p0 : tsync                ; first character of a burst
        @tock : jhi p0, first
.if MODBUS
        li    R0, #0
        add   R0, #-1
        wcfg  LFSR_LO, R0               ; preset 0xFFFF
        li    R1, #0                    ; no error in this frame yet
.endif
body:   loop  { @tock : shin }
.if (PARITY == 1) | (PARITY == 2)
        @tock : smp
.endif
        push  S
.if (PARITY == 1) | (PARITY == 2)
        jpar  perr
.endif
.if PARITY == 3
        @tock : jlo p0, perr
.endif
.if PARITY == 4
        @tock : jhi p0, perr
.endif
stop:   @tock : jlo p0, ferr
gap:    tset  R2                        ; one-shot from the stop sample
        watch #1
        @fall p0 : tsync                ; the next character, before the gap time
        watch #0
chk:    @tock : jhi p0, gap             ; glitch: the gap restarts
        jmp   body
ferr:   evt   #1
.if MODBUS
        li    R1, #1
.endif
        jhi   p0, gap                   ; the gap is timed with the line high: a long break or a stuck line
        @rise p0 : nop                  ; is not a train of characters
        jmp   gap
.if PARITY
perr:   evt   #2
.if MODBUS
        li    R1, #1
.endif
        jmp   stop
.endif
.if MODBUS
tmo:    watch #0                        ; t1.5 passed
        jlo   p0, edge                  ; a start edge in the abort clock
        li    S, #lo(V2)
        lih   S, #hi(V2)
        tset  S
        watch #2
        @fall p0 : tsync                ; a character between t1.5 and t3.5
        watch #0
viol:   evt   #6
        li    R1, #1
        jmp   chk
edge:   tsync
        jmp   chk
eof:    watch #0                        ; t3.5: the frame is over
        jlo   p0, ledge
        rcfg  R0, LFSR_LO
        tst   R0, R0                    ; residue over data and CRC = 0
        jnz   bad
        tst   R1, R1
        jnz   bad
        evt   #4
        jmp   first
bad:    evt   #5
        jmp   first
ledge:  tsync
        jmp   viol
.else
tmo:    watch #0
        jlo   p0, edge                  ; a start edge in the abort clock
        evt   #3
        jmp   first
edge:   tsync
        jmp   chk
.endif
