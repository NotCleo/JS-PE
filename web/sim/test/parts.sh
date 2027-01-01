#!/usr/bin/env bash
# The parts of the page against the Python models, then the page's examples on the chip; needs the built page. Node comes from the Emscripten image.
set -euo pipefail
cd "$(dirname "$0")/../../.."
image=$(sed -n 's/^EMSDK=//p' web/sim/build.sh)
python3 web/sim/test/parts_ref.py build/sim/parts.json
node() { docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/w" -w /w "$image" node "$@"; }
node web/sim/test/parts.mjs build/sim/parts.json
node web/sim/test/bench.mjs build/sim/www
