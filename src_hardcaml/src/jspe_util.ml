(* Small helpers shared by the translated modules; no Verilog counterpart. *)
open Base
open Hardcaml
open Signal

(* v[idx] with a signal index; entry 0 is bit 0 *)
let bit_at v idx = mux idx (bits_lsb v)

(* v[k*w +: w] *)
let slice v ~w k = v.:[(k * w) + w - 1, k * w]

(* {n{b}} *)
let fill b n = repeat b n

(* |v *)
let any v = reduce ~f:( |: ) (bits_lsb v)

(* (ir & MASK) == VAL *)
let matches ir ~mask ~value = (ir &: mask) ==: value

(* always @(posedge clk), no reset *)
let no_reset clk = Reg_spec.create ~clock:clk ()

(* always @(posedge clk) if (rst) q <= 0 *)
let clear_high ~clk rst = Reg_spec.create ~clock:clk ~clear:rst ()

(* always @(posedge clk) if (!rst_n) q <= 0 *)
let clear_low ~clk rst_n =
  Reg_spec.create ~clock:clk ~clear:rst_n () |> Reg_spec.override ~clear_level:Level.Low
;;

(* same, with a reset value other than 0 *)
let clear_to spec ~width value = Reg_spec.override spec ~clear_to:(of_int ~width value)

(* a named reg, assigned in an always block *)
let reg_var scope spec ~width name =
  let v = Always.Variable.reg spec ~width in
  let (_ : Signal.t) = Scope.naming scope v.value name in
  v
;;

(* a named reg of an always @( * ) block with its default value *)
let wire_var scope ~default name =
  let v = Always.Variable.wire ~default in
  let (_ : Signal.t) = Scope.naming scope v.value name in
  v
;;
