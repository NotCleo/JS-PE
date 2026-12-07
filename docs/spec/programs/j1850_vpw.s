; j1850_vpw.s - SAE J1850 VPW node, 10.4 kbit/s: transmit with arbitration, receive, break, in-frame response
; words: 171 (transmit 84, receive 87) | engines: 2 (0 = transmit, 1 = receive; default slot map) | fixed protocol rate, clk 50 MHz
; pins: TXD uo_out[6] (high = drive the bus active; low after reset = passive), RXD ui_in[RPIN] (high = active).
;       The bus transceiver is external.
; mem: none. Owns the shared LFSR and flags G4..G7.
; symbols (us): SOF 200 active; bits alternate passive / active: passive 64 = 0, 128 = 1; active 128 = 0, 64 = 1;
;       end of data 200 passive, end of frame 280, inter-frame space 300; break 300 active.
; TX host: [n] [B1..Bn] = frame of n bytes, 1..127 (response 1..63), CRC byte last (appended by the host: host/f11_layers.py);
;       [0] = break; [0x80 | n] [B1..Bn] = in-frame response of n bytes after the next end of data
;       (0xC0 | n: long normalisation bit, else short). Queue it while the frame it answers is still running.
;       Events: 1 sent, 2 arbitration lost, 3 own drive not seen on RXD, 4 a byte was late (frame cut off),
;       5 response dropped (nothing to answer: below). After 2..5 the rest of the command is read and dropped.
; RX host: every frame on the bus, own ones too: its bytes (CRC byte included), then evt 1 (CRC good) or 2 (bad).
;       evt 4 after that: in-frame response follows (evt 6 first if its normalisation bit is long), then its bytes
;       and one more evt 1 / 2 (a CRC over the response: only meaningful if the response carries one).
;       evt 3 bad symbol or not a whole byte, evt 7 break. After 3 or 7 it waits for 300 us of passive bus.
;       A response command holds the transmitter until the next end of data (or receive error); queued less than 25 us
;       (derived) before it, it waits for the one after. Dropped (evt 5), nothing driven: the frame's CRC is bad; it
;       ends in a bad symbol or break; the end of data closes a response (J1850 has no second window); the host left
;       the receive FIFO full at one of the frame's bytes. A command that arrives after its frame's window and with
;       no response following stays queued for the next frame. A receive FIFO the host leaves full stalls the
;       receiver (the window is raised before the CRC event, so a response is not delayed by it).
; rx: pulse width in 5.12 us steps: < 34 us bad, <= 97 us short, up to 179 us long; SOF 164..239 us.
; TDEL: us from TXD to RXD of the transceiver, taken off every passive pulse sent. With TDEL = that delay the node
;       passes transmit, echo and arbitration up to 30 us, not at 32 (ISS).
; limits: no retransmission, no arbitration retry between responders, frame length not limited on the chip; a
;       frame queued when another node's SOF is already on the bus waits for the next idle (it does not join);
;       a response starts about 200 us after the last edge (203.8..203.9 measured at 50 MHz).
; bound: no deadline needed: edges are >= 34 us = 1700 clk apart

.equ CLK_HZ, 50000000
.equ PRE,    1                  ; transmit timer prescale 0 or 1 (tests at CLK_HZ 6250000 use 0); receive: x16
.equ TDEL,   0
.equ KS,     CLK_HZ / 1000
.equ TD,     1000 << (4 * PRE)          ; transmit steps = KS * us / TD
.equ RD,     1000 << (4 * PRE + 4)      ; receive steps  = KS * us / RD
.equ SHORT,  KS * 64 / TD
.equ LONG,   KS * 128 / TD
.equ PSHORT, KS * (64 - TDEL) / TD
.equ PLONG,  KS * (128 - TDEL) / TD
.equ SOFT,   KS * 200 / TD
.equ BRKT,   KS * 300 / TD
.equ MARG,   KS * 32 / TD
.equ IFRD,   KS * 17 / TD               ; end-of-data flag (179..185 us) -> response at about 200 us
.equ NOISE,  KS * 34 / RD
.equ T96,    KS * 97 / RD
.equ LIM,    KS * 180 / RD              ; passive this long = end of data, active this long = break
.equ SOFMIN, KS * 164 / RD
.equ LSOF,   KS * 240 / RD
.equ EOFT,   KS * 281 / RD
.equ IFST,   KS * 301 / RD
.assert (LIM - NOISE > 0) & (IFST <= 255) & (BRKT <= 65535) & (MARG <= 511), "timer range"

.equ RPIN,   6
.equ G_BIT,  4                  ; receive: the decoded bit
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
        li    R0, #PRE << 8
        wcfg  TCFG, R0
        li    R0, #0x0DC0               ; CC0: ~p0 | tick
        wcfg  CC0, R0
        li    R0, #0x0EC0               ; CC1: p0 | tick
        wcfg  CC1, R0
        li    R1, #PSHORT               ; passive widths
        li    R2, #PLONG
        li    R0, #SHORT                ; active widths
        mov   P, R0
        li    R0, #LONG
        mov   C, R0
        li    R0, #MARG
        mov   L, R0
        p0 <- 0
.entry tidle
.code
.org ORG_TX
tidle:  @hrx  : pull R0
        cmp   R0, #0x80
        jc    ifr
        cmp   R0, #0
        jnz   widle
        li    S, #BRKT                  ; break
        p0 <- 1
        tset  S
        @tick : p0 <- 0
        evt   #1
        jmp   tidle
widle:  jhi   p1, go                    ; bus idle (inter-frame space over)
        @rise p1 : nop
        jmp   widle
go:     li    S, #SOFT
        p0 <- 1                         ; start of frame
        tset  S
        jmp   active
ifr:    li    S, #64
        tset  S
        @tick : nop                     ; one waiting clock: forget an older window's edge
        @rise p2 : nop                  ; the next end-of-data window
        li    S, #IFRD
        tset  S
        @tick : nop
        jhi   p3, respond
        li    S, #0x3F                  ; CRC bad: drive nothing
        and   R0, S
        evt   #5
        jmp   drop
respond:
        li    S, #0x40
        tst   R0, S
        p0 <- 1                         ; normalisation bit
        tset  P
        jz    ifr2
        tset  C
ifr2:   li    S, #0x3F
        and   R0, S
active: wrst
aloop:  jw    have                      ; prepare the next passive bit while our active pulse runs
        add   R0, #-1
        jnc   last
        jrx   load
        add   R0, #1
        @tick : p0 <- 0
        evt   #4
        jmp   drop
load:   pull  S
have:   p3 <- out                       ; passive bit
        @tick : jlo p0, berr            ; our own pulse must be on the bus
        p0 <- 0
        tset  L
        @c0   : jhi p0, lost            ; still active after the margin: somebody sends a longer pulse
        jb    plong
        tset  R1
        jmp   pw
plong:  tset  R2
pw:     p3 <- out                       ; active bit
        @c1   : jhi p0, early           ; another node ends the passive pulse, or our time
drv:    p0 <- 1
        jb    ashort
        tset  C
        jmp   aloop
ashort: tset  P
        jmp   aloop
last:   @tick : jlo p0, berr
        p0 <- 0
        tset  L
        @c0   : jhi p0, lost
        evt   #1
        jmp   tidle
early:  cmp   L, T
        jc    drv                       ; within the margin: follow the other node's edge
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
        li    R0, #16 + G_BIT           ; BIND23: p2 = G_BIT
        wcfg  BIND23, R0
        li    R0, #0x0047               ; SHCFG: 8 bits, MSB first, input p2
        wcfg  SHCFG, R0
        li    R0, #0x0008               ; TAPCFG: CRC step
        wcfg  TAPCFG, R0
        li    R0, #(PRE + 1) << 8
        wcfg  TCFG, R0
        li    R0, #0x0EC0               ; CC0: p0 | tick
        wcfg  CC0, R0
        li    R0, #0x0DC0               ; CC1: ~p0 | tick
        wcfg  CC1, R0
        li    R0, #0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        wcfg  LFCFG, R0
        li    R0, #0x1D00               ; CRC-8 in LFSR[31:24]
        wcfg  POLY_HI, R0
        li    R1, #LIM
        li    R2, #0xFF00               ; CRC preset
.entry quiet
.code
.org ORG_RX
err:    sclr  #G_OK                     ; broken frame: a pending response is dropped (evt 5)
        sset  #G_EOD
        sclr  #G_EOD
quiet:  li    R0, #IFST
        tset  R0
        @c0   : jlo p0, free            ; 300 us passive
        @c1   : nop
        jmp   quiet
free:   sset  #G_IDLE
        @c0   : sclr #G_IDLE            ; the bus goes active
sof:    li    R0, #LSOF
        tset  R0
        @c1   : jhi p0, rbrk
        mov   R0, T
        cmp   R0, #LSOF - SOFMIN
        jc    bad
        wcfg  LFSR_HI, R2
        mov   C, R2                     ; C = R1: this frame takes no response
        wrst
pas:    tset  R1
        @c0   : jlo p0, eod
        mov   R0, T
        cmp   R0, #LIM - NOISE
        jc    bad
        cmp   R0, #LIM - T96
        jc    p_0
        sset  #G_BIT                    ; long passive = 1
        jmp   psh
p_0:    sclr  #G_BIT
psh:    shin                            ; a byte never ends on a passive pulse
        tset  R1
        @c1   : jhi p0, rbrk
        mov   R0, T
        cmp   R0, #LIM - NOISE
        jc    bad
        cmp   R0, #LIM - T96
        jc    a_1
        sclr  #G_BIT                    ; long active = 0
        jmp   ash
a_1:    sset  #G_BIT
ash:    shin
        jw    pas
        jtx   put
        mov   C, R1                     ; the host is a FIFO behind: too late to answer this frame
put:    @htx  : push S
        jmp   pas
bad:    @htx  : evt #3
        jmp   err
rbrk:   @htx  : evt #7
        @c1   : nop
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
        li    R0, #EOFT - LIM
        tset  R0
        cmp   S, #0
        jz    good
        @htx  : evt #2
        jmp   ewait
good:   @htx  : evt #1
ewait:  @c0   : jlo p0, eof
        tset  R1                        ; in-frame response: normalisation bit
        sclr  #G_EOD
        wcfg  LFSR_HI, R2
        mov   C, R1
        @htx  : evt #4
        @c1   : jhi p0, rbrk
        mov   R0, T
        cmp   R0, #LIM - T96
        jc    pas
        @htx  : evt #6
        jmp   pas
eof:    sclr  #G_EOD
        li    R0, #IFST - EOFT
        tset  R0
        @c0   : jhi p0, early_sof
        jmp   free
early_sof:
        jmp   sof                       ; a new frame inside the inter-frame space
