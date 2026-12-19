`default_nettype none
// Formal stand-in for the PDK wrapper RM_IHPSG13_1P_512x16_c2_bm_bist (test/ihp_sram): same core instance without the
// specify block, whose $setuphold delayed nets yosys cannot read; every port goes to the core undelayed.
module RM_IHPSG13_1P_512x16_c2_bm_bist (
    input  wire        A_CLK,
    input  wire        A_MEN,
    input  wire        A_WEN,
    input  wire        A_REN,
    input  wire [8:0]  A_ADDR,
    input  wire [15:0] A_DIN,
    input  wire        A_DLY,
    output wire [15:0] A_DOUT,
    input  wire [15:0] A_BM,
    input  wire        A_BIST_CLK,
    input  wire        A_BIST_EN,
    input  wire        A_BIST_MEN,
    input  wire        A_BIST_WEN,
    input  wire        A_BIST_REN,
    input  wire [8:0]  A_BIST_ADDR,
    input  wire [15:0] A_BIST_DIN,
    input  wire [15:0] A_BIST_BM
);
  SRAM_1P_behavioral_bm_bist #(.P_DATA_WIDTH(16), .P_ADDR_WIDTH(9)) i_SRAM_1P_behavioral_bm_bist (
      .A_CLK(A_CLK), .A_MEN(A_MEN), .A_WEN(A_WEN), .A_REN(A_REN), .A_ADDR(A_ADDR), .A_DLY(A_DLY), .A_DIN(A_DIN),
      .A_DOUT(A_DOUT), .A_BM(A_BM), .A_BIST_CLK(A_BIST_CLK), .A_BIST_EN(A_BIST_EN), .A_BIST_MEN(A_BIST_MEN),
      .A_BIST_WEN(A_BIST_WEN), .A_BIST_REN(A_BIST_REN), .A_BIST_ADDR(A_BIST_ADDR), .A_BIST_DIN(A_BIST_DIN),
      .A_BIST_BM(A_BIST_BM)
  );
endmodule
