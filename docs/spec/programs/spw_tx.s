; spw_tx.s - SpaceWire (ECSS-E-ST-50-12C) burst transmitter: serialiser and data-strobe encoder (f12_design.md)
; words: 8 | rate: CLK_HZ / BIT, default 10 Mbit/s (the standard's initial rate); max 25 Mbit/s (BIT 2, ISS) | engines: 1
; pins: p0 = D (uo_out[6]), p1 = S (uo_out[7]); the LVDS drivers are external
; mem: none of its own; the burst comes from the host stream, normally through the feeder from a host buffer
; host: (host/f12_layers.py spw_burst) the characters, parity, Nulls and an unfinished last character as packed bytes,
;       LSB first. Bit 0 of the
;       first byte is not sent (it is the reset level and must be 0). After the last byte one more 0 bit is sent and
;       both lines rest at 0. Feeder: FADDR, FLEN = bytes, FEED = 1 | ENG << 1
; reply: evt 1 = burst sent (the stream ran empty at a byte end: a late host ends the burst there)
; late host: bytes that arrive after an early evt 1 would go out as a new burst without Null lead (and with a stray D
;       edge if their bit 0 is 1). Use the feeder; after an early evt 1, stop the engine and send the whole burst again
; DS: one of D and S changes per bit; D is the data bit, S changes when D does not. D edges come 1 clk (20 ns) after
;     the tick, S edges at it: edge spacing is BIT - 1 .. BIT + 1 clk
; NOT built: link initialisation, flow control and disconnect (they need the receive direction); no Nulls between
;     bursts, so a receiver sees a disconnect after each one

.equ CLK_HZ,  50000000
.equ BIT,     5
.equ LEAD,    23                 ; clk from the start to the first bit, minus 1
.assert (BIT >= 2) & (BIT <= 65536), "BIT >= 2"

.equ ENG,     0                 ; engine and load address: override with -D
.equ ORG,     16
.engine ENG
.pad uo6, p0
.pad uo7, p1
.init
        li    R1, #BIT - 1
        li    R2, #LEAD
        li    R0, #24                   ; BIND23: p2 = constant 0, the bit shifted in
        wcfg  BIND23, R0
        li    R0, #0x01                 ; TAPCFG: q = the inverted data bit
        wcfg  TAPCFG, R0
        li    R0, #0x0457               ; SHCFG: 8 bits, LSB first, input p2, auto-pull
        wcfg  SHCFG, R0
        li    S, #0
        p0 <- f                         ; D follows the word's low bit
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S                  ; bit 0 = 0: D stays low
        mov   P, R2                     ; a long first period: the loop is armed before its first tick
        tsync
        mov   P, R1
        .deadline LEAD - 4
        loop {
          @tick : p1 <- q, shin         ; odd bits: S = not D
          @tick : p1 <- d, shin         ; even bits: S = D
        }
        @htx  : evt #1
        jmp   idle
