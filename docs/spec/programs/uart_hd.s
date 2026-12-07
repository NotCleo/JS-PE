; uart_hd.s - half-duplex single-wire UART with echo check: open drain, or push-pull while sending and released
;             otherwise (SDI-12) (uart_options_design.md)
; words: 55 (8N1), 66 (SDI-12 preset), 66 (UPDI preset) | clk/bit: BIT | max: 1.25 Mbaud (BIT >= 40, ISS) | engines: 1
; pins: p0 = the wire (uio[4]; PIN2 = 1: uio[7]), od with a pull-up (OD = 1) or push-pull / z (OD = 0) | mem: none
; options: DBITS 5..8, PARITY 0/1/2, INV (inverted wire), OD, MARKB (bit times of driven idle before the first
;          character of a frame, >= 1), BAUD (prescale as uart_tx), PIN2, STOP2 (two stop bits sent), BRKU (break unit)
; host: per frame BRK (break length in units of BRKU bit times, 0 = none), n (0..255), n bytes (DBITS < 8: upper bits 0).
;       evt 6 when the frame is out and the wire released; evt 5 collision: an echoed data or parity bit differs from
;       the sent one, or the wire is low at the middle of a stop bit; the wire is released, the rest of the frame is
;       read and dropped. Otherwise every character on the wire is received: byte [evt 2 parity] [evt 1 framing]
;       (a break: 0x00 + evt 1). Own frames are not returned
; turnaround: a queued frame starts only between characters (a command that meets a start bit waits for that
;       character); the wire is released at the end of the last stop bit
; presets: SDI-12 BAUD=1200 DBITS=7 PARITY=1 INV=1 OD=0 MARKB=10 (recorder: BRK 15 = 12.5 ms; sensor: BRK 0;
;          the marking is 8.33 ms; host/uart_layers.py sdi_command / sdi_reply)
;          UPDI programmer PARITY=1 STOP2=1 (225 kbaud: BRKU=22, BRK 252 = 24.6 ms; 115.2 kbaud: BRKU=12, BRK 237 =
;          24.7 ms; f11_layers updi_defs picks BRKU);
;          target emulator the same plus PIN2=1 or its own chip (host/f11_layers.py updi_*, UpdiTarget)
; bound: the echo needs the pad round trip inside half a bit

.equ CLK_HZ, 50000000
.equ BAUD,   115200
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ INV,    0
.equ OD,     1
.equ DBITS,  8
.equ PARITY, 0                  ; 0 none, 1 even, 2 odd
.equ MARKB,  1
.equ STOP2,  0                  ; 1 = two stop bits sent (receive checks the first)
.equ BRKU,   1                  ; break unit: BRK counts of BRKU bit times (1..255)
.equ PIN2,   0                  ; 1 = the wire on uio[7] (second instance)
.assert (DBITS >= 5) & (DBITS <= 8) & (PARITY <= 2), "format"
.assert (MARKB >= 1) & (MARKB <= 255), "MARKB"
.assert (BRKU >= 1) & (BRKU <= 255), "BRKU"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.if PIN2
.equ WPIN, 7
.if OD
.if INV
.pad uio7, p0, od, inv
.else
.pad uio7, p0, od
.endif
.else
.if INV
.pad uio7, p0, inv
.else
.pad uio7, p0
.endif
.endif
.else
.equ WPIN, 4
.if OD
.if INV
.pad uio4, p0, od, inv
.else
.pad uio4, p0, od
.endif
.else
.if INV
.pad uio4, p0, inv
.else
.pad uio4, p0
.endif
.endif
.endif
.init
        p0 <- z                         ; released
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each bit
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #(DBITS - 1) | 0x10   ; SHCFG: LSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #(PARITY == 2) << 2
        wcfg  TAPCFG, R0
        li    R0, #(8 + WPIN) | (INV << 5)
        wcfg  BIND01, R0
        li    R0, #0x1A0F               ; CC0: a host byte, abort (waiting for a start edge)
        wcfg  CC0, R0
        li    R0, #tx0
        wcfg  WV0, R0
.entry idle
.code
.org ORG
idle:   watch #1
        jrx   tx0                       ; a byte that came before the watcher was on
        @fall p0 : tsync
        watch #0
rxs:    @tock : jhi p0, idle            ; glitch
        loop  { @tock : shin }
.if PARITY
        @tock : smp
.endif
        push  S
.if PARITY
        jpar  perr
.endif
stop:   @tock : jlo p0, ferr
        jmp   idle
ferr:   evt   #1
        jmp   idle
.if PARITY
perr:   evt   #2
        jmp   stop
.endif
tx0:    watch #0
        jlo   p0, late                  ; a character is starting: receive it first
        pull  R0                        ; break length
        @hrx  : pull R2                 ; byte count
        tsync
        tst   R0, R0
        jz    mark
.if BRKU > 1
        @tick : p0 <- 0                 ; break, BRK x BRKU bit times
bru:    li    R1, #BRKU - 1
brk:    @tick : nop
        add   R1, #-1
        jnz   brk
        add   R0, #-1
        jz    mark
        @tick : nop
        jmp   bru
.else
        @tick : p0 <- 0                 ; break
        add   R0, #-1
        jz    mark
brk:    @tick : nop
        add   R0, #-1
        jnz   brk
.endif
mark:   @tick : p0 <- 1                 ; driven idle
.if MARKB > 1
        li    R1, #MARKB - 1
ml:     @tick : nop
        add   R1, #-1
        jnz   ml
.endif
        tst   R2, R2
        jz    done
byte:   jrx   got                       ; the next byte is there: same bit grid
        @hrx  : nop
        tsync
got:    pull  S
        mov   R1, S                     ; kept for the echo check
        @tick : p0 <- 0                 ; start bit
        @tick : p0 <- d                 ; first data bit
        loop  {                         ; read the wire mid bit, drive the next bit
          @tock : shin
          @tick : p0 <- d
        }
.if PARITY
        @tick : p0 <- q
        @tock : smp                     ; PAR = 0 if the echo matches
        jpar  coll
.endif
        @tick : p0 <- 1                 ; stop bit
        xor   R1, S
        jnz   coll
        @tock : jlo p0, coll
.if STOP2
        @tick : nop                     ; second stop bit
.endif
        add   R2, #-1
        jnz   byte
done:   @tick : p0 <- z                 ; end of the last stop bit: released
        @htx  : evt #6
        jmp   idle
coll:   p0 <- z
        add   R2, #-1
        jz    cev
drain:  @hrx  : pull R0
        add   R2, #-1
        jnz   drain
cev:    @htx  : evt #5
        jmp   idle
late:   tsync
        jmp   rxs
