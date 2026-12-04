"""Development (dry-run) predictions: tables from the four evaluation runs of 20 Nov 2026. NOT research findings.
Usage (project root): uv run python docs/reports/dryrun_predictions/analyse.py <data root> <run dir C1> <C3> <A1> <A3>"""
import hashlib, json, sys
from pathlib import Path
import numpy as np, polars as pl

root, runs = Path(sys.argv[1]), dict(zip(["C1", "C3", "A1", "A3"], map(Path, sys.argv[2:6])))
out = Path(__file__).parent
MAIN = "m1[social+citation+semantic]"
sub = pl.read_parquet(root / "normalized/subfields.parquet")
tg = pl.read_parquet(root / "normalized/targets.parquet").select(
    "paper_id", "doi", "pub_year", pl.col("subfield_id").alias("origin_subfield"), pl.col("field_id").alias("origin_field_id"))
tg = tg.join(sub.select(pl.col("subfield_id").alias("origin_subfield"), pl.col("subfield_name").alias("origin_subfield_name"),
                        pl.col("field_name").alias("origin_field")), on="origin_subfield", how="left")
summary, pooled_all, examples, top_rows, fieldlvl = {}, [], [], [], []
for tag, rd in runs.items():
    P = pl.read_parquet(rd / "predictions.parquet")
    m = P.filter((pl.col("model") == MAIN) & (pl.col("forecast") == "cal")).join(
        sub.select("subfield_id", "subfield_name", "field_id", "field_name"), on="subfield_id", how="left")
    q = m["q"].to_numpy()
    s = {"rows_with_forecast": m.height, "papers": m["paper_id"].n_unique(),
         "paper_origin_pairs": m.select("paper_id", "origin_year").unique().height,
         "test_origins": sorted(m["origin_year"].unique().to_list()), "observed_events": int(m["y"].sum()),
         "expected_events_unweighted": round(float(q.sum()), 1),
         "q_quantiles": {k: float(np.quantile(q, v)) for k, v in
                         [("min", 0), ("p50", .5), ("p90", .9), ("p99", .99), ("p99.9", .999), ("max", 1)]},
         "share_rows_q_above_0.01": float((q > 0.01).mean()), "share_rows_q_above_0.1": float((q > 0.1).mean())}
    # top-3 hit and rank of observed events within each paper-origin
    r = m.with_columns(pl.col("q").rank("ordinal", descending=True).over("paper_id", "origin_year").alias("rank"))
    ev = r.filter(pl.col("y") == 1)
    s["events_ranked_top3"] = int((ev["rank"] <= 3).sum())
    s["events_ranked_top10"] = int((ev["rank"] <= 10).sum())
    s["median_rank_of_events_of_about_250"] = float(ev["rank"].median()) if ev.height else None
    # calibration bins (unweighted, descriptive)
    b = m.with_columns(pl.col("q").qcut(10, labels=[str(i) for i in range(10)], allow_duplicates=True).alias("bin")) \
         .group_by("bin").agg(pl.len().alias("rows"), pl.col("q").mean().alias("mean_q"), pl.col("y").mean().alias("obs_rate"),
                              pl.col("y").sum().alias("events")).sort("mean_q")
    b.write_csv(out / f"calibration_bins_{tag}.csv")
    # field-level (derived: 1 - prod(1-q) over the field's subfields at risk; assumes independent subfield events)
    f = m.group_by("paper_id", "origin_year", "field_id", "field_name").agg(
        (1 - (1 - pl.col("q")).product()).alias("p_field_derived"), pl.col("y").max().alias("observed_any"))
    fieldlvl.append(f.with_columns(pl.lit(tag).alias("run")))
    pf = f.group_by("field_name").agg(pl.col("p_field_derived").sum().alias("expected"), pl.col("observed_any").sum().alias("observed")) \
          .sort("expected", descending=True)
    s["by_destination_field_top8"] = pf.head(8).to_dicts()
    top = r.filter(pl.col("rank") <= 3).join(tg, on="paper_id", how="left").select(
        "paper_id", "doi", "origin_field", "origin_subfield_name", "origin_year", pl.lit(tag).alias("run"),
        "rank", "subfield_name", "field_name", "q", "y").sort("paper_id", "origin_year", "rank")
    top_rows.append(top)
    summary[tag] = s
    pp = pl.read_csv(rd / "pooled.csv"); pooled_all.append(pp.with_columns(pl.lit(tag).alias("run")))
pl.concat(top_rows).write_csv(out / "top3_per_paper_origin.csv")
pl.concat(fieldlvl).write_parquet(out / "field_level_derived.parquet")
pl.concat(pooled_all, how="diagonal_relaxed").write_csv(out / "pooled_scores_all_runs.csv")
# examples: 3 papers with a contact event at T=2018 (C1) and 3 without, chosen by a hash of the id (outcome-blind order)
c1 = pl.read_csv(out / "top3_per_paper_origin.csv").filter((pl.col("run") == "C1") & (pl.col("origin_year") == 2018))
P = pl.read_parquet(runs["C1"] / "predictions.parquet").filter((pl.col("model") == MAIN) & (pl.col("forecast") == "cal") & (pl.col("origin_year") == 2018))
hit = set(P.filter(pl.col("y") == 1)["paper_id"].to_list())
ids = sorted(P["paper_id"].unique().to_list(), key=lambda i: hashlib.sha256(str(i).encode()).hexdigest())
chosen = [i for i in ids if i in hit][:3] + [i for i in ids if i not in hit][:3]
ex = c1.filter(pl.col("paper_id").is_in(chosen))
evs = P.filter(pl.col("paper_id").is_in(chosen) & (pl.col("y") == 1)).join(sub, on="subfield_id").join(
    P.with_columns(pl.col("q").rank("ordinal", descending=True).over("paper_id").alias("rank")).select("paper_id", "subfield_id", "rank"),
    on=["paper_id", "subfield_id"]).select("paper_id", "subfield_name", "q", "rank")
ex.write_csv(out / "examples_C1_2018.csv"); evs.write_csv(out / "examples_C1_2018_observed_events.csv")
(out / "summary.json").write_text(json.dumps(summary, indent=1, default=str))
print(json.dumps({k: {kk: v[kk] for kk in ("papers", "rows_with_forecast", "observed_events", "expected_events_unweighted",
                                          "events_ranked_top3", "events_ranked_top10", "median_rank_of_events_of_about_250",
                                          "share_rows_q_above_0.01", "q_quantiles")} for k, v in summary.items()}, indent=0, default=str))
