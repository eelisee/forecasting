---
title: "The current forecasting model, as implemented"
subtitle: "Forecasting the interdisciplinary diffusion of scientific ideas — state of the code on 20 November 2026"
geometry: margin=2.2cm
fontsize: 10.5pt
---

**Scope of this report.** It describes what the code in `src/dfx/` does today, checked against the source
files and the configuration (`configs/base.yaml`, `configs/profiles/`). Planned but unbuilt parts are named as
such in section 12. Nothing here is a research finding: the only data so far is a 320-paper dry run.

# 1. Research objective and prediction task

The question is whether three kinds of information — **social** (who wrote the paper and where they have worked
before), **citation** (what the paper cites and who has cited it so far) and **semantic** (what the paper's text
is about) — improve out-of-sample forecasts of *where* a paper's ideas travel, beyond a base model that knows only
the paper's age, size of the destination area and similar controls.

The prediction task is a set of yes/no forecasts. For a paper *p*, a destination subfield *g* (one of the
252 OpenAlex subfields) and an origin year *t* (the moment of the forecast), the model gives the probability that
*p* reaches *g* within *h* years after *t*. One forecast is made for every subfield the paper has not yet reached.

*Illustrative example.* A 2014 mathematics paper, seen at the end of 2016, has not yet been cited from "Statistical and
Nonlinear Physics". The model gives, say, q = 0.004 that it is cited from there in 2017 (h = 1). Repeated for the
roughly 250 subfields not yet reached, this gives the paper's forecast profile.

# 2. Outcomes

| Outcome | Definition (as implemented in `panel.py`) | Role |
|---|---|---|
| **Contact (C)** | The first *eligible* citing work that carries subfield *g* among its topics with confidence ≥ 0.9 | Primary channel analysis at h = 1 and h = 3 |
| **Confirmed arrival (A)** | The earliest date at which **two author-disjoint** eligible citing works have *g* as their primary subfield | Also reported (with the caveat below) |

- **Eligible citation:**
  - the citing work is an article, review or preprint;
  - it is dated on or after the paper;
  - it shares no author with the paper. Self-citations are never outcomes; they are used as a feature.
- **Label for origin t and horizon h:** 1 if the event date falls in years t+1 … t+h; 0 if it does not; and **missing** if the label window reaches into sealed or unobserved years.
  - Sealed: citations dated 2023 or later (`sealed_from_year: 2023`).
  - Unobserved: after 2025.
- **Caveat on confirmed arrival:** once one of the two citers exists, the accumulated citation features already see half of the event. Hence the separately labelled *ex-ante* secondary analysis (section 8).

# 3. Units: origin papers, destination subfields, horizons

| Element | Current definition |
|---|---|
| Origin papers | OpenAlex records of type *article* whose primary topic lies in an origin field. Default fields: Mathematics (26), Physics and Astronomy (31); Computer Science (17) is only a candidate (scenario S2, unapproved) |
| Publication years | University profile: 2004–2024. Dry run: 2012–2019 |
| Origin years | Yearly forecasts from 2012 (`first_origin_year`), while the paper is at most 96 months old (`age_cap_months`) |
| Destination subfields | The other 251 OpenAlex subfields: the paper's own primary subfield is excluded (`panel.build_pairs`), and a subfield already reached is not at risk (corrected 20 Nov after the live test) |
| Horizons | 1, 3 and 5 years are built as labels. Evaluation runs h = 1 and h = 3. h = 5 cannot be evaluated on the dry run (section 8) |
| Distance class | 0 = same field as the origin, 1 = same domain, 2 = other domain |

# 4. Data sources, inclusion and exclusion

All data comes from OpenAlex through one client (`sources/openalex.py`). The client:

- caches every response on disk (SQLite);
- records each request with its cost in a ledger;
- checks the spending caps before every paid request;
- reads the API key only from the environment.

The harvest stages (`harvest.py`) are:

| Stage | What is retrieved |
|---|---|
| `subfields` | The OpenAlex subfield/field/domain list |
| `targets` | A seeded random sample per origin field × publication year × citation stratum. Strata: 0, 1–4, 5–19, 20+ citations, with shares 10/20/30/40%. Each paper gets a weight of 1 / inclusion probability |
| `citers` | All works citing each target, with dates, types, topics and authors |
| `refs` | Metadata (year, subfield) of each target's references |
| `author_histories` | Earlier works of the first five authors and the last author |
| `sizes` | Works per subfield and year (2003–2025) |
| `atlas_text` | 150 texts per subfield, for the text features |

- **Exclusions:**
  - the 320 dry-run papers never enter the university sample (`exclude_targets_of: [dryrun]`; list in `configs/exclusions/`);
  - non-article targets;
  - ineligible citations (above);
  - non-English texts, for the text features only.
- **Missing metadata** is kept and flagged:
  - no abstract;
  - no known references;
  - no authors;
  - more than 50 authors.
- **The dry run:** 320 papers (Mathematics and Physics, 20 per field-year, 2012–2019); 2,025 requests; $0.20. It gives 614,126 (paper, subfield, origin) rows.

# 5. Feature groups

Each row (paper, subfield, origin year) gets 35 feature columns in eight blocks. A block's *timing* says whether
it is known at publication (ex ante) or accumulates after it (only information dated up to *t* is used).

| Block | Channel | Timing | What it measures |
|---|---|---|---|
| Controls (`ctl_`) | base | ex ante | Paper age, distance class, references and authors (counts), month, missing-data flags, origin and destination subfield |
| Exposure (`exp_`) | base | ex ante | Size of the destination subfield (log works) and its 3-year growth |
| Popularity (`pop_`) | base | accumulated | Citations to date, last year's citations, number of subfields and fields already reached |
| References (`ref_`) | citation | ex ante | Share of the paper's references in *g* and in *g*'s field; diversity of the reference list |
| Stepping stones (`step_`) | citation | accumulated | Citations to date from *g*'s field; "soft exposure" through topic weights |
| Team history (`team_`) | social | ex ante | Earlier works of the team; share in *g* and *g*'s field; any work in *g*; diversity of the team's subfields |
| Carriers (`car_`) | social | accumulated | The authors' own later works in *g* (self-citations dated up to *t*) |
| Lexical (`lex_`) | semantic | ex ante | TF-IDF cosine similarity between the paper's title + abstract and each subfield's texts; rank among subfields |

*Illustrative example (made-up values).* For the 2014 mathematics paper and *g* = "Statistical and Nonlinear Physics":

- `ref_share_subfield` = 0.08 (3 of 37 references are in *g*);
- `team_any_subfield` = 1 (one author published there before);
- `lex_rank` = 12 (*g* is the 12th most similar subfield by text).

# 6. Model architecture

There is **no "M0"** in the code. The models are two baselines (B0, B1) and two models (M1, M2):

| Model | What it is | Role |
|---|---|---|
| **B0** climatology | Event rate by age band × origin subfield × destination subfield, shrunk towards the field-pair rate and then the distance-class rate (strength chosen on validation from 0.5/2/8) | The "no information about the paper" reference |
| **B1** gravity | Unpenalised logistic regression on destination size, citations to date, age and distance class | A simple, strong baseline |
| **M1** channel model | Penalised logistic regression on the controls plus any subset of the three channels. Continuous inputs enter as restricted cubic splines (5 knots); missing values get indicator columns; destination subfield, origin subfield and field pair as penalised categories. Penalty chosen on validation from C = 0.01/0.1/1 | **The model of the study.** Fitted on all eight channel subsets for the ablation |
| **M2** boosted trees | Histogram gradient boosting on all feature columns, subfields as categories; number of trees by early stopping on validation | Flexible comparison: does a non-linear model find more? |

# 7. From inputs to probabilities

For each row M1 computes a sum:

- a constant;
- one term per control;
- one term per included channel.

The logistic function turns the sum into a probability q between 0 and 1. Because the sum is additive, the code can split each forecast exactly into the part due to each channel (`ChannelGLM.contributions`). Probabilities are then **calibrated** (section 8).

```
OpenAlex ─► cache + ledger ─► normalized tables ─► events + risk sets ─► 35 features per (paper, subfield, t)
                                                                              │
             forecast q for each subfield not yet reached ◄── calibration ◄── B0 / B1 / M1 (8 subsets) / M2
```

- **Unit of the forecast:** the model forecasts **subfields, one at a time**.
- **No field-level output:** it has no output for "the probability of reaching the field Chemistry". Such a number can be derived, but only by assuming that the subfield events are independent (section 12).
- **Typical values:** most probabilities are tiny. Contact events occur in about 1 in 2,000 rows at h = 1.

# 8. Chronological training, validation, calibration and testing

For a test origin *T* and horizon *h* (`experiment.run`):

1. **Train** on origins up to *T* − *h* − 1. All events are kept; for each paper and origin, 20 non-events are sampled (7 same field, 7 same domain, 6 other domain). The weights correct for the sampling exactly.
2. **Validate** on origin *T* − *h*. This chooses the penalty, the B0 shrinkage and the number of trees, and fits the calibration map: isotonic regression, shrunk towards the observed/expected ratio.
3. **Refit** on origins up to *T* − *h* with the chosen settings.
4. **Score** origin *T*, every row, and apply the calibration map.

The code asserts that no training or validation label window ends after *T*.

- **Development test origins:** 2015–2018 (university profile); 2016–2018 (dry run).
- **Confirmation origins 2019–2021:** refused by the code until a model-freeze record exists (decision PD-1).
- **h = 5 on the dry run:** needs training origins up to *T* − 6, and labels exist only to origin 2017. That would mean training on 2011 or earlier, but the dry run starts at 2012.

**Secondary ex-ante analysis.** `--timing ex_ante` repeats the M1 ablation using only blocks known at
publication. It never replaces the primary analysis.

# 9. Uncertainty and calibration

- **Uncertainty:** paper-cluster bootstrap (200 resamples of papers, keeping all of a paper's rows together). It gives 95% intervals for every pooled score and skill, and for each channel's ablation gain.
- **Channel gains:** first-in (channel added to the base), last-in (added to the other two) and the Shapley average over all orders.
- **Calibration:**
  - the observed/expected ratio per origin;
  - the calibration line, intercept and slope (1 = well calibrated);
  - a reliability table by forecast bins;
  - the share of forecasts at the numerical bounds.

# 10. Baselines and metrics

| Metric | Use |
|---|---|
| **Mean log score** (lower is better) | Primary score |
| **Skill** against B0 and B1: 1 − log score(model) / log score(baseline) | Main comparison; 0.20 means 20% lower log loss |
| Brier score | Secondary |
| Observed/expected, calibration slope | Calibration |
| Top-3 hit rate | Whether an event subfield is among a paper's three highest forecasts |

# 11. Known limitations and unresolved decisions

- **The dry run is not evidence.** With 12–97 events per test origin, the channel results are unstable (development diagnostics, `docs/phase4/README.md`).
- **Extrapolation (D10).** The splines continue linearly beyond the training data. One 96-author paper got q = 0.985. A labelled `clamp` option exists but is not the specification.
- **Memory at full scale.** About 80 million rows for the university sample; the feature table is built in memory (about 26 GB). It must be built origin by origin before the final evaluation.
- **Field eligibility.** The abstract-coverage criterion (P1) is likely to fail for the default fields (dry-run estimate 64%, P ≈ 0.89 below 70%). Decisions D1/D2 are open; the coverage audit has not been run.
- **Not built:**
  - field-pair flow features (D6, not approved);
  - Computer Science as an origin field (not evaluated);
  - a command that forecasts a new, unharvested paper (section 12).
- **Open decisions:** `docs/decision_register.md` (D1–D11).

# 12. Tested versus planned

| Component | Status |
|---|---|
| Harvest stages, cache, spending caps, resume after a stop, offline rebuild | Implemented; tested on mocks and the synthetic corpus; real use only in the dry run (16–17 Nov) |
| Coverage audit plan and executor (`dfx audit --plan`, `--execute --approve`) | Implemented; tested on a mocked API only; never run for real |
| Approved university harvest (`dfx harvest --approve`) | Implemented; tested on the synthetic corpus only |
| Events, risk sets, 35 features, B0/B1/M1/M2, rolling origin, calibration, bootstrap, ablation, ex-ante analysis | Implemented and tested; run on dry-run data only |
| Checksums, `dfx verify`, run provenance, backup script | Implemented and tested |
| Forecasts for a new paper without harvesting it | **Not implemented.** Features need the paper's references, authors' histories and citations from the stored tables, so a new paper must first be harvested |
| Field-level probabilities | Not implemented (derivable under an independence assumption) |
| Flow features, CS scenario, embeddings or graph models | Not implemented |
