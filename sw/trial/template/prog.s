; @ID@.s - TEMPLATE: replace everything but the header form. Now an 8N1 transmitter, one host byte per frame, LSB first.
; words: 8 | clk/bit: BIT (50) | rate: 1 Mbit/s | engines: 1
; pins: p0 = TXD (uo_out[0], push-pull), idle high
; host: one byte per frame; a waiting byte follows back to back
; grid: restarted after idle, kept while bytes wait
; spacing: one bit time between events; bound: next start-bit instruction armed <= 10 clk after the stop tick

.equ BIT,  50                   ; clk per bit
.equ ENG,  0                    ; engine and load address: override with -D
.equ ORG,  0
.engine ENG
.pad uo0, p0
.init
        li    R0, #BIT - 1
        mov   P, R0                     ; tick every BIT clk
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first
        wcfg  SHCFG, R0
        p0 <- 1                         ; idle level before the pad is enabled
.entry idle
.code
.org ORG
idle:   @hrx  : nop                     ; wait for the host
        tsync                           ; fresh bit grid
tx:     pull  S
        @tick : p0 <- 0                 ; start bit
        loop { @tick : p0 <- out }      ; data bits
        @tick : p0 <- 1                 ; stop bit
        .assume armed BIT - 5
        .deadline 10, tx
        jrx   tx                        ; another byte is waiting: back to back
        jmp   idle
