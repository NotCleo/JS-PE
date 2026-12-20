(* Translation of src/jspe_epins.v: engine logical pins, bind mux, edges, output state val / oe / fol.
   [bnd] is two 12-bit registers (bnd01, bnd23) because each half has its own write enable; the per-pin for loop is
   Array.init over four 1-bit variables. The input port [sig] is the record field [sig_]. *)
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
    ; lvl : 'a [@bits 16]
    ; sig_ : 'a [@bits 8] [@rtlname "sig"]
    ; dcur : 'a
    ; dact : 'a
    ; q : 'a
    ; diff : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { lv : 'a [@bits 4]
    ; rise : 'a [@bits 4]
    ; fall : 'a [@bits 4]
    ; val_q : 'a [@bits 4]
    ; oe_q : 'a [@bits 4]
    }
  [@@deriving sexp_of, hardcaml]
end

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let ir = i.ir in
  let spec = clear_high ~clk:i.clk i.rst in
  (* pin k: [6k+4:6k] source, [6k+5] invert *)
  let bnd01 = reg_var scope spec ~width:12 "bnd01" in
  let bnd23 = reg_var scope spec ~width:12 "bnd23" in
  let bnd = bnd23.value @: bnd01.value in
  let prev = reg_var scope spec ~width:4 "prev" in
  let oe = reg_var scope spec ~width:4 "oe" in
  let val_ = reg_var scope spec ~width:4 "val" in
  let fol = reg_var scope spec ~width:4 "fol" in
  (* no edge in the clock after a BIND write *)
  let bsup = reg_var scope spec ~width:2 "bsup" in
  let x_wcfg =
    (i.fire &: matches ir ~mask:i_wcfg_mask ~value:i_wcfg_val) -- "x_wcfg"
  in
  let x_b01 = (x_wcfg &: (ir.:[7, 3] ==: creg_bind01)) -- "x_b01" in
  let x_b23 = (x_wcfg &: (ir.:[7, 3] ==: creg_bind23)) -- "x_b23" in
  let x_e = (i.fire &: ~:(ir.:(15))) -- "x_e" in
  let pa = ir.:[14, 13] -- "pa" in
  let aa = ir.:[12, 10] -- "aa" in
  let pb = ir.:(9) -- "pb" in
  let ab = ir.:[8, 7] -- "ab" in
  let src = concat_msb [ zero 6; vdd; gnd; i.sig_; i.lvl ] -- "src" in
  let per_pin f = concat_lsb (List.init 4 ~f) in
  let lv =
    per_pin (fun k -> bit_at src bnd.:[(6 * k) + 4, 6 * k] ^: bnd.:((6 * k) + 5))
  in
  let rise =
    per_pin (fun k ->
      lv.:(k) &: ~:(prev.value.:(k)) &: ~:(bsup.value.:(k / 2)))
  in
  let fall =
    per_pin (fun k ->
      ~:(lv.:(k)) &: prev.value.:(k) &: ~:(bsup.value.:(k / 2)))
  in
  (* next pin state: follow, then action A, then action B (B wins on the same pin) *)
  let next =
    List.init 4 ~f:(fun k ->
      let val_k = val_.value.:(k) in
      let oe_k = oe.value.:(k) in
      let fol_k = fol.value.:(k) in
      let var name default = wire_var scope ~default (Printf.sprintf "%s_%d" name k) in
      let val_c = var "val_c" (mux2 fol_k i.dcur val_k) in
      let oe_c = var "oe_c" oe_k in
      let fol_n = var "fol_n" fol_k in
      let drive_d = mux2 i.diff (val_k ^: i.dact) i.dact in
      Always.(
        compile
          ([ when_
               (x_e &: (aa <>: acta_none) &: (pa ==:. k))
               [ oe_c <-- (aa <>: acta_z)
               ; fol_n <-- (aa ==: acta_f)
               ; val_c <-- i.dact (* default of the case *)
               ; switch
                   aa
                   [ acta_drive0, [ val_c <-- gnd ]
                   ; acta_drive1, [ val_c <-- vdd ]
                   ; acta_z, [ val_c <-- val_k ]
                   ; acta_d, [ val_c <-- drive_d ]
                   ; acta_out, [ val_c <-- drive_d ]
                   ; acta_q, [ val_c <-- i.q ]
                   ]
               ]
           ]
           @
           (* action B reaches pins 0 and 1 only *)
           if k < 2
           then
             [ when_
                 (x_e &: (ab <>: actb_none) &: (pb ==:. k))
                 [ oe_c <-- vdd
                 ; fol_n <-- gnd
                 ; val_c <-- mux2 (ab ==: actb_t) ~:val_k ab.:(1)
                 ]
             ]
           else []));
      val_c.value, oe_c.value, fol_n.value)
  in
  let collect f = concat_lsb (List.map next ~f) in
  Always.(
    compile
      [ when_ x_b01 [ bnd01 <-- i.opb.:[13, 8] @: i.opb.:[5, 0] ]
      ; when_ x_b23 [ bnd23 <-- i.opb.:[13, 8] @: i.opb.:[5, 0] ]
      ; bsup <-- x_b23 @: x_b01
      ; prev <-- lv
      ; oe <-- collect (fun (_, o, _) -> o)
      ; val_ <-- collect (fun (v, _, _) -> v)
      ; fol <-- collect (fun (_, _, f) -> f)
      ]);
  (* registered pin state to the pad owner mux: the pad register adds one clock (D081) *)
  { lv; rise; fall; val_q = val_.value; oe_q = oe.value }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_epins" create
;;
