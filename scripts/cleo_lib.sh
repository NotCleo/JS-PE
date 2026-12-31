# shellcheck shell=bash disable=SC2034
# Read by cleo.sh: the machine, output, log, questions, and stopping of child jobs. Keeps to bash 3.2.
# Names in capitals that cleo.sh sets: ROOT STATE LOGDIR QUIET VERBOSE YES J

have() { command -v "$1" > /dev/null 2>&1; }

# ---- the machine
cpus() {  # CPUs this shell may use; a container's limit counts
  local n q p
  n=$(nproc 2> /dev/null || getconf _NPROCESSORS_ONLN 2> /dev/null || sysctl -n hw.ncpu 2> /dev/null || echo 1)
  if [ -r /sys/fs/cgroup/cpu.max ]; then
    read -r q p < /sys/fs/cgroup/cpu.max
    if [ "$q" != max ] && [ $((q / p)) -lt "$n" ]; then n=$((q / p)); fi
  fi
  if [ "$n" -ge 1 ]; then echo "$n"; else echo 1; fi
}

memory_mb() {  # memory in MB; a container's limit counts; 0: unknown
  local kb='' m max
  [ ! -r /proc/meminfo ] || kb=$(awk '/^MemTotal/ {print $2}' /proc/meminfo)
  if [ -n "$kb" ]; then m=$((kb / 1024)); else m=$(($(sysctl -n hw.memsize 2> /dev/null || echo 0) / 1048576)); fi
  if [ -r /sys/fs/cgroup/memory.max ]; then
    read -r max < /sys/fs/cgroup/memory.max
    if [ "$max" != max ] && [ $((max / 1048576)) -lt "$m" ]; then m=$((max / 1048576)); fi
  fi
  echo "$m"
}

gigabytes() { echo $((($1 + 512) / 1024)); }  # of MB, rounded

default_jobs() {  # a job per CPU, 1 GB of memory for each after 2 GB for the system, at most JOBS_MAX
  local n m
  n=$(cpus) m=$(memory_mb)
  if [ "$m" -gt 0 ]; then m=$(($(gigabytes "$m") - 2)); if [ $m -lt 1 ]; then m=1; fi; if [ $m -lt "$n" ]; then n=$m; fi; fi
  if [ "$n" -gt "$JOBS_MAX" ]; then n=$JOBS_MAX; fi
  echo "$n"
}

# ---- output: 3 and 4 are the terminal, 1 and 2 go through the log
colours() {
  RED='' GREEN='' YELLOW='' BOLD='' PLAIN=''
  if [ -t 1 ] && [ -z "${NO_COLOR:-}" ] && [ "${TERM:-dumb}" != dumb ]; then
    RED=$'\033[31m' GREEN=$'\033[32m' YELLOW=$'\033[33m' BOLD=$'\033[1m' PLAIN=$'\033[0m'
  fi
}

LOG='' TEE=''
start_log() {  # name of the run
  local d
  [ -z "$LOG" ] || return 0
  mkdir -p "$LOGDIR" 2> /dev/null && [ -w "$LOGDIR" ] || { echo "cannot write logs to $LOGDIR: choose a folder with --log DIR"; exit 1; }
  d=$LOGDIR/$(date +%Y%m%d-%H%M%S)-$1
  LOG=$d.log
  [ ! -e "$LOG" ] || LOG=$d-$$.log
  : > "$LOG"
  mkfifo "$STATE/out" || exit 1
  # Ctrl-C reaches this reader too: it has to stay until the last line is written
  if [ -n "$QUIET" ]; then (trap '' INT TERM HUP; exec cat >> "$LOG") < "$STATE/out" &
  else (trap '' INT TERM HUP; exec tee -a "$LOG" >&3) < "$STATE/out" & fi
  TEE=$!
  exec > "$STATE/out" 2>&1
  echo "# $(date '+%Y-%m-%d %H:%M:%S')  cleo.sh $ARGS"
}

stop_log() {
  local i
  [ -n "$TEE" ] || return 0
  exec 1>&3 2>&4
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15; do kill -0 "$TEE" 2> /dev/null || break; sleep 0.1; done
  TEE=''
  if [ -n "$BOLD" ] && [ -f "$LOG" ]; then sed $'s/\033\\[[0-9;]*m//g' "$LOG" > "$LOG.tmp" && mv "$LOG.tmp" "$LOG"; fi
}

note() {  # a line that --quiet shows too
  printf '%s\n' "$*"
  if [ -n "$QUIET" ] && [ -n "$TEE" ]; then printf '%s\n' "$*" >&3; fi
}

took() { local s=$((SECONDS - $1)); if [ $s -ge 60 ]; then echo "$((s / 60)) min $((s % 60)) s"; else echo "$s s"; fi; }

ask() {  # question: 0 = yes. Only with a terminal; Enter means yes
  local a
  [ -z "$YES" ] || return 0
  [ -n "$TERMINAL" ] || return 1
  if [ -n "$QUIET" ] && [ -n "$TEE" ]; then printf '%s [Y/n] ' "$1" >&3; else printf '%s [Y/n] ' "$1"; fi
  read -r a <&5 || return 1
  case $a in '' | y | Y | yes | Yes | YES) return 0 ;; *) return 1 ;; esac
}

# ---- child jobs: each command has its own process group, so that all of it can be stopped
CHILD=''
below() {  # every process below process $1, also those that made a group of their own
  ps -eo pid=,ppid= 2> /dev/null | awk -v root="$1" '{up[$1] = $2}
    END {do {n = 0; for (p in up) if (!(p in d) && (up[p] == root || up[p] in d)) {d[p] = 1; n++}} while (n); for (p in d) print p}'
}

stop_child() {  # TERM, five seconds to clean up, then KILL
  local all p i left
  [ -n "$CHILD" ] || return 0
  all="$CHILD $(below "$CHILD" | tr '\n' ' ')"
  kill -TERM "-$CHILD" 2> /dev/null
  for p in $all; do kill -TERM "$p" 2> /dev/null; done
  for i in 1 2 3 4 5 6 7 8 9 10 11 12 13 14 15 16 17 18 19 20 21 22 23 24 25; do
    left=''
    for p in $all; do if kill -0 "$p" 2> /dev/null; then left="$left $p"; fi; done
    [ -n "$left" ] || break
    sleep 0.2
  done
  for p in $left; do kill -KILL "$p" 2> /dev/null; done
  CHILD=''
}

await() {  # wait for process $1 to its end, also if a signal interrupts the wait
  local rc
  while :; do
    wait "$1"; rc=$?
    if [ $rc -le 128 ] || ! kill -0 "$1" 2> /dev/null; then return $rc; fi
  done
}

command_line() {  # run one command as a string
  local rc
  set -m
  bash ${VERBOSE:+-x} -o pipefail -c "$1" < /dev/null &
  CHILD=$!
  set +m
  await $CHILD; rc=$?
  CHILD=''
  return $rc
}
