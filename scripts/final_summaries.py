"""Small summary tables for the final report from the stored evaluation runs (offline, memory-safe: the large
prediction files are read lazily). Writes reports/final/results/. Uses the same scoring code as the evaluation."""
import json, shutil
from pathlib import Path
import polars as pl
from dfx import experiment
from dfx.config import load_settings

s = load_settings("university"); root = s.data_root; out = Path("reports/final/results"); out.mkdir(parents=True, exist_ok=True)
MAIN = experiment.MAIN_M1
tg = pl.read_parquet(root / "normalized/targets.parquet")
sub = pl.read_parquet(root / "normalized/subfields.parquet")
# --- data description (all harvested targets)
desc = tg.group_by("field_id", "pub_year").agg(pl.len().alias("papers"), pl.col("has_abstract").mean().alias("abstract_share"),
        (pl.col("n_refs") > 0).mean().alias("refs_share"), (pl.col("n_authors") > 0).mean().alias("authors_share"),
        pl.col("n_authors").median().alias("median_authors"), pl.col("cited_by_count").median().alias("median_citations")).sort("field_id", "pub_year")
desc.write_csv(out / "data_targets_by_field_year.csv")
ev = pl.read_parquet(root / "panel/events.parquet").join(tg.select("paper_id", pl.col("field_id").alias("o_field"), pl.col("subfield_id").alias("o_sub")), on="paper_id") \
       .join(sub.select("subfield_id", pl.col("field_id").alias("t_field"), pl.col("domain_id").alias("t_dom")), on="subfield_id")
dom = dict(sub.select("field_id", "domain_id").unique().iter_rows())
ev = ev.filter(pl.col("subfield_id") != pl.col("o_sub")).with_columns(
    pl.when(pl.col("t_field") == pl.col("o_field")).then(pl.lit("same field"))
      .when(pl.col("t_dom") == pl.col("o_field").replace_strict(dom, default=None)).then(pl.lit("same domain")).otherwise(pl.lit("other domain")).alias("distance"))
ev.group_by("o_field", "distance").agg(pl.col("contact_year").is_not_null().sum().alias("contacts"),
    pl.col("confirmed_year").is_not_null().sum().alias("confirmed")).sort("o_field", "distance").write_csv(out / "events_by_distance.csv")
runs = {}
for d in sorted((root / "runs").glob("eval_*")):
    if (d / "pooled.csv").exists():
        tag = d.name.split("_2026")[0].replace("eval_", ""); runs[tag] = d          # latest run per tag wins
summary = {"runs": {k: str(v) for k, v in runs.items()}}
for tag, d in runs.items():
    o = out / tag; o.mkdir(exist_ok=True)
    for f in ("pooled.csv", "pooled_supported.csv", "metrics.csv", "ablation.csv", "run.json"):
        if (d / f).exists(): shutil.copy(d / f, o / f)
    if (d / "reliability.parquet").exists(): pl.read_parquet(d / "reliability.parquet").write_csv(o / "reliability.csv")
    if not (d / "predictions.parquet").exists():          # e.g. h=5: every test origin skipped (no training origins)
        continue
    P = pl.scan_parquet(d / "predictions.parquet")
    rows = []
    for fid in (26, 31):                                   # Mathematics, Physics: same scoring and bootstrap, per origin field
        keep = tg.filter(pl.col("field_id") == fid).select("paper_id").lazy()
        ps = experiment.pooled_scores(P.join(keep, on="paper_id", how="semi"), 200, s.seed)
        rows.append(ps.with_columns(pl.lit(fid).alias("origin_field")))
    pl.concat(rows, how="diagonal_relaxed").write_csv(o / "pooled_by_origin_field.csv")
    m = P.filter((pl.col("model") == MAIN) & (pl.col("forecast") == "cal")).join(
        tg.select("paper_id", pl.col("field_id").alias("o_field")).lazy(), on="paper_id").join(
        sub.select("subfield_id", pl.col("field_id").alias("t_field"), "field_name").lazy(), on="subfield_id")
    m.group_by("o_field", "field_name").agg((pl.col("q") * pl.col("w")).sum().alias("expected_w"), (pl.col("y") * pl.col("w")).sum().alias("observed_w"),
        pl.col("y").sum().alias("events"), pl.len().alias("rows")).collect().sort("o_field", "events", descending=[False, True]).write_csv(o / "main_m1_by_destination_field.csv")
    m.with_columns(pl.col("q").rank("ordinal", descending=True).over("paper_id", "origin_year").alias("rank")).filter(pl.col("y") == 1) \
     .group_by("o_field").agg(pl.len().alias("events"), (pl.col("rank") <= 3).sum().alias("top3"), (pl.col("rank") <= 10).sum().alias("top10"),
        pl.col("rank").median().alias("median_rank")).collect().write_csv(o / "main_m1_event_ranks.csv")
(out / "summary.json").write_text(json.dumps(summary, indent=1))
print("summaries written for", list(runs))
