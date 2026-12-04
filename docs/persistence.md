# Persistence safeguards (status 20 Nov 2026)

| Safeguard | Status | Evidence |
|---|---|---|
| Paid responses are cached and never paid twice; spending caps; clean stop and resume after a budget stop | implemented and tested (before this session) | `tests/test_client.py`, `tests/test_pipeline.py` |
| Offline mode: `DFX_OFFLINE=1` serves the cache and refuses any other request; build and evaluate run with the network switched off | implemented and tested (before this session) | `tests/test_offline.py` |
| Atomic table writes (temporary file, then rename) | implemented (before); the manifest is now also written atomically | `store.write_table` |
| **Checksums:** every table written from now on records its SHA-256 in its manifest; `verify_table` detects a changed file | **new, tested** | `tests/test_persistence.py` |
| **No silent reuse of a stale panel:** the panel records the checksums of the normalized tables and the data contract it was built from; `dfx build` rebuilds it (and says so) when either changed, and warns when reusing a panel that has no record | **new, tested** | `test_a_stale_panel_is_rebuilt_and_never_silently_reused` |
| **Run provenance:** `run.json` records the feature table and its SHA-256, a SHA-256 of the package source, the feature-set id, and the Python, polars, NumPy, scikit-learn and SciPy versions (besides the configuration hash, as before) | **new, tested** | `test_every_run_records_its_inputs_and_code` |
| **`dfx verify`:** read-only integrity check of a data root (table checksums; SQLite cache with `PRAGMA integrity_check`, opened immutable) | **new, tested** | `test_verify_reports_tables_and_the_cache_and_flags_damage` |
| **Local backup script:** `scripts/backup_local.sh DESTINATION` (refuses cloud-synced and in-project destinations, refuses while the cache has an unclosed write-ahead log, writes a dated archive and appends its SHA-256) | **new; exercised in the staging copy** (backup, refusals, restore of the normalized tables compared byte for byte); not run on your Mac | this file |
| Checkpoint/resume of the harvest | implemented and tested before (resume after budget stop); not re-examined | `tests/test_pipeline.py` |
| Local Git | not created (see below) | |

## Checks run on your real dry-run data (read-only)

`DFX_DATA_ROOT=<project>/data dfx verify --profile dryrun` on 20 Nov 2026:

- **Response cache:** integrity check `ok` (2 tables, 200 MB).
- **Tables:** 17 tables report "no checksum recorded", because they were written before checksums existed. They get checksums the next time they are written (`dfx build --rebuild-panel` for the panel and the features).
- **Folder unchanged:** the file names, sizes and modification times of `data/` were the same before and after the check.

## Reproducibility of a rebuild

The dry-run feature table was rebuilt twice from the same panel (staging copy):

- **Values:** identical up to 2.2e-16, in one column (`team_diversity`, a floating-point sum).
- **Row order and file bytes:** both differ between the builds.
- **Effect on results:** none from the row order, because non-event sampling sorts rows before drawing (`sampling.sample_nonevents`). Checksums therefore record what a run used; they are not a test that two builds are identical.

## Backups (recommendation)

- **Where:** keep `data/` on the Mac and on one external drive with `scripts/backup_local.sh /Volumes/<drive>/dfx-backups`.
  - Run it after every harvest step and before any change to the pipeline.
  - Time Machine to a local drive is a reasonable second copy.
  - Cloud-synced folders are refused by the script, in line with the project rules.
- **Why the cache matters most:** the SQLite response cache is the only artefact that costs money to recreate. Every other table can be rebuilt from it offline.

## Local Git (not created)

Git cannot be used safely from the assistant's side of the connection: it deletes its own lock files, and file deletion is not permitted in the folder. A dry run with a separate Git directory listed the files a first commit would take:

- **Included:** code, configs, docs, tests, `pyproject.toml`, `uv.lock`, `README.md`, `.gitignore`, `.env.example` (placeholder text only), `.python-version`.
- **Excluded by `.gitignore`:** `data/`, `archive/`, `.venv/`, caches.
- **Secret scan:** no API-key pattern found in the files to be committed.
- **Change:** `.Rhistory` (empty) and `.Rproj.user/` are now ignored as personal tool files.

To create the repository, in Terminal:

```bash
cd /Users/canis/forecasting-scientific-ideas
git init
git add -A
git status --short          # check: nothing under data/ or archive/, no .env
git commit -m "University release baseline: pipeline, offline audit plan, development diagnostics"
```

No remote is configured; do not add one (project rule).
