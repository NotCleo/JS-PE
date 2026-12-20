(* Translation of src/jspe_lfsr.v: shared 32-bit LFSR with programmable polynomial, left or right form.
   [poly] is two 16-bit registers (poly_lo, poly_hi) because each half has its own write enable. *)
open Base
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; rst_n : 'a
    ; e_step : 'a [@bits 4]
    ; e_bit : 'a [@bits 4]
    ; e_we : 'a [@bits 4]
    ; e_idx : 'a [@bits 12]
    ; e_wdata : 'a [@bits 64]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t = { lfsr : 'a [@bits 32] } [@@deriving sexp_of, hardcaml]
end

let iw = 3
let dw = 16

let create scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let spec = no_reset i.clk in
  let lfsr = reg_var scope spec ~width:32 "lfsr" in
  let poly_lo = reg_var scope spec ~width:16 "poly_lo" in
  let poly_hi = reg_var scope spec ~width:16 "poly_hi" in
  let right = reg_var scope (clear_low ~clk:i.clk i.rst_n) ~width:1 "right" in
  (* lowest engine wins, one-hot *)
  let lowest v =
    v &: concat_msb [ ~:(any v.:[2, 0]); ~:(any v.:[1, 0]); ~:(v.:(0)); vdd ]
  in
  let wsel = lowest i.e_we -- "wsel" in
  let ssel = lowest i.e_step -- "ssel" in
  let we = any i.e_we -- "we" in
  let and_or ~w bus =
    reduce ~f:( |: ) (List.init 4 ~f:(fun k -> fill wsel.:(k) w &: slice bus ~w k))
  in
  let idx = and_or ~w:iw i.e_idx -- "idx" in
  let wd = and_or ~w:dw i.e_wdata -- "wd" in
  (* idx is 0 when nobody writes; 0-3 = LFSR_LO, LFSR_HI, POLY_LO, POLY_HI, 4 = LFCFG *)
  let half = idx.:(0) @: ~:(idx.:(0)) in
  let w_l = (fill (we &: ~:(idx.:(2)) &: ~:(idx.:(1))) 2 &: half) -- "w_l" in
  let w_p = (fill (~:(idx.:(2)) &: idx.:(1)) 2 &: half) -- "w_p" in
  let w_c = (idx.:(2) &: ~:(idx.:(1)) &: ~:(idx.:(0))) -- "w_c" in
  (* a write wins over a step *)
  let step = (any i.e_step &: ~:we) -- "step" in
  let sbit = any (ssel &: i.e_bit) -- "sbit" in
  let fb = (step &: (sbit ^: mux2 right.value lfsr.value.:(0) lfsr.value.:(31))) -- "fb" in
  let sl = (step &: ~:(right.value)) -- "sl" in
  let sr = (step &: right.value) -- "sr" in
  let wl32 = (fill w_l.:(1) 16 @: fill w_l.:(0) 16) -- "wl32" in
  let sh =
    reduce
      ~f:( |: )
      [ fill sl 32 &: (lfsr.value.:[30, 0] @: gnd)
      ; fill sr 32 &: (gnd @: lfsr.value.:[31, 1])
      ; ~:(fill step 32) &: ~:wl32 &: lfsr.value
      ; wl32 &: (wd @: wd)
      ]
    -- "sh"
  in
  let nx = (sh ^: (fill fb 32 &: (poly_hi.value @: poly_lo.value))) -- "nx" in
  Always.(
    compile
      [ lfsr <-- nx
      ; when_ w_p.:(0) [ poly_lo <-- wd ]
      ; when_ w_p.:(1) [ poly_hi <-- wd ]
      ; when_ w_c [ right <-- wd.:(0) ]
      ]);
  { lfsr = lfsr.value }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_lfsr" create
;;
