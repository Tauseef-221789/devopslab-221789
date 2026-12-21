#!/usr/bin/env bash
# Runs the learning curve after feature importance, with the same memory watchdog as supervise.sh.
cd "$(dirname "$0")/.."
until grep -q 'end importance' reports/supervise.log; do sleep 10; done
N=3; LOG=reports/supervise.log
while :; do
  echo "[$(date +%T)] start learning(2) with N_JOBS=$N" >> $LOG
  N_JOBS=$N setsid "$PY" research/extra_analyses.py learning RF SMOTE pre >> reports/learning.log 2>&1 &
  pid=$!; killed=0
  while kill -0 $pid 2>/dev/null; do
    a=$(awk '/MemAvailable/ {print int($2/1024)}' /proc/meminfo)
    if [ "$a" -lt 600 ]; then echo "[$(date +%T)] memory low ($a MB), retry" >> $LOG; kill -TERM -- -$pid; sleep 5; kill -KILL -- -$pid 2>/dev/null; killed=1; break; fi
    sleep 3
  done
  wait $pid; rc=$?
  if [ $killed = 1 ] && [ $N -gt 1 ]; then N=$((N-1)); continue; fi
  echo "[$(date +%T)] end learning(2) rc=$rc" >> $LOG; break
done
