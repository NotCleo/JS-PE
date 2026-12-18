`default_nettype none
// Properties of jspe_eth_rx (eth_rx.md, D422); eth_rx.sby exposes the frame, buffer, ring and decoder state.
// RXD samples, host register writes, grants and read data are free; memory: symbolic word D at address A.
module fv_eth_rx (
    input wire        clk,
    input wire        rst_n,
    input wire [3:0]  we,
    input wire [15:0] wdata,
    input wire        s_neg,
    input wire        s_pos,
    input wire        lp,
    input wire        gnt_i,
    input wire [15:0] mem_rdata
);
  wire [4:0]  cfg;
  wire [8:0]  rxb, addr, wn, wa, sb;
  wire [11:0] slots;
  wire [13:0] st;
  wire [15:0] x_wdata;
  wire [7:0]  sig_set, sig_clr, drop;
  wire        bad, req, x_we, en, ign, o_pend, rd_fl, ok, dropf, trunc, setq, dbit, bstep, und, hb, push_ok, live;
  wire [15:0] buf0, buf1, pw;
  wire [1:0]  fs, cnt;
  wire [2:0]  ki, bc;
  wire        crcok;
  wire [10:0] len;
  wire [21:0] d, d1;
  wire        dv1, sfd1, eof1, dv2, sfd2, eof2;
  wire [31:0] crc;
  wire        gnt = gnt_i & req;

  jspe_eth_rx dut (
      .clk(clk), .rst_n(rst_n), .we(we), .wdata(wdata), .cfg(cfg), .rxb(rxb), .slots(slots), .st(st), .bad(bad),
      .s_neg(s_neg), .s_pos(s_pos), .lp(lp), .req(req), .x_we(x_we), .addr(addr), .x_wdata(x_wdata), .gnt(gnt),
      .mem_rdata(mem_rdata), .sig_set(sig_set), .sig_clr(sig_clr),
      .en(en), .fs(fs), .ign(ign), .o_pend(o_pend), .rd_fl(rd_fl), .ok(ok), .dropf(dropf), .cnt(cnt), .wn(wn),
      .wa(wa), .sb(sb), .ki(ki), .len(len), .trunc(trunc), .setq(setq), .d(d), .d1(d1), .dv1(dv1), .sfd1(sfd1),
      .eof1(eof1), .dv2(dv2), .sfd2(sfd2), .eof2(eof2), .crc(crc), .dbit(dbit), .bstep(bstep), .und(und),
      .drop(drop), .hb(hb), .buf0(buf0), .buf1(buf1), .push_ok(push_ok), .pw(pw), .live(live), .bc(bc), .crcok(crcok)
  );

  reg init = 1'b1;
  always @(posedge clk) init <= 1'b0;
  always @(*) if (init) assume (!rst_n);
  always @(*) assume ($onehot0(we));            // the link writes one host register per clock
  reg ck = 1'b0;
  always @(posedge clk) ck <= rst_n;
  wire        framing = (fs == 2'd1), closing = (fs == 2'd2);
  wire        e1 = dv1 | sfd1 | eof1, e2 = dv2 | sfd2 | eof2;
`ifdef ERX_CUT
  // tasks prove_cut / cover: the decoder steps are cut to free outputs (squelch + SFD + 8 samples per bit need
  // > 230 clocks to a TRUNC), constrained by the decoder contract proven in task prove: one event per step and per
  // clock (a_one); SFD only outside data, data bit and end only in data, data = framing | ign (a_dat)
  wire vd = framing | ign;
  always @(*) if (rst_n && ck && en) assume ((dv1 + sfd1 + eof1 <= 2'd1) && (dv2 + sfd2 + eof2 <= 2'd1) && !(e1 && e2) &&
                      (!(sfd1 || sfd2) || !vd) && (!(dv1 || dv2 || eof1 || eof2) || vd));
`endif

  // memory: the word read at A (granted in the previous clock) is D
  (* anyconst *) reg [8:0]  A;
  (* anyconst *) reg [15:0] D;
  reg       g_v;
  reg [8:0] g_a;
  always @(posedge clk) begin
    g_v <= rst_n & gnt & ~x_we;
    g_a <= addr;
  end
  always @(*) if (g_v && g_a == A) assume (mem_rdata == D);

  wire [8:0]  sw   = slots[8:0];
  wire [2:0]  ns   = slots[11:9];
  wire [8:0]  cap  = (sw == 9'd0) ? 9'd0 : sw - 9'd1;
  wire [11:0] kxs  = {9'd0, ki} * {3'd0, sw};
  wire [8:0]  base = rxb + kxs[8:0];
  wire [8:0]  off  = addr - sb;
  // decoder state fields (jspe_eth_dpll): {prv, dat, pb, pbv, on, last, run, phv, ph}
  wire              dat = d[20], pbv = d[18], on = d[17], phv = d[10];
  wire [4:0]        run = d[15:11];
  wire signed [9:0] ph  = d[9:0];

  // RXDROP / RXUND / flag clear: +1 per full slot and per SFD while closing, saturating; ERXCMD wins
  wire       full_ret_f = rd_fl & mem_rdata[15];
  wire       sfd_ign_f  = (sfd1 | sfd2) & closing;
  wire       cmd_clr_f  = we[3] & en & wdata[1];
  wire [1:0] dinc_f     = en ? {1'b0, full_ret_f} + {1'b0, sfd_ign_f} : 2'd0;
  wire [8:0] dsum_f     = {1'b0, drop} + {7'd0, dinc_f};
  wire [7:0] dnext_f    = dsum_f[8] ? 8'hFF : dsum_f[7:0];

  // data integrity: the K-th word pushed in a frame is the K-th data word written (symbolic K)
  (* anyconst *) reg [8:0] K;
  reg        gv;
  reg [15:0] gw;
  wire       start_f = (sfd1 | sfd2) && !closing;
  always @(posedge clk)
    if (!rst_n || !en || start_f) gv <= 1'b0;
    else if (push_ok && wn == K) {gv, gw} <= {1'b1, pw};

  // reference CRC (bit-serial, written per byte lane of the polynomial)
  reg [31:0] rcrc;
  wire       fb = rcrc[0] ^ dbit;
  always @(posedge clk)
    if (en && (sfd1 | sfd2) && !closing) rcrc <= 32'hFFFFFFFF;
    else if (bstep) rcrc <= (rcrc >> 1) ^ (fb ? 32'hEDB88320 : 32'h0);

  // reference frame counters: bits in the byte, bytes (saturating at 2047), CRC residue at the last byte boundary
  reg  [2:0]  rbc;
  reg  [10:0] rlen;
  reg         rok;
  wire [31:0] rcrc_n = (rcrc >> 1) ^ (fb ? 32'hEDB88320 : 32'h0);
  always @(posedge clk)
    if (en && (sfd1 | sfd2) && !closing) {rbc, rlen, rok} <= 15'd0;
    else if (bstep) begin
      rbc <= rbc + 3'd1;
      if (rbc == 3'd7) begin
        rlen <= (rlen == 11'h7FF) ? rlen : rlen + 11'd1;
        rok  <= (rcrc_n == 32'hDEBB20E3);
      end
    end

  always @(*) if (rst_n && ck) begin
    if (!en) a_off: assert (!req && sig_set == 8'd0 && sig_clr == 8'd0);
    a_flag: assert (sig_set == ((setq && en) ? (8'd1 << cfg[4:2]) : 8'd0));
    if (en) begin
      a_ki:   assert (ki <= ns);
      a_sb:   assert (sb == base);
      if (len == 11'd0) a_len0: assert (wn == 9'd0 && !hb);
      a_buf:  assert (cnt <= 2'd2 && wn <= cap && (dropf ? cnt == 2'd0 : {1'b0, wa} + {8'd0, cnt} == {1'b0, wn}));
      if (o_pend || rd_fl || dropf) a_wa0: assert (wa == 9'd0);
      if (req && x_we) a_ring: assert (off == 9'd0 || (off >= 9'd1 && off <= cap));
      if (req && x_we) a_okw: assert (ok && !dropf && !o_pend && !rd_fl);
      if (req && x_we && addr == sb) a_silent: assert (len != 11'd0 && closing && cnt == 2'd0);
      if (req && !x_we) a_rdaddr: assert (addr == sb && o_pend);
      a_rd:   assert (!(o_pend && rd_fl) && !(ok && dropf) && (!(o_pend || rd_fl) || (!ok && !dropf)));
      if (o_pend || rd_fl || ok) a_open: assert (framing || closing);
`ifndef ERX_CUT
      a_dat:  assert ((!framing || dat) && (!ign || dat) && (!dat || framing || ign) && !(ign && framing));
      a_dpll: assert ((phv || (!on && !dat && !pbv)) && (!dat || on) && (!pbv || on));
      a_run:  assert ((!phv || on || run <= 5'd15) && (!on || run == 5'd16));
      if (phv) a_ph: assert (ph >= -10'sd40 && ph <= 10'sd336);
`else
      a_dat:  assert (!(ign && framing));
`endif
      a_one:  assert (!(e1 && e2));
      a_sclr: assert (sig_clr == ((we[3] && wdata[0]) ? (8'd1 << cfg[4:2]) : 8'd0));
      if (framing || closing) a_crc: assert (crc == rcrc);
      if (framing || closing) a_cnt: assert (bc == rbc && len == rlen && crcok == rok);
      // the status word: full, runt (< 64 bytes), TRUNC, alignment error (bits left over, CRC bad), CRC good, length
      if (req && x_we && addr == sb) a_stat: assert (x_wdata == {1'b1, rlen < 11'd64, trunc, (rbc != 3'd0) && !rok, rok, rlen});
      // the read in flight is of the current slot; a slot whose status reads full (D[15]) is never opened
      if (rd_fl) a_gfl: assert (g_v && g_a == sb);
      if (D[15] && sb == A) a_full: assert (!ok);
      a_gv:   assert (gv == (wn > K) || dropf);
      if (!dropf && cnt != 2'd0 && wa == K) a_buf0: assert (gv && buf0 == gw);
      if (!dropf && cnt == 2'd2 && wa + 9'd1 == K) a_buf1: assert (gv && buf1 == gw);
      if (req && x_we && ok && cnt != 2'd0 && wa == K) a_data: assert (gv && x_wdata == gw);
    end
  end


  // no host register write since reset: every register make equiv ties (formal/equiv_ties.txt) is at its reset value
  reg quiet = 1'b0;
  always @(posedge clk) quiet <= !rst_n | (quiet & (we == 4'd0));
  always @(*) if (rst_n && quiet) a_quiet: assert (cfg == 5'd0 && rxb == 9'd0 && slots == 12'd0 && ki == 3'd0 && !und &&
                                                 drop == 8'd0 && d == 22'd0);
  always @(*) if (rst_n && ck) c_quiet: cover (quiet && we != 4'd0);   // the first write ends the quiet stretch

  always @(posedge clk) if (!init && rst_n && ck && $past(rst_n)) begin
    if (!$past(en) && !en) a_rst: assert (fs == 2'd0 && !o_pend && !rd_fl && !ok && cnt == 2'd0 && ki == 3'd0 &&
                                          !setq && d == 22'd0);
    if ($past(we[1] && en)) a_cfg_b: assert (rxb == $past(rxb));
    if ($past(we[2] && (en || wdata[8:0] < 9'd3))) a_cfg_s: assert (slots == $past(slots));
    if ($past(we[0] && en && wdata[0])) a_cfg_c: assert (cfg == $past(cfg));
    if ($past(req && !gnt && en) && en) a_hs: assert (req && x_we == $past(x_we) && addr == $past(addr) &&
                                                     (!x_we || x_wdata == $past(x_wdata)));
    if (sig_set != 8'd0) a_set1: assert ($past(gnt && x_we && addr == sb && closing && cnt == 2'd0));
    if (!$past(und) && und) a_und: assert ($past(cnt) == 2'd2 && $past(en) && !$past(dropf) &&
                                           !$past(rd_fl && mem_rdata[15]));
    if ($past(cmd_clr_f)) a_clr: assert (drop == 8'd0 && !und);
    else begin
      a_drop: assert (drop == $past(dnext_f));
      if ($past(und)) a_undh: assert (und);
    end
    if ($past(en && live && !push_ok) && en) a_trunc: assert (trunc);
    if ($past(en && closing && !o_pend && !rd_fl && (!ok || len == 11'd0)) && en) a_fin: assert (fs == 2'd0);
    if ($past(gnt && x_we && cnt == 2'd0 && closing) && $past(en) && en) a_adv: assert (setq && !closing);
    // slot pointer: +1 after each status write, back to 0 after slot NS - 1, else unchanged
    if ($past(en) && en) a_ki_next: assert (ki == ($past(gnt && x_we && cnt == 2'd0 && closing) ?
                                                   (($past(ki) == $past(ns)) ? 3'd0 : $past(ki) + 3'd1) : $past(ki)));
  end

`ifdef ERX_CUT
  // frame, buffer, ring and register covers (decoder cut, see above)
  always @(posedge clk) if (rst_n && ck && !init) begin
    c_frame:  cover (setq && en && !trunc && len >= 11'd2);
    c_drop:   cover (dropf && closing);
    c_trunc:  cover (gnt && x_we && closing && trunc);
    c_und:    cover (und && en);
    c_wrap:   cover (setq && en && ki == 3'd0 && ns != 3'd0);
    c_ign:    cover (ign);
    c_bad:    cover (bad);
    c_runt:   cover (gnt && x_we && closing && x_wdata[14]);
    c_off:    cover (!en && we[0] && wdata[0]);
    c_flag:   cover (sig_set != 8'd0);
    c_ki:     cover (en && ki == ns && ns != 3'd0);
    c_sb:     cover (en && ki != 3'd0);
    c_len0:   cover (en && framing && len == 11'd0 && bstep);
    c_buf:    cover (en && cnt == 2'd2);
    c_wa0:    cover (en && dropf && framing);
    c_ring:   cover (req && x_we && off == cap && cap != 9'd0);
    c_okw:    cover (req && x_we && en);
    c_silent: cover (req && x_we && addr == sb && en);
    c_rdaddr: cover (req && !x_we && en);
    c_rd:     cover (rd_fl && en);
    c_open:   cover (ok && closing);
    c_dat:    cover (framing && dat);
    c_crc:    cover (framing && len >= 11'd2);
    c_gfl:    cover (rd_fl && en && g_a == A);
    c_full:   cover (D[15] && sb == A && rd_fl && en);
    c_rst:    cover (!en && $past(fs != 2'd0));
    c_cfg_b:  cover ($past(we[1] && en));
    c_cfg_s:  cover ($past(we[2] && !en && wdata[8:0] < 9'd3));
    c_cfg_c:  cover ($past(we[0] && en && wdata[0]));
    c_hs:     cover ($past(req && !gnt && en) && en);
    c_set1:   cover (sig_set != 8'd0 && ki == 3'd0);
    c_clr:    cover ($past(cmd_clr_f) && $past(drop) != 8'd0);
    c_sclr:   cover (sig_clr != 8'd0);
    c_undh:   cover ($past(und) && und && en);
    c_data:   cover (req && x_we && ok && cnt != 2'd0 && wa == K && K != 9'd0);
    c_gv:     cover (gv && wn > K + 9'd1);
    c_buf0:   cover (cnt != 2'd0 && wa == K && K != 9'd0);
    c_buf1:   cover (cnt == 2'd2 && wa + 9'd1 == K);
    c_fin:    cover ($past(en && closing && !ok && len != 11'd0 && !o_pend && !rd_fl) && en);
    c_adv:    cover ($past(gnt && x_we && cnt == 2'd0 && closing) && en);
    c_stat:   cover (req && x_we && addr == sb && en && rbc != 3'd0 && len >= 11'd1);
    c_cnt:    cover (en && framing && rbc == 3'd7 && rlen >= 11'd1);
    c_ki_next: cover ($past(gnt && x_we && cnt == 2'd0 && closing && ki != ns) && en && ki != 3'd0);
  end
`endif
`ifdef ERX_DEC
  // decoder covers on the real DPLL: squelch lock, SFD, run-up, phase window
  always @(posedge clk) if (rst_n && ck) begin
    c_dpll:   cover (en && on && dat);
    c_run:    cover (en && phv && !on && run == 5'd15);
    c_ph:     cover (en && phv && ph >= 10'sd208);
    c_one:    cover (en && (sfd1 || sfd2));
  end
`endif
endmodule
