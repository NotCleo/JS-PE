`timescale 1ns / 1ps
// A second top module beside test/tb.v: at every clock edge the inputs and the pads as they are just before it
module jspe_x_rec;
  integer f;
  reg [8*256-1:0] name;
  reg on;
  integer n = 0;
  real t0;
  initial begin
    on = $value$plusargs("xrec=%s", name);
    if (on) f = $fopen(name, "w");
  end
`define ROW(E) if (on) $fwrite(f, "%s %b %b %b %b %b %b %b\n", E, tb.rst_n, tb.ena, tb.ui_in, tb.uio_in, tb.uo_out, tb.uio_out, tb.uio_oe)
  always @(posedge tb.clk) begin
    `ROW("1");
    n = n + 1;
    if (n == 10) t0 = $realtime;
    if (n == 20 && on) $fwrite(f, "hz %0d\n", $rtoi(1.0e10 / ($realtime - t0) + 0.5));
  end
  always @(negedge tb.clk) `ROW("0");
endmodule
