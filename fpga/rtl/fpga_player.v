`default_nettype none
// Plays one of four stored host byte streams (fpga/README.md, rom/images.mem) into the link transmitter.
module fpga_player #(
    parameter ROM = "images.mem"
) (
    input  wire       clk,
    input  wire       rst,     // held during chip reset
    input  wire       ms,
    input  wire       go,
    input  wire [1:0] img,
    output wire       valid,
    output wire [7:0] data,
    input  wire       take,
    input  wire       busy
);
  localparam [1:0] P_IDLE = 2'd0, P_FETCH = 2'd1, P_EXEC = 2'd2, P_WAIT = 2'd3;
  (* ram_style = "block" *) reg [8:0] rom [0:4095];
  initial $readmemh(ROM, rom);
  reg [8:0] w;
  reg [9:0] pc, lp;
  reg [1:0] st, im;
  reg [7:0] n;
  always @(posedge clk) w <= rom[{im, pc}];
  assign valid = (st == P_EXEC) & ~w[8];
  assign data  = w[7:0];
  always @(posedge clk)
    if (rst) begin
      st <= P_IDLE; pc <= 10'd0; lp <= 10'd0; im <= img; n <= 8'd0;
    end else case (st)
      P_IDLE: if (go) begin
        im <= img;
        pc <= 10'd0;
        st <= P_FETCH;
      end
      P_FETCH: st <= P_EXEC;
      P_EXEC:
        if (!w[8]) begin
          if (take) begin
            pc <= pc + 10'd1;
            st <= P_FETCH;
          end
        end else if (w[7:0] == 8'd253) st <= P_IDLE;
        else if (w[7:0] == 8'd254) begin
          lp <= pc + 10'd1;
          pc <= pc + 10'd1;
          st <= P_FETCH;
        end else if (w[7:0] == 8'd255) begin
          pc <= lp;
          st <= P_FETCH;
        end else if (!busy) begin
          n  <= w[7:0];
          st <= P_WAIT;
        end
      default:
        if (ms) begin          // n + 1 ticks: at least n ms
          n <= n - 8'd1;
          if (n == 8'd0) begin
            pc <= pc + 10'd1;
            st <= P_FETCH;
          end
        end
    endcase
endmodule
