`default_nettype none
// GL random power-up (D441): replaces the PDK UDP ihp_dff_r inside every reset flop cell (test/Makefile rewrites the
// cell library); same pins and 0/1 behaviour, X-pessimistic on an X clock or reset, initial state from tb.jspe_rand
module jspe_gl_dff_r (q, v, clk, d, r, xcr);
  output reg q;
  input wire v, clk, d, r, xcr;
  reg [31:0] w;
  initial begin
    w = tb.jspe_rand(1'b0);
    q = w[16];
  end
  always @(posedge clk or posedge r)
    if (r === 1'b1) q <= 1'b0;
    else if (r !== 1'b0) q <= (q === 1'b0) ? 1'b0 : 1'bx;
    else if (clk === 1'b1) q <= d;
    else q <= (q === d) ? q : 1'bx;
endmodule
