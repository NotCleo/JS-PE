`default_nettype none
// Properties of jspe_alu against ISA 3, 8.4-8.6, 8.8, 8.9 (I-15); alu.sby exposes r0, r1, r2
// Checked in clean clocks: at most one of fire / ld_done / st_done, a done strobe only with its ld / st in IR, no fire on
// an undefined word. The rest cannot occur: seq fire = arm & ~undef, armed => ~mo_v, h_mo, h_fl (seq.sby).
module fv_alu (
    input wire        clk,
    input wire [15:0] ir,
    input wire        fire,
    input wire        ld_done,
    input wire        st_done,
    input wire [15:0] s,
    input wire [15:0] p,
    input wire [15:0] c,
    input wire [15:0] t,
    input wire [8:0]  l,
    input wire        cy,
    input wire [7:0]  rx_rdata,
    input wire        rx_empty,
    input wire [31:0] lfsr,
    input wire [7:0]  sig,
    input wire [15:0] mem_rdata
);
`include "jspe_fv_isa.vh"
  wire [15:0] opb, wr_data, wb_data, r0, r1, r2;
  wire [2:0]  wr_reg;
  wire [1:0]  wb_reg;
  wire [8:0]  maddr;
  wire        wr_en, wb_en, z_n, cy_n, flag_we;

  jspe_alu dut (
      .clk(clk), .ir(ir), .fire(fire), .ld_done(ld_done), .st_done(st_done), .s(s), .p(p), .c(c), .t(t), .l(l),
      .cy(cy), .rx_rdata(rx_rdata), .rx_empty(rx_empty), .lfsr(lfsr), .sig(sig), .mem_rdata(mem_rdata),
      .opb(opb), .wr_en(wr_en), .wr_reg(wr_reg), .wr_data(wr_data), .wb_en(wb_en), .wb_reg(wb_reg),
      .wb_data(wb_data), .maddr(maddr), .z_n(z_n), .cy_n(cy_n), .flag_we(flag_we), .r0(r0), .r1(r1), .r2(r2)
  );

  // ISA 3: register codes 0-7; L reads zero-extended; IM / memory-base codes 0-3 = R0, R1, R2, S
  wire [127:0] rf = {7'd0, l, t, c, p, s, r2, r1, r0};
`define RV(k) rf[(k)*16 +: 16]

  // decode from the ISA 2 formats (isa.yaml masks)
  wire def   = !fv_undef(ir);
  wire f_alu = ir[15:10] == 6'b111100;                  // RX ALU: 00 op rd rs
  wire f_im  = ir[15:12] == 4'hE;                       // IM: op rd imm8
  wire f_mov = ir[15:10] == 6'b110100;                  // GM sub 0: k = rd, n = rs
  wire f_pl  = ir[15:8] == 8'hD5;                       // GM sub 1, k = 2 (pull) / 3 (pullh): ir[7] = k[0]
  wire f_gm  = ir[15:12] == 4'hD;
  wire f_mem = ir[15:9] == 7'b1111100;                  // RX 100 w reg rb mode 0
  wire f_cfg = ir[15:9] == 7'b1111101;                  // RX 101 r creg reg
  wire f_rc  = f_cfg && ir[8];
  wire [3:0]  aop = ir[9:6];
  wire [15:0] ra  = `RV(ir[5:3]);                        // ALU rd value
  wire [15:0] rb_ = `RV(ir[2:0]);                        // ALU rs value
  wire [1:0]  iop = ir[11:10];
  wire [15:0] ri  = `RV({1'b0, ir[9:8]});                // IM rd value
  wire [7:0]  imm = ir[7:0];
  wire [15:0] pv  = `RV(ir[6:4]);                       // pull rd / mov rs value

  // ISA 8.6: result, write, Z, CY
  reg [15:0] a_res;
  reg        a_cy, a_wr;
  always @(*) begin
    a_res = 16'd0;  a_cy = cy;  a_wr = 1'b1;
    case (aop)
      4'd0:  {a_cy, a_res} = {1'b0, ra} + {1'b0, rb_};
      4'd1:  {a_cy, a_res} = {1'b0, ra} + {1'b0, rb_} + {16'd0, cy};
      4'd2:  begin a_res = ra - rb_; a_cy = ra >= rb_; end
      4'd4:  begin a_res = ra - rb_; a_cy = ra >= rb_; a_wr = 1'b0; end
      4'd5:  a_res = ra & rb_;
      4'd6:  a_res = ra | rb_;
      4'd7:  a_res = ra ^ rb_;
      4'd8:  begin a_res = ra & rb_; a_wr = 1'b0; end
      4'd9:  begin a_res = rb_ << 1; a_cy = rb_[15]; end
      4'd10: begin a_res = rb_ >> 1; a_cy = rb_[0]; end
      4'd11: begin a_res = (rb_ << 1) | {15'd0, cy}; a_cy = rb_[15]; end
      4'd12: begin a_res = ({15'd0, cy} << 15) | (rb_ >> 1); a_cy = rb_[0]; end
      default: a_wr = 1'b0;
    endcase
  end

  // ISA 8.5
  wire [15:0] sx  = {{8{imm[7]}}, imm};
  wire [16:0] iad = {1'b0, ri} + {1'b0, sx};
  wire [15:0] icm = ri - {8'd0, imm};

  // ISA 8.8: address and write-back
  wire [15:0] mb   = `RV({1'b0, ir[4:3]});
  wire [15:0] moff = ir[2] ? s : {15'd0, ir[1]};
  wire [15:0] madr = mb + moff;
  wire        m_wb = ir[1];

  // ISA 8.9: rcfg value
  wire [4:0]  cr = ir[7:3];
  wire [15:0] cv = (cr == 5'h10) ? lfsr[15:0] : (cr == 5'h11) ? lfsr[31:16] : (cr == 5'h15) ? {8'd0, sig} : 16'd0;

  wire clean = (fire + ld_done + st_done <= 2'd1) && (!fire || def) &&
               (!ld_done || (def && f_mem && !ir[8])) && (!st_done || (def && f_mem && ir[8]));

  // expected register-write port, write-back port and flag strobe
  reg        e_wr, e_wb, e_fl, e_z, e_cy;
  reg [2:0]  e_rd;
  reg [15:0] e_wd;
  always @(*) begin
    e_wr = 1'b0;  e_rd = 3'd0;  e_wd = 16'd0;  e_wb = 1'b0;  e_fl = 1'b0;  e_z = 1'b0;  e_cy = 1'b0;
    if (ld_done) begin
      e_wr = 1'b1;  e_rd = ir[7:5];  e_wd = mem_rdata;  e_wb = m_wb;
    end else if (st_done) begin
      e_wb = m_wb;
    end else if (fire) begin
      if (f_alu) begin
        e_wr = a_wr;  e_rd = ir[5:3];  e_wd = a_res;  e_fl = 1'b1;  e_z = a_res == 16'd0;  e_cy = a_cy;
      end else if (f_im) begin
        e_rd = {1'b0, ir[9:8]};
        case (iop)
          2'd0: begin e_wr = 1'b1; e_wd = {8'd0, imm}; end
          2'd1: begin e_wr = 1'b1; e_wd = {imm, ri[7:0]}; end
          2'd2: begin e_wr = 1'b1; e_wd = iad[15:0]; e_fl = 1'b1; e_z = iad[15:0] == 16'd0; e_cy = iad[16]; end
          default: begin e_fl = 1'b1; e_z = icm == 16'd0; e_cy = ri >= {8'd0, imm}; end
        endcase
      end else if (f_mov) begin
        e_wr = 1'b1;  e_rd = ir[9:7];  e_wd = pv;
      end else if (f_pl) begin
        e_wr = !rx_empty;  e_rd = ir[6:4];  e_wd = ir[7] ? {rx_rdata, pv[7:0]} : {8'd0, rx_rdata};
      end else if (f_rc) begin
        e_wr = 1'b1;  e_rd = ir[2:0];  e_wd = cv;
      end
    end
  end

  // expected R0-R2 next: write-back first, the loaded value wins when rd == rb (ISA 8.8)
  wire [15:0] n0 = (e_wr && e_rd == 3'd0) ? e_wd : (e_wb && ir[4:3] == 2'd0) ? madr : r0;
  wire [15:0] n1 = (e_wr && e_rd == 3'd1) ? e_wd : (e_wb && ir[4:3] == 2'd1) ? madr : r1;
  wire [15:0] n2 = (e_wr && e_rd == 3'd2) ? e_wd : (e_wb && ir[4:3] == 2'd2) ? madr : r2;

  reg        f_past = 1'b0, cl_q = 1'b0;
  reg [15:0] n0_q, n1_q, n2_q, r0_q;
  reg        k0_q, k1_q, k2_q;
  always @(posedge clk) begin
    r0_q   <= r0;
    k0_q   <= ld_done && ir[7:5] == 3'd0 && ir[4:3] == 2'd0 && m_wb;   // ld R0, [R0+..]!: loaded value wins
    k1_q   <= fire && f_pl && ir[7] && ir[6:4] == 3'd1 && !rx_empty;  // pullh R1
    k2_q   <= fire && f_alu && aop == 4'd1 && ir[5:3] == 3'd2 && cy;  // adc R2 with CY
    f_past <= 1'b1;
    cl_q   <= clean;
    n0_q   <= n0;
    n1_q   <= n1;
    n2_q   <= n2;
  end

  always @(*) begin
    if (clean) begin
      a_wport: assert (wr_en == e_wr && (!e_wr || (wr_reg == e_rd && wr_data == e_wd))); // write port: ALU, IM, mov, pull, rcfg, ld data
      a_wb:    assert (wb_en == e_wb && (!e_wb || (wb_reg == ir[4:3] && wb_data == madr))); // ld/st write-back rb <- address at completion
      a_flw:   assert (flag_we == e_fl);              // Z, CY written by ALU and IM add/cmp only
      a_flags: assert (!e_fl || (z_n == e_z && cy_n == e_cy)); // Z, CY per ISA 8.5 / 8.6
    end
    if (def && f_mem) begin
      a_maddr: assert (maddr == madr[8:0]);           // every clock the memory instruction is in IR
      a_std:   assert (opb == `RV(ir[7:5]));           // st data = rs, read in the completion clock (D066)
    end
    if (def && f_gm) a_opb_gm: assert (opb == `RV(ir[6:4]));    // push / pushh / tset rs (n field)
    if (def && f_cfg) a_opb_cfg: assert (opb == `RV(ir[2:0])); // wcfg rs
    if (f_past && cl_q) begin
      a_r0: assert (r0 == n0_q);                     // R0 next = ISA (write-back, then rd; ld wins)
      a_r1: assert (r1 == n1_q);                     // R1 next as R0
      a_r2: assert (r2 == n2_q);                     // R2 next as R0
    end
  end

  // covers: each of the 12 ALU ops with CY 0 / 1, ld with rd == rb and write-back, pullh, rcfg, tset rs, st T
  wire cf = clean && fire && f_alu;
  always @(*) begin
    c_flags_add0: cover (cf && aop == 4'd0 && !cy_n && !z_n);
    c_flags_add1: cover (cf && aop == 4'd0 && cy_n);
    c_flags_adc0: cover (cf && aop == 4'd1 && !cy_n && !z_n);
    c_flags_adc1: cover (cf && aop == 4'd1 && cy_n);
    c_flags_sub0: cover (cf && aop == 4'd2 && !cy_n && !z_n);
    c_flags_sub1: cover (cf && aop == 4'd2 && cy_n);
    c_flags_cmp0: cover (cf && aop == 4'd4 && !cy_n && !z_n);
    c_flags_cmp1: cover (cf && aop == 4'd4 && cy_n);
    c_flags_and0: cover (cf && aop == 4'd5 && !cy_n && !z_n);
    c_flags_and1: cover (cf && aop == 4'd5 && cy_n);
    c_flags_or0: cover (cf && aop == 4'd6 && !cy_n && !z_n);
    c_flags_or1: cover (cf && aop == 4'd6 && cy_n);
    c_flags_xor0: cover (cf && aop == 4'd7 && !cy_n && !z_n);
    c_flags_xor1: cover (cf && aop == 4'd7 && cy_n);
    c_flags_tst0: cover (cf && aop == 4'd8 && !cy_n && !z_n);
    c_flags_tst1: cover (cf && aop == 4'd8 && cy_n);
    c_flags_shl0: cover (cf && aop == 4'd9 && !cy_n && !z_n);
    c_flags_shl1: cover (cf && aop == 4'd9 && cy_n);
    c_flags_shr0: cover (cf && aop == 4'd10 && !cy_n && !z_n);
    c_flags_shr1: cover (cf && aop == 4'd10 && cy_n);
    c_flags_rlc0: cover (cf && aop == 4'd11 && !cy_n && !z_n);
    c_flags_rlc1: cover (cf && aop == 4'd11 && cy_n);
    c_flags_rrc0: cover (cf && aop == 4'd12 && !cy_n && !z_n);
    c_flags_rrc1: cover (cf && aop == 4'd12 && cy_n);
  end

  always @(*) begin
    c_wb_ld:    cover (clean && ld_done && ir[7:5] == {1'b0, ir[4:3]} && m_wb);
    c_wb_st:    cover (clean && st_done && m_wb && ir[2]);
    c_wport_pl: cover (clean && fire && f_pl && ir[7] && !rx_empty);
    c_wport_rc: cover (clean && fire && f_rc && cr == 5'h11);
    c_flw_im:   cover (clean && fire && f_im && iop == 2'd3 && e_cy && !e_z);
    c_maddr:    cover (def && f_mem && ir[2] && madr[15:9] != 7'd0);
    c_std:      cover (clean && st_done && ir[7:5] == 3'd6);
    c_opb_gm:   cover (clean && fire && ir[15:7] == 9'b110110001);
    c_opb_cfg:  cover (clean && fire && f_cfg && !ir[8]);
    c_r0:       cover (f_past && cl_q && k0_q && r0 != r0_q);
    c_r1:       cover (f_past && cl_q && k1_q);
    c_r2:       cover (f_past && cl_q && k2_q);
  end
`undef RV
endmodule
