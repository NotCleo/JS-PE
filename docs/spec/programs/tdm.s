; tdm.s - TDM audio, 8 slots of 16 bits: transmitter (bus clock and frame sync master) and receiver (bus slave).
;         Flexibility trial, pool row 15 (tdm_design.md). Not designed in.
; words: TX 46, RX 13 | engines: 2
; pins: TX p0 = BCLK (uo_out[6]), p1 = FS (uo_out[7]), p2 = SD (uo_out[3]);
;       RX p0 = BCLK (ui_in[4]), p1 = FS (ui_in[5]), p2 = SD (ui_in[6])
; wire: SD and FS change on the falling BCLK edge and are sampled on the rising one; MSB first; FS is high for the one
;       bit before bit 15 of slot 1 (= the last bit of slot 8 of a running stream); 128 BCLK per frame
; rate: HALF + FRAC / 256 = half a BCLK period in clk; 24 + 106 / 256 = 1.024 MHz (8 kHz frames) at 50 MHz
; TX host: 16 bytes per frame, slot 1 first, each slot low byte first. BCLK starts with the first byte and never stops.
;       No byte at a frame start: one silent frame (all 0). A byte missing inside a frame stretches BCLK
; RX host: the same 16 bytes per frame (each slot HIGH byte first), then event 0. Event 1: FS came inside a byte, the
;       partial byte is dropped. The host counts 16 bytes before event 0; another number is a damaged frame
; RX: any FS length; only its rising edge counts (watcher 0). Bytes before the first FS are not sent
; rate limits (ISS, default slot map, all 4 slot phases): TX every half period exact for HALF >= 15 (1.67 MHz), average
;       rate kept with half periods 4..16 clk down to HALF 11 (2.27 MHz); RX up to 2.5 MHz (half period 10 clk) tested

.equ HALF,   24
.equ FRAC,   106

; ---------------- transmitter ----------------
.equ ENG_TX, 0                  ; engines and load addresses: override with -D
.equ ORG_TX, 16
.engine ENG_TX
.pad uo6, p0
.pad uo7, p1
.pad uo3, p2
.init
        li    R0, #HALF - 1
        mov   P, R0
        li    R0, #FRAC
        wcfg  TCFG, R0
        li    R1, #0x0F                 ; SHCFG: 16 bits, MSB first
        li    R2, #0x0D                 ; SHCFG: 14 bits (middle of slot 8)
        wcfg  SHCFG, R1
        p0 <- 1                         ; BCLK idles high: the first tick is a falling edge
        p1 <- 0
        p2 <- 0
.entry idle
.code
.org ORG_TX
idle:   @hrx  : nop
        tsync
fsync:  @tick : p2 <- 0, p0 <- 0        ; a lone FS bit: before the first frame, and the end of a silent one
        p1 <- 1
last:   @tick : p0 <- 1                 ; FS is sampled here
frame:  jnrx  quiet
        pull  S
        @hrx  : pullh S
        @tick : p1 <- 0, p0 <- 0        ; slot 1, bit 15
        p2 <- d
        li    R0, #6                    ; slots 2..7
        @tick : p0 <- 1, shin
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
slot:   @hrx  : pull S
        @hrx  : pullh S
        @tick : p2 <- d, p0 <- 0        ; bit 15
        add   R0, #-1
        @tick : p0 <- 1, shin
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
        jnz   slot
        @hrx  : pull S                  ; slot 8
        @hrx  : pullh S
        @tick : p2 <- d, p0 <- 0        ; bit 15
        shr   S, S                      ; CY = bit 0, bits 14..1 in a 14-bit word
        wcfg  SHCFG, R2
        @tick : p0 <- 1
        loop { @tick : p2 <- d, p0 <- 0
               @tick : p0 <- 1, shin }
        jc    one
        @tick : p2 <- 0, p0 <- 0        ; bit 0 with FS
        jmp   fs
one:    @tick : p2 <- 1, p0 <- 0
fs:     p1 <- 1
        wcfg  SHCFG, R1
        jmp   last
quiet:  @tick : p1 <- 0, p0 <- 0        ; silent frame: 127 bits here, the last one at fsync
        p2 <- 0
        li    R0, #126
        @tick : p0 <- 1
qbit:   @tick : p0 <- 0
        add   R0, #-1
        @tick : p0 <- 1
        jnz   qbit
        jmp   fsync

; ---------------- receiver ----------------
.equ ENG_RX, 1
.equ ORG_RX, 80
.engine ENG_RX
.init
        li    R0, #0x0504               ; BIND01: p0 = ui_in[4], p1 = ui_in[5]
        wcfg  BIND01, R0
        li    R0, #6                    ; BIND23: p2 = ui_in[6]
        wcfg  BIND23, R0
        li    R2, #0x0247               ; SHCFG: 8 bits, MSB first, input p2, auto-push
        li    R0, #0x1A05               ; CC0: rise p1 (FS), abort
        wcfg  CC0, R0
        li    R0, #sync
        wcfg  WV0, R0
.entry hunt
.code
.org ORG_RX
hunt:   @rise p1 : nop                  ; first FS
        @rise p0 : nop                  ; the bit under FS belongs to the frame before
        watch #1
start:  wcfg  SHCFG, R2                 ; bit 15 of slot 1 is next
data:   loop { @rise p0 : shin }        ; completed bytes go to the host inside the loop
        push  S                         ; host FIFO full: the byte is dropped, OVR reports it
        jmp   data
sync:   @rise p0 : shin                 ; FS rose: one more bit in this frame
        jw    part
        @htx  : evt #0
        jmp   start
part:   @htx  : evt #1
        jmp   start
