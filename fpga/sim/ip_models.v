/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
`timescale 1ps / 1ps
// Models of AMD's IPs in the block design, only as far as the design uses them, for simulation without Vivado.

module m_const #(parameter W = 1, parameter V = 0) (output wire [W-1:0] dout);
  assign dout = V;
endmodule

// Clocking Wizard, with the dividers Vivado wrote into its own file
module m_wiz #(
    parameter DIVCLK_DIVIDE = 1, parameter CLKFBOUT_MULT_F = 5.0, parameter CLKOUT0_DIVIDE_F = 1.0,
    parameter CLKOUT1_DIVIDE = 1, parameter CLKOUT2_DIVIDE = 1, parameter CLKOUT3_DIVIDE = 1
) (input wire clk_in1, output wire clk_out1, output wire clk_out2, output wire clk_out3, output wire clk_out4,
   output wire locked);
  wire fb;
  MMCME2_BASE #(
      .CLKIN1_PERIOD(10.0), .DIVCLK_DIVIDE(DIVCLK_DIVIDE), .CLKFBOUT_MULT_F(CLKFBOUT_MULT_F),
      .CLKOUT0_DIVIDE_F(CLKOUT0_DIVIDE_F), .CLKOUT1_DIVIDE(CLKOUT1_DIVIDE), .CLKOUT2_DIVIDE(CLKOUT2_DIVIDE),
      .CLKOUT3_DIVIDE(CLKOUT3_DIVIDE)
  ) u_mmcm (
      .CLKIN1(clk_in1), .CLKFBIN(fb), .RST(1'b0), .PWRDWN(1'b0), .CLKFBOUT(fb), .CLKFBOUTB(), .CLKOUT0(clk_out1),
      .CLKOUT0B(), .CLKOUT1(clk_out2), .CLKOUT1B(), .CLKOUT2(clk_out3), .CLKOUT2B(), .CLKOUT3(clk_out4), .CLKOUT3B(),
      .CLKOUT4(), .CLKOUT5(), .CLKOUT6(), .LOCKED(locked));
endmodule

// ILA with capture control: armed by the testbench, starts at trig, stores while valid, full after DEPTH samples
module m_ila #(parameter DEPTH = 32768) (
    input wire clk, input wire [31:0] probe0, input wire [3:0] probe1, input wire [2:0] probe2, input wire probe3,
    input wire probe4, input wire [7:0] probe5, input wire [7:0] probe6, input wire [7:0] probe7, input wire [7:0] probe8,
    input wire [7:0] probe9, input wire probe10, input wire probe11);
  reg [82:0] m [0:DEPTH-1];
  reg        armed = 1'b0, on = 1'b0;
  integer    n = 0, k, f;
  wire       busy = armed | on;
  always @(posedge clk) begin
    if (armed && probe11) begin
      armed = 1'b0;
      on    = 1'b1;
      n     = 0;
    end
    if (on && probe10 && n < DEPTH) begin
      m[n] = {probe2, probe0, probe1, 2'b00, probe3, probe4, probe9, probe8, probe7, probe6, probe5};
      n    = n + 1;
      if (n == DEPTH) on = 1'b0;
    end
  end
  task arm;
    begin
      n     = 0;
      on    = 1'b0;
      armed = 1'b1;
    end
  endtask
  // one hex word per sample, the first, the demo, and one of those that only fill the buffer: {clock, demo, 0, 0, fill, rst_n, oe, out, uo, uio_in, ui_in}
  reg fill;
  task save(input [8*200-1:0] name);
    begin
      f = $fopen(name, "w");
      fill = 1'b1;                      // those at the start belong to the time before the demo
      for (k = 0; k < n; k = k + 1) begin
        if (k == 0 || !m[k][41] || !fill) $fdisplay(f, "%h", m[k][79:0]);
        fill = m[k][41];
      end
      $fclose(f);
    end
  endtask
endmodule

// JTAG-to-AXI: an AXI4 master played by the testbench
module m_jtag (
    input wire aclk, input wire aresetn,
    output reg [31:0] m_axi_araddr, output wire [1:0] m_axi_arburst, output wire [3:0] m_axi_arcache, output wire m_axi_arid,
    output reg [7:0] m_axi_arlen, output wire m_axi_arlock, output wire [2:0] m_axi_arprot, input wire m_axi_arready,
    output wire [2:0] m_axi_arsize, output reg m_axi_arvalid, output reg [31:0] m_axi_awaddr, output wire [1:0] m_axi_awburst,
    output wire [3:0] m_axi_awcache, output wire m_axi_awid, output reg [7:0] m_axi_awlen, output wire m_axi_awlock,
    output wire [2:0] m_axi_awprot, output wire [3:0] m_axi_awqos, input wire m_axi_awready, output wire [2:0] m_axi_awsize,
    output reg m_axi_awvalid, output wire [3:0] m_axi_arqos, input wire m_axi_bid, output wire m_axi_bready,
    input wire [1:0] m_axi_bresp, input wire m_axi_bvalid, input wire [31:0] m_axi_rdata, input wire m_axi_rid,
    input wire m_axi_rlast, output wire m_axi_rready, input wire [1:0] m_axi_rresp, input wire m_axi_rvalid,
    output reg [31:0] m_axi_wdata, output reg m_axi_wlast, input wire m_axi_wready, output wire [3:0] m_axi_wstrb,
    output reg m_axi_wvalid);
  assign m_axi_arburst = 2'b01, m_axi_awburst = 2'b01, m_axi_arcache = 4'd3, m_axi_awcache = 4'd3, m_axi_arid = 1'b0,
         m_axi_awid = 1'b0, m_axi_arlock = 1'b0, m_axi_awlock = 1'b0, m_axi_arprot = 3'd0, m_axi_awprot = 3'd0,
         m_axi_arsize = 3'd2, m_axi_awsize = 3'd2, m_axi_wstrb = 4'hF, m_axi_bready = 1'b1, m_axi_rready = 1'b1,
         m_axi_awqos = 4'd0, m_axi_arqos = 4'd0;
  reg [31:0] d [0:255];
  integer    k;
  initial begin
    m_axi_arvalid = 1'b0;
    m_axi_awvalid = 1'b0;
    m_axi_wvalid  = 1'b0;
    m_axi_wlast   = 1'b0;
  end
  task rd(input [31:0] a, input integer n);
    begin
      @(posedge aclk) m_axi_araddr <= a;
      m_axi_arlen   <= n - 1;
      m_axi_arvalid <= 1'b1;
      @(posedge aclk);
      while (!m_axi_arready) @(posedge aclk);
      m_axi_arvalid <= 1'b0;
      for (k = 0; k < n; k = k + 1) begin
        @(posedge aclk);
        while (!m_axi_rvalid) @(posedge aclk);
        d[k] = m_axi_rdata;
      end
    end
  endtask
  // the first n words of d
  task wr(input [31:0] a, input integer n);
    begin
      @(posedge aclk) m_axi_awaddr <= a;
      m_axi_awlen   <= n - 1;
      m_axi_awvalid <= 1'b1;
      @(posedge aclk);
      while (!m_axi_awready) @(posedge aclk);
      m_axi_awvalid <= 1'b0;
      for (k = 0; k < n; k = k + 1) begin
        m_axi_wdata  <= d[k];
        m_axi_wlast  <= k == n - 1;
        m_axi_wvalid <= 1'b1;
        @(posedge aclk);
        while (!m_axi_wready) @(posedge aclk);
      end
      m_axi_wvalid <= 1'b0;
      while (!m_axi_bvalid) @(posedge aclk);
    end
  endtask
endmodule

// AXI block-RAM controller with one port: an address per clock, data one clock later
module m_mem (
    output reg [16:0] bram_addr_a, output reg bram_en_a, input wire [31:0] bram_rddata_a, output reg [3:0] bram_we_a,
    output reg [31:0] bram_wrdata_a, output wire bram_clk_a, output wire bram_rst_a, input wire s_axi_aclk, input wire s_axi_aresetn,
    input wire [16:0] s_axi_araddr, input wire [1:0] s_axi_arburst, input wire [3:0] s_axi_arcache, input wire s_axi_arid,
    input wire [7:0] s_axi_arlen, input wire s_axi_arlock, input wire [2:0] s_axi_arprot, output reg s_axi_arready,
    input wire [2:0] s_axi_arsize, input wire s_axi_arvalid, input wire [16:0] s_axi_awaddr, input wire [1:0] s_axi_awburst,
    input wire [3:0] s_axi_awcache, input wire s_axi_awid, input wire [7:0] s_axi_awlen, input wire s_axi_awlock,
    input wire [2:0] s_axi_awprot, output reg s_axi_awready, input wire [2:0] s_axi_awsize, input wire s_axi_awvalid,
    output wire s_axi_bid, input wire s_axi_bready, output wire [1:0] s_axi_bresp, output reg s_axi_bvalid,
    output reg [31:0] s_axi_rdata, output wire s_axi_rid, output reg s_axi_rlast, input wire s_axi_rready,
    output wire [1:0] s_axi_rresp, output reg s_axi_rvalid, input wire [31:0] s_axi_wdata, input wire s_axi_wlast,
    output reg s_axi_wready, input wire [3:0] s_axi_wstrb, input wire s_axi_wvalid);
  assign s_axi_bid = 1'b0, s_axi_rid = 1'b0, s_axi_bresp = 2'b00, s_axi_rresp = 2'b00;
  assign bram_clk_a = s_axi_aclk, bram_rst_a = ~s_axi_aresetn;
  reg [16:0] a;
  integer    k, n;
  initial begin
    bram_en_a = 1'b0; bram_we_a = 4'd0; s_axi_arready = 1'b0; s_axi_awready = 1'b0; s_axi_bvalid = 1'b0;
    s_axi_rvalid = 1'b0; s_axi_rlast = 1'b0; s_axi_wready = 1'b0;
  end
  always begin
    @(posedge s_axi_aclk);
    if (s_axi_aresetn && s_axi_arvalid) begin
      a = s_axi_araddr;
      n = s_axi_arlen + 1;
      s_axi_arready <= 1'b1;
      @(posedge s_axi_aclk) s_axi_arready <= 1'b0;
      for (k = 0; k < n; k = k + 1) begin
        bram_addr_a  <= a + 4 * k;
        bram_en_a    <= 1'b1;
        @(posedge s_axi_aclk) bram_en_a <= 1'b0;
        @(posedge s_axi_aclk);          // a slow reader: the port must keep its data
        @(posedge s_axi_aclk);
        @(posedge s_axi_aclk) s_axi_rdata <= bram_rddata_a;
        s_axi_rvalid <= 1'b1;
        s_axi_rlast  <= k == n - 1;
        @(posedge s_axi_aclk) s_axi_rvalid <= 1'b0;
      end
    end else if (s_axi_aresetn && s_axi_awvalid) begin
      a = s_axi_awaddr;
      n = s_axi_awlen + 1;
      s_axi_awready <= 1'b1;
      @(posedge s_axi_aclk) s_axi_awready <= 1'b0;
      s_axi_wready <= 1'b1;
      k = 0;
      while (k < n) begin
        @(posedge s_axi_aclk);
        bram_we_a <= 4'd0;
        bram_en_a <= 1'b0;
        if (s_axi_wvalid) begin
          bram_addr_a   <= a + 4 * k;
          bram_wrdata_a <= s_axi_wdata;
          bram_we_a     <= s_axi_wstrb;
          bram_en_a     <= 1'b1;
          k = k + 1;
        end
      end
      s_axi_wready <= 1'b0;
      @(posedge s_axi_aclk) bram_en_a <= 1'b0;
      bram_we_a    <= 4'd0;
      s_axi_bvalid <= 1'b1;
      @(posedge s_axi_aclk) s_axi_bvalid <= 1'b0;
    end
  end
endmodule
`default_nettype wire
