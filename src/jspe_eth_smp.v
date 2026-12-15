`default_nettype none
// Ethernet RX half-clock sampler (ARCH negedge exception): 2-FF sync on the falling edge, retimed to the rising edge.
// s_neg holds the input sampled half a clock before jspe_pins' lvl_raw sample, both aligned to the same rising edge.
module jspe_eth_smp (
    input  wire clk,
    input  wire d,
    output reg  s_neg
);
  reg n1, n2;

  always @(negedge clk) begin
    n1 <= d;
    n2 <= n1;
  end

  always @(posedge clk) s_neg <= n2;
endmodule
