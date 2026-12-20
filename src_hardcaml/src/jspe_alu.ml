(* Translation of src/jspe_alu.v: engine registers R0-R2, operand muxes, ALU, shared adder.
   r0-r2 have no reset, as in the source. The input port [sig] is the record field [sig_]. *)
open Hardcaml
open Signal
open Jspe_isa
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; ir : 'a [@bits 16]
    ; fire : 'a
    ; ld_done : 'a
    ; st_done : 'a
    ; s : 'a [@bits 16]
    ; p : 'a [@bits 16]
    ; c : 'a [@bits 16]
    ; t : 'a [@bits 16]
    ; l : 'a [@bits 9]
    ; cy : 'a
    ; rx_rdata : 'a [@bits 8]
    ; rx_empty : 'a
    ; lfsr : 'a [@bits 32]
    ; sig_ : 'a [@bits 8] [@rtlname "sig"]
    ; mem_rdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { opb : 'a [@bits 16]
    ; wr_en : 'a
    ; wr_reg : 'a [@bits 3]
    ; wr_data : 'a [@bits 16]
    ; wb_en : 'a
    ; wb_reg : 'a [@bits 2]
    ; wb_data : 'a [@bits 16]
    ; maddr : 'a [@bits 9]
    ; z_n : 'a
    ; cy_n : 'a
    ; flag_we : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let ir = i.ir in
  let spec = no_reset i.clk in
  let r0 = reg_var scope spec ~width:16 "r0" in
  let r1 = reg_var scope spec ~width:16 "r1" in
  let r2 = reg_var scope spec ~width:16 "r2" in
  let is_gm = (ir.:[15, 12] ==:. 0xD) -- "is_gm" in
  let is_im = (ir.:[15, 12] ==:. 0xE) -- "is_im" in
  let is_rx = (ir.:[15, 12] ==:. 0xF) -- "is_rx" in
  let is_mov = (is_gm &: (ir.:[11, 10] ==:. 0)) -- "is_mov" in
  let is_pull = (is_gm &: (ir.:[11, 10] ==:. 1) &: ir.:(8)) -- "is_pull" in
  let is_alu = (is_rx &: (ir.:[11, 10] ==:. 0)) -- "is_alu" in
  let is_mem = (is_rx &: (ir.:[11, 9] ==:. 4)) -- "is_mem" in
  let is_rcfg = (is_rx &: (ir.:[11, 8] ==:. 0xB)) -- "is_rcfg" in
  let op = ir.:[9, 6] -- "op" in
  let iop = ir.:[11, 10] -- "iop" in
  let creg = ir.:[7, 3] -- "creg" in
  (* operand A: rd (ALU, IM, pullh) or the memory base; operand B: rs *)
  let a_sel =
    mux2
      is_mem
      (gnd @: ir.:[4, 3])
      (mux2 is_im (gnd @: ir.:[9, 8]) (mux2 is_alu ir.:[5, 3] ir.:[6, 4]))
    -- "a_sel"
  in
  let b_sel = mux2 is_gm ir.:[6, 4] (mux2 is_mem ir.:[7, 5] ir.:[2, 0]) -- "b_sel" in
  (* REG_R0 .. REG_T = 0 .. 6, default L *)
  let operand sel =
    mux sel [ r0.value; r1.value; r2.value; i.s; i.p; i.c; i.t; uresize i.l 16 ]
  in
  let opa = operand a_sel -- "opa" in
  let opb = operand b_sel in
  (* one adder: ALU add/adc/sub/cmp, IM add/cmp, rb + 0/1/S *)
  let sub =
    mux2 is_alu ((op ==: alu_sub) |: (op ==: alu_cmp)) (is_im &: (iop ==: imm_cmp)) -- "sub"
  in
  let cin = (sub |: (is_alu &: (op ==: alu_adc) &: i.cy)) -- "cin" in
  let add_b =
    mux2
      is_mem
      (mux2 ir.:(2) i.s (uresize ir.:(1) 16))
      (mux2 is_im (fill (ir.:(7) &: (iop ==: imm_add)) 8 @: ir.:[7, 0]) opb)
    -- "add_b"
  in
  let sum17 = ue opa +: ue (add_b ^: fill sub 16) +: uresize cin 17 in
  let sum17 = sum17 -- "sum17" in
  let sum = sum17.:[15, 0] -- "sum" in
  let co = sum17.:(16) -- "co" in
  let ares = wire_var scope ~default:sum "ares" in
  let acy = wire_var scope ~default:co "acy" in
  Always.(
    compile
      [ switch
          op
          [ alu_and, [ ares <-- (opa &: opb); acy <-- i.cy ]
          ; alu_tst, [ ares <-- (opa &: opb); acy <-- i.cy ]
          ; alu_or, [ ares <-- (opa |: opb); acy <-- i.cy ]
          ; alu_xor, [ ares <-- (opa ^: opb); acy <-- i.cy ]
          ; alu_shl, [ ares <-- opb.:[14, 0] @: gnd; acy <-- opb.:(15) ]
          ; alu_rlc, [ ares <-- opb.:[14, 0] @: i.cy; acy <-- opb.:(15) ]
          ; alu_shr, [ ares <-- gnd @: opb.:[15, 1]; acy <-- opb.:(0) ]
          ; alu_rrc, [ ares <-- i.cy @: opb.:[15, 1]; acy <-- opb.:(0) ]
          ]
      ]);
  let ares = ares.value in
  let z_n = mux2 is_alu (ares ==:. 0) (sum ==:. 0) in
  let cy_n = mux2 is_alu acy.value co in
  let flag_we = i.fire &: (is_alu |: (is_im &: iop.:(1))) in
  (* byte forms: li / lih, pull / pullh *)
  let bytev = mux2 is_im ir.:[7, 0] i.rx_rdata -- "bytev" in
  let hi = mux2 is_im iop.:(0) ir.:(7) -- "hi" in
  let bres = mux2 hi (bytev @: opa.:[7, 0]) (zero 8 @: bytev) -- "bres" in
  let cval =
    mux2
      (creg ==: creg_lfsr_lo)
      i.lfsr.:[15, 0]
      (mux2
         (creg ==: creg_lfsr_hi)
         i.lfsr.:[31, 16]
         (mux2 (creg ==: creg_sig) (zero 8 @: i.sig_) (zero 16)))
    -- "cval"
  in
  let wr_data =
    mux2
      i.ld_done
      i.mem_rdata
      (mux2
         is_alu
         ares
         (mux2 is_im (mux2 iop.:(1) sum bres) (mux2 is_mov opb (mux2 is_pull bres cval))))
  in
  let wr_reg =
    mux2
      i.ld_done
      ir.:[7, 5]
      (mux2
         is_alu
         ir.:[5, 3]
         (mux2
            is_im
            (gnd @: ir.:[9, 8])
            (mux2 is_mov ir.:[9, 7] (mux2 is_pull ir.:[6, 4] ir.:[2, 0]))))
  in
  let wr_fire =
    mux2
      is_alu
      ((op <>: alu_cmp) &: (op <>: alu_tst))
      (mux2
         is_im
         (iop <>: imm_cmp)
         (mux2 is_mov vdd (mux2 is_pull ~:(i.rx_empty) is_rcfg)))
    -- "wr_fire"
  in
  let wr_en = i.ld_done |: (i.fire &: wr_fire) in
  let wb_en = (i.ld_done |: i.st_done) &: ir.:(1) in
  let wb_reg = ir.:[4, 3] in
  let wb_data = sum in
  (* write-back first, so the loaded value wins when rd == rb *)
  Always.(
    compile
      [ when_ (wb_en &: (wb_reg ==: reg2_r0)) [ r0 <-- wb_data ]
      ; when_ (wr_en &: (wr_reg ==: reg_r0)) [ r0 <-- wr_data ]
      ; when_ (wb_en &: (wb_reg ==: reg2_r1)) [ r1 <-- wb_data ]
      ; when_ (wr_en &: (wr_reg ==: reg_r1)) [ r1 <-- wr_data ]
      ; when_ (wb_en &: (wb_reg ==: reg2_r2)) [ r2 <-- wb_data ]
      ; when_ (wr_en &: (wr_reg ==: reg_r2)) [ r2 <-- wr_data ]
      ]);
  { opb
  ; wr_en
  ; wr_reg
  ; wr_data
  ; wb_en
  ; wb_reg
  ; wb_data
  ; maddr = sum.:[8, 0]
  ; z_n
  ; cy_n
  ; flag_we
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_alu" create
;;
