`default_nettype none
// 10BASE-T receiver (eth_rx.md, D422): two samples per clock, DPLL, SFD, CRC, frames into a slot ring on the host leg.
// Requests, addresses and data are functions of registered state only. ERXCFG en = 0 holds the block in reset.
module jspe_eth_rx (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [3:0]  we,          // host register writes: [0] ERXCFG, [1] ERXB, [2] ERXS, [3] ERXCMD
    input  wire [15:0] wdata,
    output wire [4:0]  cfg,
    output reg  [8:0]  rxb,
    output wire [11:0] slots,
    output wire [13:0] st,
    output wire        bad,
    input  wire        s_neg,
    input  wire        s_pos,
    input  wire        lp,          // TXP pad register, the source with loop = 1
    output wire        req,
    output wire        x_we,
    output wire [8:0]  addr,
    output wire [15:0] x_wdata,
    input  wire        gnt,
    input  wire [15:0] mem_rdata,
    output wire [7:0]  sig_set,     // set-wins input of jspe_sig (D424)
    output wire [7:0]  sig_clr
);
  localparam [1:0]  FS_IDLE  = 2'd0;
  localparam [1:0]  FS_FRAME = 2'd1;
  localparam [1:0]  FS_CLOSE = 2'd2;
  localparam [31:0] RES      = 32'hDEBB20E3;

  // ---------------- host registers ----------------
  reg        en, loop, setq;
  reg  [2:0] rxg, ns, ki;
  reg  [8:0] sw;
  reg  [7:0] drop;
  reg        und;

  wire cfg_we  = we[0] & ~(en & wdata[0]);
  wire rxb_we  = we[1] & ~en;
  wire sw_ok   = wdata[8:0] >= 9'd3;
  wire sw_we   = we[2] & ~en & sw_ok;
  wire cmd_clr = we[3] & en & wdata[1];
  assign bad   = (we[0] & en & wdata[0]) | (we[1] & en) | (we[2] & (en | ~sw_ok));
  assign cfg   = {rxg, loop, en};
  assign slots = {ns, sw};

  wire [7:0] g_oh = 8'd1 << rxg;
  assign sig_set = {8{setq & en}} & g_oh;
  assign sig_clr = {8{we[3] & en & wdata[0]}} & g_oh;

  // ---------------- decoder: two steps, the falling-edge sample first ----------------
  reg  [21:0] d;
  wire [21:0] d1, d2;
  wire        x0 = loop ? lp : s_neg;
  wire        x1 = loop ? lp : s_pos;
  wire        dv1, sfd1, eof1, dv2, sfd2, eof2;

  jspe_eth_dpll u_d0 (.s_i(d),  .x(x0), .s_o(d1), .dv(dv1), .sfd(sfd1), .eof(eof1));
  jspe_eth_dpll u_d1 (.s_i(d1), .x(x1), .s_o(d2), .dv(dv2), .sfd(sfd2), .eof(eof2));

  wire dv   = dv1 | dv2;          // at most one of dv / sfd / eof per clock (eth_rx.md 3)
  wire dbit = dv1 ? x0 : x1;
  wire sfd  = sfd1 | sfd2;
  wire eof  = eof1 | eof2;

  // ---------------- frame state ----------------
  reg  [1:0]  fs;
  reg         ign, o_pend, rd_fl, ok, dropf;
  reg  [10:0] len;
  reg  [2:0]  bc;
  reg         hb, crcok, trunc;
  reg  [7:0]  sh, lo;
  reg  [8:0]  wn, wa, sb;
  reg  [1:0]  cnt;
  reg  [15:0] buf0, buf1;

  wire       closing = (fs == FS_CLOSE);
  wire       framing = (fs == FS_FRAME);
  wire [8:0] cap     = (sw == 9'd0) ? 9'd0 : sw - 9'd1;
  wire       align   = (bc != 3'd0) & ~crcok;
  wire [15:0] status = {1'b1, len < 11'd64, trunc, align, crcok, len};

  wire rq_r = o_pend;
  wire rq_d = ok & (cnt != 2'd0);
  wire rq_s = closing & ok & (len != 11'd0);
  assign req     = en & (rq_r | rq_d | rq_s);
  assign x_we    = ~rq_r;
  assign addr    = rq_r ? sb : rq_d ? sb + 9'd1 + wa : sb;
  assign x_wdata = rq_d ? buf0 : status;

  wire take_r   = gnt & rq_r;
  wire take_d   = gnt & ~rq_r & rq_d;
  wire take_s   = gnt & ~rq_r & ~rq_d & rq_s;
  wire full_ret = rd_fl & mem_rdata[15];
  wire ok_ret   = rd_fl & ~mem_rdata[15];
  wire fin      = closing & ~o_pend & ~rd_fl & (~ok | (len == 11'd0));
  wire start    = sfd & ~closing;
  wire sfd_ign  = sfd & closing;
  wire bstep    = dv & framing & ~ign;
  wire fend     = eof & framing & ~ign;

  // CRC and packer
  wire [31:0] crc, crc_n;
  jspe_eth_crc u_crc (.clk(clk), .init(start), .step(bstep), .bit_i(dbit), .crc(crc), .crc_n(crc_n));

  wire [7:0]  sh_n      = {dbit, sh[7:1]};
  wire        byte_done = bstep & (bc == 3'd7);
  wire        push      = (byte_done & hb) | (fend & hb);
  wire [15:0] pw        = fend ? {8'h00, lo} : {sh_n, lo};
  wire        live      = push & ~trunc & ~(dropf | full_ret);
  wire        room      = wn < cap;
  wire        full0     = (cnt == 2'd2);
  wire        push_ok   = live & room & ~full0;

  wire [1:0] dinc = {1'b0, full_ret} + {1'b0, sfd_ign};
  wire [8:0] dsum = {1'b0, drop} + {7'd0, dinc};

  always @(posedge clk) begin
    if (!rst_n) begin
      en <= 1'b0; loop <= 1'b0; rxg <= 3'd0; rxb <= 9'd0; sw <= 9'd0; ns <= 3'd0;
      drop <= 8'd0; und <= 1'b0;
    end else begin
      if (cfg_we) {rxg, loop, en} <= wdata[4:0];
      if (rxb_we) rxb <= wdata[8:0];
      if (sw_we)  {ns, sw} <= wdata[11:0];
      if (cmd_clr) begin
        drop <= 8'd0;
        und  <= 1'b0;
      end else if (en) begin
        drop <= dsum[8] ? 8'hFF : dsum[7:0];
        if (live & room & full0) und <= 1'b1;
      end
    end
  end

  always @(posedge clk) begin
    if (!rst_n || !en) begin
      d <= 22'd0;
      fs <= FS_IDLE; ign <= 1'b0; o_pend <= 1'b0; rd_fl <= 1'b0; ok <= 1'b0; dropf <= 1'b0;
      len <= 11'd0; bc <= 3'd0; hb <= 1'b0; crcok <= 1'b0; trunc <= 1'b0;
      wn <= 9'd0; wa <= 9'd0; cnt <= 2'd0; setq <= 1'b0; ki <= 3'd0; sb <= rxb;
    end else begin
      d     <= d2;
      setq  <= take_s;
      rd_fl <= take_r;
      if (start)        fs <= FS_FRAME;
      else if (fend)    fs <= FS_CLOSE;
      else if (take_s | fin) fs <= FS_IDLE;
      if (start)        ok <= 1'b0;
      else if (take_s | fin) ok <= 1'b0;
      else if (ok_ret)  ok <= 1'b1;
      if (start)         dropf <= 1'b0;
      else if (full_ret) dropf <= 1'b1;
      if (start)       o_pend <= 1'b1;
      else if (take_r) o_pend <= 1'b0;
      if (sfd_ign)                    ign <= 1'b1;
      else if (start | (eof & ign))   ign <= 1'b0;
      if (take_s) begin
        ki <= (ki == ns) ? 3'd0 : ki + 3'd1;
        sb <= (ki == ns) ? rxb : sb + sw;
      end
      if (start) begin
        len <= 11'd0; bc <= 3'd0; hb <= 1'b0; crcok <= 1'b0; trunc <= 1'b0;
        wn <= 9'd0; wa <= 9'd0; cnt <= 2'd0;
      end else begin
        if (bstep) bc <= bc + 3'd1;
        if (byte_done) begin
          if (len != 11'h7FF) len <= len + 11'd1;
          crcok <= (crc_n == RES);
          hb    <= ~hb;
        end
        if (live & (~room | full0)) trunc <= 1'b1;
        if (push_ok) wn <= wn + 9'd1;
        if (take_d)  wa <= wa + 9'd1;
        if (full_ret) cnt <= 2'd0;
        else          cnt <= cnt - {1'b0, take_d} + {1'b0, push_ok};
      end
    end
  end

  // datapath (no reset): byte shift register, low byte, word buffer
  always @(posedge clk) begin
    if (bstep) sh <= sh_n;
    if (byte_done & ~hb) lo <= sh_n;
    if (take_d) buf0 <= (cnt == 2'd2) ? buf1 : pw;
    else if (push_ok && cnt == 2'd0) buf0 <= pw;
    if (push_ok && cnt == 2'd1 && !take_d) buf1 <= pw;
  end

  assign st = {ki, d[20], d[17], und, drop};
  wire _unused = &{1'b0, wdata[15:12], mem_rdata[14:0], sh[0], crc};
endmodule
