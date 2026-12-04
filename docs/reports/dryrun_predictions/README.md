# Dry-run predictions of the current model (20 Nov 2026)

**Development predictions on the 320-paper dry run. Not findings and not evidence of general performance.** With
54–243 events per run, every number below is unstable (see `docs/phase4/README.md`).

## How they were made

- **Command:** `uv run dfx evaluate --profile dryrun --outcome {C,A} --horizon {1,3}`, offline.
- **Inputs:** the stored dry-run features, built from the unchanged panel.
- **Where the runs are:** the four new runs were copied to `data/dryrun/runs/devpred_20261120_{C1,C3,A1,A3}`. Earlier runs are untouched.
- **Tables:** `analyse.py` produced the tables in this folder.
- **Forecasts reported:** M1 with all three channels, calibrated.

**h = 5 cannot be produced.** `--horizon 5` skips every test origin, because it would need training origins up to 2011 or 2012, and the dry run starts at 2012. Labels are sealed from 2023.

## Counts

| Run | Papers | Paper × origin | Forecasts (paper, subfield, origin) | Observed events | Sum of forecasts (unweighted) |
|---|---|---|---|---|---|
| Contact h=1 (primary outcome) | 280 | 720 | 180,484 | 95 | 60.4 |
| Contact h=3 | 280 | 720 | 180,484 | 243 | 162.6 |
| Confirmed arrival h=1 | 280 | 720 | 180,596 | 54 | 72.2 |
| Confirmed arrival h=3 | 280 | 720 | 180,596 | 148 | 172.5 |

- **Why 280 papers, not 320:** 40 papers were published in 2019, after the last test origin (2018).
- **Why about 250 forecasts per paper:** every paper gets one forecast per subfield it has not yet reached at that origin.

## Distribution of the forecasts (contact h=1)

| Statistic | Value |
|---|---|
| Median | 0.00006 |
| 90th percentile | 0.00047 |
| 99th percentile | 0.0036 |
| 99.9th percentile | 0.033 |
| Maximum | 0.47 |
| Forecasts above 0.01 | 0.28% |
| Forecasts above 0.1 | 0.02% |

- **Calibration by decile** (`calibration_bins_C1.csv`): the top decile holds 73 of the 95 events. Its mean forecast is 0.0025 against an observed rate of 0.0040. The ninth decile: 0.00033 against 0.00066.
- **Over 2017–2018 the model forecast too few events.** Weighted observed/expected per origin is 0.90, 1.41 and 1.49 for 2016–2018.

## Ranking: is the observed destination among the paper's top forecasts? (about 250 candidates)

| Run | Events in the paper's top 3 | In the top 10 | Median rank |
|---|---|---|---|
| Contact h=1 | 47 of 95 | 57 | 4 |
| Contact h=3 | 107 of 243 | 142 | 6 |
| Confirmed h=1 | 44 of 54 | 51 | 1 |
| Confirmed h=3 | 100 of 148 | 124 | 2 |

## Scores (log-score skill against B0, 95% paper-bootstrap interval; calibrated)

| Model | Contact h=1 | Contact h=3 | Confirmed h=1 | Confirmed h=3 |
|---|---|---|---|---|
| B1 gravity | 0.083 (0.054–0.115) | 0.140 (0.106–0.178) | 0.091 (0.053–0.131) | 0.141 (0.095–0.180) |
| M1 base | 0.061 (0.030–0.095) | 0.092 (0.051–0.144) | 0.086 (0.038–0.127) | 0.100 (0.039–0.161) |
| **M1 all channels** | **0.230 (0.176–0.288)** | **0.275 (0.210–0.331)** | **0.406 (0.167–0.550)** | **0.326 (0.094–0.463)** |
| M2 boosted | 0.165 (0.099–0.224) | 0.137 (0.070–0.208) | 0.091 (−0.006–0.181) | 0.192 (0.116–0.265) |

Every model and channel subset is listed in `pooled_scores_all_runs.csv`.

- **Why the confirmed-arrival skill is high:** part of it comes from accumulated citation features that already see half of the event (section 2 of the model report).
- **Why its intervals are wide:** largely one 96-author paper (decision D10).

## Destination fields (contact h=1; derived, not a model output)

The field probability is computed as 1 − ∏(1 − q) over the field's subfields, which assumes independent events.
Expected and observed counts are summed over paper × origin, unweighted:

| Field | Expected | Observed |
|---|---|---|
| Mathematics | 8.1 | 16 |
| Engineering | 7.6 | 15 |
| Physics and Astronomy | 7.3 | 12 |
| Medicine | 6.0 | 6 |
| Computer Science | 3.9 | 9 |
| Social Sciences | 3.8 | 4 |
| Materials Science | 3.4 | 8 |

Per paper, the derived field-level values are in `field_level_derived.parquet`.

## Individual examples (contact h=1, origin 2018, i.e. contact during 2019)

Six papers were chosen outcome-blind: by a hash of the paper id, the first three with an event and the first three without.

| Paper (OpenAlex W / DOI) | Origin field / subfield | Top-3 forecast destinations (q) | Observed in 2019 |
|---|---|---|---|
| W2128634127 / 10.1093/imammb/dqt024 | Mathematics / Modeling and Simulation | Applied Mathematics 0.0048; Numerical Analysis 0.0040; Computational Mechanics 0.0039 | Applied Mathematics (rank 1); Plant Science (rank 40, q 0.00054) |
| W2000496005 / 10.1088/0022-3727/47/48/485102 | Physics / Acoustics and Ultrasonics | Atomic and Molecular Physics, and Optics 0.0155; Electrical and Electronic Engineering 0.0051; Mechanics of Materials 0.0044 | Mechanics of Materials (rank 3) |
| W2756342381 / 10.1017/s1431927617012570 | Physics / Atomic and Molecular Physics | Molecular Biology 0.0380; Biophysics 0.0351; Cell Biology 0.0201 | Biophysics (rank 2) |
| W4246348091 / 10.1088/0264-9381/29/8/085009 | Physics / Nuclear and High Energy Physics | Astronomy and Astrophysics 0.1224; Atomic and Molecular Physics, and Optics 0.0026; Condensed Matter Physics 0.0013 | none |
| W2542608964 / 10.1038/srep45664 | Physics / Condensed Matter Physics | Materials Chemistry 0.0038; Electronic, Optical and Magnetic Materials 0.0036; Nuclear and High Energy Physics 0.0035 | none |
| W2516698885 / no DOI | Physics / Astronomy and Astrophysics | Visual Arts and Performing Arts 0.0049; Museology 0.0023; Literature and Literary Theory 0.0006 | none |

The last row shows implausible top destinations for an astronomy record. It is kept here as found; its cause has not been investigated.
All top-3 lists (every paper and origin, all four runs) are in `top3_per_paper_origin.csv`.

## A new paper

The model forecasts only papers whose data is stored.

- **What a new paper needs:** its references, its authors' earlier works and its citations to date. A new paper must therefore be harvested (for example with the live-test profile) and built.
- **The script:** `scripts/predict_new_papers.py` then trains M1 on the dry run exactly as in the evaluation and forecasts the new paper.
- **Status:** rehearsed on the synthetic corpus only; it has not yet been used on a real paper.
