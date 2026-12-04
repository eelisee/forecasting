"""University evaluation (Part A, A7-A9, university form; docs/university_model_design.md, section 4).

For each outcome k, horizon h and development test origin T:
  1. train on origins <= T-h-1 (non-events sampled), validate on origin T-h (all rows);
  2. choose each model's settings by the weighted log score on the validation origin and fit the isotonic
     calibration map on the chosen model's validation forecasts;
  3. refit on origins <= T-h with those settings (non-events sampled) and calibrate;
  4. score every pair at risk at origin T.
Pooled scores carry paired paper-cluster bootstrap intervals. The channel ablation fits M1 on all eight subsets of
{social, citation, semantic}. Nothing here reads the network.
"""
from __future__ import annotations

import itertools
import json
import math
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Callable

import numpy as np
import polars as pl

from dfx.calibrate import IsotonicCalibrator, calibration_line, reliability_curve
from dfx.config import Settings
from dfx.evaluate import guard_origins, share_at_bounds, top_k_hit
from dfx.glm import CHANNELS, ChannelGLM
from dfx.models import EPS, BoostedTrees, Forecaster, Gravity, HierClimatology
from dfx.sampling import sample_nonevents

OUTCOMES = {"C": "contact", "A": "confirmed arrival"}


@dataclass
class Spec:
    """A model family: a name and the candidate settings searched on the validation origin."""
    name: str
    candidates: list[Callable[[], Forecaster]]
    uses_valid: bool = False                 # boosted trees: early stopping on the validation origin
    label: dict[str, Any] = field(default_factory=dict)


MAIN_M1 = "m1[social+citation+semantic]"     # the main M1 (all three channels); its training range defines D10


def standard_specs(seed: int, with_m2: bool = True, with_m1: bool = True) -> list[Spec]:
    specs = [Spec("b0_climatology", [lambda k=k: HierClimatology(k) for k in (0.5, 2.0, 8.0)]),
             Spec("b1_gravity", [Gravity])]
    if with_m1:     # with the ablation, M1 with all three channels is its subset m1[social+citation+semantic]
        specs.append(Spec("m1[social+citation+semantic]", [lambda C=C: ChannelGLM(CHANNELS, C) for C in (0.01, 0.1, 1.0)]))
    if with_m2:
        specs.append(Spec("m2_boosted", [lambda l=l, r=r: BoostedTrees(seed, max_leaf_nodes=l, min_samples_leaf=200,
                                                                        l2_regularization=r, learning_rate=0.05,
                                                                        max_iter=400)
                                         for l in (7, 15) for r in (1.0, 10.0)], uses_valid=True))
    return specs


def ablation_specs(timing: str = "all") -> list[Spec]:
    out = []
    for r in range(len(CHANNELS) + 1):
        for sub in itertools.combinations(CHANNELS, r):
            out.append(Spec("m1[" + ("+".join(sub) or "base") + "]",
                            [lambda C=C, sub=sub: ChannelGLM(sub, C, timing) for C in (0.01, 0.1, 1.0)],
                            label={"channels": list(sub)}))
    return out


def log_loss(y: np.ndarray, q: np.ndarray) -> np.ndarray:
    q = np.clip(q, EPS, 1 - EPS)
    return -(y * np.log(q) + (1 - y) * np.log(1 - q))


def wmean(v: np.ndarray, w: np.ndarray) -> float:
    return float(np.sum(v * w) / np.sum(w))


def split(data: pl.DataFrame | pl.LazyFrame, ycol: str, T: int, h: int, per_po: int, seed: int) -> dict[str, pl.DataFrame] | None:
    """Rolling-origin parts for test origin T. `data` may be a LazyFrame over the stored feature table: only the
    validation and test origins and the sampled training rows are then loaded, one origin year at a time.
    The non-event sample is drawn on the key columns exactly as on the full rows (same sort, same random
    numbers), so the parts are the same as with the whole table in memory."""
    lz = data.lazy()
    keys = ["paper_id", "origin_year", "subfield_id"]
    kcols = list(dict.fromkeys(keys + [ycol, "distance_class"]))
    cols = lz.collect_schema().names()
    k1 = lz.filter(pl.col("origin_year") <= T - h - 1).select(kcols).collect()
    va = lz.filter(pl.col("origin_year") == T - h).collect()
    te = lz.filter(pl.col("origin_year") == T).collect()
    if min(k1.height, va.height, te.height) == 0 or k1[ycol].sum() == 0 or va[ycol].sum() == 0:
        return None
    k2 = pl.concat([k1, va.select(kcols)])
    # rolling-origin integrity (B10): no training or validation label window ends after T
    assert int(k2["origin_year"].max()) + h <= T and int(va["origin_year"].max()) + h <= T

    def rows(sampled: pl.DataFrame) -> pl.DataFrame:
        picked = sampled.select(*keys, "w_sample")
        out = []
        for y in sorted(picked["origin_year"].unique().to_list()):
            src = va if y == T - h else lz.filter(pl.col("origin_year") == y).collect()
            out.append(src.join(picked.filter(pl.col("origin_year") == y), on=keys, how="inner"))
        return pl.concat(out).select(*cols, "w_sample").sort(keys)

    s1 = rows(sample_nonevents(k1, ycol, per_po, seed))
    s2 = rows(sample_nonevents(k2, ycol, per_po, seed + 1))
    return {"tr1": s1.with_columns((pl.col("weight") * pl.col("w_sample")).alias("_w")),
            "tr2": s2.with_columns((pl.col("weight") * pl.col("w_sample")).alias("_w")),
            "va": va.with_columns(pl.col("weight").alias("_w")), "te": te.with_columns(pl.col("weight").alias("_w"))}


def fit_spec(spec: Spec, parts: dict[str, pl.DataFrame], ycol: str) -> dict[str, Any]:
    yv = lambda d: d[ycol].to_numpy().astype(float)  # noqa: E731
    tr1, va, tr2, te = parts["tr1"], parts["va"], parts["tr2"], parts["te"]
    best, best_ll, best_q = None, math.inf, None
    for make in spec.candidates:
        m = make()
        kw = {"valid": (va, yv(va), va["_w"].to_numpy())} if spec.uses_valid else {}
        m.fit(tr1, yv(tr1), tr1["_w"].to_numpy(), **kw)
        q = m.predict_proba(va)
        ll = wmean(log_loss(yv(va), q), va["_w"].to_numpy())
        if ll < best_ll:
            best, best_ll, best_q, best_make = m, ll, q, make
    cal = IsotonicCalibrator().fit(best_q, yv(va), va["_w"].to_numpy())
    final = best_make()
    if isinstance(final, BoostedTrees):          # keep the number of trees chosen by early stopping
        final.max_iter, final.early_stopping = int(best.model.n_iter_), False
    final.fit(tr2, yv(tr2), tr2["_w"].to_numpy())
    raw = final.predict_proba(te)
    settings = {k: v for k, v in vars(final).items() if isinstance(v, (int, float, str, tuple)) and k != "name"}
    return {"model": final, "raw": raw, "cal": cal.transform(raw), "valid_log_score": best_ll, "settings": settings}


def scores(y: np.ndarray, q: np.ndarray, w: np.ndarray) -> dict[str, float]:
    return {"log_score": wmean(log_loss(y, q), w), "brier": wmean((q - y) ** 2, w),
            "observed_over_expected": float(np.sum(w * y) / np.sum(w * q)), **calibration_line(q, y, w),
            "share_at_bounds": share_at_bounds(q)}


def run(feat: pl.DataFrame | pl.LazyFrame, settings: Settings, run_dir: Path, outcomes: tuple[str, ...] = ("C",),
        horizons: tuple[int, ...] = (1,), test_origins: list[int] | None = None, with_m2: bool = True,
        ablation: bool = True, n_boot: int = 200, per_po: int = 20, echo: Callable[[str], None] = print,
        timing: str = "all", inputs: dict | None = None) -> dict:
    """timing='ex_ante' is the secondary analysis (docs/university_model_design.md, section 4): B0 and the M1
    subsets on ex-ante blocks only. B1 and M2 use accumulated information and are not part of it."""
    if timing not in ("all", "ex_ante"):
        raise ValueError("timing must be 'all' or 'ex_ante'")
    if timing == "ex_ante" and not ablation:
        raise ValueError("the ex-ante analysis is an ablation; set ablation=True")
    origins = list(test_origins or settings.evaluation.test_origins)
    guard_origins(settings, origins)
    for T in origins:
        for h in horizons:
            guard_origins(settings, [T - h])               # validation origins are never confirmation origins
    run_dir.mkdir(parents=True, exist_ok=True)
    rows, preds, support = [], [], []
    for k in outcomes:
        for h in horizons:
            ycol = f"y_{k}_h{h}"
            data = feat.lazy().filter(pl.col(ycol).is_not_null())
            if timing == "ex_ante":
                specs = standard_specs(settings.seed, False, False)[:1] + ablation_specs("ex_ante")
            else:
                specs = (standard_specs(settings.seed, with_m2, with_m1=not ablation)
                         + (ablation_specs() if ablation else []))
            for T in origins:
                parts = split(data, ycol, T, h, per_po, settings.seed + T)
                if parts is None:
                    echo(f"  {OUTCOMES[k]} h={h} T={T}: skipped (no events in training or validation rows)")
                    continue
                te = parts["te"]
                y, w = te[ycol].to_numpy().astype(float), te["_w"].to_numpy()
                echo(f"  {OUTCOMES[k]} h={h} T={T}: train {parts['tr2'].height:,} rows "
                     f"({int(parts['tr2'][ycol].sum())} events), test {te.height:,} rows ({int(y.sum())} events)")
                for spec in specs:
                    r = fit_spec(spec, parts, ycol)
                    if spec.name == MAIN_M1:     # decision D10: mark test rows outside the training range
                        support.append(te.select("paper_id", "subfield_id", "origin_year").with_columns(
                            pl.lit(OUTCOMES[k]).alias("outcome"), pl.lit(h).alias("horizon"),
                            pl.Series("outside_support", r["model"].outside_support(te))))
                    for kind in ("raw", "cal"):
                        q = r[kind]
                        frame = te.select("paper_id", "subfield_id", "origin_year").with_columns(
                            pl.Series("q", q), pl.Series("y", y.astype(np.int8)))
                        rows.append({"outcome": OUTCOMES[k], "horizon": h, "feature_timing": timing,
                                     "test_origin": T, "model": spec.name,
                                     "forecast": kind, **scores(y, q, w), "valid_log_score": r["valid_log_score"],
                                     "top3_hit": top_k_hit(frame, 3), "top10_hit": top_k_hit(frame, 10),
                                     "rows": te.height, "events": int(y.sum()), "settings": json.dumps(r["settings"])})
                        # written at once, not collected in memory (full sample: hundreds of millions of rows)
                        part = run_dir / f"predictions.part_{len(preds):05d}.parquet"
                        frame.with_columns(pl.Series("w", w), pl.lit(OUTCOMES[k]).alias("outcome"),
                                           pl.lit(h).alias("horizon"), pl.lit(spec.name).alias("model"),
                                           pl.lit(kind).alias("forecast")).write_parquet(part, compression="zstd")
                        preds.append(part)
    metrics = pl.DataFrame(rows, infer_schema_length=None)
    metrics.write_csv(run_dir / "metrics.csv")
    P = None
    if preds:            # one file, in the same row order as before; then read lazily, group by group
        from dfx.store import write_parts
        write_parts(preds, run_dir / "predictions.parquet")
        P = pl.scan_parquet(run_dir / "predictions.parquet")
    pooled = pooled_scores(P, n_boot, settings.seed) if P is not None else pl.DataFrame()
    abl = ablation_table(P, n_boot, settings.seed) if (P is not None and ablation) else pl.DataFrame()
    if pooled.height:
        pooled = pooled.with_columns(pl.lit(timing).alias("feature_timing"))
    if abl.height:
        abl = abl.with_columns(pl.lit(timing).alias("feature_timing"))
    pooled.write_csv(run_dir / "pooled.csv")
    abl.write_csv(run_dir / "ablation.csv")
    # D10: forecasts of rows outside the main M1's training range are flagged (support_flags.parquet) and the
    # pooled scores are repeated, for every model, on the rows inside it (pooled_supported.csv)
    flags = pl.concat(support) if support else pl.DataFrame()
    flags.write_parquet(run_dir / "support_flags.parquet")
    sup = pl.DataFrame()
    if P is not None and flags.height:
        keep = flags.filter(~pl.col("outside_support")).drop("outside_support")
        sup = pooled_scores(P.join(keep.lazy(), on=["paper_id", "subfield_id", "origin_year", "outcome", "horizon"],
                                   how="semi"), n_boot, settings.seed).with_columns(pl.lit(timing).alias("feature_timing"))
    sup.write_csv(run_dir / "pooled_supported.csv")
    rel = reliability_table(P) if P is not None else pl.DataFrame()
    rel.write_parquet(run_dir / "reliability.parquet")
    summary = {"config_hash": settings.config_hash(), "feature_timing": timing, "test_origins": origins,
               "outcomes": list(outcomes),
               "horizons": list(horizons), "n_boot": n_boot, "non_events_per_paper_origin": per_po,
               "models": sorted(metrics["model"].unique().to_list()) if metrics.height else [],
               "inputs": inputs or {}, "provenance": provenance(),
               "outside_support": {"rows": int(flags["outside_support"].sum()) if flags.height else 0,
                                   "of_rows": flags.height, "rule": "D10: any continuous or binary M1 input outside "
                                   "the range of the main M1's training rows; forecast unchanged, flagged"}}
    (run_dir / "run.json").write_text(json.dumps(summary, indent=2))
    return {"metrics": metrics, "pooled": pooled, "ablation": abl, "reliability": rel, "summary": summary}


def provenance() -> dict[str, Any]:
    """What produced a run: a checksum of the package source, the feature-set id and library versions."""
    import hashlib
    import platform
    from importlib.metadata import version
    from dfx.features import feature_set_id
    root = Path(__file__).parent
    h = hashlib.sha256()
    for f in sorted(root.rglob("*.py")):
        h.update(str(f.relative_to(root)).encode() + b"\0" + f.read_bytes() + b"\0")
    libs = {p: version(p) for p in ("polars", "numpy", "scikit-learn", "scipy")}
    return {"code_sha256": h.hexdigest(), "feature_set": feature_set_id(), "python": platform.python_version(), **libs}


# ---------------------------------------------------------------------- pooled scores and the bootstrap
def _paper_sums(P: pl.DataFrame | pl.LazyFrame) -> pl.DataFrame:
    """Per (outcome, horizon, forecast, model, paper): weighted log-loss and weight sums over all test origins."""
    eps = EPS
    return (P.lazy().with_columns(pl.col("q").clip(eps, 1 - eps))
            .with_columns((-(pl.col("y") * pl.col("q").log() + (1 - pl.col("y")) * (1 - pl.col("q")).log())).alias("ll"))
            .group_by("outcome", "horizon", "forecast", "model", "paper_id")
            .agg((pl.col("w") * pl.col("ll")).sum().alias("S"), pl.col("w").sum().alias("W")).collect())


def _boot_counts(papers: np.ndarray, n_boot: int, seed: int) -> np.ndarray:
    rng = np.random.default_rng(seed)
    n = len(papers)
    return np.stack([np.bincount(rng.integers(0, n, n), minlength=n) for _ in range(n_boot)])


def pooled_scores(P: pl.DataFrame, n_boot: int, seed: int) -> pl.DataFrame:
    sums = _paper_sums(P)
    out = []
    for (outcome, h, fc), g in sums.group_by("outcome", "horizon", "forecast"):
        papers = np.sort(g["paper_id"].unique().to_numpy())
        counts = _boot_counts(papers, n_boot, seed)
        mats = {}
        for (model,), gm in g.group_by("model"):
            gm = gm.sort("paper_id")
            assert np.array_equal(gm["paper_id"].to_numpy(), papers)
            mats[model] = (gm["S"].to_numpy(), gm["W"].to_numpy())
        L = {m: (S.sum() / W.sum(), counts @ S / (counts @ W)) for m, (S, W) in mats.items()}
        for m, (point, boot) in L.items():
            row = {"outcome": outcome, "horizon": h, "forecast": fc, "model": m, "log_score": point,
                   "papers": len(papers)}
            for ref in ("b0_climatology", "b1_gravity"):
                if ref in L:
                    sk, skb = 1 - point / L[ref][0], 1 - boot / L[ref][1]
                    row[f"skill_vs_{ref[:2]}"] = sk
                    row[f"skill_vs_{ref[:2]}_lo"], row[f"skill_vs_{ref[:2]}_hi"] = np.quantile(skb, [0.025, 0.975])
            out.append(row)
    return pl.DataFrame(out).sort("outcome", "horizon", "forecast", "log_score") if out else pl.DataFrame()


def ablation_table(P: pl.DataFrame, n_boot: int, seed: int) -> pl.DataFrame:
    """First-in, last-in and Shapley gains of each channel, as relative log-score reductions over the M1 base."""
    sums = _paper_sums(P.filter(pl.col("model").str.starts_with("m1[")))
    out = []
    for (outcome, h, fc), g in sums.group_by("outcome", "horizon", "forecast"):
        papers = np.sort(g["paper_id"].unique().to_numpy())
        counts = _boot_counts(papers, n_boot, seed)
        L, Lb = {}, {}
        for (model,), gm in g.group_by("model"):
            gm = gm.sort("paper_id")
            S, W = gm["S"].to_numpy(), gm["W"].to_numpy()
            key = frozenset() if model == "m1[base]" else frozenset(model[3:-1].split("+"))
            L[key], Lb[key] = S.sum() / W.sum(), counts @ S / (counts @ W)
        if len(L) < 2 ** len(CHANNELS):
            continue
        gain = lambda s, boot=False: 1 - (Lb[s] / Lb[frozenset()] if boot else L[s] / L[frozenset()])  # noqa: E731
        full = frozenset(CHANNELS)
        for c in CHANNELS:
            others = [x for x in CHANNELS if x != c]
            subsets = [frozenset(s) for r in range(len(others) + 1) for s in itertools.combinations(others, r)]
            wts = [math.factorial(len(s)) * math.factorial(len(CHANNELS) - len(s) - 1) / math.factorial(len(CHANNELS))
                   for s in subsets]
            vals = {}
            for boot in (False, True):
                first = gain(frozenset([c]), boot)
                last = gain(full, boot) - gain(full - {c}, boot)
                shap = sum(wt * (gain(s | {c}, boot) - gain(s, boot)) for s, wt in zip(subsets, wts))
                vals[boot] = (first, last, shap)
            row = {"outcome": outcome, "horizon": h, "forecast": fc, "channel": c, "papers": len(papers)}
            for i, nm in enumerate(("first_in", "last_in", "shapley")):
                row[nm] = float(vals[False][i])
                row[f"{nm}_lo"], row[f"{nm}_hi"] = (float(x) for x in np.quantile(vals[True][i], [0.025, 0.975]))
            out.append(row)
        out.append({"outcome": outcome, "horizon": h, "forecast": fc, "channel": "all three", "papers": len(papers),
                    "first_in": float(gain(full)), "first_in_lo": float(np.quantile(gain(full, True), 0.025)),
                    "first_in_hi": float(np.quantile(gain(full, True), 0.975))})
    return pl.DataFrame(out, infer_schema_length=None) if out else pl.DataFrame()


def reliability_table(P: pl.DataFrame | pl.LazyFrame, max_points: int = 200) -> pl.DataFrame:
    out = []
    lz = P.lazy()
    groups = lz.select("outcome", "horizon", "model", "forecast").unique().collect().rows()
    for outcome, h, model, fc in groups:     # one model's forecasts in memory at a time
        g = lz.filter((pl.col("outcome") == outcome) & (pl.col("horizon") == h) & (pl.col("model") == model)
                      & (pl.col("forecast") == fc)).select("q", "y", "w").collect()
        xs, ys = reliability_curve(g["q"].to_numpy(), g["y"].to_numpy().astype(float), g["w"].to_numpy())
        idx = np.unique(np.linspace(0, len(xs) - 1, min(max_points, len(xs))).astype(int))
        out.append(pl.DataFrame({"outcome": outcome, "horizon": h, "model": model, "forecast": fc,
                                 "forecast_value": xs[idx], "observed_rate": ys[idx]}))
    return pl.concat(out) if out else pl.DataFrame()
