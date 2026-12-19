; maple.s - SEGA Maple bus host: one request frame and its reply. Flexibility trial, pool row 14 (maple_design.md).
;           Not designed in.
; words: 138 | engines: 1
; pins: p0 = SDCKA (uio[6]), p1 = SDCKB (uio[7]); push-pull while sending, released else (external pull-ups)
; wire: the two lines take turns as clock: SDCKA falls: SDCKB is a data bit; SDCKB falls: SDCKA is the next one. MSB
;       first. Start: SDCKA low around 4 low pulses of SDCKB. End: SDCKB low around 2 low pulses of SDCKA
; rate: HALF clk from a data change to its clock edge, HALF on to the next change: 25 = 1 Mbit/s at 50 MHz
; host, per transfer: the frame in wire order without its checksum: n = 32-bit words after the first, source AP,
;       destination AP, command, 4 n data bytes (host/trial_layers.py maple_request). The chip adds the checksum (XOR)
; reply: the bytes of the reply frame, checksum included, then one event: 0 = checksum and end pattern right,
;       1 = checksum wrong, 2 = no reply or it stopped, end pattern included (TMO clk without an SDCKA edge), 3 = not 4
;       pulses in the start pattern, or more than 2 in the end pattern, or data in its place (sent when
;       the bus is quiet)
; late host: the frame waits between two bytes with its clock edges held back; nothing is lost
; limits (ISS, all 4 slot phases): TX every bit exact at HALF = 12, RX at 22 clk per bit, the
;       fastest tried. The next RX sampler is armed <= 10 clk after a sample inside a byte, <= 18 clk over a byte
;       end, <= 30 clk over the first byte's

.equ HALF,   25
.equ TMO,    50000              ; 1 ms
.equ PINA,   14                 ; bind source of uio[6]
.equ PINB,   15                 ; uio[7]

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    320
.engine ENG
.pad uio6, p0
.pad uio7, p1
.init
        li    R0, #PINA | (PINB << 8)
        wcfg  BIND01, R0
        li    R0, #0x0B10               ; CC1: SDCKA high or SDCKB low (guard only)
        wcfg  CC1, R0
        li    R0, #0x1A0C               ; CC0: tick, abort
        wcfg  CC0, R0
        p0 <- z
        p1 <- z
.entry idle
.code
.org ORG
idle:   watch #0
        li    R0, #0
        wcfg  TCFG, R0                  ; free-running ticks while sending
        mov   C, R0                     ; checksum
        li    R0, #HALF - 1
        mov   P, R0
        li    R2, #0x07                 ; SHCFG: 8 bits, MSB first, input SDCKA
        wcfg  SHCFG, R2
        @hrx  : pull S                  ; n
        mov   R1, S
        add   R1, #1
        shl   R1, R1
        shl   R1, R1                    ; bytes before the checksum
        p0 <- 1, p1 <- 1
        tsync
        @tick : p0 <- 0                 ; start pattern
        @tick : p1 <- 0
        @tick : p1 <- 1
        @tick : p1 <- 0
        @tick : p1 <- 1
        @tick : p1 <- 0
        @tick : p1 <- 1
        @tick : p1 <- 0
        @tick : p1 <- 1
        @tick : p0 <- 1
send:   xor   C, S
        @tick : p1 <- out, p0 <- 1      ; bit 7 on SDCKB
        @tick : p0 <- 0
        @tick : p0 <- out, p1 <- 1      ; bit 6 on SDCKA
        @tick : p1 <- 0
        @tick : p1 <- out, p0 <- 1
        @tick : p0 <- 0
        @tick : p0 <- out, p1 <- 1
        @tick : p1 <- 0
        @tick : p1 <- out, p0 <- 1
        @tick : p0 <- 0
        @tick : p0 <- out, p1 <- 1
        @tick : p1 <- 0
        @tick : p1 <- out, p0 <- 1
        add   R1, #-1                   ; Z: that was the last one; no carry: it was the checksum
        @tick : p0 <- 0
        @tick : p0 <- out, p1 <- 1
        @tick : p1 <- 0
        jz    sum
        jnc   fin
        @hrx  : pull S
        jmp   send
sum:    mov   S, C
        jmp   send
fin:    @tick : p0 <- 1                 ; end pattern
        @tick : p0 <- 0
        @tick : p0 <- 1
        @tick : p0 <- 0
        @tick : p0 <- 1
        @tick : p1 <- 1
        @tick : p0 <- z                 ; the bus is the device's
        p1 <- z
        li    R0, #TMO - 1
        mov   P, R0
        li    R0, #0x0C00               ; TCFG: restart on every SDCKA edge
        wcfg  TCFG, R0
        li    R0, #late
        wcfg  WV0, R0
        tsync
        watch #1
        li    R1, #0x27                 ; SHCFG: input SDCKB
        wcfg  SHCFG, R1
        @fall p0 : nop                  ; start pattern
        @fall p1 : jhi p0, wrong
        @fall p1 : jhi p0, wrong
        @fall p1 : jhi p0, wrong
        @fall p1 : jhi p0, wrong
        @rise p1 : nop
        @c1   : jlo p0, wrong           ; a fifth pulse: another pattern
        @fall p0 : shin                 ; first byte: n. A SHCFG write leaves S alone
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        push  S
        mov   C, S                      ; checksum
        mov   R0, S
        shl   R0, R0
        shl   R0, R0
        add   R0, #3                    ; 4 n + 4 bytes to come
recv:   @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        add   R0, #-1                   ; no carry: checksum byte
        @fall p0 : shin
        wcfg  SHCFG, R2
        @fall p1 : shin
        wcfg  SHCFG, R1
        push  S                         ; one byte per 400 clk: the FIFO has room, OVR otherwise
        xor   C, S                      ; carry kept
        jc    recv
        @fall p0 : jhi p1, wrong        ; end pattern
        @fall p0 : jhi p1, wrong
        @rise p0 : nop
endp:   jlo   p0, wrong                 ; a third pulse
        jlo   p1, endp
        tst   C, C
        jnz   bad
        @htx  : evt #0
        jmp   idle
bad:    @htx  : evt #1
        jmp   idle
late:   @htx  : evt #2
        jmp   idle
wrong:  li    R0, #quiet
        wcfg  WV0, R0
        @never : nop
quiet:  @htx  : evt #3
        jmp   idle
