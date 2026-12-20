(* Translation of src/jspe_eth_crc.v: reflected CRC-32, one bit per step.
   Nothing expressed differently; [init] loads all ones and there is no reset. *)
open Hardcaml
open Signal
open Jspe_util

module I = struct
  type 'a t =
    { clk : 'a
    ; init : 'a
    ; step : 'a
    ; bit_i : 'a
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t =
    { crc : 'a [@bits 32]
    ; crc_n : 'a [@bits 32]
    }
  [@@deriving sexp_of, hardcaml]
end

let poly = of_int ~width:32 0xEDB88320

let create scope (i : _ I.t) : _ O.t =
  let crc = reg_var scope (no_reset i.clk) ~width:32 "crc" in
  let crc_n =
    (gnd @: crc.value.:[31, 1]) ^: (fill (crc.value.:(0) ^: i.bit_i) 32 &: poly)
  in
  Always.(compile [ if_ i.init [ crc <-- ones 32 ] [ when_ i.step [ crc <-- crc_n ] ] ]);
  { crc = crc.value; crc_n }
;;

let hierarchical ?instance scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_eth_crc" create
;;
