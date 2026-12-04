; spi_mw.s - Microwire controller (spi_options_design.md): 93C46-class EEPROMs (active-high CS, start bit + opcode +
;            address, dummy zero, sequential read, ready / busy poll, x16 or x8) or, NSM = 1, the National Microwire
;            frame (8-bit control, one wait clock, 4..16-bit data, active-low CS)
; words: 58 (DW <= 8: 56; NSM = 1: 42, DW <= 8: 40) | clk/bit: BIT (50) | max: BIT 8 = 6.25 MHz with a
;        device answering within HI - 3 clk - 10 ns (ISS data tests); 93C46 at 3.3 V: BIT 50, HI 25 = 1 MHz | engines: 1
; pins: p0 = SK (uio[3]), p1 = CS (uio[0]), p2 = DI of the device (uio[1]), p3 = DO of the device (uio[2], input)
; timing: SK idle low; DI changes after the falling edge, the device latches it on the rising edge; DO is sampled at the
;         falling edge (HI clk after the rising edge), which serves a device that changes DO after the rising edge
;         (93C46) and one that changes it after the falling edge (National frame). CS setup / hold / inactive time from
;         CSDLY (as spi_ctrl.s; >= tCSS, tCSL); TSV from the second CS rise to the first poll sample (>= tSV)
; host, per CS frame: [command low][command high] (right aligned, CL bits are sent: start bit, 2-bit opcode,
;       address) [nw] nw data words written [nr] [flags, NSM = 0 only]; a word is one byte or two, low first (DW > 8)
;       reply: one byte = DO during the command (bit 0 = the dummy zero of a read: 1 means no device), then nr words;
;       flags = 1: after the frame CS is raised again and DO polled: evt 2 = ready, evt 3 = still busy after POLLN
;       passes of 12 clk (default 65535 = 15.7 ms) (host/spi_layers.py mw_* builds the records)
; options: ABITS (6: 93C46 x16; 7: x8 with DW = 8; 8..11: larger parts, CL <= 16), DW, NSM, CSHI, BIT, HI, CSDLY, TSV, POLLN

.equ CLK_HZ, 50000000
.equ NSM,    0                  ; 1 = National Microwire frame
.equ BIT,    50                 ; SK period, clk
.equ HI,     25                 ; SK high time, clk
.equ ABITS,  6
.equ DW,     16                 ; data word, 4..16 bits
.equ CL,     NSM * 8 + (1 - NSM) * (3 + ABITS)
.equ CSDLY,  25
.equ TSV,    50                 ; status valid time before the first poll sample, clk (<= 128)
.equ CSHI,   1 - NSM            ; active-high CS (93C46)
.equ POLLN,  65535              ; ready poll bound, passes (<= 65535)
.assert (CL >= 4) & (CL <= 16) & (DW >= 4) & (DW <= 16), "CL / DW"
.assert (POLLN >= 1) & (POLLN <= 65535), "POLLN"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    32
.engine ENG
.pad uio3, p0
.if CSHI
.pad uio0, p1, inv
.else
.pad uio0, p1
.endif
.pad uio1, p2
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - HI
        mov   C, R0
        li    R0, #10 << 8              ; BIND23: p3 = uio_in[2]
        wcfg  BIND23, R0
        li    R0, #0x60 | (DW - 1)      ; SHCFG of a data word
        mov   L, R0
        li    R0, #0x60 | (CL - 1)      ; SHCFG of the command
        li    R2, #CSDLY - 1
        p0 <- 0, p1 <- 1                ; SK low, CS inactive
        p2 <- 0
.entry xfer
.code
.org ORG
xfer:   @hrx  : pull S                  ; command
        @hrx  : pullh S
        wcfg  SHCFG, R0
        tset  R2                        ; CS inactive time
        @tick : p1 <- 0                 ; CS active
        tset  R2                        ; CS setup
        @tick : nop
        p2 <- d
        tsync
        loop {
          @tick : p0 <- 1               ; the device latches DI
          @tock : p0 <- 0, p2 <- d, shin
        }
        @htx  : push S                  ; DO during the command
        @hrx  : pull R1                 ; words to write
        tst   R1, R1
        jz    reads
        wcfg  SHCFG, L
ww:     @hrx  : pull S
.if DW > 8
        @hrx  : pullh S
.endif
        p2 <- d
        tsync
        loop {
          @tick : p0 <- 1
          @tock : p0 <- 0, p2 <- d, shin
        }
        add   R1, #-1
        jnz   ww
reads:  @hrx  : pull R1                 ; words to read
        tst   R1, R1
        jz    end
        wcfg  SHCFG, L
        p2 <- 0                         ; DI low while reading
.if NSM
        tsync
        @tick : p0 <- 1                 ; the wait clock
        @tock : p0 <- 0
.endif
rw:     tsync
        loop {
          @tick : p0 <- 1
          @tock : p0 <- 0, shin
        }
        @htx  : push S
.if DW > 8
        @htx  : pushh S
.endif
        add   R1, #-1
        jnz   rw
end:    tset  R2                        ; CS hold
        @tick : p1 <- 1
.if NSM
        jmp   xfer
.else
        p2 <- 0
        @hrx  : pull R1                 ; flags
        tst   R1, R1
        jz    xfer
        tset  R2                        ; CS low time
        @tick : p1 <- 0                 ; CS active again: DO shows the status
        li    R1, #TSV - 1
        tset  R1                        ; status valid time
        li    R1, #lo(POLLN)
        lih   R1, #hi(POLLN)
        @tick : nop
wait:   @htx  : jhi p3, ready           ; a guard in every pass (T6)
        add   R1, #-1
        jnz   wait
        @htx  : evt #3                  ; still busy
        jmp   off
ready:  @htx  : evt #2
off:    tset  R2
        @tick : p1 <- 1
        jmp   xfer
.endif
