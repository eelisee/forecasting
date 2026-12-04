# Capped live pipeline test - plan (not yet executed)

**Status:** prepared and rehearsed on the synthetic corpus. No request has been sent.

**Why it was not run here:** the assistant's Linux machine has no OpenAlex key. The key must never be pasted into the chat or stored. The test therefore has to run in your own terminal, where the key is set.

## Paper

**W2350348863**, "Global Convergence of a New Spectral PRP Conjugate Gradient Method" (2013).

- **Scope:** article; primary topic in the Mathematics subfield Numerical Analysis (2612), as recorded in the dry-run atlas data.
- **Selection rule (outcome-blind):** first in SHA-256 order of the work id, among 47 local candidates that meet all of:
  - a Mathematics subfield;
  - published 2012–2014, so it can be forecast at the development origins;
  - an abstract present (atlas texts are drawn with `has_abstract:true`);
  - not one of the 320 dry-run papers.
- **Why one paper:** one paper exercises every stage. Its references and citations were not known locally, so they are part of what the test measures.
- **Scope safeguard:** the harvest stops before storing anything if OpenAlex classifies the paper outside Mathematics or Physics, or as a non-article, or outside 2004–2024. The scope is never changed.

## AlphaFold (Jumper et al., Nature 2021, DOI 10.1038/s41586-021-03819-2)

- **Not a test paper.** There is no local record of it, and as a 2021 structural-biology paper it is not expected to be in Mathematics or Physics. That expectation is not verified.
- **What the report script checks:** with `--alphafold`, it makes ONE free single-record lookup through the same capped client and states whether the record is in scope.
- **If it is out of scope**, it stays a possible separate demonstration and is never used as a harvest paper.

## Requests (estimated from the dry-run ledger; exact numbers depend on the paper's metadata)

| Stage | Expected | Upper estimate | Basis |
|---|---|---|---|
| Probe (query forms) | 19 | 19 | dry-run ledger |
| Subfields | 3 | 3 | fixed |
| Target record (`ids.openalex:W2350348863`) | 1 | 1 | fixed |
| Citing works | 1 | 3 | one page per 200 citers |
| Reference metadata | 1 | 3 | 100 references per request |
| Author histories (first five + last) | 5 | 30 | dry run: 4.4 per paper |
| Subfield sizes 2003–2025 | 46 | 46 | budget formula |
| Atlas texts (150 per subfield) | 504 | 600 | budget formula |
| **Total** | **about 580 ($0.058)** | **about 705 ($0.071)** | $0.0001 per list call |
| AlphaFold lookup | 1 (free) | 1 | single record |

- **Cap:** $0.25 cumulative and $0.25 daily (`configs/profiles/livetest.yaml`). That is below your $1.00 limit and above the upper estimate.
- **Enforcement:** the client checks the cap before every paid request. The run stops cleanly if it is reached, and does not continue on its own.
- **Runtime:** expected about 5–10 minutes.

## Commands (project root, in a terminal where OPENALEX_API_KEY is set)

```bash
uv run dfx harvest --profile livetest --show | tail -1        # configuration hash
uv run dfx harvest --profile livetest --approve <hash>        # the test (stops at the $0.25 cap)
uv run dfx harvest --profile livetest --approve <hash>        # resume check: must say "Live requests this run: 0"
uv run python archive/deferred_non_university/scripts/live_test_report.py --alphafold         # measured report + offline reload + AlphaFold lookup
uv run dfx build --profile dryrun                             # offline: dry-run features for the next step
uv run python scripts/predict_new_papers.py --train dryrun --apply livetest --origin 2018 --horizon 1
```

The report is written to `docs/reports/live_test_report.md`. It covers:
- requests and cost by stage, with the cost the API reported;
- MB downloaded and runtime;
- rows per table and resolved references;
- duplicate paid requests and requests sent by the rerun;
- the offline rebuild with the network refused, and the integrity check.

The same scripts were rehearsed end to end on the synthetic corpus. In that rehearsal:
- 74 requests, no duplicates;
- the rerun sent 0 requests;
- the offline rebuild worked and the integrity check passed;
- the forecast script produced a ranked list.
