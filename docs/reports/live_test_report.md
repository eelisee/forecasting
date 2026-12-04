# Live pipeline test - measured results

Generated 2026-11-20T23:11:58+00:00 by `scripts/live_test_report.py` (configuration c53d9840490b, cap $0.25). All numbers are measured from the ledger and the stored tables.

- Requests: 594 (592 paid); cost $0.0592 (reported by the API for 592); downloaded 156.2 MB
- First and last request: 2026-11-20T23:05:23+00:00 - 2026-11-20T23:11:59+00:00
- Paid requests sent twice: 0; requests sent by a rerun: 0
- References resolved: 0 of 0
- Offline rebuild (network refused): {'rows': 2008, 'papers': 1, 'seconds': 10.2}
- Integrity check: all tables and the cache ok

| stage | requests | cost $ | MB | seconds |
|---|---|---|---|---|
| probe | 36 | 0.0035 | 6.97 | 10.2 |
| targets | 1 | 0.0001 | 0.00 | 0.1 |
| citers | 1 | 0.0001 | 0.00 | 0.2 |
| author_histories | 1 | 0.0001 | 0.35 | 0.3 |
| sizes | 44 | 0.0044 | 0.65 | 12.0 |
| atlas_text | 510 | 0.0510 | 148.22 | 250.9 |
| alphafold_lookup | 1 | 0.0000 | 0.00 | 0.5 |

Normalized tables (rows): atlas_text 37,500, author_works 66, citer_authors 0, citer_topics 0, citers 0, cites 0, ref_meta 0, subfield_year 5,750, subfields 252, target_authors 1, target_refs 0, target_text 1, targets 1

Test paper(s): [{"paper_id": 2350348863, "doi": null, "title": "Global Convergence of a New Spectral PRP Conjugate Gradient Method", "pub_year": 2013, "type": "article", "subfield_id": 2612, "field_id": 26, "cited_by_count": 0, "n_refs": 0, "n_authors": 1, "has_abstract": true}]

AlphaFold record: {"id": "https://openalex.org/W3177828909", "doi": "https://doi.org/10.1038/s41586-021-03819-2", "title": "Highly accurate protein structure prediction with AlphaFold", "type": "article", "year": 2021, "subfield": "Molecular Biology", "field": "Biochemistry, Genetics and Molecular Biology", "field_id": 13, "in_origin_scope": false}
