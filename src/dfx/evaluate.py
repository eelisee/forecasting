"""Scores and the rolling-origin runner (Part A, sections A7 and A8; dry-run subset)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl
from sklearn.metrics import roc_auc_score

from dfx.config import Settings
from dfx.errors import ProtocolError
from dfx.models import EPS, Forecaster, ladder

OUTCOMES = {"C": "contact", "A": "confirmed arrival"}

# Sanity rules for a fitted model (dry-run check "evaluation"). A model whose forecasts rank its own training
# rows worse than chance, or that pushes forecasts onto the clipping bounds, has failed numerically.
MIN_TRAIN_AUC = 0.5
MAX_SHARE_AT_BOUNDS = 0.001


def guard_origins(settings: Settings, origins: list[int]) -> None:
    """Refuse to score confirmation origins before the model freeze (Part A, A7; decisions log, PD-1).

    Scoring a confirmation origin requires `evaluation.freeze_record`: a JSON file with `"gate": "G3"` and a
    non-empty `"model_set"`. Every opening is appended to `<freeze_record>.openings.jsonl`. The same configuration
    may be re-run (it reproduces the same numbers); a changed configuration may not open them again.
    """
    ev = settings.evaluation
    touched = sorted(set(origins) & set(ev.confirmation_origins))
    if not touched:
        return
    fr = ev.freeze_record
    if fr is None or not Path(fr).exists():
        raise ProtocolError(
            f"Origins {touched} are confirmation origins. They are scored once, after the model set is frozen at "
            "gate G3, and need evaluation.freeze_record pointing to the freeze record. Use development origins "
            "(for example 2015-2018) until then.")
    try:
        rec = json.loads(Path(fr).read_text())
    except (OSError, ValueError) as exc:
        raise ProtocolError(f"The freeze record {fr} cannot be read: {exc}") from None
    if rec.get("gate") != "G3" or not rec.get("model_set"):
        raise ProtocolError(f"The freeze record {fr} must contain \"gate\": \"G3\" and a non-empty \"model_set\".")
    log = Path(str(fr) + ".openings.jsonl")
    h = settings.config_hash()
    earlier = [json.loads(line) for line in log.read_text().splitlines() if line.strip()] if log.exists() else []
    other = sorted({e["config_hash"] for e in earlier} - {h})
    if other:
        raise ProtocolError(
            f"Confirmation origins were already opened with configuration {other[0]}. They are opened once; a "
            "changed configuration may not score them again. Record any exception in the decisions log first.")
    with log.open("a") as f:
        f.write(json.dumps({"opened_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                            "config_hash": h, "origins": touched, "model_set": rec["model_set"]}) + "\n")


def share_at_bounds(q: np.ndarray) -> float:
    """Share of forecasts sitting on the clipping bounds EPS or 1 - EPS."""
    q = np.asarray(q, dtype=float)
    return float(np.mean((q <= EPS) | (q >= 1 - EPS)))


def forecast_problems(m: dict[str, Any]) -> list[str]:
    """Reasons why one model-origin-outcome result must not pass; empty when it is numerically sound."""
    out = []
    if m.get("train_auc") is not None and m["train_auc"] < MIN_TRAIN_AUC:
        out.append(f"training AUC {m['train_auc']:.3f} is below chance")
    if m.get("share_at_bounds", 0.0) > MAX_SHARE_AT_BOUNDS:
        out.append(f"{m['share_at_bounds']:.2%} of forecasts are at the clipping bounds")
    return out


def scores(y: np.ndarray, q: np.ndarray, w: np.ndarray) -> dict[str, float]:
    q = np.clip(q, EPS, 1 - EPS)
    ll = -(y * np.log(q) + (1 - y) * np.log(1 - q))
    return {"log_score": float(np.average(ll, weights=w)), "brier": float(np.average((q - y) ** 2, weights=w)),
            "observed_over_expected": float(np.sum(w * y) / np.sum(w * q)), "rows": int(len(y)), "events": int(y.sum())}


def top_k_hit(df: pl.DataFrame, k: int) -> float | None:
    """Share of paper-origins with at least one arrival where an arriving subfield is among the k highest forecasts."""
    g = (df.with_columns(pl.col("q").rank("ordinal", descending=True).over("paper_id", "origin_year").alias("r"))
         .group_by("paper_id", "origin_year")
         .agg(pl.col("y").sum().alias("events"), ((pl.col("r") <= k) & (pl.col("y") == 1)).any().alias("hit"))
         .filter(pl.col("events") > 0))
    return float(g["hit"].mean()) if g.height else None


def rolling_origin(feat: pl.DataFrame, settings: Settings, run_dir: Path) -> tuple[list[dict[str, Any]], Forecaster | None]:
    """For each test origin T and the configured horizon h: fit on origins <= T - h, score origin T."""
    guard_origins(settings, settings.evaluation.test_origins)
    h = settings.evaluation.horizon
    metrics: list[dict[str, Any]] = []
    preds: list[pl.DataFrame] = []
    last_model: Forecaster | None = None
    for k, label in OUTCOMES.items():
        ycol = f"y_{k}_h{h}"
        data = feat.filter(pl.col(ycol).is_not_null())
        for origin in settings.evaluation.test_origins:
            train = data.filter(pl.col("origin_year") <= origin - h)
            test = data.filter(pl.col("origin_year") == origin)
            if test.height == 0 or train.height == 0 or train[ycol].sum() == 0 or test[ycol].sum() == 0:
                metrics.append({"outcome": label, "test_origin": origin, "model": None, "skipped": "no rows or no events"})
                continue
            assert int(train["origin_year"].max()) + h <= origin, "rolling-origin integrity violated"
            y_tr, w_tr = train[ycol].to_numpy().astype(float), train["weight"].to_numpy()
            y_te, w_te = test[ycol].to_numpy().astype(float), test["weight"].to_numpy()
            ref: float | None = None
            for model in ladder(settings.seed):
                q = model.fit(train, y_tr, w_tr).predict_proba(test)
                train_auc = float(roc_auc_score(y_tr, model.predict_proba(train), sample_weight=w_tr))
                s = scores(y_te, q, w_te)
                ref = s["log_score"] if ref is None else ref
                frame = test.select("paper_id", "subfield_id", "origin_year").with_columns(
                    pl.Series("q", q), pl.Series("y", y_te.astype(np.int8)))
                metrics.append({"outcome": label, "test_origin": origin, "model": model.name, **s,
                                "skill_vs_climatology": 1 - s["log_score"] / ref,
                                "top3_hit": top_k_hit(frame, 3), "top10_hit": top_k_hit(frame, 10),
                                "min_q": float(q.min()), "max_q": float(q.max()),
                                "train_auc": train_auc, "share_at_bounds": share_at_bounds(q)})
                preds.append(frame.with_columns(pl.lit(label).alias("outcome"), pl.lit(model.name).alias("model")))
                last_model = model
    if preds:
        pl.concat(preds).write_parquet(run_dir / "predictions.parquet", compression="zstd")
    pl.DataFrame(metrics, infer_schema_length=None).write_csv(run_dir / "metrics.csv")
    return metrics, last_model
