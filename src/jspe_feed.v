`default_nettype none
// Memory -> engine RX FIFO feeder (ARCH 2.8, D249): host-armed byte stream over the arbiter's host leg
module jspe_feed (
    input  wire        clk,
    input  wire        rst_n,
    input  wire [2:0]  we,          // host register writes: [0] FEED, [1] FADDR, [2] FLEN
    input  wire [15:0] wdata,
    output wire [6:0]  cfg,
    output reg  [8:0]  ptr,
    output reg  [10:0] len,
    output wire        bad,
    input  wire        l_req,
    output wire        req,
    input  wire        gnt,
    input  wire [15:0] mem_rdata,
    input  wire [3:0]  rx_full,
    input  wire        l_wr,
    output wire [3:0]  wr,
    output wire [7:0]  wbyte,
    output wire [7:0]  set
);
  reg        en, dsig, fl, have, hi;
  reg  [1:0] eng;
  reg  [2:0] sidx;
  reg [15:0] w;

  wire busy = en | fl;
  wire a_we = we[1] & ~busy;
  wire l_we = we[2] & ~busy;
  wire done = en & (len == 11'd0);
  // one read per word: buffer empty, nothing in flight, link idle on the host leg
  assign req = en & (len != 11'd0) & ~have & ~fl & ~l_req;
  wire take = req & gnt;
  wire go = en & have & (len != 11'd0) & ~rx_full[eng] & ~l_wr;

  assign cfg   = {sidx, dsig, eng, en};
  assign bad   = (we[1] | we[2]) & busy;
  assign wr    = {4{go}} & (4'b0001 << eng);
  assign wbyte = hi ? w[15:8] : w[7:0];
  assign set   = {8{done & dsig}} & (8'b0000_0001 << sidx);

  always @(posedge clk) begin
    if (!rst_n) begin
      en   <= 1'b0;
      eng  <= 2'd0;
      dsig <= 1'b0;
      sidx <= 3'd0;
      ptr  <= 9'd0;
      len  <= 11'd0;
      fl   <= 1'b0;
      have <= 1'b0;
      hi   <= 1'b0;
    end else begin
      if (we[0]) begin
        en   <= wdata[0];
        eng  <= wdata[2:1];
        dsig <= wdata[3];
        sidx <= wdata[6:4];
      end else if (done) begin
        en <= 1'b0;
      end
      if (a_we) ptr <= wdata[8:0];
      else if (take) ptr <= ptr + 9'd1;
      if (l_we) len <= wdata[10:0];
      else if (go) len <= len - 11'd1;
      fl <= take;
      if (a_we) begin
        have <= 1'b0;
        hi   <= 1'b0;
      end else if (fl) begin
        have <= 1'b1;
        hi   <= 1'b0;
      end else if (go) begin
        have <= ~hi;
        hi   <= ~hi;
      end
    end
  end

  always @(posedge clk)
    if (fl) w <= mem_rdata;

  wire _unused = &{1'b0, wdata[15:11]};
endmodule
