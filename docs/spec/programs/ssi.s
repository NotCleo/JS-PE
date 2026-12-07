; ssi.s - SSI and BiSS-C absolute encoder master: clock, BiSS ACK / start search, k bits, slave timeout (f11_design.md)
; words: 69 | MA period 2 x HALF clk (HALF 25: 1 MHz) | k = 1..48 bits per read | engines: 1
; pins: p0 = MA clock (uo_out[6], idle high), p1 = SLO data (ui_in[6]; RS-422 receiver external)
; mem: none
; host: 1 byte per read: k (SSI: position bits), or 0x80 | k for BiSS-C (k = CDS + position + nError + nWarning +
;       6 CRC bits = position bits + 9). Gray code, error / warning and CRC-6 are the host's (host/f11_layers.py)
; reply: 6 bytes (three 16-bit words, MSB first; the value is in the last ceil(k / 16) words, upper bits 0) then
;        evt 1; or one event alone: evt 2 SLO low before the first clock, evt 3 no ACK within NACK clocks, evt 4 no
;        start bit within NSTART clocks, evt 5 SLO not low after the last clock (no slave, wrong k), evt 6 SLO still
;        low TO_US later
; timing: SLO is sampled just before the next rising edge: the round trip (slave + cable + receivers) must be below
;         2 x HALF clk - 5 clk. No delay measurement or compensation. Between 16-bit words and after the BiSS start
;         bit MA stays high longer (below 2 us at HALF 25; the slave's timeout must be longer)
; rate: HALF >= 18 (MA 1.38 MHz) by the bound of the ACK / start search; the data loop itself needs no fetch

.equ CLK_HZ, 50000000
.equ HALF,   25
.equ TO_US,  60                  ; longer than the slave's timeout (monoflop)
.equ NACK,   8                   ; clocks to the ACK
.equ NSTART, 200                 ; clocks from the ACK to the start bit
.equ HMIN,   18
.equ TO,     TO_US * (CLK_HZ / 1000000)
.assert (HALF >= HMIN) & (HALF <= 65536) & (TO <= 65535) & (NSTART <= 255), "HALF >= HMIN"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.init
        li    R0, #0                    ; BIND01: p1 = SLO, ui_in[6]
        lih   R0, #6
        wcfg  BIND01, R0
        li    R0, #0x0EC1               ; CC0: p1 or tick
        wcfg  CC0, R0
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #0x2F                 ; SHCFG: 16 bits, MSB first, input p1
        mov   L, R0
        li    R0, #0
        mov   C, R0
        li    R1, #0
        p0 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; k, bit 7 = BiSS
        jlo   p1, nrdy
        li    S, #0x3F
        and   S, R0
        add   S, #-1                    ; k - 1
        li    R1, #15
        and   R1, S
        li    R2, #0x20
        or    R1, R2
        wcfg  SHCFG, R1                 ; first word: (k - 1) % 16 + 1 bits
        shr   S, S
        shr   S, S
        shr   S, S
        shr   S, S
        mov   R2, S                     ; further words
        tsync
        cmp   R0, #0x80
        jc    biss
        @tick : p0 <- 0                 ; SSI: latch
        @tick : p0 <- 1
data:   loop  { @tick : p0 <- 0
                @tick : p0 <- 1, shin }
        mov   C, R1
        mov   R1, R0
        mov   R0, S
        add   R2, #-1
        jnc   last
        wcfg  SHCFG, L
        tsync
        jmp   data
biss:   li    R1, #NACK
ack:    @tick : p0 <- 0
        @tick : p0 <- 1, shin
        .deadline HALF - 1, ack
        jnb   acked
        add   R1, #-1
        jnz   ack
        @htx  : evt #3
        jmp   idle
acked:  li    R1, #NSTART
start:  @tick : p0 <- 0
        @tick : p0 <- 1, shin
        .deadline HALF - 1, start
        jb    got
        add   R1, #-1
        jnz   start
        @htx  : evt #4
        jmp   idle
got:    wrst
        tsync
        jmp   data
last:   @tick : nop
        @tick : jhi p1, nolow           ; a period after the last rise the slave holds SLO low
        li    S, #TO & 255
        lih   S, #TO >> 8
        tset  S
        @c0   : jlo p1, stuck           ; released, or too long
        @htx  : pushh C
        @htx  : push C
        @htx  : pushh R1
        @htx  : push R1
        @htx  : pushh R0
        @htx  : push R0
        @htx  : evt #1
        jmp   idle
nrdy:   @htx  : evt #2
        jmp   idle
nolow:  @htx  : evt #5
        jmp   idle
stuck:  @htx  : evt #6
        jmp   idle
