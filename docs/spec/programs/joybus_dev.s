; joybus_dev.s - Joybus controller (device side): answers a console's identify and state commands on one open-drain
;                line. Added after the RTL freeze to show a protocol the chip was not made for (docs/10_demo_new_protocol.md)
; words: 90 | bit cell: 4 us = 200 clk | reply: first bit 5 us after the fall of the console's stop bit | engines: 1
; pins: p0 = DATA (uio[7], open drain, pull-up to 3.3 V outside)
; mem: 11 words before the code: identify reply, two report buffers
; host: 4 bytes per report, in wire order: buttons high, buttons low, stick X, stick Y. The chip repeats the last
;       complete report on every state command; before the first one it sends zeros (nothing pressed, stick centred).
;       Always 4 bytes: after a part of a report all later ones are shifted, until the program is loaded again
; events: 1 = report sent, 2 = identify sent, 3 = unknown command (after its byte), 4 = broken frame (stop bit read 0,
;         or TMO without a falling edge inside a frame: cut off, or line held low). Left out while the host FIFO is full
;         (with one free place the byte of an unknown command comes without its 3). A line that is low already when the
;         program starts to listen gives no event: it waits for the release
; wire: MSB first; every bit starts with a fall; 0 = 3 us low + 1 us high, 1 = 1 us low + 3 us high
; receive: a fall starts the one-shot timer (falls before the sample point are ignored); the level SMP later is the bit.
;          In idle the timer stands at 0, so T <> 0 means a frame has begun while a host byte was being stored
; commands: 0x00 and 0xFF identify, 0x01 state. Others get no reply; accessory commands (0x02, 0x03) are not built

.equ CLK_HZ, 50000000
.equ USC,   CLK_HZ / 1000000            ; clk per us
.equ SMP,   USC * 2                     ; sample point after the fall
.equ TRP,   USC * 4                     ; stop bit's fall -> start of the reply's 1 us grid (first fall 1 us later)
.equ TMO,   USC * 12                    ; no fall for this long: the frame is over
.equ ID0,   0x05                        ; identify reply: standard controller, no accessory
.equ ID1,   0x00
.equ ID2,   0x02
.assert (USC >= 40) & (USC <= 85), "40 MHz to 85 MHz"

.equ ENG,   0                           ; engine and load address: override with -D
.equ ORG,   0
.assert ((ORG & 7) == 0) & (ORG <= 240), "ORG"
.engine ENG
.pad uio7, p0, od
.init
        li    R0, #15
        wcfg  BIND01, R0                ; p0 = uio[7]
        li    R0, #0x0B0F
        wcfg  CC0, R0                   ; c0: a host byte is waiting, or the line is low
        li    R0, #0x1A0C
        wcfg  CC1, R0                   ; watcher 1: timer tick, abort
        li    R0, #cut
        wcfg  WV1, R0
        li    R0, #0x07
        wcfg  SHCFG, R0                 ; 8 bits, MSB first, input p0
        li    R1, #ORG + 3              ; R1: word before the report in use
        li    R2, #ORG + 7              ; R2: last word written of the other one
        p0 <- 1                         ; released
.entry listen
.code
.org ORG + 1
        .word ID0, ID1, ID2
        .word 0, 0, 0, 0                ; two reports; every block ends at an address that is 3 mod 4
        .word 0, 0, 0, 0
idle:   @c0   : jlo p0, rx
        .deadline SMP - 1               ; host byte: from here to the first sample, if the fall came just after
        pull  S
        st    S, [R2+1]!
        li    S, #3
        and   S, R2
        cmp   S, #3
        jnz   busy
        mov   S, R1                     ; fourth byte: swap the reports
        mov   R1, R2
        add   R1, #-4
        mov   R2, S
busy:   mov   S, T
        cmp   S, #0
        jz    idle
rx:     watch #2
        .deadline SMP - 1
        wrst
        loop { @tock : shin }
        @tock : jlo p0, bad             ; the console's stop bit reads 1
        .deadline TRP - SMP - 1         ; 0xFF: the reply is ready before its grid starts
        .deadline TRP - SMP - 1, reply  ; 0x00
        .deadline TRP - SMP - 1, state  ; 0x01
        watch #0
        li    R0, #ORG                  ; word before the identify reply
        cmp   S, #1
        jz    state
        jnc   reply
        cmp   S, #0xFF
        jnz   other
reply:  li    S, #0
        wcfg  TCFG, S                   ; our own falls leave the timer alone
        li    S, #USC - 1
        mov   P, S
        li    S, #TMO - TRP
        mov   C, S
        @tock : tsync                   ; from here one tick per us
        .deadline USC
byte:   ld    S, [R0+1]!
bit:    @tick : p0 <- 0
        @tick : p0 <- out
        @tick : nop
        @tick : p0 <- 1
        .deadline USC, bit
        .deadline USC, byte
        .deadline USC
        jw    bit
        li    S, #3
        and   S, R0
        cmp   S, #3
        jnz   byte
        @tick : p0 <- 0                 ; stop bit: 2 us low, then released
        @tick : nop
        @tick : p0 <- 1
        cmp   R0, #ORG + 3
        jz    ident
        jntx  listen
        evt   #1
listen: li    S, #TMO - 1               ; timer: one-shot, started by a fall of p0
        mov   P, S
        li    S, #TMO - SMP
        mov   C, S
        li    S, #0x4800
        wcfg  TCFG, S
        li    S, #1
        tset  S                         ; runs out at once: T = 0 in idle
        jmp   high                      ; not idle: a line that is low already is no first bit
ident:  jntx  listen
        evt   #2
        jmp   listen
state:  mov   R0, R1
        jmp   reply
other:  jntx  skip
        push  S
        jntx  skip
        evt   #3
skip:   @tick : nop                     ; the rest of the frame passes, until TMO after its last fall
        jmp   high
bad:    @never : nop                    ; the same, but ends in the watcher
cut:    watch #0
        jntx  high
        evt   #4
high:   jlo   p0, high                  ; line held low: wait for its release
        jmp   idle
