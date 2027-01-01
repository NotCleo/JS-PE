`timescale 1ns / 10ps
// ../model/ram.v (here named ram_ours) against IHP's simulation model of the macro: random accesses, read data after every clock
module ram_tb;
  reg clk = 0, men = 0, wen = 0, ren = 0;
  reg [8:0] a = 0;
  reg [15:0] d = 0, bm = 0;
  wire [15:0] ihp, ours;
  integer i, bad = 0, n = 0;
`define PORTS(Q) .A_CLK(clk), .A_MEN(men), .A_WEN(wen), .A_REN(ren), .A_ADDR(a), .A_DIN(d), .A_DLY(1'b1), .A_BM(bm), .A_DOUT(Q), \
    .A_BIST_CLK(1'b0), .A_BIST_EN(1'b0), .A_BIST_MEN(1'b0), .A_BIST_WEN(1'b0), .A_BIST_REN(1'b0), .A_BIST_ADDR(9'd0), .A_BIST_DIN(16'd0), .A_BIST_BM(16'd0)
  RM_IHPSG13_1P_512x16_c2_bm_bist u_ihp (`PORTS(ihp));
  ram_ours u_ours (`PORTS(ours));
  initial begin
    for (i = 0; i < 1000000; i = i + 1) begin
      a = i < 512 ? i : $random; d = $random;  // the first 512 clocks write every word
      men = i < 512 ? 1 : $random; wen = i < 512 ? 1 : $random; ren = $random; bm = i < 512 ? 16'hffff : $random;
      #5 clk = 1;
      #1 if (i >= 512 + 8) begin n = n + 1; if (ihp !== ours) bad = bad + 1; end
      #4 clk = 0;
    end
    $display("%0s  RAM: %0d random clocks against IHP's model, %0d different", bad == 0 && n > 0 ? "ok  " : "FAIL", n, bad);
    $finish;
  end
endmodule
