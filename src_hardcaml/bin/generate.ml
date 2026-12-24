(* Prints the Verilog of the Hardcaml translation:
     generate.exe [--mem sram|flop] [-o DIR] [--list] [MODULE ... | all]
   MODULE defaults to the top. Printed are the modules named and everything below them, each once; the SRAM macro is a
   black box and is only instantiated. With -o, one file DIR/MODULE.v per module, else everything goes to stdout. *)
open Hardcaml
open Jspe_hardcaml

module type Design = sig
  module I : Interface.S
  module O : Interface.S

  val create : Scope.t -> Signal.t I.t -> Signal.t O.t
end

let circuit (module D : Design) name scope =
  let module C = Circuit.With_interface (D.I) (D.O) in
  C.create_exn ~name (D.create scope)
;;

(* the two designs with a memory argument *)
let top mem : (module Design) =
  (module struct
    include Tt_um_notcleo_jspe

    let create scope i = create ~mem scope i
  end)
;;

let memory mem : (module Design) =
  (module struct
    include Jspe_mem

    let create scope i = create ~mem scope i
  end)
;;

let blocks : (string * (Jspe_mem.variant -> (module Design))) list =
  [ Tt_um_notcleo_jspe.name, top
  ; "jspe_alu", (fun _ -> (module Jspe_alu))
  ; "jspe_arb", (fun _ -> (module Jspe_arb))
  ; "jspe_engine", (fun _ -> (module Jspe_engine))
  ; "jspe_epins", (fun _ -> (module Jspe_epins))
  ; "jspe_eth_crc", (fun _ -> (module Jspe_eth_crc))
  ; "jspe_eth_dpll", (fun _ -> (module Jspe_eth_dpll))
  ; "jspe_eth_rx", (fun _ -> (module Jspe_eth_rx))
  ; "jspe_eth_smp", (fun _ -> (module Jspe_eth_smp))
  ; "jspe_feed", (fun _ -> (module Jspe_feed))
  ; Jspe_fifo.W8.name, (fun _ -> (module Jspe_fifo.W8))
  ; Jspe_fifo.W9.name, (fun _ -> (module Jspe_fifo.W9))
  ; "jspe_lfsr", (fun _ -> (module Jspe_lfsr))
  ; "jspe_link", (fun _ -> (module Jspe_link))
  ; "jspe_mem", memory
  ; "jspe_pins", (fun _ -> (module Jspe_pins))
  ; "jspe_seq", (fun _ -> (module Jspe_seq))
  ; "jspe_shift", (fun _ -> (module Jspe_shift))
  ; "jspe_sig", (fun _ -> (module Jspe_sig))
  ; "jspe_timer", (fun _ -> (module Jspe_timer))
  ]
;;

(* [written] holds the modules already printed: all = the top and its children, so nothing comes twice *)
let generate ~mem ~dir ~written name =
  let design =
    match List.assoc_opt name blocks with
    | Some design -> design mem
    | None -> raise (Arg.Bad (Printf.sprintf "unknown module %s (see --list)" name))
  in
  let scope = Scope.create ~flatten_design:false () in
  let circuit = circuit design name scope in
  let output_mode =
    match dir with
    | None -> Rtl.Output_mode.To_channel stdout
    | Some dir -> In_directory dir
  in
  let database = Scope.circuit_database scope in
  if not (Hashtbl.mem written name)
  then (
    Rtl.output ~output_mode ~database Verilog circuit;
    List.iter
      (fun c -> Hashtbl.replace written (Circuit.name c) ())
      (circuit :: Circuit_database.get_circuits database))
;;

let rec mkdir_p dir =
  if not (Sys.file_exists dir)
  then (
    mkdir_p (Filename.dirname dir);
    Sys.mkdir dir 0o755)
;;

let () =
  let mem = ref Jspe_mem.Sram in
  let dir = ref None in
  let names = ref [] in
  let set_mem = function
    | "flop" -> mem := Jspe_mem.Flop
    | _ -> mem := Jspe_mem.Sram
  in
  let list () =
    List.iter (fun (name, _) -> print_endline name) blocks;
    exit 0
  in
  let usage = "generate.exe [--mem sram|flop] [-o DIR] [--list] [MODULE ... | all]" in
  Arg.parse
    [ "--mem", Arg.Symbol ([ "sram"; "flop" ], set_mem), " memory of jspe_mem (default sram)"
    ; "-o", Arg.String (fun d -> dir := Some d), "DIR write one file DIR/MODULE.v per module instead of stdout"
    ; "--list", Arg.Unit list, " print the module names"
    ]
    (fun name -> names := name :: !names)
    usage;
  let names =
    match List.rev !names with
    | [] -> [ Tt_um_notcleo_jspe.name ]
    | [ "all" ] -> List.map fst blocks
    | names -> names
  in
  Option.iter mkdir_p !dir;
  try List.iter (generate ~mem:!mem ~dir:!dir ~written:(Hashtbl.create 32)) names with
  | Arg.Bad message ->
    prerr_endline message;
    exit 2
;;
