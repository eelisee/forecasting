"""Event definitions, risk sets, labels and sealing on a hand-built case."""
import polars as pl

from dfx import panel
from dfx.store import Paths, write_table


def build(tmp_path, contract):
    p = Paths(tmp_path)
    w = lambda name, df: write_table(df, p.table("normalized", name))  # noqa: E731
    w("targets", pl.DataFrame({"paper_id": [1], "pub_date": ["2015-06-01"], "pub_year": [2015], "subfield_id": [101],
                               "field_id": [1], "domain_id": [1], "weight": [1.0]}))
    w("target_authors", pl.DataFrame({"paper_id": [1], "author_id": [1], "position": [0], "team": [True]}))
    w("subfields", pl.DataFrame({"subfield_id": [101, 102, 201], "field_id": [1, 1, 2], "domain_id": [1, 1, 2]}))
    w("citers", pl.DataFrame({
        "citing_id": [10, 11, 12, 13, 14],
        "pub_date": ["2016-03-01", "2017-01-01", "2018-02-01", "2016-05-01", "2014-01-01"],
        "pub_year": [2016, 2017, 2018, 2016, 2014], "type": ["article"] * 5,
        "subfield_id": [201, 201, 201, 102, 201], "field_id": [2, 2, 2, 1, 2]}))
    w("citer_topics", pl.DataFrame({"citing_id": [10, 11, 12, 13, 14], "subfield_id": [201, 201, 201, 102, 201],
                                    "conf": [0.95, 0.7, 0.6, 0.95, 0.99]}))
    w("citer_authors", pl.DataFrame({"citing_id": [10, 11, 11, 12, 13, 13, 14], "author_id": [5, 5, 6, 7, 1, 9, 8]}))
    w("cites", pl.DataFrame({"citing_id": [10, 11, 12, 13, 14], "paper_id": [1] * 5}))
    panel.run(p, contract)
    return p


def test_events_and_labels(tmp_path, settings):
    p = build(tmp_path / "case", settings.contract)
    ev = pl.read_parquet(p.table("panel", "events"))
    assert ev.height == 1                                   # 102 is reached only by a self-citation, so no event
    row = ev.row(0, named=True)
    assert (row["subfield_id"], row["contact_year"], row["first_citer_id"]) == (201, 2016, 10)
    assert (row["confirmed_year"], row["confirming_citer_id"]) == (2018, 12)   # citer 11 shares an author with 10
    cit = pl.read_parquet(p.table("panel", "citations"))
    assert cit.filter(pl.col("citing_id") == 13)["self_cite"][0] and not cit.filter(pl.col("citing_id") == 14)["eligible"][0]

    pairs = pl.read_parquet(p.table("panel", "pairs"))
    assert 101 not in pairs["subfield_id"].to_list()        # the origin subfield is never a target
    g = lambda t: pairs.filter((pl.col("subfield_id") == 201) & (pl.col("origin_year") == t)).row(0, named=True)  # noqa: E731
    assert g(2015)["age_months"] == 6 and g(2015)["distance_class"] == 2
    assert (g(2015)["y_C_h1"], g(2015)["y_A_h1"], g(2015)["y_A_h3"]) == (1, 0, 1)
    assert g(2016)["at_risk_C"] is False and g(2016)["y_C_h1"] is None and g(2016)["y_A_h1"] == 0
    assert g(2017)["y_A_h1"] == 1
    assert pairs.filter((pl.col("subfield_id") == 201) & (pl.col("origin_year") == 2018)).height == 0   # no longer at risk
    other = pairs.filter(pl.col("subfield_id") == 102)
    assert other["origin_year"].max() == 2022 and other["age_months"].max() <= settings.contract.age_cap_months
    sealed = other.filter(pl.col("origin_year") == 2022).row(0, named=True)
    assert sealed["y_C_h1"] is None and other.filter(pl.col("origin_year") == 2021)["y_C_h1"][0] == 0
    assert other.filter(pl.col("origin_year") == 2020)["y_C_h3"][0] is None    # 2020 + 3 reaches the sealed period
