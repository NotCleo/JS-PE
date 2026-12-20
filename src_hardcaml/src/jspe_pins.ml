(* Translation of src/jspe_pins.v: 2-FF sync, optional 3-sample filter, host pad configuration, registered pads.
   The generate loops are List.init; the registers of block g_uo[j].g_pad are named g_uo_<j>_c / _en and those of
   g_uio[j] g_uio_<j>_c. *)
open Base
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; ui_in : 'a [@bits 8]
    ; uio_in : 'a [@bits 8]
    ; filt : 'a [@bits 16]
    ; e_val : 'a [@bits 16]
    ; e_oe : 'a [@bits 16]
    ; pad_we : 'a
    ; pad_idx : 'a [@bits 4]
    ; pad_wdata : 'a [@bits 7]
    ; h_tx : 'a
    ; h_rdy : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { lvl : 'a [@bits 16]
    ; lvl_raw : 'a [@bits 16]
    ; uo_out : 'a [@bits 8]
    ; uio_out : 'a [@bits 8]
    ; uio_oe : 'a [@bits 8]
    }
  [@@deriving sexp_of, hardcaml]
end

(* PAD bit positions (HOSTIF 5) *)
let p_inv = 4
let p_od = 5
let p_en = 6

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let spec = no_reset i.clk in
  let spec_rst = clear_low ~clk:i.clk i.rst_n in
  let s1 = reg spec (i.uio_in @: i.ui_in) -- "s1" in
  let s2 = reg spec s1 -- "s2" in
  let h1 = reg spec s2 -- "h1" in
  let h2 = reg spec h1 -- "h2" in
  let eq = (~:(s2 ^: h1) &: ~:(s2 ^: h2)) -- "eq" in
  let held = wire 16 in
  let fout = (s2 &: eq |: (held &: ~:eq)) -- "fout" in
  held <== reg spec_rst fout -- "held";
  let lvl = s2 &: ~:(i.filt) |: (fout &: i.filt) in
  let pad_hit j = i.pad_we &: (i.pad_idx ==:. j) in
  let uo_d =
    concat_lsb
      (List.init 8 ~f:(fun j ->
         if j = 4
         then i.h_tx
         else if j = 5
         then i.h_rdy
         else (
           let enable = pad_hit j in
           let c = reg spec_rst ~enable i.pad_wdata.:[4, 0] -- Printf.sprintf "g_uo_%d_c" j in
           let en = reg spec_rst ~enable i.pad_wdata.:(p_en) -- Printf.sprintf "g_uo_%d_en" j in
           en &: (bit_at i.e_val c.:[3, 0] ^: c.:(p_inv)))))
    -- "uo_d"
  in
  let uio =
    List.init 8 ~f:(fun j ->
      let enable = pad_hit (j + 8) in
      let c = reg spec_rst ~enable i.pad_wdata -- Printf.sprintf "g_uio_%d_c" j in
      let v = bit_at i.e_val c.:[3, 0] ^: c.:(p_inv) in
      let o = bit_at i.e_oe c.:[3, 0] in
      c.:(p_en) &: ~:(c.:(p_od)) &: v, c.:(p_en) &: o &: ~:(c.:(p_od) &: v))
  in
  let uio_d = concat_lsb (List.map uio ~f:fst) -- "uio_d" in
  let oe_d = concat_lsb (List.map uio ~f:snd) -- "oe_d" in
  { lvl
  ; lvl_raw = s2
  ; uo_out = reg (clear_to spec_rst ~width:8 0x10) uo_d
  ; uio_out = reg spec_rst uio_d
  ; uio_oe = reg spec_rst oe_d
  }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_pins" create
;;
