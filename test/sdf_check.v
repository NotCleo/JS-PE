`default_nettype none
`timescale 1ns/1ps
// Setup / hold of one data pin (D454): limits in ns per data edge (rise, fall); reports, never corrupts
module jspe_tchk #(
    parameter real SR = 0.0, parameter real SF = 0.0, parameter real HR = 0.0, parameter real HF = 0.0,
    parameter PIN = 0, parameter NAME = ""
) (
    input wire c,
    input wire d,
    input wire en
);
  realtime td, tc;
  reg      on;
  // limit for the new data value; X or Z: the longer of the two (?: with an X condition gives 0.0 for reals)
  function real lim(input v, input real r, input real f);
    lim = v === 1'b1 ? r : v === 1'b0 ? f : r > f ? r : f;
  endfunction
  initial begin
    td = -1000.0;
    tc = -1000.0;
    on = 1'b0;
  end
  // margins are kept only for edges after the first 100 ns: the first clock edge samples the random power-up state.
  // PIN = 1: data timed by the test bench (first register behind an input pin), no margin
  always @(d) begin
    if (on && !PIN && $realtime > 100.0 && $realtime - tc - lim(d, HR, HF) < tb.hold_min) begin
      tb.hold_min = $realtime - tc - lim(d, HR, HF);
      tb.hold_at  = NAME;
    end
    if (on && ($realtime - tc < lim(d, HR, HF) || $realtime == tc)) tb.tchk("hold", $realtime - tc, NAME);
    td = $realtime;
  end
  always @(posedge c) begin
    tc = $realtime;
    on = (en !== 1'b0);
    // before 150 ns (in reset) only the falling-edge sampler may hold X: the clock's X -> 0 at time 0 is an edge for it
    if (on && d === 1'bx && $realtime > 150.0) begin
      tb.x_n = tb.x_n + 1;
      if (tb.x_n <= 40) $display("XCAP %0s at %.3f ns", NAME, $realtime);
    end
    if (on && !PIN && tc > 100.0 && tc - td - lim(d, SR, SF) < tb.setup_min) begin
      tb.setup_min = tc - td - lim(d, SR, SF);
      tb.setup_at  = NAME;
    end
    if (on && $realtime - td < lim(d, SR, SF)) tb.tchk("setup", $realtime - td, NAME);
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
