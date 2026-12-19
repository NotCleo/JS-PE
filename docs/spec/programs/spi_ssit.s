; spi_ssit.s - TI synchronous serial (SSI) slave / receiver (spi_options_design.md): waits for a falling SCK edge with
;              FS high, then latches WL bits on falling edges (and launches TXD on rising edges); FS high on the LSB's
;              falling edge: the next frame follows without a gap
; words: TX = 1: 18 (WL > 8: 34) | TX = 0 (receiver only, no pad): 9 (WL > 8: 16) | clk/bit: external |
;        max SCK (ISS data tests): TX = 1: 1.85 MHz (T 27 clk; WL > 8: 1.06 MHz, T 47) | TX = 0: 5 MHz (T 10;
;        WL > 8: 2.77 MHz, T 18) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = FS (uio[0]), p2 = TXD (uio[2], TX = 1), p3 = RXD (uio[1], shift input)
; host: per frame the received word (one byte, or two low first for WL > 8). TX = 1: a word for the master is taken
;       when its frame begins (FS seen, or the LSB of the frame before); with none waiting the frame sends 0. TXD is
;       released after a frame that no other frame follows. WL > 8: a frame that finds only the low byte of its TX
;       word waits for the high byte, drops both and is not received
; flow: a full host FIFO loses whole words, never parts, and the words received are always words that were sent.
;       Inside a back-to-back run nothing waits for the host: a word with no room is dropped (WL <= 8: ovr; WL > 8:
;       evt 1, or ovr with the FIFO still full). Where the engine has to wait (a frame no other follows, room for only
;       the low byte of a wide word) it hunts for the next frame sync afterwards; frames meanwhile are lost silently
; rule: FS stays high >= 5 clk after the falling edge it is latched on (a master that drops it with the next rising
;       edge meets this at every rate above). Frames may follow back to back or after any gap

.equ WL,    8                   ; 4..16
.equ TX,    1
.assert (WL >= 4) & (WL <= 16), "WL"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.if TX
.pad uio2, p2
.endif
.init
        li    R0, #11 | (8 << 8)        ; BIND01: p0 = uio_in[3], p1 = uio_in[0]
        wcfg  BIND01, R0
        li    R0, #9 << 8               ; BIND23: p3 = uio_in[1]
        wcfg  BIND23, R0
        li    R0, #0x60 | (WL - 1)      ; SHCFG: MSB first, input p3
        wcfg  SHCFG, R0
.entry hunt
.code
.org ORG
hunt:   @fall p0 : jhi p1, sync         ; FS latched on a falling edge
        jmp   hunt
sync:
.if TX
        li    S, #0
        jnrx  go
        pull  S
.if WL > 8
        jnrx  torn
        pullh S
.endif
go:
.endif
        wrst
frame:
.if TX
        loop {
          @rise p0 : p2 <- d            ; launch
          @fall p0 : shin               ; latch
        }
.else
        loop { @fall p0 : shin }
.endif
        jhi   p1, b2b                   ; FS latched with the LSB: another frame follows
.if TX
        p2 <- z
.endif
        @htx  : push S
.if WL > 8
tail:   @htx  : pushh S
.endif
        jmp   hunt
b2b:                                    ; no waiting here: the next frame is already running
.if WL > 8
        jntx  lose                      ; no room: the word is lost whole
        push  S
        jntx  half
        pushh S
.else
        push  S                         ; full: the word is dropped (ovr)
.endif
cont:
.if TX
        jnrx  zero
        pull  S
.if WL > 8
        jnrx  torn
        pullh S
.endif
        jmp   frame
zero:   li    S, #0                     ; no word waiting: the frame sends 0
.endif
        jmp   frame
.if WL > 8
lose:   evt   #1                        ; frames lost (a full FIFO: ovr instead)
        jmp   cont
half:                                   ; room for the low byte only: wait for the high byte, then realign
.if TX
        p2 <- z
        @htx  : pushh S
        jmp   hunt
torn:   p2 <- z                         ; half a TX word: drop it and the frame
        @hrx  : pullh S
        jmp   hunt
.else
        jmp   tail
.endif
.endif
