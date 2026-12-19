; sent_tx.s - SENT (SAE J2716) transmitter: sync, status, data nibbles, CRC-4 made on the chip, pause pulse
;             (extras_design.md)
; words: 58 | tick TICK_NS (3..90 us) | engines: 1
; pins: p0 = SENT (uo_out[6]; DPIN 7 = uo_out[7]), idle high
; mem: none. The shared LFSR: not with another LFSR user on the chip
; host: per frame 1 + NIB bytes, values in the low 4 bits: status, data nibbles. Send a frame as one write (a data
;       byte that is not queued when the pulse before it ends stretches that pulse). Reply: only evt 1 = such a late
;       frame: its CRC nibble goes out inverted in bit 0, so a receiver rejects it (status is not under the CRC)
; frame: sync 56 ticks, nibbles 12 + v ticks, low 5 ticks in every pulse, CRC (seed 5, data nibbles, augmented),
;        then a pause pulse of >= PAUSE ticks that lasts until the next frame's data
; bound: no deadline needed: work between two ticks <= 80 clk (measured, default slot map), TICK >= 150 clk at 50 MHz

.equ CLK_HZ,  50000000
.equ TICK_NS, 3000
.equ TICK,    TICK_NS / (1000000000 / CLK_HZ)
.equ NIB,     6
.equ PAUSE,   12
.equ DPIN,    6
.assert (NIB >= 1) & (NIB <= 6) & (TICK >= 80) & (TICK <= 65536) & (PAUSE >= 12) & (PAUSE <= 255), "NIB / tick"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.if DPIN == 6
.pad uo6, p0
.else
.pad uo7, p0
.assert DPIN == 7, "DPIN 6 or 7"
.endif
.init
        p0 <- 1
        li    R0, #TICK - 1
        mov   P, R0
        li    R0, #0x0003               ; SHCFG: 4 bits, MSB first
        wcfg  SHCFG, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R0, #0                    ; left-form LFSR, x^4 + x^3 + x^2 + 1 in the top nibble
        wcfg  LFCFG, R0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        li    R0, #0xD000
        wcfg  POLY_HI, R0
.entry idle
.code
.org ORG
idle:   @hrx  : pull S                  ; status
        li    R0, #0
        mov   C, R0                     ; C = 1: a byte was late
        li    R0, #0x3000               ; T[5]: the seed behind 4 augmenting zeros
        wcfg  LFSR_HI, R0
        tsync
        li    R0, #56
        call  pulse                     ; sync / calibration
        li    R0, #15
        and   R0, S
        add   R0, #12
        call  pulse                     ; status
        li    R2, #NIB
data:   jrx   have
        li    R0, #1                    ; not there when its pulse is due: the pulse before it stretches
        mov   C, R0
have:   @hrx  : pull S
        li    R0, #15
        and   R0, S
        add   R0, #12
        loop { @htx : p1 <- out }       ; no pad on p1: steps the LFSR with the nibble
        call  pulse
        add   R2, #-1
        jnz   data
        rcfg  R0, LFSR_HI
        li    S, #0
        shl   R0, R0
        rlc   S, S
        shl   R0, R0
        rlc   S, S
        shl   R0, R0
        rlc   S, S
        shl   R0, R0
        rlc   S, S
        mov   R0, S
        xor   R0, C                     ; a late frame goes out with a wrong CRC
        add   R0, #12
        call  pulse                     ; CRC
        mov   R0, C
        cmp   R0, #1
        jnz   gap
        evt   #1
gap:    li    R0, #PAUSE
        call  pulse                     ; its fall closes the CRC pulse
        jmp   idle
pulse:  @tick : p0 <- 0                 ; R0 = length in ticks, >= 12
        li    R1, #4
low:    @tick : nop
        add   R1, #-1
        jnz   low
        @tick : p0 <- 1
        mov   R1, R0
        add   R1, #-6
high:   @tick : nop
        add   R1, #-1
        jnz   high
        ret
