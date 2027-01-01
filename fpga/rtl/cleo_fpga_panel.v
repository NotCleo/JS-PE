/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// Console and controls, on the steady 50 MHz clock. The text of both hosts is merged line by line into a 64 KB ring that
// JTAG reads through AMD's AXI block-RAM controller, and goes out of the USB-UART as well (115200 8N1). B's lines are
// marked. Addresses: 0x00000 text; 0x10000 magic, 4 build, 8 characters written, C status, 10 results, 14 control (write);
// 0x10400-0x107FF keys (write, one per word).
module cleo_fpga_panel #(
    parameter BUILD_ID = 0,
    parameter SIM      = 0,
    parameter UART_DIV = 434,
    parameter HOLD_CYC = 750000000      // 15 s
) (
    input  wire        clk,
    input  wire        rst_n,           // not touched by the CPU RESET button
    input  wire        ok_n,            // asynchronous, resets the hosts
    // the block-RAM port of the AXI controller
    input  wire        mem_en,
    input  wire [3:0]  mem_we,
    input  wire [16:0] mem_addr,
    input  wire [31:0] mem_wdata,
    output wire [31:0] mem_rdata,
    // text of the hosts, each on its own clock
    input  wire        a_clk,
    input  wire        a_rst_n,
    input  wire [7:0]  a_con_d,
    input  wire        a_con_wr,
    output wire        a_con_full,
    input  wire        b_clk,
    input  wire        b_rst_n,
    input  wire [7:0]  b_con_d,
    input  wire        b_con_wr,
    output wire        b_con_full,
    // status of the hosts
    input  wire [3:0]  a_demo,
    input  wire [2:0]  a_state,
    input  wire [3:0]  a_run,
    input  wire [31:0] a_res,
    input  wire        a_link,
    input  wire        b_link,
    input  wire [2:0]  b_state,
    input  wire        clash,
    // to host A
    output reg  [3:0]  sel,
    output reg         start_t,
    output reg         remote,          // the script runs the board: switches, BTNC and USB-UART input are ignored
    output reg         go,              // the first self-test may start: the script says so, or 15 s are over
    output reg  [7:0]  win,             // where the recorders begin, in 2^18 clocks from the start of a demo
    output reg  [7:0]  key_d,
    output reg         key_t,
    // the board
    input  wire [3:0]  sw,
    input  wire        btnc,
    input  wire        uart_rx,
    output reg         uart_tx,
    output reg  [7:0]  led              // pass, fail (both: skip), running, clocks and links good, demo number
);
  (* ASYNC_REG = "TRUE" *) reg [1:0] fr;
  always @(posedge clk or negedge ok_n)
    if (!ok_n) fr <= 2'b00;
    else fr <= {fr[0], 1'b1};

  // ---------------- synchronisers; numbers are steady when somebody looks at them
  localparam NS = 4 + 1 + 1 + 4 + 3 + 4 + 32 + 2 + 3 + 1;
  (* ASYNC_REG = "TRUE" *) reg [NS-1:0] s1, s2;
  always @(posedge clk) begin
    s1 <= {clash, b_state, a_link & fr[1], b_link & fr[1], a_res, a_run, a_state, a_demo, uart_rx, btnc, sw};
    s2 <= s1;
  end
  wire [3:0]  z_demo  = s2[9:6];
  wire [2:0]  z_state = s2[12:10];
  wire [3:0]  z_run   = s2[16:13];
  wire [31:0] z_res   = s2[48:17];
  wire [1:0]  z_link  = s2[50:49];
  wire [2:0]  z_bst   = s2[53:51];
  wire        z_clash = s2[54];
  wire        rxd     = s2[5] | remote;

  // ---------------- text: one FIFO per host, then line by line into the ring
  wire [7:0] qa, qb;
  wire       ea, eb;
  reg        pa, pb;
  cleo_fpga_fifo u_fa (.wclk(a_clk), .wrst_n(a_rst_n), .d(a_con_d), .wr(a_con_wr), .full(a_con_full), .rclk(clk),
                       .rrst_n(fr[1]), .q(qa), .pop(pa), .empty(ea));
  cleo_fpga_fifo u_fb (.wclk(b_clk), .wrst_n(b_rst_n), .d(b_con_d), .wr(b_con_wr), .full(b_con_full), .rclk(clk),
                       .rrst_n(fr[1]), .q(qb), .pop(pb), .empty(eb));
  localparam T_PICK = 3'd0, T_WAIT = 3'd1, T_TAKE = 3'd2, T_MARK = 3'd3, T_CR = 3'd4, T_LF = 3'd5, T_DONE = 3'd6;
  localparam [20:0] IDLE = SIM != 0 ? 21'd2000 : 21'd1000000;    // 20 ms without a character ends the turn in a line
  reg [2:0]  ts;
  reg        cur, mid, other;           // whose line, inside a line, hand over to the other host
  reg [1:0]  tw;
  reg [20:0] idle;
  reg [2:0]  mk;
  reg        put;
  reg [7:0]  pc;
  wire       cur_e = cur ? eb : ea;
  wire       oth_e = cur ? ea : eb;
  wire [7:0] cq    = cur ? qb : qa;
  always @(posedge clk)
    if (!rst_n) begin
      ts    <= T_PICK;
      cur   <= 1'b0;
      mid   <= 1'b0;
      other <= 1'b0;
      tw    <= 2'd0;
      idle  <= 21'd0;
      mk    <= 3'd0;
      put   <= 1'b0;
      pc    <= 8'd0;
      pa    <= 1'b0;
      pb    <= 1'b0;
    end else begin
      put <= 1'b0;
      pa  <= 1'b0;
      pb  <= 1'b0;
      tw  <= 2'd0;
      if (!cur_e || ts != T_PICK) idle <= 21'd0;
      else if (idle != IDLE) idle <= idle + 21'd1;
      case (ts)
        T_PICK:
          if (mid) begin
            if (!cur_e) ts <= T_WAIT;
            else if (!oth_e && idle == IDLE) begin
              other <= 1'b1;
              ts    <= T_CR;
            end
          end else if (!eb && !(other && cur && !ea)) begin
            cur   <= 1'b1;
            other <= 1'b0;
            mk    <= 3'd0;
            ts    <= T_MARK;
          end else if (!ea) begin
            cur   <= 1'b0;
            other <= 1'b0;
            ts    <= T_WAIT;
          end
        T_MARK: begin                   // "    B "
          put <= 1'b1;
          pc  <= mk == 3'd4 ? "B" : " ";
          mk  <= mk + 3'd1;
          if (mk == 3'd5) ts <= T_WAIT;
        end
        T_WAIT: begin                   // the FIFO's output follows its pointer by two clocks
          tw <= tw + 2'd1;
          if (tw == 2'd3) ts <= T_TAKE;
        end
        T_TAKE: begin
          put <= 1'b1;
          pc  <= cq;
          pa  <= ~cur;
          pb  <= cur;
          mid <= cq != 8'h0A;
          ts  <= T_DONE;
        end
        T_CR: begin
          put <= 1'b1;
          pc  <= 8'h0D;
          ts  <= T_LF;
        end
        T_LF: begin
          put <= 1'b1;
          pc  <= 8'h0A;
          mid <= 1'b0;
          ts  <= T_PICK;
        end
        default: begin                  // the empty flag follows a pop
          tw <= tw + 2'd1;
          if (tw == 2'd3) ts <= T_PICK;
        end
      endcase
    end

  (* ram_style = "block" *) reg [31:0] ring [0:16383];
  reg  [31:0] wp;                       // characters since configuration
  reg  [15:0] up;                       // the UART's place in the ring
  reg  [31:0] rq;
  reg  [31:0] rh;
  reg         en_d;
  reg  [1:0]  us;
  integer     i;
  always @(posedge clk) begin
    for (i = 0; i < 4; i = i + 1) if (put && wp[1:0] == i[1:0]) ring[wp[15:2]][8 * i +: 8] <= pc;
    rq   <= ring[mem_en ? mem_addr[15:2] : up[15:2]];
    en_d <= mem_en;
    if (en_d) rh <= rq;                 // the UART shares the read port: AXI data stays until the next AXI read
  end
  always @(posedge clk)
    if (!rst_n) wp <= 32'd0;
    else if (put) wp <= wp + 32'd1;

  // ---------------- registers
  reg         r_reg;
  reg  [31:0] r_val;
  always @(posedge clk) if (mem_en) begin
    r_reg <= mem_addr[16];
    case (mem_addr[4:2])
      3'd0: r_val <= 32'h434C4531;      // "CLE1"
      3'd1: r_val <= BUILD_ID;
      3'd2: r_val <= wp;
      3'd3: r_val <= {3'd0, z_clash, 2'd0, z_link, 1'b0, z_bst, 1'b0, z_state, z_run, z_demo, 6'd0, fr[1], remote};
      3'd4: r_val <= z_res;
      default: r_val <= 32'd0;
    endcase
  end
  assign mem_rdata = r_reg ? r_val : en_d ? rq : rh;
  wire ctl_wr = mem_en && mem_we[0] && mem_addr[16] && mem_addr[10:2] == 9'd5;
  wire key_wr = mem_en && mem_we[0] && mem_addr[16] && mem_addr[10];

  // ---------------- switches and button: stable for about 10 ms
  reg [18:0] db;
  reg [4:0]  cand;
  reg        down;
  reg [29:0] hold;
  always @(posedge clk)
    if (!rst_n) begin
      db      <= 19'd0;
      cand    <= 5'd0;
      down    <= 1'b0;
      sel     <= 4'd0;
      remote  <= 1'b0;
      start_t <= 1'b0;
      go      <= 1'b0;
      win     <= 8'd0;
      hold    <= 30'd0;
    end else begin
      if (hold == HOLD_CYC) go <= 1'b1;
      else hold <= hold + 30'd1;
      cand <= s2[4:0];
      if (cand != s2[4:0]) db <= 19'd0;
      else if (db[SIM != 0 ? 8 : 18]) begin
        down <= cand[4];
        if (cand[4] && !down && !remote) begin
          sel     <= cand[3:0];
          start_t <= ~start_t;
        end
      end else db <= db + 19'd1;
      // control: [4] start demo [3:0]; [5] remote: nothing at the board counts and no demo waits for a person; [6] not
      // remote; [7] the first self-test may start; [15:8] win
      if (ctl_wr) begin
        if (mem_wdata[7]) go <= 1'b1;
        win <= mem_wdata[15:8];
        if (mem_wdata[6]) remote <= 1'b0;
        if (mem_wdata[5]) remote <= 1'b1;
        if (mem_wdata[4]) begin
          sel     <= mem_wdata[3:0];
          start_t <= ~start_t;
        end
      end
    end
  always @(posedge clk)
    led <= {z_state == 3'd3 || z_state == 3'd5, z_state == 3'd4 || z_state == 3'd5, z_state == 3'd2, &z_link, z_demo};

  // ---------------- USB-UART out: follows the ring, a reader that is not there costs nothing
  reg [9:0]  dv, sh;
  reg [3:0]  nb;
  always @(posedge clk)
    if (!rst_n) begin
      up <= 16'd0;
      us <= 2'd0;
      dv <= 10'd0;
      nb <= 4'd0;
      sh <= 10'h3FF;
      uart_tx <= 1'b1;
    end else begin
      uart_tx <= sh[0];
      us      <= 2'd0;
      if (nb != 4'd0) begin
        if (dv != 10'd0) dv <= dv - 10'd1;
        else begin
          dv <= UART_DIV - 1;
          sh <= {1'b1, sh[9:1]};
          nb <= nb - 4'd1;
        end
      end else if (up != wp[15:0] && !mem_en) begin
        us <= us + 2'd1;                // the ring answers one clock later
        if (us == 2'd2) begin
          sh <= {1'b1, rq[8 * up[1:0] +: 8], 1'b0};
          nb <= 4'd10;
          dv <= UART_DIV - 1;
          up <= up + 16'd1;
          us <= 2'd0;
        end
      end
    end

  // ---------------- USB-UART in and keys from JTAG, one queue, one key every 64 clocks to host A
  reg       act, pv, rk;
  reg [9:0] rdv;
  reg [3:0] rnb;
  reg [7:0] rb;
  always @(posedge clk)
    if (!rst_n) begin
      act <= 1'b0;
      pv  <= 1'b1;
      rk  <= 1'b0;
      rdv <= 10'd0;
      rnb <= 4'd0;
      rb  <= 8'd0;
    end else begin
      pv <= rxd;
      rk <= rk & key_wr;                // waits for a free clock
      if (!act) begin
        rnb <= 4'd0;
        rdv <= UART_DIV / 2;
        if (pv && !rxd) act <= 1'b1;
      end else if (rdv != 10'd0) rdv <= rdv - 10'd1;
      else begin
        rdv <= UART_DIV - 1;
        rnb <= rnb + 4'd1;
        if (rnb == 4'd0) act <= ~rxd;
        else if (rnb == 4'd9) begin
          act <= 1'b0;
          rk  <= rxd;
        end else rb <= {rxd, rb[7:1]};
      end
    end
  reg [7:0] kmem [0:255];
  reg [7:0] kw, kr, kq;
  reg [5:0] kt;
  always @(posedge clk) begin
    if (key_wr | rk) kmem[kw] <= key_wr ? mem_wdata[7:0] : rb;
    kq <= kmem[kr];
  end
  always @(posedge clk)
    if (!rst_n) begin
      kw    <= 8'd0;
      kr    <= 8'd0;
      kt    <= 6'd0;
      key_d <= 8'd0;
      key_t <= 1'b0;
    end else begin
      if (key_wr | rk) kw <= kw + 8'd1;
      if (kt != 6'd0 || kr != kw) kt <= kt + 6'd1;
      if (kt == 6'd8) key_d <= kq;
      if (kt == 6'd16) begin
        key_t <= ~key_t;
        kr    <= kr + 8'd1;
      end
    end
  wire _unused = &{1'b0, mem_we[3:1], mem_addr[1:0], mem_wdata[31:16]};
endmodule
`default_nettype wire
