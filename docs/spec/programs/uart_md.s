; uart_md.s - 9-bit multidrop UART receiver: own-address match, wake on address (uart_options_design.md)
; words: 24 | clk/bit: BIT | max: 1.06 Mbaud (BIT >= 47, ISS) | engines: 1
; pins: p0 = RXD (ui_in[7]; RXPIN selects another ui_in pad) | mem: none
; format: 9 data bits LSB first, bit 8 = address mark, 1 stop bit (transmitter: uart_tx.s DBITS=9)
; options: ADDR (own address), BCAST (1 = address 0x00 also selects), INV, BAUD
; host: no host bytes. Nothing at all while another station is addressed. An address character that matches ADDR (or
;       0x00 with BCAST): evt 4, the address byte; then every data character as one byte, until an address that does
;       not match. Framing error while selected: the byte, then evt 1 (also for a bad address character)
; timing: the address decision is taken between the ninth data sample and the stop sample

.equ CLK_HZ, 50000000
.equ BAUD,   1000000
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ INV,    0
.equ ADDR,   0x42
.equ BCAST,  1
.equ RXPIN,  7
.assert (ADDR >= 0) & (ADDR <= 255), "8-bit address"
.assert BIT * DIV >= 47, "BIT >= 47 clk: lower BAUD or raise CLK_HZ"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    64
.engine ENG
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each bit
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #0x18                 ; SHCFG: 9 bits, LSB first
        wcfg  SHCFG, R0
        li    R0, #RXPIN | (INV << 5)
        wcfg  BIND01, R0
        li    R0, #0x100 | ADDR         ; L: the own address character
        mov   L, R0
        li    R2, #0x100                ; address mark, also the broadcast address character
        li    R1, #0                    ; R1 = 1 while selected
.entry rx
.code
.org ORG
rx:     @fall p0 : tsync
        @tock : jhi p0, rx              ; glitch
        loop  { @tock : shin }          ; 8 data bits and the address mark
        mov   R0, S
        cmp   R0, R2                    ; CY = address character, Z = 0x100
        jnc   data
.if BCAST
        jz    sel
.endif
        xor   R0, L
        jz    sel
        li    R1, #0                    ; somebody else
        jmp   stop
sel:    li    R1, #1
        evt   #4
        push  S
        jmp   stop
data:   tst   R1, R1
        jz    stop
        push  S
stop:   @tock : jlo p0, ferr
        .assume armed (BIT * DIV - 42) * (BIT * DIV >= 47) ; 0 below 47 so the BIT assert reports
        .deadline 6
        jmp   rx
ferr:   tst   R1, R1
        jz    rx
        evt   #1
        jmp   rx
