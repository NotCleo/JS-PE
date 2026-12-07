`default_nettype none
// One RXD sample step of the 10BASE-T decoder (eth_rx.md 3): DPLL gain 1/8, squelch by preamble, SFD.
// Combinational; state = {prv, dat, pb, pbv, on, last, run[4:0], phv, ph[9:0]}, ph in 1/32 sample, bit = 256.
module jspe_eth_dpll (
    input  wire [21:0] s_i,
    input  wire        x,
    output reg  [21:0] s_o,
    output reg         dv,      // data bit x after the SFD
    output reg         sfd,
    output reg         eof      // carrier lost after the SFD
);
  localparam signed [10:0] HALF  = 11'sd16;
  localparam signed [10:0] STEP  = 11'sd32;
  localparam signed [10:0] T     = 11'sd256;
  localparam signed [10:0] MID   = 11'sd208;   // est >= 3/4 bit
  localparam signed [10:0] LOST  = 11'sd336;   // est >  5/4 bit
  localparam        [4:0]  SQ    = 5'd16;

  wire              prv  = s_i[21];
  wire              dat  = s_i[20];
  wire              pb   = s_i[19];
  wire              pbv  = s_i[18];
  wire              on   = s_i[17];
  wire              last = s_i[16];
  wire [4:0]        run  = s_i[15:11];
  wire              phv  = s_i[10];
  wire signed [9:0] ph   = s_i[9:0];

  wire               edge_x = x ^ prv;
  wire signed [10:0] ph1    = {ph[9], ph} + STEP;
  wire signed [10:0] err    = ph1 - HALF - T;
  wire signed [10:0] err8   = (err + 11'sd4) >>> 3;   // gain 1/8, rounded
  wire signed [10:0] phc    = ph1 - T - err8;
  wire [4:0]         run1   = (x != last) ? run + 5'd1 : 5'd1;

  reg n_dat, n_pb, n_pbv, n_on, n_last, n_phv;
  reg [4:0] n_run;
  reg signed [10:0] n_ph;
  wire _unused = n_ph[10];   // |ph| < 512 by construction (eth_rx.md 3)

  always @(*) begin
    {n_dat, n_pb, n_pbv, n_on, n_last, n_run, n_phv} = {dat, pb, pbv, on, last, run, phv};
    n_ph = ph1;
    dv   = 1'b0;
    sfd  = 1'b0;
    eof  = 1'b0;
    if (!phv) begin
      n_ph = {ph[9], ph};
      if (edge_x) {n_phv, n_ph, n_run, n_last} = {1'b1, HALF, 5'd1, x};
    end else if (edge_x && ph1 >= MID) begin
      n_ph = phc;
      if (!on) begin
        n_run  = run1;
        n_last = x;
        n_on   = (run1 >= SQ);
      end else if (!dat) begin
        n_pb  = x;
        n_pbv = 1'b1;
        if (pbv && pb && x) begin
          n_dat = 1'b1;
          sfd   = 1'b1;
        end else if (pbv && !pb && !x) begin
          {n_phv, n_on, n_pbv} = 3'b000;
        end
      end else begin
        dv = 1'b1;
      end
    end else if (edge_x && !on) begin
      {n_ph, n_run, n_last} = {HALF, 5'd1, x};
    end else if (!edge_x && ph1 > LOST) begin
      eof = dat;
      {n_phv, n_on, n_pbv, n_dat, n_run} = 9'd0;
    end
    s_o = {x, n_dat, n_pb, n_pbv, n_on, n_last, n_run, n_phv, n_ph[9:0]};
  end
endmodule
