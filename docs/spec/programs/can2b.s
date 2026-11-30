; can2b.s - CAN 2.0A/B node: can.s plus 29-bit frames, ACK delimiter / EOF checks, overload frames (D268).
; words: see the table in PROGRAMS.md; 512-word build only | clk/bit: BIT = 100 (500 kbit/s) | pins: bus = uio[4],
; open-drain, external pull-up | engines: E_TX (ENG_TX) + E_RX (ENG_RX); SLOTS = 1 gives them all four slots

.equ BIT,    100                ; clk per bit
.equ SJW,    0                  ; clk; > 0: resynchronisation limited to SJW, 0: hard re-time on every edge
.equ TRIPLE, 0                  ; 1: three samples per data / stuff bit, majority
.equ SPP,    70 - 10 * TRIPLE   ; sample point (TRIPLE: first sample), % of the bit
.equ LISTEN, 0                  ; 1: E_RX alone, no pad
.equ FD,     0                  ; 1 (LISTEN only): receive FD frames without bit-rate switching
.equ SLOTS,  1                  ; 0: default slot map or another file's
.equ ENG_TX, 0
.equ ENG_RX, 1
.equ ORG_TX, 0                  ; below 256: `li R1, #arbend` stays one word
.equ ORG_RX, 96
.assert FD <= LISTEN, "FD is receive only: set LISTEN = 1"

.equ SPC,    (BIT * SPP) / 100  ; sample point in clk after the bit start
.equ PN,     BIT - 1            ; nominal period
.equ CN,     BIT - SPC          ; nominal tock compare
.equ LAT,    14 + 13 * (1 - SLOTS)  ; late edge: clk from the edge (at lvl) to `sub R0, T`, less 1
.equ KL,     7 + 6 * (1 - SLOTS)    ; clk from `add R0, T` to `tsync`, plus 1
.equ KE,     7 + 6 * (1 - SLOTS)    ; clk from `mov P, T` to `tsync`, plus 1
.equ ELAT,   2 + 2 * (1 - SLOTS)    ; early edge: |phase error| = T captured + ELAT
.equ EM,     6                  ; T within EM of CN: the tock itself
.equ NH0,    36 + 34 * (1 - SLOTS)
.equ NH,     (NH0 - SJW) * (SJW < NH0)  ; a late edge closer than this to the sample point does not move it
.equ TG,     2                  ; nops between triple samples
.equ SPTX,   SPC + 7 + 3 * (SJW > 0) + 14 * TRIPLE   ; E_TX sample point: after E_RX's sample of its own edge
.assert SJW < CN, "SJW must be shorter than phase segment 2"
.assert FD * TRIPLE == 0, "FD samples its last bits and CRC field once: not with TRIPLE"
.assert (BIT - SPTX >= 14) + LISTEN, "E_TX needs 14 clk between its sample point and the next bit"

.equ BUSPIN, 12                 ; bind source of the bus: uio_in[4]
.equ G_DRV,  0                  ; signal flags: E_RX requests a dominant bit
.equ G_TXA,  1                  ; E_TX is sending a frame
.equ G_IDLE, 2                  ; bus idle (E_RX)
.equ G_MAJ,  3                  ; TRIPLE: voted bit, E_RX's shifter input
.equ G_C21,  4                  ; FD: more than 16 data bytes (CRC-21)
.equ EV_OK, 1
.equ EV_CRC, 2
.equ EV_STUFF, 3
.equ EV_FORM, 4
.equ EV_OVLD, 5
.equ EV_FD, 6                   ; FD frame received, CRC not checked on chip
.equ EV_BRS, 7                  ; FD frame with bit-rate switching: abandoned
.equ EV_SENT, 1                 ; TX stream events
.equ EV_LOST, 2
.equ EV_BITERR, 3
.equ EV_ACKERR, 4
.equ HSYNC,  0x0800             ; TCFG: hard sync on the falling edge of p0

.if SLOTS
.if LISTEN
.slots ENG_RX, ENG_RX ^ 1, ENG_RX, ENG_RX ^ 1
.else
.slots ENG_TX, ENG_RX, ENG_TX, ENG_RX
.endif
.endif

; ---------------- receiver ----------------
.engine ENG_RX
.init
        li    R0, #PN
        mov   P, R0
        li    R0, #CN
        mov   C, R0
        li    R0, #HSYNC
        wcfg  TCFG, R0
.if LISTEN
        li    R0, #BUSPIN | ((16 + G_C21) << 8)  ; p0 = bus, p1 = G_C21
.else
        li    R0, #BUSPIN | ((16 + G_TXA) << 8)  ; p0 = bus, p1 = G_TXA
.endif
        wcfg  BIND01, R0
        li    R0, #(16 + G_MAJ) | (24 << 8)      ; p2 = G_MAJ, p3 = 0 (stuff booking, no pad)
        wcfg  BIND23, R0
        li    R0, #0x000F | (TRIPLE << 6)        ; SHCFG: 16 bits, MSB first, input p0 (TRIPLE: p2)
        wcfg  SHCFG, R0
        li    R0, #0x005A               ; TAPCFG: ALT = stuff bit, LFSR step on, run limit 5
        wcfg  TAPCFG, R0
        li    R0, #0
        wcfg  POLY_LO, R0
        wcfg  LFSR_LO, R0
        wcfg  LFCFG, R0                 ; left form
        li    R0, #0x4599 << 1
        wcfg  POLY_HI, R0               ; CRC-15 in LFSR[31:17]
        li    R0, #0x0ED8               ; CC0: fall p0 | tock (intermission bit 3)
        wcfg  CC0, R0
.if SJW
        li    R0, #0x0DD0               ; CC1: ~p0 | tock (edge watch after a recessive sample)
        wcfg  CC1, R0
.endif
        li    S, #0
        tsync
.entry idle
.code
.org ORG_RX
idle:
.if SJW
        li    R0, #HSYNC
        wcfg  TCFG, R0
.endif
idr:    li    R1, #11                   ; bus integration: recessive samples until idle
idl:    @tock : jlo p0, idr
        add   R1, #-1
        jnz   idl
free:   sset  #G_IDLE
        @fall p0 : sclr #G_IDLE         ; SOF edge (it also re-times the timer)
sof:    wrst
        li    R0, #0
        wcfg  LFSR_HI, R0
.if SJW
        wcfg  TCFG, R0                  ; no hard sync inside the frame
.endif
.if TRIPLE
        sclr  #G_MAJ
.endif
        @tock : jhi p0, glitch          ; recessive at the sample point
        smp                             ; SOF: booked for stuffing, not shifted
        li    R1, #11
        call  rbits                     ; ID (base)
        pushh S
        push  S
        li    R1, #2
        call  rbits                     ; RTR / SRR, IDE
        li    R0, #1
        tst   R0, S
        jnz   ext
.if FD
        li    R1, #1
        call  rbits                     ; r0 / FDF
        li    R0, #1
        tst   R0, S
        jz    cdlc
        jmp   fdctl
cdlc:   li    R1, #4
        call  rbits                     ; DLC
.else
        li    R1, #5
        call  rbits                     ; r0 DLC
.endif
        jmp   dlc
glitch:
.if SJW
        li    R0, #HSYNC
        wcfg  TCFG, R0
.endif
        jmp   free
ext:    li    R1, #5
        call  rbits                     ; ID17..13
        push  S                         ; ID18 SRR IDE ID17..13
        li    R1, #8
        call  rbits
        push  S                         ; ID12..5
.if FD
        li    R1, #7
        call  rbits                     ; ID4..0 RTR FDF
        li    R0, #1
        tst   R0, S
        jz    cext
        jmp   fdext
cext:   li    R1, #1
        call  rbits                     ; r0
.else
        li    R1, #8
        call  rbits                     ; ID4..0 RTR r1 r0
.endif
        push  S
        li    R1, #4
        call  rbits                     ; DLC
dlc:    push  S                         ; x RTR x x DLC3..0
        li    R2, #15
        and   R2, S
        cmp   R2, #9
        jnc   rtr
        li    R2, #8                    ; DLC 9..15 = 8 bytes
rtr:    li    R0, #0x40
        tst   R0, S
        jz    data
        li    R2, #0                    ; remote frame: no data field
data:   add   R2, #-1
        jnc   crc
dbyte:  li    R1, #8
        call  rbits
        push  S
        add   R2, #-1
        jc    dbyte                     ; carry: R2 was not yet 0
crc:    li    R1, #15
        call  rbits                     ; CRC sequence (and a stuff bit after it)
        rcfg  R0, LFSR_HI
        add   R0, #0
        jnz   crcerr
        @tock : jlo p0, ferr            ; CRC delimiter
.if LISTEN
        @tock : nop                     ; ACK slot
.else
        jhi   p1, own                   ; own frame: no ACK
        @tick : sset #G_DRV             ; ACK slot
        @tick : sclr #G_DRV             ; ACK delimiter
        jmp   ackd
own:    @tock : nop
.endif
ackd:   @tock : jlo p0, ferr            ; ACK delimiter
        li    R1, #6
eof:    @tock : jlo p0, ferr            ; EOF bits 1..6
        add   R1, #-1
        jnz   eof
        evt   #EV_OK
tail:
.if SJW
        li    R0, #HSYNC
        wcfg  TCFG, R0                  ; hard sync again from here
.endif
        @tock : jhi p0, ifs             ; EOF bit 7
.if LISTEN
        jmp   ovld
.else
        jlo   p1, ovld
        jmp   dw                        ; own frame: E_TX reports and flags it
.endif
ifs:    li    R1, #2
ifl:    @tock : jlo p0, ovld            ; intermission bits 1, 2
        add   R1, #-1
        jnz   ifl
        @c0   : jlo p0, sofj            ; bit 3: a dominant bit is SOF
        jmp   free
sofj:   jmp   sof

serr:   evt   #EV_STUFF
        jmp   errf
ferr:   evt   #EV_FORM
        jmp   errf
ovld:   evt   #EV_OVLD
        jmp   errf
crcerr: evt   #EV_CRC
.if LISTEN
errf:   jmp   idle                      ; never drives: integrate again
.else
        li    R1, #3                    ; error flag after the ACK delimiter
cw:     @tick : nop
        add   R1, #-1
        jnz   cw
errf:   li    R1, #7                    ; flag: 6 dominant bits from the next tick
ef:     @tick : sset #G_DRV
        add   R1, #-1
        jnz   ef
        sclr  #G_DRV
.if SJW
        li    R0, #HSYNC
        wcfg  TCFG, R0
.endif
dw:     @tock : jlo p0, dw              ; delimiter bit 1: first recessive
        li    R1, #6
dl:     @tock : jlo p0, ferr2           ; delimiter bits 2..7
        add   R1, #-1
        jnz   dl
        @tock : jlo p0, ovl2            ; delimiter bit 8
        jmp   ifs
ferr2:  jmp   ferr
ovl2:   jmp   ovld
.endif

.if SJW
; ---- falling edge after a recessive sample: one resynchronisation (timer restarted on the moved grid), then
; the sample. RUN = 5 tells a stuff bit from a data bit.
edge:   mov   R0, T
        cmp   R0, #CN - EM
        jnc   early                     ; after the sample point: the next bit starts early
        cmp   R0, #CN + NH
        jc    late
        jmp   eret                      ; at or just before the sample point: no correction
late:   mov   R0, P                     ; phase error = clk since the bit start
        sub   R0, T
        add   R0, #-LAT
        jc    lt1
        li    R0, #0
lt1:    cmp   R0, #SJW
        jnc   lt2
        li    R0, #SJW
lt2:    add   R0, #-KL
        add   R0, T                     ; new count = count + min(error, SJW) - KL
        mov   P, R0
        jmp   eset
early:  add   R0, #ELAT                 ; |phase error| = clk left to the bit start
        cmp   R0, #SJW
        jnc   er1
        li    R0, #SJW
er1:    add   R0, #KE
        mov   P, T
        sub   P, R0                     ; new count = count - min(error, SJW) - KE, modulo the bit
        jc    eset
        li    R0, #BIT
        add   P, R0
eset:   tsync
        li    R0, #PN
        mov   P, R0
eret:   jnrun edat
        jmp   ssmp
edat:   jmp   dsmp
.endif
; ---- R1 data bits with stuff bits removed. A recessive previous bit (B) selects the edge-watching wait.
rbits:
.if SJW
        jnb   dsmp
        @c1   : jlo p0, edge            ; falls through at the tock: dsmp takes its latched flag
.endif
.if TRIPLE
dsmp:   @tock : jlo p0, d0
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, d10
d11:    sset  #G_MAJ
        jmp   dsh
d10:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, d00
        jmp   d11
d0:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, d01
d00:    sclr  #G_MAJ
        jmp   dsh
d01:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, d11
        jmp   d00
dsh:    shin
.else
dsmp:   @tock : shin
.endif
rchk:   jrun  stuff
rnext:  add   R1, #-1
        jnz   rbits
        ret
stuff:
.if SJW
        jnb   ssmp
        @c1   : jlo p0, edge
.endif
.if TRIPLE
ssmp:   @tock : jlo p0, s0
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, s10
s11:    sset  #G_MAJ
        jmp   ssh
s10:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jlo   p0, s00
        jmp   s11
s0:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, s01
s00:    sclr  #G_MAJ
        jmp   ssh
s01:
.if TG > 0
        nop
.endif
.if TG > 1
        nop
.endif
        jhi   p0, s11
        jmp   s00
ssh:    p3 <- q                         ; stuff bit: booked as ~B, p3 has no pad
.else
ssmp:   @tock : p3 <- q                 ; stuff bit: booked as ~B, p3 has no pad
.endif
        jmis  serr2                     ; bus = previous bit: stuff error
        jmp   rnext
serr2:  jmp   serr

.if FD
; ---- FD frame (no bit-rate switching): control, data, fixed stuff bits; CRC and stuff count go to the host
fdext:  push  S                         ; ID5..0 RRS FDF
fdctl:  li    R1, #2
        call  rbits                     ; res BRS
        li    R0, #1
        tst   R0, S
        jnz   brs
        li    R1, #4
        call  rbits                     ; ESI DLC3..1
        @tock : shin                    ; DLC0: with no data a fixed stuff bit follows, not a dynamic one
        push  S                         ; FDF res BRS ESI DLC3..0
        li    R2, #15
        and   R2, S
        cmp   R2, #9
        jnc   fdl
        li    R0, #fdlen - 9
        add   R2, R0
        ld    R2, [R2]
fdl:    sclr  #G_C21
        cmp   R2, #17
        jnc   fdl2
        sset  #G_C21
fdl2:   add   R2, #0
        jz    fdcrc
fdd:    li    R1, #1
        call  rchk                      ; stuff bit after the previous data / DLC bit
        li    R1, #7
        call  rbits
        @tock : shin                    ; bit 0: the stuff check is made only if more data follows
        push  S
        add   R2, #-1
        jnz   fdd
fdcrc:  li    R2, #5                    ; groups of four: stuff count + 16 CRC bits, then the last CRC bit
        jlo   p1, fdg
        li    R2, #6                    ; CRC-21: one group more
fdg:    @tock : p3 <- q                 ; fixed stuff bit = ~previous
        jmis  fderr
        li    R1, #4
fdgb:   @tock : shin
        add   R1, #-1
        jnz   fdgb
        push  S                         ; new bits in 3:0
        add   R2, #-1
        jnz   fdg
        @tock : p3 <- q
        jmis  fderr
        @tock : shin
        push  S                         ; last CRC bit in 0
        @tock : jlo p0, fderr           ; CRC delimiter
        @tock : nop                     ; ACK slot
        @tock : jhi p0, fdeof           ; recessive: ACK delimiter
        @tock : jlo p0, fderr           ; second ACK bit, then the delimiter
fdeof:  li    R1, #6
fde:    @tock : jlo p0, fderr
        add   R1, #-1
        jnz   fde
        evt   #EV_FD
        jmp   tail
fderr:  jmp   ferr
brs:    evt   #EV_BRS
        jmp   idle
fdlen:  .word 12, 16, 20, 24, 32, 48, 64
.endif

.if LISTEN == 0
; ---------------- transmitter ----------------
.engine ENG_TX
.pad uio4, p0, od
.init
        li    R0, #PN
        mov   P, R0
        li    R0, #BIT - SPTX
        mov   C, R0                     ; tock SPTX clk after each bit start; no auto-sync (TCFG 0)
        li    R0, #BUSPIN | ((16 + G_DRV) << 8)   ; BIND01: p0 = bus, p1 = G_DRV
        wcfg  BIND01, R0
        li    R0, #(16 + G_IDLE) | ((16 + G_TXA) << 8)  ; BIND23: p2 = G_IDLE, p3 = G_TXA
        wcfg  BIND23, R0
        li    R0, #0x000F               ; SHCFG: 16 bits, MSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #0x0052               ; TAPCFG: ALT = stuff bit, run limit 5, no LFSR step
        wcfg  TAPCFG, R0
        li    R0, #0x18ED               ; CC0: tock & MIS, abort
        wcfg  CC0, R0
        li    R0, #mis
        wcfg  WV0, R0
        li    R0, #0x2E21               ; CC1: G_DRV | G_IDLE, call (relay; as guard @c1: bus idle)
        wcfg  CC1, R0
        li    R0, #drv
        wcfg  WV1, R0
        p0 <- 1
        li    S, #0
        tsync
        watch #2
.entry tidle
.code
.org ORG_TX
tbits:  @tick : p0 <- out               ; R1 bits from S[15], bytes reloaded from the host, stuff bits added
tsof:   jnrun tnext
        @tick : p0 <- q                 ; stuff bit
tnext:  add   R2, #-1                   ; bits left in this byte
        jnz   tcnt
        cmp   R0, #1                    ; bytes left
        jnc   tret
        @hrx  : pullh S
        add   R0, #-1
        li    R2, #8
tcnt:   add   R1, #-1
        jnz   tbits
tret:   ret

tidle:  @hrx  : pull R0                 ; NB; bit 7: 29-bit identifier
        @hrx  : pullh S                 ; B0: SOF ID10 ID9, or SOF ID28..23
        li    R2, #3
        li    R1, #14                   ; SOF + ID + RTR, + IDE: a mismatch shows at the tock
        cmp   R0, #0x80
        jnc   tstd
        add   R0, #-128
        li    R2, #7
        li    R1, #34                   ; SOF + ID + SRR + IDE + ID + RTR, + r1
tstd:   wrst
tc1:    @c1   : jhi p1, tc1             ; bus idle, and G_DRV low
        p0 <- out                       ; SOF
        tsync                           ; own bit grid
        sset  #G_TXA
        watch #3
        call  tsof                      ; arbitration field
arbend: call  tbits                     ; R1 = 0: control and data, up to the last byte
        li    R1, #15
        @tock : nop                     ; E_RX has stepped the LFSR with the last data bit
        rcfg  S, LFSR_HI                ; CRC14 in S[15]
        call  tbits                     ; CRC sequence (and a stuff bit after it)
        watch #2                        ; MIS off: the ACK slot is a wanted mismatch
        @tick : p0 <- 1                 ; CRC delimiter
        @tock : jlo p0, berr
        @tock : jhi p0, ackerr          ; ACK slot
        li    R1, #8                    ; ACK delimiter + EOF
teof:   @tock : jlo p0, berr
        add   R1, #-1
        jnz   teof
        evt   #EV_SENT
drain:  watch #2                        ; relay on at once: a lost frame's winner gets its ACK during a slow drain
        sclr  #G_TXA
drl:    add   R0, #-1                   ; drop the rest of an aborted frame
        jnc   tidle
        @hrx  : pull R1
        jmp   drl

mis:    watch #0                        ; bus != own bit at the sample point
        li    R1, #arbend
        cmp   R1, L
        jnz   berr
        evt   #EV_LOST                  ; arbitration lost: own pin is recessive, E_RX receives the winner
        jmp   drain
berr:   evt   #EV_BITERR
        jmp   terr
ackerr: evt   #EV_ACKERR
terr:   watch #0                        ; relay off: one flag, one event
        li    R1, #6                    ; active error flag from the next bit
te:     @tick : p0 <- 0
        add   R1, #-1
        jnz   te
        @tick : p0 <- 1
        jmp   drain

drv:    jlo   p1, dret                  ; G_IDLE rose: nothing to drive
        p0 <- 0                         ; E_RX asks for a dominant bit (ACK, flag)
        watch #2
dwt:    jhi   p1, dwt
        p0 <- 1
        jhi   p3, own_hit               ; own frame hit by an error flag only E_RX saw
dret:   ret                             ; idle: back to the interrupted wait
own_hit: evt  #EV_BITERR
        jmp   drain
.endif
