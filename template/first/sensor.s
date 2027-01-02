; sensor.s - an I2C sensor at address 0x48. Engine 0 speaks I2C, engine 1 makes the readings.
.equ  CLK_HZ, 50000000
.equ  ADDR,   0x48
.equ  BOX,    60

.engine 0
.pad  uio6, p0, od
.pad  uio5, p1, od
.init
        li    R0, #14 | (13 << 8)
        wcfg  BIND01, R0
        li    R0, #17
        wcfg  BIND23, R0
        li    R0, #0x27
        wcfg  SHCFG, R0
        li    R0, #0x1809
        wcfg  CC0, R0
        li    R0, #start
        wcfg  WV0, R0
        li    R0, #0x1805
        wcfg  CC1, R0
        li    R0, #idle
        wcfg  WV1, R0
        li    R1, #ADDR
        li    R2, #BOX
        watch #3
.entry idle
.code
.org  0
idle:   p0 <- 1, p1 <- 1
        @never : nop
start:  p0 <- 1, p1 <- 1
        wrst
        loop { @rise p0 : shin }
        .assume armed 8
        .deadline 14
        shr   R0, S
        cmp   R0, R1
        jnz   idle
        @fall p0 : p0 <- 0
        p1 <- 0
        jb    read
write:  p0 <- 1
        @fall p0 : p1 <- 1
        loop { @rise p0 : shin }
        @fall p0 : p0 <- 0
        p1 <- 0
        @htx  : push S
        jmp   write
read:   p0 <- 1
next:   @fall p0 : p0 <- 0
        p1 <- 1
        sset  #0
        @rise p2 : sclr #1
        ld    S, [R2]
        p1 <- out
        p0 <- 1
        loop { @fall p0 : p1 <- out }
        @fall p0 : p1 <- 1
        @rise p0 : jhi p1, idle
        jmp   next

.engine 1
.init
        li    R0, #16
        wcfg  BIND01, R0
        li    R0, #999
        mov   P, R0
        li    R1, #BOX
        li    R2, #0x19
.entry rest
.code
.org  40
rest:   @rise p0 : sclr #0
        tset  P
        @tick : nop
        st    R2, [R1]
        add   R2, #1
        sset  #1
        jmp   rest

.reserve BOX, 1
.org  BOX
        .word 0
