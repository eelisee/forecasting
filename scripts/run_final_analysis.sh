#!/bin/bash
# Final offline analysis of the S1 harvest (no network, no cost). Run from the project root:
#   caffeinate -i scripts/run_final_analysis.sh
# Order: verify -> build features (per origin year) -> evaluations (most important first) -> summaries.
# Each step logs to logs/final_<step>.log; a failed step is reported and the next one still runs.
set -u
mkdir -p logs reports/final/results
step() { name="$1"; shift; echo "=== $(date -u +%FT%TZ) $name" | tee -a logs/final_progress.log
         if "$@" > "logs/final_$name.log" 2>&1; then echo "    ok" | tee -a logs/final_progress.log
         else echo "    FAILED (see logs/final_$name.log)" | tee -a logs/final_progress.log; fi; }
step verify  uv run dfx verify --profile university
step build   uv run dfx build --profile university --rebuild-panel
step C1      uv run dfx evaluate --profile university --outcome C --horizon 1
step A1      uv run dfx evaluate --profile university --outcome A --horizon 1
step summaries1 uv run python scripts/final_summaries.py
step C3      uv run dfx evaluate --profile university --outcome C --horizon 3
step A3      uv run dfx evaluate --profile university --outcome A --horizon 3
step C1x     uv run dfx evaluate --profile university --outcome C --horizon 1 --timing ex_ante
step A1x     uv run dfx evaluate --profile university --outcome A --horizon 1 --timing ex_ante
step C5      uv run dfx evaluate --profile university --outcome C --horizon 5
step A5      uv run dfx evaluate --profile university --outcome A --horizon 5
step summaries2 uv run python scripts/final_summaries.py
echo "=== $(date -u +%FT%TZ) ALL DONE" | tee -a logs/final_progress.log
