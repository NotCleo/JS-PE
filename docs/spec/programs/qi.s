; qi.s - Qi power receiver backchannel (WPC Qi 1.x, power receiver -> transmitter packets): sender and receiver.
;        Flexibility trial, pool row 4 (qi_design.md). Not designed in.
; words: TX 26, RX 59 | engines: 2
; pins: TX p0 = modulation (uo_out[6], load switch; low = off); RX p0 = demodulated line (ui_in[5], either polarity)
; code: differential biphase at 2 kbit/s: every bit starts with an edge, a 1 has a second edge at mid-bit
; byte: start 0, 8 bits LSB first, odd parity, stop 1; packet: PRE ones, header, message, checksum (XOR of the rest)
; rate: BIT clk per bit (25000 = 2 kbit/s at 50 MHz); a scaled build changes BIT only
; TX host: n, then n bytes (header, message, checksum: host/trial_layers.py qi_packet). Packets that wait are sent
;       >= GAP bits apart. After the last stop bit one closing edge, then the line goes low 2 bits later
; RX host: header, message and checksum bytes, then event 0 = packet end, checksum right; event 3 = checksum wrong;
;       events 1 (parity), 2 (framing: stop, start or end inside a byte): rest dropped. Needs >= 4 preamble bits.
;       A signal that stops without a last edge in a parity or stop bit counts as ended before that byte
; RX lock: windowed sync as in manchester.s: tock 3/4 bit after an accepted edge compares the level with the one a bit
;       earlier (a boundary edge and a possible mid-bit edge in between: equal = 1). Locked half a bit off, the preamble
;       reads as ones too, and the start bit (no mid-bit edge) is a timeout: the next edge is the start of data bit 0
; bound: all work fits in BIT / 4 (<= 60 clk); tested from BIT = 400

.equ BIT,    25000
.equ PRE,    14                 ; preamble bits, 11..25
.equ GAP,    14                 ; bits between packets (7 ms)
.assert (PRE >= 11) & (PRE <= 25), "PRE"

; ---------------- sender ----------------
.equ ENG_TX, 0                  ; engines and load addresses: override with -D
.equ ORG_TX, 224
.engine ENG_TX
.pad uo6, p0
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock at mid-bit
        li    R0, #0x117                ; SHCFG: 8 bits, LSB first, differential output: a 1 toggles the pin
        wcfg  SHCFG, R0
        li    R0, #0x04                 ; TAPCFG: odd parity
        wcfg  TAPCFG, R0
        p0 <- 0
.entry idle
.code
.org ORG_TX
idle:   @hrx  : pull R1                 ; n
        tsync
        li    R2, #PRE
pre:    @tick : p0 <- t
        add   R2, #-1
        @tock : p0 <- t
        jnz   pre
byte:   @hrx  : pull S
        @tick : p0 <- t                 ; start bit 0
        loop { @tick : p0 <- t
               @tock : p0 <- out }
        @tick : p0 <- t                 ; parity bit
        jnpar stop
        @tock : p0 <- t
stop:   @tick : p0 <- t                 ; stop bit 1
        add   R1, #-1
        @tock : p0 <- t
        jnz   byte
        @tick : p0 <- t                 ; end of the last bit
        @tick : nop
        @tick : p0 <- 0                 ; modulation off
        li    R2, #GAP - 2
gap:    @tick : nop
        add   R2, #-1
        jnz   gap
        jmp   idle

; ---------------- receiver ----------------
.equ ENG_RX, 1
.equ ORG_RX, 264
.engine ENG_RX
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot: 5/4 bit
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the accepted edge
        li    R0, #0x4C00               ; TCFG: windowed sync on both edges of p0
        wcfg  TCFG, R0
        li    R0, #5                    ; BIND01: p0 = ui_in[5]
        wcfg  BIND01, R0
        li    R0, #0x197                ; SHCFG: 8 bits, LSB first, differential, inverted: equal levels = 1
        wcfg  SHCFG, R0
        li    R0, #0x04                 ; TAPCFG: odd parity
        wcfg  TAPCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
.entry hunt
.code
.org ORG_RX
hunt:   li    R2, #tmo
        wcfg  WV0, R2
        watch #1
        li    S, #0
find:   @tock : shin                    ; preamble bits; the newest is bit 7
        li    R2, #0xF8
        and   R2, S
        cmp   R2, #0x78                 ; four 1s, then the start bit
        jnz   find
data:   li    R2, #end                  ; from here a timeout is the end of the packet
        wcfg  WV0, R2
        li    R0, #0                    ; checksum
        li    R1, #0                    ; bytes
        wrst
rbyte:  loop { @tock : shin }
        @tock : smp                     ; parity bit
        jpar  perr
        @tock : smp                     ; stop bit
        jnb   serr
        xor   R0, S
        add   R1, #1
        push  S                         ; one byte per 11 bit times: the FIFO has room, OVR otherwise
        @tock : smp                     ; start bit of the next byte, or the closing edge of the packet
        jnb   rbyte
serr:   @htx  : evt #2
        jmp   drop
perr:   @htx  : evt #1
drop:   li    R2, #hunt                 ; wait for the end of the signal
        wcfg  WV0, R2
        @never : nop
tmo:    li    R2, #0xF0                 ; timeout behind four 1s: that was the start bit, half a bit off
        and   R2, S
        cmp   R2, #0xF0
        jnz   hunt
        li    R2, #BIT / 24             ; its end is an edge within half a bit, else the signal is over
        jhi   p0, high
low:    jhi   p0, data
        add   R2, #-1
        jnz   low
        jmp   hunt
high:   jlo   p0, data
        add   R2, #-1
        jnz   high
        jmp   hunt
end:    jw    part
        cmp   R1, #0
        jz    hunt                      ; no byte at all: noise
        cmp   R0, #0
        jnz   cerr
        @htx  : evt #0
        jmp   hunt
cerr:   @htx  : evt #3
        jmp   hunt
part:   @htx  : evt #2                  ; inside a byte; the signal is already over: no drop
        jmp   hunt
