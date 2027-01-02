// The C interface of the chip for JavaScript. Pads are uo | uio_out << 8 | uio_oe << 16, inputs ui | uio << 8 | rst_n << 16.
#include <cstdint>
#include <cstdlib>
#include "Vcleo.h"
#include "Vcleo___024root.h"
#include "verilated.h"
#define API extern "C" __attribute__((used, visibility("default")))
#define TOP(x) tt_um_notcleo_jspe__DOT__##x
#define ENG(e, x) TOP(g_eng__BRA__##e##__KET____DOT__u_eng__DOT__##x)

struct Chip {
  VerilatedContext ctx;
  Vcleo t{&ctx};
  int first = -1;
  void edge(int clk, int rst_n, int ena, int ui, int uio) {
    t.rst_n = rst_n; t.ena = ena; t.ui_in = ui; t.uio_in = uio; t.clk = clk;
    t.eval();
  }
  uint32_t pads() const { return t.uo_out | t.uio_out << 8 | t.uio_oe << 16; }
};
double sc_time_stamp() { return 0; }

API Chip *chip_new() { return new Chip; }
API void chip_free(Chip *c) { delete c; }

// one clock: rising and falling edge with the same inputs; returns the pads after it
API uint32_t chip_tick(Chip *c, uint32_t in) {
  int r = in >> 16 & 1, ui = in & 255, uio = in >> 8 & 255;
  c->edge(1, r, 1, ui, uio);
  c->edge(0, r, 1, ui, uio);
  return c->pads();
}
// up to n clocks with the same inputs, but not past a clock in which a pad changes; returns how many
API int chip_run(Chip *c, uint32_t in, int n) {
  uint32_t was = c->pads();
  for (int i = 1; i <= n; i++) if (chip_tick(c, in) != was) return i;
  return n;
}
// the same for two chips on one clock: until a pad of either changes
API int chip_pair(Chip *a, uint32_t ina, Chip *b, uint32_t inb, int n) {
  uint32_t wa = a->pads(), wb = b->pads();
  for (int i = 1; i <= n; i++) if ((chip_tick(a, ina) != wa) | (chip_tick(b, inb) != wb)) return i;
  return n;
}
API uint32_t chip_pads(Chip *c) { return c->pads(); }

// the 512 words of the program memory, and two words per engine: its status register (hostif.md), its instruction
API uint16_t *chip_mem(Chip *c) { return &c->t.rootp->TOP(u_mem__DOT__u_sram__DOT__mem)[0]; }
API void chip_engines(Chip *c, uint32_t *o) {
  auto *r = c->t.rootp;
  o[0] = r->ENG(0, stat); o[1] = r->ENG(0, u_seq__DOT__ir);
  o[2] = r->ENG(1, stat); o[3] = r->ENG(1, u_seq__DOT__ir);
  o[4] = r->ENG(2, stat); o[5] = r->ENG(2, u_seq__DOT__ir);
  o[6] = r->ENG(3, stat); o[7] = r->ENG(3, u_seq__DOT__ir);
}

// Replay of edges from..to-1 of a recording, 9 bytes per edge: clk | rst_n << 1 | ena << 2, ui, uio, the three pad bytes before
// the edge, and which of their bits Icarus knew. Returns how many edges had other pads. hide: falling edges get no inputs.
API int chip_replay(Chip *c, const uint8_t *rec, int from, int to, int hide) {
  int bad = 0;
  if (!from) c->first = -1;
  for (int i = from; i < to; i++) {
    const uint8_t *r = rec + 9 * i;
    uint32_t want = r[3] | r[4] << 8 | r[5] << 16, known = r[6] | r[7] << 8 | r[8] << 16;
    if (i >= 40 && ((c->pads() ^ want) & known) && (!bad++) && c->first < 0) c->first = i;
    bool none = hide && !(r[0] & 1);
    c->edge(r[0] & 1, r[0] >> 1 & 1, r[0] >> 2 & 1, none ? 0 : r[1], none ? 0 : r[2]);
  }
  return bad;
}
API int chip_first(Chip *c) { return c->first; }
