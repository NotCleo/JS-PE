`default_nettype none
// Reflected CRC-32 (0xEDB88320, preset all ones), one bit per step; a good frame with FCS leaves 0xDEBB20E3.
module jspe_eth_crc (
    input  wire        clk,
    input  wire        init,
    input  wire        step,
    input  wire        bit_i,
    output reg  [31:0] crc,
    output wire [31:0] crc_n
);
  localparam [31:0] POLY = 32'hEDB88320;

  assign crc_n = {1'b0, crc[31:1]} ^ ({32{crc[0] ^ bit_i}} & POLY);

  always @(posedge clk) begin
    if (init)      crc <= 32'hFFFFFFFF;
    else if (step) crc <= crc_n;
  end
endmodule
