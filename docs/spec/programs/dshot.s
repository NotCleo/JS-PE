; dshot.s - DShot150 / 300 / 600 transmitter with the CRC-4 computed on chip (shared LFSR) (extras_design.md)
; words: 22 | bit: 83.3 clk at 600 (1.667 us), 166.7 at 300, 333.3 at 150 | frame: 16 bits | engines: 1
; pins: p0 = ESC signal (uo_out[6]; DPIN selects uo_out[6] or uo_out[7]); idle low
; mem: none. The shared LFSR: not with another LFSR user on the chip
; host: 2 bytes per frame, low first: (throttle (11 bits) << 1 | telemetry) << 4 (host/extras_layers.py dshot_word);
;       the low nibble is sent as 0 by the host and replaced by the CRC = XOR of the three nibbles
; timing: T0H = 3/8 bit, T1H = 3/4 bit (600: 31 / 62 clk = 620 / 1240 ns; 150: 124 / 249 clk), bit period with
;         fraction (+-1 clk). Gap between frames >= 2 bit times (the line stays low; any longer pause is legal)
; CRC: nibble XOR = x^4 + 1 on the right-form LFSR, one pass over the 16-bit word on padless p3 before the frame
;      (bidirectional DShot with its inverted CRC is not built)
; bound: first compare armed <= 5 clk after the bit's rise, the second <= 9 clk after the first; next bit armed
;        <= 13 clk after the T1H fall

.equ CLK_HZ, 50000000
.equ RATE,   600                ; kbit/s: 150, 300, 600
.equ BIT,    CLK_HZ / (RATE * 1000)
.equ FRAC,   (CLK_HZ % (RATE * 1000)) * 256 / (RATE * 1000)
.equ T0H,    CLK_HZ / (RATE * 1000) * 3 / 8
.equ T1H,    CLK_HZ / (RATE * 1000) * 3 / 4
.equ DPIN,   6
.assert (T0H >= 8) & (T1H - T0H >= 10) & (BIT - T1H >= 18), "bit too short"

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
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R1, #BIT - T0H            ; compare for the end of a 0
        li    R2, #BIT - T1H            ; compare for the end of a 1
        li    R0, #0x0F                 ; SHCFG for the frame: 16 bits, MSB first
        mov   L, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R0, #1                    ; LFCFG: right form
        wcfg  LFCFG, R0
        li    R0, #8                    ; POLY: x^4 + 1 in the low nibble
        wcfg  POLY_LO, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        p0 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        @hrx  : pullh R0                ; value << 4
        li    S, #0
        wcfg  LFSR_LO, S
        li    S, #0x1F                  ; 16 bits, LSB first: nibble XOR ends up in LFSR[3:0]
        wcfg  SHCFG, S
        mov   S, R0
        loop  { @htx : p3 <- out }      ; 16 LFSR steps (@htx: a guarded loop has a static bound; nothing is replied)
        rcfg  S, LFSR_LO
        wcfg  SHCFG, L
        or    S, R0                     ; the frame: value, CRC
        mov   C, R1
        tsync
bit:    @tick : p0 <- 1
        .assume armed BIT - T1H - 14    ; the next bit is armed <= 13 clk after the T1H fall
        .deadline 5
        @tock : p0 <- out               ; a 0 ends here
        .deadline 9
        mov   C, R2
        @tock : p0 <- 0                 ; a 1 ends here
        .deadline 13, bit
        mov   C, R1
        jw    bit
        @tick : nop                     ; end of the last bit
        @tick : nop                     ; frame gap
        jmp   idle
