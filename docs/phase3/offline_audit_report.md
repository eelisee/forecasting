# Coverage audit: offline evaluation (no request made)

Created 2026-11-20T18:37:10+00:00; configuration hash 6d552fd00c7d.

Status of criteria: **P1** = specification (Part A, A4). **P1-S** = unapproved sensitivity (Option 2); it is
reported but never decides eligibility. **P2-P5** = proposals awaiting approval. Results: `pass` / `fail` only
when the whole 95% interval is on one side of the threshold; `indeterminate` otherwise; `pending` = no local
evidence (needs the audit). Every result here is **indicative**: it rests on the dry-run sample (20 papers
per field-year) or on the dry run's population counts, not on an executed audit.

## Field verdicts

| Field | Strict P1 (specification) | P1-S (unapproved sensitivity) | Field-years without local evidence |
|---|---|---|---|
| Mathematics | pending: needs the audit's exact counts | pending: needs the audit's exact counts | 13 of 21 |
| Physics and Astronomy | pending: needs the audit's exact counts | pending: needs the audit's exact counts | 13 of 21 |
| Computer Science | pending: needs the audit's exact counts | pending: needs the audit's exact counts | 21 of 21 |

## Pooled abstract coverage (dry-run years)

A pooled population share below 70% would imply that at least one of those years is below 70% (strict P1
fails). The implication is drawn only when the whole 95% interval is below 70%.

| Field | Years | Weighted share | 95% interval | n (effective) | P(pooled share < 70%), normal approx. | Implication drawn |
|---|---|---|---|---|---|---|
| Mathematics | 2012-2019 | 0.644 | 0.550-0.728 | 160 (108.8) | 0.89 | no |
| Physics and Astronomy | 2012-2019 | 0.646 | 0.554-0.728 | 160 (111.7) | 0.88 | no |

## Field-years with local evidence

| Field | Year | Criterion | Status | Estimate | 95% interval | n (eff.) | Threshold | Result |
|---|---|---|---|---|---|---|---|---|
| Mathematics | 2012 | P1 | specification | 0.46 | 0.23-0.70 | 20 (13.40) | 0.70 | indeterminate |
| Mathematics | 2012 | P1S | sensitivity | 0.46 | 0.23-0.70 | 20 (13.40) | 0.50 | indeterminate |
| Mathematics | 2012 | P2 | proposal | 0.68 | 0.41-0.86 | 20 (13.40) | 0.70 | indeterminate |
| Mathematics | 2012 | P3 | proposal | 1,000 | - | 70,353 () | 950 | pass |
| Mathematics | 2013 | P1 | specification | 0.89 | 0.63-0.98 | 20 (13.00) | 0.70 | indeterminate |
| Mathematics | 2013 | P1S | sensitivity | 0.89 | 0.63-0.98 | 20 (13.00) | 0.50 | pass |
| Mathematics | 2013 | P2 | proposal | 0.88 | 0.61-0.97 | 20 (13.00) | 0.70 | indeterminate |
| Mathematics | 2013 | P3 | proposal | 1,000 | - | 76,292 () | 950 | pass |
| Mathematics | 2014 | P1 | specification | 0.77 | 0.50-0.92 | 20 (13.10) | 0.70 | indeterminate |
| Mathematics | 2014 | P1S | sensitivity | 0.77 | 0.50-0.92 | 20 (13.10) | 0.50 | indeterminate |
| Mathematics | 2014 | P2 | proposal | 0.83 | 0.56-0.95 | 20 (13.10) | 0.70 | indeterminate |
| Mathematics | 2014 | P3 | proposal | 1,000 | - | 77,929 () | 950 | pass |
| Mathematics | 2015 | P1 | specification | 0.56 | 0.31-0.78 | 20 (13.10) | 0.70 | indeterminate |
| Mathematics | 2015 | P1S | sensitivity | 0.56 | 0.31-0.78 | 20 (13.10) | 0.50 | indeterminate |
| Mathematics | 2015 | P2 | proposal | 0.89 | 0.63-0.97 | 20 (13.10) | 0.70 | indeterminate |
| Mathematics | 2015 | P3 | proposal | 1,000 | - | 78,505 () | 950 | pass |
| Mathematics | 2016 | P1 | specification | 0.71 | 0.44-0.88 | 20 (13.40) | 0.70 | indeterminate |
| Mathematics | 2016 | P1S | sensitivity | 0.71 | 0.44-0.88 | 20 (13.40) | 0.50 | indeterminate |
| Mathematics | 2016 | P2 | proposal | 0.86 | 0.60-0.96 | 20 (13.40) | 0.70 | indeterminate |
| Mathematics | 2016 | P3 | proposal | 1,000 | - | 79,348 () | 950 | pass |
| Mathematics | 2017 | P1 | specification | 0.61 | 0.36-0.81 | 20 (14.30) | 0.70 | indeterminate |
| Mathematics | 2017 | P1S | sensitivity | 0.61 | 0.36-0.81 | 20 (14.30) | 0.50 | indeterminate |
| Mathematics | 2017 | P2 | proposal | 0.66 | 0.40-0.84 | 20 (14.30) | 0.70 | indeterminate |
| Mathematics | 2017 | P3 | proposal | 1,000 | - | 76,432 () | 950 | pass |
| Mathematics | 2018 | P1 | specification | 0.54 | 0.30-0.76 | 20 (14.30) | 0.70 | indeterminate |
| Mathematics | 2018 | P1S | sensitivity | 0.54 | 0.30-0.76 | 20 (14.30) | 0.50 | indeterminate |
| Mathematics | 2018 | P2 | proposal | 0.75 | 0.49-0.91 | 20 (14.30) | 0.70 | indeterminate |
| Mathematics | 2018 | P3 | proposal | 1,000 | - | 77,550 () | 950 | pass |
| Mathematics | 2019 | P1 | specification | 0.61 | 0.36-0.81 | 20 (14.40) | 0.70 | indeterminate |
| Mathematics | 2019 | P1S | sensitivity | 0.61 | 0.36-0.81 | 20 (14.40) | 0.50 | indeterminate |
| Mathematics | 2019 | P2 | proposal | 0.86 | 0.61-0.96 | 20 (14.40) | 0.70 | indeterminate |
| Mathematics | 2019 | P3 | proposal | 1,000 | - | 79,383 () | 950 | pass |
| Physics and Astronomy | 2012 | P1 | specification | 0.76 | 0.50-0.91 | 20 (13.50) | 0.70 | indeterminate |
| Physics and Astronomy | 2012 | P1S | sensitivity | 0.76 | 0.50-0.91 | 20 (13.50) | 0.50 | indeterminate |
| Physics and Astronomy | 2012 | P2 | proposal | 0.65 | 0.39-0.84 | 20 (13.50) | 0.70 | indeterminate |
| Physics and Astronomy | 2012 | P3 | proposal | 1,000 | - | 138,668 () | 950 | pass |
| Physics and Astronomy | 2013 | P1 | specification | 0.53 | 0.29-0.77 | 20 (12.90) | 0.70 | indeterminate |
| Physics and Astronomy | 2013 | P1S | sensitivity | 0.53 | 0.29-0.77 | 20 (12.90) | 0.50 | indeterminate |
| Physics and Astronomy | 2013 | P2 | proposal | 0.56 | 0.30-0.78 | 20 (12.90) | 0.70 | indeterminate |
| Physics and Astronomy | 2013 | P3 | proposal | 1,000 | - | 145,885 () | 950 | pass |
| Physics and Astronomy | 2014 | P1 | specification | 0.64 | 0.38-0.84 | 20 (13.40) | 0.70 | indeterminate |
| Physics and Astronomy | 2014 | P1S | sensitivity | 0.64 | 0.38-0.84 | 20 (13.40) | 0.50 | indeterminate |
| Physics and Astronomy | 2014 | P2 | proposal | 0.61 | 0.35-0.82 | 20 (13.40) | 0.70 | indeterminate |
| Physics and Astronomy | 2014 | P3 | proposal | 1,000 | - | 144,155 () | 950 | pass |
| Physics and Astronomy | 2015 | P1 | specification | 0.80 | 0.53-0.93 | 20 (13.20) | 0.70 | indeterminate |
| Physics and Astronomy | 2015 | P1S | sensitivity | 0.80 | 0.53-0.93 | 20 (13.20) | 0.50 | pass |
| Physics and Astronomy | 2015 | P2 | proposal | 0.60 | 0.34-0.81 | 20 (13.20) | 0.70 | indeterminate |
| Physics and Astronomy | 2015 | P3 | proposal | 1,000 | - | 145,815 () | 950 | pass |
| Physics and Astronomy | 2016 | P1 | specification | 0.68 | 0.42-0.87 | 20 (13.50) | 0.70 | indeterminate |
| Physics and Astronomy | 2016 | P1S | sensitivity | 0.68 | 0.42-0.87 | 20 (13.50) | 0.50 | indeterminate |
| Physics and Astronomy | 2016 | P2 | proposal | 0.92 | 0.66-0.98 | 20 (13.50) | 0.70 | indeterminate |
| Physics and Astronomy | 2016 | P3 | proposal | 1,000 | - | 147,403 () | 950 | pass |
| Physics and Astronomy | 2017 | P1 | specification | 0.65 | 0.40-0.84 | 20 (14.60) | 0.70 | indeterminate |
| Physics and Astronomy | 2017 | P1S | sensitivity | 0.65 | 0.40-0.84 | 20 (14.60) | 0.50 | indeterminate |
| Physics and Astronomy | 2017 | P2 | proposal | 0.82 | 0.56-0.94 | 20 (14.60) | 0.70 | indeterminate |
| Physics and Astronomy | 2017 | P3 | proposal | 1,000 | - | 140,374 () | 950 | pass |
| Physics and Astronomy | 2018 | P1 | specification | 0.58 | 0.34-0.78 | 20 (15.90) | 0.70 | indeterminate |
| Physics and Astronomy | 2018 | P1S | sensitivity | 0.58 | 0.34-0.78 | 20 (15.90) | 0.50 | indeterminate |
| Physics and Astronomy | 2018 | P2 | proposal | 0.83 | 0.59-0.94 | 20 (15.90) | 0.70 | indeterminate |
| Physics and Astronomy | 2018 | P3 | proposal | 1,000 | - | 137,157 () | 950 | pass |
| Physics and Astronomy | 2019 | P1 | specification | 0.52 | 0.29-0.74 | 20 (15.70) | 0.70 | indeterminate |
| Physics and Astronomy | 2019 | P1S | sensitivity | 0.52 | 0.29-0.74 | 20 (15.70) | 0.50 | indeterminate |
| Physics and Astronomy | 2019 | P2 | proposal | 0.70 | 0.46-0.87 | 20 (15.70) | 0.70 | indeterminate |
| Physics and Astronomy | 2019 | P3 | proposal | 1,000 | - | 141,081 () | 950 | pass |

## Per period (P4 authors, P5 resolvable references)

| Field | Period | Criterion | Years with evidence | Estimate | 95% interval | Result |
|---|---|---|---|---|---|---|
| Computer Science | 2004-2008 | P4 | - |  | - | pending |
| Computer Science | 2004-2008 | P5 | - |  | - | pending |
| Computer Science | 2009-2013 | P4 | - |  | - | pending |
| Computer Science | 2009-2013 | P5 | - |  | - | pending |
| Computer Science | 2014-2018 | P4 | - |  | - | pending |
| Computer Science | 2014-2018 | P5 | - |  | - | pending |
| Computer Science | 2019-2024 | P4 | - |  | - | pending |
| Computer Science | 2019-2024 | P5 | - |  | - | pending |
| Mathematics | 2004-2008 | P4 | - |  | - | pending |
| Mathematics | 2004-2008 | P5 | - |  | - | pending |
| Mathematics | 2009-2013 | P4 | 2012,2013 | 0.98 | 0.83-1.00 | indeterminate |
| Mathematics | 2009-2013 | P5 | 2012,2013 | 0.96 | 0.93-0.98 | indeterminate |
| Mathematics | 2014-2018 | P4 | 2014,2015,2016,2017,2018 | 0.98 | 0.91-1.00 | pass |
| Mathematics | 2014-2018 | P5 | 2014,2015,2016,2017,2018 | 0.96 | 0.95-0.97 | indeterminate |
| Mathematics | 2019-2024 | P4 | 2019 | 1.00 | 0.79-1.00 | indeterminate |
| Mathematics | 2019-2024 | P5 | 2019 | 0.98 | 0.96-1.00 | pass |
| Physics and Astronomy | 2004-2008 | P4 | - |  | - | pending |
| Physics and Astronomy | 2004-2008 | P5 | - |  | - | pending |
| Physics and Astronomy | 2009-2013 | P4 | 2012,2013 | 1.00 | 0.87-1.00 | indeterminate |
| Physics and Astronomy | 2009-2013 | P5 | 2012,2013 | 0.99 | 0.98-1.00 | pass |
| Physics and Astronomy | 2014-2018 | P4 | 2014,2015,2016,2017,2018 | 1.00 | 0.95-1.00 | pass |
| Physics and Astronomy | 2014-2018 | P5 | 2014,2015,2016,2017,2018 | 0.99 | 0.98-0.99 | pass |
| Physics and Astronomy | 2019-2024 | P4 | 2019 | 0.97 | 0.75-1.00 | indeterminate |
| Physics and Astronomy | 2019-2024 | P5 | 2019 | 0.97 | 0.94-1.00 | indeterminate |

## Scenarios (not a selection)

| Scenario | Description | Rule | Verdict |
|---|---|---|---|
| S1 | Mathematics + Physics and Astronomy | strict P1 (specification) | pending the audit |
| S1 | Mathematics + Physics and Astronomy | P1-S (unapproved sensitivity) | pending the audit |
| S2 | S1 + Computer Science | strict P1 (specification) | pending the audit |
| S2 | S1 + Computer Science | P1-S (unapproved sensitivity) | pending the audit |
| S3 | S2 with fewer papers per field-year (cost fallback); coverage status as S2 | strict P1 (specification) | pending the audit |
| S3 | S2 with fewer papers per field-year (cost fallback); coverage status as S2 | P1-S (unapproved sensitivity) | pending the audit |
| other | Computer Science only, or any other field set | - | outside the specified scenarios: the owner decides; not evaluated automatically |

## Pending (needs the executed audit)

- 188 field-year x criterion results have no local evidence (all of Computer Science; 2004-2011 and 2020-2024 for Mathematics and Physics).
- The P1 range rule (at most 15 points across years) cannot be evaluated from samples of 20 per year.
- Exact population shares (A1-A4), type mix (A9), subfield coverage (A10), publishers (A11-A13), citing side
  (B), resolvability subsample (C2), cost projection (D), flow probe (E1-E3), demonstration records (G).

## Inputs

- `/sessions/rcw-01mvcbsm3u7nwmtaxby3gz4w/stage/repo/data/dryrun/normalized/targets.parquet`: sha256 b86b63d43c4a818c57e71e847849b5736c9772e5bc845d2ae85b1a6d0b4a1081
- `/sessions/rcw-01mvcbsm3u7nwmtaxby3gz4w/stage/repo/data/dryrun/normalized/target_refs.parquet`: sha256 29341631bbbf05fd154c3aab06f3220864e716c9d543681ca79610d81b108002
- `/sessions/rcw-01mvcbsm3u7nwmtaxby3gz4w/stage/repo/data/dryrun/normalized/ref_meta.parquet`: sha256 11b57ba01fc54ff0a93dfacb20bff8d38cb53c9b663b7df52714dafa8f8362ee
- `configs/profiles/audit.yaml`: sha256 51fa7ef88e5d563cd0e2a2e62d1b6afe4c18e634ca13f383771b4e9e7662bfd6
- `configs/profiles/university.yaml`: sha256 5732a7eccaa6cb44484ed1c41615f9522a0f5e722bf2686740fcaf162c4cec9b
