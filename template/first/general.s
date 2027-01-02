; general.s - a program with every part that most programs use. Copy it, keep what you need, change the numbers.
; Engine 0 sends a greeting from a table, then each host byte. Engine 1 receives
; bytes on ui_in[7] and passes them to the host. Engine 2 tells the host how many have come.

; 1. constants: "-D BAUD=500000" on the command line replaces a value without an edit
.equ   CLK_HZ, 50000000
.equ   BAUD,   1000000
.equ   BIT,    CLK_HZ / BAUD
.equ   COUNT,  80                       ; addresses of the data words
.equ   HELLO,  81
.slots 0, 1, 2, 1                       ; 2. memory slots: in every 4 clocks engine 1 reads twice, 0 and 2 once

.engine 0                               ; 3. the sender
.pad   uo0, p0                          ; output: p0 drives uo_out[0]. Open drain would be: .pad uio5, p0, od
.init                                   ; 4. set-up, sent once by the host; takes no program memory
        li    R0, #BIT - 1
        mov   P, R0                     ; bit timer: a tick every BIT clocks
        li    R0, #0x17
        wcfg  SHCFG, R0                 ; shifter: 8 bits, lowest bit first
        li    R1, #HELLO - 1            ; address before the table
        li    R2, #3                    ; its length
        p0 <- 1                         ; the line rests at 1
.entry greet
.code
.org   0
greet:  tsync                           ; 5. start the timer: the first tick is one bit from now
table:  ld    S, [R1+1]!                ; 6. next word of the table; the address moves on
        add   R2, #-1                   ;    one less to do
        jmp   send
idle:   @hrx  : nop                     ; 7. wait until the host has sent a byte
        tsync
more:   pull  S                         ; 8. byte from the host into the shifter
send:   @tick : p0 <- 0                 ; 9. guard : operation. At the tick, drive the start bit
        loop { @tick : p0 <- out }      ; 10. one bit per tick; ends by itself after the last bit
        @tick : p0 <- 1                 ; stop bit
        .assume armed BIT - 5
        .deadline 26, table             ; 11. proven by the assembler: the way over "table" is ready in 26 clocks
        cmp   R2, #0
        jnz   table                     ; 12. jumps: is the table finished?
        jrx   more                      ; another byte waits: send it without a gap
        jmp   idle

.engine 1                               ; the receiver, at the same time on its own engine
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT / 2
        mov   C, R0                     ; @tock: half a bit after the tick, the middle of a bit
        li    R0, #0x17
        wcfg  SHCFG, R0
        li    R0, #7
        wcfg  BIND01, R0                ; 13. input: p0 listens to ui_in[7]
        li    R1, #COUNT
        li    R2, #0
.entry  wait
.code
.org   40
wait:   @fall p0 : tsync                ; 14. an edge starts the timer, so we follow the sender
        @tock : jhi p0, wait            ; only a glitch: start over
        loop { @tock : shin }           ; sample each bit in its middle
        push  S                         ; 15. byte to the host
        add   R2, #1
        st    R2, [R1]                  ; 16. shared word: any engine can read it
        sset  #0                        ; 17. signal flag 0: any engine can wait for it
        jmp   wait

.engine 2                               ; a third engine waits for the flag and reports the count
.init
        li    R0, #16
        wcfg  BIND01, R0                ; p0 listens to flag 0 (16 + 0)
        li    R1, #COUNT
.entry  watch
.code
.org   60
watch:  @rise p0 : sclr #0
        ld    R0, [R1]
        push  R0
        jmp   watch

.reserve COUNT, 4                       ; 18. data words: no other program may use them
.org   COUNT
        .word 0
.org   HELLO
        .word 0x48, 0x69, 0x21          ; "Hi!"
