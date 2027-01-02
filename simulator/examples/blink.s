; blink.s - two lights that take turns while a switch is on
; words: 4 | engines: 1
; pins: p0 = uo_out[0], p1 = uo_out[6], p2 = ui_in[0], the switch
.equ CLK_HZ, 100000
.equ HZ,     2                  ; turns per second
.equ ENG,    0
.equ ORG,    0
.engine ENG
.pad uo0, p0
.pad uo6, p1
.init
        li    R0, #CLK_HZ / (2 * HZ) - 1
        mov   P, R0                     ; tick twice per turn
        li    R0, #0                    ; p2 = ui_in[0]
        wcfg  BIND23, R0
        li    R0, #0x0A02               ; CC0: level p2
        wcfg  CC0, R0
        p0 <- 1, p1 <- 0
        tsync
.entry wait
.code
.org ORG
wait:   @c0   : nop                     ; the switch is on
        @tick : p0 <- t                 ; both lights change
        p1 <- t
        jmp   wait
