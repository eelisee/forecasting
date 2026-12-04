# University harvest: sequence, cost and gates (20 Nov 2026)

Nothing here has been run against OpenAlex. Costs are projections from the dry-run ledger (2,025 requests,
320 papers, 16-17 Nov 2026) at the measured calls per paper; `uv run dfx budget --profile dryrun` reproduces
the per-stage rates. The provisional $30 ceiling is **not approved**.

## Configurations (both unapproved, neither frozen)

| Profile | Origin fields | Years | Papers per field-year | Target papers | Data root |
|---|---|---|---|---|---|
| `university` (S1, specification default) | Mathematics (26), Physics and Astronomy (31) | 2004-2024 | 1,000 | 42,000 | `data/university` |
| `university_S2` (alternative) | S1 + Computer Science (17) | 2004-2024 | 1,000 | 63,000 | `data/university_S2` |

The two files differ only in `sample.origin_fields` (checked by comparing the loaded settings). Everything
else is inherited from `configs/base.yaml` and is unchanged:
- **Sampling and targets:** citation strata 0/1/5/20 with shares 10/20/30/40%; targets are all 252 subfields.
- **Harvest content:** the harvest stages; the 150 atlas texts per subfield; size years 2003-2025.
- **Exclusions:** the 320 dry-run papers (`exclude_targets_of: [dryrun]`).
- **Outcomes:** contract, horizons and sealing as specified.
- **Request settings:** 5 requests per second.

S3 (S2 with fewer papers per field-year) has no file because its sample size is undecided.

## Cost, volume and runtime

| | S1 (42,000 papers) | S2 (63,000 papers) |
|---|---|---|
| Target sampling (sample calls + one count per cell) | 590 | 885 |
| Citing works (0.272 calls per paper) | 11,419 | 17,129 |
| References (0.284 per paper) | 11,944 | 17,916 |
| Author histories (4.444 per paper) | 186,637 | 279,955 |
| Subfields, sizes, atlas texts | 553 | 553 |
| **Harvest calls** | **211,143** | **316,438** |
| **Harvest cost at $0.0001** | **$21.11** | **$31.64** |
| Coverage audit (run first; maximum) | 712 calls, $0.07 | same |
| Optional flow sampling S1200 (not approved) | +6,048 (max 9,072), +$0.60 (max $0.91) | not calculated |
| Download volume (6.96 MB per paper, 96% author histories) | about 292 GB | about 438 GB |
| Disk: compressed response cache (8.9% of download, measured) | about 26 GB | about 39 GB |
| Runtime at the measured 0.79 s per request | about 46 hours | about 70 hours |
| Days at the configured $1.00 daily limit | about 21 | about 32 |

**Maximum cost.**
- There is no per-paper distribution in the ledger, so a statistical maximum cannot be given; the spending cap is the maximum.
- If author histories need 25% more calls per paper than in the dry run (e.g. more prolific authors), S1 costs about $25.8 and S2 about $38.6.
- The run stops cleanly at the cap and resumes when it is raised.

**Difference from the earlier "$23 / 290 GB".**
- The volume agrees.
- The $23.01 included 17,000 calls for field flows and venue tables and 2,000 for the coverage audit. Both are specification estimates, not university-release stages. Flows are not approved (D6), and the audit plan now has at most 712 calls.
- Without them, S1 costs $21.11.

**Credits.**
- At the configured daily limit of $1.00, S1 takes about 21 days and needs no prepaid credit if that limit stays within the free daily allowance.
- To finish in about 2 days of running time instead, prepaid credit of about $21 (S1) or $32 (S2), plus margin, would be needed.
- The current caps are $1.00 (university profiles) and $0.00 (audit), so nothing can be spent until you raise them.

## Sequence (commands exist and were tested on mocks or the synthetic corpus)

```bash
export OPENALEX_API_KEY="..."                         # in your terminal only

# 1. Coverage audit (gate)
uv run dfx audit --plan --full                        # prints the plan and its digest; sends nothing
#    raise source.spend_limit_usd / daily_limit_usd in configs/profiles/audit.yaml (e.g. to the approved cap)
uv run dfx audit --execute --approve <plan digest>    # rerun the same command to resume after any stop
#    results: data/audit/executed/report.md, execution.json, samples.parquet, groups.parquet, requests.parquet

# 2-3. Review field-year eligibility; decide D1/D2, fields, period and sample size; pick the profile

# 4. Freeze the configuration
uv run dfx harvest --profile university --show        # prints the settings and the configuration hash
#    raise the caps in configs/profiles/university.yaml first (the hash changes when you do)

# 5-6. Harvest; after any interruption or cap stop, run the same command again (stored responses are free)
uv run dfx harvest --profile university --approve <configuration hash>

# 7. Offline rebuild (no network)
uv run dfx verify --profile university
uv run dfx build --profile university --rebuild-panel

# 8. Evaluation on the development origins (confirmation origins stay locked until G3)
uv run dfx evaluate --profile university --outcome C --horizon 1
uv run dfx evaluate --profile university --outcome C --horizon 1 --timing ex_ante
```

`dfx harvest` refuses to run:
- **without approval:** when `--approve` is not the hash of the profile as it is now;
- **without the audit:** when no completed audit exists (`data/audit/executed/execution.json` with `complete: true`);
- **on a mixed data root:** when the data root was already harvested under a different configuration (`harvest_approval.json`).

The configuration hash includes the data root's absolute path, so compute it on the machine that runs the harvest.

## Not ready (genuine blockers)

1. **Field eligibility:** D1/D2 and the field selection depend on the audit, which has not been run.
2. **Spending:** the caps must be raised deliberately; the ceiling is not approved.
3. **Memory in the offline build at full scale.**
   - The dry run has 1,919 risk-set pairs per paper, so S1 is about 80 million pairs.
   - The feature table is built in memory, about 26 GB for S1.
   - `dfx build` and `dfx evaluate` must be made to work origin by origin before the final evaluation.
   - This does not block the harvest: the stored responses are unaffected.
4. **Templated audit requests:** the audit executor does not yet send requests built from earlier responses (C2 resolvability, D authors, E2 flows, G3 demo citations). P4, P5 and the flow inputs therefore stay pending; P1, P2 and P3 do not need them.
