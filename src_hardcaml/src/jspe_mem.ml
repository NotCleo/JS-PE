(* Translation of src/jspe_mem.v: program/table memory.
   `ifdef JSPE_MEM_FLOP is the [mem] argument: Sram = the 512x16 macro (default, as in the layout),
   Flop = the 128x16 fallback, a Hardcaml memory with a registered read address. *)
open Base
open Hardcaml
open Signal
open Jspe_util

type variant =
  | Sram
  | Flop

module I = struct
  type 'a t =
    { clk : 'a
    ; en : 'a
    ; we : 'a
    ; addr : 'a [@bits 9]
    ; wdata : 'a [@bits 16]
    }
  [@@deriving sexp_of, hardcaml]
end

module O = struct
  type 'a t = { rdata : 'a [@bits 16] } [@@deriving sexp_of, hardcaml]
end

let create_flop scope (i : _ I.t) : _ O.t =
  let ( -- ) = Scope.naming scope in
  let raddr =
    reg (no_reset i.clk) ~enable:(i.en &: ~:(i.we)) i.addr.:[6, 0] -- "raddr"
  in
  let rdata =
    multiport_memory
      128
      ~name:"mem"
      ~write_ports:
        [| { Write_port.write_clock = i.clk
           ; write_address = i.addr.:[6, 0]
           ; write_enable = i.en &: i.we
           ; write_data = i.wdata
           }
        |]
      ~read_addresses:[| raddr |]
  in
  { rdata = rdata.(0) }
;;

let create_sram _scope (i : _ I.t) : _ O.t =
  let sram =
    RM_IHPSG13_1P_512x16_c2_bm_bist_bb.instantiate
      ~instance:"u_sram"
      { a_clk = i.clk
      ; a_men = i.en
      ; a_wen = i.we
      ; a_ren = ~:(i.we)
      ; a_addr = i.addr
      ; a_din = i.wdata
      ; a_dly = vdd
      ; a_bm = ones 16
      ; a_bist_clk = gnd
      ; a_bist_en = gnd
      ; a_bist_men = gnd
      ; a_bist_wen = gnd
      ; a_bist_ren = gnd
      ; a_bist_addr = zero 9
      ; a_bist_din = zero 16
      ; a_bist_bm = zero 16
      }
  in
  { rdata = sram.a_dout }
;;

let create ?(mem = Sram) scope i =
  match mem with
  | Sram -> create_sram scope i
  | Flop -> create_flop scope i
;;

let hierarchical ?instance ?mem scope =
  let module H = Hierarchy.In_scope (I) (O) in
  H.hierarchical ?instance ~scope ~name:"jspe_mem" (create ?mem)
;;
