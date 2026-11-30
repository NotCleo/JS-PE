`default_nettype none
// Properties of jspe_feed (ARCH 2.8, D249); feed.sby exposes en, fl, have, hi, w. Memory: symbolic word D at address A.
module fv_feed (
    input wire        clk,
    input wire        rst_n,
    input wire [2:0]  we,
    input wire [15:0] wdata,
    input wire        l_req,
    input wire        gnt,
    input wire [15:0] mem_rdata,
    input wire [3:0]  rx_full,
    input wire        l_wr
);
  wire [6:0]  cfg;
  wire [8:0]  ptr;
  wire [10:0] len;
  wire        bad, req, en, fl, have, hi;
  wire [3:0]  wr;
  wire [7:0]  wbyte, set;
  wire [15:0] w;

  jspe_feed dut (
      .clk      (clk),
      .rst_n    (rst_n),
      .we       (we),
      .wdata    (wdata),
      .cfg      (cfg),
      .ptr      (ptr),
      .len      (len),
      .bad      (bad),
      .l_req    (l_req),
      .req      (req),
      .gnt      (gnt),
      .mem_rdata(mem_rdata),
      .rx_full  (rx_full),
      .l_wr     (l_wr),
      .wr       (wr),
      .wbyte    (wbyte),
      .set      (set),
      .en       (en),
      .fl       (fl),
      .have     (have),
      .hi       (hi),
      .w        (w)
  );

  reg init = 1'b1;
  always @(posedge clk) init <= 1'b0;
  always @(*) if (init) assume (!rst_n);

  // memory: the word read at A (granted in the previous clock) is D
  (* anyconst *) reg [8:0]  A;
  (* anyconst *) reg [15:0] D;
  reg       g_v;
  reg [8:0] g_a;
  wire take = req & gnt;
  always @(posedge clk) begin
    g_v <= rst_n & take;
    g_a <= ptr;
  end
  always @(*) if (g_v && g_a == A) assume (mem_rdata == D);

  // reference: byte stream from the last accepted FADDR write (reset = address 0); bytes left per FLEN write
  wire       busy = en | fl;
  wire       go   = |wr;
  reg [8:0]  r_base;
  reg [9:0]  r_k;
  reg [10:0] r_left;
  always @(posedge clk) begin
    if (!rst_n) begin
      r_base <= 9'd0;
      r_k    <= 10'd0;
      r_left <= 11'd0;
    end else begin
      if (we[1] && !busy) begin
        r_base <= wdata[8:0];
        r_k    <= 10'd0;
      end else if (go) r_k <= r_k + 10'd1;
      if (we[2] && !busy) r_left <= wdata[10:0];
      else if (go) r_left <= r_left - 11'd1;
    end
  end
  wire [9:0] idx  = {r_base, 1'b0} + r_k;
  wire [9:0] held = (have ? (hi ? 10'd1 : 10'd2) : 10'd0) + (fl ? 10'd2 : 10'd0);

  reg paused = 1'b0;   // disabled with a word buffered, then resumed
  always @(posedge clk) if (rst_n && en && have && we[0] && !wdata[0]) paused <= 1'b1;
  // quiet: no register write since reset (make equiv ties en and the read-back nets on this ground)
  reg quiet = 1'b0;
  always @(posedge clk) quiet <= !rst_n | (quiet & we == 3'd0);
  // progress: 3 clocks with the feeder enabled, bytes left, the host leg granted and the FIFO and link free -> a byte
  wire fav = rst_n && en && len != 11'd0 && gnt && !l_req && rx_full == 4'd0 && !l_wr && we == 3'd0;
  reg [1:0] fav_q = 2'd0, go_q = 2'd0;
  always @(posedge clk) begin
    fav_q <= {fav_q[0], fav};
    go_q  <= {go_q[0], go};
  end
  reg ck = 1'b0;
  always @(posedge clk) ck <= rst_n;
  wire [3:0] eng1h = 4'b0001 << cfg[2:1];

  always @(*) if (rst_n && ck) begin
    // a_off: nothing while disabled
    if (!en) a_off: assert (!req && wr == 4'd0 && set == 8'd0);
    // a_ovf: only a non-full FIFO of the target engine, never while the link writes
    a_ovf: assert ((wr & rx_full) == 4'd0 && (!go || !l_wr) && (wr == 4'd0 || wr == eng1h));
    // a_host: host leg only when the link is idle, one read in flight at a time
    if (req) a_host: assert (!l_req && !fl && !have && len != 11'd0);
    a_fl: assert (fl == g_v && (!fl || g_a == ptr - 9'd1) && !(fl && have) && (!hi || have));
    // a_order: the k-th byte is memory byte 2 * FADDR + k
    a_ptr: assert ({ptr, 1'b0} == idx + held);
    if (have && ptr - 9'd1 == A) a_buf: assert (w == D);
    if (go && idx[9:1] == A) a_order: assert (wbyte == (idx[0] ? D[15:8] : D[7:0]));
    // a_len: exactly FLEN bytes per FLEN write, then done
    a_len: assert (len == r_left);
    if (go) a_len_go: assert (r_left != 11'd0);
    if (quiet) a_quiet: assert (cfg == 7'd0 && ptr == 9'd0 && len == 11'd0 && !en && !fl && !have && !bad);
    if (fav && fav_q == 2'b11) a_prog: assert (go || go_q != 2'd0);
    a_bad: assert (bad == ((we[1] | we[2]) && busy));
    a_set: assert (set == ((en && len == 11'd0 && cfg[3]) ? (8'd1 << cfg[6:4]) : 8'd0));
  end

  // a_stop: a FEED write with en = 0 stops the next clock; en falls by itself only when done
  always @(posedge clk) if (!init) begin
    if (rst_n && !$past(rst_n)) a_rst: assert (cfg == 7'd0 && ptr == 9'd0 && len == 11'd0 && !fl && !have && !hi);
    c_rst: cover (rst_n && !$past(rst_n) && $past(en));
  end
  always @(posedge clk) if (rst_n && ck && $past(rst_n)) begin
    if ($past(we[0])) a_cfg: assert (cfg == $past(wdata[6:0]));
    if ($past(en && len == 11'd0 && !we[0])) a_auto: assert (!en);
    if ($past(we[0] && !wdata[0])) a_stop: assert (!en);
    if ($fell(en) && !$past(we[0])) a_done: assert ($past(len) == 11'd0);
    if ($past(we[1] && busy)) a_ref_a: assert (ptr == $past(ptr) + {8'd0, $past(take)});
    c_cfg: cover ($past(we[0]) && cfg != 7'd0);
    c_auto: cover ($past(en && len == 11'd0 && !we[0]));
    c_stop: cover ($past(en && we[0] && !wdata[0]));
    c_ref_a: cover ($past(we[1] && busy && take));
  end

  always @(posedge clk) if (rst_n && ck) begin
    c_done: cover ($fell(en) && !$past(we[0]) && $past(len) == 11'd0 && $past(r_k) == 10'd3);
    c_order: cover (go && idx[9:1] == A && idx[0]);
    c_bad: cover (bad);
    c_off: cover (!en && have);
    c_ovf: cover (go && rx_full != 4'd0);
    c_host: cover (req);
    c_fl: cover (fl);
    c_ptr: cover (have && !hi && r_k == 10'd2);
    c_buf: cover (have && ptr - 9'd1 == A);
    c_len: cover (len == 11'd0 && r_k != 10'd0);
    c_len_go: cover (go && r_left == 11'd1);
    c_quiet: cover (quiet && gnt && l_wr);
    c_prog: cover (fav && fav_q == 2'b11);
    c_set: cover (set != 8'd0);
    c_resume: cover (paused && go);
  end
endmodule
