; crc32.s - IEEE 802.3 CRC-32 (Ethernet FCS) of a host byte stream on the shared LFSR (eth_design.md)
; words: 19 | rate: 20 clk/byte (2.5 MB/s at 50 MHz), 14 solo (3.6 MB/s), host FIFO kept full (ISS) | engines: 1
; pins: none (the bits leave on padless p3) | mem: none (no cleo_mem.inc region)
; host: length (2 bytes, low first), then that many bytes -> CRC-32 (4 bytes, low first) = zlib.crc32 = the FCS in
;       wire order. Check: frame + its FCS gives the residue 0x2144DF1C. Length 0 gives 0x00000000
; method: right-form LFSR, POLY 0xEDB88320, preset 0xFFFFFFFF per message; each byte shifted out LSB first with
;       TAPCFG lfen (one LFSR step per bit); result = LFSR xor 0xFFFFFFFF
; limits: needs the shared LFSR alone (no can.s, usb_ls.s or other CRC user at the same time: any LFSR write blocks
;       a step); the host link (3 Mbaud: ~300 kB/s) is slower than the program. The bit loop is guarded by @htx
;       (a guarded loop has a static bound; it holds while the 4-byte reply FIFO is full, nothing is lost)

.equ ENG,    0                  ; engine and load address: override with -D
.equ ORG,    128
.engine ENG
.init
        li    R0, #0x8320               ; POLY = 0xEDB88320 (reflected 0x04C11DB7)
        wcfg  POLY_LO, R0
        li    R0, #0xEDB8
        wcfg  POLY_HI, R0
        li    R0, #1                    ; LFCFG: right form
        wcfg  LFCFG, R0
        li    R0, #0x17                 ; SHCFG: 8 bits, LSB first
        wcfg  SHCFG, R0
        li    R0, #0x08                 ; TAPCFG: lfen
        wcfg  TAPCFG, R0
        li    R2, #0xFFFF
.entry top
.code
.org ORG
top:    @hrx  : pull R1                 ; length
        @hrx  : pullh R1
        wcfg  LFSR_LO, R2               ; preset
        wcfg  LFSR_HI, R2
        tst   R1, R1
        jz    done
byte:   @hrx  : pull S
        loop  { @htx : p3 <- out }      ; 8 LFSR steps, LSB first (@htx: holds while the reply FIFO is full)
        add   R1, #-1
        jnz   byte
done:   rcfg  R0, LFSR_LO
        xor   R0, R2
        @htx  : push R0
        @htx  : pushh R0
        rcfg  R0, LFSR_HI
        xor   R0, R2
        @htx  : push R0
        @htx  : pushh R0
        jmp   top
