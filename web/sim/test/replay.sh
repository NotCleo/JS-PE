#!/usr/bin/env bash
# replay.mjs with the Node of the Emscripten image, so that nothing else has to be installed
set -euo pipefail
cd "$(dirname "$0")/../../.."
image=$(sed -n 's/^EMSDK=//p' web/sim/build.sh)
exec docker run --rm --user "$(id -u):$(id -g)" -v "$PWD:/w" -w /w "$image" node web/sim/test/replay.mjs build/sim/www build/sim/rec
