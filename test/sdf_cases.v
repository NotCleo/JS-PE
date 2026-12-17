`default_nettype none
`timescale 1ns/1ps
// What Icarus applies from an SDF file, and what test/sdf_check.v adds (D454): known delays, then one violation of each
// kind. Prints "SDF cases: ok" or the differences. sdf.yaml runs it before the netlist tests.
module dut (input wire clk, input wire d, input wire s, input wire a0, input wire a1, output wire q, output wire mr, output wire mp);
  wire n;
  sg13cmos5l_buf_1    b0 (.A(d), .X(n));
  sg13cmos5l_dfrbpq_1 f0 (.CLK(clk), .D(n), .RESET_B(1'b1), .Q(q));
  sg13cmos5l_mux2_1   m_raw  (.A0(a0), .A1(a1), .S(s), .X(mr));
  sg13cmos5l_mux2_1   m_prep (.A0(a0), .A1(a1), .S(s), .X(mp));
endmodule

module tb;
  reg  clk = 0, d = 0, s = 0, a0 = 0, a1 = 1;
  wire q, mr, mp;
  integer bad = 0, x_n = 0, n_setup = 0, n_hold = 0, n_width = 0;
  real    setup_min = 1000.0, hold_min = 1000.0;
  reg [8*64-1:0] setup_at, hold_at;
  realtime tq, tr, tp, td, tc;
  dut u (clk, d, s, a0, a1, q, mr, mp);
  jspe_tchk #(0.5, 0.5, 0.4, 0.4, 0, "f0/D") c0 (.c(tb.u.f0.CLK), .d(tb.u.f0.D), .en(1'b1));
  jspe_twid #(0.2, 0.6, "f0/CLK") w0 (.c(tb.u.f0.CLK));
  reg  xc = 0, xd = 0;                             // a checker of its own for data that goes to X or Z
  jspe_tchk #(0.5, 0.3, 0.2, 0.4, 1, "x/D") c1 (.c(xc), .d(xd), .en(1'b1));
  task tchk(input [8*8-1:0] kind, input real dt, input [8*64-1:0] name);
    case (kind)
      "setup": n_setup = n_setup + 1;
      "hold":  n_hold = n_hold + 1;
      default: n_width = n_width + 1;
    endcase
  endtask
  task near(input [8*24-1:0] what, input real got, input real want);
    if (got < want - 0.0015 || got > want + 0.0015) begin
      bad = bad + 1;
      $display("%0s: %.3f, expected %.3f", what, got, want);
    end
  endtask
  task count(input integer a, input integer b, input integer c);
    if (n_setup != a || n_hold != b || n_width != c) begin
      bad = bad + 1;
      $display("at %.3f: setup %0d hold %0d width %0d, expected %0d %0d %0d", $realtime, n_setup, n_hold, n_width, a, b, c);
    end
  endtask
  always @(q) tq = $realtime;
  always @(mr) tr = $realtime;
  always @(mp) tp = $realtime;
  always @(tb.u.f0.D) td = $realtime;
  always @(tb.u.f0.CLK) tc = $realtime;
  initial begin
    $sdf_annotate("sdf_cases.sdf", u);
    #100 clk = 1; #10 clk = 0; #10;
    d = 1; #10 near("wire + buffer + wire, rise", td, 120 + 0.1 + 1.0 + 0.3);   // -Tmax: 1.0 of 0.8:0.9:1.0
    clk = 1; #10 near("clock wire", tc, 130.5); near("clock to Q, rise", tq, 130.5 + 0.25);
    clk = 0; d = 0; #10 near("wire + buffer + wire, fall", td, 140 + 0.2 + 2.0 + 0.4);
    clk = 1; #10 near("clock to Q, fall", tq, 150.5 + 0.35);
    clk = 0; #10 count(0, 0, 0);
    s = 1; #10 near("mux 01, rise", tp, 172.1); near("mux 01 raw order", tr, 172.1);
    s = 0; #10 near("mux 01, fall", tp, 182.2);
    a0 = 1; a1 = 0; #10 s = 1; #10 near("mux 10, fall", tp, 201.2);
    near("mux 10 raw order", tr, 203.2);             // Icarus: the unconditional entry overwrites the COND before it
    // D reaches the pin 1.4 (rise) or 2.6 (fall) after d, the clock 0.5 after clk
    d = 1; #1.5 clk = 1; #10 count(0, 0, 0);         // 0.6 before the edge: clean (limit 0.5)
    clk = 0; #10 d = 0; #2.5 clk = 1; #10 count(1, 0, 0);   // 0.4 before: setup
    clk = 0; #10 clk = 1; #0.6 d = 1; #10 count(1, 0, 0);   // 1.5 after: clean
    clk = 0; #10 d = 0; #2.0 clk = 1; #10 count(1, 1, 0);   // 0.1 after: hold (limit 0.4)
    clk = 0; #10 clk = 1; #0.65 clk = 0; #10 count(1, 1, 0);   // wires widen a high pulse: 0.65 + 0.1
    clk = 1; #10 clk = 0; #0.65 clk = 1; #10 count(1, 1, 1);   // low pulse 0.65 - 0.1: width (limit 0.6)
    xd = 1'bx; #0.4 xc = 1; #0.3 xd = 1'b1; #5 count(2, 1, 1);   // X 0.4 before: setup, limit 0.5; rise 0.3 after: clean
    xc = 0; #5 xc = 1; #0.3 xd = 1'bx; #5 count(2, 2, 1);        // X 0.3 after: hold, limit 0.4
    xc = 0; xd = 0; #5 xc = 1; #0.3 xd = 1'bz; #5 count(2, 3, 1);
    xc = 0; xd = 0; #5 xc = 1; #0.6 xd = 1'bx; #5 count(2, 3, 1);   // 0.6 after: clean
    $display("SDF cases: %0s", bad ? "FAILED" : "ok");
    $finish;
  end
endmodule
