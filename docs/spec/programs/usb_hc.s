; usb_hc.s - USB Low-Speed host (1.5 Mbit/s) for one directly attached LS device (D265)
; engines: E0 = TX (owns D+, D-), E1 = RX | slots 0,1,0,1 (G = 2) | words: 158 (TX 94 + RX 64) + 10 buffer
; clk: 48 MHz, BIT = 32 clk; 50 MHz is not supported (TX bit grid 33 clk = -1 % against the 1.5 % limit; untested)
; pins: uio4 = D+ (E0.p0), uio5 = D- (E0.p1, pad inv); external: 15 kOhm pull-downs on both, 5 V on VBUS
; memory: USB_BUF (10 words, MEMMAP.md; same region as usb_ls.s, the two never share an image), RP2350 writes:
;   BUF+0..2  token  [32, preset, SYNC | PID << 8]; preset chosen so the LFSR leaves b1 | b2 << 8 in the CRC slot
;             (the RP2350 computes the token CRC-5)
;   BUF+3..9  data   [32 + 8n, preset (LFSR 0xFFFF after the PID), SYNC | PID << 8, data LSB first], n <= 8
; E0 host stream, one command byte: 1 = token only (IN), 2 = token + data (SETUP / OUT), 3 = bus reset (SE0
;   RSTLEN ticks, evt 5 when done), 4 = suspend (no keep-alives until the next command), 5 = resume (K RSMLEN
;   ticks + LS EOP, evt 6). Send only 1-5 (0 acts as 1, 6 and up as 5). Keep-alive (SE0 2 bits + J) after KAT
;   ticks (1 ms) of idle bus, from boot; commands closer than that replace it (their packets are the activity).
; E1 host stream per command 1 / 2: the reply's bytes (PID first, CRC included), then one event:
;   1 = DATA with good CRC-16, ACKed by the chip; 2 = bad packet (CRC, length, no SYNC), not ACKed;
;   3 = nothing after the PID that changed the CRC register (ACK / NAK / STALL: the host checks the PID and that
;   it is the only byte, a longer packet can alias); 4 = no reply within TMO bit times
; host rules: write BUF only while no command is running (before the first, or after the E1 event); one command at
;   a time; transfers, data toggles, retries and NAK polling are the RP2350's; attach / detach and a device's
;   remote wake-up are read on the RP2350's pins (the chip does not report them)
; root-port reset: USB asks >= 50 ms in all: send command 3 five times, gaps under 3 ms
; limits: no hub, no PRE, no SOF; a reply without an EOP ends as evt 2 (stuff error or JTMO = 200 idle ticks); a
;   bus that toggles faster than every bit time for ever still hangs the command (reload)
; measured (ISS, sw/tests/test_usb_hc.py): ACK 2.75 bits after the device's EOP (limit 7.5); token -> data 3.9
;   bits; replies taken from 2 to 16 bits, timeout evt at 19.3 bits; next command at once: gaps >= 2.75 bits

.equ CLK_HZ, 48000000
.equ BIT,    CLK_HZ / 1500000
.equ SAMPLE, 13
.equ KAT,    CLK_HZ / 1000 / BIT        ; 1 ms of idle bus in bit ticks
.equ RSTLEN, 10 * (CLK_HZ / 1000) / BIT ; 10 ms
.equ RSMLEN, 20 * (CLK_HZ / 1000) / BIT ; 20 ms
.equ TMO,    18                         ; reply timeout in bit times
.equ JTMO,   200                        ; give up on a reply without an EOP after JTMO idle bit ticks
.assert KAT > 0 & RSTLEN > 0 & RSTLEN <= 0xFFFF & RSMLEN > 0 & RSMLEN <= 0xFFFF & TMO > 0 & TMO <= 255, "tick counts"
.equ G_ACKQ, 0                  ; E_RX -> E_TX: send ACK
.equ G_END,  1                  ; E_RX -> E_TX: transaction over
.equ G_EXP,  2                  ; E_TX is sending; its fall opens the reply window
.equ G_TWO,  3                  ; a data packet follows the token
.equ EV_OK,  1
.equ EV_BAD, 2
.equ EV_HS,  3
.equ EV_TMO, 4
.equ EV_RST, 5
.equ EV_RSM, 6
.include "cleo_mem.inc"
.equ BUF,    USB_BUF
.equ SLOTS,  1                  ; 0: the slot map comes from another file of the image
.equ ORG_TX, 0
.equ ORG_RX, 96

.if SLOTS
.slots 0, 1, 0, 1
.endif
.filter uio4, uio5

; ---------------- transmitter ----------------
.engine 0
.pad uio4, p0
.pad uio5, p1, inv
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #0
        mov   C, R0
        li    R0, #(16 + G_ACKQ) | ((16 + G_END) << 8)
        wcfg  BIND01, R0
        li    R0, #16 + G_TWO           ; p2 = G_TWO
        wcfg  BIND23, R0
        li    R0, #0x001F               ; SHCFG: 16 bits, LSB first
        wcfg  SHCFG, R0
        li    R0, #0x00EA               ; TAPCFG: ALT = stuff, LFSR step, run limit 6, ones only
        wcfg  TAPCFG, R0
        li    R0, #0x0ECF               ; CC0: host byte | tick
        wcfg  CC0, R0
        li    R0, #0x0E10               ; CC1: G_ACKQ | G_END
        wcfg  CC1, R0
        li    R2, #0xFFFF               ; CRC complement
        tsync
.entry idle
.code
.org ORG_TX
idle:   li    R1, #KAT
iw:     @c0 : nop
        jrx   cmd
        add   R1, #-1
        jnz   iw
        tsync                           ; keep-alive
        call  eop
        jmp   idle
cmd:    pull  R0
        cmp   R0, #3
        jc    line
        cmp   R0, #2
        jnz   one
        sset  #G_TWO
one:    sset  #G_EXP
        li    R0, #BUF
        call  pkt
        jlo   p2, sent
        sclr  #G_TWO
        add   R0, #1
        call  pkt
sent:   sclr  #G_EXP                    ; reply window
        @c1 : jhi p0, sack
        sclr  #G_END
        jmp   idle
sack:   sclr  #G_ACKQ
        li    S, #0x80
        lih   S, #0xD2                  ; ACK
        li    R1, #16
        call  send
        jmp   idle

line:   cmp   R0, #4
        jz    susp
        jc    resume
        tsync                           ; 3: bus reset
        @tick : p0 <- 0, p1 <- 1        ; SE0
        li    R1, #RSTLEN
rl:     @tick : nop
        add   R1, #-1
        jnz   rl
        call  eop
        evt   #EV_RST
        jmp   idle
susp:   @hrx : nop
        jmp   cmd
resume: tsync
        @tick : p0 <- 1, p1 <- 1        ; K
        li    R1, #RSMLEN
rk:     @tick : nop
        add   R1, #-1
        jnz   rk
        call  eop
        evt   #EV_RSM
        jmp   idle

pkt:    ld    R1, [R0]                  ; total bits
        ld    S, [R0+1]!
        wcfg  LFSR_LO, S                ; preset
        ld    S, [R0+1]!                ; SYNC | PID
send:   xor   C, C                      ; line is J; C = last driven state
        wrst
        tsync
        @tick : nop                     ; first K two bit ticks from here
        jmp   tbit
thold:  @tick : nop                     ; 1: no transition
tnx:    jrun  tstf
        add   R1, #-1
        jz    eop
        cmp   R1, #16
        jz    tcrc
        jw    tbit
        jnc   tbit                      ; inside the CRC slot: no reload
        ld    S, [R0+1]!
tbit:   p3 <- out
        jb    thold
tdrv:   xor   C, R2                     ; 0: transition
        jz    tj
        @tick : p0 <- 1, p1 <- 1        ; K
        jmp   tnx
tj:     @tick : p0 <- 0, p1 <- 0        ; J
        jmp   tnx
tstf:   p3 <- q                         ; stuff 0
        jmp   tdrv
tcrc:   rcfg  S, LFSR_LO
        xor   S, R2
        jmp   tbit
eop:    @tick : p0 <- 0, p1 <- 1        ; SE0
        @tick : nop
        @tick : p0 <- z, p1 <- 0        ; J
        @tick : p1 <- z
        ret

; ---------------- receiver ----------------
.engine 1
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SAMPLE
        mov   C, R0
        li    R0, #0x0C00               ; TCFG: hard sync on both edges of p0
        wcfg  TCFG, R0
        li    R0, #12 | (13 << 8)       ; p0 = D+, p1 = D-
        wcfg  BIND01, R0
        li    R0, #16 + G_EXP           ; p2 = G_EXP
        wcfg  BIND23, R0
        li    R0, #0x0197               ; SHCFG: 8 bits, LSB first, inv, diff (NRZI)
        wcfg  SHCFG, R0
        li    R0, #0x00E8               ; TAPCFG: LFSR step, run limit 6, ones only
        wcfg  TAPCFG, R0
        li    R0, #0x2110               ; CC0: SE0, call
        wcfg  CC0, R0
        li    R0, #0x0EC0               ; CC1: D+ | tick
        wcfg  CC1, R0
        li    R0, #reop
        wcfg  WV0, R0
        li    R0, #0xA001
        wcfg  POLY_LO, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        li    R0, #1
        wcfg  LFCFG, R0                 ; right form
        li    R2, #0xFFFF               ; CRC preset
        wcfg  LFSR_LO, R2
        li    R1, #0
        li    S, #0
        tsync
.entry ridle
.code
.org ORG_RX
ridle:  watch #0                        ; our own packets are not replies
        @fall p2 : nop                  ; reply window
        li    R1, #0                    ; no PID yet
        li    S, #0x10000 - TMO
        smp                             ; LV = idle level
        wrst
        watch #1
rw:     @c1 : jhi p0, rxs               ; K
        add   S, #1
        jnz   rw
        evt   #EV_TMO
        jmp   rend
rxs:    loop { @tock : shin }
        cmp   S, #0x80                  ; SYNC
        jnz   junk
        loop { @tock : shin }           ; PID
        push  S
        wcfg  LFSR_LO, R2
        mov   R1, S
nx:     jnrun bl
        @tock : smp                     ; stuff bit dropped
        jb    stfe
bl:     @tock : shin
        jw    nx
        push  S
        jmp   nx
stfe:   li    R1, #0                    ; seventh 1: stuff error, or the EOP was lost
junk:   li    S, #0x10000 - JTMO        ; the EOP reports it; without one the command still ends
        tsync
junk1:  @tick : nop
        add   S, #1
        jnz   junk1
        jmp   ebad

reret:  ret                             ; crossover SE0
reop:   ld    T, [R0]
        jnc0  reret
        ld    T, [R0]
        jnc0  reret
        ld    T, [R0]
        nop
        jnc0  reret
        rcfg  R0, LFSR_LO
        cmp   R1, #0
        jz    ebad
        cmp   R1, #0xC3
        jz    edat
        cmp   R1, #0x4B
        jz    edat
        cmp   R0, R2                    ; handshake: nothing after the PID
        jnz   ebad
        evt   #EV_HS
        jmp   rend
edat:   li    R1, #0xB001
        cmp   R1, R0
        jnz   ebad
        @rise p1 : sset #G_ACKQ         ; SE0 -> J: E_TX ACKs
        evt   #EV_OK
        jmp   ridle
ebad:   evt   #EV_BAD
rend:   sset  #G_END
        jmp   ridle

.reserve BUF, USB_BUF_N
