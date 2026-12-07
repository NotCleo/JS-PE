; j1850_pwm.s - SAE J1850 PWM node, 41.6 kbit/s: transmit with arbitration, receive, break, in-frame response
; words: 150 (transmit 72, receive 78) | engines: 2 (0 = transmit, 1 = receive; default slot map) | fixed protocol rate, clk 50 MHz
; pins: TXD uo_out[6] (high = drive the bus active; low after reset = passive), RXD ui_in[RPIN] (high = active).
;       The differential bus transceiver is external.
; mem: none. Owns the shared LFSR and flags G5..G7.
; symbols (us): bit period 24, active 8 = 1, 16 = 0; SOF 32 active of 48; end of data 48 from the last bit's
;       rise, end of frame 72, inter-frame space 96; break 40 active.
; TX host: [n] [B1..Bn] = frame of n bytes, 1..127, CRC byte last (appended by the host: host/f11_layers.py);
;       [0] = break; [0x80 | n] [B1..Bn] = in-frame response of n bytes (1..63) after the next end of data. Queue
;       it while the frame it answers is still running. Events: 1 sent, 2 arbitration lost, 3 bit error (own
;       pulse not on RXD), 4 a byte was late (frame cut off), 5 response dropped (nothing to answer: below). After
;       2..5 the rest of the command is read and dropped.
; RX host: every frame on the bus, own ones too: its bytes (CRC byte included), then evt 1 (CRC good) or 2 (bad).
;       evt 4 after that: in-frame response follows, then its bytes and one more evt 1 / 2 (a CRC over the
;       response: only meaningful if the response carries one). evt 3 bad SOF or not a whole byte, evt 7 break.
;       After 3 or 7 it waits for 96 us of passive bus.
;       A response command holds the transmitter until the next end of data (or receive error); queued less than 2 us
;       (derived) before it, it waits for the one after. Dropped (evt 5), nothing driven: the frame's CRC is bad; it
;       ends in a bad symbol or break; the end of data closes a response (J1850 has no second window); the host left
;       the receive FIFO full at one of the frame's bytes. A command that arrives after its frame's window and with
;       no response following stays queued for the next frame. A receive FIFO the host leaves full stalls the
;       receiver (the window is raised before the CRC event, so a response is not delayed by it).
; rx: bit = bus level 12 us after the rise; SOF 28..36 us.
; limits: no retransmission, no arbitration retry between responders; a frame queued when another node's SOF is
;       already on the bus waits for the next idle; transceiver delay TXD -> RXD up to 3.75 us passes, 4 fails (a
;       '1' is checked 4 us after its release); a response starts 47.9..48.0 us after the last bit's rise.
; bound: no deadline needed: the guards are >= 4 us = 200 clk apart

.equ CLK_HZ, 50000000
.equ US,     CLK_HZ / 1000000
.equ BITT,   24 * US
.equ T4,     4 * US
.equ T12,    12 * US
.equ T16,    16 * US
.equ T24,    24 * US
.equ T28,    28 * US
.equ T32,    32 * US
.equ T36,    36 * US
.equ T40,    40 * US
.equ T96,    96 * US
.equ C8,     BITT - 1 - 8 * US          ; tock 8 us after tsync
.equ IFRD,   41 * US / 4                ; end-of-data flag (36 us) -> response 48 us after the last rise
.assert (US * 1000000 == CLK_HZ) & (T96 <= 65535), "CLK_HZ: whole MHz, below 682 MHz"

.equ RPIN,   6
.equ G_EOD,  5                  ; response window open
.equ G_OK,   6                  ; CRC of the last frame good
.equ G_IDLE, 7

.equ ENG_TX, 0
.equ ENG_RX, 1
.equ ORG_TX, 16
.equ ORG_RX, 104

; ---------------- transmit ----------------
.engine ENG_TX
.pad uo6, p0
.init
        li    R0, #RPIN | ((16 + G_IDLE) << 8)  ; BIND01: p0 = RXD, p1 = G_IDLE
        wcfg  BIND01, R0
        li    R0, #(16 + G_EOD) | ((16 + G_OK) << 8)    ; BIND23: p2 = G_EOD, p3 = G_OK
        wcfg  BIND23, R0
        li    R0, #0x0007               ; SHCFG: 8 bits, MSB first
        wcfg  SHCFG, R0
        li    R0, #0x0EC4               ; CC1: rise p0 | tick
        wcfg  CC1, R0
        li    R0, #BITT - 1
        mov   P, R0
        li    R1, #T4
        li    R2, #C8
        p0 <- 0
.entry tidle
.code
.org ORG_TX
tidle:  @hrx  : pull R0
        cmp   R0, #0x80
        jc    ifr
        cmp   R0, #0
        jnz   widle
        li    S, #T40                   ; break
        p0 <- 1
        tset  S
        @tick : p0 <- 0
        evt   #1
        jmp   tidle
widle:  jhi   p1, go                    ; bus idle (inter-frame space over)
        @rise p1 : nop
        jmp   widle
go:     li    S, #T32
        p0 <- 1                         ; start of frame
        tset  S
        wrst
        @tick : p0 <- 0
        li    S, #T16
        tset  S
        jmp   next
ifr:    li    S, #64
        tset  S
        @tick : nop                     ; one waiting clock: forget an older window's edge
        @rise p2 : nop                  ; the next end-of-data window
        li    S, #IFRD
        tset  S
        li    S, #0x3F
        and   R0, S
        wrst
        jhi   p3, next
        evt   #5
        jmp   drop
next:   jw    have
        add   R0, #-1
        jnc   done
        jrx   load
        add   R0, #1
        evt   #4
        jmp   drop
load:   pull  S
have:   p3 <- out                       ; this bit
        mov   C, R2
        @c1   : p0 <- 1                 ; our time, or another node starts the bit
        tsync
        jnb   zero
        @tock : jlo p0, berr
        p0 <- 0                         ; 8 us: 1
        sub   C, R1
        @tock : jhi p0, lost            ; 12 us: another node sends a 0
        jmp   next
zero:   sub   C, R1
        sub   C, R1
        @tock : jlo p0, berr
        p0 <- 0                         ; 16 us: 0
        jmp   next
done:   evt   #1
        jmp   tidle
lost:   evt   #2
drop:   add   R0, #-1
        jc    dpull
        jmp   tidle
dpull:  @hrx  : pull S
        jmp   drop
berr:   p0 <- 0
        evt   #3
        jmp   drop

; ---------------- receive ----------------
.engine ENG_RX
.init
        li    R0, #RPIN                 ; BIND01: p0 = RXD
        wcfg  BIND01, R0
        li    R0, #0x0087               ; SHCFG: 8 bits, MSB first, input p0 inverted
        wcfg  SHCFG, R0
        li    R0, #0x0008               ; TAPCFG: CRC step
        wcfg  TAPCFG, R0
        li    R0, #0x0DC0               ; CC0: ~p0 | tick
        wcfg  CC0, R0
        li    R0, #0x0EC4               ; CC1: rise p0 | tick
        wcfg  CC1, R0
        li    R0, #0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        wcfg  LFCFG, R0
        li    R0, #0x1D00               ; CRC-8 in LFSR[31:24]
        wcfg  POLY_HI, R0
        li    R1, #T12
        li    R2, #T24
.entry quiet
.code
.org ORG_RX
err:    sclr  #G_OK                     ; broken frame: a pending response is dropped (evt 5)
        sset  #G_EOD
        sclr  #G_EOD
quiet:  li    R0, #T96
        tset  R0
        @c1   : jlo p0, free            ; 96 us passive
        @c0   : nop
        jmp   quiet
free:   sset  #G_IDLE
        @rise p0 : sclr #G_IDLE
sof:    li    R0, #T36
        tset  R0
        @c0   : jhi p0, rbrk
        mov   R0, T
        li    S, #T36 - T28 + 1
        cmp   R0, S
        jc    bad
        li    S, #0xFF00                ; CRC preset
        wcfg  LFSR_HI, S
        mov   C, R2                     ; C = R1: this frame takes no response
        wrst
        tset  R2                        ; the first bit rises 16 us after the SOF falls
bits:   @c1   : jlo p0, eod
        mov   R0, T
        cmp   R0, #0
        jz    rbrk                      ; no rise: still active since the last one
        tset  R1
first:  @tick : shin                    ; 12 us after the rise
        jw    nxt
        jtx   put
        mov   C, R1                     ; the host is a FIFO behind: too late to answer this frame
put:    @htx  : push S
nxt:    tset  R2
        jmp   bits
bad:    @htx  : evt #3
        jmp   err
rbrk:   @htx  : evt #7
        @c0   : nop
        jmp   err
eod:    jw    bad
        sclr  #G_OK
        rcfg  S, LFSR_HI
        li    R0, #0xC400               ; residue over data + CRC
        xor   S, R0                     ; S = 0: CRC good
        jnz   window
        cmp   C, R1
        jz    window                    ; this ends a response (or a byte was late): nothing to answer
        sset  #G_OK
window: sset  #G_EOD                    ; before the event: a full FIFO must not delay the window
        li    R0, #T36
        tset  R0
        cmp   S, #0
        jz    good
        @htx  : evt #2
        jmp   ewait
good:   @htx  : evt #1
ewait:  @c1   : jlo p0, eof
        tset  R1                        ; in-frame response: its first bit
        sclr  #G_EOD
        li    S, #0xFF00
        wcfg  LFSR_HI, S
        mov   C, R1
        @htx  : evt #4
        jmp   first
eof:    sclr  #G_EOD
        li    R0, #T24
        tset  R0
        @c1   : jhi p0, early_sof
        jmp   free
early_sof:
        jmp   sof                       ; a new frame inside the inter-frame space
