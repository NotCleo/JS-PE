; usb_ls.s - USB 2.0 Low-Speed device (1.5 Mbit/s), enough for a HID keyboard. Not designed in (usb_ls_design.md).
; engines: E0 = TX (owns D+, D-, pull-up), E1 = RX | clk: 48 MHz, BIT = 32 clk | slots 0,1,0,1 (G = 2)
; pins: uio4 = D+ (E0.p0), uio5 = D- (E0.p1, pad inv), uio6 = 1.5 kOhm pull-up on D- (E0.p2, 1 = attached)
; memory the RP2350 writes (WRMEM, engines running): BUF..BUF+6 IN buffer [total bits = 32 + 8n (16 for a
;   STALL/handshake), CRC preset of the PID, SYNC | PID << 8, data bytes LSB first], KEY0 / KEY1 = token keys
;   of (address, EP0 / EP1), BUFKEY = key of the armed endpoint (0 = disarmed; the chip writes 0 on IN-ACK and
;   on every SETUP/OUT to us). Key = LFSR_LO after shifting token bytes b1, b2 from 0xFFFF (CRC-16 right form).
; RX host stream: per SETUP/OUT data packet [DATA PID, payload, CRC lo, CRC hi, token PID] + EV_OK or EV_CRC;
;   EV_INACK when the host ACKed the armed buffer. Bus reset: RP2350 reads uio4/uio5 on its GPIOs (SE0 >= 2.5 us).
; LIMITS: no stuff-error check (CRC / key compare catch it); a token key equal to 0, 0xFFFF or 0xB001 aliases.
; builds (the option defaults follow MEMWORDS; any -D overrides one):
;   512 words (SRAM, default, D204)                = -D OWNCHK=1 -D PIDCHK=1 -D EOPCHK=3 -D TXJK=1 -> 147 words (buffer at USB_BUF >= 256: 3 two-word li; IN decided first, D228)
;   128 words (flop fallback): -D MEMWORDS=128 --mem 128 = -D OWNCHK=1 -D PIDCHK=0 -D EOPCHK=1 -D TXJK=0 -> 128 words
;   128: no PID check, crossover SE0 skew <= 8 clk (167 ns), D+ read back; 512: all on, skew <= 10 clk (210 ns).
; -D CRC5=1 (512 words, 206 words, D261): the chip checks the token CRC-5 on the LFSR (POLY 0x14 from PID bit 2,
;   residual 12), then address and EP 0/1; KEY words = 0x100 | address | endpoint << 7 (the RP2350 computes no CRC).
;   Turnaround 2.7-3.4 bits (ISS), <= 4.6 with a 26-clk host SE0. A DATA PID with bit 1 flipped gives EV_CRC alone.
;   A token is two bytes plus at most one dribble bit (longer: ignored). A token where DATA was expected: the
;   expected token PID is pushed with EV_CRC, then the new token is served (D267).
; -D RSTDET=1 (172 words; with CRC5 229; D262): bus reset on chip: SE0 >= 231-233 clk (4.8 us, RSTT 5; RSTT 15000 =
;   10 ms) writes KEY0 / BUFKEY 0 / KEY1 of address 0 and sends evt 4; the RP2350 needs no pin reads. Host rule: on
;   evt 4 write the address-0 keys and BUFKEY 0 again (an arm WRMEM in flight can land after the chip's write).
;   Not counted: an SE0 that starts before the J of a token addressed to us (the chip waits for that J).
; -D PWR=1 (needs RSTDET; 221 words, with CRC5 278; D263): evt 5 after 3 ms (SUSPT ticks) without a packet or
;   keep-alive; evt 6 on K (host resume, no debounce beyond the filter); a reset while suspended is evt 4. Remote
;   wake-up: >= 2 ms after evt 5 (WAKEG; 5 ms idle in all) one host byte to E1 -> the chip zeroes the IN buffer
;   count and BUFKEY, E_TX drives K for WAKET (10 ms) and releases, evt 7. Bytes sent earlier are dropped (1 per tick). The
;   host-enabled remote-wake-up feature bit is the RP2350's to honour. Turnaround 2.7-3.5 bits. A keep-alive with
;   no K before it ends the suspended state without evt 6 (read a second evt 5 as "was resumed").
; E1 host stream in these builds: evt 4 reset, 5 suspend, 6 resume, 7 wake-up. SLOTS = 0: slot map from elsewhere.
; 50 MHz: not supported, no build tested (BIT = 33.3: the TX grid would be -1 % against the 1.5 % limit).

.equ CLK_HZ, 48000000
.equ BIT,    CLK_HZ / 1500000   ; 32 clk per bit
.equ MEMWORDS, 512               ; program memory of the build: 128 or 512
.equ OWNCHK, 1                  ; 1: NAK only INs to our address; 0: NAK every IN not armed (-7 words)
.equ PIDCHK, MEMWORDS > 128     ; 1: SETUP/OUT and DATA PIDs checked exactly (+8 words)
.equ EOPCHK, 1 + 2 * (MEMWORDS > 128)  ; SE0 checks before an EOP counts (+1 + 2 n words; the .filter is per line
                                ;   and passes crossover SE0): 0 any SE0 ends the packet, 1 at 9-10 clk, 3 at 21-22 clk
.equ TXJK,   MEMWORDS > 128     ; 1: E_TX keeps the J/K state in C (+2 words); 0: reads D+ back before each drive
.equ SAMPLE, 13                 ; E_RX samples D+ SAMPLE clk after its last edge: edges may be up to ~SAMPLE late,
                                ;   an early EOP (crossover skew) leaves BIT - SAMPLE - skew clk to push the last byte
.equ TOCK,   6                  ; TXJK 0: D+ is read TOCK clk before the drive tick
.assert (PIDCHK & OWNCHK) == 0 | MEMWORDS > 128, "PIDCHK 1 with OWNCHK 1 needs the 512-word build"
.equ CRC5,   0                  ; 1: token CRC-5 checked on chip; key words = 0x100 | address | endpoint << 7
.equ CRC5RES, 12                ; CRC-5 register after a good token, preset 0xFFFF
.equ RSTDET, 0                  ; 1: SE0 >= RSTT bit ticks is a bus reset: address-0 keys written, evt 4
.equ RSTT,   5                  ; detects SE0 >= 4.8 us (keep-alive / EOP SE0 1.33 us); 15000 = 10 ms
.equ RXNEW,  CRC5 | RSTDET      ; the E_RX variant with flag-and-register-safe EOP delays
.assert RXNEW == 0 | (MEMWORDS > 128 & OWNCHK & PIDCHK & EOPCHK == 3 & TXJK), "CRC5 / RSTDET need the default 512-word checks"
.equ PWR,    0                  ; 1: suspend (evt 5), resume (evt 6), remote wake-up on a host byte to E1 (evt 7)
.equ SUSPT,  3 * (CLK_HZ / 1000) / BIT      ; 3 ms idle in bit ticks
.equ WAKEG,  2 * (CLK_HZ / 1000) / BIT      ; further idle before a wake-up request is taken (>= 5 ms in all)
.equ WAKET,  10 * (CLK_HZ / 1000) / BIT     ; wake-up K (USB: 1 to 15 ms)
.assert PWR <= RSTDET, "PWR needs RSTDET"
.assert SUSPT > 0 & SUSPT <= 0xFF00 & WAKEG > 0 & WAKEG <= 0xFF00 & WAKET > 0 & WAKET <= 0xFFFF, "tick counts"
.equ G_ACK,  0                  ; E_RX -> E_TX: send ACK
.equ G_NAK,  1                  ; send NAK
.equ G_DAT,  2                  ; send the IN buffer
.equ G_TXB,  3                  ; E_TX is driving the bus
.equ EV_OK,  1
.equ EV_CRC, 2
.equ EV_INACK, 3
.equ EV_RESET, 4
.equ EV_SUSP, 5
.equ EV_RESUME, 6
.equ EV_WAKE, 7
.include "cleo_mem.inc"
.equ BUF,    USB_BUF * (MEMWORDS > 128) + USB_BUF_FLOP * (MEMWORDS == 128)  ; MEMMAP.md; >= 256: li is 2 words
.equ ORG_TX, 0
.equ ORG_RX, 46 + 2 * TXJK + (BUF > 255) + 15 * PWR
.equ KEY0,   BUF + 7
.equ BUFKEY, BUF + 8
.equ KEY1,   BUF + 9
.equ KEY0_0, 0x7C00 * (CRC5 == 0) + 0x100 * CRC5     ; keys of address 0
.equ KEY1_0, 0x0860 * (CRC5 == 0) + 0x180 * CRC5

.equ SLOTS,  1                  ; 0: the slot map comes from another file of the image
.if SLOTS
.slots 0, 1, 0, 1
.endif
.filter uio4, uio5              ; removes crossover SE0 glitches

; ---------------- transmitter ----------------
.engine 0
.pad uio4, p0
.pad uio5, p1, inv
.pad uio6, p2
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #TOCK * (TXJK == 0)   ; TXJK 0: tock TOCK clk before the tick; 1: line state J (C written before read)
        mov   C, R0
        li    R0, #(16 + G_ACK) | ((16 + G_NAK) << 8)
        wcfg  BIND01, R0
        li    R0, #(16 + G_DAT) | (12 << 8)   ; p3 = D+ level (line state for NRZI)
        wcfg  BIND23, R0
        li    R0, #0x001F               ; SHCFG: 16 bits, LSB first
        wcfg  SHCFG, R0
        li    R0, #0x00EA               ; TAPCFG: ALT = stuff, LFSR step, run limit 6, ones only
        wcfg  TAPCFG, R0
        li    R0, #0x0E10               ; CC0: G_ACK | G_NAK (guard)
        wcfg  CC0, R0
        li    R0, #0x1A02               ; CC1: G_DAT, abort
        wcfg  CC1, R0
        li    R0, #dat
        wcfg  WV1, R0
        li    R2, #0xFFFF               ; CRC complement
        p2 <- 1                         ; attach
        watch #2
.entry tidle
.code
.org ORG_TX
dat:    li    R0, #BUF
        ld    R1, [R0]                  ; total bits
.if PWR
        cmp   R1, #0
        jz    wake                      ; bit count 0: E_RX asks for the wake-up K
.endif
        ld    S, [R0+1]!
        wcfg  LFSR_LO, S                ; preset: 0xFFFF after SYNC | PID
        ld    S, [R0+1]!                ; SYNC | PID
        jmp   tgo
hack:   lih   S, #0xD2                  ; ACK
tgo:    sclr  #G_ACK
        sclr  #G_NAK
        sclr  #G_DAT
        sset  #G_TXB
.if TXJK
        xor   C, C                      ; line is J
.endif
        wrst
        tsync
        @tick : nop                     ; first K >= 2 bits after the host EOP
        jmp   tbit
thold:  @tick : nop                     ; 1: no transition
tnx:    jrun  tstf
        add   R1, #-1
        jz    teop
        cmp   R1, #16
        jz    tcrc
        jw    tbit
        jnc   tbit                      ; inside the CRC: no reload
        ld    S, [R0+1]!
tbit:   p3 <- out                       ; next bit -> B, RUN, LFSR
        jb    thold
.if TXJK
tdrv:   xor   C, R2                     ; 0: transition
        jz    tj
.else
tdrv:   @tock : jhi p3, tj              ; 0: transition; D+ read late (slow edges)
        .deadline TOCK - 1
        .deadline TOCK - 1, tj
.endif
        @tick : p0 <- 1, p1 <- 1        ; K
        jmp   tnx
tj:     @tick : p0 <- 0, p1 <- 0        ; J
        jmp   tnx
tstf:   p3 <- q                         ; stuff 0, booked
        jmp   tdrv
tcrc:   rcfg  S, LFSR_LO
        xor   S, R2
        jmp   tbit
teop:   @tick : p0 <- 0, p1 <- 1        ; SE0
        @tick : nop
        @tick : p0 <- z, p1 <- 0        ; J (D+ held low by the host pull-down)
        @tick : p1 <- z
        sclr  #G_TXB
tidle:  li    S, #0x80                  ; SYNC
        li    R1, #16
        @c0   : jhi p0, hack
        lih   S, #0x5A                  ; NAK
        jmp   tgo
.if PWR
wake:   sclr  #G_DAT
        sset  #G_TXB
        li    R1, #WAKET
        tsync
        @tick : p0 <- 1, p1 <- 1        ; K
wk:     @tick : nop
        add   R1, #-1
        jnz   wk
        p0 <- z, p1 <- 1                ; release D+ while D- still holds K
        p1 <- z
        sclr  #G_TXB
        jmp   tidle
.endif

; ---------------- receiver ----------------
.engine 1
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SAMPLE
        mov   C, R0                     ; tock SAMPLE clk after each D+ edge
        li    R0, #0x0C00               ; TCFG: hard sync on both edges of p0
        wcfg  TCFG, R0
        li    R0, #12 | (13 << 8)       ; p0 = D+, p1 = D-
        wcfg  BIND01, R0
        li    R0, #(16 + G_TXB) | (24 << 8)
        wcfg  BIND23, R0
        li    R0, #0x0197               ; SHCFG: 8 bits, LSB first, inv, diff (NRZI)
        wcfg  SHCFG, R0
        li    R0, #0x00E8               ; TAPCFG: LFSR step, run limit 6, ones only
        wcfg  TAPCFG, R0
        li    R0, #0x1110 + 0x1000 * (EOPCHK != 0)  ; CC0: ~D+ & ~D- (SE0), abort (EOPCHK: call)
        wcfg  CC0, R0
        li    R0, #eop
        wcfg  WV0, R0
        li    R0, #0xA001
        wcfg  POLY_LO, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        li    R0, #0xFFFF
        wcfg  LFSR_LO, R0               ; never a key: an EOP before the first packet matches nothing
        li    R0, #1
        wcfg  LFCFG, R0                 ; right form
.if RSTDET
        tsync                           ; ticks before the first D+ edge
.endif
        li    R2, #0                    ; R2: 0, token PID (expect DATA) or 2 (expect ACK)
        li    S, #0                     ; S is read at EOP (ACK test) before any packet shifted it
        watch #1
.entry hunt
.code
.org ORG_RX
.if RSTDET
rstw:   li    R0, #0x0EC1               ; CC1: D- | tick
        wcfg  CC1, R0
        li    R0, #RSTT                 ; SE0 at hunt: count bit ticks while it lasts
        tsync                           ; drops ticks latched while busy (else OVR)
rst1:   @c1 : jhi p1, hunt              ; J: over at once (the next SYNC may follow 1 bit later)
        jnc0  hunt
        add   R0, #-1
        jnz   rst1
        li    R2, #0                    ; bus reset: back to address 0, disarmed
        li    S, #KEY0
        li    R0, #KEY0_0
        st    R0, [S]
        st    R2, [S+1]!
        li    R0, #KEY1_0
        st    R0, [S+1]!
        evt   #EV_RESET
        @rise p1 : nop                  ; end of the reset (SE0 -> J)
        jmp   hunt
.endif
ecrc:   evt   #EV_CRC
hunt:
.if CRC5
        li    R0, #0xA001               ; CRC-16 again after a token
        wcfg  POLY_LO, R0
.endif
        li    R1, #0xFFFF               ; no packet yet; CRC init value
.if PWR
        li    R0, #0x0EC0               ; CC1: D+ | tick
        wcfg  CC1, R0
        li    S, #0x10000 - SUSPT       ; idle ticks, counted up; never 0xD2 (the ACK test reads S)
.endif
        smp                             ; LV = idle level
        wrst
.if RSTDET
        jc0   rstw
.endif
.if PWR
idle:   @c1 : jhi p0, rxs               ; K: a packet
        add   S, #1
        jnz   idle
        jmp   susp
rxs:
.else
        @rise p0 : nop                  ; first K
.endif
        loop { @tock : shin }
        cmp   S, #0x80                  ; SYNC
        jnz   hunt
.if CRC5
        @tock : shin                    ; PID bits 0, 1
        @tock : shin
        jb    dpid                      ; bit 1 = 1: DATA or handshake
        li    R0, #0x14                 ; token: CRC-5, switched while PID bits 2..7 arrive
        wcfg  POLY_LO, R0
        loop { @tock : shin }
        wcfg  LFSR_LO, R1
        mov   R1, S
        cmp   R1, #0x69
        jz    tok
        cmp   R1, #0x2D
        jz    tok
        cmp   R1, #0xE1
        jnz   twait                     ; not a token PID: the EOP takes the data path (R2 kept)
tok:
tb1:    @tock : shin
        jw    t1e
        mov   R0, S                     ; b1: address, endpoint bit 0
        lih   R0, #1
        cmp   R2, #0x2D                 ; CY: DATA was expected and a token came instead
        jc    tlost
tclr:   li    R2, #0                    ; R2 < 0x100 until both token bytes are in
        jnrun tb2
        @tock : smp
        jmp   tb2
t1e:    jnrun tb1
        @tock : smp
        jmp   tb1
tb2:    @tock : shin
        jw    t2e
        mov   R2, R0                    ; both bytes: R2 = key
        jnrun tx
        @tock : smp
tx:     @tock : smp                     ; one dribble bit passes
        @tock : smp
        li    R2, #0                    ; longer than a token, or its EOP was lost: not a token
twait:  @never : nop                    ; the EOP watcher ends the packet
tlost:  push  R2                        ; report the data packet that never came, as a bad one
        evt   #EV_CRC
        jmp   tclr
t2e:    jnrun tb2
        @tock : smp
        jmp   tb2
dpid:   loop { @tock : shin }           ; PID bits 2..7
        jmp   bend
.endif
rb:     @tock : shin                    ; no call: L belongs to the EOPCHK watcher
        jw    rs
bend:   cmp   R2, #0x2D                 ; CY: DATA expected, push the packet
        jnc   rt
        push  S                         ; no taken jump since shin: done before an early EOP (crossover skew)
rt:     cmp   R1, #0xFF                 ; CY: R1 = 0xFFFF, this byte is the PID
        jnc   rs
        wcfg  LFSR_LO, R1
        mov   R1, S
rs:     jnrun rb
        @tock : smp                     ; stuff bit dropped
        jmp   rb

.if EOPCHK
eret:   ret                             ; crossover SE0: back to the preempted wait (events kept)
.endif
eop:                                    ; EOPCHK: no flag may change before the last check (preempted cmp / jcc)
.if RXNEW
        ld    T, [R0]                   ; delays only: R0, S, R2 may be live in the preempted code
        jnc0  eret
        ld    T, [R0]
        jnc0  eret
        ld    T, [R0]
        nop
        jnc0  eret
        rcfg  R0, LFSR_LO
.else
.if EOPCHK > 2
        ld    R0, [R0]                  ; delay only
        jnc0  eret
.endif
.if EOPCHK > 1
        ld    R0, [R0]
        jnc0  eret
.endif
.if EOPCHK
        ld    R0, [R0]
.endif
        rcfg  R0, LFSR_LO               ; residual or token key
.if EOPCHK
        jnc0  eret
.endif
.endif
.if CRC5
        cmp   R2, #0xFF                 ; CY: R2 = key, a complete token
        jc    etok
.endif
        cmp   R2, #0x2D
        jc    edat
.if CRC5
        cmp   S, #0xD2                  ; ACK (see below)
        li    S, #KEY0
        jz    eack
        li    R2, #0
        jmp   hunt
etok:   cmp   R0, #CRC5RES
        jnz   tobad
        li    R0, #0xA001               ; before E_TX can shift
        wcfg  POLY_LO, R0
        li    R0, #7
        and   R0, S                     ; endpoint bits 3:1: only EP0 / EP1
        jnz   tobad
        mov   R0, R2                    ; the key, as the CRC-16 builds read it from the LFSR
        li    R2, #0
        cmp   R1, #0x69
        li    S, #KEY0
        jnz   eout
.endif
.if CRC5 == 0
.if EOPCHK > 1                          ; long SE0 confirmation: decide IN first, its NAK/DATA races the SE0 -> J
        cmp   R1, #0x69
        jnz   notin
        li    S, #KEY0
        li    R2, #0
.else
        cmp   S, #0xD2                  ; ACK: S = last byte (R1 may miss a 1-byte PID; token b2 & 7 = 0 for EP0/1)
        li    S, #KEY0
        jz    eack
        li    R2, #0
        cmp   R1, #0x69
        jnz   noin                      ; IN falls through: its handshake decision races the EOP's SE0 -> J
.endif
.endif
ein:    ld    R1, [S+1]!                ; BUFKEY
        cmp   R1, R0
        jz    indat
.if OWNCHK
        ld    R1, [S+1]!                ; KEY1
        cmp   R1, R0
        jz    inak
        add   S, #-2                    ; KEY0 (S = KEY1 here; 1 word, li S is 2 words when KEY0 > 255)
        ld    R1, [S]
        cmp   R1, R0
        jnz   tohunt                    ; out of reach of hunt
.endif
inak:   @rise p1 : sset #G_NAK
        jmp   txw
.if RXNEW
bad:    jmp   ecrc                      ; out of reach of ecrc
.endif
edat:   push  R2                        ; token PID closes the packet
        li    R2, #0
.if PIDCHK
        cmp   R1, #0xC3
        jz    edpid
        cmp   R1, #0x4B
.if RXNEW
        jnz   bad
.else
        jnz   ecrc                      ; not a DATA PID: no ACK
.endif
edpid:
.endif
        li    R1, #0xB001
        cmp   R1, R0
.if RXNEW
        jnz   bad
.else
        jnz   ecrc
.endif
        evt   #EV_OK
        @rise p1 : sset #G_ACK          ; SE0 -> J
txw:    watch #0                        ; own EOP is not a packet
        @fall p2 : watch #1
        jmp   hunt

eack:   cmp   R2, #2
        li    R2, #0
        jnz   tohunt
        st    R2, [S+1]!                ; disarm BUFKEY
        evt   #EV_INACK
tohunt: jmp   hunt

.if CRC5
tobad:  li    R2, #0
        jmp   hunt
.endif
.if EOPCHK > 1 & CRC5 == 0
notin:  cmp   S, #0xD2                  ; ACK (see above)
        li    S, #KEY0
        jz    eack
        li    R2, #0
.endif
noin:
.if PIDCHK & CRC5 == 0
        cmp   R1, #0x2D
        jz    eout
        cmp   R1, #0xE1
        jnz   tohunt                    ; corrupted PID, keep-alive
.endif
eout:   ld    R2, [S]                   ; SETUP / OUT (PIDCHK 0: also any other PID and keep-alive; no match)
        cmp   R2, R0
        li    R2, #0
        jnz   tohunt
        st    R2, [S+1]!                ; disarm BUFKEY
        mov   R2, R1
        jmp   hunt

indat:  li    R2, #2
        @rise p1 : sset #G_DAT
        jmp   txw
.if PWR
susp:   li    R2, #0                    ; suspended: no expect state survives
        evt   #EV_SUSP
        li    S, #0x10000 - WAKEG
gap:    @c1 : jhi p0, resum
        jnrx  gap1
        pull  R0                        ; bytes sent before the window are dropped (one per tick)
gap1:   add   S, #1
        jnz   gap
        li    R0, #0x0EF0               ; CC1: D+ | host byte
        wcfg  CC1, R0
        @c1 : jhi p0, resum
        pull  R0                        ; remote wake-up
        li    R0, #0
        li    S, #BUF                   ; bit count 0, then disarm
        st    R0, [S]
        li    S, #BUFKEY
        st    R0, [S]
        sset  #G_DAT
        evt   #EV_WAKE
        jmp   txw
resum:  evt   #EV_RESUME
        jmp   hunt
.endif

; ---------------- RP2350-written memory ----------------
.reserve BUF, USB_BUF_N
.org BUF
inbuf:  .space 7                        ; IN buffer
keys:   .word KEY0_0, 0, KEY1_0         ; KEY0, BUFKEY, KEY1 of address 0 (bus-reset state)
