# Dry run: how to run it and what counts as success

The dry run proves that the complete pipeline works on a small real sample and measures what the full
harvest will cost. It is designed to cost about $0.10 and cannot exceed $0.50.

## 1. One-time setup on the MacBook (Apple Silicon)

1. Install `uv`, which manages Python and dependencies:
   `curl -LsSf https://astral.sh/uv/install.sh | sh` (or `brew install uv`), then open a new terminal.
2. `cd /Users/canis/forecasting-scientific-ideas`
3. `uv sync` — downloads Python 3.12 if needed and installs the pinned libraries into `.venv`.
4. Optional, not needed for the dry run: `brew install libomp && uv sync --extra gbm` prepares LightGBM
   for the later model increment. `dfx doctor` reports whether it works.

No GPU is used. Everything in this increment runs on the CPU.

## 2. Check the installation offline

```bash
uv run dfx doctor
uv run pytest
uv run dfx dryrun --fixture
```

All three must succeed before any real request is made. The fixture run uses a synthetic corpus,
needs no key, and ends with `Dry run PASSED`.

## 3. Run against OpenAlex

```bash
export OPENALEX_API_KEY="your key"     # this terminal session only
uv run dfx probe                        # optional first step: about 40 calls, well under one cent
uv run dfx dryrun
```

The run prints progress with a running total of spending. It can be interrupted and restarted at any time;
completed requests are replayed from the cache at no cost. Expected duration: a few minutes.

If it stops with "Spending limit reached" or "Daily limit reached", nothing is lost. Raise
`source.spend_limit_usd` in `configs/profiles/dryrun.yaml` (or wait for the daily reset at midnight UTC)
and run the same command again.

## 4. Success criteria

The command checks these itself and prints PASS or FAIL for each.

| Check | Passes when |
| --- | --- |
| probe | Every query form the harvest relies on works: field filter, seeded sampling, identifier lists, author filter, grouped counts, subfield list, single record |
| batched_cites | Reports whether citing works can be fetched for 100 papers per request. If not, the harvest falls back to one request per paper and the cost of that is measured |
| targets | At least 95% of the requested papers were sampled |
| citation_mapping | At most 1% of citing works cannot be mapped back to a target through their reference lists |
| reference_lookup | At least 90% of referenced works were found |
| save_reload | Every stored table reloads with its recorded row count |
| cache_resume | Repeating a finished stage makes zero new requests |
| events | Contact and confirmed-arrival events both exist; self-citations are excluded |
| risk_sets | Labelled paper-subfield-year rows exist for both outcomes and no pair has a label after leaving the risk set |
| sealing | No label uses citations dated 2023 or later |
| features | All seven blocks produce one row per pair |
| no_leakage | Features for early origins are identical when every later record is removed |
| evaluation | At least one model is scored on each outcome, on the development origins 2016–2018. Confirmation origins 2019–2021 are refused by the code until the G3 freeze record exists Every model ranks its own training rows at least as well as chance (weighted AUC ≥ 0.5) and puts at most 0.1% of its forecasts on the clipping bounds 10⁻⁷ and 1 − 10⁻⁷ |
| model_reload | The saved model reloads and reproduces its forecasts exactly |
| budget | Total spending is within the limit and every request is in the ledger |

Forecast quality is reported but is not a pass criterion: with about 320 papers the scores are too noisy to judge.

## 5. Budget measurement

`uv run dfx budget` prints, per harvest stage, the number of live requests, their cost, the megabytes
transferred and the time taken, followed by a projection for 42,000 and 84,000 target papers.

- Citing works, references and author histories are projected from the measured calls per target paper.
- Sampling, subfield sizes and the text sample follow from the university configuration by arithmetic.
- Field-flow and venue tables and the coverage audit are not exercised yet; their lines are the
  specification's estimates and are labelled as such.
- The report states for how many requests OpenAlex itself reported the cost. For the others the configured
  list price of $0.0001 is used.

## 6. Validate the frozen version-1 topic labels (optional, no API budget)

```bash
uv run dfx labels-v1 --parts 0        # downloads one 740 MB file from the OpenAlex GitHub release
```

It prints the real column names, the first rows, whether the file is sorted by work identifier, duplicate
identifiers, and how many of the dry-run works were found in that part. With one of twelve parts a match
rate near one twelfth is expected unless the files are partitioned by identifier range.
`--parts all` scans all twelve (8.9 GB).

## 7. What to send back

The two files in `data/dryrun/runs/<latest>/`: `report.json` and `budget.txt`, plus
`data/dryrun/raw/probe_report.json`. None of them contains the API key.

## Troubleshooting

| Symptom | Meaning and remedy |
| --- | --- |
| `OPENALEX_API_KEY is not set` | Run the `export` line in the same terminal window |
| `OpenAlex rejected the request (HTTP 400 ...)` | A query form is not accepted. The message names the filter. Send it back; nothing was charged for a rejected request beyond what the ledger shows |
| `Network error after 6 attempts` | Connection problem. Run the same command again later |
| `Stopped cleanly: ...` | A spending limit or the OpenAlex budget was reached. Data are kept; follow the message |
| A check prints FAIL | The run still writes `report.json`. Send it back with the terminal output |
