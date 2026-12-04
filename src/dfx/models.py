"""Forecasters of the dry-run increment: climatology (B0), gravity (B1) and a boosted-tree model.

The boosted model uses scikit-learn so the dry run needs no OpenMP library on macOS. LightGBM, which the
specification names for M1.5 and M2, is added in increment 7 behind the same interface.
"""
from __future__ import annotations

from pathlib import Path

import joblib
import numpy as np
import polars as pl
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler

from dfx.features import categorical_columns, feature_columns

EPS = 1e-7


def _clip(q: np.ndarray) -> np.ndarray:
    return np.clip(q, EPS, 1 - EPS)


def unit_mean_weights(w: np.ndarray) -> np.ndarray:
    """Rescale sample weights to mean 1, keeping their ratios.

    Inverse-probability weights are in the thousands (1,510 to 23,489 in the dry run). The boosted model's
    l2 penalty and minimum leaf hessian are absolute numbers, so against raw weights they vanish and the fit
    diverges. After rescaling, multiplying all weights by a constant leaves the fit unchanged.
    """
    w = np.asarray(w, dtype=float)
    if w.size == 0 or not np.all(np.isfinite(w)) or np.any(w < 0) or w.sum() <= 0:
        raise ValueError("sample weights must be finite, non-negative and not all zero")
    return w / w.mean()


class Forecaster:
    name = "forecaster"

    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray) -> "Forecaster":
        raise NotImplementedError

    def predict_proba(self, df: pl.DataFrame) -> np.ndarray:
        raise NotImplementedError

    def save(self, path: Path) -> None:
        joblib.dump(self, path)

    @staticmethod
    def load(path: Path) -> "Forecaster":
        return joblib.load(path)


class Climatology(Forecaster):
    """Weighted event rate by distance class and two-year age band, shrunk toward the overall rate."""
    name = "b0_climatology"

    @staticmethod
    def _cells(df: pl.DataFrame) -> np.ndarray:
        return df["ctl_distance"].to_numpy() * 100 + df["ctl_age_months"].to_numpy() // 24

    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray) -> "Climatology":
        self.base = float(np.average(y, weights=w))
        cells = self._cells(df)
        prior = 50.0 * float(np.mean(w))
        self.rates = {c: (float(np.sum(w[cells == c] * y[cells == c])) + prior * self.base)
                      / (float(np.sum(w[cells == c])) + prior) for c in np.unique(cells)}
        return self

    def predict_proba(self, df: pl.DataFrame) -> np.ndarray:
        return _clip(np.array([self.rates.get(c, self.base) for c in self._cells(df)]))


class Gravity(Forecaster):
    """Unpenalised weighted logistic regression on exposure, citations to date, age and distance class.

    C = inf (no penalty) since 20 Nov 2026: the fit is then exactly independent of the scale of the sampling
    weights, so it is the same baseline before and after non-event sampling. With the raw dry-run weights the
    earlier C = 1 version gave forecasts within 0.006% of this one (docs/university_model_design.md, section 8).
    """
    name = "b1_gravity"
    cols = ["exp_log_n", "pop_log_cites", "ctl_age_months"]

    def _x(self, df: pl.DataFrame) -> np.ndarray:
        base = df.select([pl.col(c).cast(pl.Float64).fill_null(0.0) for c in self.cols]).to_numpy()
        dist = df["ctl_distance"].to_numpy()
        return np.column_stack([base, dist == 1, dist == 2]).astype(float)

    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray) -> "Gravity":
        self.model = make_pipeline(StandardScaler(), LogisticRegression(C=np.inf, max_iter=2000))
        self.model.fit(self._x(df), y, logisticregression__sample_weight=w)
        return self

    def predict_proba(self, df: pl.DataFrame) -> np.ndarray:
        return _clip(self.model.predict_proba(self._x(df))[:, 1])


class BoostedTrees(Forecaster):
    """Histogram gradient boosting on every feature column. Missing values are handled natively; subfield
    identifiers are categories (codes of the training levels; an unseen level counts as missing).

    With `valid` = (frame, y, w) the number of trees is chosen by early stopping on that chronological validation
    set; without it (the dry-run stand-in) scikit-learn's automatic random 10% split is used, as before.
    `max_iter` fixed and `early_stopping=False` refits with a number of trees chosen earlier.
    """
    name = "m2_boosted"

    def __init__(self, seed: int = 0, max_leaf_nodes: int = 31, min_samples_leaf: int = 40,
                 l2_regularization: float = 1.0, learning_rate: float = 0.08, max_iter: int = 150,
                 early_stopping: bool | str = "auto") -> None:
        self.seed, self.max_leaf_nodes, self.min_samples_leaf = seed, max_leaf_nodes, min_samples_leaf
        self.l2_regularization, self.learning_rate, self.max_iter = l2_regularization, learning_rate, max_iter
        self.early_stopping = early_stopping

    def _x(self, df: pl.DataFrame) -> np.ndarray:
        x = df.select([pl.col(c).cast(pl.Float64) for c in self.columns]).to_numpy()
        for j, c in enumerate(self.columns):
            if c in self.levels:
                lv = self.levels[c]
                pos = np.searchsorted(lv, x[:, j])
                ok = (pos < len(lv)) & (lv[np.minimum(pos, len(lv) - 1)] == x[:, j])
                x[:, j] = np.where(ok, pos, np.nan)
        return x

    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray, valid=None) -> "BoostedTrees":
        # a column with no observed value in the training rows carries no information for a tree and makes
        # scikit-learn's binning fail; it is left out (and recorded), which changes no prediction
        cols = feature_columns(df)
        self.dropped = [c for c in cols if df[c].cast(pl.Float64).fill_nan(None).null_count() == df.height]
        self.columns = [c for c in cols if c not in self.dropped]
        cats = set(categorical_columns(df))
        self.levels = {c: np.unique(df[c].drop_nulls().cast(pl.Float64).to_numpy()) for c in self.columns if c in cats}
        if any(len(v) > 254 for v in self.levels.values()):
            raise ValueError("a categorical feature has more than 254 levels")
        mask = [c in self.levels for c in self.columns]
        kw = {}
        if valid is not None:
            vdf, vy, vw = valid
            kw = {"X_val": self._x(vdf), "y_val": vy, "sample_weight_val": unit_mean_weights(vw)}
            early = True
        else:
            early = self.early_stopping
        self.model = HistGradientBoostingClassifier(
            max_iter=self.max_iter, learning_rate=self.learning_rate, max_leaf_nodes=self.max_leaf_nodes,
            min_samples_leaf=self.min_samples_leaf, l2_regularization=self.l2_regularization,
            categorical_features=mask if any(mask) else None, early_stopping=early, n_iter_no_change=20,
            random_state=self.seed)
        self.model.fit(self._x(df), y, sample_weight=unit_mean_weights(w), **kw)
        return self

    def predict_proba(self, df: pl.DataFrame) -> np.ndarray:
        return _clip(self.model.predict_proba(self._x(df))[:, 1])


class HierClimatology(Forecaster):
    """B0 as specified (A6): event rate by age band x origin subfield x target subfield, shrunk towards the
    origin-field x target-field rate, which is shrunk towards the distance-class x age-band rate.

    Each level adds `kappa` pseudo-events at its parent's rate, so a cell with few weighted rows stays near its
    parent. kappa is chosen on the validation origin.
    """
    name = "b0_climatology"

    def __init__(self, kappa: float = 2.0) -> None:
        self.kappa = kappa

    @staticmethod
    def _keys(df: pl.DataFrame) -> pl.DataFrame:
        band = pl.col("ctl_age_months") // 24
        return df.select(
            (pl.col("ctl_distance") * 100 + band).alias("k0"),
            ((pl.col("origin_field") * 1000 + pl.col("ctl_target_field")) * 100 + band).alias("k1"),
            ((pl.col("ctl_origin_subfield") * 100000 + pl.col("ctl_target_subfield")) * 100 + band).alias("k2"))

    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray, valid=None) -> "HierClimatology":
        w = unit_mean_weights(w)
        self.base = float(np.average(y, weights=w))
        k = self._keys(df).with_columns(pl.Series("w", w), pl.Series("wy", w * y), pl.lit(self.base).alias("parent"))
        self.tables: list[pl.DataFrame] = []
        for i, key in enumerate(("k0", "k1", "k2")):
            # every child cell has exactly one parent cell, so the parent rate is constant within a cell
            tab = (k.group_by(key).agg(pl.col("w").sum(), pl.col("wy").sum(), pl.col("parent").first())
                   .with_columns(((pl.col("wy") + self.kappa) / (pl.col("w") + self.kappa / pl.col("parent").clip(EPS)))
                                 .alias(f"r{i}")).select(key, f"r{i}"))
            self.tables.append(tab)
            k = k.join(tab, on=key, how="left").with_columns(pl.col(f"r{i}").alias("parent")).drop(f"r{i}")
        return self

    def predict_proba(self, df: pl.DataFrame) -> np.ndarray:
        k = self._keys(df).with_row_index("_i")
        q = pl.lit(self.base)
        for i, (key, tab) in enumerate(zip(("k0", "k1", "k2"), self.tables)):
            k = k.join(tab, on=key, how="left")
            q = pl.coalesce(pl.col(f"r{i}"), q)            # an unseen cell falls back to its parent level
        return _clip(k.sort("_i").select(q.alias("q"))["q"].to_numpy())


def ladder(seed: int) -> list[Forecaster]:
    return [Climatology(), Gravity(), BoostedTrees(seed)]
