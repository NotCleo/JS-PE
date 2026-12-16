; uart_echo.s - UART echo on the chip alone: RX (E1) -> ring -> TX (E0); sends a greeting first. FPGA demo image 0
; engines: 2 | flag: G0 | pins: E1 p0 = RXD (ui_in[7]), E0 p0 = TXD (uo_out[0]); 8N1
; RX half and ring as bridge_uart_spi.s (bit 15 = 1: slot free). Event 1 = framing error, 2 = ring full (byte dropped)

.equ CLK_HZ, 50000000
.equ BAUD,   115200
.equ UBIT,   (CLK_HZ + BAUD / 2) / BAUD
.include "cleo_mem.inc"
.equ N,      BR_RING_N
.equ FREE,   0x8000
.equ RING,   BR_RING
.assert (N == 32) & (RING + N == 512), "ring written out for 32 slots, ends at 511"
.equ PTR0,   0x10000 - N
.equ HELLO,  16                 ; greeting characters already in the ring

.engine 1
.init
        li    R0, #UBIT - 1
        mov   P, R0
        li    R0, #UBIT - UBIT / 2
        mov   C, R0                     ; tock = bit middle
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first, input p0
        wcfg  SHCFG, R0
        li    R0, #7
        wcfg  BIND01, R0                ; p0 = ui_in[7]
        li    R2, #PTR0 + HELLO - 1     ; WP, advanced before use
        li    R0, #PTR0                 ; wrap mask
.entry rx
.engine 0
.pad uo0, p0
.init
        li    R0, #UBIT - 1
        mov   P, R0
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first
        wcfg  SHCFG, R0
        li    R0, #16 << 8              ; p1 = G0
        wcfg  BIND01, R0
        li    R0, #0xA01                ; CC0 = level of p1
        wcfg  CC0, R0
        li    R1, #PTR0                 ; RP
        li    R0, #PTR0                 ; wrap mask
        p0 <- 1
.entry xfer
.code
.org 0
park:   halt                            ; reset PC = 0: a RUN without EXEC stops here
        jmp   park
.engine 1
.code
rx:     @fall p0 : tsync
        @tock : jhi p0, rx              ; high in the middle of the start bit = glitch
        loop { @tock : shin }
        add   R2, #1
        or    R2, R0                    ; 0 after 0xFFFF -> PTR0
        ld    R1, [R2]
        shl   R1, R1                    ; CY = slot free
        jnc   ovr
        st    S, [R2]
        sset  #0
stop:   @tock : jlo p0, ferr
        jmp   rx
ferr:   evt   #1
        jmp   rx
ovr:    evt   #2
        add   R2, #-1
        jmp   stop
.engine 0
.code
xfer:   ld    S, [R1]
        shl   R2, S
        jnc   take
        sclr  #0
        ld    S, [R1]                   ; again after the clear: a same-clock sset is not lost
        shl   R2, S
        jnc   take
        @c0   : nop
        jmp   xfer
take:   st    R0, [R1]                  ; slot free
        add   R1, #1
        or    R1, R0
        tsync
        @tick : p0 <- 0                 ; start bit
        loop { @tick : p0 <- out }
        @tick : p0 <- 1                 ; stop bit
        @tick : nop
        jmp   xfer
cend:
.reserve RING, N
.org RING
        .word 67, 108, 101, 111, 32, 70, 80, 71, 65, 32, 101, 99, 104, 111, 13, 10      ; "Cleo FPGA echo\r\n"
        .word FREE, FREE, FREE, FREE, FREE, FREE, FREE, FREE
        .word FREE, FREE, FREE, FREE, FREE, FREE, FREE, FREE
.assert cend <= RING, "code overlaps the ring"
