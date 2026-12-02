# UART options and layers (PROTOCOL_MATRIX 10, items 6.1-6.15)

Program/host only. 50 MHz, default slot map. Existing uart_tx.s / uart_rx.s get small `.if` options; default builds keep the same words. Everything longer is a small new program.

## Programs
| Item | Program (options) | Engines | Pins (default) |
|---|---|---|---|
| 6.1 RTS/CTS | uart_tx.s `CTS=1`; uart_rx.s `RTS=1` | 1 + 1 | CTS `ui_in[2]` (low = send), RTS `uo_out[1]` (low = send), PINS 3.1 |
| 6.4 mark/space | uart_tx.s / uart_rx.s `PARITY=3` (mark), `4` (space) | | |
| 6.2 9-bit multidrop | uart_md.s (RX; TX = uart_tx `DBITS=9`) | 1 | RXD `ui_in[7]` |
| 6.6 break, 6.8 DE, TX of 6.10 / 6.11 / 6.12 | uart_frm.s: framed TX with break, MAB, DE, CRC-16, frame gap | 1 | TXD `uo_out[0]`, DE `uo_out[1]` (high = drive) |
| 6.5 idle timeout, 6.11 Modbus RX | uart_gap.s (`MODBUS=1`: t1.5, t3.5, CRC-16) | 1 | RXD `ui_in[7]` |
| 6.12 DMX RX, break detect by length | uart_brk.s | 1 | RXD `ui_in[7]` |
| 6.7 majority + noise | uart_maj.s | 1 + G6 | RXD `ui_in[7]` |
| 6.3 half duplex, 6.14 SDI-12 | uart_hd.s (`OD`, `INV`) | 1 | one wire `uio[4]` |
| 6.9 IrDA SIR | irda_tx.s, irda_rx.s | 1 + 1 (+ G7) | TXD `uo_out[0]` (pulse high), RXD `ui_in[7]` (pulse low) |
| 6.10 LIN responder | lin_resp.s (controller: uart_frm + host) | 1 | TXD `uo_out[0]`, RXD `ui_in[7]` (LIN transceiver) |
| 6.13 MIDI | uart_tx / uart_rx `BAUD=31250`; host/uart_layers.py | | |
| 6.15 ISO 7816 T=0 | iso7816.s (`INVC=1` inverse convention) | 1 | I/O `uio[4]` od; card CLK and RST from the RP2350 |

## Wire methods
- CTS: condition cell `!CTS` as a level guard before a frame from idle; sampled again in the middle of the last stop bit (tock) before a back-to-back character. RTS: the byte is pushed at the last data sample; if that fills the TX FIFO, RTS goes off there (before the partner's mid-stop-bit look), and back on at `@htx`. A watcher on the start edge takes one more character from a late partner.
- Echo transmit (uart_hd, iso7816): `loop { @tock : shin ; @tick : p0 <- d }`, the sampled word replaces the sent one; compare gives collision detection.
- Gaps: one-shot timer from the stop sample (after a framing error: from the line going high), `@fall` in line, watcher on the tick; the next start edge restarts the periodic bit timer. Modbus: t1.5 then the rest of t3.5 as two one-shots; CRC-16 = shared LFSR with `lfen` (right form, 0xA001), residue 0 after the CRC bytes.
- Break detect: stop bit low and word 0, then the line still low once per bit up to the threshold. uart_brk tests the line level after the (blocking) break event; a full reply FIFO at a break sets OVR. lin_resp: one more sample at 10.5 bit, from every header state; while responding, the bus is checked at the middle and end of every stop bit it sends (a conflict releases it).
- Majority: three jump-on-pin samples around mid bit (compare moved by +-DELTA), sum in a register, result through signal flag G6 into `shin` (so PAR and the word counter work).
- IrDA TX: tick = pulse start, tock = pulse end (3/16 bit). RX: abort watcher on the pulse edge, its handler clears G7 and finishes the window (abort, not call: a bouncing pulse restarts it); `shin` of G7 once per bit window; a second watcher, switched to in one instruction, reports a pulse in the stop window; the byte is pushed after that window.
- ISO 7816: parity error answered by I/O low from 10.5 to 12 etu; the sender looks at 11 etu, repeats at most `NRETRY` times, then event and abort. The receiver signals at most `NRETRY` times in a row.

## Host protocol
| Program | Host -> chip | Chip -> host |
|---|---|---|
| uart_frm | per frame: BRK (bit times, 0 none), n lo, n hi, n bytes | evt 1 sent (DE off, gap over) |
| uart_gap | - | bytes; evt 1 framing, 2 parity; evt 3 idle. MODBUS: evt 6 t1.5 violation, evt 4 frame good / 5 frame bad at t3.5 |
| uart_brk | - | evt 3 break, bytes; evt 1 framing, 2 parity |
| uart_md | - | selected only: evt 4, address byte, data bytes; evt 1 framing |
| uart_maj | - | byte [evt 5 noise] [evt 2] [evt 1] |
| uart_hd | per frame: BRK, n, n bytes | received bytes (evt 1, 2); after a frame evt 6 sent or evt 5 collision (rest dropped) |
| irda_tx / irda_rx | bytes / - | - / bytes, evt 1 |
| lin_resp | response records written by WRMEM: PID, count, data + checksum | evt 3 published, evt 5 response released (bit error); evt 2 + PID + bytes (subscribed); evt 4 header error; evt 1 framing |
| iso7816 | per block: n, n bytes | bytes; after a block evt 6 sent or evt 7 failed; evt 8 receive gave up |

## Host work (host/uart_layers.py, MicroPython and CPython)
LIN protected ID, classic / enhanced checksum, controller frames, responder records; Modbus CRC and frames; DMX packets; MIDI running status; SDI-12 commands; ISO 7816 block framing and TS check.

## Rejected
Command bytes inside uart_tx's raw stream (changes the default protocol); CRC / checksum in registers per byte (host or LFSR does it); LIN responder on the host (response space against MicroPython latency); LIN on-chip checksum (the host writes the record, so it can add the byte); majority by three shifter samples (one tap, PAR would count all three); RTS toggled per character (the partner pauses every character); automatic ISO 7816 convention switch (a wrong-convention TS is a parity error; the host loads the other build and resets the card).
