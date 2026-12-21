#!/usr/bin/env bash
# Run the experimental stages in order (each is checkpointed and can be resumed). From the repository root.
set -euo pipefail
PY="${PY:-python}"
while pgrep -f 'run_stages.py stage1' >/dev/null; do sleep 30; done
$PY research/run_stages.py stage1 2>&1 | tee -a reports/stage1_run.log
$PY research/run_stages.py stage2 2>&1 | tee -a reports/stage2_run.log
$PY research/analyze.py stage2 2>&1 | tee reports/stage2_analysis.log
$PY research/run_stages.py stage3 2>&1 | tee -a reports/stage3_run.log
$PY research/run_stages.py stage4 2>&1 | tee -a reports/stage4_run.log
$PY research/analyze.py all 2>&1 | tee reports/analysis.log
echo ALL_STAGES_DONE
