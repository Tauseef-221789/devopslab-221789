#!/usr/bin/env bash
# Crash-safe driver for all experiments. Runs detached; every stage is checkpointed, so a restart resumes.
# A memory watchdog stops the current step if available memory falls below MIN_MB and restarts it with one
# worker fewer, so the machine never runs out of memory. Log: reports/supervise.log
set -u
cd "$(dirname "$0")/.."
PY="${PY:-python}"
N="${N_JOBS:-4}"
MIN_MB="${MIN_MB:-600}"
LOG=reports/supervise.log
log() { echo "[$(date +%T)] $*" >> "$LOG"; }

run_step() {  # run_step <name> <command...>; retried with fewer workers on memory pressure
  local name="$1"; shift
  case " ${SKIP:-} " in *" $name "*) log "skip $name"; return 0;; esac
  while :; do
    log "start $name with N_JOBS=$N"
    N_JOBS=$N setsid "$@" >> "reports/${name}.log" 2>&1 &
    local pid=$! killed=0
    while kill -0 "$pid" 2>/dev/null; do
      avail=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
      if [ "$avail" -lt "$MIN_MB" ]; then
        log "memory low (${avail} MB) during $name: stopping and retrying with fewer workers"
        kill -TERM -- -"$pid" 2>/dev/null; sleep 5; kill -KILL -- -"$pid" 2>/dev/null; killed=1; break
      fi
      sleep 3
    done
    wait "$pid" 2>/dev/null; rc=$?
    if [ "$killed" = 1 ]; then
      [ "$N" -gt 1 ] && N=$((N - 1)); sleep 5; continue
    fi
    log "end $name rc=$rc"
    return $rc
  done
}

export SVC_ROWS=5000
run_step stage2 $PY research/run_stages.py stage2 || exit 1
unset SVC_ROWS
run_step analyze2 $PY research/analyze.py stage2 || exit 1
run_step stage3 $PY research/run_stages.py stage3 || exit 1
run_step stage4 $PY research/run_stages.py stage4 || exit 1
run_step analyze_all $PY research/analyze.py all || exit 1
# final model for the learning curve and importance: primary Stage 3 config if it passed the rule, else Stage 2 selection
read -r M S K < <($PY - <<'EOF'
import json
s3 = json.load(open("reports/stage3_improvement.json"))
win = [t for t in s3["tests"] if t["better_by_rule"]]
if win:
    best = max(win, key=lambda t: t["mean_diff"])
    m, s, tag = best["config"].split("/")
    print(m, s, "hist" if tag == "H" else "pre3")
else:
    sel = s3["stage2_selected"]; print(sel["model"], sel["sampler"], "pre")
EOF
)
log "final model: $M $S $K"
echo "$M $S $K" > reports/final_model.txt
N=$(( N < 3 ? N : 3 ))
run_step learning $PY research/extra_analyses.py learning "$M" "$S" "$K"
run_step importance $PY research/extra_analyses.py importance "$M" "$S" "$K"
N=1
run_step knn_diag $PY research/knn_diagnostic.py
log ALL_DONE
