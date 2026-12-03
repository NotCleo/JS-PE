; i2c_eeprom.s - EEPROM personality, 24C01 / 24C02 class (i2c_options_design.md): word address pointer, page write with
;                wrap, write cycle with ACK polling, current-address, random and sequential read
; words: 98 (101 when the array starts above address 255) + SIZE + PAGE data words | clk/bit: external | max: 400 kHz (UM10204 Fm table, ISS) | engines: 1
; pins: p0 = SCL (uio[6], open-drain), p1 = SDA (uio[5], open-drain, shift input)
; mem: array MBASE .. MBASE + SIZE - 1 (one byte per word, low byte), page buffer PBUF .. TOP - 1; TOP = MEM_DATA,
;       defaults 158..413 and 414..421 (MEMMAP.md, per-image regions: -D TOP / ORG for a second owner). 512-word build only
; host: loads the contents with WRMEM at MBASE (host/i2c_layers.py eeprom_words) and reads them with RDMEM at any time;
;       no host bytes. Event 1 = a write cycle ended (the array has changed)
; protocol (24C02 data sheets; bus per UM10204): device address ADDR (0x50..0x57)
;   write: address W, word address, data...; the pointer advances inside the page (wraps to its start; more than PAGE
;          bytes overwrite the first ones). Data goes to the array only after STOP; a repeated START instead discards it.
;          Then the write cycle of TWR_US: the address is not acknowledged (ACK polling). An address-only write sets the
;          pointer and starts no write cycle
;   read: address R sends the byte at the pointer and advances it (wraps at SIZE) while the controller acknowledges.
;         Random read = address-only write, repeated START, read. The pointer survives between transactions
;         Event 1 is dropped (OVR set) if the host has stopped reading its FIFO
; timing: SDA THD + 3..4 clk after SCL falls (as i2c_tgt.s; bit 7 of a read byte up to 20 clk after). Unlike the
;         part, it stretches SCL at the acknowledge of each written byte while it stores it (low phase 94 clk = 1.9 us
;         with a 400 kHz controller and ideal edges, ISS): a controller must support clock stretching
; options: TOP, ADDR, SIZE 64 / 128 / 256, PAGE 4 / 8 / 16, TWR_US (<= 335000), THD, TSU

.equ CLK_HZ, 50000000
.equ ADDR,   0x50
.equ SIZE,   256
.equ PAGE,   8
.equ TWR_US, 5000
.equ THD,    13
.equ TSU,    20
.equ TWR,    TWR_US * (CLK_HZ / 1000000) / 256 - 1
.include "cleo_mem.inc"
.equ TOP,    MEM_DATA           ; end of the data region (MEMMAP.md: lower it for a second owner)
.assert TOP <= MEM_DATA, "TOP"
.equ PBUF,   TOP - PAGE
.equ MBASE,  PBUF - SIZE
.assert (SIZE == 64) | (SIZE == 128) | (SIZE == 256), "SIZE"
.assert (PAGE == 4) | (PAGE == 8) | (PAGE == 16), "PAGE"
.assert (ADDR >= 1) & (ADDR <= 127) & (TWR >= 1) & (TWR <= 65535), "ADDR / TWR_US"
.assert (THD >= 1) & (THD <= 255) & (TSU >= 13) & (TSU <= 255), "THD / TSU"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.reserve MBASE, SIZE + PAGE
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
        li    R0, #stop
        wcfg  WV1, R0
        li    R0, #0                    ; R0: address pointer
        li    R1, #0                    ; R1: bytes waiting in the page buffer (<= PAGE)
        watch #3
.entry idle
.code
.org ORG
idle:   p1 <- 1, p0 <- 1
        @never : nop                    ; until a START
stop:   p1 <- 1, p0 <- 1
        tst   R1, R1
        jz    idle                      ; nothing written
        watch #0                        ; write cycle: no address is acknowledged
        mov   R2, R0                    ; back to the first buffered byte: R1 places inside the page
        sub   R2, R1
        li    S, #PAGE - 1
        and   R2, S
        li    S, #0x10000 - PAGE
        and   R0, S
        or    R0, R2
copy:   li    R2, #PAGE - 1             ; array[R0] = buffer[R0 mod PAGE]
        and   R2, R0
        add   R2, #PBUF - 512           ; addresses are modulo 512
        ld    R2, [R2]
        li    S, #MBASE
        st    R2, [R0+S]
        add   R0, #1
        li    R2, #PAGE - 1
        tst   R0, R2
        jnz   c1
        add   R0, #-PAGE
c1:     add   R1, #-1
        jnz   copy                      ; R0 is the pointer again
        li    R2, #0x0200               ; TCFG: prescale 256, no SCL sync
        wcfg  TCFG, R2
        li    R2, #TWR
        tset  R2
        @tick : nop                     ; the rest of the write cycle
        li    R2, #0x4800
        wcfg  TCFG, R2
        evt   #1                        ; before the watchers: a poll's STOP must not abort it
        watch #3
        jmp   idle
start:  p1 <- 1, p0 <- 1
        li    R1, #0                    ; a repeated START discards data not ended by STOP
        wrst
        loop  { @rise p0 : shin }       ; device address + R/W
        shr   R2, S
        cmp   R2, #ADDR
        jnz   idle
        @fall p0 : p0 <- 0
        @tick : p1 <- 0                 ; ACK
        li    R2, #TSU - 1
        tset  R2
        jb    rd
        @tick : p0 <- 1
        @tick : p1 <- 1
        loop  { @rise p0 : shin }       ; word address
        @fall p0 : p0 <- 0
        @tick : p1 <- 0
        li    R0, #SIZE - 1
        and   R0, S
        li    R2, #TSU - 1
        tset  R2
wr:     @tick : p0 <- 1
        @tick : p1 <- 1
        loop  { @rise p0 : shin }       ; data byte
        @fall p0 : p0 <- 0
        @tick : p1 <- 0
        li    R2, #PAGE - 1
        and   R2, R0
        add   R2, #PBUF - 512
        st    S, [R2]
        add   R0, #1                    ; next place in the page
        li    R2, #PAGE - 1
        tst   R0, R2
        jnz   a1
        add   R0, #-PAGE
a1:     cmp   R1, #PAGE
        jc    a2
        add   R1, #1
a2:     li    R2, #TSU - 1
        tset  R2
        jmp   wr
rd:     @tick : p0 <- 1                 ; release SCL: the controller reads the ACK
        li    S, #MBASE                 ; fetch ahead of the fall: bit 7 is due THD after it
        ld    S, [R0+S]
rdbyte: @fall p0 : p0 <- 0              ; acknowledge clock over: hold SCL
        add   R0, #1                    ; the pointer wraps at SIZE
        li    R2, #SIZE - 1
        and   R0, R2
        @tick : p1 <- out               ; bit 7
        li    R2, #TSU - 1
        tset  R2
        @tick : p0 <- 1
        loop  { @tick : p1 <- out }     ; bits 6..0
        @tick : p1 <- 1                 ; released for the controller's ACK
        li    S, #MBASE                 ; the next byte, in case it acknowledges
        ld    S, [R0+S]
        @rise p0 : jlo p1, rdbyte
        jmp   idle
