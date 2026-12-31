#!/usr/bin/env bash
# Hardcaml translation (src_hardcaml/) = src/, module by module, SRAM and flop memory builds. Per module:
#  regs    every register bit has one partner of the same name, clock and clock edge; no latch, no other register type.
#          This is the only check that compares the clock edge: induct and miter step all registers together, whatever their edge
#  induct  yosys equiv_make / equiv_simple / equiv_induct -seq 1: from any equal state, every output and register equal, for ever
#          (engine: flat; top: its glue, the children cut out, their inputs compared and outputs shared, each proven as its own row)
#  miter   both sides flat, all registers 0 (unreset ones too), inputs and resets free: abc scorr + iprove, unbounded;
#          bmc3 for the counterexample if anything is left
# Before that, check -assert on each side: no undriven or multiply driven net, no combinational loop.
# The SRAM macro is a black box: its inputs are compared, its read data is a shared free input. Also: jspe_isa.ml = jspe_isa.vh.
# usage: hardcaml_equiv.sh [-j N, default every CPU] [-m sram|flop] [-x SEED] [-g DIR] [MODULE ...]; -x plants one error per module, each must be found;
#        -g takes the generated Verilog from DIR/sram and DIR/flop instead of running the generator
# needs dune (the opam switch; not with -g) and the OSS CAD Suite's yosys and yosys-abc on PATH; exit 1 on any miss; logs build/hardcaml_equiv/
set -u -o pipefail
cd "$(dirname "$0")/.." || exit 1
export B=$PWD/build/hardcaml_equiv MUT=""
export TOP=tt_um_notcleo_jspe SRAM=RM_IHPSG13_1P_512x16_c2_bm_bist
J=$(nproc 2>/dev/null || sysctl -n hw.ncpu) MEMS="sram flop" GEN=""
while getopts j:m:x:g: o; do case $o in j) J=$OPTARG ;; m) MEMS=$OPTARG ;; x) MUT=$OPTARG B=$B.mut$OPTARG ;; g) GEN=$(cd "$OPTARG" && pwd) || exit 2 ;; *) exit 2 ;; esac; done
shift $((OPTIND - 1))
case $GEN in "$B"*) echo "-g: not inside $B, it is cleared"; exit 2 ;; esac

isa() {
  python3 - src/jspe_isa.vh src_hardcaml/src/jspe_isa.ml <<'P'
import re, sys
vh, ml, bad = {}, {}, []
for l in open(sys.argv[1]):
    m = re.match(r"localparam\s*(?:\[(\d+):0\]\s*)?(\w+)\s*=\s*(\d+)'h([0-9A-Fa-f]+);\s*(//.*)?$", l)
    if m and int(m[1] or 0) + 1 == int(m[3]) and m[2].lower() not in vh:
        vh[m[2].lower()] = (int(m[3]), int(m[4], 16))
    elif re.match(r"\s*[^/\s]", l):
        bad.append("jspe_isa.vh line not read: " + l.strip())
for l in open(sys.argv[2]):
    m = re.match(r"let (\w+) = c (\d+) (0x[0-9A-Fa-f]+)\s*$", l)
    if m and m[1] not in ml:
        ml[m[1]] = (int(m[2]), int(m[3], 16))
    elif l.startswith("let ") and l.strip() != "let c width value = Signal.of_int ~width value":
        bad.append("jspe_isa.ml line not read: " + l.strip())
bad += [f"{k}: vh {vh.get(k)}, ml {ml.get(k)}" for k in sorted(vh.keys() | ml.keys()) if vh.get(k) != ml.get(k)]
print(f"jspe_isa: {len(vh)} constants in the header, {len(ml)} in OCaml, {len(bad)} different", *bad[:20], sep="\n  ")
sys.exit(bool(bad) or not vh)
P
}

# register bits of gold.json and gate.json: name, clock net, edge; anything but a plain $dff fails
regs() {
  python3 - "$1" "$2" <<'P'
import json, sys
def side(s):
    mod = json.load(open(f"{sys.argv[1]}/{s}.json"))["modules"][s]
    names, out, odd = {}, [], []
    for n, w in mod["netnames"].items():
        if not w["hide_name"]:
            for i, b in enumerate(w["bits"]):
                names.setdefault(b, set()).add((n, i + w.get("offset", 0)))
    for c, x in mod["cells"].items():
        if "Q" in x["connections"] and x["type"] == "$dff":
            clk = {n for n, _ in names.get(x["connections"]["CLK"][0], ()) if n == "clk"}
            pol = int(x["parameters"]["CLK_POLARITY"], 2)
            out += [(names.get(b, set()), bool(clk), pol) for b in x["connections"]["Q"]]
        elif any(t in x["type"].lower() for t in ("dff", "latch", "mem", "ff", "$sr")):
            odd.append(x["type"])
    return out, odd
(gold, o1), (gate, o2) = side("gold"), side("gate")
at = {n: k for k, g in enumerate(gate) for n in g[0]}
used, bad = set(), [f"cell {t}" for t in o1 + o2]
for names, clk, pol in gold:
    hit = {at[n] for n in names if n in at}
    k = hit.pop() if len(hit) == 1 else None
    if k is None or k in used or not clk or not gate[k][1] or gate[k][2] != pol:
        bad.append(f"no partner: {sorted(names)[:1]}")
    used.add(k)
if len(gold) != len(gate):
    bad.append(f"{len(gold)} register bits in src/, {len(gate)} in Hardcaml")
print("FAIL " + "; ".join(bad[:6]) if bad else f"ok {len(gold)}")
P
}

# the same register under two names: OCaml has no generate names, and bnd / poly are two registers there
alias_ys() {
  echo "cd jspe_epins; add -wire bnd 24; connect -set bnd \\bnd23,\\bnd01"
  echo "cd ..; cd jspe_lfsr; add -wire poly 32; connect -set poly \\poly_hi,\\poly_lo; cd ..; cd jspe_pins"
  local i
  for i in 0 1 2 3 4 5 6 7; do echo "rename g_uio_${i}_c g_uio[$i].c"; done
  for i in 0 1 2 3 6 7; do echo "rename g_uo_${i}_c g_uo[$i].g_pad.c; rename g_uo_${i}_en g_uo[$i].g_pad.en"; done
  echo "cd ..; cd $TOP"
  for i in 0 1 2 3; do echo "rename g_eng_${i}_u_eng g_eng[$i].u_eng; rename g_eng_${i}_u_rx g_eng[$i].u_rx; rename g_eng_${i}_u_tx g_eng[$i].u_tx"; done
  echo "cd .."
}

# $1 module as named in src/ or its Hardcaml name, $2 side, $3 memory: side.il flat, side.json its registers, side.cut.il the top's glue
prep_ys() {
  local p sp=""
  case $1 in "$TOP") sp=u_mem.u_sram. ;; jspe_mem) sp=u_sram. ;; esac
  echo "hierarchy -check -top $1; proc; check -assert"
  if [ "$1" = $TOP ]; then
    echo "design -save hier; expose -evert $TOP/t:*jspe_*; opt_clean; rename $1 $2; select $2; write_rtlil -selected $2.cut.il; select -clear"
    echo "design -load hier"
  fi
  echo "flatten; opt_clean; memory -nordff; opt_clean"
  if [ "$3" = sram ] && [ -n "$sp" ]; then
    echo "select -assert-count 1 t:$SRAM; expose -evert t:$SRAM; cd $1"
    for p in CLK MEN WEN REN ADDR DIN DLY DOUT BM BIST_CLK BIST_EN BIST_MEN BIST_WEN BIST_REN BIST_ADDR BIST_DIN BIST_BM; do
      echo "rename \\${sp}A_$p sram_A_$p"
    done
    echo "cd ..; opt_clean"
  fi
  [ $2 = gate ] && [ -n "$MUT" ] && echo "mutate -seed $MUT -list 1 -mode inv -o mut.ys; script mut.ys"
  echo "splitcells; opt_clean; rename $1 $2; write_rtlil $2.il; write_json $2.json"
}

# $1 memory, $2 circuit (jspe_fifo_w9 = jspe_fifo #(.W(9))); writes one table row
one() {
  local mem=$1 c=$2 m=$2 d=$B/$1/$2 par="" def="" cut="" r i=- b=- n="" t0=$SECONDS gate v
  [ "$c" = jspe_fifo_w9 ] && m=jspe_fifo par="chparam -set W 9 jspe_fifo"
  [ "$mem" = flop ] && def=-DJSPE_MEM_FLOP
  [ "$c" = $TOP ] && cut=.cut
  gate=$B/gen/$mem
  rm -rf "$d"; mkdir -p "$d"
  { echo "read_verilog -sv $def -I$PWD/src $PWD/src/*.v"; echo "$par"; prep_ys $m gold $mem
    echo "design -reset"
    echo "read_verilog -sv $gate/*.v $PWD/src/${SRAM}_bb.v"; echo proc; alias_ys; prep_ys $c gate $mem; } > "$d/prep.ys"
  { echo "read_rtlil gold$cut.il; read_rtlil gate$cut.il; equiv_make gold gate equiv; hierarchy -top equiv"
    echo "equiv_simple -short; equiv_induct -seq 1; tee -o status.txt equiv_status; equiv_status -assert"; } > "$d/induct.ys"
  { echo "read_rtlil gold.il; read_rtlil gate.il; opt_clean; zinit -all gold gate"
    echo "miter -equiv -flatten -make_assert gold gate miter; hierarchy -top miter; flatten; techmap; opt -fast"
    echo "setundef -zero; dffunmap; opt_clean; aigmap; write_aiger -zinit miter.aig"; } > "$d/miter.ys"
  if (cd "$d" && yosys -q -l prep.log -s prep.ys > /dev/null 2>&1); then
    r=$(regs "$d")
    (cd "$d" && yosys -q -l induct.log -s induct.ys > /dev/null 2>&1) & local p=$!
    if (cd "$d" && yosys -q -l miter.log -s miter.ys > /dev/null 2>&1); then
      (cd "$d" && yosys-abc -c "read_aiger miter.aig; fold; strash; scorr; print_stats; iprove" > abc.log 2>&1)
      if grep -q '^UNSATISFIABLE' "$d/abc.log"; then b=proven; else
        (cd "$d" && yosys-abc -c "read_aiger miter.aig; fold; strash; scorr; iprove; bmc3 -F 10 -T 60" > bmc.log 2>&1); b="NOT PROVEN"; fi
    fi
    wait $p && i=proven || i="NOT PROVEN"
    n=$(sed -n 's/.*Found \([0-9]*\) \$equiv cells.*/\1/p' "$d/status.txt" 2> /dev/null)
  else
    r="prep failed: $(grep -m1 ERROR "$d/prep.log")"
  fi
  v="**NOT EQUIVALENT**"
  [[ $r == ok* && $i == proven && ${n:-0} -gt 0 && $b == proven ]] && v=equivalent
  echo "| \`$c\` | $mem | $r | $i (${n:-0}) | $b | $v |" > "$d/row"
  echo "$c $mem: $((SECONDS - t0)) s" >&2
}
export -f one regs prep_ys alias_ys

rm -rf "$B"; mkdir -p "$B"
fail=0
isa | tee "$B/isa.txt" || fail=1
if [ -n "$GEN" ]; then cp -r "$GEN" "$B/gen"; else
  # one dune at a time: several runs of this script share src_hardcaml/_build
  (exec 9< src_hardcaml/dune-project; flock 9; cd src_hardcaml && dune build &&
    for mem in $MEMS; do dune exec bin/generate.exe -- --mem $mem -o "$B/gen/$mem" all || exit 1; done) || exit 1
fi

ALL=$(for f in src/*.v; do f=$(basename "$f" .v); [ "$f" = ${SRAM}_bb ] || echo "$f"; done)
MODS=${*:-$ALL jspe_fifo_w9}
# the top first, it takes longest
for c in $(echo $MODS | tr ' ' '\n' | sort -r); do for mem in $MEMS; do echo "$mem $c"; done; done | xargs -P "$J" -L 1 bash -c 'one $0 $1'

{ echo "| Module | Memory | Register bits paired | Induction (\$equiv cells) | Miter from all registers 0, unbounded | Result |"
  echo "|---|---|---|---|---|---|"
  for mem in $MEMS; do for c in $MODS; do cat "$B/$mem/$c/row" || echo "| \`$c\` | $mem | - | - | - | **NO RESULT** |"; done; done
} > "$B/table.md"
cat "$B/table.md"
want=$(($(echo $MEMS | wc -w) * $(echo $MODS | wc -w)))
got=$(grep -c '| equivalent |$' "$B/table.md")
if [ -n "$MUT" ]; then
  # an error counts as found only if both sides were built and the checks ran
  got=$(grep 'NOT EQUIVALENT' "$B/table.md" | grep -cE '\| (ok [0-9]+|FAIL [^|]*) \| (proven|NOT PROVEN) \([1-9]')
  echo "hardcaml_equiv: seed $MUT, $got of $want planted errors found"
else
  echo "hardcaml_equiv: $got of $want equivalent"
fi
[ "$got" = "$want" ] && [ "$fail" = 0 ]
