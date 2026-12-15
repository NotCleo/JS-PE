; rx_ring.inc - 10BASE-T RX slot ring (eth_rx.md 6, MEMMAP): RX_NS slots of RX_SW words (status word first) ending
; at RX_TOP - 1, claimed with .reserve. Include after cleo_mem.inc; override with -D RX_NS= / RX_SW= / RX_TOP=.
; The host writes ERXB = RX_B, ERXS = RX_SW | (RX_NS - 1) << 9 and zeroes every status word before ERXCFG en.
; With eth_tx.s in the same image its frame buffer must end below RX_B (-D FBUF_N=...).
.equ RX_TOP, MEM_DATA
.equ RX_NS,  2
.equ RX_SW,  64
.equ RX_B,   RX_TOP - RX_NS * RX_SW
.assert (RX_NS >= 1) & (RX_NS <= 8), "RX ring: NS 1..8"
.assert (RX_SW >= 3) & (RX_SW <= 511), "RX ring: SW 3..511"
.assert (RX_B >= 0) & (RX_TOP <= 512), "RX ring outside the memory"
.reserve RX_B, RX_NS * RX_SW
