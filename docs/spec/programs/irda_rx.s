; irda_rx.s - IrDA SIR receiver: a pulse in a bit window is a 0, no pulse a 1 (uart_options_design.md)
; words: 19 | clk/bit: BIT | max: SIR 115200 baud as written; 1 Mbaud (BIT >= 50, ISS) | engines: 1 + signal
; flag G7 (SIGN)
; pins: p0 = RXD (ui_in[7]; RXPIN), pulses low as an SIR transceiver's output (INV = 1: pulses high, a wire from
;       irda_tx.s), p1 = signal flag SIGN | mem: none
; options: BAUD (>= 763), INV, RXPIN, SIGN
; format: 8N1 as SIR, LSB first. Any pulse width below about 3/8 bit (3/16 bit or a fixed 1.6 us)
; host: no host bytes. Per character: byte [evt 1: a pulse in the stop bit]
; method: the start pulse restarts the bit timer; the windows are centred on the later pulse positions. An abort
;         watcher on the pulse edge clears the flag and finishes the window; once per window the flag is shifted in
;         and set again. Abort, not call: a pulse that bounces restarts the handler (no link register); it may
;         set OVR (a second edge before the first was answered). A second watcher takes over for the stop window in
;         one instruction, so no part of it is blind; the byte is pushed at the end of that window
; timing: sender tolerance +-2 %; a pulse that ends within 2 clk of its start is a glitch where the start is awaited

.equ CLK_HZ, 50000000
.equ BAUD,   115200
.equ BIT,    CLK_HZ / BAUD
.equ FRAC,   (CLK_HZ % BAUD) * 256 / BAUD
.equ INV,    0
.equ RXPIN,  7
.equ SIGN,   7
.assert BIT <= 65535, "BAUD >= 763"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = half a bit after the reference pulse
.if FRAC
        li    R0, #FRAC
        wcfg  TCFG, R0
.endif
        li    R0, #0x37                 ; SHCFG: 8 bits, LSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #RXPIN | (INV << 5) | ((16 + SIGN) << 8)  ; BIND01: p0 = RXD, p1 = the flag
        wcfg  BIND01, R0
        li    R0, #0x1A08               ; CC0, CC1: fall p0, abort
        wcfg  CC0, R0
        wcfg  CC1, R0
        li    R0, #pulse
        wcfg  WV0, R0                   ; a pulse in a data window
        li    R0, #stoppulse
        wcfg  WV1, R0                   ; a pulse in the stop window
.entry rx
.code
.org ORG
stoppulse:
        watch #0                        ; abort handler: a pulse in the stop window
        @tock : nop
        push  S
        evt   #1
        jmp   rx
pulse:  sclr  #SIGN                     ; abort handler: this data window is a 0
bits:   @tock : shin                    ; the flag: 0 if a pulse fell in this window
        sset  #SIGN
        jw    bits
        watch #2
        @tock : nop                     ; stop window
        watch #0
        push  S
rx:     @fall p0 : tsync                ; start pulse
        jhi   p0, rx                    ; over already: a glitch
        sset  #SIGN
        @tock : nop                     ; end of the start window
        watch #1
        jmp   bits
