# shellcheck shell=bash disable=SC2034
# Read by cleo.sh: what the machine is, which parts of the installation are there, and how to install the rest.
# Versions, addresses and package names are in tools/setup.conf only. Keeps to bash 3.2.
# Everything goes to .tools/ and .venv/, except packages of the system, which are shown and confirmed first.
MANIFEST=$ROOT/tools/setup.conf TOOLS=$ROOT/.tools
MANUAL="template/README.md section 13.6"
ALL_PARTS="system python suite sigrok docker hardcaml spice micropython board github"
STANDARD="system python suite sigrok"

conf() { awk -v k="$1" '$1 == k {$1 = ""; sub(/^ +/, ""); print; exit}' "$MANIFEST"; }

describe() {
  case $1 in
    system) echo "compiler, make, git and other basics" ;;
    python) echo "Python $(conf python.version) and the packages of requirements.lock" ;;
    suite) echo "Icarus, Verilator, Yosys, SymbiYosys with solvers, OpenOCD" ;;
    sigrok) echo "outside decoders for the recorded pads" ;;
    docker) echo "for the driver bench, the IR drop and --docker" ;;
    hardcaml) echo "OCaml $(conf ocaml.version) and Hardcaml in .tools/opam, about 15 min" ;;
    spice) echo "ngspice for the external circuits" ;;
    micropython) echo "the interpreter that runs the code of the board" ;;
    board) echo "mpremote $(conf mpremote.version), copies files to the demo board" ;;
    github) echo "the GitHub CLI, fetches the netlist of a layout run" ;;
  esac
}

# ---- the machine
detect() {  # OS OSVER OSNAME CPU PM ROUTE SUDO
  local v
  CPU=$(uname -m) OS=unknown OSVER='' OSNAME=$(uname -s) PM=''
  [ "$CPU" != arm64 ] || CPU=aarch64
  if [ "$(uname -s)" = Darwin ]; then
    OS=macos OSVER=$(sw_vers -productVersion 2> /dev/null) OSNAME="macOS $OSVER"
  elif [ -r /etc/os-release ]; then
    # shellcheck source=/dev/null
    v=$(. /etc/os-release; echo "${ID:-unknown}|${VERSION_ID:-}|${PRETTY_NAME:-}")
    OS=${v%%|*} v=${v#*|}; OSVER=${v%%|*} OSNAME=${v#*|}
  fi
  v=$(conf "native.$OS")
  if [ -n "$v" ] && { [ "$CPU" = x86_64 ] || [ "$CPU" = aarch64 ]; }; then
    case ",${v% *}," in ",*," | *",$OSVER,"*) PM=${v##* } ;; esac
  fi
  if [ -n "${CLEO_VENV:-}" ]; then ROUTE=image
  elif [ -n "$DOCKER" ] || [ "$(cat "$TOOLS/route" 2> /dev/null)" = docker ]; then ROUTE=docker
  elif [ -n "$PM" ]; then ROUTE=native
  else ROUTE=other; fi
  if [ "$(id -u)" = 0 ]; then SUDO=''; elif have sudo; then SUDO='sudo '; else SUDO=none; fi
}

free_gb() { df -Pk "$ROOT" | awk 'NR == 2 {print int($4 / 1048576)}'; }

docker_state() {  # one line; 0: usable
  local out
  have docker || { echo "not installed"; return 2; }
  if out=$(docker info 2>&1); then echo "running"; return 0; fi
  case $out in *"ermission denied"*) echo "no permission: your user is not in the group docker" ;; *) echo "installed, but its engine is not running" ;; esac
  return 2
}

machine() {
  local py su
  py=$(python3 --version 2> /dev/null) || py="no python3"
  case $SUDO in '') su="not needed, you are root" ;; none) su="not found" ;; *) if sudo -n true 2> /dev/null; then su="yes, without a password"; else su="yes, asks for a password"; fi ;; esac
  printf '%s\n' "This machine" \
    "  system           ${OSNAME:-unknown}, $CPU$(grep -qi microsoft /proc/version 2> /dev/null && echo ', in WSL')" \
    "  CPUs, memory     $(cpus) CPUs, $(gigabytes "$(memory_mb)") GB, parallel jobs: $J" \
    "  free disk here   $(free_gb) GB" \
    "  Python           $py" \
    "  package manager  ${PM:-none that this script knows}" \
    "  Docker           $(docker_state)" \
    "  sudo             $su"
}

# ---- the parts: each state_ function prints one line and returns 0 = there, 1 = another version, 2 = missing
installed() {  # package of the system
  case $PM in
    apt) dpkg-query -W -f '${Status}\n' "$1" 2> /dev/null | grep -q 'ok installed' ;;
    dnf) rpm -q --whatprovides "$1" > /dev/null 2>&1 ;;
    brew) brew list --versions "$1" > /dev/null 2>&1 ;;
    *) return 0 ;;
  esac
}

missing_packages() {  # part: names on one line
  local i out=''
  for i in $(conf "packages.$1.${PM:-apt}"); do
    case $i in *=*) if have "${i#*=}"; then continue; fi ;; esac
    installed "${i%%=*}" || out="$out ${i%%=*}"
  done
  echo "${out# }"
}

by_packages() {
  local m; m=$(missing_packages "$1")
  if [ -z "$m" ]; then echo "installed"; return 0; fi
  echo "missing: $m"; return 2
}

newer() {  # have, minimum
  [ -n "$1" ] && [ "$(printf '%s\n%s\n' "$2" "$1" | sort -t. -k1,1n -k2,2n -k3,3n | head -1)" = "$2" ]
}

number() { grep -oE '[0-9]+\.[0-9]+(\.[0-9]+)?' | head -1; }  # the first version number of the input

state_system() {
  if [ "$PM" = brew ]; then
    xcode-select -p > /dev/null 2>&1 || { echo "missing: the command line tools, install them with xcode-select --install"; return 2; }
    have brew || { echo "missing: Homebrew, see https://brew.sh"; return 2; }
  fi
  by_packages system
}
state_sigrok() { by_packages sigrok; }
state_spice() { by_packages spice; }
state_micropython() { by_packages micropython; }
state_github() { by_packages github; }
state_docker() { docker_state; }

state_python() {
  local py=${CLEO_VENV:-$ROOT/.venv}/bin/python3 v out rc
  if [ ! -x "$py" ]; then
    if [ -e "$ROOT/.venv" ]; then echo "missing: .venv is broken"; else echo "missing: no .venv in this folder"; fi
    return 2
  fi
  v=$("$py" -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2> /dev/null)
  if ! newer "$v" "$(conf python.min)" || ! newer "$(conf python.max)" "$v"; then
    echo "missing: .venv has Python ${v:-that does not start}, needed is $(conf python.min) to $(conf python.max)"; return 2
  fi
  out=$("$py" scripts/check_packages.py 2>&1); rc=$?
  if [ $rc = 0 ]; then
    "$(dirname "$py")/cocotb-config" --version > /dev/null 2>&1 || { echo "missing: .venv was made in another folder"; return 2; }
    echo "Python $v, $out"; return 0
  fi
  echo "$(echo "$out" | wc -l | tr -d ' ') packages differ from requirements.lock, the first: $(echo "$out" | head -1)"
  return $rc
}

suite_wanted() { sed -nE 's/.*linux-x64-([0-9]+)\.tgz$/\1/p' "$ROOT/$(conf suite.lock)"; }

find_suite() {  # sets OSS: your own setting, this repository's, or ~/tools of the manual steps
  local d
  if [ -z "${OSS:-}" ]; then
    OSS=$TOOLS/oss-cad-suite/bin
    d=$HOME/tools/oss-cad-suite/bin
    if [ ! -d "$OSS" ] && [ -d "$d" ]; then OSS=$d; fi
  fi
  export OSS
}

state_suite() {
  local v t have_v
  find_suite
  if [ ! -x "$OSS/sby" ]; then echo "missing: no OSS CAD Suite in .tools/"; return 2; fi
  for t in iverilog vvp verilator yosys; do have "$t" || { echo "missing: $t is not on PATH"; return 2; }; done
  for t in iverilog verilator yosys; do
    case $t in verilator) have_v=$($t --version 2>&1 | number) ;; *) have_v=$($t -V 2>&1 | head -1 | number) ;; esac
    newer "$have_v" "$(conf $t.min)" || { echo "missing: $t is ${have_v:-not working}, needed is $(conf $t.min) or newer"; return 2; }
  done
  v=$(cat "$OSS/../VERSION" 2> /dev/null)
  if [ "$v" != "$(suite_wanted)" ]; then echo "release ${v:-unknown}, wanted is $(suite_wanted)"; return 1; fi
  echo "release $v"
}

hardcaml_ready() {  # .tools/opam, else the switch of src_hardcaml/README.md if it is there, else the one in use; it must have the packages
  local s; s=$(conf ocaml.switch)
  have opam || return 1
  if [ -d "$TOOLS/opam" ]; then export OPAMROOT=$TOOLS/opam; fi
  if opam switch list --short 2> /dev/null | grep -qx "$s"; then eval "$(opam env --switch="$s" --set-switch 2> /dev/null)"; fi
  [ -n "$(opam list --installed --short ppx_hardcaml 2> /dev/null)" ] && have dune
}
state_hardcaml() { if hardcaml_ready; then echo "OCaml $(ocamlfind ocamlopt -version 2> /dev/null || ocamlopt -version), ppx_hardcaml and dune"; else echo "missing: no opam switch with Hardcaml"; return 2; fi; }

state_board() {
  if have mpremote || [ -x "$ROOT/.venv/bin/mpremote" ]; then echo "mpremote installed"; else echo "missing: mpremote"; return 2; fi
}

activate() {  # the image brings its own environment
  find_suite
  [ -z "${CLEO_VENV:-}" ] || return 0
  if [ -x "$ROOT/.venv/bin/python3" ]; then export VIRTUAL_ENV=$ROOT/.venv PATH=$ROOT/.venv/bin:$PATH; unset PYTHONHOME; fi
  if [ -d "$TOOLS/bin" ]; then PATH=$TOOLS/bin:$PATH; fi
}

# ---- installation
do_step() {  # a command that stays inside the repository
  printf '\n%s$ %s%s\n' "$BOLD" "$1" "$PLAIN"
  [ -z "$DRY" ] || return 0
  command_line "$1" || setup_failed "$1" "$2"
}

setup_failed() {
  note ""
  note "${RED}FAIL${PLAIN}  setup, at: $1"
  note "      log: $LOG"
  note "      try: ${2:-./cleo.sh setup again: it goes on where it stopped}"
  note "      or:  ./cleo.sh setup --docker, or the manual steps in $MANUAL"
  finish 1
}

# pip from pypi.org without the settings of the user, where an index that is not reachable stops everything; if that fails,
# with them: they may name the mirror of a company. The hashes are checked either way.
pip_step() {  # python, arguments of pip install
  do_step "$1 -m pip --isolated install -q $2 || $1 -m pip install -q $2" "check the network connection"
}

system_step() {  # a command that changes the system: always shown, asked for unless --yes
  printf '\n%s$ %s%s\n' "$BOLD" "$1" "$PLAIN"
  [ -z "$DRY" ] || return 0
  if ! ask "Run this command?"; then
    note "Not run. Run it yourself, then ./cleo.sh setup again; or start ./cleo.sh setup --yes."; finish 2
  fi
  bash -c "$1" <&5 || setup_failed "$1" "read the message of the package manager above"
}

install_packages() {  # names
  if [ "$SUDO" = none ] && [ "$PM" != brew ]; then
    note "These packages are missing and there is no sudo here: $*"
    note "Ask the administrator, or use the image: ./cleo.sh setup --docker"; finish 2
  fi
  local s=$SUDO
  [ -z "$DRY" ] || [ "$s" != none ] || s=''
  case $PM in
    apt) system_step "${s}apt-get -o DPkg::Lock::Timeout=300 -o Acquire::Retries=5 update"
      system_step "${s}env DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=300 -o Acquire::Retries=5 install -y --no-install-recommends $*" ;;
    dnf) system_step "${s}dnf install -y --setopt=install_weak_deps=False $*" ;;
    brew) system_step "brew install $*" ;;
  esac
}

install_python() {
  local line pip
  export PIP_DISABLE_PIP_VERSION_CHECK=1 PIP_RETRIES=8 PIP_NO_INPUT=1 PIP_ROOT_USER_ACTION=ignore
  if [ -n "${CLEO_VENV:-}" ]; then
    pip_step "$(printf %q "$CLEO_VENV/bin/python3")" "--require-hashes --no-build-isolation -r requirements.lock"; return
  fi
  if ! venv_usable; then
    if [ ! -x "$TOOLS/python/bin/python3" ] || [ "$("$TOOLS/python/bin/python3" -c 'import platform; print(platform.python_version())' 2> /dev/null)" != "$(conf python.version)" ]; then
      line=$(conf "python.$(if [ "$OS" = macos ]; then echo macos; else echo linux; fi)-$CPU")
      do_step "tools/fetch.sh $(conf python.url)${line% *} ${line##* } .tools/${line% *}"
      do_step "rm -rf .tools/python .tools/python.new && mkdir .tools/python.new && tar -xzf .tools/${line% *} -C .tools/python.new && mv .tools/python.new/python .tools/python && rmdir .tools/python.new && rm .tools/${line% *}"
    fi
    if [ -e .venv ] || [ -L .venv ]; then
      if [ -e .venv/made-by-cleo ]; then do_step "rm -rf .venv"
      else do_step "mv .venv .venv.old-$(date +%Y%m%d-%H%M%S)"; fi
    fi
    do_step ".tools/python/bin/python3 -m venv .venv && touch .venv/made-by-cleo"
  fi
  pip="--disable-pip-version-check --cache-dir .tools/pip-cache --require-hashes"
  pip_step .venv/bin/python3 "$pip -r tools/build.lock"
  pip_step .venv/bin/python3 "$pip --no-build-isolation -r requirements.lock"
  do_step "rm -rf .tools/pip-cache"
}

venv_usable() {  # its Python runs, is in the range and belongs to this folder; the packages may differ
  local v s
  v=$(.venv/bin/python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])' 2> /dev/null) || return 1
  newer "$v" "$(conf python.min)" && newer "$(conf python.max)" "$v" || return 1
  s=$(sed -n '1s/^#! *//p' .venv/bin/pip 2> /dev/null)
  [ -n "$s" ] && [ "$s" -ef .venv/bin/python3 ]
}

install_suite() {
  if [ -d "$TOOLS/oss-cad-suite" ] && [ "$(cat "$TOOLS/oss-cad-suite/VERSION" 2> /dev/null)" != "$(suite_wanted)" ]; then do_step "rm -rf .tools/oss-cad-suite"; fi
  if [ ! -d "$TOOLS/oss-cad-suite" ] || [ -n "$DRY" ]; then do_step "tools/install_oss_cad.sh .tools" "check the network connection and the free disk"; fi
  [ -z "$DRY" ] || return 0
  make_shims
  OSS=$TOOLS/oss-cad-suite/bin
}

make_shims() {  # the suite's tools under their names, without its Python, which cocotb must not get
  local t ld s=$TOOLS/oss-cad-suite b=$TOOLS/bin
  rm -rf "$b"; mkdir -p "$b"
  for t in iverilog verilator yosys; do printf '#!/bin/sh\nexec "%s/bin/%s" "$@"\n' "$s" $t > "$b/$t"; done
  if [ "$OS" = macos ]; then
    rm "$b/iverilog"      # iverilog, vvp and a GNU make newer than Apple's come from Homebrew
    printf '#!/bin/sh\nexec "%s/opt/make/libexec/gnubin/make" "$@"\n' "$(brew --prefix)" > "$b/make"
  else
    # with the suite's loader and C library, which are newer than those of Ubuntu 22.04 and Debian 12
    ld=$(find "$s/lib" -maxdepth 1 -name 'ld-linux*' | head -1)
    printf '#!/bin/sh\nexec "%s" --inhibit-cache --inhibit-rpath "" --library-path "%s/lib:/lib64:/usr/lib64" "%s/libexec/vvp" "$@"\n' "$ld" "$s" "$s" > "$b/vvp"
  fi
  chmod +x "$b"/*
}

install_hardcaml() {
  local s box=''
  s=$(conf ocaml.switch)
  if [ "$OS" != macos ] && ! bwrap --ro-bind / / --dev /dev --unshare-net true 2> /dev/null; then box=' --disable-sandboxing'; fi  # in a container
  export OPAMROOT=$TOOLS/opam OPAMYES=1 OPAMROOTISOK=1 OPAMJOBS=$J
  [ -f "$TOOLS/opam/config" ] && [ -z "$DRY" ] || do_step "opam init --bare --no-setup$box"
  opam switch list --short 2> /dev/null | grep -qx "$s" || do_step "opam switch create $s ocaml-base-compiler.$(conf ocaml.version) --no-switch"
  do_step "opam install ./src_hardcaml --deps-only --assume-depexts --switch=$s"
}

install_board() { pip_step .venv/bin/python3 "--disable-pip-version-check mpremote==$(conf mpremote.version)"; }

use_image() {  # the docker route: the image is here, and later tasks run in it
  local img st; img=$(conf image)
  if ! st=$(docker_state); then
    if [ "$st" = "not installed" ] && [ -n "$PM" ] && [ "$PM" != brew ]; then
      # shellcheck disable=SC2046
      install_packages $(missing_packages docker)
      [ -n "$DRY" ] || st=$(docker_state) || true
    elif [ "$st" = "not installed" ]; then
      note "There is no native setup for ${OSNAME:-this system}, and Docker, which the image needs, is not installed."
      note "Install it with https://docs.docker.com/engine/install/ and start ./cleo.sh setup again."
      [ -n "$DRY" ] || finish 2
    fi
    [ -n "$DRY" ] || docker_state > /dev/null || { docker_help "$st"; finish 2; }
  fi
  if [ -n "$DRY" ] || ! docker image inspect "$img" > /dev/null 2>&1; then
    do_step "docker pull -q $img || docker build -t $img ."
  fi
  do_step "mkdir -p .tools && echo docker > .tools/route"
  note ""
  note "${GREEN}Ready.${PLAIN} Tasks run in the image from now on; rm .tools/route goes back. Next: ./cleo.sh check"
}

docker_help() {
  note "Docker: $1. This script does not change services or groups; the commands are:"
  if [ "$OS" = macos ]; then note "  start Docker Desktop"; return; fi
  note "  sudo systemctl enable --now docker"
  note "  sudo usermod -aG docker \"\$USER\"      then log out and in"
}

only_one() {  # two setups in one folder would write over each other; the lock of a run that was stopped does not count
  local pid
  if ! mkdir "$TOOLS/lock" 2> /dev/null; then
    pid=$(cat "$TOOLS/lock/pid" 2> /dev/null)
    if [ -n "$pid" ] && ps -o args= -p "$pid" 2> /dev/null | grep -q 'cleo\.sh'; then
      note "Another ./cleo.sh setup is at work in this folder (process $pid). Wait until it is done."; finish 2
    fi
    mkdir -p "$TOOLS/lock"
  fi
  echo $$ > "$TOOLS/lock/pid"
}

fetch_tags() {  # make check compares src/ with the tag rtl-freeze; a clone with --depth 1 and a CI checkout come without tags. 0: fetched
  local tag=refs/tags/rtl-freeze depth='' url
  [ -e .git ] && ! git rev-parse -q --verify $tag > /dev/null 2>&1 || return 1
  [ "$(git rev-parse --is-shallow-repository 2> /dev/null)" != true ] || depth='--depth 1 '  # only the tagged commits, not the history
  url=$(conf repository)
  printf '\n%s$ git fetch --tags%s\n' "$BOLD" "$PLAIN"
  if [ -n "$DRY" ]; then return 0; fi
  # a fork may have no tags: then the one tag from the project
  # shellcheck disable=SC2086
  { git fetch -q $depth--tags < /dev/null && git rev-parse -q --verify $tag > /dev/null; } || git fetch -q $depth"$url" $tag:$tag < /dev/null \
    || { note "  The tags could not be fetched. Later: git fetch --tags"; return 1; }
  echo "  fetched, for the comparison of src/ with rtl-freeze"
}

setup() {  # parts to install; tells what it does, does it, checks it
  local p out rc want='' pkgs='' before tags=''
  if fetch_tags; then tags=1; fi
  if [ "$ROUTE" = other ]; then note "No native setup for ${OSNAME:-this system} on $CPU: the project's image is used."; fi
  if [ "$ROUTE" = other ] || [ "$ROUTE" = docker ]; then use_image; return 0; fi
  case $ROOT in *[[:space:]]*) note "The path of this folder has a space, which make cannot handle: $ROOT"; note "Move the folder, or use ./cleo.sh setup --docker"; finish 2 ;; esac
  echo; echo "Parts"
  for p in "$@"; do
    out=$("state_$p"); rc=$?
    if [ $rc = 0 ]; then printf '  %-12s %sthere%s     %s\n' "$p" "$GREEN" "$PLAIN" "$out"
    else printf '  %-12s %s%s%s   %s\n' "$p" "$YELLOW" "$([ $rc = 1 ] && echo 'update ' || echo 'install')" "$PLAIN" "$(describe "$p")"; echo "                         $out"; want="$want $p"; fi
  done
  if [ -z "$want" ]; then echo; note "${GREEN}Everything is there${PLAIN}$([ -n "$tags" ] && echo ", only the tags were missing" || echo ", nothing was changed"). Next: ./cleo.sh check"; return 0; fi
  if [ "$ROUTE" = image ]; then
    if [ "$want" = " python" ] && [ -x "$CLEO_VENV/bin/python3" ]; then install_python; return 0; fi
    note "The image has no${want# python}: use a system with a native setup, or the CI workflows on your fork."; finish 2
  fi
  before=$(free_gb)
  if [ -z "$DRY" ] && in_list suite "$want" && [ "$before" -lt "$(conf disk_gb)" ]; then
    note "Only $before GB are free here, setup needs $(conf disk_gb) GB."; finish 2
  fi
  for p in $want; do pkgs="$pkgs $(missing_packages "$p")"; done
  pkgs=$(echo "$pkgs" | xargs)
  if [ "$PM" = brew ] && ! have brew; then note "$(state_system)"; finish 2; fi
  # shellcheck disable=SC2086
  [ -z "$pkgs" ] || install_packages $pkgs
  if [ -z "$DRY" ]; then mkdir -p "$TOOLS"; only_one; fi
  for p in python suite hardcaml board; do if in_list "$p" "$want"; then "install_$p"; fi; done
  if [ -n "$DRY" ]; then echo; echo "Nothing was changed (--dry-run)."; return 0; fi
  rm -rf "$TOOLS/lock"
  activate
  rc=0
  echo; echo "Result"
  for p in $want; do
    if out=$("state_$p"); then printf '  %-12s %sthere%s     %s\n' "$p" "$GREEN" "$PLAIN" "$out"
    else printf '  %-12s %smissing%s   %s\n' "$p" "$RED" "$PLAIN" "$out"; rc=2; if [ "$p" = docker ]; then docker_help "$out"; fi; fi
  done
  if [ $rc = 0 ]; then note ""; note "${GREEN}Setup complete.${PLAIN} Next: ./cleo.sh check"; else note "Not complete, see above."; fi
  return $rc
}

require() {  # task, parts: go on if they are there, else offer to install them
  local task=$1 p out rc gone='' old=''
  shift
  for p in "$@"; do
    out=$("state_$p"); rc=$?
    [ $rc != 2 ] || { gone="$gone $p"; note "  $p: $out"; }
    [ $rc != 1 ] || { old="$old $p"; note "  $p: $out"; }
  done
  if [ "$ROUTE" = image ] && [ "$gone$old" = " python" ] && [ -x "$CLEO_VENV/bin/python3" ]; then YES=1 setup python; return 0; fi  # an image older than the repository
  if [ -z "$gone" ] && { [ -z "$old" ] || [ "$task" != check ]; }; then
    [ -z "$old" ] || note "  Other versions than the repository's: it goes on. ./cleo.sh setup updates them."
    return 0
  fi
  gone="${gone# }${old:+ }${old# }"
  note "${YELLOW}Setup is missing${PLAIN} for the task $task: $(echo "$gone" | xargs | sed 's/ /, /g')."
  note "Manual steps: $MANUAL. Automatic: ./cleo.sh setup$(standard_only "$gone")"
  if [ "$ROUTE" != image ] && { [ -n "$SETUP" ] || ask "Set up now?"; }; then
    # shellcheck disable=SC2086
    setup $gone || finish 2
    detect
    [ "$ROUTE" != docker ] || { stop_log; to_image; }
    return 0
  fi
  finish 2
}

standard_only() { local p; for p in $1; do in_list "$p" "$STANDARD" || { echo " $1"; return; }; done; }

in_image() {  # the same command line in the container; replaces this process
  local img opt common z=''
  img=$(conf image)
  docker_state > /dev/null || { docker_help "$(docker_state)"; exit 2; }
  docker image inspect "$img" > /dev/null 2>&1 || docker pull "$img" || exit 1
  opt=(--rm --init --user "$(id -u):$(id -g)" -w /work)
  if have getenforce && [ "$(getenforce)" = Enforcing ]; then z=:z; fi
  opt+=(-v "$ROOT:/work$z")
  if [ -f .git ]; then common=$(cd "$(git rev-parse --git-common-dir)" && pwd) && opt+=(-v "$common:$common$z"); fi  # a git worktree
  if [ -n "$TERMINAL" ]; then opt+=(-it -e "TERM=${TERM:-dumb}"); fi
  [ -z "${NO_COLOR:-}" ] || opt+=(-e NO_COLOR=1)
  echo "In the image $img: ./cleo.sh $*"
  exec docker run "${opt[@]}" "$img" ./cleo.sh "$@"
}
