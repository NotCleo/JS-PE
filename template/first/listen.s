; listen.s - receives start bit, 8 data bits, stop bit on ui_in[7] and sends each byte to the host
.equ  CLK_HZ, 50000000
.equ  BIT,    50
.engine 1
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0
        li    R0, #0x17
        wcfg  SHCFG, R0
        li    R0, #7
        wcfg  BIND01, R0
.entry wait
.code
.org  16
wait:   @fall p0 : tsync
        @tock : jhi p0, wait
        loop { @tock : shin }
        push  S
        @tock : jlo p0, bad
        .assume armed BIT - 6
        .deadline 1
        jmp   wait
bad:    evt   #1
        jmp   wait
