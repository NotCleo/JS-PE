(* Translation of src/jspe_shift.v: S, bit counter N, taps B / PAR / RUN / LV / LD, auto-transfer at the word end.
   s is not reset but holds while rst = 1 (it sits in the else branch of the source), hence the when_ (~:rst).
   The shifts by the signal wl (mask, fbit << wl) are muxes over the 16 constant shifts. *)
open Base
open Hardcaml
open Signal
open Jspe_isa
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst : 'a
    ; ir : 'a [@bits 16]
    ; fire : 'a
    ; opb : 'a [@bits 16]
    ; wr_en : 'a
    ; wr_reg : 'a [@bits 3]
    ; wr_data : 'a [@bits 16]
    ; wb_en : 'a
    ; wb_reg : 'a [@bits 2]
    ; wb_data : 'a [@bits 16]
    ; lv : 'a [@bits 4]
    ; hrx : 'a
    ; htx : 'a
    ; rx_rdata : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { s : 'a [@bits 16]
    ; dcur : 'a
    ; dact : 'a
    ; q : 'a
    ; diff : 'a
    ; mis : 'a
    ; b : 'a
    ; par : 'a
    ; runc : 'a
    ; wnz : 'a
    ; loop_end : 'a
    ; apush_stb : 'a
    ; apush_data : 'a [@bits 8]
    ; apull_stb : 'a
    ; lf_step : 'a
    ; lf_bit : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

(* function inc7: + 1, saturating at 7 *)
let inc7 v = mux2 (v ==:. 7) (of_int ~width:3 7) (v +:. 1)

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let ir = i.ir in
  let spec = clear_high ~clk:i.clk i.rst in
  let s = reg_var scope (no_reset i.clk) ~width:16 "s" in
  let shcfg =
    let spec = Reg_spec.override spec ~clear_to:creg_shcfg_reset.:[10, 0] in
    reg_var scope spec ~width:11 "shcfg"
  in
  let tapcfg = reg_var scope spec ~width:8 "tapcfg" in
  let n = reg_var scope spec ~width:4 "n" in
  let b = reg_var scope spec ~width:1 "b" in
  let par = reg_var scope spec ~width:1 "par" in
  let runl = reg_var scope spec ~width:3 "runl" in
  let lvq = reg_var scope spec ~width:1 "lvq" in
  let ldq = reg_var scope spec ~width:1 "ldq" in
  let wl = shcfg.value.:[3, 0] -- "wl" in
  let lsb_first = shcfg.value.:(4) -- "lsb" in
  let inpin = shcfg.value.:[6, 5] -- "inpin" in
  let inv = shcfg.value.:(7) -- "inv" in
  let diff = shcfg.value.:(8) in
  let apush = shcfg.value.:(9) -- "apush" in
  let apull = shcfg.value.:(10) -- "apull" in
  let alt = tapcfg.value.:[1, 0] -- "alt" in
  let podd = tapcfg.value.:(2) -- "podd" in
  let lfen = tapcfg.value.:(3) -- "lfen" in
  let rl = tapcfg.value.:[6, 4] -- "rl" in
  let r1 = tapcfg.value.:(7) -- "r1" in
  let is_e = ~:(ir.:(15)) -- "is_e" in
  let aa = ir.:[12, 10] -- "aa" in
  let x_e = (i.fire &: is_e) -- "x_e" in
  let x_instr mask value = i.fire &: matches ir ~mask ~value in
  let x_smp = x_instr i_smp_mask i_smp_val -- "x_smp" in
  let x_wrst = x_instr i_wrst_mask i_wrst_val -- "x_wrst" in
  let x_wcfg = x_instr i_wcfg_mask i_wcfg_val -- "x_wcfg" in
  let x_wsh = (x_wcfg &: (ir.:[7, 3] ==: creg_shcfg)) -- "x_wsh" in
  let x_wtap = (x_wcfg &: (ir.:[7, 3] ==: creg_tapcfg)) -- "x_wtap" in
  (* sample and shift (unqualified: valid in the clock an E instruction fires) *)
  let sv = s.value in
  let lin = bit_at i.lv inpin -- "lin" in
  let bin = (lin ^: (diff &: lvq.value) ^: inv) -- "bin" in
  let do_in = (is_e &: ir.:(6)) -- "do_in" in
  let do_out = (is_e &: ~:(ir.:(6)) &: (aa ==: acta_out)) -- "do_out" in
  let shf = (do_in |: do_out) -- "shf" in
  let dcur = mux2 lsb_first sv.:(0) (bit_at sv wl) ^: inv in
  let fbit = mux2 do_in bin vdd -- "fbit" in
  (* tapped bit of a shift or of smp *)
  let tbit = mux2 do_out dcur bin -- "tbit" in
  (* ~(16'hFFFE << wl): bits wl .. 0 *)
  let mask =
    mux_init wl 16 ~f:(fun k -> of_int ~width:16 ((1 lsl (k + 1)) - 1)) -- "mask"
  in
  let smh = (sv.:[15, 1] &: mask.:[15, 1]) -- "smh" in
  let fbit_wl = mux_init wl 16 ~f:(fun k -> sll (uresize fbit 16) k) in
  let s_sh =
    mux2 lsb_first (gnd @: smh |: fbit_wl) (sv.:[14, 0] @: fbit &: mask) -- "s_sh"
  in
  let n0 = (n.value ==:. 0) -- "n0" in
  let wend = ((n.value ==:. 1) |: (n0 &: (wl ==:. 0))) -- "wend" in
  let xf =
    ((apush |: apull) &: (~:apush |: i.htx) &: (~:apull |: i.hrx)) -- "xf"
  in
  let sx = mux2 (wend &: xf &: apull) (zero 8 @: i.rx_rdata) s_sh -- "sx" in
  let dact = mux2 do_in (mux2 lsb_first sx.:(0) (bit_at sx wl) ^: inv) dcur in
  (* taps: stage 1 for the shifted or sampled bit, stage 2 for the stuff bit of q *)
  let run1 =
    mux2
      r1
      (mux2 tbit (inc7 runl.value) (zero 3))
      (mux2 (tbit ==: b.value) (inc7 runl.value) (one 3))
    -- "run1"
  in
  let par1 = (mux2 n0 podd par.value ^: tbit) -- "par1" in
  let b_s = mux2 shf tbit b.value -- "b_s" in
  let run_s = mux2 shf run1 runl.value -- "run_s" in
  let par_s = mux2 shf par1 par.value -- "par_s" in
  let q =
    mux2
      (alt ==: alt_par)
      par_s
      (mux2 (alt ==: alt_ndata) ~:dact (mux2 (alt ==: alt_stuff) ~:b_s b_s))
  in
  let stuff = ((aa ==: acta_q) &: (alt ==: alt_stuff)) -- "stuff" in
  let run2 = mux2 r1 (mux2 b_s (zero 3) (inc7 run_s)) (one 3) -- "run2" in
  Always.(
    compile
      [ when_
          ~:(i.rst)
          [ when_
              x_e
              [ when_
                  shf
                  [ s <-- sx; n <-- mux2 n0 wl (n.value -:. 1); par <-- par1 ]
              ; b <-- mux2 stuff ~:b_s b_s
              ; runl <-- mux2 stuff run2 run_s
              ; when_ ir.:(6) [ lvq <-- lin ]
              ; when_ aa.:(2) [ ldq <-- mux2 (aa ==: acta_q) q dact ]
              ]
          ; when_
              x_smp
              [ lvq <-- lin; b <-- bin; runl <-- run1; par <-- (par.value ^: bin) ]
          ; when_ (x_wrst |: x_wsh) [ n <-- zero 4; par <-- podd; runl <-- zero 3 ]
          ; when_ x_wsh [ shcfg <-- i.opb.:[10, 0] ]
          ; when_ x_wtap [ tapcfg <-- i.opb.:[7, 0] ]
          ; when_ (i.wb_en &: (i.wb_reg ==: reg2_s)) [ s <-- i.wb_data ]
          ; when_ (i.wr_en &: (i.wr_reg ==: reg_s)) [ s <-- i.wr_data ]
          ]
      ]);
  let word_end = x_e &: shf &: wend &: xf in
  { s = sv
  ; dcur
  ; dact
  ; q
  ; diff
  ; mis = lin ^: ldq.value
  ; b = b.value
  ; par = par.value
  ; runc = (rl <>:. 0) &: (runl.value ==: rl)
  ; wnz = ~:n0
  ; loop_end = shf &: wend &: ~:xf
  ; apush_stb = word_end &: apush
  ; apush_data = s_sh.:[7, 0]
  ; apull_stb = word_end &: apull
  ; lf_step = x_e &: shf &: lfen
  ; lf_bit = tbit
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_shift" create
;;
