#!/usr/bin/env python3
# usage: x_sat.py <netlist.v> <liberty> <recording> ...   (D637); recordings: scripts/x_rec.py
# Do the pads depend on the unknown bits of an X power-up? The netlist becomes AND gates, inverters and registers (yosys,
# as in neteq.py) and runs on the recorded inputs from a power-up in which every register and every SRAM bit is unknown.
# Two values per net: (1) three-valued, 0 / 1 / unknown, never wrong but pessimistic at a multiplexer, like the cell models;
# (2) 64 random power-ups. A register input that is unknown in (1) but the same in all of (2) is decided: over every value of
# the unknown registers in its cone, can it be the other value? No: it is known from there on. Yes: it stays unknown.
# So a pad with a known value has it for every power-up state (proven); a pad that differs in (2) is a real dependency.
# First, per recording with a register dump, the one-clock question: the state before the first X pad, its X bits free.
# With ui_in made unknown for 50 clocks the pads must depend on it (the check can fail).
# Every decision "no" is written out and checked again by a SAT solver (yosys-abc), all in one problem.
import json
import os
import re
import subprocess
import sys

TOP, SRAM = "tt_um_notcleo_jspe", "RM_IHPSG13_1P_512x16_c2_bm_bist"
B = os.environ.get("X_SAT_DIR", "build/xsat")
PADS = ["%s[%d]" % (p, k) for p in ("uo_out", "uio_out", "uio_oe") for k in range(7, -1, -1)]
INS = [("rst_n", 0), ("ena", 0)] + [(p, k) for p in ("ui_in", "uio_in") for k in range(7, -1, -1)]
FALL = len(INS) + 1                                         # input 19: uio_in[2] at the falling edge

ENGINE = r"""
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <stdint.h>
typedef uint64_t u64;
typedef uint32_t u32;
enum { NI = 19, ND = 16, NO = 24, MAXV = 26 };
static u32 nf, na, n0, nn, *aa, *ab, *fd, *fneg, sp[28], out[NO];   /* sp: MEN WEN REN ADDR[9] DIN[16] */
static uint8_t *P;                                                   /* P[lit]: the literal can be 1 */
static u64 *W, *S, seed = 88172645463325252ull;
static uint8_t *SP;
static u64 rnd(void) { seed ^= seed << 13; seed ^= seed >> 7; seed ^= seed << 17; return seed * 2685821657736338717ull; }
static u32 rd(FILE *f) { u32 x; if (fread(&x, 4, 1, f) != 1) exit(3); return x; }
static void eval(void) {
  for (u32 i = 0; i < na; i++) {
    u32 a = aa[i], b = ab[i], o = 2 * (n0 + i);
    P[o] = P[a] & P[b]; P[o + 1] = P[a ^ 1] | P[b ^ 1];
    W[o] = W[a] & W[b]; W[o + 1] = ~W[o];
  }
}
static void leaf(u32 i, int p, int n, u64 w) { P[2 * i] = p; P[2 * i + 1] = n; W[2 * i] = w; W[2 * i + 1] = ~w; }
#define ISX(l) (P[l] & P[(l) ^ 1])

/* one decision: can literal l be !v? cone of unknown nodes, exhaustive over its unknown leaves */
static u32 *cone, nc, var[4096], nv, *mark, stamp, *stk;
static u64 *T, queries, distinct, yes_, wide, maxv;
typedef struct { u64 k; int r; } memo;
static memo *M; enum { MS = 1 << 22 };
static FILE *cert;
static void collect(u32 l) {
  u32 sn = 0; nc = nv = 0; stamp++;
  stk[sn++] = l >> 1;
  while (sn) {
    u32 x = stk[sn - 1];
    if (mark[x] == stamp) { sn--; continue; }
    if (x < n0) { mark[x] = stamp; sn--; if (nv < 4096) var[nv++] = x; continue; }
    u32 a = aa[x - n0], b = ab[x - n0], pend = 0;
    if (ISX(a) && mark[a >> 1] != stamp) { stk[sn++] = a >> 1; pend = 1; }
    if (ISX(b) && mark[b >> 1] != stamp) { stk[sn++] = b >> 1; pend = 1; }
    if (!pend) { mark[x] = stamp; cone[nc++] = x; sn--; }
  }
}
static u64 val(u32 l) { u64 w = ISX(l) ? T[l >> 1] : (P[l & ~1u] ? ~0ull : 0); return l & 1 ? ~w : w; }
static int fixed(u32 l, int v) {                                     /* 1: l == v for every value of the unknown leaves */
  static const u64 pat[6] = { 0xAAAAAAAAAAAAAAAAull, 0xCCCCCCCCCCCCCCCCull, 0xF0F0F0F0F0F0F0F0ull,
                              0xFF00FF00FF00FF00ull, 0xFFFF0000FFFF0000ull, 0xFFFFFFFF00000000ull };
  queries++;
  collect(l);
  u64 h = 1469598103934665603ull ^ l * 31 ^ v;
  for (u32 i = 0; i < nc; i++) {
    u32 a = aa[cone[i] - n0], b = ab[cone[i] - n0];
    h = (h ^ (cone[i] * 9ull + ISX(a) * 1 + P[a] * 2 + ISX(b) * 4 + P[b] * 8)) * 1099511628211ull; h ^= h >> 29;
  }
  for (u32 i = 0; i < nv; i++) { h = (h ^ var[i]) * 1099511628211ull; h ^= h >> 31; }
  if (!h) h = 1;
  memo *m = &M[h & (MS - 1)];
  if (m->k == h) return m->r;
  distinct++;
  if (nv > maxv) maxv = nv;
  int r = 1;
  for (int k = 0; k < 256 && r; k++) {                               /* random first: finds most "yes" at once */
    for (u32 i = 0; i < nv; i++) T[var[i]] = rnd();
    for (u32 i = 0; i < nc; i++) T[cone[i]] = val(aa[cone[i] - n0]) & val(ab[cone[i] - n0]);
    if (val(l) != (v ? ~0ull : 0)) r = 0;
  }
  if (r && nv > MAXV) { wide++; r = 0; }                             /* not decided: stays unknown, which is safe */
  if (r) {
    u64 n = nv > 6 ? 1ull << (nv - 6) : 1;
    for (u64 k = 0; k < n && r; k++) {
      for (u32 i = 0; i < nv; i++) T[var[i]] = i < 6 ? pat[i] : (k >> (i - 6) & 1) ? ~0ull : 0;
      for (u32 i = 0; i < nc; i++) T[cone[i]] = val(aa[cone[i] - n0]) & val(ab[cone[i] - n0]);
      if (val(l) != (v ? ~0ull : 0)) r = 0;
    }
  }
  if (r && cert) {                                                   /* the decision, for the SAT solver */
    fprintf(cert, "Q %u %d %u\n", l, v, nc);
    for (u32 i = 0; i < nc; i++) {
      u32 q[2] = { aa[cone[i] - n0], ab[cone[i] - n0] };
      fprintf(cert, "%u", cone[i]);
      for (int j = 0; j < 2; j++) if (ISX(q[j])) fprintf(cert, " %u", q[j]); else fprintf(cert, " c%d", P[q[j]]);
      fprintf(cert, "\n");
    }
  }
  yes_ += r;
  m->k = h; m->r = r;
  return r;
}
static int decide(u32 l) {                                           /* the literal may become known; returns still unknown */
  if (!ISX(l)) return 0;
  u64 w = W[l];
  if (w && ~w) return 1;                                             /* two power-ups differ: a real unknown */
  int v = w & 1;
  if (!fixed(l, v)) return 1;
  P[l] = v; P[l ^ 1] = !v;                                           /* holds for this clock's evaluation */
  return 0;
}

static uint16_t mp[512], mn[512], dp, dn;                            /* SRAM words: can be 1, can be 0 */
static u64 mw[512][16], dw[16];
static void sram(void) {
  decide(sp[0]);
  if (P[sp[0]]) for (int i = 1; i < 28; i++) decide(sp[i]);
  int men = P[sp[0]], menx = P[sp[0] ^ 1], wen = P[sp[1]], wenx = P[sp[1] ^ 1], ren = P[sp[2]], renx = P[sp[2] ^ 1];
  uint16_t ip = 0, in = 0, op = 0, on = 0;
  for (int k = 0; k < 16; k++) { ip |= P[sp[12 + k]] << k; in |= P[sp[12 + k] ^ 1] << k; }
  if (men) {
    for (u32 a = 0; a < 512; a++) {
      int hit = 1, sure = !menx;
      for (int k = 0; k < 9 && hit; k++) {
        u32 l = sp[3 + k] ^ !(a >> k & 1);
        if (!P[l]) hit = 0;
        if (P[l ^ 1]) sure = 0;
      }
      if (!hit) continue;
      if (wenx) { op |= mp[a]; on |= mn[a]; }                        /* a read may see this word */
      if (wen) {
        if (sure && !wenx) { mp[a] = ip; mn[a] = in; }
        else { mp[a] |= ip; mn[a] |= in; }
      }
    }
    if (wen) { op |= ip; on |= in; }                                 /* write-through */
    if (ren) {
      if (menx || renx) { dp |= op; dn |= on; } else { dp = op; dn = on; }
    }
  }
  /* the 64 power-ups */
  u64 g[28]; int same = 1;
  for (int i = 0; i < 28; i++) g[i] = W[sp[i]];
  for (int i = 0; i < 12; i++) if (g[i] && ~g[i]) same = 0;
  if (same) {
    if (!g[0]) return;
    u32 a = 0; for (int k = 0; k < 9; k++) a |= (g[3 + k] & 1) << k;
    if (g[1]) { memcpy(mw[a], g + 12, 128); if (g[2]) memcpy(dw, g + 12, 128); }
    else if (g[2]) memcpy(dw, mw[a], 128);
  } else for (int j = 0; j < 64; j++) {
    u64 b = 1ull << j;
    if (!(g[0] & b)) continue;
    u32 a = 0; for (int k = 0; k < 9; k++) a |= (g[3 + k] >> j & 1) << k;
    for (int k = 0; k < 16; k++) {
      if (g[1] & b) mw[a][k] = (mw[a][k] & ~b) | (g[12 + k] & b);
      if (g[2] & b) dw[k] = (dw[k] & ~b) | (mw[a][k] & b);
    }
  }
}

int main(int c, char **v) {                                          /* tables, recording, certificate, [state n] */
  FILE *f = fopen(v[1], "rb");
  nf = rd(f); na = rd(f); n0 = 1 + NI + ND + nf; nn = n0 + na;
  aa = malloc(4 * na); ab = malloc(4 * na); fd = malloc(4 * nf); fneg = malloc(4 * nf);
  for (u32 i = 0; i < na; i++) { aa[i] = rd(f); ab[i] = rd(f); }
  for (u32 i = 0; i < nf; i++) { fd[i] = rd(f); fneg[i] = rd(f); }
  for (int i = 0; i < 28; i++) sp[i] = rd(f);
  for (int i = 0; i < NO; i++) out[i] = rd(f);
  P = calloc(2 * nn, 1); W = calloc(2 * nn, 8); S = malloc(8 * nf); SP = malloc(2 * nf);
  T = malloc(8 * nn); cone = malloc(4 * nn); mark = calloc(nn, 4); stk = malloc(8 * nn); M = calloc(MS, sizeof(memo));
  cert = fopen(v[3], "a");
  leaf(0, 0, 1, 0);
  FILE *r = fopen(v[2], "r");
  char in[64], o[64], prev[64] = "";
  if (c > 5) {                                                       /* one clock: v[4] = state, v[5] = inputs of that clock */
    for (int i = 0; i < NI; i++) leaf(1 + i, v[5][i] != '0', v[5][i] != '1', rnd());
    for (int i = 0; i < ND; i++) { char x = v[4][nf + 15 - i]; leaf(1 + NI + i, x != '0', x != '1', x == '1' ? ~0ull : x == '0' ? 0 : rnd()); }
    for (u32 i = 0; i < nf; i++) { char x = v[4][i]; leaf(1 + NI + ND + i, x != '0', x != '1', x == '1' ? ~0ull : x == '0' ? 0 : rnd()); }
    eval();
    for (int i = 0; i < NO; i++) {
      u32 q = out[i];                                                /* pad = register, maybe inverted */
      u32 l = fd[(q >> 1) - 1 - NI - ND] ^ (q & 1);
      if (!ISX(l)) continue;
      collect(l);
      u32 bits = nv;
      int s = decide(l);
      printf("ONE %d %u %s\n", i, bits, s ? "can differ" : P[l] ? "1" : "0");
    }
    return 0;
  }
  for (u32 i = 0; i < nf; i++) leaf(1 + NI + ND + i, 1, 1, rnd());
  memset(mp, 255, 1024); memset(mn, 255, 1024); dp = dn = 0xFFFF;
  for (int a = 0; a < 512; a++) for (int k = 0; k < 16; k++) mw[a][k] = rnd();
  for (int k = 0; k < 16; k++) dw[k] = rnd();
  long n = 0, known = 0, real = 0, undecided = 0, fixedx = 0, wrong = 0, firstk = -1;
  int more = 1;
  while (more) {
    more = fscanf(r, "%63s %63s", in, o) == 2;
    for (int i = 0; i < NI && more; i++) leaf(1 + i, in[i] != '0', in[i] != '1', in[i] == '1' ? ~0ull : in[i] == '0' ? 0 : rnd());
    for (int k = 0; k < 16; k++) leaf(1 + NI + k, dp >> k & 1, dn >> k & 1, dw[k]);
    eval();
    for (int i = 0; i < NO && n; i++) {                              /* pads after the previous clock */
      u32 l = out[i];
      char e = prev[i];
      if (ISX(l)) { if (W[l] && ~W[l]) real++; else undecided++; printf("PADX %ld %d %s\n", n - 1, i, W[l] && ~W[l] ? "real" : "undecided"); }
      else {
        known++;
        if (firstk < 0 && i == 0) firstk = n - 1;
        if (e == 'x' || e == 'X') { fixedx++; if (fixedx <= 40) printf("RESOLVED %ld %d %d\n", n - 1, i, P[l]); }
        else if (P[l] != e - '0') { wrong++; if (wrong <= 5) printf("WRONG %ld %d\n", n - 1, i); }
      }
    }
    if (!more) break;
    memcpy(prev, o, 64);
    for (u32 i = 0; i < nf; i++) decide(fd[i]);
    for (u32 i = 0; i < nf; i++) { u32 l = fd[i]; SP[2 * i] = P[l]; SP[2 * i + 1] = P[l ^ 1]; S[i] = W[l]; }
    sram();
    for (u32 i = 0; i < nf; i++) leaf(1 + NI + ND + i, SP[2 * i], SP[2 * i + 1], S[i]);
    n++;
  }
  long xr = 0, xl = 0; for (u32 i = 0; i < nf; i++) if (ISX(2 * (1 + NI + ND + i))) { u64 w = W[2 * (1 + NI + ND + i)]; xr++; xl += !(w && ~w); }
  printf("SUM clocks %ld known %ld real %ld undecided %ld resolved %ld wrong %ld first %ld queries %llu distinct %llu no %llu wide %llu maxbits %llu xregs %ld xregs_equal %ld\n",
         n, known, real, undecided, fixedx, wrong, firstk, (unsigned long long)queries, (unsigned long long)distinct,
         (unsigned long long)yes_, (unsigned long long)wide, (unsigned long long)maxv, xr, xl);
  return 0;
}
"""


def run(cmd, log=None):
    r = subprocess.run(cmd, capture_output=True, text=True)
    if log:
        open("%s/%s" % (B, log), "w").write(r.stdout + r.stderr)
    if r.returncode:
        sys.exit("%s failed\n%s" % (cmd[0], (r.stdout + r.stderr)[-1500:]))
    return r.stdout


def tables(net, lib):
    # netlist -> AND / NOT / register graph -> build/xsat/net.bin; returns the register names in netlist order
    ys = ["read_liberty -ignore_miss_func " + lib, "read_verilog src/%s_bb.v" % SRAM, "read_verilog " + net,
          "hierarchy -check -top " + TOP, "flatten", "simplemap", "opt_expr", "async2sync", "opt_expr",
          "dfflegalize -cell $_DFF_P_ x -cell $_DFF_N_ x", "aigmap", "opt_clean", "write_json %s/net.json" % B]
    open(B + "/net.ys", "w").write("\n".join(ys) + "\n")
    run(["yosys", "-q", "-s", B + "/net.ys"], "yosys.log")
    m = json.load(open(B + "/net.json"))["modules"][TOP]
    regs = [x.group(1).strip().lstrip("\\") for x in re.finditer(r"^ sg13cmos5l_s?dfr\w+ (\\\S+|\w+) \(", open(net).read(), re.M)]
    ff, drv, sram = {}, {}, None
    for n, c in m["cells"].items():
        k = c["connections"]
        if c["type"].startswith("$_DFF_"):
            ff[re.match(r"\$flatten\\(.*?)\.\$auto\$", n).group(1).strip().lstrip("\\")] = c
        elif c["type"] in ("$_AND_", "$_NOT_"):
            drv[k["Y"][0]] = c
        elif c["type"] == SRAM:
            sram = k
        else:
            assert c["type"] == "$scopeinfo", c["type"]
    assert set(ff) == set(regs) and len(ff) == len(regs), "registers of the netlist and of yosys differ"
    lit = {"0": 0, "1": 1}
    leaves = [m["ports"][p]["bits"][k] for p, k in INS] + ["fall"] + sram["A_DOUT"] + [ff[r]["connections"]["Q"][0] for r in regs]
    for i, b in enumerate(leaves):
        assert b not in lit, "net driven twice"
        lit[b] = 2 * (i + 1)
    ands, seen = [], {}

    def get(b0):
        st = [b0]
        while st:
            b = st[-1]
            if b in lit:
                st.pop()
                continue
            c = drv[b]
            ins = [c["connections"][p][0] for p in ("A", "B") if p in c["connections"]]
            todo = [x for x in ins if x not in lit]
            if todo:
                st += todo
                continue
            if c["type"] == "$_NOT_":
                lit[b] = lit[ins[0]] ^ 1
            else:
                x, y = sorted((lit[ins[0]], lit[ins[1]]))
                if x == 0 or x == y ^ 1:
                    lit[b] = 0
                elif x == 1 or x == y:
                    lit[b] = y
                else:
                    if (x, y) not in seen:
                        ands.append((x, y))
                        seen[x, y] = 2 * (len(leaves) + len(ands))
                    lit[b] = seen[x, y]
            st.pop()
        return lit[b0]

    def edge(b):                                            # clock pin: 0 = clk, 1 = inverted clk, traced to the port
        inv = 0
        while b != m["ports"]["clk"]["bits"][0]:
            assert drv[b]["type"] == "$_NOT_", "gate in the clock path"
            b, inv = drv[b]["connections"]["A"][0], inv ^ 1
        return inv
    fds = [(get(ff[r]["connections"]["D"][0]), edge(ff[r]["connections"]["C"][0]) ^ (ff[r]["type"] == "$_DFF_N_")) for r in regs]
    assert edge(sram["A_CLK"][0]) == 0 and sram["A_BIST_EN"] == ["0"] and set(sram["A_BM"]) == {"1"}
    pins = [get(b) for b in sram["A_MEN"] + sram["A_WEN"] + sram["A_REN"] + sram["A_ADDR"] + sram["A_DIN"]]
    outs = [get(m["ports"][p]["bits"][k]) for p in ("uo_out", "uio_out", "uio_oe") for k in range(7, -1, -1)]
    first = 1 + FALL + 16
    # the falling-edge registers are a synchroniser of uio_in[2]: fed by that pin, here its value at the falling edge, or by
    # each other, so they step together with the rising edge before them
    neg = {first + i for i, (_, e) in enumerate(fds) if e}
    pin = 2 * (1 + INS.index(("uio_in", 2)))
    for i, (d, e) in enumerate(fds):
        assert not e or d >> 1 == pin >> 1 or d >> 1 in neg, "falling-edge register behind logic: %s" % regs[i]
        if e and d >> 1 == pin >> 1:
            fds[i] = (2 * FALL | d & 1, e)
    assert all(first <= x >> 1 < first + len(regs) for x in outs), "a pad is not a register output"
    with open(B + "/net.bin", "wb") as f:
        flat = [len(regs), len(ands)] + [x for a in ands for x in a] + [x for d in fds for x in d] + pins + outs
        f.write(b"".join(int(x).to_bytes(4, "little") for x in flat))
    print("netlist: %d AND gates, %d registers (%d on the falling edge), 24 pads" % (len(ands), len(regs), len(neg)))
    return regs


def main():
    net, lib, recs = sys.argv[1], sys.argv[2], sys.argv[3:]
    os.makedirs(B, exist_ok=True)
    regs = tables(net, lib)
    open(B + "/engine.c", "w").write(ENGINE)
    run([os.environ.get("CC", "cc"), "-O2", "-o", B + "/engine", B + "/engine.c"], "cc.log")
    cert = B + "/decisions.txt"
    open(cert, "w").close()
    bad = 0
    for rec in recs:
        name = os.path.basename(rec).rsplit(".rec", 1)[0]
        lines = open(rec).read().split("\n")[:-1]
        fail = next((i for i, x in enumerate(lines) if i > 30 and re.search("[xXzZ]", x.split()[1])), None)
        print("\n%s: %d clocks recorded%s" % (name, len(lines), "" if fail is None else ", first X pad at recorded clock %d: %s" % (
            fail, ", ".join(p for p, v in zip(PADS, lines[fail].split()[1]) if v in "xXzZ"))))
        if fail is not None:
            st = dict(x.split() for x in open(rec + ".state").read().split("\n") if x)
            s = st[str(fail - 1)]
            print("  state before that clock: %d of %d registers X" % (len(re.findall("[xXzZ]", s[:len(regs)])), len(regs)))
            for ln in run([B + "/engine", B + "/net.bin", rec, cert, s, lines[fail].split()[0]]).split("\n"):
                if ln.startswith("ONE"):
                    _, k, n, r = ln.split(" ", 3)
                    print("  one clock, X bits free: %s has %s unknown bits in its cone and %s" % (
                        PADS[int(k)], n, r if r == "can differ" else "is always " + r))
        o = run([B + "/engine", B + "/net.bin", rec, cert], name + ".out")
        s = dict(zip(*[iter(re.search(r"SUM (.*)", o).group(1).split())] * 2))
        px = [x.split() for x in o.split("\n") if x.startswith("PADX")]
        late = [x for x in px if int(x[1]) > int(s["first"])]
        print("  from power-up, everything unknown: pads known from clock %s on; after that %d pad values unknown (%d of them differ "
              "between two power-ups), %s differ from the recording" % (s["first"], len(late), sum(x[3] == "real" for x in late), s["wrong"]))
        print("  X pad values of the recording that are proven constant: %s; %s" % (s["resolved"], ", ".join(
            "clock %s %s = %s" % (a, PADS[int(b)], c) for a, b, c in re.findall(r"RESOLVED (\d+) (\d+) (\d)", o)[:4]) or "none in it"))
        print("  decisions: %(queries)s, distinct %(distinct)s, constant %(no)s, too wide %(wide)s, most unknown bits %(maxbits)s; "
              "registers unknown at the end %(xregs)s, %(xregs_equal)s of them equal in all 64 power-ups" % s)
        dump = os.path.exists(rec + ".state") and os.path.getsize(rec + ".state") > 0       # made to look at an X pad
        bad += len(late) > 0 or s["wrong"] != "0" or dump and s["resolved"] == "0"
    n = certify(cert)
    print("\n%s" % n)
    # the check can fail: the first recording again with the pins ui_in unknown for 50 clocks while the host loads
    lines = open(recs[0]).read().split("\n")[:4500]
    with open(B + "/planted.rec", "w") as f:
        f.write("".join((x[:2] + "x" * 8 + x[10:] if 3000 <= i < 3050 else x) + "\n" for i, x in enumerate(lines)))
    o = run([B + "/engine", B + "/net.bin", B + "/planted.rec", os.devnull], "planted.out")
    real = sum(int(x.split()[1]) > 3000 for x in re.findall(r"PADX.*real", o))
    print("planted: ui_in unknown for 50 clocks: %d pad values differ between two runs%s" % (real, "" if real else ": NOT SEEN"))
    bad += not real
    return 1 if bad or "UNSAT" not in n else 0


def certify(path):
    # every "constant" decision, each with its own copy of its cone and its unknown bits, in one circuit whose output is 1 when
    # any of them is wrong; the solver must find that output stuck at 0
    qs, cur = {}, None
    for ln in open(path):
        p = ln.split()
        if p[0] == "Q":
            cur = [(int(p[1]), int(p[2]))]
            qs[len(qs)] = cur
        else:
            cur.append(tuple(p))
    uniq = {tuple(q) for q in qs.values()}
    o, bads, ins = [], [], []
    for k, q in enumerate(sorted(uniq, key=str)):
        l, v = q[0]
        nodes = {x[0] for x in q[1:]}
        seen = set()

        def w(t):
            if t[0] == "c":
                return "c" + t[1:], 1
            x = int(t)
            n = str(x >> 1)
            if n not in nodes and n not in seen:
                seen.add(n)
                ins.append("i%d_%s" % (k, n))
            return ("n%d_%s" if n in nodes else "i%d_%s") % (k, n), 1 - (x & 1)
        for x, a, b in q[1:]:
            (na, pa), (nb, pb) = w(a), w(b)
            o.append(".names %s %s n%d_%s\n%d%d 1\n" % (na, nb, k, x, pa, pb))
        n, pol = w(str(l))
        o.append(".names %s bad%d\n%d 1\n" % (n, k, pol ^ v))
        bads.append("bad%d" % k)
    t = 0
    while len(bads) > 1:                                    # OR tree
        a, b, *bads = bads
        o.append(".names %s %s or%d\n1- 1\n-1 1\n" % (a, b, t))
        bads.append("or%d" % t)
        t += 1
    if not bads:
        return "SAT check: no decision was needed: UNSAT trivially"
    with open(B + "/decisions.blif", "w") as f:
        f.write(".model top\n.inputs %s\n.outputs bad\n.names c0\n.names c1\n1\n%s.names %s bad\n1 1\n.end\n" % (
            " ".join(ins), "".join(o), bads[0]))
    r = run(["yosys-abc", "-c", "read_blif %s/decisions.blif; strash; print_stats; sat -v" % B], "abc.log")
    res = "UNSAT" if "UNSATISFIABLE" in r else "SATISFIABLE: a decision is wrong" if "SATISFIABLE" in r else "NOT DECIDED"
    return "SAT check of all %d different constant decisions in one problem (%d gates, %d free bits): %s" % (len(uniq), len(o), len(ins), res)


if __name__ == "__main__":
    sys.exit(main())
