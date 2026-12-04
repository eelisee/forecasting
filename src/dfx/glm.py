"""M1: the interpretable channel model (Part A, A6), university form.

Penalised logistic regression (the logit fallback that specification B2 allows) on
- the base: controls, exposure and popularity, with penalised effects of the target subfield, the origin subfield
  and the origin-field x target-field pair;
- any subset of the Social, Citation and Semantic channels.
Continuous features enter as restricted cubic splines (linear beyond the outer knots); binary features linearly;
small discrete features (at most 12 values) as indicators. A missing value is imputed with the training median
and flagged by its own indicator column. The model is additive across channels, so `contributions` returns each
channel's exact share of the linear predictor.
"""
from __future__ import annotations

import numpy as np
import polars as pl
import scipy.sparse as sp
from sklearn.linear_model import LogisticRegression

from dfx.features import categorical_columns, channels_of, feature_columns, timings_of
from dfx.models import EPS, Forecaster, unit_mean_weights

CHANNELS = ("social", "citation", "semantic")
TIMINGS = ("all", "ex_ante")
KNOT_QUANTILES = (0.05, 0.275, 0.5, 0.725, 0.95)


def rcs_basis(x: np.ndarray, knots: np.ndarray) -> np.ndarray:
    """Restricted cubic spline basis (Harrell): k knots give k-2 non-linear columns besides x itself."""
    k = len(knots)
    t = knots
    scale = (t[-1] - t[0]) ** 2
    cols = []
    for j in range(k - 2):
        c = (np.maximum(x - t[j], 0) ** 3
             - np.maximum(x - t[k - 2], 0) ** 3 * (t[k - 1] - t[j]) / (t[k - 1] - t[k - 2])
             + np.maximum(x - t[k - 1], 0) ** 3 * (t[k - 2] - t[j]) / (t[k - 1] - t[k - 2]))
        cols.append(c / scale)
    return np.column_stack(cols) if cols else np.empty((len(x), 0))


class ChannelGLM(Forecaster):
    def __init__(self, channels: tuple[str, ...] = CHANNELS, C: float = 1.0, timing: str = "all",
                 clamp: bool = False) -> None:
        """timing='ex_ante' keeps only blocks known at publication: controls and exposure in the base; team
        history (social), references (citation), lexical (semantic). It drops popularity, carriers and stepping
        stones, which describe diffusion already under way at the cut-off.

        clamp=True limits each continuous or binary input to the range seen in training before the spline basis,
        so that the fitted curve is constant, not linear, outside the training data. It is a labelled
        sensitivity option (decision register D10), not the specified model: the default False is the
        specification (restricted cubic splines, linear beyond the outer knots, without limit)."""
        unknown = set(channels) - set(CHANNELS)
        if unknown:
            raise ValueError(f"unknown channels {unknown}")
        if timing not in TIMINGS:
            raise ValueError(f"timing must be one of {TIMINGS}")
        self.channels, self.C, self.timing, self.clamp = tuple(channels), C, timing, clamp
        self.name = "m1_glm[" + ("+".join(c[:3] for c in self.channels) or "base") + "]"

    # ------------------------------------------------------------------ design
    def _plan(self, df: pl.DataFrame) -> None:
        cols = feature_columns(df)
        ch = channels_of(cols)
        cats = set(categorical_columns(df))
        tm = timings_of(cols)
        self.columns = [c for c in cols if c not in cats and (ch[c] == "controls" or ch[c] in self.channels)
                        and (self.timing == "all" or tm[c] == "ex_ante")]
        self.channel_of = {c: ch[c] for c in self.columns}
        self.specs: dict[str, dict] = {}
        for c in self.columns:
            v = df[c].cast(pl.Float64)
            vals = v.drop_nulls()
            spec: dict = {"median": float(vals.median()) if vals.len() else 0.0, "missing": v.null_count() > 0,
                          "lo": float(vals.min()) if vals.len() else 0.0, "hi": float(vals.max()) if vals.len() else 0.0}
            uniq = np.unique(vals.to_numpy())
            if len(uniq) <= 2:
                spec["kind"] = "linear"
            elif len(uniq) <= 12 and np.all(uniq == np.round(uniq)):
                spec["kind"], spec["levels"] = "levels", uniq[1:]
            else:
                knots = np.unique(np.quantile(vals.to_numpy(), KNOT_QUANTILES))
                spec["kind"], spec["knots"] = ("spline", knots) if len(knots) >= 3 else ("linear", None)
            self.specs[c] = spec
        self.cat_levels = {}
        for name, expr in self._cat_exprs().items():
            self.cat_levels[name] = np.unique(df.select(expr).to_series().drop_nulls().to_numpy())

    @staticmethod
    def _cat_exprs() -> dict[str, pl.Expr]:
        return {"target_subfield": pl.col("ctl_target_subfield"), "origin_subfield": pl.col("ctl_origin_subfield"),
                "field_pair": pl.col("origin_field") * 1000 + pl.col("ctl_target_field")}

    def _design(self, df: pl.DataFrame, fit: bool = False) -> tuple[sp.csr_matrix, list[str]]:
        blocks, owners = [], []
        for c in self.columns:
            s = self.specs[c]
            raw = df[c].cast(pl.Float64).to_numpy()
            miss = np.isnan(raw)
            x = np.where(miss, s["median"], raw)
            if getattr(self, "clamp", False) and s["kind"] != "levels":
                x = np.clip(x, s["lo"], s["hi"])
            if s["kind"] == "levels":
                parts = [(x == lv).astype(float) for lv in s["levels"]]
            elif s["kind"] == "spline":
                parts = [x, *rcs_basis(x, s["knots"]).T]
            else:
                parts = [x]
            if s["missing"]:
                parts.append(miss.astype(float))
            blocks.extend(parts)
            owners.extend([self.channel_of[c]] * len(parts))
        dense = np.column_stack(blocks) if blocks else np.empty((df.height, 0))
        if fit:
            self.mu, self.sd = dense.mean(axis=0), dense.std(axis=0)
            self.sd[self.sd == 0] = 1.0
        dense = (dense - self.mu) / self.sd
        mats = [sp.csr_matrix(dense)]
        for name, expr in self._cat_exprs().items():
            v = df.select(expr).to_series().to_numpy()
            levels = self.cat_levels[name]
            pos = np.searchsorted(levels, v)
            ok = (pos < len(levels)) & (levels[np.minimum(pos, len(levels) - 1)] == v)
            m = sp.csr_matrix((np.ones(ok.sum()), (np.nonzero(ok)[0], pos[ok])), shape=(df.height, len(levels)))
            mats.append(m)
            owners.extend(["controls"] * len(levels))
        return sp.hstack(mats, format="csr"), owners

    # ------------------------------------------------------------------ interface
    def fit(self, df: pl.DataFrame, y: np.ndarray, w: np.ndarray, valid=None) -> "ChannelGLM":
        self._plan(df)
        X, self.owners = self._design(df, fit=True)
        self.model = LogisticRegression(C=self.C, max_iter=3000, tol=1e-6)
        self.model.fit(X, y, sample_weight=unit_mean_weights(w))
        return self

    def predict_proba(self, df: pl.DataFrame, chunk_rows: int = 500_000) -> np.ndarray:
        # in row blocks: the design matrix of a full origin year would otherwise be held several times in memory;
        # every row is computed exactly as in one pass
        out = [self.model.predict_proba(self._design(df.slice(i, chunk_rows))[0])[:, 1]
               for i in range(0, df.height, chunk_rows)] or [np.empty(0)]
        return np.clip(np.concatenate(out), EPS, 1 - EPS)

    def outside_support(self, df: pl.DataFrame) -> np.ndarray:
        """True for rows with a continuous or binary input outside the range seen in training (decision D10):
        their forecast is an extrapolation. The forecast itself is unchanged; the flag marks it."""
        out = np.zeros(df.height, dtype=bool)
        for c in self.columns:
            s = self.specs[c]
            if s["kind"] == "levels":
                continue
            x = df[c].cast(pl.Float64).to_numpy()
            out |= ~np.isnan(x) & ((x < s["lo"]) | (x > s["hi"]))
        return out

    def contributions(self, df: pl.DataFrame) -> dict[str, np.ndarray]:
        """Exact additive split of the linear predictor: intercept plus one term per channel ('controls' = base)."""
        X, _ = self._design(df)
        coef = self.model.coef_.ravel()
        owners = np.array(self.owners)
        out = {"intercept": np.full(df.height, float(self.model.intercept_[0]))}
        for ch in ("controls", *self.channels):
            m = owners == ch
            out[ch] = np.asarray(X[:, m] @ coef[m]).ravel()
        return out
