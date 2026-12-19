; uart_frm.s - framed UART transmitter: break, mark after break, RS-485 driver enable, CRC-16, frame gap
;              (RS-485, LIN controller, DMX512 transmitter, Modbus RTU transmitter; uart_options_design.md)
; words: 29 (8N1), 34 (DMX preset), 39 (CRC = 1, 8E1), 43 (Modbus preset; 44 above 145 kbaud) | clk/bit: BIT | max: 1.6 Mbaud (BIT >= 31; CRC = 1: BIT >= 32,
;        1.56 Mbaud; measured in the ISS, 4 slot phases)
; engines: 1 | pins: p0 = TXD (uo_out[0], INV = 1 inverts the pad), p1 = DE (uo_out[1], high = drive)
; mem: none (CRC = 1 uses the shared LFSR: not with another LFSR user at the same time)
; options: DBITS 5..8, PARITY 0/1/2/3 mark/4 space, STOP2, INV, BAUD (prescale as uart_tx below 763), LEAD, MAB,
;          TAIL, GAP (bit times, <= 65535; one word more above 255), CRC
; host: per frame BRK (break length in bit times, 0 = none, <= 255), n low, n high, n data bytes (n = 0: break only);
;       evt 1 when the frame is out, DE is off and the gap is over
; wire: DE on; LEAD bit times later the first low edge (break or start bit; +0..1 bit if the first byte is late);
;       break = BRK bit times low, then MAB bit times high (more if the first byte is late); characters back to back
;       while the host keeps up, else the line idles high; CRC = 1: CRC-16/MODBUS of the n bytes, low byte first;
;       DE off TAIL bit times after the end of the last stop bit; GAP bit times idle; evt 1
; presets: LIN controller BAUD=19200 (BRK 13, MAB 1; sync, PID, data, checksum from the host);
;          DMX512 BAUD=250000 STOP2=1 MAB=3 (BRK 25 = 100 us, MAB 12 us); Modbus RTU CRC=1 PARITY=1 GAP=39
;          up to 19200 baud, GAP = BAUD * 7 / 4000 + 1 above it (the fixed 1.75 ms; 202 at 115200)

.equ CLK_HZ, 50000000
.equ BAUD,   19200
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ INV,    0
.equ DBITS,  8
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd, 3 mark, 4 space
.equ STOP2,  0
.equ LEAD,   1                  ; DE on this many bit times before the first low edge (>= 1)
.equ MAB,    1                  ; high after a break (>= 1)
.equ TAIL,   0                  ; DE held after the last stop bit
.equ GAP,    0                  ; idle after DE off, before evt 1 and the next frame
.equ CRC,    0                  ; 1 = append CRC-16/MODBUS
.assert (LEAD >= 1) & (LEAD <= 255) & (MAB >= 1) & (MAB <= 255) & (TAIL <= 255) & (GAP <= 65535), "bit counts"
.assert (DBITS >= 5) & (DBITS <= 8) & (PARITY <= 4), "format"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.if INV
.pad uo0, p0, inv
.else
.pad uo0, p0
.endif
.pad uo1, p1
.init
        li    R0, #BIT - 1
        mov   P, R0
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #(DBITS - 1) | 0x10   ; SHCFG: LSB first
        wcfg  SHCFG, R0
.if CRC
        li    R0, #0xA001               ; CRC-16/MODBUS: right form
        wcfg  POLY_LO, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        li    R0, #1
        wcfg  LFCFG, R0
.endif
        li    R0, #((PARITY == 2) << 2) | (CRC << 3)  ; TAPCFG: odd start value, shifted bits step the LFSR
        wcfg  TAPCFG, R0
        p0 <- 1
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; break length
        @hrx  : pull R2                 ; byte count
        @hrx  : pullh R2
.if CRC
        li    R1, #0
        add   R1, #-1
        wcfg  LFSR_LO, R1               ; preset 0xFFFF
.endif
        tsync
        p1 <- 1                         ; driver on
.if LEAD > 1
        li    R1, #LEAD - 1
lead:   @tick : nop
        add   R1, #-1
        jnz   lead
.endif
        tst   R0, R0
        jz    data
        @tick : p0 <- 0                 ; break
        add   R0, #-1
        jz    brke
brk:    @tick : nop
        add   R0, #-1
        jnz   brk
brke:   @tick : p0 <- 1                 ; mark after break
.if MAB > 1
        li    R1, #MAB - 1
mab:    @tick : nop
        add   R1, #-1
        jnz   mab
.endif
data:   tst   R2, R2
        jz    tail
byte:   jrx   got                       ; the next byte is there: same bit grid
        @hrx  : nop                     ; late byte: the line idles
        tsync
got:    pull  S
send:   @tick : p0 <- 0                 ; start bit
        loop  { @tick : p0 <- out }
.if PARITY == 3
        @tick : p0 <- 1
.else
.if PARITY == 4
        @tick : p0 <- 0
.else
.if PARITY
        @tick : p0 <- q
.endif
.endif
.endif
        @tick : p0 <- 1                 ; stop bit
.if STOP2
        @tick : nop
.endif
        .deadline 17, byte
        add   R2, #-1
        jnz   byte
.if CRC
        cmp   R0, #2                    ; R0: CRC bytes sent (0 after the break)
        jz    tail
        add   R0, #1
        li    R2, #1
        rcfg  S, LFSR_LO                ; low byte first; sent through the LFSR it leaves the high byte there
        jmp   send
.endif
tail:   @tick : nop                     ; end of the last stop bit
.if TAIL > 0
        li    R1, #TAIL
tl:     @tick : nop
        add   R1, #-1
        jnz   tl
.endif
        p1 <- 0                         ; driver off
.if GAP > 0
        li    R1, #GAP & 255
.if GAP > 255
        lih   R1, #GAP >> 8
.endif
gp:     @tick : nop
        add   R1, #-1
        jnz   gp
.endif
        @htx  : evt #1
        jmp   idle
