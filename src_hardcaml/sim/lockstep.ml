(* Runs the port in Cyclesim on recorded stimulus and compares the 24 output pad bits with the ISS in every clock:
     lockstep.exe [--plant ram|pad] RECORDING ...
   A recording (test/cyclesim_rec.py) is 8 bytes "CLEOREC1", then 6 bytes per clock: flags (bit 0 rst_n, bit 1 ena, bit 2
   compare this clock), ui_in and uio_in before the clock edge, uo_out, uio_out and uio_oe of the ISS after it.
   --plant puts an error in, which must be found: ram = bit 0 of every memory word reads 0, pad = one bit of the recording.
   Exit code: 0 no mismatch, 1 mismatch, 2 not a recording. *)
open Hardcaml
module Top = Tt_um_notcleo_jspe
module Sim = Cyclesim.With_interface (Top.I) (Top.O)

let magic = "CLEOREC1"
let record = 6

let pad k = Printf.sprintf "%s[%d]" [| "uo_out"; "uio_out"; "uio_oe" |].(k / 8) (k mod 8)

let popcount v =
  let rec go n v = if v = 0 then n else go (n + (v land 1)) (v lsr 1) in
  go 0 v
;;

(* the length is checked too: a cut recording must not pass as a short one *)
let read file =
  let s = In_channel.with_open_bin file In_channel.input_all in
  let m = String.length magic in
  let body = String.length s - m in
  if body <= 0 || body mod record <> 0 || String.sub s 0 m <> magic
  then (
    Printf.eprintf "%s: not a recording\n" file;
    exit 2);
  body / record, fun clk k -> Char.code s.[m + (clk * record) + k]
;;

let run ~plant file =
  let clocks, byte = read file in
  let expected clk = byte clk 3 lor (byte clk 4 lsl 8) lor (byte clk 5 lsl 16) in
  let compared clk = byte clk 0 land 4 <> 0 in
  let flipped = if plant = Some "pad" then clocks - 1 else -1 in
  RM_IHPSG13_1P_512x16_c2_bm_bist_bb.planted := plant = Some "ram";
  (* flat: Cyclesim takes no instances *)
  let sim = Sim.create (Top.create ~mem:Jspe_mem.Sram (Scope.create ~flatten_design:true ())) in
  let i = Cyclesim.inputs sim in
  let o = Cyclesim.outputs ~clock_edge:Side.After sim in
  let n = ref 0 and bad = ref 0 and changes = ref 0 and last = ref (-1) and first = ref None in
  let start = Unix.gettimeofday () in
  for clk = 0 to clocks - 1 do
    let flags = byte clk 0 in
    i.rst_n := Bits.of_int ~width:1 (flags land 1);
    i.ena := Bits.of_int ~width:1 ((flags lsr 1) land 1);
    i.ui_in := Bits.of_int ~width:8 (byte clk 1);
    i.uio_in := Bits.of_int ~width:8 (byte clk 2);
    Cyclesim.cycle sim;
    if compared clk
    then (
      let got =
        Bits.to_int !(o.uo_out) lor (Bits.to_int !(o.uio_out) lsl 8) lor (Bits.to_int !(o.uio_oe) lsl 16)
      in
      let want = expected clk lxor if clk = flipped then 1 else 0 in
      incr n;
      if want <> !last then incr changes;
      last := want;
      let diff = got lxor want in
      if diff <> 0
      then (
        bad := !bad + popcount diff;
        if !first = None then first := Some (clk, diff, got)))
  done;
  Printf.printf
    "%-28s %8d clocks, %8d compared, %7d pad changes, %d mismatches, %.1f s\n"
    Filename.(remove_extension (basename file))
    clocks
    !n
    !changes
    !bad
    (Unix.gettimeofday () -. start);
  Option.iter
    (fun (clk, diff, got) ->
       for k = 0 to 23 do
         if (diff lsr k) land 1 = 1
         then Printf.printf "  first at clock %d: %s is %d, the ISS says %d\n" clk (pad k) ((got lsr k) land 1) (1 - ((got lsr k) land 1))
       done)
    !first;
  if !n = 0
  then (
    Printf.eprintf "%s: nothing to compare\n" file;
    exit 2);
  !bad
;;

let () =
  let plant = ref None and files = ref [] in
  Arg.parse
    [ "--plant", Arg.Symbol ([ "ram"; "pad" ], fun p -> plant := Some p), " put an error in, which must be found" ]
    (fun f -> files := f :: !files)
    "lockstep.exe [--plant ram|pad] RECORDING ...";
  if !files = []
  then (
    prerr_endline "no recording given";
    exit 2);
  let bad = List.map (run ~plant:!plant) (List.rev !files) in
  exit (if List.exists (fun n -> n > 0) bad then 1 else 0)
;;
