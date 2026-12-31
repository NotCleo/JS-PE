#!/usr/bin/env bash
# Quick check of a release candidate, about a minute: clones this repository's HEAD into a temporary folder (--remote: GitHub's
# main, or the branch named after it; --local: this commit without its runs on GitHub) and checks the clone, so nothing here is written. Needs this repo's .venv active, verilator, git and gh.
# Runs every quick command (about 10 s or less) of template/README.md, and of README.md if it has any, each once.
# Not run here (hours): swtest, test, formal; their results are the workflows of the last check
# (on a branch: every check run on its head).
# exit 0 = every check passed, 1 = a check failed or could not run
set -uo pipefail
ROOT=$(cd "$(dirname "$0")/.." && pwd)
# owner/name: GITHUB_REPOSITORY, or the remote "origin", so that a fork checks itself
REPO=${GITHUB_REPOSITORY:-$(git -C "$ROOT" config --get remote.origin.url | sed -nE 's#/$##; s#\.git$##; s#^.*github\.com[:/]([^/]+/[^/]+)$#\1#p')}
export GITHUB_REPOSITORY=${REPO:-NotCleo/JS-PE}
REPO=$GITHUB_REPOSITORY URL=https://github.com/$GITHUB_REPOSITORY
[ -n "${VIRTUAL_ENV:-}" ] || { echo "activate .venv first: . .venv/bin/activate"; exit 1; }
RUNS=1
case "${1:-}" in --remote) SRC=$URL ;; --local) SRC=$ROOT RUNS='' ;; "") SRC=$ROOT ;; *) echo "usage: $0 [--local | --remote [branch]]"; exit 1 ;; esac
BRANCH=${2:-main}
T=$(mktemp -d) || exit 1
trap 'rm -rf "$T"' EXIT
C=$T/JS-PE bad=0 t0=$SECONDS

check() {  # name, command...: one PASS / FAIL line, the output only on failure
  local name=$1; shift
  if "$@" > "$T/log" 2>&1; then echo "PASS  $name"; else echo "FAIL  $name"; tail -15 "$T/log" | sed 's/^/      /'; bad=1; return 1; fi
}

sh_commands() {  # the sh blocks of a page, also indented ones, one command per line, comments and line continuations removed
  awk '/^ *```/{b = /^ *```sh/; next} b' "$1" | sed -e ':a;/\\$/{N;s/\\\n */ /;ba}' -e 's/^ *//' -e 's/ *#.*//' -e '/^$/d'
}

workflows() {  # newest run on main of each workflow, pushed or started by hand: green, and on HEAD (freeze, gds) or
             # on an ancestor that no later commit started again (path filters)
  local w sha st con rc=0
  [ "$(gh api "repos/$REPO/commits/main" -q .sha)" = "$HEAD" ] || { echo "HEAD ${HEAD:0:7} is not GitHub's main"; rc=1; }
  for w in freeze docs test verify interop setup gds hardcaml spice workspace neteq power sdf full; do
    read -r sha st con < <(gh run list -R "$REPO" --workflow $w.yaml --branch main --limit 1 \
      --json headSha,status,conclusion -q '.[]|"\(.headSha) \(.status) \(.conclusion)"')
    if [ "${con:-}" = success ] && [[ "$sha" = "$HEAD" || ! $w =~ ^(freeze|gds)$ ]] && git merge-base --is-ancestor "$sha" "$HEAD"; then
      echo "$w: green on ${sha:0:7}$([ "$sha" = "$HEAD" ] && echo ' = HEAD' || echo ', older than HEAD')"
    else echo "$w: ${st:-no run} ${con:-} on ${sha:0:7}$([[ $w =~ ^(freeze|gds)$ ]] && echo ', must be green on HEAD')"; rc=1; fi
    sha='' st='' con=''
  done
  return $rc
}

branch_checks() {  # every check run on the branch head has finished and none failed
  local r bad
  r=$(gh api --paginate "repos/$REPO/commits/$HEAD/check-runs?per_page=100" -q '.check_runs[]|"\(.name): \(.status) \(.conclusion)"') || return 1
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
check "make check" make -s check
check "ISA card" python3 scripts/isa_card.py --check
check "files/ index" python3 scripts/files_index.py --check
check "program sizes" python3 scripts/program_sizes.py --check
check "CI tables" python3 scripts/ci_stats.py --check
check "diagrams" python3 diagrams/gen/check.py
declare -A seen=(["make check"]=1)               # the pages name it too
for page in README.md template/README.md; do
  n=0
  while IFS= read -r cmd; do
    [ -z "${seen[$cmd]:-}" ] || continue
    seen[$cmd]=1
    case "$cmd" in
      *git\ clone*|python3\ -m\ venv*|pip\ install*|sudo\ *|curl\ *|cd\ ~*|tools/install*) continue ;;  # done above, or the active .venv
      ./cleo.sh\ setup*|./cleo.sh\ check*) why="run by the setup workflow" ;;
      docker\ *|scripts/workspace_check.sh*) why="run by the workspace workflow" ;;
      mpremote*) why="needs the board" ;;
      gh\ *|git\ switch*) why="needs a fork" ;;
      surfer*|gtkwave*) why="opens a window" ;;
      make\ sigrok*) why="needs sigrok-cli" ;;
      make\ swtest*|make\ test*|make\ formal*|*i2c_sensor_stretch.yaml\ BACKEND=rtl) why=slow ;;
      *) why= ;;
    esac
    [ -z "$why" ] || { echo "----  $page: $cmd (not run: $why)"; continue; }
    n=$((n + 1))
    check "$page: $cmd" timeout 60 bash -o pipefail -c "$cmd" < /dev/null
  done < <(sh_commands $page)
  [ $page = README.md ] || [ $n -ge 3 ] || { echo "FAIL  $page sh blocks: only $n commands found"; bad=1; }
done
check "clone unchanged by the commands above" bash -c 'test -z "$(git status --porcelain --untracked-files=no)"'
if [ -z "$RUNS" ]; then echo "----  runs on GitHub: not looked at (--local)"
elif [ "$BRANCH" = main ]; then check "workflows on main" workflows; else check "checks on $BRANCH" branch_checks; fi && [ -n "$RUNS" ] && sed 's/^/      /' "$T/log"
[ $bad = 0 ] && echo "all checks passed, $((SECONDS - t0)) s" || echo "NOT READY, $((SECONDS - t0)) s"
exit $bad
