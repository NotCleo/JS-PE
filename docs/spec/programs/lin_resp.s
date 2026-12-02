; lin_resp.s - LIN responder: break (>= 11 bit), sync byte, protected identifier, response from a record table or
;              the frame forwarded to the host (uart_options_design.md)
; words: 74 (NREC 4) + NREC x 11 record words at REC | clk/bit: BIT | max: 20 kbaud (LIN) as written; 277 kbaud (BIT >= 180, NREC = 4, ISS)
; engines: 1 | pins: p0 = TXD (uo_out[0]) to a LIN transceiver, p1 = RXD (ui_in[7]; RXPIN)
; mem: NREC records of 11 words at REC (default 372..415), reserved here; the host writes them with WRMEM
;      (host/uart_layers.py lin_records): protected identifier (0x100 = empty), byte count 1..9, the bytes (data and
;      checksum, classic or enhanced: the host computes it)
; options: BAUD (nominal bus rate, no autobaud: +-2 %), NREC 1..4, RSP (>= 1: the response starts RSP + 1 bit times
;          plus the record search after the identifier's stop sample), REC
; host: no host bytes. After a break and a good sync: identifier matching a record (all 8 bits, so its parity is
;       checked): the response is sent, then evt 3 (evt 5 instead: bus dominant at the middle or end of a stop bit
;       it sends, the rest of the response is dropped; a data bit overridden alone is not seen); other identifier: evt 2, the identifier byte, then every byte on
;       the bus up to the next break (own parity and checksum check: host/uart_layers.py lin_parse, lin_pid_check,
;       lin_check_response). evt 4: sync byte not 0x55 or a framing error in the header; evt 1: framing error in a
;       forwarded byte (the byte before it). Nothing is forwarded before the first header
; break: stop bit low with word 0 and the line still low 10.5 bit after the start edge (an 11 bit break from a
;         sender 2 % fast is seen). In a header it is found in every state (evt 4 for the cut header). A break that
;         starts inside a forwarded byte which is not all zero from its start edge is not found

.equ CLK_HZ, 50000000
.equ BAUD,   19200
.equ PRE,    (CLK_HZ / BAUD > 65536) + (CLK_HZ / BAUD > 16 * 65536)
.equ DIV,    1 << (4 * PRE)
.equ BIT,    CLK_HZ / (BAUD * DIV)
.equ FRAC,   (CLK_HZ % (BAUD * DIV)) * 256 / (BAUD * DIV)
.equ RXPIN,  7
.equ NREC,   4
.equ RSP,    1
.equ REC,    372
.include "cleo_mem.inc"
.assert (NREC >= 1) & (NREC <= 4) & (RSP >= 1) & (RSP <= 255), "NREC / RSP"
.assert REC + NREC * 11 <= MEM_DATA, "records below the data map"

.equ ENG,    1                  ; engine and load address: override with -D
.equ ORG,    128
.reserve REC, NREC * 11
.engine ENG
.pad uo0, p0
.init
        li    R0, #BIT - 1
        mov   P, R0
        li    R0, #BIT - BIT / 2
        mov   C, R0                     ; tock = middle of each bit
.if FRAC | PRE
        li    R0, #FRAC | (PRE << 8)
        wcfg  TCFG, R0
.endif
        li    R0, #0x37                 ; SHCFG: 8 bits, LSB first, input p1
        wcfg  SHCFG, R0
        li    R0, #RXPIN << 8           ; BIND01: p1 = RXD
        wcfg  BIND01, R0
        li    R1, #0                    ; R1 = 1: forward received bytes
        p0 <- 1
.entry rx
.code
.org ORG
hlow:   evt   #4                        ; stop bit low in the header: an error, or the break of the next header
        jmp   low
serr:   li    R1, #0
        evt   #4
        jmp   rx
ferr:   tst   R1, R1
        jz    rx
        push  S
        evt   #1
        jmp   rx
rx:     @fall p1 : tsync
        @tock : jhi p1, rx
        loop  { @tock : shin }
        @tock : jlo p1, low
        tst   R1, R1
        jz    rx
        push  S
        jmp   rx
low:    tst   S, S
        jnz   ferr
        @tock : jhi p1, ferr            ; 10.5 bit: still low is a break
brk:    @rise p1 : nop                  ; its end
        li    R1, #0
        @fall p1 : tsync                ; sync byte
        @tock : jhi p1, serr
        loop  { @tock : shin }
        @tock : jlo p1, hlow
        cmp   S, #0x55
        jnz   serr
        @fall p1 : tsync                ; protected identifier
        @tock : jhi p1, serr
        loop  { @tock : shin }
        @tock : jlo p1, hlow
        li    R2, #lo(REC)
        lih   R2, #hi(REC)
        ld    R1, [R2]                  ; record search, unrolled: the step to the next guard stays bounded
        cmp   R1, S
        jz    resp
.if NREC > 1
        add   R2, #11
        ld    R1, [R2]
        cmp   R1, S
        jz    resp
.endif
.if NREC > 2
        add   R2, #11
        ld    R1, [R2]
        cmp   R1, S
        jz    resp
.endif
.if NREC > 3
        add   R2, #11
        ld    R1, [R2]
        cmp   R1, S
        jz    resp
.endif
        evt   #2                        ; not ours: forward the frame
        push  S
        li    R1, #1
        jmp   rx
resp:   ld    R0, [R2+1]!               ; byte count
        tsync
        li    R1, #RSP
rs:     @tick : nop                     ; response space
        add   R1, #-1
        jnz   rs
byte:   ld    S, [R2+1]!
        @tick : p0 <- 0
        loop  { @tick : p0 <- out }
        @tick : p0 <- 1                 ; stop bit
        @tock : jlo p1, berr            ; bit error: recessive sent, the bus is dominant
        add   R0, #-1
        jnz   byte
        @tick : jlo p1, berr            ; its end (also clears the edges of the echo)
        li    R1, #0
        @htx  : evt #3
        jmp   rx
berr:   evt   #5                        ; release: the rest is not sent; wait as after a break
        li    R1, #0
        jmp   brk
.org REC                                ; empty records (the host overwrites them)
        .word 0x100
.if NREC > 1
.org REC + 11
        .word 0x100
.endif
.if NREC > 2
.org REC + 22
        .word 0x100
.endif
.if NREC > 3
.org REC + 33
        .word 0x100
.endif
