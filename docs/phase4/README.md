# Phase 4: development diagnostics on the dry-run data (20 Nov 2026)

**Status: development diagnostics only. These are not research findings.** The data are the stored dry run
(320 sampled papers; Mathematics and Physics; test origins 2016-2018; 12-97 events per origin). Nothing here
was preregistered as an analysis, no confirmation origin was touched (guard in force), and no request was made.
The numbers are useful for checking the code and finding failure modes; they say little about the channels.

## Reproduce

```bash
# from the project root; writes /tmp/dev_<tag>.json and run folders /tmp/dev_<tag>/
uv run python archive/deferred_non_university/docs/phase4/dev_diagnostics.py C 1 all 20 C1        # contact, h=1
uv run python archive/deferred_non_university/docs/phase4/dev_diagnostics.py C 3 all 20 C3        # contact, h=3
uv run python archive/deferred_non_university/docs/phase4/dev_diagnostics.py A 1 all 20 A1        # confirmed arrival, h=1
uv run python archive/deferred_non_university/docs/phase4/dev_diagnostics.py A 1 ex_ante 20 A1x   # confirmed arrival, ex-ante secondary analysis
# the same four with the tag suffix _clamp run the labelled sensitivity D10 (see below)
uv run python archive/deferred_non_university/docs/phase4/collect_tables.py /tmp                   # writes pooled_skill.csv, per_origin.csv, ablation.csv here
```

Each run: rolling origin (train <= T-h-1, validate T-h, refit <= T-h, score T), non-events sampled 7/7/6 per
paper and origin, isotonic calibration, 200 paper-cluster bootstrap replicates. 15-30 s per run.

## What was checked in the Phase 2 implementation

| Item | Result | Evidence |
|---|---|---|
| Gravity baseline unpenalised (C = inf) | present and tested | `models.py` `Gravity.fit`; `test_gravity_is_unpenalised_and_independent_of_the_weight_scale` |
| 7/7/6 non-event sampling with exact weights | tested | `tests/test_sampling_calibration.py` (quotas, exact per-cell probabilities, unbiased weighted sums) |
| Confirmation-origin guard (PD-1 Option A) | tested | `tests/test_confirmation_guard.py` (7 tests) |
| Rolling-origin integrity | asserted in `experiment.split` at every run | label windows end at or before T |
| Full test suite | 71 passed after the two changes below; 75 after the Phase 5 persistence tests (folder, 20 Nov) | `uv run pytest` |

## Two implementation problems found and what was done

1. **Bug, fixed (does not change the design).** The boosted-tree model (M2) crashed on contact h=3: a feature
   never observed in the training rows (`exp_growth3`, which is undefined for origins up to 2013 in the dry run)
   makes scikit-learn's binning fail. Such a column now is left out of that fit and recorded (`dropped`); it
   carries no information for a tree, so no prediction changes. Regression test
   `test_boosted_trees_tolerates_a_feature_never_observed_in_training` fails on the old code and passes now.
2. **Extrapolation problem, not fixed in the specification (decision D10).** In confirmed arrival, h=1, T=2018,
   one 96-author paper (largest author count in training: 23) received forecasts up to q = 0.985 from M1 with
   the social channel: the restricted cubic spline for `ctl_n_authors` is linear beyond its outer knot without
   limit, and at 96 authors it adds about +12.6 to the logit. That paper alone accounts for 84% of the expected
   events of `m1[social]` at that origin (O/E 0.09 raw, 0.15 calibrated). The flag `ctl_many_authors` (> 50
   authors, data contract A4), meant for such papers, is constant in the training rows and so gets no weight.
   The specification is unchanged; a labelled option `ChannelGLM(clamp=True)` (inputs limited to the training
   range, curve constant beyond it) was added with a test, and every run was repeated with it as a
   sensitivity.

## Results (pooled over 2016-2018, calibrated forecasts; log-score skill against B0 with 95% paper-bootstrap interval)

| Model | Contact h=1 | Contact h=3 | Confirmed h=1 | Confirmed h=1, ex ante |
|---|---|---|---|---|
| B1 gravity | 0.083 (0.054-0.115) | 0.140 (0.106-0.178) | 0.091 (0.053-0.131) | not part of it |
| M1 base (controls + exposure) | 0.061 (0.030-0.095) | 0.092 (0.051-0.144) | 0.086 (0.038-0.127) | 0.036 (-0.001-0.065) |
| M1 all three channels | **0.230** (0.176-0.288) | **0.275** (0.210-0.331) | 0.406 (0.167-0.550) | 0.175 (-0.080-0.337) |
| M1 citation + semantic | 0.189 (0.131-0.248) | 0.216 (0.149-0.281) | **0.495** (0.415-0.563) | **0.231** (0.129-0.324) |
| M2 boosted trees | 0.165 (0.099-0.224) | 0.137 (0.070-0.208) | 0.091 (-0.006-0.181) | not part of it |
| *Sensitivity D10, M1 all three, clamped* | 0.230 (0.175-0.288) | 0.231 (0.148-0.294) | 0.500 (0.423-0.584) | 0.286 (0.209-0.370) |
| *Sensitivity D10, M1 social only, clamped* | 0.194 (0.142-0.253) | 0.181 (0.109-0.257) | 0.246 (0.159-0.334) | 0.187 (0.106-0.267) |

Full tables: `pooled_skill.csv` (all eleven models, raw and calibrated, skill against B0 and B1),
`per_origin.csv` (log score, O/E, calibration slope, share of forecasts at the bounds per origin),
`ablation.csv` (first-in, last-in and Shapley gains per channel).

## What the diagnostics show (development level)

- **The pipeline runs end to end** for both outcomes, both horizons and the ex-ante secondary analysis, with
  no warnings, and the confirmation guard stays in force.
- **Contact h=1 is stable:**
  - every M1 channel subset beats B0 and B1;
  - the extrapolation choice makes no difference.
- **The confirmed-arrival and h=3 results are fragile.**
  - Under the specification:
    - the social channel's Shapley gain for confirmed arrival is negative (-0.093, -0.511 to 0.117);
    - the full model's interval is wide;
    - both are because of the single paper above.
  - With clamping:
    - the social gain is positive (0.065, 0.004 to 0.138);
    - the full model's interval is narrow.
  - For contact h=3, clamping lowers the full model (0.275 to 0.231), so it does not improve every result.
  - Channel attributions in this sample depend on one paper; they must not be read as evidence about the channels.
- **Calibration (calibrated forecasts, per origin):**
  - B0 observed-over-expected varies from 0.29 to 1.47 between origins (contact h=3: 0.29, 1.30, 0.91), and every model varies about as much;
  - with 12-97 events per origin this is year-to-year variation that cannot be separated from miscalibration here;
  - M1 calibration slopes are 0.88-1.08 for contact h=1;
  - they fall to 0.74-0.82 at some contact h=3 origins, and to 0.65-0.79 for every social-containing subset at confirmed arrival 2018 (the paper above);
  - M2 at h=3 has slopes of 0.60-0.81, i.e. too extreme.
- **The ex-ante analysis behaves as intended:**
  - the accumulated blocks carry much of the confirmed-arrival signal;
  - citation + semantic drops from 0.495 to 0.231 without them.

## Recommendation: smallest defensible university model

This is a recommendation for review, not a change.

- **Models:** keep the specified hierarchy, B0, B1 and M1 with the 8-subset channel ablation, as the primary analysis.
- **M2:**
  - keep M2 as the flexible comparison;
  - it adds nothing at the dry-run size and is worse calibrated at h=3.
- **Outcomes and horizons:**
  - report contact h=1 as the headline;
  - report confirmed arrival and h=3 with their intervals.
- **Before the real run:**
  - decide D10, the extrapolation of continuous controls;
  - the issue will be more frequent in Physics and Astronomy, where large-collaboration papers are common;
  - OpenAlex also lists at most 100 authors per work in list responses, so `n_authors = 100` may be a truncated count.
