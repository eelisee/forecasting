"""Forecast papers that were not in the training data (e.g. the live-test paper) with the current M1.

    uv run python scripts/predict_new_papers.py --train dryrun --apply livetest --origin 2018 --horizon 1 --outcome C

M1 (all three channels) is trained on the --train profile's stored features exactly as in the rolling-origin
evaluation (train <= T-h-1, choose the penalty and the calibration on T-h, refit <= T-h) and applied to the
--apply profile's papers at origin T. Offline. The papers must have been harvested and built
(`dfx build --profile <apply>`): the features need their references, author histories and citations to date.
Development use only: a model trained on 320 dry-run papers is not a research result.
"""
import argparse, os
from pathlib import Path

import polars as pl

os.environ["DFX_OFFLINE"] = "1"
from dfx import experiment
from dfx.config import load_settings
from dfx.offline import features_path
from dfx.store import Paths, read_table

ap = argparse.ArgumentParser()
ap.add_argument("--train", default="dryrun"); ap.add_argument("--apply", default="livetest")
ap.add_argument("--origin", type=int, default=2018); ap.add_argument("--horizon", type=int, default=1)
ap.add_argument("--outcome", default="C"); ap.add_argument("--top", type=int, default=10)
ap.add_argument("--fixture", action="store_true", help="apply to <apply>_fixture (synthetic rehearsal)")
ap.add_argument("--config-dir", default="configs"); ap.add_argument("--out", default="docs/reports")
a = ap.parse_args()
s_tr, s_ap = load_settings(a.train, Path(a.config_dir)), load_settings(a.apply, Path(a.config_dir))
if a.fixture:
    s_ap.data_root = s_ap.data_root.with_name(s_ap.data_root.name + "_fixture")
F = read_table(features_path(Paths(s_tr.data_root)))
G = read_table(features_path(Paths(s_ap.data_root)))
ycol, T, h = f"y_{a.outcome}_h{a.horizon}", a.origin, a.horizon
parts = experiment.split(F.filter(pl.col(ycol).is_not_null()), ycol, T, h, 20, s_tr.seed + T)
new = G.filter((pl.col("origin_year") == T) & pl.col(f"at_risk_{a.outcome}"))
if new.height == 0:
    raise SystemExit(f"No at-risk rows of the new papers at origin {T}.")
parts["te"] = new.with_columns(pl.col("weight").alias("_w"))
spec = experiment.Spec("m1[social+citation+semantic]",
                       [lambda C=C: experiment.ChannelGLM(experiment.CHANNELS, C) for C in (0.01, 0.1, 1.0)])
r = experiment.fit_spec(spec, parts, ycol)
sub = read_table(Paths(s_ap.data_root).table("normalized", "subfields"))
res = (new.select("paper_id", "subfield_id", "origin_year", ycol).with_columns(pl.Series("q_raw", r["raw"]), pl.Series("q", r["cal"]))
       .join(sub.select("subfield_id", "subfield_name", "field_name"), on="subfield_id", how="left")
       .with_columns(pl.col("q").rank("ordinal", descending=True).over("paper_id").alias("rank")).sort("paper_id", "rank"))
out = Path("/tmp" if a.fixture else a.out) / f"new_paper_forecasts_{a.apply}_{a.outcome}{h}_T{T}.csv"
res.write_csv(out)
print(f"trained on {a.train} (origins <= {T-h}; penalty C = {r['model'].C}); {new.height} rows of "
      f"{new['paper_id'].n_unique()} new paper(s) at origin {T}; written to {out}")
print(res.filter(pl.col("rank") <= a.top).select("paper_id", "rank", "subfield_name", "field_name", "q", ycol))
