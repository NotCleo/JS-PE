; usb_sniff.s - passive USB Low-Speed sniffer: both directions of one LS wire pair, no pad driven (D264)
; modes: all LS packets; CRC-5 (tokens, SOF) / CRC-16 (data) verdict on chip; keep-alive and bus-reset events
; words: 74 | engines: 1 (ENG, default E0; slots 0,1,0,1: G = 2, SLOTS = 0 leaves the map to another file)
; clk: 48 MHz, BIT = 32 clk (1.5 Mbit/s +- 1.5 %); 50 MHz works for this receive-only program with
;   -D CLK_HZ=50000000 (33-clk grid against a 33.3-clk bit, re-timed on every edge; ISS +- 1.5 %, not run on RTL)
; pins: uio4 = D+ (p0), uio5 = D- (p1), inputs only, filtered; no .pad, so uio_oe / uio_out stay 0
; memory: none. The host never sends data to this engine.
; host stream: every packet's bytes, PID first (SYNC not sent), then one event:
;   1 = CRC verdict good (token / SOF: CRC-5 register; data: CRC-16; handshake / PRE: register still at the preset),
;   2 = bad (CRC register, or SE0 inside a byte). Lengths are the host's to check (token / SOF 3 bytes, handshake 1):
;   a wrong length can alias to good. 3 = SE0 without a packet (keep-alive), 4 = bus reset (SE0 >= RSTT bit ticks, once;
;   a packet cut by a reset reports 2 and then 4), 63 = LOST (OVR: bytes or events dropped before this point)
; limits (ISS, sw/tests/test_usb_sniff.py): the PID check nibble is the host's to test; no bit-stuff error flag (the
;   CRC catches it); a packet whose EOP is lost gives 0xFF bytes until the next SE0; packets from 2 bit times apart, also 1 bit after an EOP's J; SE0 >= 21-22 clk (440 ns) ends a
;   packet or counts as a keep-alive, shorter is ignored; bus reset from 194-195 clk (4.1 us); the direction is not
;   on the wire (host reads it from the PID order); link rate 16 clk per bit (3 Mbaud) keeps up with back-to-back
;   traffic including 0x1B payloads (2 link bytes each), FIFO <= 3 of 4

.equ CLK_HZ, 48000000
.equ BIT,    CLK_HZ / 1500000
.equ SAMPLE, 13                 ; D+ sampled SAMPLE clk after its last edge (usb_ls_design.md 12)
.equ RSTT,   5                  ; bus reset: SE0 >= 4.8 us; 15000 = 10 ms
.equ CRC5RES, 12                ; CRC-5 register after a good token, preset 0xFFFF
.equ ENG,    0
.equ ORG,    0
.equ EV_OK,  1
.equ EV_BAD, 2
.equ EV_KA,  3
.equ EV_RESET, 4
.equ EV_LOST, 63
.assert RSTT > 0 & RSTT <= 0xFFFF, "RSTT"

.equ SLOTS,  1                  ; 0: the slot map comes from another file of the image
.if SLOTS
.slots 0, 1, 0, 1
.endif
.filter uio4, uio5

.engine ENG
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - SAMPLE
        mov   C, R0
        li    R0, #0x0C00               ; TCFG: hard sync on both edges of p0
        wcfg  TCFG, R0
        li    R0, #12 | (13 << 8)       ; p0 = D+, p1 = D-
        wcfg  BIND01, R0
        li    R0, #0x0197               ; SHCFG: 8 bits, LSB first, inv, diff (NRZI)
        wcfg  SHCFG, R0
        li    R0, #0x00E8               ; TAPCFG: LFSR step, run limit 6, ones only
        wcfg  TAPCFG, R0
        li    R0, #0x2110               ; CC0: ~D+ & ~D- (SE0), call
        wcfg  CC0, R0
        li    R0, #0x0EC1               ; CC1: D- | tick
        wcfg  CC1, R0
        li    R0, #eop
        wcfg  WV0, R0
        li    R0, #0
        wcfg  POLY_HI, R0
        wcfg  LFSR_HI, R0
        li    R0, #1
        wcfg  LFCFG, R0                 ; right form
        li    R0, #0xFFFF
        wcfg  LFSR_LO, R0               ; an SE0 before the first packet reads it
        li    R1, #0
        li    S, #0
        tsync
        watch #1
.entry hunt

.code
.org ORG
eret:   ret                             ; crossover SE0: back to the preempted wait
eop:    ld    T, [R0]                   ; delays only (flags and registers of the preempted code kept)
        jnc0  eret
        ld    T, [R0]
        jnc0  eret
        ld    T, [R0]
        nop
        jnc0  eret
        rcfg  R0, LFSR_LO
        cmp   R1, #0
        jz    ka
        jw    bad                       ; SE0 inside a byte
        cmp   R0, R1
        jnz   bad
        evt   #EV_OK
        jmp   tail
bad:    evt   #EV_BAD
tail:   li    R2, #0                    ; SE0 of an EOP: only a reset is reported
        jmp   se0
ka:     li    R2, #1
se0:    li    R0, #RSTT
        tsync                           ; ticks count the SE0; also drops ticks latched while busy
se1:    @c1 : jhi p1, done              ; J: over (the next SYNC may follow 1 bit later)
        jnc0  done
        add   R0, #-1
        jnz   se1
        evt   #EV_RESET
        @rise p1 : nop                  ; end of the reset
        jmp   hunt
done:   cmp   R2, #1
        jnz   hunt
        evt   #EV_KA
        jmp   hunt

nx:     jnrun bl                        ; byte loop
        @tock : smp                     ; stuff bit dropped
bl:     @tock : shin
        jw    nx
        push  S                         ; at once: an early EOP follows
        jmp   nx

hunt:   li    R1, #0                    ; no packet
        li    R0, #0xA001
        wcfg  POLY_LO, R0
        li    R2, #0xFFFF               ; CRC preset
        jovr  lost
hunt2:  smp                             ; LV = idle level
        wrst
        @rise p0 : nop                  ; first K
        loop { @tock : shin }
        cmp   S, #0x80                  ; SYNC
        jnz   hunt
        li    R1, #1                    ; PID pending
        @tock : shin                    ; PID bit 0
        jb    odd
        @tock : shin
        li    R1, #0xFFFF               ; handshake / PRE: the register must stay at the preset
        jmp   pid
odd:    @tock : shin                    ; PID bit 1
        jb    isdata
        li    R0, #0x14                 ; token / SOF: CRC-5
        wcfg  POLY_LO, R0
        li    R1, #CRC5RES
        jmp   pid
isdata: li    R1, #0xB001
pid:    loop { @tock : shin }
        push  S
        wcfg  LFSR_LO, R2
        jmp   nx
lost:   ovclr                           ; FIFO still full: the event drops, OVR sets again, next hunt retries
        evt   #EV_LOST
        jmp   hunt2

