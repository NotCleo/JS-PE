; sd_spi.s - SD card in SPI mode (mode 0): dummy clocks, commands with R1 / R3 / R7, block read and write with CS held,
;            token and busy waits, CRC-16 both ways (f11_design.md)
; words: 143 | SCK: set by command, up to 6.25 MHz (BIT 8, SMP 6) | engines: 1
; pins: p0 = SCK (uio[3]), p1 = CS (uio[0]), p2 = MOSI (uio[1]), p3 = MISO (uio[2], pull-up) | mem: none (shared LFSR:
;       not with another LFSR user while a block moves)
; host: one operation per record
;       0 BIT-1 C       set the SCK period (BIT clk, <= 256; C = BIT - sample point); no reply
;       1 n             CS high, n bytes of clocks (1..255; 10 = the 80 power-up clocks); evt 1
;       2 c1..c6 k keep CS low, send the 6 command bytes (CRC-7 from the host), wait up to NCR bytes for R1 and return
;                       it, then k more bytes (4 for R3 / R7); keep = 1 leaves CS low for a data phase; evt 1.
;                       No R1: evt 2, CS released (k and keep are consumed)
;       3 nlo nhi       data block in (n = 512, or 16 for CSD / CID): wait for the token 0xFE, n bytes, CRC-16 checked;
;                       evt 1, or evt 4 CRC error (after the n bytes), 3 no token, 5 error token (returned first)
;       4 nlo nhi data  data block out: one gap byte, token, n bytes (host), CRC-16 (chip), data response, busy wait;
;                       evt 1, or the response byte and evt 6 (rejected), or evt 3 (busy longer than BUSYN x WAITN polls)
;       3 and 4 release CS at the end (one more byte of clocks so the card lets MISO go)
; timing: a late host only stops SCK. Token wait WAITN polls, busy wait BUSYN x WAITN (defaults at 6.25 MHz about
;         120 / 480 ms by calculation, more at lower SCK)
; limits: single blocks (no CMD18 / CMD25); a card that is removed reads as 0xFF (no R1 -> evt 2)

.equ CLK_HZ, 50000000
.equ BIT,    125                ; SCK period at start: 400 kHz for the init sequence
.equ SMP,    62                 ; sample point after the launch edge
.equ NCR,    10                 ; bytes polled for R1
.equ BUSYN,  4
.equ WAITN,  65535              ; polls per token wait, and per BUSYN round of the busy wait
.assert (BIT <= 256) & (SMP >= 3) & (SMP <= BIT - 2) & (BUSYN >= 1) & (NCR >= 1) & (WAITN >= 1) & (WAITN <= 65535), "options"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.pad uio3, p0
.pad uio0, p1
.pad uio1, p2
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SMP
        mov   C, R0
        li    R0, #0x67                 ; SHCFG: 8 bit, MSB first, input p3
        wcfg  SHCFG, R0
        li    R0, #10 << 8              ; BIND23: p3 = uio_in[2]
        wcfg  BIND23, R0
        li    R0, #0
        wcfg  POLY_LO, R0
        wcfg  LFCFG, R0                 ; left form: CRC-16 in the high half
        li    R0, #0x21
        lih   R0, #0x10
        wcfg  POLY_HI, R0
        li    R0, #0x08                 ; TAPCFG: shifted bits step the LFSR
        wcfg  TAPCFG, R0
        p0 <- 0, p1 <- 1
        p2 <- 1
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0
        cmp   R0, #2
        jz    cmd
        jc    blk
        cmp   R0, #1
        jz    dummy
        @hrx  : pull R0                 ; SCK period
        mov   P, R0
        @hrx  : pull R0
        mov   C, R0
        jmp   idle
blk:    cmp   R0, #3
        jz    rd
        jmp   wr
dummy:  p1 <- 1
        @hrx  : pull R1
dl:     li    S, #255
        call  xb
        add   R1, #-1
        jnz   dl
        @htx  : evt #1
        jmp   idle
cmd:    p1 <- 0
        li    R1, #6
cl:     @hrx  : pull S
        call  xb
        add   R1, #-1
        jnz   cl
        li    R1, #NCR
r1:     li    S, #255
        call  xb
        cmp   S, #128
        jc    r1n                       ; bit 7 set: not a response yet
        @htx  : push S
        @hrx  : pull R1                 ; extra bytes
        tst   R1, R1
        jz    ce
ex:     li    S, #255
        call  xb
        @htx  : push S
        add   R1, #-1
        jnz   ex
ce:     @hrx  : pull R0                 ; keep CS
        tst   R0, R0
        jz    ok
        @htx  : evt #1
        jmp   idle
r1n:    add   R1, #-1
        jnz   r1
        @hrx  : pull R0
        @hrx  : pull R0
        @htx  : evt #2
        jmp   rel
rd:     @hrx  : pull R1
        @hrx  : pullh R1
        li    R2, #lo(WAITN)
        lih   R2, #hi(WAITN)
wt:     li    S, #255
        call  xb
        cmp   S, #255
        jnz   tok
        add   R2, #-1
        jnz   wt
tmo:    @htx  : evt #3
        jmp   rel
tok:    cmp   S, #254
        jz    data
        @htx  : push S
        @htx  : evt #5
        jmp   rel
data:   li    R0, #0
        wcfg  LFSR_HI, R0
        wcfg  LFSR_LO, R0
rl:     li    S, #255
        call  xb
        @htx  : push S
        add   R1, #-1
        jnz   rl
        li    S, #255
        call  xb
        li    S, #255
        call  xb                        ; the CRC bytes: residue 0
        rcfg  R0, LFSR_HI
        tst   R0, R0
        jz    ok
        @htx  : evt #4
        jmp   rel
ok:     @htx  : evt #1
rel:    p1 <- 1
        li    S, #255
        call  xb
        jmp   idle
wr:     @hrx  : pull R1
        @hrx  : pullh R1
        li    S, #255
        call  xb                        ; gap before the token
        li    S, #254
        call  xb
        li    R0, #0
        wcfg  LFSR_HI, R0
        wcfg  LFSR_LO, R0
wl:     @hrx  : pull S
        call  wb
        add   R1, #-1
        jnz   wl
        li    R0, #0x6F
        wcfg  SHCFG, R0                 ; 16 bits for the CRC
        rcfg  S, LFSR_HI
        call  wb
        li    R0, #0x67
        wcfg  SHCFG, R0
        li    S, #255
        call  xb                        ; data response xxx0sss1
        li    R0, #31
        and   R0, S
        cmp   R0, #5
        jz    busy
        @htx  : push S
        @htx  : evt #6
        jmp   rel
busy:   li    R0, #BUSYN
bz0:    li    R2, #lo(WAITN)
        lih   R2, #hi(WAITN)
bz:     li    S, #255
        call  xb
        cmp   S, #255
        jz    ok
        add   R2, #-1
        jnz   bz
        add   R0, #-1
        jnz   bz0
        jmp   tmo
xb:     tsync                           ; one byte out and in
        loop {
          @tick : p0 <- 0, p2 <- d
          @tock : p0 <- 1, shin
        }
        @tick : p0 <- 0
        ret
wb:     tsync                           ; one word out only: the sent bits step the CRC
        loop {
          @tick : p0 <- 0, p2 <- out
          @tock : p0 <- 1
        }
        @tock : p0 <- 1
        @tick : p0 <- 0
        ret
