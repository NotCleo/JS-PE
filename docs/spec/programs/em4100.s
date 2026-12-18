; em4100.s - EM4100 RFID, digital data line: tag (repeats its 64-bit frame) and reader. Flexibility trial, pool row 5
;            (em4100_design.md). Not designed in.
; words: TAG 19 (+ 4 buffer), READER 47 | engines: 2
; pins: TAG p0 = data out (uo_out[6], to the load modulator); READER p0 = data in (ui_in[5], from the demodulator)
; code: Manchester, BIT clk per bit; 1 = low then high, 0 = high then low (`active-low` in sigrok). Which of the two is
;       on the line depends on the demodulator: INV = 1 inverts both ends (`active-high`)
; rate: RF/64 at 125 kHz = 512 us per bit = 25600 clk at 50 MHz; a scaled build changes BIT only
; frame: 9 ones, 10 rows of 4 data bits + even parity, 4 column parity bits, 0 (host/trial_layers.py em_frame)
; TAG host: 8 bytes = the frame as 4 words, low byte first. Sent without gaps until the next 8 bytes: these start a new
;       frame after the running one, with the line low in between while they are read
; READER host: the 5 ID bytes, then event 0 = all parities and the stop bit right. Event 1 = parity or stop bit wrong,
;       event 2 = code violation or end of signal inside a frame: the bytes since the last event are void
; READER lock: as manchester.s: a mid-bit edge starts a one-shot, tock (3/4 bit) samples the first half of the next bit,
;       tick (5/4 bit) = no edge. The header counts only behind a 0: half a bit off, a run of zeros reads as ones,
;       but a 0 is never read there without a timeout. A frame that follows silence is therefore missed; the next counts
; bound: all work fits in BIT / 4 (<= 60 clk); tested from BIT = 400

.equ BIT,    25600
.equ INV,    0

; ---------------- tag ----------------
.equ ENG_TAG, 0                 ; engines and load addresses: override with -D
.equ ORG_TAG, 128
.equ BUF,    160
.reserve BUF, 4
.engine ENG_TAG
.if INV
.pad uo6, p0, inv
.else
.pad uo6, p0
.endif
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock at mid-bit
        li    R0, #0x8F                 ; SHCFG: 16 bits, MSB first, inverted: the first half is the opposite of the bit
        wcfg  SHCFG, R0
        p0 <- 0
        tsync
.entry id
.code
.org ORG_TAG
id:     li    R1, #BUF - 1
        li    R2, #4
get:    @hrx  : pull S
        @hrx  : pullh S
        st    S, [R1+1]!
        add   R2, #-1
        jnz   get
        tsync
frame:  li    R1, #BUF - 1
        li    R2, #4
word:   ld    S, [R1+1]!
        loop { @tick : p0 <- out        ; first half
               @tock : p0 <- t }        ; mid-bit edge
        @tock : p0 <- t                 ; mid-bit edge of the 16th bit
        add   R2, #-1
        jnz   word
        jnrx  frame
        @tick : p0 <- 0                 ; a new ID
        jmp   id

; ---------------- reader ----------------
.equ ENG_RD, 1
.equ ORG_RD, 168
.engine ENG_RD
.init
        li    R0, #BIT + BIT / 4
        mov   P, R0                     ; one-shot: 5/4 bit
        li    R0, #BIT + BIT / 4 + 1 - (3 * BIT) / 4
        mov   C, R0                     ; tock 3/4 bit after the mid-bit edge
        li    R0, #0x4C00               ; TCFG: windowed sync on both edges of p0
        wcfg  TCFG, R0
        li    R0, #5 | (INV << 5)       ; BIND01: p0 = ui_in[5]
        wcfg  BIND01, R0
        li    R0, #0x1A0C               ; CC0, CC1: tick, abort
        wcfg  CC0, R0
        wcfg  CC1, R0
        li    R0, #viol
        wcfg  WV0, R0
        li    R0, #rehunt
        wcfg  WV1, R0
.entry hunt
.code
.org ORG_RD
hunt:   li    S, #0x3FF
next:   watch #2                        ; a timeout outside a frame only restarts the hunt
        li    R0, #0x89                 ; SHCFG: 10 bits, inverted
        wcfg  SHCFG, R0
        li    R1, #0x1FF
        jmp   find
rehunt: li    S, #0x3FF
find:   @tock : shin
        cmp   S, R1                     ; 0 and nine 1s
        jnz   find
        watch #1
        li    R0, #0x84                 ; SHCFG: rows of 5 bits, inverted
        wcfg  SHCFG, R0
        li    R1, #0                    ; column sums
        li    R2, #5
byte:   loop { @tock : shin }           ; row: high nibble, parity
        jpar  bad
        xor   R1, S
        shr   R0, S
        shl   R0, R0
        shl   R0, R0
        shl   R0, R0
        shl   R0, R0
        loop { @tock : shin }           ; row: low nibble, parity
        jpar  bad
        xor   R1, S
        shr   S, S
        or    R0, S
        push  R0                        ; five bytes per frame time: the FIFO has room, OVR otherwise
        add   R2, #-1
        jnz   byte
        loop { @tock : shin }           ; column parities, stop bit
        jb    bad
        xor   R1, S
        shr   R1, R1
        jnz   bad
        @htx  : evt #0
        jmp   lock
bad:    @htx  : evt #1
lock:   li    S, #0x3FE                 ; the bit phase is known: no 0 needed before the next header
        jmp   next
viol:   @htx  : evt #2
        jmp   hunt
