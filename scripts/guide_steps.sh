#!/usr/bin/env bash
# Runs the sh blocks of one part of template/README.md exactly as they stand there, in ~/guide, and stops at the first error.
# The clone command gets the commit checked out here instead of GitHub's main. For CI: it changes the git settings of the user.
# usage: scripts/guide_steps.sh <part, such as 13.2> [text: start at the block with it]
set -euo pipefail
[ -n "${CI:-}" ] || { echo "for CI only: it installs packages and changes git settings"; exit 1; }
root=$(cd "$(dirname "$0")/.." && pwd)
steps=$(awk -v part="### $1 " -v from="${2:-}" '
  /^### /{on = index($0, part) == 1}
  /^ *```/{if (code) {if (index(block, from)) go = 1; if (go) printf "%s", block; code = 0} else if (on && /```sh/) {code = 1; block = ""}; next}
  code{sub(/^ */, ""); block = block $0 "\n"}' "$root/template/README.md")
[ -n "$steps" ] || { echo "no sh block in part $1"; exit 1; }
git config --global url."file://$root".insteadOf https://github.com/NotCleo/JS-PE
mkdir -p ~/guide && cd ~/guide
echo "$steps" | sed 's/^/+ /'
case "$steps" in
  *"docker run --rm -it "*)  # a shell for a person needs a terminal: give it one, and leave the shell with "exit"
    echo "$steps" > steps.sh
    printf 'exit\n' | SHELL=/bin/bash script -qefc "bash -eo pipefail steps.sh" /dev/null ;;
  *) bash -eo pipefail -c "$steps" ;;
esac
