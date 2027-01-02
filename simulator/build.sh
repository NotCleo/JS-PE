#!/usr/bin/env bash
# The simulator as static files: src/ -> C++ (Verilator) -> WebAssembly (Emscripten), and the page. usage: build.sh [-r] [folder], default build/sim/www
# -r: also records the tests that the page replays, in the project's image, if they are not there
# Verilator comes from this computer if it has the pinned version, else from the project's image; Emscripten always from its image.
set -euo pipefail
cd "$(dirname "$0")/.."
VERILATOR=5.020
IMAGE=ghcr.io/notcleo/cleo:latest
EMSDK=emscripten/emsdk:4.0.10
PYODIDE=https://registry.npmjs.org/pyodide/-/pyodide-314.0.8.tgz
PYODIDE_SHA=9a52704e0ae5b07aaacb8e4fed9f1658e8024694a078695ea45ac79dee4cefcb
rec=''; [ "${1:-}" != -r ] || { rec=1; shift; }
out=${1:-build/sim/www} work=build/sim/work
run() { docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/w" -w /w -e HOME=/tmp "$@"; }
rm -rf "$work/ver"; mkdir -p "$work" "$work/cache" "$out"

recording=''
if [ -n "$rec" ] && ! ls build/sim/rec/*.rec > /dev/null 2>&1; then run "$IMAGE" simulator/test/record.sh --page & recording=$!; fi

rtl=(src/jspe_*.v src/tt_um_notcleo_jspe.v)
args=(--cc --Mdir "$work/ver" -O3 --x-assign 0 --x-initial 0 --noassert --flatten -Wno-fatal -Wno-lint -DSIM -Isrc
  --top-module tt_um_notcleo_jspe --prefix Vcleo simulator/model/visible.vlt "${rtl[@]}" simulator/model/ram.v)
if [ "$(verilator --version 2> /dev/null | cut -d' ' -f2)" = $VERILATOR ]; then
  verilator "${args[@]}"
  inc=$(verilator --getenv VERILATOR_ROOT)/include
  rm -rf "$work/include"; cp -rL "$inc" "$work/include"
else
  run "$IMAGE" bash -c 'verilator "$@" && rm -rf build/sim/work/include && cp -rL "$(verilator --getenv VERILATOR_ROOT)/include" build/sim/work/include' _ "${args[@]}"
fi

i=$work/include
rm -f "$work"/ver/*__Dpi.cpp  # empty, and it does not compile without a C simulator
run "$EMSDK" emcc --cache "/w/$work/cache" -std=c++17 -include cstdint -fno-exceptions -O3 -flto -DVL_IGNORE_UNKNOWN_ARCH -I"$i" -I"$i/vltstd" -I"$work/ver" \
  "$i/verilated.cpp" "$i/verilated_threads.cpp" simulator/model/chip.cc "$work"/ver/*.cpp \
  -sMODULARIZE=1 -sEXPORT_ES6=1 -sENVIRONMENT=web,worker,node -sALLOW_MEMORY_GROWTH=1 -sFILESYSTEM=0 \
  -sEXPORTED_RUNTIME_METHODS=HEAPU8,HEAPU16,HEAPU32 -sEXPORTED_FUNCTIONS=_malloc,_free -o "$work/cleo.mjs"

cp "$work/cleo.mjs" "$work/cleo.wasm" "$out/"
cp -r simulator/app/. "$out/"
if [ -n "$(command -v python3)" ] && python3 -c 'import yaml' 2> /dev/null; then python3 simulator/examples.py "$out/examples.json"
else run "$IMAGE" python3 simulator/examples.py build/sim/examples.json; cp build/sim/examples.json "$out/"; fi
# Python for the editor: Pyodide as published, and the sources it runs
t=build/sim/$(basename "$PYODIDE")
[ -f "$t" ] || { curl -fsSL --retry 5 -o "$t.part" "$PYODIDE"; mv "$t.part" "$t"; }
echo "$PYODIDE_SHA  $t" | sha256sum -c --quiet
mkdir -p "$out/pyodide"
tar -xzf "$t" -C "$out/pyodide" --strip-components=1 package/{pyodide.mjs,pyodide.asm.mjs,pyodide.asm.wasm,python_stdlib.zip,pyodide-lock.json}
python3 simulator/library.py "$out"
# the recordings with a star in recordings.txt, if they were made (test/record.sh): the page repeats the comparison with them
[ -z "$recording" ] || wait "$recording"
rm -rf "$out/rec"; mkdir "$out/rec"
list=''
while read -r test star what; do
  f=build/sim/rec/${test#*.}.rec
  if [ "$star" = '*' ] && [ -f "$f" ]; then cp "$f" "$out/rec/"; list="$list{\"name\":\"${test#*.}\",\"what\":\"$what\"},"; fi
done < <(grep '^test_' simulator/test/recordings.txt)
echo "{\"recordings\":[${list%,}],\"commit\":\"${JSPE_COMMIT:-$(git rev-parse --short=7 HEAD)}\"}" > "$out/build.json"
echo "$out: $(du -sb "$out" | cut -f1) bytes, the chip $(stat -c %s "$out/cleo.wasm")"
