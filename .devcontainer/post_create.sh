#!/usr/bin/env bash
# First start of the dev container: the Python environment as in requirements.lock, then the quick check.
# The image already has the packages; pip downloads only what differs when the lock file is newer than the image.
set -euo pipefail
pip install -q --disable-pip-version-check --require-hashes --no-build-isolation -r requirements.lock
git fetch -q --tags || true   # make check compares with the tag rtl-freeze
make check
