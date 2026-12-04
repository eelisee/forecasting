import polars as pl, glob
d = pl.concat([pl.read_csv(f) for f in sorted(glob.glob("radar_*.csv"))], how="diagonal_relaxed")
ks = ["0.001","0.01","0.05","0.1"]
g = d.group_by(["run","model","scope","dest"]).agg([pl.col("ev").sum(), pl.col("wt").sum(), pl.col("ev_n").sum()] + [pl.col(f"ev_top{k}").sum() for k in ks] + [pl.col(f"w_top{k}").sum() for k in ks])
exprs = []
for k in ks:
    exprs += [(pl.col(f"ev_top{k}")/pl.col("ev")).round(3).alias(f"cap{k}"),
              ((pl.col(f"ev_top{k}")/pl.col(f"w_top{k}"))/(pl.col("ev")/pl.col("wt"))).round(1).alias(f"lift{k}")]
g = g.with_columns(exprs).with_columns((pl.col("ev")/pl.col("wt")*1e4).round(2).alias("rate_per10k"))
pl.Config.set_tbl_rows(200); pl.Config.set_tbl_cols(20); pl.Config.set_tbl_width_chars(250)
cols = ["run","model","scope","dest","ev_n","rate_per10k","cap0.001","lift0.001","cap0.01","lift0.01","cap0.05","cap0.1","lift0.1"]
print(g.filter(pl.col("dest")=="ALL").select(cols).sort(["run","scope","model"]))
g.write_csv("radar_summary.csv")
