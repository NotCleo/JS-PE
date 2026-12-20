(* Translation of src/jspe_timer.v: T, P, C, fraction accumulator, prescaler, instruction and edge starts.
   t, p, c are not reset but hold while rst = 1 (they sit in the else branch of the source), hence the
   when_ (~:rst) around the block; the other flops use the synchronous clear. *)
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
    ; rise : 'a [@bits 4]
    ; fall : 'a [@bits 4]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { t : 'a [@bits 16]
    ; p : 'a [@bits 16]
    ; c : 'a [@bits 16]
    ; tick : 'a
    ; tock : 'a
    ; t_start : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let ir = i.ir in
  let spec = clear_high ~clk:i.clk i.rst in
  let spec_nr = no_reset i.clk in
  let t = reg_var scope spec_nr ~width:16 "t" in
  let p = reg_var scope spec_nr ~width:16 "p" in
  let c = reg_var scope spec_nr ~width:16 "c" in
  let tcfg = reg_var scope spec ~width:15 "tcfg" in
  let fa = reg_var scope spec ~width:8 "fa" in
  let psc = reg_var scope spec ~width:8 "psc" in
  let trun = reg_var scope spec ~width:1 "trun" in
  let tone = reg_var scope spec ~width:1 "tone" in
  let skip = reg_var scope spec ~width:1 "skip" in
  let frac = tcfg.value.:[7, 0] -- "frac" in
  let pre = tcfg.value.:[9, 8] -- "pre" in
  let sedge = tcfg.value.:[11, 10] -- "sedge" in
  let spin = tcfg.value.:[13, 12] -- "spin" in
  let swin = tcfg.value.:(14) -- "swin" in
  let x_instr mask value = i.fire &: matches ir ~mask ~value in
  let x_tsync = x_instr i_tsync_mask i_tsync_val -- "x_tsync" in
  let x_tstop = x_instr i_tstop_mask i_tstop_val -- "x_tstop" in
  let x_tset = x_instr i_tset_mask i_tset_val -- "x_tset" in
  let x_wcfg =
    (x_instr i_wcfg_mask i_wcfg_val &: (ir.:[7, 3] ==: creg_tcfg)) -- "x_wcfg"
  in
  let stp =
    mux2
      (pre ==: tpre_div16)
      (psc.value.:[3, 0] ==:. 0xF)
      (mux2 (pre ==: tpre_div256) (psc.value ==:. 0xFF) vdd)
    -- "stp"
  in
  let tz = (t.value ==:. 0) -- "tz" in
  let cnt = (trun.value &: stp &: ~:(skip.value)) -- "cnt" in
  (* automatic sync on the selected edge of logical pin spin; an instruction start wins *)
  let edge_s =
    (sedge.:(0) &: bit_at i.rise spin |: (sedge.:(1) &: bit_at i.fall spin)) -- "edge_s"
  in
  let auto = (edge_s &: (~:swin |: ~:(trun.value) |: (t.value <: c.value))) -- "auto" in
  let start = (x_tsync |: x_tset |: auto) -- "start" in
  let fsum = (ue fa.value +: ue frac) -- "fsum" in
  Always.(
    compile
      [ when_
          ~:(i.rst)
          [ when_ x_wcfg [ tcfg <-- i.opb.:[14, 0] ]
          ; if_
              start
              [ t <-- mux2 x_tset i.opb p.value
              ; tone <-- (x_tset |: (~:x_tsync &: swin))
              ; trun <-- vdd
              ; fa <-- zero 8
              ; psc <-- zero 8
              ; skip <-- gnd
              ]
            @@ elif
                 x_tstop
                 [ trun <-- gnd ]
                 [ when_
                     trun.value
                     [ psc <-- psc.value +:. 1
                     ; when_
                         stp
                         [ if_ skip.value [ skip <-- gnd ]
                           @@ elif ~:tz [ t <-- t.value -:. 1 ]
                           @@ elif
                                tone.value
                                [ trun <-- gnd ]
                                [ t <-- p.value; skip <-- fsum.:(8); fa <-- fsum.:[7, 0] ]
                         ]
                     ]
                 ]
          ; when_ (i.wr_en &: (i.wr_reg ==: reg_p)) [ p <-- i.wr_data ]
          ; when_ (i.wr_en &: (i.wr_reg ==: reg_c)) [ c <-- i.wr_data ]
          ]
      ]);
  { t = t.value
  ; p = p.value
  ; c = c.value
  ; tick = cnt &: tz
  ; tock = cnt &: (t.value ==: c.value)
  ; t_start = start
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_timer" create
;;
