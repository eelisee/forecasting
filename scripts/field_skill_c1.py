"""Per-origin-field skill for one run, memory-safe (streaming), same estimator as experiment.ablation/pooled:
LS = sum_papers S / sum_papers W, skill = 1 - LS_model / LS_B0, paper-cluster bootstrap (200, same seed rule)."""
import sys, json, numpy as np, polars as pl
sys.path.insert(0, sys.argv[3])
from dfx.experiment import _boot_counts, EPS
run, root, _, outf = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4]
models = ["b0_climatology", "b1_gravity", "m1[base]", "m1[social+citation+semantic]", "m2_boosted"]
P = pl.scan_parquet(f"{run}/predictions.parquet").filter((pl.col("forecast") == "cal") & pl.col("model").is_in(models))
S = (P.with_columns(pl.col("q").clip(EPS, 1 - EPS))
     .with_columns((-(pl.col("y") * pl.col("q").log() + (1 - pl.col("y")) * (1 - pl.col("q")).log())).alias("ll"))
     .group_by("model", "paper_id").agg((pl.col("w") * pl.col("ll")).sum().alias("S"), pl.col("w").sum().alias("W"),
                                        pl.col("y").sum().alias("events"), pl.len().alias("rows"))
     .collect(engine="streaming"))
tg = pl.read_parquet(f"{root}/normalized/targets.parquet").select("paper_id", "field_id")
S = S.join(tg, on="paper_id")
seed = 20261116
out = []
for fid in (None, 26, 31):
    g = S if fid is None else S.filter(pl.col("field_id") == fid)
    papers = np.sort(g["paper_id"].unique().to_numpy()); counts = _boot_counts(papers, 200, seed)
    ls, lsb = {}, {}
    for m in models:
        gm = g.filter(pl.col("model") == m).sort("paper_id")
        assert gm.height == len(papers)
        s_, w_ = gm["S"].to_numpy(), gm["W"].to_numpy(); ls[m] = s_.sum() / w_.sum(); lsb[m] = counts @ s_ / (counts @ w_)
    ev = int(g.filter(pl.col("model") == models[0])["events"].sum()); rows = int(g.filter(pl.col("model") == models[0])["rows"].sum())
    for m in models:
        sk = 1 - ls[m] / ls["b0_climatology"]; skb = 1 - lsb[m] / lsb["b0_climatology"]
        out.append({"origin_field": fid or "both", "model": m, "papers": len(papers), "rows": rows, "events": ev,
                    "log_score": ls[m], "skill_vs_b0": sk, "lo": float(np.quantile(skb, .025)), "hi": float(np.quantile(skb, .975))})
pl.DataFrame(out).write_csv(outf)
print(pl.DataFrame(out).with_columns(pl.col("log_score", "skill_vs_b0", "lo", "hi").round(4)))
