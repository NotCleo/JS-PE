; apa102.s - APA102 / SK9822 LED chain: clock and data, start frame, any LED count, end clocks (extras_design.md)
; words: 34 | SCK: 2 x HALF clk (HALF 6: 4.17 MHz; HALF >= 5 keeps the grid) | any LED count 0..65535 | engines: 1
; pins: p0 = CKI (uo_out[6]), p1 = DI (uo_out[7]); CKI idle low, DI changes at the fall, sampled at the rise
; mem: none
; host: per update: LED count (2 bytes, low first), then 4 bytes per LED in host/extras_layers.py apa102_frame order
;       (blue, 0xE0 | brightness, red, green: two 16-bit words, shifted MSB first)
; chip: start frame of 32 zero bits, the LED words, then (count / 32 + 3) x 16 zero bits (>= 32 + count / 2 clocks:
;       latches an SK9822 and pushes the data to the last APA102 of the chain)
; a late host only stretches a clock phase (clocked interface); between words one phase is longer than HALF
; bound: inside a word every guard is armed <= 5 clk after the previous tick

.equ HALF,  6
.assert (HALF >= 5) & (HALF <= 65536), "HALF >= 5"

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    16
.engine ENG
.pad uo6, p0
.pad uo7, p1
.init
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #0x0F                 ; SHCFG: 16 bits, MSB first
        wcfg  SHCFG, R0
        p0 <- 0
        p1 <- 0
.entry idle
.code
.org ORG
idle:   @hrx  : pull R0                 ; LED count
        @hrx  : pullh R0
        li    S, #0                     ; start frame
        call  send
        li    S, #0
        call  send
        mov   R1, R0
        cmp   R1, #0
        jz    end
led:    @hrx  : pull S                  ; blue, 0xE0 | brightness
        @hrx  : pullh S
        call  send
        @hrx  : pull S                  ; red, green
        @hrx  : pullh S
        call  send
        add   R1, #-1
        jnz   led
end:    shr   R0, R0
        shr   R0, R0
        shr   R0, R0
        shr   R0, R0
        shr   R0, R0
        add   R0, #3                    ; end words: count / 32 + 3
tail:   li    S, #0
        call  send
        add   R0, #-1
        jnz   tail
        p0 <- 0
        jmp   idle
send:   tsync                           ; each word on its own grid: no tick is carried over a pause
        loop { @tick : p1 <- out, p0 <- 0
               @tick : p0 <- 1 }
        @tick : p0 <- 1                 ; the loop ends on the 16th data edge: its clock
        ret
