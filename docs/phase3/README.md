# Phase 3 package: coverage audit (offline), 20 Nov 2026

**No audit has been executed. No OpenAlex request has been made.** Everything here is either a plan or an
evaluation of evidence that already existed locally (the dry-run sample of 320 papers and the population counts
its harvest recorded). Results are indicative.

## Contents

| File | What it is | How it was produced |
|---|---|---|
| `offline_audit_report.md` | Offline evaluation: field verdicts, pooled abstract coverage, every field-year with local evidence, P4/P5 by period, scenarios, pending items | `uv run dfx audit --offline` |
| `field_year.csv`, `field_period.csv`, `pooled.csv` | The same results, machine-readable (estimate, 95% interval, effective n, threshold, criterion status, evidence source) | same |
| `request_plan.txt`, `plan_requests.csv` | Every planned request with group, field, year, kind, expected and maximum calls, cache status, dependencies, parameters | `uv run dfx audit --plan --full` |
| `../decision_register.md` | Open decisions with defaults and consequences | written by hand |

Reproduce (offline, sends nothing):

```bash
uv run dfx audit --plan --full      # writes data/audit/plan/
uv run dfx audit --offline          # writes data/audit/offline/
uv run pytest tests/test_audit.py   # 10 tests, incl. no network access in plan mode
```

## Results in brief (indicative)

| Criterion (status) | Mathematics | Physics and Astronomy | Computer Science |
|---|---|---|---|
| P1 abstracts >= 70% every year, range <= 15 points (**specification**) | pending; every 2012-2019 year indeterminate; pooled 2012-2019 0.644 (95% 0.550-0.728), P(pooled < 70%) ~0.89 | pending; pooled 0.646 (0.554-0.728), P ~0.88 | pending (no data) |
| P1-S exclude below 50% (**unapproved sensitivity**, never decides) | pending; 2013 passes, 7 years indeterminate | pending; 2015 passes, 7 years indeterminate | pending |
| P2 references >= 70% (**proposal**) | indeterminate 2012-2019 | indeterminate | pending |
| P3 achievable draw >= 950 (**proposal**) | **pass** 2012-2019 (exact counts, 70k-79k articles per year) | **pass** 2012-2019 (137k-147k per year) | pending |
| P4 authors >= 95% (**proposal**, soft) | pass 2014-2018; indeterminate where few years observed | pass 2014-2018 | pending |
| P5 resolvable references >= 95% (**proposal**, soft) | pass 2019; indeterminate elsewhere (0.96, interval touches 0.95) | pass 2009-2013 and 2014-2018 | pending |
| 2004-2011 and 2020-2024 | pending | pending | pending |

**Field selection (not made):** every specified scenario (S1, S2, S3) is "pending the audit" under both the
strict rule and the sensitivity rule. The likely outcome under the strict rule is that Mathematics and Physics
fail P1 (probability about 0.9 for the pooled years alone), which would leave the specified design without its
default fields; see D1 and D2 in the decision register. Nothing in the code switches fields or rules.

**Correction to the reply of 20 Nov (clarification round):** the pooled margin "±4.6 points" quoted there was one
standard error, not a 95% margin; the correct 95% interval is about ±9 points, and the probability that pooled
coverage is below 70% is about 0.89, not about 0.99.

## Request plan (not executed)

| Category | Expected calls | Maximum calls | Expected cost | Maximum cost | Download (expected) |
|---|---|---|---|---|---|
| Query probes F1-F6 | 6 | 6 | $0.0006 | $0.0006 | < 0.1 MB |
| Audit requests A-E (incl. optional C2: 48) | 656 | 702 | $0.0656 | $0.0702 | about 131 MB |
| Free single-record lookups G1 | 3 | 3 | $0 | $0 | about 0.05 MB |
| Paid demonstration requests G2-G3 | 4 | 4 | $0.0004 | $0.0004 | about 0.2 MB |
| **Total paid** | **666** (618 without C2) | **712** (664 without C2) | **$0.0666** | **$0.0712** | **about 131 MB** |

Unit price $0.0001 per list or grouped call (OpenAlex, November 2026); single-record lookups free. Configured
cap of the audit data root: **$0.00** (so an executor would stop before the first paid request). Proposed cap
$0.15: **not approved**. Kilobytes per call are measured in the dry-run ledger where marked `measured`, assumed
otherwise (`plan_requests.csv`, column `kb_basis`).

Plan-mode safety, tested (`tests/test_audit.py`): with sockets and the HTTP client sabotaged and an API key set,
`dfx audit --plan --full` completes, prints and writes the plan, and the key appears nowhere. The cache is opened
read-only; cached requests are recognised with the client's own key function and not charged. `--execute` is
refused.

## Field-pair flows (unchanged recommendation from the clarification, labelled by evidence)

- **From actual data (dry run):**
  - references per work: 32.6;
  - the observed design-effect pattern by share band;
  - class masses;
  - each paper's citation profile: the median paper receives 78% of its citations from its own subfield and is cited from 2 subfields.
- **From simulation calibrated to those data:**
  - S400 and S800 do not meet R1;
  - S1200 (6,048 calls, at most 9,072, about $0.60) is the smallest design that does.
- **Feasible without new flow sampling:** yes. The citation channel already has exact features (reference shares, citations from the target's field, soft exposure). Flow-weighted refinements are additions, not requirements of the university minimum.
- **Open (not evaluated):** the stepping-stone feature is dominated by the own-subfield column, which harvested citations measure directly. A design using them for that column might need far less sampling. This needs its own analysis before it could be proposed.
