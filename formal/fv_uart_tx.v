`default_nettype none
// One protocol program on the assembled engine (D641): docs/spec/programs/uart_tx.s at BIT = 11 on jspe_engine.
// Fixed: the 8 program words; the 7 init words the host injects, 3 clocks apart, and RUN at clock T_RUN; no other host
// command. Free: which slots the engine owns (at least one), the slot phase, every register the reset leaves alone, the
// read data of other owners, all pads and flags, and the host: which byte waits in the RX FIFO and when it arrives.
// Two halves: `init` proves from reset that RUN finds the engine in the state i_run; `prove` starts in any state with i_run
// and proves the frames by induction, so without a limit in time. `wave` is a plain bounded run from the same states without
// the induction facts, one slot in four, a frame and the start of the next: it judges the planted errors.
// Checked on the pin (val, oe) with a reference frame of 10 x BIT clocks; from the engine the checker uses only rx_rd, the
// clock in which a byte is taken.
module fv_uart_tx (
    input wire clk
);
`include "uart_tx_prog.vh"
  localparam T_RUN = 6'd26;
  localparam WAIT = 5'd21;
`ifdef LOOP
  reg [5:0] t = T_RUN + 6'd1;
`else
  reg [5:0] t = 6'd0;
`endif
  // state of the checker below
  reg        have = 1'b0, busy = 1'b0;
  reg [7:0]  nxt;
  reg [8:0]  sh;                                    // stop bit and the data bits still to come
  reg [3:0]  c, b;                                  // clock in the bit, bit in the frame (0 = start)

`ifdef COVER
  // one witness per cover, so the inputs that do not matter are fixed. cover: the first byte at a free clock; cover_frame:
  // a frame and the next byte, already waiting
`ifdef FRAME
  wire [5:0] first = 6'd40;
`else
  (* anyconst *) reg [5:0] first;
`endif
  wire arrive = t >= first;
  wire [15:0] lvl = 16'd0, other = 16'd0;
  wire [7:0]  sig = 8'd0, nbyte = 8'hA5;
  wire [31:0] lfsr = 32'd0;
  wire [3:0]  own = 4'd1;
`else
`ifdef WAVE
  // a byte waits at RUN; the next one is there at once, at any clock of the stop bit, or never (`when` past the bit)
  (* anyconst *) reg       soon;
  (* anyconst *) reg [3:0] when;
  wire arrive = busy && (soon || (b == 4'd9 && c == when));
`else
  (* anyseq *) reg        arrive;
`endif
  (* anyseq *) reg [15:0] lvl, other;
  (* anyseq *) reg [7:0]  sig, nbyte;
  (* anyseq *) reg [31:0] lfsr;
  (* anyconst *) reg [3:0] own;     // slots of this engine
`endif
`ifdef COVER
  wire [1:0] phase = 2'd0;
`else
  (* anyconst *) reg [1:0] phase;
`endif
  always @(*) assume (own != 4'd0);

  // ---------------- start: reset, init words, RUN
  always @(posedge clk) if (t != 6'd63) t <= t + 6'd1;
  wire rst = t < 6'd2;
  reg [2:0] k = 3'd0;
  reg [1:0] gap3 = 2'd0;
  wire exec_p = t >= 6'd4 && t < 6'd4 + 6'd3 * N_INIT && gap3 == 2'd0;
  always @(posedge clk) if (t >= 6'd4) gap3 <= (gap3 == 2'd2) ? 2'd0 : gap3 + 2'd1;
  always @(posedge clk) if (exec_p) k <= k + 3'd1;
  wire run_p = t == T_RUN;

  // ---------------- memory port: a grant only in the engine's own slots, data one clock after the grant
  reg [1:0] slot;
  always @(posedge clk) slot <= rst ? phase : slot + 2'd1;
  wire        req, we;
  wire [8:0]  addr;
  wire        gnt = req & own[slot];
  reg         rd_q;
  reg [2:0]   ad_q;
  always @(posedge clk) begin
    rd_q <= gnt & ~we & addr < N_PROG;
    ad_q <= addr[2:0];
  end
  wire [15:0] mem_rdata = rd_q ? prog_word(ad_q) : other;

  // ---------------- host: the read side of the RX FIFO (its own proof: formal/fifo.sby). A waiting byte stays until it is
  // taken; the next one is there at once or at any later clock
  reg       v;
  reg [7:0] d;
  wire      rx_rd;
  always @(posedge clk) begin
    if (rst) v <= 1'b0;
    else if (~v | rx_rd) begin
      v <= arrive;
      d <= nbyte;
    end
  end

  wire [3:0]  val, oe;
  wire [15:0] wdata, lf_wdata, stat;
  wire [8:0]  tx_wdata;
  wire [7:0]  sig_set, sig_clr;
  wire [2:0]  lf_idx;
  wire        tx_wr, lf_step, lf_bit, lf_we, ovr, halted, trap, xm;
  jspe_engine dut (
      .clk(clk), .rst(rst), .run(run_p), .stop(1'b0), .step(1'b0), .exec(exec_p), .exec_word(init_word(k)),
      .lvl(lvl), .sig(sig), .req(req), .we(we), .addr(addr), .wdata(wdata), .gnt(gnt), .mem_rdata(mem_rdata),
      .rx_rd(rx_rd), .rx_rdata(d), .rx_empty(~v), .rx_ovf(1'b0),
      .tx_wr(tx_wr), .tx_wdata(tx_wdata), .tx_full(1'b0), .tx_empty(1'b1),
      .val(val), .oe(oe), .sig_set(sig_set), .sig_clr(sig_clr), .lf_step(lf_step), .lf_bit(lf_bit), .lf_we(lf_we),
      .lf_idx(lf_idx), .lf_wdata(lf_wdata), .lfsr(lfsr), .stat(stat), .ovr(ovr), .halted(halted), .trap(trap), .xm(xm),
      .clr_ovr(1'b0), .clr_ht(1'b0),
      .\u_seq.pc (pc), .\u_seq.fp (fp), .\u_seq.ir (ir), .\u_seq.pf (pf), .\u_seq.irv (irv), .\u_seq.pfv (pfv),
      .\u_seq.hrv (hrv), .\u_seq.fl_v (fl_v), .\u_seq.fl_ld (fl_ld), .\u_seq.mo_v (mo_v), .\u_seq.stepm (stepm),
      .\u_seq.run (erun), .\u_seq.f (f), .\u_seq.d (dbl), .\u_seq.wen (wen),
      .\u_timer.t (tm), .\u_timer.p (tp), .\u_timer.tcfg (tcfg), .\u_timer.fa (fa), .\u_timer.trun (trun),
      .\u_timer.tone (tone), .\u_timer.skip (skip),
      .\u_shift.s (s), .\u_shift.n (n), .\u_shift.shcfg (shcfg), .\u_shift.tapcfg (tapcfg), .\u_epins.fol (fol));
  wire [8:0]  pc, fp;
  wire [15:0] ir, pf, tm, tp, s;
  wire        irv, pfv, hrv, fl_v, fl_ld, mo_v, stepm, erun, trun, tone, skip;
  wire [9:0]  f, dbl;
  wire [1:0]  wen;
  wire [14:0] tcfg;
  wire [7:0]  fa, tapcfg;
  wire [3:0]  n, fol;
  wire [10:0] shcfg;

  // ---------------- reference: a taken byte waits in `nxt`; the falling edge of the idle line starts its frame
  wire       line = val[0];
  wire       live = t > T_RUN;
  reg        cur;                                   // level of the bit on the line
  reg        early = 1'b0;                          // a byte was already waiting when the stop bit began
  reg [4:0]  wt = 5'd0;                             // clocks on an idle line with a byte waiting
  wire last  = busy && c == BIT - 1 && b == 4'd9;
  wire start = live && !busy && !line;
  always @(posedge clk) begin
    if (rx_rd) nxt <= d;
    if (rx_rd) have <= 1'b1;
    else if (start) have <= 1'b0;
    if (start) begin
      busy <= 1'b1;
      c    <= 4'd1;
      b    <= 4'd0;
      cur  <= 1'b0;
      sh   <= {1'b1, nxt};
    end else if (busy) begin
      if (last) busy <= 1'b0;
      if (c == BIT - 1) begin
        c <= 4'd0;
        b <= b + 4'd1;
        {sh, cur} <= {1'b1, sh};
      end else c <= c + 4'd1;
    end
    if (busy && b == 4'd9 && c == 4'd0) early <= v | have;
    wt <= (live && !busy && line && (v | have)) ? wt + 5'd1 : 5'd0;
  end
  reg was_last = 1'b0;
  always @(posedge clk) was_last <= last;

  always @(posedge clk) begin
    if (live) begin
      a_drive: assert (oe[0]);  // the pin is driven from RUN on
      a_start: assert (!start || have);  // the line falls only for a byte taken from the FIFO
      a_frame: assert (!busy || line == cur);  // start bit 0, 8 data bits LSB first, stop bit 1, each exactly BIT clocks
      a_take:  assert (!rx_rd || (v && !have));  // no byte is taken before the one in front of it is on the line
      a_b2b:   assert (!was_last || !early || start);  // a byte waiting at the stop bit follows with no gap
      a_wait:  assert (wt <= WAIT);  // on an idle line a waiting byte starts within WAIT = 21 clocks
      a_quiet: assert (!ovr && !trap && !halted && !tx_wr && !we && oe[3:1] == 3'd0);  // nothing else is touched
    end
  end

  // ---------------- the state behind the pin (needed for the induction, proven with it)
  wire i_cfg = erun && !xm && !stepm && !hrv && !mo_v && !fl_ld && wen == 2'd0 && fol == 4'd0 && !ovr && !trap && !halted
               && oe == 4'b0001 && tp == BIT - 1 && tcfg == 15'd0 && fa == 8'd0 && !tone && !skip
               && shcfg == 11'h017 && tapcfg == 8'd0;
  // instruction, prefetched word and arriving word are the program words at PC and at FP
  wire [8:0] at = irv ? fp : pc;
  wire i_fetch = pc < N_PROG && fp == pc + 9'd1     // no jmp of this program is folded: jrx ends before the next word is there
                 && (!irv || ir == prog_word(pc[2:0]))
                 && (!pfv || (irv && (fp >= N_PROG || pf == prog_word(fp[2:0]))))
                 && (!fl_v || at >= N_PROG || (rd_q && ad_q == at[2:0]));
  wire i_run = i_cfg && i_fetch && pc == 9'd0 && !irv && !pfv && !fl_v && f == 10'd0 && dbl == 10'd0 && line && n == 4'd0
               && !have && !busy && !was_last && wt == 5'd0 && !trun;
  wire infr = busy || start;                        // the frame is on the line
  wire [3:0] cc = busy ? c : 4'd0, bb = busy ? b : 4'd0;
  wire [8:0] ss = busy ? sh : {1'b1, nxt};
  // in the stop bit a byte that comes late restarts the bit clock (idle path): then more than the rest of the bit is left
  wire on_grid = tm == BIT - 1 - cc;
  wire ready = pc == 9'd6 || pc == 9'd2 || pc == 9'd3;
  wire i_frame = !infr ? n == 4'd0 && (!trun || tm < BIT) : (trun && tm < BIT && cc < BIT && bb <= 4'd9
                 && (on_grid || (bb == 4'd9 && (pc == 9'd2 || pc == 9'd3) && tm > BIT - 1 - cc) || (bb == 4'd9 && pc < 9'd2))
                 && (bb != 4'd9 || cc == 4'd0 || !early || (ready && on_grid))
                 && n == ((bb >= 4'd1 && bb <= 4'd8) ? 4'd8 - bb : 4'd0)
                 && (bb == 4'd9 || (s[7:0] == ss[7:0] && !f[8] && !dbl[8]
                     && (ss >> (4'd8 - bb)) == (9'h1FF >> (4'd8 - bb)))));     // the bits behind the data are ones
  wire i_pc = !infr ? pc <= 9'd3 : bb <= 4'd7 ? pc == 9'd4 : bb == 4'd8 ? pc == 9'd5 : pc != 9'd4 && pc != 9'd5;
  wire i_have = have == (pc == 9'd3 || start) && (!have || start || s[7:0] == nxt) && ((pc != 9'd1 && pc != 9'd2) || v)
                && (pc < 9'd2 || pc == 9'd7 || (!f[8] && !dbl[8] && trun && tm < BIT));
  always @(posedge clk) begin
`ifdef LOOP
    if ($initstate) assume (i_run);
`ifdef WAVE
    if ($initstate) assume (v && own == 4'd1);
`else
    h_conf: assert (i_cfg);  // configuration registers keep the values of the init words
    h_ftch: assert (i_fetch);  // the engine holds and fetches only words of the program, each at its own address
    h_frm: assert (i_frame);  // bit timer, bit counter and shift register follow the bit on the line
    h_pcs: assert (i_pc);  // the program counter follows the bit on the line
    h_hav: assert (i_have);  // a taken byte is in S exactly while the start bit is awaited
    h_pref: assert (!busy || b == 4'd9 || c != BIT - 1 || (irv && pfv));  // the next word is there before the bit ends
    h_idle: assert (infr || (pc == 9'd0 ? wt <= WAIT - 5'd16 : pc == 9'd1 ? wt <= WAIT - 5'd11 : wt + tm < WAIT));  // the wait so far, by program step
`endif
`else
    h_run: assert (t != T_RUN + 1 || i_run);  // reset, the 7 init words and RUN leave the engine in the state i_run
`endif
  end
`ifdef COVER
  // from reset; a5: the byte 0xA5 was sent
  reg a5 = 1'b0;
  always @(posedge clk) begin
    if (start) a5 <= nxt == 8'hA5;
    if (live) begin
`ifdef FRAME
      c_frame: cover (last && a5);
      c_frm: cover (busy && b == 4'd4 && n == 4'd4);
      c_pcs: cover (busy && b == 4'd9 && pc == 9'd6);
      c_quiet: cover (last);
      c_b2b: cover (was_last && early && start);
`else
      c_drive: cover (line);
      c_start: cover (start && have);
      c_take: cover (rx_rd);
      c_wait: cover (wt == WAIT);
      c_conf: cover (busy);
      c_ftch: cover (irv && pfv && !fl_v);
      c_hav: cover (have && !busy);
      c_pref: cover (busy && b == 4'd0 && c == BIT - 1);
      c_idle: cover (!infr && pc == 9'd3 && wt + tm == WAIT - 1);
      c_run: cover (t == T_RUN + 1);
`endif
    end
  end
`endif
endmodule
