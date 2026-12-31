(* Simulation body for the SRAM macro, same interface as src/RM_IHPSG13_1P_512x16_c2_bm_bist_bb.ml. Cyclesim refuses a
   black box. 512 x 16, one port: a read (MEN, REN) loads the output register at the clock edge, a write (MEN, WEN) stores
   the word; without a read the output keeps its value. The BIST port and the bit mask, tied off in jspe_mem, are left out. *)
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

(* a planted fault for the self-test of lockstep.ml: bit 0 of every word reads 0 *)
let planted = ref false

let instantiate ~instance:_ (i : Signal.t I.t) : Signal.t O.t =
  let open Signal in
  let read =
    multiport_memory
      512
      ~write_ports:
        [| { Write_port.write_clock = i.a_clk
           ; write_address = i.a_addr
           ; write_enable = i.a_men &: i.a_wen
           ; write_data = i.a_din
           }
        |]
      ~read_addresses:[| i.a_addr |]
  in
  let word = if !planted then read.(0) &: ~:(one 16) else read.(0) in
  { a_dout = reg (Reg_spec.create ~clock:i.a_clk ()) ~enable:(i.a_men &: i.a_ren) word }
;;
