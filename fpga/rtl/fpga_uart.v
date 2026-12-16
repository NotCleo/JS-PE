`default_nettype none
// 8N1 transmitter into H_RX, 16 clk per bit. A byte starts only while rdy_n = 0 (the RP2350's CTS); after 50 ms of
// waiting it goes anyway, so a blocked stream can still be stopped.
module fpga_utx (
    input  wire       clk,
    input  wire       rst,
    input  wire       ms,
    input  wire       rdy_n,
    input  wire       valid,
    input  wire [7:0] data,
    output wire       take,
    output wire       busy,
    output wire       tx
);
  reg [1:0] rs;
  reg [9:0] sh;
  reg [3:0] bn, dv;
  reg [5:0] held;
  reg       act;
  assign take = valid & ~act & (~rs[1] | (held == 6'd50));
  assign busy = act;
  assign tx   = sh[0];
  always @(posedge clk) begin
    rs <= {rs[0], rdy_n};
    if (rst) begin
      act <= 1'b0; sh <= 10'h3FF; bn <= 4'd0; dv <= 4'd0; held <= 6'd0;
    end else begin
      if (~valid | act | take) held <= 6'd0;
      else if (ms && held != 6'd50) held <= held + 6'd1;
      if (take) begin
        act <= 1'b1; sh <= {1'b1, data, 1'b0}; bn <= 4'd9; dv <= 4'd15;
      end else if (act) begin
        dv <= dv - 4'd1;
        if (dv == 4'd0) begin
          sh <= {1'b1, sh[9:1]};
          bn <= bn - 4'd1;
          if (bn == 4'd0) act <= 1'b0;
        end
      end
    end
  end
endmodule

// 8N1 receiver, 16 clk per bit; a byte with a low stop bit is dropped
module fpga_urx (
    input  wire       clk,
    input  wire       rst,
    input  wire       rx,
    output reg        valid,
    output reg  [7:0] data
);
  (* ASYNC_REG = "TRUE" *) reg [1:0] s;
  reg [3:0] bn, dv;
  reg       act;
  always @(posedge clk) begin
    s     <= {s[0], rx};
    valid <= 1'b0;
    if (rst) begin
      act <= 1'b0; s <= 2'b11; bn <= 4'd0; dv <= 4'd0;
    end else if (!act) begin
      dv <= 4'd7;
      bn <= 4'd0;
      act <= ~s[1];
    end else begin
      dv <= dv - 4'd1;
      if (dv == 4'd0) begin
        bn <= bn + 4'd1;
        if (bn == 4'd0) act <= ~s[1];
        else if (bn == 4'd9) begin
          valid <= s[1];
          act   <= 1'b0;
        end else data <= {s[1], data[7:1]};
      end
    end
  end
endmodule

// 2048-byte FIFO with a registered output
module fpga_bfifo (
    input  wire       clk,
    input  wire       rst,
    input  wire       wr,
    input  wire [7:0] wdata,
    output reg        valid,
    output reg  [7:0] rdata,
    input  wire       take
);
  (* ram_style = "block" *) reg [7:0] mem [0:2047];
  reg [11:0] wp, rp;
  wire full = (wp[11] != rp[11]) && (wp[10:0] == rp[10:0]);
  wire get  = (wp != rp) & (~valid | take);
  always @(posedge clk) begin
    if (wr & ~full) mem[wp[10:0]] <= wdata;
    if (get) rdata <= mem[rp[10:0]];
  end
  always @(posedge clk)
    if (rst) begin
      wp <= 12'd0; rp <= 12'd0; valid <= 1'b0;
    end else begin
      if (wr & ~full) wp <= wp + 12'd1;
      if (get) rp <= rp + 12'd1;
      valid <= get | (valid & ~take);
    end
endmodule
