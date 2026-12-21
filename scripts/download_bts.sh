#!/usr/bin/env bash
# Download the BTS "Reporting Carrier On-Time Performance (1987-present)" monthly files used by this study:
# January, April, July and October of 2018-2022 (20 files, ~29 MB each). Resumable; 4 files in parallel.
set -u
OUT="${1:-data/raw}"; mkdir -p "$OUT"; export OUT
BASE="https://transtats.bts.gov/PREZIP/On_Time_Reporting_Carrier_On_Time_Performance_1987_present"; export BASE
one() {
  ym="$1"; f="$OUT/${ym}.zip"
  [ -f "$f.ok" ] && return 0
  for attempt in $(seq 1 40); do
    if curl -sS -L -C - --max-time 900 -o "$f" "${BASE}_${ym}.zip" && unzip -tq "$f" >/dev/null 2>&1; then
      touch "$f.ok"; echo "ok $ym $(stat -c %s "$f")"; return 0
    fi
    if [ -f "$f" ] && unzip -tq "$f" >/dev/null 2>&1; then touch "$f.ok"; echo "ok $ym"; return 0; fi
    sleep 5
  done
  echo "FAILED $ym"
}
export -f one
for y in 2018 2019 2020 2021 2022; do for m in 1 4 7 10; do echo "${y}_${m}"; done; done | xargs -P 4 -I{} bash -c 'one {}'
echo DONE
