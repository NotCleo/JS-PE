(* Translation of src/jspe_engine.v: one engine = sequencer, timer, shifter, ALU / registers, logical pins.
   The five blocks feed each other, so their outputs are declared as wires first (as in the source) and assigned from
   the instances. Ports [sig] and [val] are the record fields [sig_] and [val_]. *)
open Hardcaml
open Signal
open Jspe_isa
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst : 'a
    ; run : 'a
    ; stop : 'a
    ; step : 'a
    ; exec : 'a
    ; exec_word : 'a [@bits 16]
    ; lvl : 'a [@bits 16]
    ; sig_ : 'a [@bits 8] [@rtlname "sig"]
    ; gnt : 'a
    ; mem_rdata : 'a [@bits 16]
    ; rx_rdata : 'a [@bits 8]
    ; rx_empty : 'a
    ; rx_ovf : 'a
    ; tx_full : 'a
    ; tx_empty : 'a
    ; lfsr : 'a [@bits 32]
    ; clr_ovr : 'a
    ; clr_ht : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { req : 'a
    ; we : 'a
    ; addr : 'a [@bits 9]
    ; wdata : 'a [@bits 16]
    ; rx_rd : 'a
    ; tx_wr : 'a
    ; tx_wdata : 'a [@bits 9]
    ; val_ : 'a [@bits 4] [@rtlname "val"]
    ; oe : 'a [@bits 4]
    ; sig_set : 'a [@bits 8]
    ; sig_clr : 'a [@bits 8]
    ; lf_step : 'a
    ; lf_bit : 'a
    ; lf_we : 'a
    ; lf_idx : 'a [@bits 3]
    ; lf_wdata : 'a [@bits 16]
    ; stat : 'a [@bits 16]
    ; ovr : 'a
    ; halted : 'a
    ; trap : 'a
    ; xm : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let { I.clk; rst; _ } = i in
  let seq = Jspe_seq.O.Of_signal.wires ~named:true () in
  let alu = Jspe_alu.O.Of_signal.wires ~named:true () in
  let timer = Jspe_timer.O.Of_signal.wires ~named:true () in
  let shift = Jspe_shift.O.Of_signal.wires ~named:true () in
  let epins = Jspe_epins.O.Of_signal.wires ~named:true () in
  let hrx = ~:(i.rx_empty) -- "hrx" in
  let htx = ~:(i.tx_full) -- "htx" in
  let ir = seq.ir in
  let fire = seq.fire in
  let opb = alu.opb in
  Jspe_seq.O.Of_signal.(
    seq
    <== Jspe_seq.hierarchical
          ~instance:"u_seq"
          scope
          { clk
          ; rst
          ; run_p = i.run
          ; stop_p = i.stop
          ; step_p = i.step
          ; exec_p = i.exec
          ; exec_word = i.exec_word
          ; clr_ovr = i.clr_ovr
          ; clr_ht = i.clr_ht
          ; rx_ovf = i.rx_ovf
          ; lv = epins.lv
          ; rise = epins.rise
          ; fall = epins.fall
          ; tick = timer.tick
          ; tock = timer.tock
          ; t_start = timer.t_start
          ; mis = shift.mis
          ; hrx
          ; htx
          ; fb = shift.b
          ; fpar = shift.par
          ; frun = shift.runc
          ; fw = shift.wnz
          ; loop_end = shift.loop_end
          ; z_n = alu.z_n
          ; cy_n = alu.cy_n
          ; flag_we = alu.flag_we
          ; opb
          ; wr_en = alu.wr_en
          ; wr_reg = alu.wr_reg
          ; wr_data = alu.wr_data.:[8, 0]
          ; maddr = alu.maddr
          ; gnt = i.gnt
          ; mem_rdata = i.mem_rdata
          });
  Jspe_alu.O.Of_signal.(
    alu
    <== Jspe_alu.hierarchical
          ~instance:"u_alu"
          scope
          { clk
          ; ir
          ; fire
          ; ld_done = seq.ld_done
          ; st_done = seq.st_done
          ; s = shift.s
          ; p = timer.p
          ; c = timer.c
          ; t = timer.t
          ; l = seq.l
          ; cy = seq.cy
          ; rx_rdata = i.rx_rdata
          ; rx_empty = i.rx_empty
          ; lfsr = i.lfsr
          ; sig_ = i.sig_
          ; mem_rdata = i.mem_rdata
          });
  Jspe_timer.O.Of_signal.(
    timer
    <== Jspe_timer.hierarchical
          ~instance:"u_timer"
          scope
          { clk
          ; rst
          ; ir
          ; fire
          ; opb
          ; wr_en = alu.wr_en
          ; wr_reg = alu.wr_reg
          ; wr_data = alu.wr_data
          ; rise = epins.rise
          ; fall = epins.fall
          });
  Jspe_shift.O.Of_signal.(
    shift
    <== Jspe_shift.hierarchical
          ~instance:"u_shift"
          scope
          { clk
          ; rst
          ; ir
          ; fire
          ; opb
          ; wr_en = alu.wr_en
          ; wr_reg = alu.wr_reg
          ; wr_data = alu.wr_data
          ; wb_en = alu.wb_en
          ; wb_reg = alu.wb_reg
          ; wb_data = alu.wb_data
          ; lv = epins.lv
          ; hrx
          ; htx
          ; rx_rdata = i.rx_rdata
          });
  Jspe_epins.O.Of_signal.(
    epins
    <== Jspe_epins.hierarchical
          ~instance:"u_epins"
          scope
          { clk
          ; rst
          ; ir
          ; fire
          ; opb
          ; lvl = i.lvl
          ; sig_ = i.sig_
          ; dcur = shift.dcur
          ; dact = shift.dact
          ; q = shift.q
          ; diff = shift.diff
          });
  (* glue: streams, signal flags, shared LFSR write, status *)
  let is_gm = (ir.:[15, 12] ==:. 0xD) -- "is_gm" in
  let is_strm = (is_gm &: (ir.:[11, 10] ==:. 1)) -- "is_strm" in
  let is_evt = (is_gm &: (ir.:[11, 10] ==:. 3)) -- "is_evt" in
  let tx_wr =
    fire &: (is_strm &: ~:(ir.:(8)) |: is_evt) &: htx |: shift.apush_stb
  in
  let tx_wdata =
    mux2
      ~:(ir.:(15))
      (gnd @: shift.apush_data)
      (mux2
         is_evt
         (of_int ~width:3 0b100 @: ir.:[9, 4])
         (gnd @: mux2 ir.:(7) opb.:[15, 8] opb.:[7, 0]))
  in
  let rx_rd = fire &: is_strm &: ir.:(8) &: hrx |: shift.apull_stb in
  let x_sset = (fire &: matches ir ~mask:i_sset_mask ~value:i_sset_val) -- "x_sset" in
  let x_sclr = (fire &: matches ir ~mask:i_sclr_mask ~value:i_sclr_val) -- "x_sclr" in
  let flag = binary_to_onehot ir.:[6, 4] in
  { req = seq.req
  ; we = seq.we
  ; addr = seq.addr
  ; wdata = opb
  ; rx_rd
  ; tx_wr
  ; tx_wdata
  ; val_ = epins.val_q
  ; oe = epins.oe_q
  ; sig_set = mux2 x_sset flag (zero 8)
  ; sig_clr = mux2 x_sclr flag (zero 8)
  ; lf_step = shift.lf_step
  ; lf_bit = shift.lf_bit
  ; lf_we =
      fire
      &: matches ir ~mask:i_wcfg_mask ~value:i_wcfg_val
      &: (ir.:[7, 6] ==:. 2)
      &: (ir.:[5, 3] <=:. 4)
  ; lf_idx = ir.:[5, 3]
  ; lf_wdata = opb
  ; stat =
      concat_msb
        [ ~:(i.tx_empty)
        ; ~:(i.rx_empty)
        ; seq.halted
        ; seq.trap
        ; seq.ovr
        ; seq.waiting
        ; seq.run
        ; seq.pc
        ]
  ; ovr = seq.ovr
  ; halted = seq.halted
  ; trap = seq.trap
  ; xm = seq.xm
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_engine" create
;;
