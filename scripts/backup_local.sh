#!/bin/bash
# Local backup of the project with two alternating mirrors (A/B) on another disk.
# Usage (project root):  scripts/backup_local.sh /Volumes/<drive>/dfx-backups [profile]
# - refuses cloud-synced destinations, destinations inside the project, and a running harvest (open SQLite log)
# - runs `dfx verify` first and does not back up data that fail it (the previous good mirror stays untouched)
# - checks free space; copies data/, configs/, src/, tests/, scripts/, docs/ and the project files with rsync
# - restore: rsync -a <dest>/mirror_<A|B>/ <new project folder>/ ; then `uv run dfx verify --profile <profile>`
set -euo pipefail
dest="${1:?usage: scripts/backup_local.sh DESTINATION_FOLDER [profile]}"; profile="${2:-university}"
[ -f pyproject.toml ] && [ -d src/dfx ] || { echo "run this from the project root"; exit 1; }
parent="$(dirname "$dest")"; [ -d "$parent" ] || { echo "the folder $parent does not exist (is the drive connected?)"; exit 1; }
abs="$(cd "$parent" && pwd -P)/$(basename "$dest")"
case "$abs" in
  *"/Library/Mobile Documents"*|*"/Library/CloudStorage"*|*Dropbox*|*"Google Drive"*|*OneDrive*|*iCloud*|*"/Box/"*|*"/Box Sync"*)
    echo "refused: $abs looks like a cloud-synced folder"; exit 1;;
esac
here="$(pwd -P)"; case "$abs/" in "$here/"*) echo "refused: the destination is inside the project"; exit 1;; esac
for w in $(find data -name "*.sqlite-wal" -size +0 2>/dev/null); do
  echo "refused: $w is not empty - a harvest is running or did not close cleanly. Stop it (or run any dfx command once) and retry."; exit 1
done
echo "checking data integrity first (dfx verify --profile $profile) ..."
if ! uv run dfx verify --profile "$profile" > /tmp/dfx_verify_$$.txt 2>&1; then
  tail -5 /tmp/dfx_verify_$$.txt; echo "refused: integrity check failed; the existing backups were not touched"; exit 1
fi
mkdir -p "$abs"
last="$(cat "$abs/LAST_SLOT" 2>/dev/null || echo B)"; slot=$([ "$last" = A ] && echo B || echo A); target="$abs/mirror_$slot"
need_kb=$(du -sk data configs src tests scripts docs 2>/dev/null | awk '{s+=$1} END {print s}')
if [ -d "$target" ]; then need_kb=$(find data -type f -exec du -k {} + 2>/dev/null | sort -n | tail -1 | awk '{print $1}'); fi
free_kb=$(df -Pk "$abs" | awk 'NR==2 {print $4}')
if [ $((need_kb * 11 / 10)) -gt "$free_kb" ]; then echo "refused: not enough free space at $abs (need about $((need_kb/1024/1024 + 1)) GB, free $((free_kb/1024/1024)) GB)"; exit 1; fi
mkdir -p "$target"
rsync -a --delete --exclude ".venv" --exclude "__pycache__" --exclude ".pytest_cache" --exclude "*.tmp" \
  pyproject.toml uv.lock README.md .gitignore configs src tests scripts docs data "$target/"
{ echo "backup of $here"; date -u +"%Y-%m-%dT%H:%M:%SZ"; cat /tmp/dfx_verify_$$.txt | tail -3
  find "$target/data" -name "http_cache.sqlite" -exec sh -c 'printf "%s  " "$(shasum -a 256 "$1" 2>/dev/null || sha256sum "$1")"; echo' _ {} \; ; } > "$target/BACKUP_INFO.txt"
echo "$slot" > "$abs/LAST_SLOT"
echo "backup written to $target (previous mirror kept in $abs/mirror_$last)"
