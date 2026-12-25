#!/usr/bin/env bash
# Quick check of a release candidate, under a minute: clones this repository's HEAD into a temporary folder (--remote: GitHub's
# main, or the branch named after it)
# and checks the clone, so nothing here is written. Needs this repo's .venv active, verilator, git and gh.
# Not run here (hours): swtest, test, formal, the RTL scenario; their results are the workflows of the last check
# (on a branch: every check run on its head).
# exit 0 = every check passed, 1 = a check failed or could not run
set -uo pipefail
URL=https://github.com/NotCleo/JS-PE
ROOT=$(cd "$(dirname "$0")/.." && pwd)
[ -n "${VIRTUAL_ENV:-}" ] || { echo "activate .venv first: . .venv/bin/activate"; exit 1; }
case "${1:-}" in --remote) SRC=$URL ;; "") SRC=$ROOT ;; *) echo "usage: $0 [--remote [branch]]"; exit 1 ;; esac
BRANCH=${2:-main}
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT
C=$T/JS-PE bad=0 t0=$SECONDS

check() {  # name, command...: one PASS / FAIL line, the output only on failure
  local name=$1; shift
  if "$@" > "$T/log" 2>&1; then echo "PASS  $name"; else echo "FAIL  $name"; tail -15 "$T/log" | sed 's/^/      /'; bad=1; return 1; fi
}

readme_commands() {  # the sh blocks of README's "Try it" and "Reproduce" sections, one command per line, comments and line continuations removed
  awk '/^## /{s = /Try it|[Rr]eproduce/} s && /^```/{b = /^```sh/; next} s && b' README.md | sed -e ':a;/\\$/{N;s/\\\n */ /;ba}' -e 's/ *#.*//' -e '/^$/d'
}

workflows() {  # newest run on main of each workflow, pushed or started by hand: green, and on HEAD (freeze, gds) or
             # on an ancestor that no later commit started again (path filters)
  local w sha st con rc=0
  [ "$(gh api repos/NotCleo/JS-PE/commits/main -q .sha)" = "$HEAD" ] || { echo "HEAD ${HEAD:0:7} is not GitHub's main"; rc=1; }
  for w in freeze docs test verify interop gds; do
    read -r sha st con < <(gh run list -R NotCleo/JS-PE --workflow $w.yaml --branch main --limit 1 \
      --json headSha,status,conclusion -q '.[]|"\(.headSha) \(.status) \(.conclusion)"')
    if [ "${con:-}" = success ] && [[ "$sha" = "$HEAD" || ! $w =~ ^(freeze|gds)$ ]] && git merge-base --is-ancestor "$sha" "$HEAD"; then
      echo "$w: green on ${sha:0:7}$([ "$sha" = "$HEAD" ] && echo ' = HEAD' || echo ', older than HEAD')"
    else echo "$w: ${st:-no run} ${con:-} on ${sha:0:7}$([[ $w =~ ^(freeze|gds)$ ]] && echo ', must be green on HEAD')"; rc=1; fi
    sha= st= con=
  done
  return $rc
}

branch_checks() {  # every check run on the branch head has finished and none failed
  local r bad
  r=$(gh api --paginate "repos/NotCleo/JS-PE/commits/$HEAD/check-runs?per_page=100" -q '.check_runs[]|"\(.name): \(.status) \(.conclusion)"') || return 1
  [ -n "$r" ] || { echo "no check runs on ${HEAD:0:7}"; return 1; }
  bad=$(grep -vE ': completed (success|skipped|neutral)$' <<< "$r")
  [ -z "$bad" ] && echo "$(wc -l <<< "$r") check runs green on ${HEAD:0:7}" || { echo "$bad"; return 1; }
}

if [ "$SRC" = "$URL" ]; then git clone -q -b "$BRANCH" "$SRC" "$C" || exit 1; else git clone -q "$SRC" "$C" || exit 1; fi
cd "$C" || exit 1
HEAD=$(git rev-parse HEAD)
echo "checking ${HEAD:0:7} from $SRC"
ln -s "$VIRTUAL_ENV" .venv                       # the Makefile wants the active .venv to be this folder's
export VIRTUAL_ENV=$C/.venv

check "src/ and info.yaml equal the tag rtl-freeze" git diff --exit-code --stat refs/tags/rtl-freeze HEAD -- src info.yaml
check "lint, SRAM and flop memory" bash -c 'make -s lint && make -s lint MEM=flop'
check "generated ISA files" python3 sw/gen_isa.py --check
check "doc_lint" python3 scripts/doc_lint.py
n=0
while IFS= read -r cmd; do
  case "$cmd" in
    git\ clone*|python3\ -m\ venv*|pip\ install*) continue ;;                        # done above, or the active .venv
    mpremote*) echo "----  README: $cmd (not run: needs the board)"; continue ;;
    make\ swtest*|make\ test*|make\ formal*|*BACKEND=rtl*) echo "----  README: $cmd (not run: slow)"; continue ;;
  esac
  n=$((n + 1))
  check "README: $cmd" timeout 60 bash -o pipefail -c "$cmd" < /dev/null
done < <(readme_commands)
[ $n -ge 4 ] || { echo "FAIL  README Try it and Reproduce sections: only $n commands found"; bad=1; }
check "clone unchanged by the commands above" bash -c 'test -z "$(git status --porcelain --untracked-files=no)"'
if [ "$BRANCH" = main ]; then check "workflows on main" workflows; else check "checks on $BRANCH" branch_checks; fi && sed 's/^/      /' "$T/log"
[ $bad = 0 ] && echo "all checks passed, $((SECONDS - t0)) s" || echo "NOT READY, $((SECONDS - t0)) s"
exit $bad
