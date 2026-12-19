; psi5_tx.s - PSI5 sensor side: start bits, Manchester data, frame gap, optional sync time slot (f12_design.md)
; modes: BAUD 125000 (default) or 189000; NBITS = data + check bits (9..31: 8..28 data + parity or CRC-3);
;        SYNC = 0 free running, SYNC = 1: one frame SLOT_US after each sync pulse for which a frame is queued
; words: 25 (SYNC = 1: 28; NBITS a multiple of 8: 8 less) | max: 1.67 Mbit/s (HALF >= 15, ISS) | engines: 1
; pins: p0 = data out (uo_out[6], high = sink current; the current-loop transmitter is external),
;       p1 = sync detected (ui_in[6], SYNC = 1; the voltage-pulse comparator is external)
; mem: none
; host: per frame ceil(NBITS / 8) bytes, wire order, LSB first: data bits D0.., then parity or C2 C1 C0
;       (host/f12_layers.py psi5_frame). All bytes of a frame within 4 bit times of the first
; line: idle low; two start bits 0; 0 = low then high, 1 = high then low; after the frame >= 1.5 bit low
; reply: evt 1 = frame sent
; late byte: it corrupts that frame and the next, and both still report evt 1; only the OVR flag shows it
; bound: every guard is armed before its half-bit tick (HALF >= 15 clk)

.equ CLK_HZ,  50000000
.equ BAUD,    125000
.equ HALF,    CLK_HZ / (2 * BAUD)
.equ FRAC,    (CLK_HZ % (2 * BAUD)) * 256 / (2 * BAUD)
.equ NBITS,   11
.equ NB,      NBITS / 8
.equ REM,     NBITS % 8
.equ SYNC,    0
.equ SLOT_US, 44
.equ SLOT,    SLOT_US * (CLK_HZ / 1000000)
.assert (NBITS >= 9) & (NBITS <= 31) & (HALF >= 15) & (HALF <= 65535) & (SLOT <= 65535), "NBITS / BAUD / SLOT_US"

.equ ENG,     0                 ; engine and load address: override with -D
.equ ORG,     16
.engine ENG
.pad uo6, p0
.init
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first
        wcfg  SHCFG, R0
.if SYNC
        li    R0, #6 << 8               ; BIND01: p1 = ui_in[6]
        wcfg  BIND01, R0
        li    R2, #SLOT - 1
.endif
        p0 <- 0
.entry idle
.code
.org ORG
.if SYNC
idle:   @rise p1 : nop
        jnrx  idle                      ; nothing queued: this slot stays empty
        tset  R2
        @tick : tsync
.else
idle:   @hrx  : tsync
.endif
        @tick : p0 <- 1                 ; start bit 1, mid-bit
        @tick : p0 <- 0
        @tick : p0 <- 1                 ; start bit 2, mid-bit
.if NB
        li    R1, #NB
byte:   pull  S
        loop {
          @tick : p0 <- out
          @tick : p0 <- t
        }
        @tick : p0 <- t
        add   R1, #-1
        jnz   byte
.endif
.if REM
        li    R0, #0x10 | (REM - 1)
        wcfg  SHCFG, R0
        pull  S
        loop {
          @tick : p0 <- out
          @tick : p0 <- t
        }
        @tick : p0 <- t
        li    R0, #0x17
        wcfg  SHCFG, R0
.endif
        @tick : p0 <- 0                 ; end of the last bit
        @tick : nop                     ; gap
        @tick : nop
        @tick : nop
        @htx  : evt #1
        jmp   idle
