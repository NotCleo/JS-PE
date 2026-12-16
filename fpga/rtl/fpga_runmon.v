`default_nettype none
// Follows the bytes sent to H_RX (HOSTIF 3): run = engines started by RUN and not stopped by STOP or RST since.
module fpga_runmon (
    input  wire       clk,
    input  wire       rst,
    input  wire       vld,
    input  wire [7:0] b,
    output reg  [3:0] run
);
  localparam [1:0] M_DATA = 2'd0, M_OP = 2'd1, M_ARG = 2'd2, M_MEM = 2'd3;
  reg [1:0] st;
  reg [9:0] n;
  always @(posedge clk)
    if (rst) begin
      st <= M_DATA; run <= 4'd0; n <= 10'd0;
    end else if (vld) case (st)
      M_DATA: if (b == 8'h1B) st <= M_OP;
      M_OP: begin
        st <= M_DATA;
        if (b[7:4] == 4'h3) run <= run | b[3:0];
        if (b[7:4] == 4'h2 || b[7:4] == 4'h5) run <= run & ~b[3:0];
        if (b[7:4] == 4'h6) {st, n} <= {M_ARG, 10'd2};
        if (b == 8'h70) {st, n} <= {M_MEM, 10'd3};
        if (b == 8'h71 || b == 8'h72) {st, n} <= {M_ARG, 10'd3};
        if (b == 8'h73) {st, n} <= {M_ARG, 10'd1};
      end
      M_ARG: begin
        n <= n - 10'd1;
        if (n == 10'd1) st <= M_DATA;
      end
      default: begin               // WRMEM header; its third byte is the word count - 1
        n <= n - 10'd1;
        if (n == 10'd1) {st, n} <= {M_ARG, 10'd2 + {1'b0, b, 1'b0}};
      end
    endcase
endmodule
