# Forecasting the interdisciplinary diffusion of scientific ideas (university version)

The project forecasts whether a paper reaches each of the other 251 OpenAlex subfields within h years (contact =
first eligible citation; confirmed arrival = two author-disjoint citers). It asks whether social, citation and
semantic information improve these forecasts beyond baselines. The model is described in
[docs/reports/current_model_explained.pdf](docs/reports/current_model_explained.pdf).

## Requirements

- macOS or Linux laptop, Python 3.12, [uv](https://docs.astral.sh/uv/).
- Install from the project root: `uv sync` (uses `uv.lock`).
- Environment variables (never written to files):
  - `OPENALEX_API_KEY` - only for commands that query OpenAlex (`probe`, `dryrun`, `audit --execute`, `harvest`).
  - `DFX_DATA_ROOT` - optional; another data folder than `./data` (must not be cloud-synced).
  - `DFX_OFFLINE=1` - set automatically by offline commands; any request not already in the cache is refused.

## Pipeline (run from the project root)

| Step | Command | Network |
|---|---|---|
| 0. Check the environment | `uv run dfx doctor` | offline |
| 1. Coverage audit (gate before the harvest) | `uv run dfx audit --plan --full`, then `uv run dfx audit --execute --approve <plan digest>` | **OpenAlex, paid** |
| 2. Freeze and run the harvest | `uv run dfx harvest --profile university --show`, then `caffeinate -i scripts/run_harvest.sh <hash> <backup folder>` (unattended: resumes after daily limits and outages, backs up after every session; see `docs/large_run_plan.md`) | **OpenAlex, paid** |
| 3. Integrity check | `uv run dfx verify --profile university` | offline |
| 4. Risk sets and features | `uv run dfx build --profile university --rebuild-panel` | offline |
| 5. Training, calibration, prediction, evaluation | `uv run dfx evaluate --profile university --outcome C --horizon 1` (also `--outcome A`, `--horizon 3`/`5`, `--timing ex_ante`) | offline |
| 6. Result tables | `uv run python docs/reports/dryrun_predictions/analyse.py <data root> <run C1> <run C3> <run A1> <run A3>` | offline |
| Forecast a harvested paper | `uv run python scripts/predict_new_papers.py --train <profile> --apply <profile> --origin T --horizon h` | offline |

Other commands:
- `uv run dfx budget` - cost projection from the recorded ledger;
- `uv run dfx dryrun --fixture` - end-to-end check on a synthetic corpus, offline;
- `uv run dfx probe` - query-form check, paid;
- `uv run dfx labels-v1` - frozen version-1 topic labels for robustness checks; downloads label files.

Every paid request is checked against the profile's spending caps first and recorded in the ledger. Before any
real harvest, see `docs/harvest_plan.md` (cost, sequence) and `docs/decision_register.md` (open decisions).

## Where things are

| What | Where |
|---|---|
| Active code | `src/dfx/` (package and CLI), `scripts/` (harvest runner, local backup, forecast for a harvested paper), `configs/` (profiles), `tests/` |
| Data (one folder per profile) | `data/<profile>/`: `raw/http_cache.sqlite` (responses + cost ledger), `normalized/`, `panel/`, `features/`, `runs/` (evaluation outputs) |
| Existing data | `data/dryrun` (320-paper dry run), `data/livetest` (two live tests), `data/dryrun_fixture` (synthetic) |
| Documentation and reports | `docs/` (design, decisions, harvest plan, audit and diagnostics), `docs/reports/` (model report, dry-run predictions, live-test reports) |
| Backups of replaced files | `archive/pre-*` |
| Archived code not used by the university pipeline | `archive/deferred_non_university/` (see its README); never imported |

Data, caches and the archive are excluded from version control (`.gitignore`). No remote repository is used.
