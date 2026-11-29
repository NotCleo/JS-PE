`default_nettype none
// make equiv: gold (REF) vs gate (src/) miter, all inputs and the SRAM read data shared and free; rst_n low for 3 clocks
module fv_equiv (
    input wire        clk,
    input wire        rst_n,
    input wire        ena,
    input wire [7:0]  ui_in,
    input wire [7:0]  uio_in,
    input wire [15:0] sram_dout
);
  reg [1:0] n = 2'd0;
  always @(posedge clk) if (n != 2'd3) n <= n + 2'd1;
  always @* if (n != 2'd3) assume (!rst_n);

  wire trigger;
  miter u_miter (
      .in_clk      (clk),
      .in_rst_n    (rst_n),
      .in_ena      (ena),
      .in_ui_in    (ui_in),
      .in_uio_in   (uio_in),
      .in_sram_A_DOUT(sram_dout),
      .trigger     (trigger)
  );
endmodule
