`default_nettype none
`timescale 1ns/1ps
// Setup / hold of one data pin (D454): limits in ns per data edge (rise, fall); reports, never corrupts
module jspe_tchk #(
    parameter real SR = 0.0, parameter real SF = 0.0, parameter real HR = 0.0, parameter real HF = 0.0,
    parameter NAME = ""
) (
    input wire c,
    input wire d,
    input wire en
);
  realtime td, tc;
  reg      on;
  initial begin
    td = -1000.0;
    tc = -1000.0;
    on = 1'b0;
  end
  always @(d) begin
    if (on && ($realtime - tc < (d ? HR : HF) || $realtime == tc)) tb.tchk("hold", $realtime - tc, NAME);
    td = $realtime;
  end
  always @(posedge c) begin
    tc = $realtime;
    on = (en !== 1'b0);
    if (on && $realtime - td < (d ? SR : SF)) tb.tchk("setup", $realtime - td, NAME);
  end
endmodule

// Minimum pulse width of one clock or reset pin
module jspe_twid #(parameter real WH = 0.0, parameter real WL = 0.0, parameter NAME = "") (input wire c);
  realtime t;
  initial t = -1000.0;
  always @(c) begin
    if ($realtime - t < (c ? WL : WH)) tb.tchk("width", $realtime - t, NAME);
    t = $realtime;
  end
endmodule
