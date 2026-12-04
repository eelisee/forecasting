"""Isotonic recalibration (Part A, A6) and calibration diagnostics.

The map is fitted on the unsampled rows of the validation origin. With rare events, plain isotonic regression
gives probability zero to low-forecast blocks without events, and a single later event there would make the log
score infinite. Each block's rate is therefore pooled with a prior worth `prior_events` expected events. The
prior is centred on the block's mean forecast times the overall observed/expected ratio, so it keeps the raw
forecasts' ranking but not their level. Monotonicity is restored afterwards.
"""
from __future__ import annotations

import numpy as np
from sklearn.isotonic import IsotonicRegression
from sklearn.linear_model import LogisticRegression

EPS = 1e-7


def _logit(q: np.ndarray) -> np.ndarray:
    q = np.clip(q, EPS, 1 - EPS)
    return np.log(q / (1 - q))


class IsotonicCalibrator:
    def __init__(self, prior_events: float = 2.0) -> None:
        self.prior_events = prior_events

    def fit(self, q: np.ndarray, y: np.ndarray, w: np.ndarray) -> "IsotonicCalibrator":
        q, y, w = (np.asarray(a, dtype=float) for a in (q, y, w))
        w = w / w.mean()
        iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(q, y, sample_weight=w)
        level = iso.predict(q)
        ratio = float((w * y).sum() / max((w * q).sum(), EPS))
        xs, rates, ws = [], [], []
        for v in np.unique(level):                       # one block per fitted level
            m = level == v
            sw, qbar = w[m].sum(), float(np.average(q[m], weights=w[m]))
            prior = min(max(qbar * ratio, EPS), 1 - EPS)
            n0 = self.prior_events / prior
            xs.append(qbar)
            rates.append((float((w[m] * y[m]).sum()) + n0 * prior) / (sw + n0))
            ws.append(sw + n0)
        self.iso_ = IsotonicRegression(y_min=EPS, y_max=1 - EPS, out_of_bounds="clip").fit(
            np.array(xs), np.array(rates), sample_weight=np.array(ws))
        return self

    def transform(self, q: np.ndarray) -> np.ndarray:
        return np.clip(self.iso_.predict(np.asarray(q, dtype=float)), EPS, 1 - EPS)


def calibration_line(q: np.ndarray, y: np.ndarray, w: np.ndarray) -> dict[str, float]:
    """Calibration intercept and slope: logistic regression of the outcome on logit(q). Ideal: 0 and 1."""
    x = _logit(np.asarray(q, dtype=float)).reshape(-1, 1)
    w = np.asarray(w, dtype=float) / np.mean(w)
    m = LogisticRegression(C=np.inf, max_iter=1000).fit(x, y, sample_weight=w)
    slope = float(m.coef_[0, 0])
    # intercept with the slope fixed at 1 ("calibration-in-the-large"), by one-dimensional Newton steps
    a, off = 0.0, x.ravel()
    for _ in range(50):
        p = 1 / (1 + np.exp(-(off + a)))
        g, h = float(np.sum(w * (y - p))), float(np.sum(w * p * (1 - p)))
        a += g / max(h, 1e-12)
        if abs(g) < 1e-10:
            break
    return {"calib_intercept": a, "calib_slope": slope}


def reliability_curve(q: np.ndarray, y: np.ndarray, w: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """CORP reliability curve: the isotonic (PAV) fit of the outcome on the forecast, at the distinct forecasts."""
    q, y, w = (np.asarray(a, dtype=float) for a in (q, y, w))
    iso = IsotonicRegression(y_min=0.0, y_max=1.0, out_of_bounds="clip").fit(q, y, sample_weight=w)
    xs = np.unique(q)
    return xs, iso.predict(xs)
