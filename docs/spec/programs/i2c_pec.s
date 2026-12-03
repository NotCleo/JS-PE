; i2c_pec.s - SMBus controller with Packet Error Checking on the shared LFSR (i2c_options_design.md): i2c_ctrl.s with
;             8-bit words, the PEC generated and checked on chip
; words: 76 (SMBT = 1: 80) | clk/bit: 488+ as written (100 kHz), 132+ with TLOW 72, THIGH 32 at ideal edges | max: 400 kHz
;        (UM10204 Fm table, ISS) | engines: 1
; pins: p0 = SCL (uio[6], open-drain), p1 = SDA (uio[5], open-drain, shift input)
; mem: none. The shared LFSR: not with another LFSR user on the chip (a PEC target, CRC-16, CAN, USB)
; PEC (SMBus): CRC-8 x^8 + x^2 + x + 1, initial 0, not reflected, over every byte of the message from the first START,
;       address bytes with R/W included; left-form LFSR with POLY 0x07000000, stepped by each shifted bit (the bus
;       bit), ACK bits sampled with smp. Cleared after STOP and after a timeout
; host: two bytes per step: flags, data. bit0 START, bit1 transfer a byte, bit2 ninth bit to drive, bit3 STOP (as
;       i2c_ctrl.s), bit4 PEC: send the PEC instead of data (data ignored; ninth 1), bit5 CHECK: this byte is the
;       received PEC (data 0xFF, ninth 1 = NACK). Not both. Per byte two bytes back: the byte on the bus, then its
;       ninth bit (1 = NACK). After a CHECK byte: event 5 = PEC good, event 6 = PEC bad. Event 3 = SCL held past the
;       deadline: bus released, step abandoned.
;       Replies and events wait for a free host FIFO. After event 3 drop the steps not yet sent and send a STOP step
;       (host/i2c_layers.py stop()) once the bus is free: a target that restarts its PEC only at STOP needs it
; SMBT = 1: SMBus timeouts instead of the 1 ms deadline (a target may stretch up to 25 ms): the abort comes from
;       i2c_busw.s on another engine (flag GSTK, TTO 30 ms). While the bus stays stuck every further step is consumed and
;       answered with event 3. Send a step's two bytes together (with only the flags byte sent the bus is held until the
;       data byte arrives). A verdict still waiting for the host when GSTK rises is replaced by event 3
; timing: as i2c_ctrl.s; the default constants are 100 kHz (SMBus 2.0, UM10204 Sm); 400 kHz: -D TLOW=72 -D THIGH=32
; spacing: phases >= 16 clk; bound: every guard armed <= 14 clk after the previous event

.equ TLOW,     242
.equ THIGH,    240
.equ THD,      15               ; SDA hold after SCL low, clk (SMBus: >= 300 ns)
.equ DEADLINE, 50000
.equ SMBT,     0
.equ GSTK,     5
.assert THD >= 6, "THD >= 6"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    96
.engine ENG
.pad uio6, p0, od
.pad uio5, p1, od
.init
        li    R0, #14 | (13 << 8)       ; BIND01: p0 = uio_in[6], p1 = uio_in[5]
        wcfg  BIND01, R0
        li    R0, #0x27                 ; SHCFG: 8 bits, MSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R0, #0                    ; LFSR: left form, x^8 + x^2 + x + 1 in the top byte
        wcfg  LFCFG, R0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        wcfg  LFSR_HI, R0
        li    R0, #0x0700
        wcfg  POLY_HI, R0
        li    R0, #0x0A00               ; CC0: level p0 (guard c0 = SCL reads high)
        wcfg  CC0, R0
.if SMBT
        li    R0, #(16 + GSTK) << 8     ; BIND23: p3 = bus stuck (i2c_busw.s)
        wcfg  BIND23, R0
        li    R0, #0x1A03               ; CC1: level p3, abort
.else
        li    R0, #0x1A0C               ; CC1: tick, abort (deadline)
.endif
        wcfg  CC1, R0
        li    R0, #tmo
        wcfg  WV1, R0
        li    R0, #DEADLINE
        mov   C, R0
        li    R0, #DEADLINE + THD - 1
        mov   P, R0                     ; hold phase length
        li    R1, #DEADLINE + TLOW - 1
        li    R2, #DEADLINE + THIGH - 1
        p0 <- 1, p1 <- 1
        watch #2
.entry next
.code
.org ORG
next:   tstop
        @hrx  : pull R0                 ; flags
.if SMBT
        watch #0                        ; an abort between the two bytes would shift the step pairs
.endif
        @hrx  : pull S                  ; data
.if SMBT
        watch #2
        jlo   p3, free
        jmp   tmo                       ; still stuck: GSTK does not rise again
free:
.endif
        shr   R0, R0                    ; CY <- START?
        jnc   nost
        p1 <- 1
        call  clk_hi
        @tock : p1 <- 0                 ; START
        tset  R2
        @tock : p0 <- 0
nost:   shr   R0, R0                    ; CY <- byte?
        jnc   skip
        cmp   R0, #8                    ; R0 = ninth | STOP << 1 | PEC << 2 | CHECK << 3
        jc    data
        cmp   R0, #4
        jnc   data
        rcfg  S, LFSR_HI                ; PEC: CRC in the high byte
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
data:   shr   R0, R0                    ; CY <- ninth (kept through the data bits)
bit:    tset  P
        @tock : p1 <- d
        call  clk_hi
        shin                            ; sample SDA; steps the LFSR
        @tock : p0 <- 0
        jw    bit
        tset  P                         ; ninth bit
        jc    nrel
        @tock : p1 <- 0
        jmp   n9
nrel:   @tock : p1 <- 1
n9:     call  clk_hi
        smp                             ; B = ACK bit, outside the CRC
        @tock : p0 <- 0
        tstop
        @htx  : push S                  ; the byte on the bus
        li    S, #0
        jnb   ack
        li    S, #1
ack:    @htx  : push S                  ; its ninth bit
        cmp   R0, #4                    ; R0 = STOP | PEC << 1 | CHECK << 2
        jnc   stopq
        add   R0, #-4
        rcfg  S, LFSR_HI
        tst   S, S                      ; residue 0 after a good PEC
        jz    good
        @htx  : evt #6
        jmp   stopq
good:   @htx  : evt #5
        jmp   stopq
skip:   shr   R0, R0                    ; drop the ninth-bit flag
stopq:  shr   R0, R0                    ; CY <- STOP?
        jnc   next
        p1 <- 0                         ; SDA low while SCL is low
        call  clk_hi
        @tock : p1 <- 1                 ; STOP
        tset  R1                        ; bus free time
        @tock : nop
clr:    li    S, #0                     ; the PEC covers one message
        wcfg  LFSR_HI, S
        jmp   next

clk_hi: tset  R1                        ; low phase
        @tock : p0 <- 1
        @c0   : tset R2                 ; SCL reads high: high phase
        ret

tmo:    p0 <- 1, p1 <- 1
        tstop
        @htx  : evt #3
        wrst
        jmp   clr
