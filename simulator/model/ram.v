// 512x16 RAM in place of the SRAM macro: same ports, one access per rising edge, read data is held
`default_nettype none
module RM_IHPSG13_1P_512x16_c2_bm_bist (
    input  wire        A_CLK, A_MEN, A_WEN, A_REN, A_DLY,
    input  wire [8:0]  A_ADDR,
    input  wire [15:0] A_DIN, A_BM,
    output reg  [15:0] A_DOUT,
    input  wire        A_BIST_CLK, A_BIST_EN, A_BIST_MEN, A_BIST_WEN, A_BIST_REN,
    input  wire [8:0]  A_BIST_ADDR,
    input  wire [15:0] A_BIST_DIN, A_BIST_BM
);
  reg  [15:0] mem [0:511];
  wire [15:0] merged = (mem[A_ADDR] & ~A_BM) | (A_DIN & A_BM);

  always @(posedge A_CLK)
    if (A_MEN & A_WEN) begin
      mem[A_ADDR] <= merged;
      if (A_REN) A_DOUT <= merged;
    end else if (A_MEN & A_REN) A_DOUT <= mem[A_ADDR];

  wire _unused = &{1'b0, A_DLY, A_BIST_CLK, A_BIST_EN, A_BIST_MEN, A_BIST_WEN, A_BIST_REN, A_BIST_ADDR, A_BIST_DIN, A_BIST_BM};
endmodule
