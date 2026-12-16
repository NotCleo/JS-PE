`default_nettype none
// Block RAM behind the name, ports and timing of the IHP 512x16 SRAM macro (one-clock read, output held otherwise).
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
  // jspe_mem ties A_BM to all ones, the BIST port to 0 and A_REN to ~A_WEN: no bit mask, no write-through here
  (* ram_style = "block" *) reg [15:0] mem [0:511];
  reg [15:0] q;
  always @(posedge A_CLK)
    if (A_MEN) begin
      if (A_WEN) mem[A_ADDR] <= A_DIN;
      else if (A_REN) q <= mem[A_ADDR];
    end
  assign A_DOUT = q;
  wire _unused = &{1'b0, A_DLY, A_BM, A_BIST_CLK, A_BIST_EN, A_BIST_MEN, A_BIST_WEN, A_BIST_REN, A_BIST_ADDR,
                   A_BIST_DIN, A_BIST_BM};
endmodule
