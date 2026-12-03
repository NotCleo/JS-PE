; i2c_busw.s - I2C bus state watcher (i2c_options_design.md): bus busy / free on a signal flag, SMBus clock-low timeout,
;              stuck SDA. Runs beside i2c_mc.s (or any controller / target) on the same two lines
; words: 25 | clk/bit: external | max: 400 kHz (with i2c_mc.s, ISS) | engines: 1
; pins (inputs only, no .pad): p0 = SCL (uio[6]), p1 = SDA (uio[5])
; flags: G4 (GBUSY) = 1 from a START (UM10204 3.1.4) to the STOP; G5 (GSTK) = 1 while the bus is stuck: SCL held low
;        longer than TTO, or SDA low with SCL high and no clock for TTO; cleared when the line rises. One watcher serves
;        every controller on the chip
; events: 1 = SCL low longer than TTO (SMBus tTIMEOUT 25..35 ms; default 30 ms: devices must release the bus, the
;        watcher drives no pad: the host restarts a target engine), 2 = SDA stuck low (host: i2c_ctrl.s RECOV = 1),
;        3 = the stuck line rose again (not sent when SDA rises while SCL is high: that is a STOP, which only clears
;        the flags). No host bytes. Events never stall the watcher: with a full host FIFO they are dropped (OVR); the
;        flags are the state
; free: at a STOP at once; both lines high for IDLE after the program starts (50 us, the SMBus tHIGH,MAX) or for TTO
;       later (a controller that vanished without a STOP). Starts as busy: safe to load in the middle of a transfer
; timer: prescale 256 (5.12 us); every SCL fall restarts a one-shot of TTO (windowed sync, C = 0xFFFF); detection
;       TTO - 1 step .. TTO + 1 us after the fall. A START restarts it too (a stuck SDA looks like one)

.equ CLK_HZ,  50000000
.equ TTO_US,  30000             ; stuck limit, us (<= 335000)
.equ IDLE_US, 50                ; first free decision, us
.equ GBUSY,   4
.equ GSTK,    5
.equ TTO,     TTO_US * (CLK_HZ / 1000000) / 256 - 1
.equ IDLE,    (IDLE_US * (CLK_HZ / 1000000) + 255) / 256 - 1
.assert (TTO >= 1) & (TTO < 65535) & (IDLE >= 1) & (IDLE <= TTO), "TTO_US / IDLE_US"

.equ ENG,    3                  ; engine and load address: override with -D
.equ ORG,    0
.engine ENG
.init
        li    R0, #14 | (13 << 8)       ; BIND01: p0 = uio_in[6], p1 = uio_in[5]
        wcfg  BIND01, R0
        li    R0, #0x4A00               ; TCFG: prescale 256, windowed sync on the falling edge of p0
        wcfg  TCFG, R0
        li    R0, #TTO
        mov   P, R0
        li    R0, #0xFFFF
        mov   C, R0                     ; T < C always: every SCL fall restarts the one-shot
        li    R0, #0x1809               ; CC0: fall p1 & level p0, abort (START)
        wcfg  CC0, R0
        li    R0, #start
        wcfg  WV0, R0
        li    R0, #0x1805               ; CC1: rise p1 & level p0, abort (STOP)
        wcfg  CC1, R0
        li    R0, #stop
        wcfg  WV1, R0
        li    R1, #IDLE
        sset  #GBUSY
        sclr  #GSTK
        tset  R1
        watch #3
.entry boot
.code
.org ORG
boot:   @tick : jlo p0, bwait           ; first decision: free only if both lines are high
        jlo   p1, bwait
        jmp   free
bwait:  tset  P                         ; else judge after a full TTO
main:   @tick : jlo p0, scllow          ; no SCL fall for TTO
        jhi   p1, free                  ; both high that long: free
        sset  #GSTK
        evt   #2                        ; SDA stuck low
        @rise p1 : sclr #GSTK
        jmp   rel
scllow: sset  #GSTK
        evt   #1                        ; clock-low timeout
        @rise p0 : sclr #GSTK
rel:    evt   #3
        tset  R1                        ; free after IDLE if both lines stay high
        jmp   main
free:   sclr  #GBUSY
        jmp   main
start:  sset  #GBUSY                    ; watcher 0
        sclr  #GSTK
        tset  P
        jmp   main
stop:   sclr  #GBUSY                    ; watcher 1
        sclr  #GSTK
        jmp   main
