"""Exploratory destination-centric ('radar') evaluation of stored test forecasts.
Read-only on the project; writes only to the output folder (argv[5]). Development test origins only (already exposed)."""
import sys, json, polars as pl
proj = sys.argv[1]; run = sys.argv[2]; label = sys.argv[3]; models = sys.argv[4].split(",")
tg = pl.read_parquet(f"{proj}/data/university/normalized/targets.parquet", columns=["paper_id","pub_year","field_id"])
sub = pl.read_parquet(f"{proj}/data/university/normalized/subfields.parquet")
fcol = [c for c in sub.columns if c.startswith("field") and "id" in c][0]
sub = sub.select(pl.col("subfield_id"), pl.col(fcol).alias("dest_field"))
lf = pl.scan_parquet(f"{proj}/data/university/runs/{run}/predictions.parquet")
origins = sorted(lf.select(pl.col("origin_year").unique()).collect()["origin_year"].to_list())
P_LIST = [0.001, 0.01, 0.05, 0.10]
out = []
for m in models:
    for T in origins:
        df = (lf.filter((pl.col("model")==m)&(pl.col("forecast")=="cal")&(pl.col("origin_year")==T))
                .select("paper_id","subfield_id","q","y","w").collect())
        if df.height == 0: continue
        df = df.join(tg, on="paper_id", how="left").join(sub, on="subfield_id", how="left")
        for scope in ["all", "young"]:
            d = df if scope=="all" else df.filter(pl.col("pub_year") >= T-1)
            d = d.with_columns((pl.col("y").cast(pl.Float64)*pl.col("w")).alias("yw"))
            d = d.sort(["subfield_id","q"], descending=[False,True]).with_columns(
                (pl.col("w").cum_sum().over("subfield_id")/pl.col("w").sum().over("subfield_id")).alias("s"),
                (pl.col("w").cum_sum().over("subfield_id") - pl.col("w")).alias("_wprev"))
            d = d.with_columns((pl.col("_wprev")/pl.col("w").sum().over("subfield_id")).alias("s0"))
            agg = [pl.col("yw").sum().alias("ev"), pl.col("w").sum().alias("wt"), pl.col("y").sum().alias("ev_n"), pl.len().alias("n")]
            for p in P_LIST:
                k = f"{p:g}"
                inside = pl.col("s0") < p   # rows whose mass starts inside the top-p share
                agg += [pl.col("yw").filter(inside).sum().alias(f"ev_top{k}"), pl.col("w").filter(inside).sum().alias(f"w_top{k}")]
            g = d.group_by(["subfield_id","dest_field"]).agg(agg)
            for grp_name, gg in [("ALL", g)] + [(f"field{f}", g.filter(pl.col("dest_field")==f)) for f in (16,17,22,25,27,31,26,13,33,20,32)]:
                r = {"run": label, "model": m, "T": T, "scope": scope, "dest": grp_name,
                     "ev": gg["ev"].sum(), "wt": gg["wt"].sum(), "ev_n": int(gg["ev_n"].sum()), "n": int(gg["n"].sum())}
                for p in P_LIST:
                    k = f"{p:g}"; r[f"ev_top{k}"] = gg[f"ev_top{k}"].sum(); r[f"w_top{k}"] = gg[f"w_top{k}"].sum()
                out.append(r)
        print(label, m, T, df.height, flush=True)
pl.DataFrame(out).write_csv(f"{sys.argv[5]}/radar_{label}.csv")
