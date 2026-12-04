# University model: design for Phase 2 (19 November 2026)

Status labels: **Decided** = approved by the project owner on 19 Nov 2026. **Proposed** = awaiting approval.
**Built** = implemented and tested in this increment. Nothing here changes the research specification
(Phase II document); where the university release departs from it, the departure is listed in section 9 as an
amendment for the decisions log.

## 1. Scope (Decided)

- Three channels for the university model: **Social**, **Citation**, **Semantic**, plus controls and exposure.
- Deferred to the research release, kept in the specification: **Venue, Demand, Generality, Analogues**
  (section 6), embeddings, coauthor networks, two-hop links, frailty, volume and direction models, students.
- Models: B0 climatology, B1 gravity, M1 interpretable channel model, M2 boosted trees if it can be validated.
- Primary question: do Social, Citation and Semantic information improve out-of-sample prediction beyond
  controls and exposure? Answered by a channel ablation of M1 on development origins (section 5).

## 2. Feature matrix

Data abbreviations: T = targets, TR = target references with ref_meta, TA = target authors, AW = author works,
C = citing works and their topic scores, SY = subfield-year sizes, AT = atlas texts, F = sample-based flows
(not yet harvested, section 7). "t" is the origin year; the cut-off is 31 Dec of t.

| Block (prefix) | Channel, timing | Status before | Already implemented | Simplified or missing vs. A5 | University minimum | Deferred | Data | Leakage risk and guard |
|---|---|---|---|---|---|---|---|---|
| Controls (`ctl_`) | controls, ex ante | simplified | age, distance class, n refs, n authors, month | origin/target subfield terms; missingness indicators; review flag | **Built:** + origin subfield, target subfield, target field (categorical); no-abstract, no-known-reference, no-author, many-author (>50), 1-January-date indicators. Review flag not applicable: targets are articles only | — | T, TR | none: all fixed at publication |
| Exposure (`exp_`) | controls, ex ante | simplified | log works in g in year t | three-year growth of g | **Built:** + `exp_growth3` = log((1+N_g,t)/(1+N_g,t-3)) | — | SY | uses only years ≤ t; test plants year t+1 |
| Popularity (`pop_`) | controls, accumulated | simplified | citations to date and in year t; subfields reached | reached subfields by distance class | **Built:** + reached in the same field, and across domains (total kept) | — | C | citations dated ≤ t only |
| Team history (`team_`) | social, ex ante | simplified | prior works, share in g and F(g), any in g | Rao–Stirling diversity | **Built:** + `team_diversity`, Rao–Stirling with taxonomy disparity (Proposed, section 4) | flow-based disparity once F exists | TA, AW | works published before the paper's year only |
| Carriers (`car_`) | social, accumulated | planned | — | whole block | **Built:** self-citing works dated ≤ t whose primary subfield is g (count, log); any | — | C (self-citations already stored) | dated ≤ t; self-citations never enter labels |
| References (`ref_`) | citation, ex ante | simplified | share of refs in g and F(g) | flow-weighted proximity; reference diversity | **Built:** + `ref_diversity` (Rao–Stirling, taxonomy disparity). **After F is approved:** flow-weighted proximity | — | TR (+F) | references are fixed at publication; F as of t |
| Stepping stones (`step_`) | citation, accumulated | simplified | cites from F(g); soft exposure | flow from r into g times recent cites from r | unchanged now. **After F:** Σ_r flow(r→g)·cites from r up to t | — | C (+F) | dated ≤ t; F as of t |
| Lexical (`lex_`) | semantic, ex ante | simplified | TF-IDF cosine to g's centroid, rank within paper, refitted per t | English-only rule; recency-weighted centroids; prototypes; 150 texts | **Built:** English-only (non-English → empty, with indicator); missing-abstract indicator in controls. 150 texts per subfield are in the university profile already | recency weighting and prototypes (Proposed later; need a half-life and a prototype rule) | T, AT | vocabulary and centroids from texts published ≤ t |
| Venue, Demand, Generality, Analogues | own channels | planned | — | — | none | **Decided:** deferred | — | — |
| Embeddings, networks, two-hop, frailty | — | planned | — | — | none | research release | — | — |

Every block has unit tests of its values on hand-built tables, a cut-off test (a record dated after t changes
nothing) and a missing-value test (`tests/test_feature_blocks.py`).

## 3. Model hierarchy

| Model | Inputs | Form | Role |
|---|---|---|---|
| B0 climatology | age band, origin subfield, target subfield | weighted event rate, shrunk to origin-field × target-field rate, then to distance class × age band | floor |
| B1 gravity | log exposure, log citations, age, distance class (+ field-pair flow once approved) | unpenalised weighted logistic regression | reference for skill |
| M1 channel model | base = controls + exposure + popularity, with penalised target-subfield and field-pair effects; plus any subset of Social, Citation, Semantic | penalised GLM, natural-spline terms per continuous feature, logit link (the B2 fallback of the specification; cloglog not used) | interpretable; additive across channels, so the ablation is exact |
| M2 boosted trees | all features, subfields as categories | histogram gradient boosting, early stopping on the validation origin, small fixed grid | flexible benchmark; reported only if it passes the validity checks |

The base of M1 is the "controls and exposure baseline" of the main question.

## 4. Evaluation design (A7–A9, university form)

For test origin T and horizon h:
1. **Train** on origins ≤ T−h−1, **validate** on origin T−h (all labels known by T).
2. On the validation origin choose the penalty (M1), the number of trees and the grid point (M2), and fit
   the isotonic calibration map on the unsampled validation rows.
3. **Refit** on origins ≤ T−h with the chosen settings; apply the calibration map.
4. **Score** every pair at risk at origin T (full candidate set, sampling weights).

- Development test origins 2015–2018 (h = 1) and 2016–2018 (h = 3; earlier ones lack a validation origin).
  Confirmation origins 2019–2021 are refused by the code until the G3 freeze record exists (Built).
- **Non-event sampling (A4) for training rows only:** all events plus 20 non-events per paper-origin, drawn
  within distance classes, inclusion probabilities stored and multiplied into the weights. Allocation (Decided
  20 Nov): 7, 7 and 6 non-events in the same-field, same-domain and cross-domain classes, or the whole class when
  it is smaller; each sampled non-event weighs (available ÷ sampled), each event 1. Tests: exact per-cell sizes
  and weights, unbiased weighted sums over repeated sampling, weights multiplied into training rows only.
  Validation and test rows are never sampled.
- **Weights:** paper inverse-inclusion weight × non-event inverse probability, rescaled to mean 1 inside every
  fit (M1, M2, calibration). Gravity is unpenalised (C = ∞) and therefore independent of the weight scale
  (Decided 20 Nov; section 8).
- **Scores:** mean log score (primary), Brier score, skill against B0 and B1, observed/expected, calibration
  intercept and slope, top-3 and top-10 hit rates; per origin and pooled.
- **Calibration:** isotonic regression; blocks without events get a small positive rate by pooling them with a
  prior of two expected events at the block's mean forecast, then monotonicity is restored. CORP reliability
  diagrams on a log axis.
- **Uncertainty:** paper-cluster bootstrap, 200 replicates, of pooled scores and of score differences between
  models. The specification's two-way bootstrap (papers and target field × year) is reported as a later step.
- **Channel ablation:** M1 fitted for all 8 subsets of {Social, Citation, Semantic} on the same rows; for each
  channel the first-in gain, the last-in gain and the Shapley value of log-score skill over the M1 base, with
  bootstrap intervals. Contact at h = 1 and h = 3 (as A9 specifies for the university release).
- **Primary channel analysis (unchanged):** all feature blocks; contact at h = 1 and h = 3 (A9); confirmed arrival
  with all blocks is also reported, with the coupling caveat below.
- **Secondary ex-ante analysis (Decided 20 Nov):** an additional, separately labelled run (`dfx evaluate --timing
  ex_ante`) that repeats the ablation with blocks known at publication only. It never replaces the primary one.
  Reason: a confirmed arrival needs two author-disjoint citers from g; once one exists, the accumulated citation
  features see half of the outcome (soft exposure non-zero in 62 of 79 confirmed events at h = 1 in the dry run).
  The outcome definition does not change. Exact columns (enforced by `tests/test_experiment.py`):

  | Group | Included | Excluded (accumulated) |
  |---|---|---|
  | Base | `ctl_age_months`, `ctl_distance`, `ctl_n_refs`, `ctl_n_authors`, `ctl_pub_month`, `ctl_no_abstract`, `ctl_no_known_refs`, `ctl_no_authors`, `ctl_many_authors`, `ctl_date_jan1`, `exp_log_n`, `exp_growth3`; penalised effects of target subfield, origin subfield, origin-field × target-field | `pop_log_cites`, `pop_log_cites_last`, `pop_subfields_reached`, `pop_reached_same_field`, `pop_reached_cross_domain` |
  | Social | `team_log_prior_works`, `team_share_subfield`, `team_share_field`, `team_any_subfield`, `team_diversity` | `car_log_self_cites`, `car_any_self_cite` |
  | Citation | `ref_share_subfield`, `ref_share_field`, `ref_diversity` | `step_log_cites_field`, `step_soft_exposure` |
  | Semantic | `lex_similarity`, `lex_rank`, `lex_unavailable` | — |

  Models in the ex-ante run: B0 (ex-ante by construction) and the eight M1 subsets. B1 (uses citations to date)
  and M2 are not part of it. It can be run for both outcomes; for contact it is the specification's own
  ex-ante variant (A9).
- **What the dry run can and cannot do:** it is for development and debugging only (320 papers, 95 contact
  events in 2016–2018, sample excluded from the study). All channel conclusions wait for university-scale data.

## 5. Language for results

Predictive contribution = out-of-sample change in a proper score when a channel's features are added, under
the protocol above. It is not a causal effect, and descriptive associations (event rates by feature value,
correlations) are never reported as contributions.

## 6. What the deferred blocks would have contributed

The theoretical frame (A1) has four conditions: encounter, recognition, use and reason.
- **Venue** (encounter): whether g's researchers read or publish in the paper's venue. Partly proxied by
  references and lexical similarity, which correlate with venue. Its absence means hypothesis H2 can be tested
  only for the semantic and reference parts.
- **Demand** (reason): whether g's agenda is moving towards the paper's topic. No proxy in the university model.
- **Generality** (use): how transferable the contribution is (method, software, data). Paper-level; it affects
  volume more than direction. No proxy.
- **Analogues** (reference class): where similar earlier papers went. A strong predictor, but it summarises
  all channels at once, so it would blur, not sharpen, the channel comparison.

Effect on the university model: forecast skill is a lower bound on what the full specification could reach,
and the "use" and "reason" conditions are not measured. The main question (do the three channels add
predictive value beyond controls and exposure?) is fully testable without them.

## 7. Field-pair flows: revised design (Proposed, 20 Nov; pending approval — no API request, nothing implemented)

Analysis code (archived 20 Nov in `archive/deferred_non_university/`): `docs/analysis/flow_inputs.py` (measurements from the stored dry-run data and a copy of its
request ledger) and `docs/analysis/flow_simulation.py` (reliability simulation); results in the matching `.json`
files. Both are offline.

### 7.1 What is estimated

- **Sampled matrix F[g, r]** (252 × 252): for subfield g, the share of the distinct works referenced by a random
  sample of g's articles that lie in subfield r ("g draws on r"). It is a **sample-based estimate** for the
  period of the sampled works, not a population count. A grouped query counts distinct referenced works in the
  union of 100 sampled works, so a reference shared by two sampled works counts once. Within one subfield of
  the dry run this affected 1.1% of reference links for about 16 works; it will be larger for 100 works. Every
  group has exactly 100 works, so the measure stays comparable across subfields.
- **Free origin flows C[o, g]**: the share of the citations received by the sampled papers of origin subfield o
  that come from g, dated up to t, weighted, leave-one-paper-out. Computed from the harvest; no extra request.

Uses once approved: gravity gets log C̃[o(p), g]; References gets `ref_flow_proximity` = cos(p's reference
profile, F̃[g, ·]); Stepping stones gets `step_flow` = log(1 + Σ_r cites of p from r up to t × F̃[g, r]).

### 7.2 Exact number of requests

Per cell (subfield g, period) with N sampled works:
- ⌈N/100⌉ seeded sample calls (`sample` ≤ 100 per call);
- plus ⌈N/100⌉ grouped queries (`cited_by` with at most 100 identifiers), each 1 page if the referenced works
  span at most 200 subfields and 2 pages otherwise.

Measured in the dry-run ledger: a grouped query with 250 groups took exactly 2 pages (200 + 50), and the API
ended the paging itself, so a query with at most 200 groups takes 1 call. 100 works of a whole field referenced
91–95 distinct subfields in the dry run, so 1 page is expected and 2 is the upper bound.

The design I proposed yesterday: 252 × 4 periods × 100 works = 1,008 sample calls + 1,008 grouped queries =
**2,016 calls** (upper bound 3,024 if every query needed 2 pages). The "≈2,500" of 19 Nov was 1,008 + 1,008 × 1.5,
with 1.5 pages per query assumed rather than measured.

A consequence: 25 or 50 works per cell cost as much as 100, so a smaller design has to use fewer cells
(periods), not fewer works.

### 7.3 Inputs measured on the dry-run data

| Quantity | Value | Use |
|---|---|---|
| References with known subfield per work (works with references) | mean 32.6; E[m²]/E[m] = 49.4 | effective size |
| Works without any reference | 14.1% unweighted, 25.9% weighted | sample only works with references if the filter is accepted |
| Design effect within one subfield (linearised ratio estimator over works) | ≈ 10 for shares ≥ 5%; 6–7 for 1–5%; 1–3 below 1% | 10 is the main case, conservative for small shares |
| Design effect within a whole field | ≈ 30 for large shares | includes differences between subfields; relevant to the prior, not to sampling |
| Reference mass in cells with share ≥ 1.7% | 88% (subfield profiles, about 16 works each: concentration overstated); 84% (field profiles, about 140 works: concentration understated) | bracket |
| Mean class masses of a subfield's references | own subfield 63%, same field 13%, same domain 18%, other domains 6% | simulation world |
| Unequal-weight factor (Kish) for the free flows | 1.21 over citation links | free flows |

The 12–19 design effect quoted on 19 Nov was measured on whole fields. It therefore contained between-subfield
differences, and it overstated the noise of small shares.

### 7.4 What the "88% of reference mass" was, and why it is not enough

It was computed from the dry-run reference lists of 17 origin subfields: for each, the share s of its references
in each subfield r; 88% of all reference links lie in cells with s ≥ 1.7%. 1.7% was the share at which the relative
standard error falls below 30% for 300 pooled works under a uniform design effect of 15, ignoring works without
references. This is an aggregate, and it rests on mathematics and physics papers used as stand-ins for all 252
rows. It says nothing about any individual pair. Sections 7.5–7.7 replace it with per-pair and per-feature
reliability from a simulation.

### 7.5 Effective sample size and per-pair reliability

Effective number of independent references in a cell: n_eff = N × (1 − p₀) × 32.6 / deff, where p₀ is the share
of works without references (0 if they are filtered out). For N = 400 with the filter and deff = 10: n_eff ≈ 1,300.

The relative standard error of a share s is √((1 − s) / (n_eff · s)), before shrinkage.

**Simulation.** A synthetic 252 × 252 truth is calibrated so that profiles drawn from 16 works reproduce the dry-run
statistics:
- distinct subfields per profile: 22.7 simulated against 26.6 observed;
- mass in shares ≥ 5%: 0.80 against 0.80.

The separate field-level check gives 111 against 106.5 distinct subfields, and 0.78 against 0.70 for the mass in
shares ≥ 5%. The simulated world is somewhat more concentrated than reality, so the mass-coverage figures below
are slightly optimistic.

Works are drawn Dirichlet-multinomially around the truth, with design effect 3, 10 or 20. There are 4 replicates
per scenario. The results are reproducible run to run. Monte Carlo noise is about ±0.01 on the correlations
(seen before the inputs were sorted).

Relative root-mean-square error of individual pairs, after shrinkage, deff = 10 (M = works pooled per subfield):

| True share of the pair | Pairs per row (synthetic world) | M = 200 | M = 400 | M = 800 |
|---|---|---|---|---|
| ≥ 5% | 2.3 | 0.07 | 0.06 | 0.04 |
| 1.7–5% | 3.6 | 0.21 | 0.15 | 0.10 |
| 0.5–1.7% | 8.5 | 0.35 | 0.26 | 0.19 |
| 0.1–0.5% | 25 | 0.64 | 0.49 | 0.37 |
| < 0.1% | 212 | ≈ 1 (prior-dominated) | ≈ 1 | 0.90 |
| Pairs per row with error < 30% | | 14 | 20 | 29 |
| Reference mass in those pairs | | 86% | 90% | 93% |

So individual pairs are reliable only down to shares of about 0.5–1% (8–15 pairs per row at M = 400). The great
majority of pairs, about 210 of 251 per row, are low-volume and are estimated mainly from the prior. That is
acceptable only because the features below weight pairs by their size.

### 7.6 Reliability of the features the flows feed

Median within-paper rank correlation between the feature computed from true flows and from estimated (shrunk)
flows, across the 252 target subfields of each of the 275 dry-run papers with references. This is what matters
for direction: which subfields rank high for a paper.

| Pooled works M | deff 3 (proximity / stepping stones) | deff 10 | deff 20 |
|---|---|---|---|
| 100 | 0.83 / 0.79 | 0.75 / 0.72 | 0.70 / 0.66 |
| 200 | 0.88 / 0.86 | 0.82 / 0.79 | 0.76 / 0.72 |
| 300 | 0.91 / 0.89 | 0.83 / 0.80 | 0.79 / 0.76 |
| 400 | 0.92 / 0.90 | 0.86 / 0.83 | 0.81 / 0.78 |
| 800 | 0.95 / 0.94 | 0.90 / 0.89 | 0.86 / 0.83 |
| 1,200 | 0.96 / 0.95 | 0.92 / 0.91 | 0.88 / 0.86 |

Shrinkage mainly removes the exact zeros of raw estimates. It raises the correlation of log feature values across
all pairs from about 0.70 to 0.79–0.96; within-paper ranks improve slightly.

### 7.7 Shrinkage (empirical Bayes), including low-volume and unobserved pairs

1. **Effective counts:** ñ_gr = n_gr / d̂. d̂ is estimated from the data: with N ≥ 200 each cell has several
   independent groups of 100 works, whose variation gives the design effect by share band, at no extra cost.
2. **Structured prior** for row g:
   - own-subfield share = the pooled mean own share;
   - the rest spread like the pooled off-diagonal profile of the other subfields of g's field (leave-g-out, their
     own cells excluded), mixed with 50 pseudo-references of the global off-diagonal profile, so that no prior
     share is zero.
3. **Strength α**, in effective references, is chosen by held-out likelihood: fit on some groups, score the others,
   grid 10–3,000. The simulation chose 30–300.
4. **Posterior mean** F̃[g, r] = (ñ_gr + α π_gr) / (ñ_g + α). An unobserved pair gets α π_gr / (ñ_g + α) > 0. A
   low-volume pair stays close to its prior.
5. **Per pair:** the posterior SD √(F̃(1 − F̃) / (ñ_g + α + 1)) and a flag "prior-dominated" when ñ_gr < α π_gr. Both
   are stored. Field-level 26 × 26 flows are reported by aggregation.

### 7.8 Requirement and designs compared

**Proposed requirement** (a judgement, for you to approve), for both flow features:
- **R1:** median within-paper rank correlation ≥ 0.80 at every origin that is trained, validated or tested on
  (2012–2021) under deff 10, and ≥ 0.75 under deff 20.
- **R2:** at least 85% of reference mass in pairs with relative error < 30%.

Reason: measurement error attenuates the measured contribution of the citation channel. At 0.8 about two thirds
of the within-paper variation of the feature is signal; below that, the flow refinement adds little to the exactly
measured citation features already in the model.

| Design | Cells | Calls (upper bound) | Cost | Pooled works at origins 2012–14 / 2015–17 / 2018–19 / 2020–21 | R1 at weakest origin (deff 10; deff 20) | R2 | Verdict |
|---|---|---|---|---|---|---|---|
| S200: one window 2008–2011, 200 works | 252 | 1,008 (1,512) | $0.10 | 200 everywhere | 0.82 / 0.79; 0.76 / 0.72 | 86% | fails narrowly |
| A (19 Nov): 4 periods × 100 | 1,008 | 2,016 (3,024) | $0.20 | 100 / 200 / 300 / 400 | 0.75 / 0.72; 0.70 / 0.66 | 81% at early origins | fails |
| **S400: one window 2008–2011, 400 works** | 252 | **2,016 (3,024)** | **$0.20** | 400 everywhere | **0.86 / 0.83; 0.81 / 0.78** | **90%** | **passes; smallest that does** |
| B: 4 periods × 200 | 1,008 | 4,032 (6,048) | $0.40 | 200 / 400 / 600 / 800 | 0.82 / 0.79; 0.76 / 0.72 early | 86% early | fails early, passes from 2015 |
| S800: one window, 800 works | 252 | 4,032 (6,048) | $0.40 | 800 everywhere | 0.90 / 0.89; 0.86 / 0.83 | 93% | passes with margin |
| C: 4 periods × 400 | 1,008 | 8,064 (12,096) | $0.81 | 400 / 800 / 1,200 / 1,600 | 0.86 / 0.83; 0.81 / 0.78 early | 90% | passes; time-varying |

S400's margin over R1 is 0.03 at deff 10 and 0.03 at deff 20, larger than the simulation noise of about ±0.01.

All designs are far below the 17,000 of the specification and fit inside one free daily dollar.

**Recommendation: S400.** Sample 400 articles with at least one reference, published 2008–2011, from each of the
252 subfields, and pool them into one flow table used at every origin.
- **Cost:** it meets R1 and R2 at the same cost as yesterday's design A, which does not.
- **No look-ahead:** every citing work predates the first origin (2012).
- **Comparability across origins:** precision is the same at every origin. In the time-varying designs precision
  rises with the origin year, which would mix measurement quality into any trend across origins.
- **Deff and α from the data:** the four groups of 100 per subfield provide the replicates.

Costs of the recommendation:
- **Staleness:** flows describe 2008–2011 citing behaviour, so later origins (2018–2021, and the 2017–2018
  demonstration) use older flows. This hits fast-moving areas such as AI hardest.
- **Optional check:** a second window, 2015–2017 with 400 works (+2,016 calls), would measure drift. It is not
  needed for the university version.

Conditions fixed in advance:
1. If OpenAlex refuses the `referenced_works_count:>0` filter, sample 500 works without it (2,520 calls), so that
   about 400 have references.
2. If it refuses `cited_by` with 100 identifiers in a grouped query, there is no flow sampling. Only the free
   C[o, g] is used, and References and Stepping stones keep their current form.
3. A subfield with fewer than 400 eligible works in 2008–2011 is taken whole, and its row relies more on the prior.

### 7.9 Precision of the free origin flows C[o, g]

The dry run had 407 eligible citations per origin subfield on average. The university sample has 131 times as
many papers, and from 2004. At a mid-range origin (2016) roughly 15,000–25,000 citations per origin subfield are
dated up to t. With a clustering design effect of 3–5 for mid shares (measured 3–4.5 for 1–5%) and the unequal-
weight factor 1.21, the relative standard error is about 0.15–0.2 for a 1% share and 0.4–0.5 for 0.1%. Early origins
(2012) have fewer citations. These are approximations; the audit sample will refine them.

### 7.10 Limitations of this analysis

- The truth world is synthetic (class masses, size elasticity, lognormal heterogeneity) and somewhat more
  concentrated than the dry-run profiles.
- The Dirichlet-multinomial model has one design effect for all shares, whereas the measured one falls for small
  shares; the deff 3 and 20 rows bracket this.
- Drift between periods is not simulated.
- The feature weights come from mathematics and physics papers only.

## 8. Gravity weights (Decided 20 Nov: C = ∞ applied)

`LogisticRegression` minimises Σ wᵢ ℓᵢ + ‖β‖² / (2C), so multiplying all weights by c is the same as
multiplying C by c. Measured on the stored dry-run features (training origins ≤ 2015, forecasts for 2016, no
outcome scored):

| Version | Change in forecasts against the current gravity |
|---|---|
| Current (raw weights, mean about 5,400, C = 1) | — |
| Explicitly unpenalised (C = ∞), any weight scale | at most 0.006% (contact), 0.003% (confirmed) |
| Weights rescaled to mean 1, C = 1 | up to 26% for single rows; mean forecast 1.7% lower; coefficients change by up to 0.06 |

With raw weights the penalty is negligible, so the current gravity is in effect the unpenalised weighted
maximum-likelihood fit, which does not depend on the weight scale. Rescaling to mean 1 would **not** be
harmless. For rare events the data term is small (about 50 weighted events here), so the fixed penalty becomes
a real ridge shrinkage. That would turn the baseline into a different, penalised model.

Conclusion: no normalisation is needed for a fair comparison, and normalising alone would be wrong. M1 and M2
need mean-1 weights because their penalties are tuned. Gravity is a fixed, unpenalised baseline.

**Change approved and applied on 20 Nov 2026** (regression test `test_gravity_is_unpenalised_and_independent_of_the_weight_scale`; on the stored dry-run data forecasts changed by at most 0.006%). In `Gravity.fit`:
`LogisticRegression(max_iter=500)` → `LogisticRegression(C=np.inf, max_iter=2000)`. Expected effect: forecasts
change by less than 0.006% on the dry-run data. Gravity stays identical however the weights are scaled,
including after non-event sampling.

## 9. University-version amendments (not changes to the research specification)

Decided:
1. Venue, Demand, Generality, Analogues deferred to the research release (19 Nov).
2. Channel ablation on M1 (additive GLM) instead of M1.5; both are additive across channels, so contributions are
   exact. M1.5 stays in the research specification (20 Nov).
3. Logit link for all horizons, the specification's own fallback in B2 (20 Nov).
4. Paper-cluster bootstrap as the initial uncertainty procedure; the two-way bootstrap of A9 later (20 Nov).
5. Rao–Stirling diversity with taxonomy disparity as a temporary approximation until sampled flows exist (20 Nov).
6. Non-event sampling allocation 7 / 7 / 6 across distance classes (20 Nov).
7. Gravity unpenalised (C = ∞) (20 Nov).
8. Secondary ex-ante channel ablation, in addition to the primary analysis (20 Nov; columns in section 4).

Proposed, pending:
9. Field-pair flows by design S400 (section 7).
