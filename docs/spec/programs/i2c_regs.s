; i2c_regs.s - register-map sensor personality (i2c_options_design.md): register pointer, auto-increment, values kept in
;              chip memory and updated by the host while the bus runs
; words: 56 (53 when the map starts below address 256; NOTIFY = 0 or RO = 0: 2 less) + NREG data words | clk/bit:
;        external | max: 400 kHz (UM10204 Fm table, ISS) | engines: 1
; pins: p0 = SCL (uio[6], open-drain), p1 = SDA (uio[5], open-drain, shift input)
; mem: register i at MBASE + i (one byte per word, low byte), MBASE = TOP - NREG, TOP = MEM_DATA (default 358..421;
;      MEMMAP.md, per-image regions: -D TOP / ORG for a second owner). 512-word build only
; host: writes values with WRMEM at any time (host/i2c_layers.py regs_words) and reads them with RDMEM. NOTIFY = 1:
;       every accepted bus write is reported as two bytes, register then value (SCL stretched while the host FIFO is
;       full)
; protocol (the usual register-map slave; bus per UM10204): device address ADDR
;   write: address W, register pointer (modulo NREG), data...; each byte goes to the pointed register, the pointer
;          advances and wraps at NREG. Registers below RO are read-only for the bus: acknowledged, ignored
;   read:  address R sends the register at the pointer and advances while the controller acknowledges. The pointer
;          survives between transactions
;   a value wider than one byte is not latched: a host update between two bytes of a burst read is seen half (each byte
;   is fetched during the acknowledge clock before it). Write both bytes between transactions, or keep a sequence
;   register and read it before and after
; timing: SDA THD + 3..4 clk after SCL falls (as i2c_tgt.s; bit 7 of a read byte up to 20 clk after). SCL is
;         stretched at the acknowledge of each written byte (low phase 87 clk = 1.74 us with a 400 kHz controller and
;         ideal edges, ISS)
; options: TOP, ADDR, NREG 16 / 32 / 64 / 128 / 256, RO (0..min(NREG, 255)), NOTIFY, THD, TSU (1 us pull-up rise: 60)

.equ ADDR,   0x48
.equ NREG,   64
.equ RO,     32
.equ NOTIFY, 1
.equ THD,    13
.equ TSU,    20
.include "cleo_mem.inc"
.equ TOP,    MEM_DATA           ; end of the data region (MEMMAP.md: lower it for a second owner)
.assert TOP <= MEM_DATA, "TOP"
.equ MBASE,  TOP - NREG
.assert (NREG == 16) | (NREG == 32) | (NREG == 64) | (NREG == 128) | (NREG == 256), "NREG"
.assert (RO >= 0) & (RO <= NREG) & (RO <= 255), "RO"
.assert (ADDR >= 1) & (ADDR <= 127), "ADDR"
.assert (THD >= 1) & (THD <= 255) & (TSU >= 13) & (TSU <= 255), "THD / TSU"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.reserve MBASE, NREG
.engine ENG
.pad uio6, p0, od
.pad uio5, p1, od
.init
        li    R0, #14 | (13 << 8)       ; BIND01: p0 = uio_in[6], p1 = uio_in[5]
        wcfg  BIND01, R0
        li    R0, #0x27                 ; SHCFG: 8 bits, MSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #0x4800               ; TCFG: windowed sync on the falling edge of p0 (SCL)
        wcfg  TCFG, R0
        li    R0, #THD - 1
        mov   P, R0
        li    R0, #255
        mov   C, R0
        li    R0, #0x1809               ; CC0: fall p1 & level p0, abort (START)
        wcfg  CC0, R0
        li    R0, #start
        wcfg  WV0, R0
        li    R0, #0x1805               ; CC1: rise p1 & level p0, abort (STOP)
        wcfg  CC1, R0
        li    R0, #idle
        wcfg  WV1, R0
        li    R0, #0                    ; R0: register pointer
        li    R2, #TSU - 1
        watch #3
.entry idle
.code
.org ORG
idle:   p1 <- 1, p0 <- 1
        @never : nop                    ; until a START
start:  p1 <- 1, p0 <- 1
        wrst
        loop  { @rise p0 : shin }       ; address + R/W
        shr   R1, S
        cmp   R1, #ADDR
        jnz   idle
        @fall p0 : p0 <- 0
        @tick : p1 <- 0                 ; ACK
        tset  R2                        ; ACK setup
        jb    rd
        @tick : p0 <- 1
        @tick : p1 <- 1
        loop  { @rise p0 : shin }       ; register pointer
        @fall p0 : p0 <- 0
        @tick : p1 <- 0
        li    R0, #NREG - 1
        and   R0, S
        tset  R2
wr:     @tick : p0 <- 1
        @tick : p1 <- 1
        loop  { @rise p0 : shin }       ; data byte
        @fall p0 : p0 <- 0
        @tick : p1 <- 0
.if RO
        cmp   R0, #RO
        jnc   adv                       ; read-only register
.endif
        li    R1, #MBASE
        add   R1, R0
        st    S, [R1]
.if NOTIFY
        @htx  : push R0
        @htx  : push S
.endif
adv:    add   R0, #1                    ; the pointer wraps at NREG
        li    R1, #NREG - 1
        and   R0, R1
        tset  R2
        jmp   wr
rd:     @tick : p0 <- 1                 ; release SCL: the controller reads the ACK
        li    S, #MBASE                 ; fetch ahead of the fall: bit 7 is due THD after it
        ld    S, [R0+S]
rdbyte: @fall p0 : p0 <- 0              ; acknowledge clock over: hold SCL
        add   R0, #1
        li    R1, #NREG - 1
        and   R0, R1
        @tick : p1 <- out               ; bit 7
        tset  R2
        @tick : p0 <- 1
        loop  { @tick : p1 <- out }     ; bits 6..0
        @tick : p1 <- 1                 ; released for the controller's ACK
        li    S, #MBASE                 ; the next register, in case it acknowledges
        ld    S, [R0+S]
        @rise p0 : jlo p1, rdbyte
        jmp   idle
