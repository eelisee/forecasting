"""Non-event sampling for training rows (Part A, A4).

Each paper-origin keeps all its events and at most `per_paper_origin` non-events, drawn within distance classes.
A sampled non-event carries the inverse of its inclusion probability in `w_sample`; events carry 1. Fitting
multiplies `w_sample` into the paper weight, so weighted estimates stay those of the full candidate set.
Validation and test rows are never sampled.
"""
from __future__ import annotations

import numpy as np
import polars as pl

PO = ["paper_id", "origin_year"]


def quotas(per_paper_origin: int, n_classes: int = 3) -> list[int]:
    """Equal allocation across distance classes, remainder to the nearer classes: 20 -> [7, 7, 6]."""
    base, extra = divmod(per_paper_origin, n_classes)
    return [base + (1 if c < extra else 0) for c in range(n_classes)]


def sample_nonevents(df: pl.DataFrame, ycol: str, per_paper_origin: int = 20, seed: int = 0,
                     class_col: str = "distance_class") -> pl.DataFrame:
    """Return the sampled training rows with column `w_sample`. Deterministic for a given seed and input."""
    q = quotas(per_paper_origin)
    d = df.sort(["paper_id", "origin_year", "subfield_id"])
    rng = np.random.default_rng(seed)
    d = d.with_columns(pl.Series("_u", rng.random(d.height)))
    events = d.filter(pl.col(ycol) == 1).with_columns(pl.lit(1.0).alias("w_sample"))
    non = d.filter(pl.col(ycol) == 0)
    quota = pl.col(class_col).replace_strict(list(range(len(q))), q, default=0)
    non = (non.with_columns(pl.col("_u").rank("ordinal").over(*PO, class_col).alias("_r"),
                            pl.len().over(*PO, class_col).alias("_n"), quota.alias("_k"))
           .filter(pl.col("_r") <= pl.col("_k"))
           .with_columns((pl.col("_n") / pl.min_horizontal("_n", "_k")).cast(pl.Float64).alias("w_sample"))
           .drop("_r", "_n", "_k"))
    return pl.concat([events, non]).drop("_u").sort(["paper_id", "origin_year", "subfield_id"])
