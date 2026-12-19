; swim.s - SWIM host (the single-wire debug link of the STM8): entry sequence, sync pulse, bits, parity, ACK / NACK
;          with resend (f11_design.md)
; words: 151 | bit = 22 SWIM clocks of 8 MHz (HS = 1: 10) | max: 364 kbit/s on the wire, HS = 1 800 kbit/s | engines: 1
; pins: p0 = SWIM (uio[4]), open drain with a pull-up | mem: none
; host: record [ns, ns bytes, nr]: ns frames to send (1..255; the first is the 3-bit command, the others 8 bits; the
;       chip adds header and parity), then nr bytes to receive (0..255). [0, 8]: entry sequence; [0, 0]:
;       communication reset (SWIM low ACTUS, then the target's sync pulse: no pulses).
;       SRST / ROTF / WOTF records: host/f11_layers.py swim_*
; chip -> host: transfer: the nr bytes, then evt 1; evt 2 = NACKed more than NRETRY times in the record, evt 3 = no
;       answer in TOUS (or the line stuck low inside a frame), evt 5 = a reply frame without its header bit; after
;       2 / 3 / 5 the rest of the record is dropped and the target may be mid-command or resending: send [0, 0] first. evt 4 = parity error in a reply (NACKed, the target resends).
;       entry and reset: sync pulse low time as two bytes, 65535 - clocks (low byte first), then evt 1; no pulse: evt 3
; wire: '1' = low 2 SWIM clocks, '0' = low 20 (HS: 8), MSB first; a reply bit is sampled 11 (HS: 5) SWIM clocks after
;       its falling edge, each bit resynchronised; ACK = '1', NACK = '0'
; entry: SWIM low ACTUS, 4 periods of 1 kHz, 4 of 2 kHz, release, measure the target's sync pulse (128 SWIM clocks)
; reset: low ACTUS (>= 128 SWIM clocks = 16 us at 8 MHz), release, measure the sync pulse the same way
; limits: one speed per build (reload after setting the target's HS bit); a record's bytes must be queued ahead of the
;         wire (a late byte only delays); the clock of the entry sequence is CLK_HZ

.equ CLK_HZ, 50000000
.equ HS,     0
.equ NRETRY, 4                  ; NACKs tolerated per record (0..255)
.equ TOUS,   1000               ; reply timeout, us
.equ ACTUS,  20                 ; activation low time, us
.equ H1US,   500                ; half period of the 1 kHz pulses, us (the 2 kHz ones: half of it)
.equ MHZ,    CLK_HZ / 1000000
.equ NSW,    22 - 12 * HS       ; SWIM clocks per bit
.equ BIT,    CLK_HZ * NSW / 8000000
.equ FRAC,   (CLK_HZ / 1000 * NSW / 8 % 1000) * 256 / 1000
.equ EARLY,  CLK_HZ / 4000000                           ; '1' low time, clk
.equ LATE,   CLK_HZ * (20 - 12 * HS) / 8000000          ; '0' low time
.equ SMP,    CLK_HZ * (11 - 6 * HS) / 8000000 - 3       ; reply sample after the edge is seen
.equ RXP,    2 * BIT
.equ CE,     BIT - EARLY
.equ CL,     BIT - LATE
.equ CS,     RXP - SMP
.equ GAPA,   LATE - SMP - 12                            ; reply sample -> our ACK
.equ TOV,    TOUS * MHZ
.equ H1,     H1US * MHZ
.equ ACT,    ACTUS * MHZ
.assert (BIT - LATE >= 10) & (LATE - EARLY >= 34), "clk too slow: at least 40 MHz, HS = 1 46 MHz"
.assert (CS <= 255) & (BIT <= 255), "clk too fast"
.assert (TOV >= 256) & (TOV <= 65535) & (H1 <= 65535) & (ACT <= 65535), "times"
.assert NRETRY <= 255, "NRETRY"
.assert ACTUS >= 18, "the communication reset needs 128 SWIM clocks low"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.pad uio4, p0, od
.init
        p0 <- z
        li    R0, #8 + 4                ; BIND01: p0 = uio_in[4]
        wcfg  BIND01, R0
        li    R0, #0
        wcfg  TAPCFG, R0                ; q = even parity
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x1A0C               ; CC0: tick, abort (a timeout)
        wcfg  CC0, R0
        li    R0, #tmo
        wcfg  WV0, R0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R1                 ; frames to send
        tst   R1, R1
        jnz   xfer
        jmp   entry
xfer:   lih   R1, #NRETRY               ; R1 = NACK budget | frames left
        li    R0, #2                    ; the command: 3 bits, MSB first
        wcfg  SHCFG, R0
        @hrx  : pull R2
send:   li    R0, #BIT - 1
        mov   P, R0
        li    R0, #CL
        mov   C, R0
        mov   S, R2
        tsync
        li    R0, #CE
        @tick : p0 <- 0                 ; header '0'
bit:    @tock : p0 <- 1                 ; late release (the header's, or a '0' before)
        .deadline BIT - LATE - 1
        mov   C, R0
        @tick : p0 <- 0
        .deadline EARLY - 1
        @tock : p0 <- out               ; a '1' is released here
        .deadline LATE - EARLY - 1
        li    R0, #CL
        mov   C, R0
        li    R0, #CE
        jw    bit
        @tock : p0 <- 1
        .deadline BIT - LATE - 1
        mov   C, R0
        @tick : p0 <- 0
        .deadline EARLY - 1
        @tock : p0 <- q                 ; parity
        .deadline LATE - EARLY - 1
        li    R0, #CL
        mov   C, R0
        li    R0, #lo(RXP - 1)
        lih   R0, #hi(RXP - 1)
        mov   P, R0
        li    R0, #lo(TOV)
        lih   R0, #hi(TOV)
        @tock : p0 <- 1                 ; the wire is the target's
        tset  R0
        li    R0, #CS
        mov   C, R0
        watch #1
        @fall p0 : tsync
        watch #0
        @tock : jlo p0, nack
        li    R0, #7
        wcfg  SHCFG, R0                 ; 8-bit frames from here
        add   R1, #-1
        li    R0, #255
        and   R0, R1
        jz    rphase
        @hrx  : pull R2
        jmp   send
nack:   li    R0, #0
        lih   R0, #255
        add   R1, R0                    ; one NACK less; no carry: none was left
        jc    send
        @htx  : evt #2
drain:  li    R0, #255
        and   R1, R0                    ; bytes of the record not yet read
        jz    idle
dl:     @hrx  : pull R0
        add   R1, #-1
        jnz   dl
        jmp   idle
rphase: @hrx  : pull R2                 ; bytes to receive; R0 = 0, P and C are the reply timing
        tst   R2, R2
        jz    done
rb:     lih   R0, #hi(TOV)
        tset  R0
        watch #1
        @fall p0 : tsync                ; header
        @tock : jlo p0, hbad
rbit:   @fall p0 : tsync
        .deadline SMP - 1
        @tock : shin
        jw    rbit
        @fall p0 : tsync
        @tock : smp
        watch #0
        jpar  perr
        @htx  : push S
        li    R0, #EARLY                ; ACK: a '1'
        mov   C, R0
        li    R0, #GAPA + EARLY
        tset  R0
        @tock : p0 <- 0
        .deadline EARLY - 1
        @tick : p0 <- 1
        li    R0, #CS
        mov   C, R0
        li    R0, #0
        add   R2, #-1
        jnz   rb
done:   @htx  : evt #1
        jmp   idle
perr:   li    R0, #LATE                 ; NACK: a '0'; the same byte comes again
        mov   C, R0
        li    R0, #GAPA + LATE
        tset  R0
        @tock : p0 <- 0
        .deadline EARLY - 1
        @tick : p0 <- 1
        @htx  : evt #4
        li    R0, #CS
        mov   C, R0
        li    R0, #0
        lih   R0, #255
        add   R1, R0
        li    R0, #0
        jc    rb
        @htx  : evt #2
        jmp   idle
tmo:    watch #0
        p0 <- 1
        @htx  : evt #3
        jmp   drain
hbad:   watch #0
        @htx  : evt #5
        jmp   drain
entry:  @hrx  : pull R1                 ; 8 pulses (entry) or 0 (communication reset)
        li    R0, #lo(ACT)
        lih   R0, #hi(ACT)
        tset  R0
        p0 <- 0
        @tick : nop
        tst   R1, R1
        jz    sync
        li    R2, #lo(H1)
        lih   R2, #hi(H1)
pulse:  tset  R2
        p0 <- 1
        @tick : p0 <- 0
        tset  R2
        @tick : nop
        add   R1, #-1
        cmp   R1, #4
        jnz   same
        shr   R2, R2                    ; 1 kHz -> 2 kHz
same:   tst   R1, R1
        jnz   pulse
sync:   li    R0, #0
        add   R0, #-1
        mov   P, R0                     ; the timer measures the sync pulse
        li    R0, #lo(TOV)
        lih   R0, #hi(TOV)
        p0 <- 1
        tset  R0
        watch #1
        @fall p0 : tsync
        @rise p0 : mov R0, T
        watch #0
        @htx  : push R0
        @htx  : pushh R0
        @htx  : evt #1
        jmp   idle
