`default_nettype none
// Cleo on the Arty A7-100T or S7-25 (fpga/README.md): unchanged chip top + clock, reset, host player, PC bridge, probes, LEDs.
// Pmod JA = ui_in, JB = uo_out, JC = uio, JD = logic-analyzer header (pins 1-4 = [3:0], 7-10 = [7:4]).
module fpga_top #(
    parameter ROM    = "images.mem",
    parameter MS50   = 50000,      // clk per ms at 50 / 40 MHz
    parameter MS40   = 40000,
    parameter DEBMS  = 8,          // switches and button: two equal samples this many ms apart
    parameter DEB100 = 1000000     // sw2 debounce, 100 MHz clocks
) (
    input  wire       CLK100MHZ,
    input  wire       ck_rst,
    input  wire [3:0] sw,
    input  wire [3:0] btn,
    output wire [3:0] led,
    output wire       led0_g,
    input  wire       uart_txd_in,
    output reg        uart_rxd_out = 1'b1,   // idle from configuration on
    input  wire [7:0] ja,
    output wire [7:0] jb,
    inout  wire [7:0] jc,
    output reg  [7:0] jd
);
  // ---------------- clock and reset ----------------
  (* ASYNC_REG = "TRUE" *) reg [1:0] s2 = 2'b00;
  reg        sel40 = 1'b0;
  reg [19:0] dc = 20'd0;
  always @(posedge CLK100MHZ) begin
    s2 <= {s2[0], sw[2]};
    if (s2[1] == sel40) dc <= 20'd0;
    else if (dc == DEB100 - 1) sel40 <= s2[1];
    else dc <= dc + 20'd1;
  end
  wire clk, locked;
  fpga_clk u_clk (.clk100(CLK100MHZ), .rst(~ck_rst), .sel40(sel40), .clk(clk), .locked(locked));

  wire arst = ~ck_rst | ~locked;
  (* ASYNC_REG = "TRUE" *) reg [3:0] rs = 4'hF;
  always @(posedge clk or posedge arst)
    if (arst) rs <= 4'hF;
    else      rs <= {rs[2:0], 1'b0};
  wire rst = rs[3];

  (* ASYNC_REG = "TRUE" *) reg [1:0] f40;
  always @(posedge clk) f40 <= {f40[0], sel40};
  reg [15:0] mc;
  reg        ms;
  always @(posedge clk)
    if (rst) {mc, ms} <= 17'd0;
    else begin
      ms <= (mc == 16'd0);
      mc <= (mc == 16'd0) ? (f40[1] ? MS40 - 1 : MS50 - 1) : mc - 16'd1;
    end

  // ---------------- switches and button ----------------
  (* ASYNC_REG = "TRUE" *) reg [4:0] i1, i2;
  reg [4:0] i3, in;                // debounced when two samples agree
  reg [2:0] m8;
  reg       b_d, f_d;
  always @(posedge clk) begin
    i1 <= {f40[1], btn[0], sw[3], sw[1:0]};
    i2 <= i1;
    if (rst) begin
      i3 <= 5'd0; in <= 5'd0; m8 <= 3'd0; b_d <= 1'b0; f_d <= 1'b0;
    end else begin
      if (ms) m8 <= (m8 == DEBMS - 1) ? 3'd0 : m8 + 3'd1;
      if (ms && m8 == DEBMS - 1) begin
        i3 <= i2;
        in <= (in & (i3 ^ i2)) | (i2 & ~(i3 ^ i2));
      end
      b_d <= in[3];
      f_d <= in[4] ^ in[2];
    end
  end
  wire press   = in[3] & ~b_d;
  wire mode_ch = f_d ^ in[4] ^ in[2];      // clock or mode switch moved: reset the chip
  wire pc      = in[2];

  // chip reset: 2 ms, then in ROM mode the player starts after a button press
  reg [1:0] rc;
  reg       pend, go, run_img;
  reg [1:0] img;
  wire      crst = (rc != 2'd0);
  always @(posedge clk)
    if (rst) begin
      rc <= 2'd3; pend <= 1'b0; go <= 1'b0; img <= 2'd0; run_img <= 1'b0;
    end else begin
      go <= 1'b0;
      if (press | mode_ch) begin
        rc      <= 2'd3;
        pend    <= press & ~pc;
        img     <= in[1:0];
        run_img <= press & ~pc;
      end else if (crst) begin
        if (ms) rc <= rc - 2'd1;
      end else if (pend & ms) begin
        go   <= 1'b1;
        pend <= 1'b0;
      end
    end
  wire [1:0] view = pc ? in[1:0] : img;

  // ---------------- host byte sources ----------------
  wire       p_v, p_take, u_v, f_v, f_take, t_take, t_busy, h_rx;
  wire [7:0] p_d, u_d, f_d8, uo;
  wire       t_v = pc ? f_v : p_v;
  wire [7:0] t_d = pc ? f_d8 : p_d;
  assign p_take = t_take & ~pc;
  assign f_take = t_take & pc;
  fpga_player #(.ROM(ROM)) u_play (
      .clk(clk), .rst(rst | crst), .ms(ms), .go(go), .img(img), .valid(p_v), .data(p_d), .take(p_take), .busy(t_busy));
  fpga_urx u_urx (.clk(clk), .rst(rst | crst | ~pc), .rx(uart_txd_in), .valid(u_v), .data(u_d));
  fpga_bfifo u_ff (
      .clk(clk), .rst(rst | crst | ~pc), .wr(u_v), .wdata(u_d), .valid(f_v), .rdata(f_d8), .take(f_take));
  fpga_utx u_utx (
      .clk(clk), .rst(rst | crst), .ms(ms), .rdy_n(uo[5]), .valid(t_v), .data(t_d), .take(t_take), .busy(t_busy), .tx(h_rx));
  wire [3:0] running;
  fpga_runmon u_mon (.clk(clk), .rst(rst | crst), .vld(t_take), .b(t_d), .run(running));

  // ---------------- the chip ----------------
  wire [7:0] uio_o, uio_e;
  wire       echo = ~pc & run_img & (img == 2'd0);   // image 0: the USB-UART joins the program's RXD / TXD
  wire [7:0] ui   = {ja[7] & (uart_txd_in | ~echo), ja[6:4], h_rx, ja[2:0]};
  reg        chip_rst_n;
  always @(posedge clk) chip_rst_n <= ~(rst | crst);
  tt_um_notcleo_jspe u_chip (
      .ui_in(ui), .uo_out(uo), .uio_in(jc), .uio_out(uio_o), .uio_oe(uio_e), .ena(1'b1), .clk(clk), .rst_n(chip_rst_n));

  assign jb = uo;
  genvar k;
  generate
    for (k = 0; k < 8; k = k + 1) begin : g_io        // one IOBUF per pin
      assign jc[k] = uio_e[k] ? uio_o[k] : 1'bz;
    end
  endgenerate

  // ---------------- probes and LEDs ----------------
  (* ASYNC_REG = "TRUE" *) reg [7:0] j1, j2;
  (* ASYNC_REG = "TRUE" *) reg [1:0] r1;
  reg [3:0] sel;
  always @(posedge clk) begin
    j1 <= jc;
    j2 <= j1;
    r1 <= {r1[0], ui[7]};
    case (view)
      2'd0:    sel <= {2'b00, uo[0], r1[1]};          // RXD, TXD
      2'd1:    sel <= {j2[3], j2[2], j2[1], j2[0]};   // CS, MOSI, MISO, SCK
      2'd2:    sel <= {j2[2], j2[1], j2[6], j2[5]};   // SDA, SCL, target SDA, target SCL
      default: sel <= {uo[7], uo[2], uo[1], uo[6]};   // PWM, then uo 1, 2, 7
    endcase
    jd           <= {sel, |running, uo[5], uo[4], h_rx};
    uart_rxd_out <= pc ? uo[4] : (uo[0] | ~echo | ~running[0]);
  end

  reg [9:0] hb;
  always @(posedge clk)
    if (rst) hb <= 10'd0;
    else if (ms) hb <= hb + 10'd1;
  assign led    = {~uo[5], |running, locked, hb[9]};
  assign led0_g = uo[6];
  wire _unused = &{1'b0, btn[3:1], ja[3], j2[7], j2[4]};
endmodule
