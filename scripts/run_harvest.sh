#!/bin/bash
# Runs the approved university harvest until it is complete, safely and unattended.
# Usage (project root, OPENALEX_API_KEY set):
#   caffeinate -i scripts/run_harvest.sh <configuration hash> /Volumes/<drive>/dfx-backups
# After every session (complete, budget stop, error) a backup is made (if a destination is given).
# - daily limit or OpenAlex budget reached: waits until 00:05 UTC and continues
# - total spending cap reached, missing approval or audit, unreported cost: stops (your decision is needed)
# - other errors (e.g. no internet for longer than the client's ~20 minutes of retries): waits 10 minutes and
#   continues; stops after 12 failures in a row
# Every restart resumes: stored responses are reused, paid requests are not repeated.
set -u
hash="${1:?usage: scripts/run_harvest.sh CONFIG_HASH [BACKUP_DESTINATION]}"; dest="${2:-}"
mkdir -p logs; log="logs/harvest_$(date -u +%Y%m%d).log"; fails=0
while true; do
  out="$(mktemp)"
  echo "=== $(date -u +%FT%TZ) harvest session starts" | tee -a "$log"
  uv run dfx harvest --profile university --approve "$hash" 2>&1 | tee -a "$log" > "$out"; code=${PIPESTATUS[0]}
  tail -3 "$out"
  if [ -n "$dest" ]; then scripts/backup_local.sh "$dest" university 2>&1 | tee -a "$log" | tail -1 || true; fi
  if [ "$code" -eq 0 ]; then echo "harvest complete" | tee -a "$log"; exit 0; fi
  if grep -q -E "Daily limit reached|API budget is used up" "$out"; then
    now=$(date -u +%s); next=$(( (now / 86400 + 1) * 86400 + 300 ))
    echo "daily budget reached: waiting until $(date -u -r $next +%FT%TZ 2>/dev/null || date -u -d @$next +%FT%TZ)" | tee -a "$log"
    sleep $((next - now)); fails=0; continue
  fi
  if grep -q -E "Spending limit reached|did not report the cost|Not approved|refusing to mix|No completed coverage audit|OPENALEX_API_KEY is not set|rejected the request" "$out"; then
    echo "stopped: this needs your decision (see the lines above and $log)" | tee -a "$log"; exit "$code"
  fi
  fails=$((fails + 1)); [ "$fails" -ge 12 ] && { echo "12 failed sessions in a row: stopped" | tee -a "$log"; exit 1; }
  echo "session ended with an error ($fails in a row): retrying in 10 minutes" | tee -a "$log"; sleep 600
done
