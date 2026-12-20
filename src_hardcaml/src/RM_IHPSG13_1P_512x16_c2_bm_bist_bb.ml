(* Port list of the IHP 512x16 SRAM hard macro, from src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.v.
   A black box: an Instantiation with the same module and port names and no Hardcaml body. *)
open Hardcaml

module I = struct
  type 'a t =
    { a_clk : 'a [@rtlname "A_CLK"]
    ; a_men : 'a [@rtlname "A_MEN"]
    ; a_wen : 'a [@rtlname "A_WEN"]
    ; a_ren : 'a [@rtlname "A_REN"]
    ; a_addr : 'a [@bits 9] [@rtlname "A_ADDR"]
    ; a_din : 'a [@bits 16] [@rtlname "A_DIN"]
    ; a_dly : 'a [@rtlname "A_DLY"]
    ; a_bm : 'a [@bits 16] [@rtlname "A_BM"]
    ; a_bist_clk : 'a [@rtlname "A_BIST_CLK"]
    ; a_bist_en : 'a [@rtlname "A_BIST_EN"]
    ; a_bist_men : 'a [@rtlname "A_BIST_MEN"]
    ; a_bist_wen : 'a [@rtlname "A_BIST_WEN"]
    ; a_bist_ren : 'a [@rtlname "A_BIST_REN"]
    ; a_bist_addr : 'a [@bits 9] [@rtlname "A_BIST_ADDR"]
    ; a_bist_din : 'a [@bits 16] [@rtlname "A_BIST_DIN"]
    ; a_bist_bm : 'a [@bits 16] [@rtlname "A_BIST_BM"]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t = { a_dout : 'a [@bits 16] [@rtlname "A_DOUT"] } [@@deriving sexp_of, hardcaml]
end

let instantiate ~instance (i : Signal.t I.t) : Signal.t O.t =
  let module Inst = Instantiation.With_interface (I) (O) in
  Inst.create ~instance ~name:"RM_IHPSG13_1P_512x16_c2_bm_bist" i
;;
