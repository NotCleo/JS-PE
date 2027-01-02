; hello.s - my first program: sends each host byte as start bit, 8 data bits, stop bit
.equ  CLK_HZ, 50000000
.equ  BIT,    50
.pad  uo0, p0
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #0x17
        wcfg  SHCFG, R0
        p0 <- 1
.entry idle
.code
idle:   @hrx  : nop
        tsync
send:   pull  S
        @tick : p0 <- 0
        loop { @tick : p0 <- out }
        @tick : p0 <- 1
        .assume armed BIT - 5
        .deadline 10, send
        jrx   send
        jmp   idle
