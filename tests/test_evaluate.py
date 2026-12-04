"""The evaluation check catches numerically unsound models instead of letting clipping hide them."""
import numpy as np
import polars as pl

from dfx import evaluate
from dfx.models import EPS, Climatology, Forecaster, Gravity


class Inverted(Forecaster):
    """A deliberately broken model: certain forecasts, ranked the wrong way round."""
    name = "inverted"

    def fit(self, df, y, w):
        return self

    def predict_proba(self, df):
        return np.where(df["exp_log_n"].to_numpy() > 0, EPS, 1 - EPS)


def synthetic_features(seed: int = 5) -> pl.DataFrame:
    rng = np.random.default_rng(seed)
    n_per_origin, origins = 3000, range(2012, 2019)
    rows = []
    for t in origins:
        x = rng.normal(size=n_per_origin)
        p = 1 / (1 + np.exp(-(-4.0 + 1.5 * x)))
        rows.append(pl.DataFrame({
            "paper_id": rng.integers(1, 400, n_per_origin), "subfield_id": np.arange(n_per_origin),
            "origin_year": np.full(n_per_origin, t), "weight": rng.choice([1510.0, 9800.0], n_per_origin),
            "y_C_h1": (rng.uniform(size=n_per_origin) < p).astype(np.int8),
            "y_A_h1": (rng.uniform(size=n_per_origin) < p / 2).astype(np.int8),
            "ctl_distance": rng.integers(0, 3, n_per_origin), "ctl_age_months": rng.integers(0, 96, n_per_origin),
            "exp_log_n": x, "pop_log_cites": rng.normal(size=n_per_origin)}))
    return pl.concat(rows)


def test_forecast_problems_rules():
    sound = {"train_auc": 0.72, "share_at_bounds": 0.0}
    assert evaluate.forecast_problems(sound) == []
    assert evaluate.forecast_problems({**sound, "train_auc": 0.49})
    assert evaluate.forecast_problems({**sound, "share_at_bounds": 0.01})
    assert evaluate.forecast_problems({**sound, "share_at_bounds": evaluate.MAX_SHARE_AT_BOUNDS}) == []


def test_rolling_origin_flags_only_the_broken_model(settings, tmp_path, monkeypatch):
    monkeypatch.setattr(evaluate, "ladder", lambda seed: [Climatology(), Gravity(), Inverted()])
    metrics, _ = evaluate.rolling_origin(synthetic_features(), settings, tmp_path)
    done = [m for m in metrics if m.get("model")]
    assert {m["test_origin"] for m in done} == set(settings.evaluation.test_origins)
    flagged = {m["model"] for m in done if evaluate.forecast_problems(m)}
    assert flagged == {"inverted"}
    broken = [m for m in done if m["model"] == "inverted"]
    assert all(m["train_auc"] < 0.5 and m["share_at_bounds"] == 1.0 for m in broken)
    # clipping keeps these probabilities strictly inside (0, 1): the old check alone would have passed them
    assert all(0 < m["min_q"] and m["max_q"] < 1 for m in broken)
