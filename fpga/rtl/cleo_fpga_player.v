/*
 * Copyright (c) 2026 NotCleo
 * SPDX-License-Identifier: Apache-2.0
 */
`default_nettype none
// The host of one Cleo: a small microcoded machine that plays the recorded byte streams of host/jspe.py into Cleo's host
// link, checks every answer, prints to the console and keeps step with the other host. ROM: fpga/tools/gen_rom.py.
// Every waiting instruction has a timeout, and a failed check jumps to a fixed vector: it cannot hang with pads driven.
module cleo_fpga_player #(
    parameter ROLE_B   = 0,
    parameter ROM_FILE = "rom_a.hex",
    parameter ROM_AW   = 14,
    parameter MS_US    = 1000,          // us per "ms" (shorter in simulation only)
    parameter BUILD_ID = 0
) (
    input  wire        clk,
    input  wire        rst_n,
    // Cleo
    output reg  [7:0]  tx_d,
    output reg         tx_go,
    input  wire        tx_busy,
    input  wire        h_rdy,           // 0 = ready
    output reg         chip_rst_n,
    output reg         sel48,
    output reg  [2:0]  route,           // 0 = every pad off
    output wire        rec_start,
    // queues
    output reg         q_flush,
    output reg  [2:0]  q_sel,
    output reg         q_pop,
    input  wire [8:0]  q_item,
    input  wire [5:0]  q_avail,
    input  wire        q_err,
    input  wire [7:0]  q_err_code,
    output reg  [9:0]  rd_len,
    output reg  [3:0]  discard,
    // console and display
    output reg  [7:0]  c_d,
    output reg         c_wr,
    input  wire        c_full,
    output reg         o_wr,
    output reg  [5:0]  o_pos,
    output reg         o_own,           // 1 = the status driver owns the display
    // the other host
    output wire [39:0] p_tx,
    input  wire [39:0] p_rx,
    input  wire        p_up,
    // wires, request, status
    input  wire [9:0]  wires,           // synchronised levels of the ten wires
    output reg  [9:0]  wire_low,        // wiring check: pull these low
    input  wire [3:0]  sw,
    input  wire        btn,             // start or repeat, one clock
    input  wire        remote,          // the script runs the board: no demo waits for a person
    input  wire        freq_ok,
    input  wire        aux_ok,          // A: the first self-test may start; B: the Ethernet PHY is out of its reset
    output reg  [3:0]  demo,
    output reg  [2:0]  state,
    output reg         joy_go,          // B: the Joybus console asks 0 identify, 1 state
    output reg         joy_cmd,
    output wire [31:0] res,             // two bits per demo: 0 pass, 1 fail, 2 skip, 3 not run
    output reg  [3:0]  run              // counts the starts
);
  localparam [31:0] ID = BUILD_ID;
  localparam ST_SAFE = 3'd0, ST_FAIL = 3'd4;
  localparam [ROM_AW-1:0] V_FAIL = 2, V_ABORT = 4;    // and 32 + 2 x demo
  localparam OP_SEND = 4'd0, OP_DATA = 4'd1, OP_EXP = 4'd2, OP_GET = 4'd3, OP_WUS = 4'd4, OP_WMS = 4'd5, OP_PUTC = 4'd6,
             OP_PUTX = 4'd7, OP_SETR = 4'd8, OP_JMP = 4'd9, OP_CTL = 4'd10, OP_SYNC = 4'd11, OP_JTAB = 4'd12;
  localparam F_A = 3'd0, F_W = 3'd1, F_L = 3'd2, X = 3'd3, X2 = 3'd4, J1 = 3'd5, J2 = 3'd6, J3 = 3'd7;

  (* ram_style = "block" *) reg [15:0] rom [0:(1 << ROM_AW) - 1];
  initial $readmemh(ROM_FILE, rom);
  reg [15:0]       rq, ir;
  reg [ROM_AW-1:0] pc;
  always @(posedge clk) rq <= rom[pc];

  reg [2:0]  fs;
  reg        xs;                        // second step of DATA escapes / settle of a queue read
  reg [1:0]  ws;
  reg [8:0]  acc;
  reg [9:0]  r0, r1, w;
  reg        tmo;                       // last GET ran into its time limit
  reg        trapen, uf0, uf1;
  reg [1:0]  result;                    // of the running demo: 0 pass, 1 fail, 2 skip
  reg [1:0]  results [0:15];
  reg        all;
  reg [7:0]  step;
  reg        aux_cmd;                   // A: ask B to pull its wires low
  reg        aux_use;                   // B: show a value to A instead of the wires
  reg  [7:0] aux_val;
  reg        restart;
  reg [15:0] f_pc, f_exp, f_got;        // the failed check, for the message
  reg [2:0]  dig;
  reg [31:0] hex;

  // time base
  reg [5:0]  us;
  reg [9:0]  msd;
  reg        t_us, t_ms;
  reg [15:0] tm;                        // time left, in the unit of the instruction
  wire [5:0] us_top = sel48 ? 6'd47 : 6'd49;
  always @(posedge clk)
    if (!rst_n) begin
      us   <= 6'd0;
      msd  <= 10'd0;
      t_us <= 1'b0;
      t_ms <= 1'b0;
    end else begin
      t_us <= us == us_top;
      us   <= us == us_top ? 6'd0 : us + 6'd1;
      t_ms <= 1'b0;
      if (t_us) begin
        msd <= msd == MS_US - 1 ? 10'd0 : msd + 10'd1;
        if (msd == MS_US - 1) t_ms <= 1'b1;
      end
    end

  // the other host's frame: {demo, run, all, 0, sel48, 0, 0, state, step, aux}
  wire [3:0]  p_demo  = p_rx[39:36];
  wire [3:0]  p_run   = p_rx[35:32];
  wire        p_all   = p_rx[31];
  wire [2:0]  p_state = p_rx[26:24];
  wire [7:0]  p_step  = p_rx[23:16];
  wire [15:0] p_aux   = p_rx[15:0];
  wire [15:0] aux = state == ST_FAIL ? f_pc : aux_cmd ? {6'h20, w} :
                    aux_use ? {8'h40, aux_val} : {6'd0, wires};
  assign p_tx = {demo, run, all, 1'b0, sel48, 2'b00, state, step, aux};

  wire run_eq = p_run == run;
  wire p_safe = p_state == ST_SAFE;     // the other host stopped, or was reset
  wire chg    = ROLE_B ? ~run_eq : restart;
  wire [15:0] flags = {q_avail[5], 1'b0, q_avail[4], q_avail[3:0], aux_ok, uf1, uf0, all, freq_ok, chg, run_eq, p_up,
                       tmo};
  wire abort = trapen & (chg | ~p_up | p_safe);

  reg taken;
  always @(*)
    case (ir[11:8])
      4'd0: taken = 1'b1;
      4'd1: taken = acc == {1'b0, ir[7:0]};
      4'd2: taken = acc == {1'b1, ir[7:0]};
      4'd3: taken = acc[{1'b0, ir[2:0]}];
      4'd4: taken = flags[ir[3:0]];
      4'd5: taken = ~flags[ir[3:0]];
      4'd6: taken = (ir[0] ? r1 : r0) != 10'd1;
      4'd7: taken = p_state == ir[2:0];
      4'd8: taken = wires == w;
      4'd9: taken = p_aux[9:0] == w;
      4'd10: taken = demo == ir[3:0];
      4'd11: taken = results[demo] == ir[1:0];
      4'd12: taken = p_state >= ir[2:0];
      4'd13: taken = result == ir[1:0];
      4'd14: taken = 1'b0;
      default: taken = p_step >= ir[7:0];
    endcase

  assign rec_start = fs == X && ir[15:8] == {OP_CTL, 4'd6};
  wire q_has = q_avail[q_sel];
  integer i;
  genvar g;
  generate
    for (g = 0; g < 16; g = g + 1) begin : g_res
      assign res[2 * g +: 2] = results[g];
    end
  endgenerate

  always @(posedge clk)
    if (!rst_n) begin
      fs      <= F_A;
      pc      <= {ROM_AW{1'b0}};
      ir      <= 16'd0;
      xs      <= 1'b0;
      ws      <= 2'd0;
      acc     <= 9'd0;
      r0      <= 10'd0;
      r1      <= 10'd0;
      w       <= 10'd0;
      tmo     <= 1'b0;
      trapen  <= 1'b0;
      uf0     <= 1'b0;
      uf1     <= 1'b0;
      result  <= 2'd0;
      run     <= 4'd0;
      all     <= 1'b0;
      step    <= 8'd0;
      aux_cmd <= 1'b0;
      aux_use <= 1'b0;
      aux_val <= 8'd0;
      restart <= 1'b0;
      f_pc    <= 16'd0;
      f_exp   <= 16'd0;
      f_got   <= 16'd0;
      dig     <= 3'd0;
      hex     <= 32'd0;
      tm      <= 16'd0;
      tx_d    <= 8'd0;
      tx_go   <= 1'b0;
      sel48   <= 1'b0;
      route   <= 3'd0;
      q_flush <= 1'b0;
      q_sel   <= 3'd0;
      q_pop   <= 1'b0;
      rd_len  <= 10'd0;
      discard <= 4'd0;
      c_d     <= 8'd0;
      c_wr    <= 1'b0;
      o_wr    <= 1'b0;
      o_pos   <= 6'd0;
      o_own   <= 1'b1;
      demo    <= 4'd0;
      state   <= ST_SAFE;
      wire_low   <= 10'd0;
      chip_rst_n <= 1'b0;
      joy_go     <= 1'b0;
      joy_cmd    <= 1'b0;
      for (i = 0; i < 16; i = i + 1) results[i] <= 2'd3;
    end else begin
      tx_go   <= 1'b0;
      q_pop   <= 1'b0;
      q_flush <= 1'b0;
      c_wr    <= 1'b0;
      o_wr    <= 1'b0;
      joy_go  <= 1'b0;
      if (o_wr) o_pos <= o_pos + 6'd1;
      if (btn) restart <= 1'b1;
      // B pulls the wires A asks for while it runs the wiring check
      if (ROLE_B) wire_low <= p_up && uf1 && p_aux[15] ? p_aux[9:0] : 10'd0;
      if (tm != 16'd0 && (ir[15:12] == OP_WUS ? t_us : t_ms)) tm <= tm - 16'd1;

      case (fs)
        F_A: fs <= F_W;                 // pc -> rom
        F_W: fs <= F_L;
        F_L: begin
          ir <= rq;
          pc <= pc + 1'b1;
          fs <= X;
          xs <= 1'b0;
          ws <= 2'd0;
          case (rq[15:12])
            OP_WUS, OP_WMS: tm <= {4'd0, rq[11:0]} + 16'd1;
            OP_GET: begin
              tm    <= rq[11:4] == 8'd0 ? 16'd100 : {4'd0, rq[11:4], 4'd0};
              q_sel <= rq[2:0];
            end
            OP_EXP: begin
              tm    <= 16'd100;
              q_sel <= rq[11:9];
            end
            OP_SYNC: tm <= 16'd20000;
            default: tm <= 16'd200;
          endcase
        end
        X:
          case (ir[15:12])
            OP_SEND:
              if (!tx_busy && !tx_go) begin
                tx_d  <= ir[7:0];
                tx_go <= 1'b1;
                fs    <= F_A;
              end
            OP_DATA:                    // [8] = the accumulator, with ESC doubled
              if (!tx_busy && !tx_go) begin
                if (ws != 2'd3) ws <= ws + 2'd1;      // H_RDY after the last byte
                else if (!h_rdy) begin
                  tx_d  <= ir[8] ? acc[7:0] : ir[7:0];
                  tx_go <= 1'b1;
                  ws    <= 2'd0;
                  xs    <= 1'b1;
                  if (!(ir[8] && acc[7:0] == 8'h1B && !xs)) fs <= F_A;
                end else if (tm == 16'd0) begin
                  f_exp <= 16'hFFF0;
                  f_got <= 16'd0;
                  fs    <= J3;
                end
              end
            OP_EXP, OP_GET:
              if (ws != 2'd3) ws <= ws + 2'd1;        // queue select -> BRAM output
              else if (q_has) fs <= X2;
              else if (tm == 16'd0) begin
                tmo   <= 1'b1;
                f_exp <= ir[15:12] == OP_EXP ? {7'd0, ir[8:0]} : 16'hFFF1;
                f_got <= 16'hFFFF;
                fs    <= ir[15:12] == OP_GET && ir[3] ? F_A : J3;
              end
            OP_WUS, OP_WMS: if (tm == 16'd0) fs <= F_A;
            OP_PUTC:
              if (ir[8]) begin
                c_d  <= ir[7:0];
                o_wr <= 1'b1;
                fs   <= F_A;
              end else if (!c_full && !c_wr) begin
                c_d  <= ir[7:0];
                c_wr <= 1'b1;
                fs   <= F_A;
              end
            OP_PUTX: begin
              xs <= 1'b1;
              if (!xs)
                case (ir[3:0])
                  4'd0: begin hex <= {acc[7:0], 24'd0}; dig <= 3'd2; end
                  4'd1: begin hex <= {f_pc, 16'd0};     dig <= 3'd4; end
                  4'd2: begin hex <= {f_exp, 16'd0};    dig <= 3'd4; end
                  4'd3: begin hex <= {f_got, 16'd0};    dig <= 3'd4; end
                  4'd4: begin hex <= {6'd0, p_aux[9:0], 16'd0}; dig <= 3'd4; end
                  4'd5: begin hex <= {6'd0, wires, 16'd0};      dig <= 3'd4; end
                  4'd6: begin hex <= {ID[27:0], 4'd0}; dig <= 3'd7; end
                  4'd7: begin hex <= {p_aux, 16'd0};    dig <= 3'd4; end
                  4'd8: begin                           // demo number, two decimal digits
                    hex <= {3'd0, demo > 4'd9, demo > 4'd9 ? demo - 4'd10 : demo, 24'd0};
                    dig <= 3'd2;
                  end
                  4'd9: begin hex <= {p_aux[7:0], 24'd0}; dig <= 3'd2; end
                  default: begin c_d <= acc[7:0]; dig <= 3'd0; end
                endcase
              else if (!c_full && !c_wr) begin
                c_wr <= 1'b1;
                if (dig == 3'd0) fs <= F_A;             // one character
                else begin
                  c_d <= hex[31:28] > 4'd9 ? {4'd0, hex[31:28]} + 8'h37 : {4'h3, hex[31:28]};
                  hex <= {hex[27:0], 4'd0};
                  dig <= dig - 3'd1;
                  if (dig == 3'd1) fs <= F_A;
                end
              end
            end
            OP_SETR: begin
              case (ir[11:10])
                2'd0: r0 <= ir[9:0];
                2'd1: r1 <= ir[9:0];
                2'd2: rd_len <= ir[9:0];
                default: w <= ir[9:0];
              endcase
              fs <= F_A;
            end
            OP_JMP: begin
              if (ir[11:8] == 4'd6) begin
                if (ir[0]) r1 <= r1 - 10'd1;
                else r0 <= r0 - 10'd1;
              end
              xs <= taken;
              fs <= J1;
            end
            OP_CTL: begin
              fs <= F_A;
              case (ir[11:8])
                4'd0: chip_rst_n <= ir[0];
                4'd1: if (!chip_rst_n) sel48 <= ir[0];
                4'd2: route <= ir[2:0];
                4'd3:
                  if (ROLE_B) begin
                    aux_use <= 1'b1;
                    aux_val <= acc[7:0];
                  end else wire_low <= ir[0] ? w : 10'd0;
                4'd4: aux_cmd <= ir[0];
                4'd5: state <= ir[2:0];
                4'd6: begin                             // a new run
                  run     <= ROLE_B ? p_run : run + 4'd1;
                  all     <= ROLE_B ? p_all : uf0 | remote;
                  if (ROLE_B) demo <= p_demo;
                  step    <= 8'd0;
                  result  <= 2'd0;
                  q_flush <= 1'b1;
                  discard <= 4'd0;
                  tmo     <= 1'b0;
                  aux_use <= 1'b0;
                  uf1     <= 1'b0;
                end
                4'd7: begin
                  result <= ir[1:0];
                  if (ir[2]) results[demo] <= ir[1:0];
                end
                4'd8: discard <= ir[3:0];
                4'd9: trapen <= ir[0];
                4'd10: begin                            // user flags
                  if (ir[1]) uf1 <= ir[0];
                  else uf0 <= ir[0];
                end
                4'd12: q_flush <= 1'b1;
                4'd13: begin
                  o_pos <= ir[5:0];
                  o_own <= ~ir[7];
                end
                4'd14:                                  // demo number: from the switches, the next one, or fixed
                  if (ir[5:4] == 2'd0) begin
                    demo    <= sw;
                    restart <= 1'b0;
                  end else if (ir[5:4] == 2'd1) demo <= demo + 4'd1;
                  else demo <= ir[3:0];
                default: begin
                  joy_go  <= 1'b1;
                  joy_cmd <= ir[0];
                end
              endcase
            end
            OP_SYNC: begin
              step <= ir[7:0];
              if (run_eq && p_step >= ir[7:0] && xs) fs <= F_A;
              else if (p_state == ST_FAIL && run_eq || tm == 16'd0) begin
                f_exp <= 16'hFFF2;
                f_got <= {8'd0, p_step};
                fs    <= J3;
              end
              xs <= 1'b1;
            end
            OP_JTAB: begin
              pc <= {{(ROM_AW - 6){1'b0}}, 1'b1, demo, 1'b0};    // V_TAB + 2 x demo
              fs <= F_A;
            end
            default: fs <= J3;
          endcase
        X2: begin                       // an item has arrived
          acc   <= q_item;
          tmo   <= 1'b0;
          q_pop <= 1'b1;
          fs    <= F_A;
          if (ir[15:12] == OP_EXP && q_item != ir[8:0]) begin
            f_exp <= {7'd0, ir[8:0]};
            f_got <= {7'd0, q_item};
            fs    <= J3;
          end
        end
        J1: fs <= J2;                   // the target word is on its way (pc already points at it)
        J2: begin
          pc <= xs ? rq[ROM_AW-1:0] : pc + 1'b1;
          fs <= F_A;
        end
        default: begin                  // J3: a check failed
          f_pc   <= {{(16 - ROM_AW){1'b0}}, pc} - 16'd1;
          pc     <= V_FAIL;
          trapen <= 1'b0;
          fs     <= F_A;
        end
      endcase

      if (trapen && q_err && fs != J3) begin
        f_exp <= 16'hFFF3;
        f_got <= {8'd0, q_err_code};
        fs    <= J3;
      end
      if (abort) begin                  // the request changed or the other host went silent
        trapen <= 1'b0;
        pc     <= V_ABORT;
        fs     <= F_A;
      end
      if (route != 3'd0 && !p_up) route <= 3'd0;
    end
  wire _unused = &{1'b0, p_rx};
endmodule
`default_nettype wire
