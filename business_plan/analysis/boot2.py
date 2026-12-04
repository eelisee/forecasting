import sys, numpy as np, polars as pl
proj, run, label, models, B = sys.argv[1], sys.argv[2], sys.argv[3], sys.argv[4].split(","), int(sys.argv[5])
lf = pl.scan_parquet(f"{proj}/data/university/runs/{run}/predictions.parquet")
rng = np.random.default_rng(11); res = []
for m in models:
    per = []
    for T in (2015, 2016, 2017, 2018):
        d = lf.filter((pl.col("model")==m)&(pl.col("forecast")=="cal")&(pl.col("origin_year")==T)).select("paper_id","subfield_id","q","y","w").collect()
        d = d.sort(["subfield_id","q"], descending=[False,True]).with_columns(
            (pl.col("w").cum_sum().over("subfield_id")-pl.col("w")).alias("c0"), pl.col("w").sum().over("subfield_id").alias("tot"),
            (pl.col("y").cast(pl.Float64)*pl.col("w")).alias("yw"))
        a = d.group_by("paper_id").agg(
            pl.col("yw").sum().alias("ev"),
            pl.col("yw").filter(pl.col("c0") < 0.01*pl.col("tot")).sum().alias("t1"),
            pl.col("yw").filter(pl.col("c0") < 0.001*pl.col("tot")).sum().alias("t01"),
            pl.col("yw").filter(pl.col("c0") < 500).sum().alias("e500"), pl.col("w").filter(pl.col("c0") < 500).sum().alias("w500"))
        per.append(a.with_columns(pl.lit(T).alias("T")))
    a = pl.concat(per)
    pid = a["paper_id"].to_numpy(); up, inv = np.unique(pid, return_inverse=True)
    X = {c: a[c].to_numpy() for c in ("ev","t1","t01","e500","w500")}
    def est(k): 
        kk = k[inv]; e = (kk*X["ev"]).sum()
        return (kk*X["t1"]).sum()/e, (kk*X["t01"]).sum()/e, (kk*X["e500"]).sum()/max((kk*X["w500"]).sum(),1e-9)
    base = est(np.ones(len(up)))
    bs = np.array([est(rng.poisson(1.0, len(up)).astype(float)) for _ in range(B)])
    lo, hi = np.percentile(bs, 2.5, axis=0), np.percentile(bs, 97.5, axis=0)
    res.append({"run": label, "model": m, "cap1": base[0], "cap1_lo": lo[0], "cap1_hi": hi[0], "cap01": base[1], "cap01_lo": lo[1], "cap01_hi": hi[1], "prec500": base[2], "prec500_lo": lo[2], "prec500_hi": hi[2]})
    print(res[-1], flush=True)
pl.DataFrame(res).write_csv(f"{sys.argv[6]}/boot_{label}.csv")
