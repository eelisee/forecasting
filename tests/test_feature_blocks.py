"""Feature values on a hand-built world, cut-off behaviour and missing values (B10, 'Temporal leakage').

Subfields: 101 and 102 in field 1, 201 in field 2 (both fields in domain 1); 301 in field 3, domain 2.
Paper 1: published 2015-06-01 in 101, English, with abstract, two team authors, references 102, 201, 201, unknown.
Paper 2: published 2016-01-01 in 201, French, no abstract, no authors, no references.
"""
import math

import numpy as np
import polars as pl
import pytest

from dfx.features import KEYS, REGISTRY, Ctx, build_features, categorical_columns, channels_of, feature_columns
from dfx.features.blocks import rao_stirling
from dfx.store import Paths

LEX_WORDS = {101: "lattice group algebra module", 102: "graph vertex edge colouring",
             201: "neural network training gradient", 301: "tumour cancer patient therapy"}


def world() -> dict[str, pl.DataFrame]:
    subfields = pl.DataFrame({"subfield_id": [101, 102, 201, 301], "field_id": [1, 1, 2, 3], "domain_id": [1, 1, 1, 2]})
    targets = pl.DataFrame({
        "paper_id": [1, 2], "pub_date": ["2015-06-01", "2016-01-01"], "pub_year": [2015, 2016],
        "subfield_id": [101, 201], "field_id": [1, 2], "domain_id": [1, 1], "n_refs": [4, 0], "n_authors": [2, 0],
        "has_abstract": [True, False], "language": ["en", "fr"], "weight": [1.0, 1.0]})
    target_refs = pl.DataFrame({"paper_id": [1, 1, 1, 1], "ref_id": [11, 12, 13, 14]})
    ref_meta = pl.DataFrame({"ref_id": [11, 12, 13, 14], "pub_year": [2010] * 4, "subfield_id": [102, 201, 201, None],
                             "field_id": [1, 2, 2, None]})
    target_authors = pl.DataFrame({"paper_id": [1, 1], "author_id": [7, 8], "position": [0, 1], "team": [True, True]})
    author_works = pl.DataFrame({
        "author_id": [7, 7, 7, 8, 8], "work_id": [500, 501, 1, 502, 503], "pub_year": [2013, 2015, 2015, 2014, 2018],
        "subfield_id": [201, 301, 101, 101, 301], "field_id": [2, 3, 1, 1, 3]})
    citations = pl.DataFrame({
        "paper_id": [1, 1, 1, 1], "citing_id": [91, 92, 93, 94],
        "cite_date": ["2016-02-01", "2017-03-01", "2016-05-01", "2018-01-02"], "cite_year": [2016, 2017, 2016, 2018],
        "subfield_id": [201, 301, 102, 102], "field_id": [2, 3, 1, 1],
        "eligible": [True, True, False, False], "self_cite": [False, False, True, True]})
    events = pl.DataFrame({"paper_id": [1, 1], "subfield_id": [201, 301], "contact_date": ["2016-02-01", "2017-03-01"],
                           "contact_year": [2016, 2017], "first_citer_id": [91, 92], "confirmed_date": [None, None],
                           "confirmed_year": [None, None], "confirming_citer_id": [None, None]},
                          schema_overrides={"confirmed_date": pl.String, "confirmed_year": pl.Int64,
                                            "confirming_citer_id": pl.Int64})
    citer_topics = pl.DataFrame({"citing_id": [91, 91, 92, 93], "subfield_id": [201, 301, 301, 102],
                                 "conf": [0.95, 0.05, 1.0, 1.0]})
    years = list(range(2011, 2018))
    subfield_year = pl.DataFrame({"subfield_id": [s for s in (101, 102, 201, 301) for _ in years],
                                  "year": years * 4, "n_works": [100 * (i + 1) for _ in range(4) for i in range(len(years))]})
    atlas = pl.DataFrame({"work_id": list(range(1000, 1024)), "pub_year": [2010] * 24,
                          "subfield_id": [s for s in (101, 102, 201, 301) for _ in range(6)],
                          "text": [f"{LEX_WORDS[s]} study {i}" for s in (101, 102, 201, 301) for i in range(6)]})
    target_text = pl.DataFrame({"paper_id": [1, 2], "text": ["training a neural network by gradient steps",
                                                              "neural network gradient training"]})
    return {"subfields": subfields, "targets": targets, "target_refs": target_refs, "ref_meta": ref_meta,
            "target_authors": target_authors, "author_works": author_works, "citations": citations, "events": events,
            "citer_topics": citer_topics, "subfield_year": subfield_year, "atlas_text": atlas, "target_text": target_text}


def pairs() -> pl.DataFrame:
    rows = []
    for pid, origin_sub, of, od, pub, origins, targets in (
            (1, 101, 1, 1, (2015, 6), (2015, 2016, 2017), (102, 201, 301)),
            (2, 201, 2, 1, (2016, 1), (2016, 2017), (101, 102, 301))):
        subs = {101: (1, 1), 102: (1, 1), 201: (2, 1), 301: (3, 2)}
        for t in origins:
            for g in targets:
                gf, gd = subs[g]
                rows.append({"paper_id": pid, "subfield_id": g, "origin_year": t, "origin_subfield": origin_sub,
                             "t_field": gf, "age_months": (t - pub[0]) * 12 + 12 - pub[1],
                             "distance_class": 0 if gf == of else (1 if gd == od else 2)})
    return pl.DataFrame(rows)


@pytest.fixture
def feats(tmp_path, settings):
    ctx = Ctx(Paths(tmp_path), settings.contract, overrides=world())
    return build_features(pairs(), ctx)


def row(df, pid, g, t):
    r = df.filter((pl.col("paper_id") == pid) & (pl.col("subfield_id") == g) & (pl.col("origin_year") == t))
    assert r.height == 1
    return r.row(0, named=True)


def test_every_block_has_a_channel_prefix_and_one_row_per_pair(feats):
    assert feats.height == pairs().height and not feats.select(KEYS).is_duplicated().any()
    ch = channels_of(feature_columns(feats))
    assert {c for c, v in ch.items() if v == "social"} >= {"team_diversity", "car_log_self_cites"}
    assert categorical_columns(feats) == ["ctl_origin_subfield", "ctl_target_subfield", "ctl_target_field"]
    assert {b.prefix for b in REGISTRY.values()} == {"ctl_", "exp_", "pop_", "ref_", "step_", "team_", "car_", "lex_"}


def test_controls_and_missing_data_indicators(feats):
    a, b = row(feats, 1, 201, 2015), row(feats, 2, 101, 2016)
    assert (a["ctl_age_months"], a["ctl_distance"], a["ctl_origin_subfield"], a["ctl_target_field"]) == (6, 1, 101, 2)
    assert (a["ctl_no_abstract"], a["ctl_no_known_refs"], a["ctl_no_authors"], a["ctl_date_jan1"]) == (0, 0, 0, 0)
    assert (b["ctl_no_abstract"], b["ctl_no_known_refs"], b["ctl_no_authors"], b["ctl_date_jan1"]) == (1, 1, 1, 1)
    assert row(feats, 1, 301, 2015)["ctl_distance"] == 2 and row(feats, 1, 102, 2015)["ctl_distance"] == 0


def test_exposure_and_growth(feats):
    r = row(feats, 1, 201, 2015)        # sizes 100 * (year - 2010)
    assert r["exp_log_n"] == pytest.approx(math.log1p(500))
    assert r["exp_growth3"] == pytest.approx(math.log1p(500) - math.log1p(200))
    assert row(feats, 1, 201, 2017)["exp_growth3"] == pytest.approx(math.log1p(700) - math.log1p(400))


def test_popularity_counts_only_up_to_the_cutoff_and_by_distance_class(feats):
    r15, r16, r17 = (row(feats, 1, 102, t) for t in (2015, 2016, 2017))
    assert (r15["pop_log_cites"], r15["pop_subfields_reached"]) == (0.0, 0.0)
    assert r16["pop_log_cites"] == pytest.approx(math.log1p(1)) and r16["pop_subfields_reached"] == 1
    assert r17["pop_log_cites"] == pytest.approx(math.log1p(2)) and r17["pop_log_cites_last"] == pytest.approx(math.log1p(1))
    assert (r17["pop_subfields_reached"], r17["pop_reached_same_field"], r17["pop_reached_cross_domain"]) == (2, 0, 1)


def test_references_and_their_diversity(feats):
    assert row(feats, 1, 201, 2015)["ref_share_subfield"] == pytest.approx(2 / 3)
    assert row(feats, 1, 102, 2015)["ref_share_subfield"] == pytest.approx(1 / 3)
    assert row(feats, 1, 102, 2015)["ref_share_field"] == pytest.approx(1 / 3)
    assert row(feats, 1, 301, 2015)["ref_share_subfield"] == 0.0
    assert row(feats, 1, 301, 2015)["ref_diversity"] == pytest.approx(8 / 27)   # d(102, 201) = 2/3
    b = row(feats, 2, 101, 2016)
    assert b["ref_share_subfield"] is None and b["ref_diversity"] is None


def test_team_history_uses_only_earlier_years(feats):
    r = row(feats, 1, 201, 2015)        # works 500 (2013, 201) and 502 (2014, 101); 501 same year, 503 later, 1 itself
    assert r["team_log_prior_works"] == pytest.approx(math.log1p(2))
    assert (r["team_share_subfield"], r["team_share_field"], r["team_any_subfield"]) == (0.5, 0.5, 1.0)
    assert row(feats, 1, 102, 2015)["team_share_field"] == 0.5 and row(feats, 1, 301, 2015)["team_any_subfield"] == 0.0
    assert r["team_diversity"] == pytest.approx(1 / 3)
    b = row(feats, 2, 101, 2016)
    assert b["team_log_prior_works"] == 0.0 and b["team_share_subfield"] is None and b["team_diversity"] is None


def test_carriers_count_self_citations_from_g_up_to_the_cutoff(feats):
    assert row(feats, 1, 102, 2015)["car_log_self_cites"] == 0.0
    assert row(feats, 1, 102, 2016)["car_log_self_cites"] == pytest.approx(math.log1p(1))
    assert row(feats, 1, 102, 2017)["car_any_self_cite"] == 1.0          # the 2018 self-citation is not counted
    assert row(feats, 1, 201, 2017)["car_log_self_cites"] == 0.0


def test_stepping_stones(feats):
    assert row(feats, 1, 301, 2015)["step_soft_exposure"] == 0.0
    assert row(feats, 1, 301, 2016)["step_soft_exposure"] == pytest.approx(0.05)
    assert row(feats, 1, 301, 2017)["step_soft_exposure"] == pytest.approx(1.05)


def test_lexical_english_only_and_ranks(feats):
    r = {g: row(feats, 1, g, 2015) for g in (102, 201, 301)}
    assert max(r, key=lambda g: r[g]["lex_similarity"]) == 201 and r[201]["lex_rank"] == 1.0
    assert all(v["lex_unavailable"] == 0.0 for v in r.values())
    b = row(feats, 2, 101, 2016)                                          # French: no text feature, flagged
    assert b["lex_similarity"] is None and b["lex_rank"] is None and b["lex_unavailable"] == 1.0


def test_records_after_the_cutoff_change_nothing(tmp_path, settings):
    w = world()
    base = build_features(pairs(), Ctx(Paths(tmp_path), settings.contract, overrides=w))
    later = dict(w)
    later["citations"] = pl.concat([w["citations"], pl.DataFrame({
        "paper_id": [1, 1], "citing_id": [95, 96], "cite_date": ["2018-05-01", "2018-06-01"], "cite_year": [2018, 2018],
        "subfield_id": [102, 301], "field_id": [1, 3], "eligible": [True, False], "self_cite": [False, True]})])
    later["events"] = pl.concat([w["events"], pl.DataFrame({
        "paper_id": [1], "subfield_id": [102], "contact_date": ["2018-05-01"], "contact_year": [2018],
        "first_citer_id": [95], "confirmed_date": [None], "confirmed_year": [None], "confirming_citer_id": [None]},
        schema=w["events"].schema)])
    later["citer_topics"] = pl.concat([w["citer_topics"], pl.DataFrame({"citing_id": [95], "subfield_id": [301],
                                                                        "conf": [0.5]})])
    later["atlas_text"] = pl.concat([w["atlas_text"], pl.DataFrame({"work_id": [2000], "pub_year": [2018],
                                     "subfield_id": [102], "text": ["neural network gradient training graph"]})])
    # a work published after the paper (2016) but before origin 2017: team history is fixed at publication
    later["author_works"] = pl.concat([w["author_works"], pl.DataFrame({"author_id": [7], "work_id": [600],
                                       "pub_year": [2016], "subfield_id": [301], "field_id": [3]})])
    later["subfield_year"] = pl.concat([w["subfield_year"], pl.DataFrame({"subfield_id": [201], "year": [2018],
                                                                          "n_works": [10**6]})])
    after = build_features(pairs(), Ctx(Paths(tmp_path), settings.contract, overrides=later))
    cols = feature_columns(base)
    a = base.sort(KEYS).select(cols).to_numpy().astype(float)
    b = after.sort(KEYS).select(cols).to_numpy().astype(float)
    np.testing.assert_array_equal(np.nan_to_num(a, nan=-9.0), np.nan_to_num(b, nan=-9.0))


def test_rao_stirling_closed_form_equals_the_double_sum():
    rng = np.random.default_rng(1)
    subs = pl.DataFrame({"subfield_id": list(range(12)), "field_id": [i // 3 for i in range(12)],
                         "domain_id": [i // 6 for i in range(12)]})
    items = pl.DataFrame({"paper_id": rng.integers(0, 5, 200), "subfield_id": rng.integers(0, 12, 200)})
    got = dict(rao_stirling(items, subs).iter_rows())
    f, d = subs["field_id"].to_numpy(), subs["domain_id"].to_numpy()
    dis = np.array([[0 if i == j else 1 / 3 if f[i] == f[j] else 2 / 3 if d[i] == d[j] else 1 for j in range(12)]
                    for i in range(12)])
    for pid, grp in items.group_by("paper_id"):
        p = np.bincount(grp["subfield_id"].to_numpy(), minlength=12) / grp.height
        assert got[pid[0]] == pytest.approx(float(p @ dis @ p))
