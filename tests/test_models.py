"""The boosted model depends only on relative sample weights (the fault found in the real dry run)."""
import numpy as np
import polars as pl
import pytest
from sklearn.metrics import roc_auc_score

from dfx.models import EPS, BoostedTrees, unit_mean_weights


def rare_event_data(n: int = 20000, seed: int = 3):
    """About 1% events, and weights on the scale of the dry run's inverse inclusion probabilities."""
    rng = np.random.default_rng(seed)
    x1, x2 = rng.normal(size=n), rng.normal(size=n)
    p = 1 / (1 + np.exp(-(-6.0 + 1.5 * x1 + 1.0 * x2)))
    y = (rng.uniform(size=n) < p).astype(float)
    w = rng.choice([1510.0, 4200.0, 9800.0, 23489.0], size=n)
    df = pl.DataFrame({"exp_log_n": x1, "pop_log_cites": x2, "ctl_age_months": rng.uniform(0, 96, n),
                       "lex_similarity": rng.normal(size=n)})
    return df, y, w


def test_unit_mean_weights_keeps_ratios_and_rejects_bad_weights():
    w = np.array([1510.0, 3020.0, 23489.0])
    u = unit_mean_weights(w)
    assert u.mean() == pytest.approx(1.0)
    assert u[1] / u[0] == pytest.approx(2.0)
    for bad in (np.array([1.0, -1.0]), np.array([1.0, np.nan]), np.zeros(3), np.array([])):
        with pytest.raises(ValueError):
            unit_mean_weights(bad)


@pytest.mark.parametrize("c", [1e-3, 7.3, 1000.0])
def test_boosted_fit_does_not_depend_on_weight_scale(c):
    df, y, w = rare_event_data()
    a = BoostedTrees(20261116).fit(df, y, w)
    b = BoostedTrees(20261116).fit(df, y, c * w)
    # same fitted objective: same number of boosting iterations and the same loss path
    assert a.model.n_iter_ == b.model.n_iter_
    np.testing.assert_allclose(a.model.train_score_, b.model.train_score_, rtol=1e-6)
    np.testing.assert_allclose(a.model.validation_score_, b.model.validation_score_, rtol=1e-6)
    # same forecasts
    np.testing.assert_allclose(a.predict_proba(df), b.predict_proba(df), rtol=1e-6, atol=1e-10)


def test_boosted_fit_with_large_weights_discriminates_and_avoids_the_bounds():
    df, y, w = rare_event_data()
    q = BoostedTrees(20261116).fit(df, y, w).predict_proba(df)
    assert roc_auc_score(y, q, sample_weight=w) > 0.8
    assert np.mean((q <= EPS) | (q >= 1 - EPS)) == 0.0


def test_gravity_is_unpenalised_and_independent_of_the_weight_scale():
    """Regression test for the 20 Nov 2026 change to C = inf (decisions log)."""
    import warnings
    from sklearn.exceptions import ConvergenceWarning
    from sklearn.linear_model import LogisticRegression
    from sklearn.pipeline import make_pipeline
    from sklearn.preprocessing import StandardScaler
    from dfx.models import Gravity
    df, y, w = rare_event_data()
    df = df.with_columns(pl.Series("ctl_distance", np.random.default_rng(4).integers(0, 3, df.height)))
    with warnings.catch_warnings():
        warnings.simplefilter("error", ConvergenceWarning)
        qs = [Gravity().fit(df, y, c * w).predict_proba(df) for c in (1.0, 1 / w.mean(), 1000.0)]
    assert np.isinf(Gravity().fit(df, y, w).model[-1].C)
    for q in qs[1:]:
        np.testing.assert_allclose(q, qs[0], rtol=1e-7)
    # the previous version (C = 1 with raw weights in the thousands) is the same model in practice
    g = Gravity()
    old = make_pipeline(StandardScaler(), LogisticRegression(max_iter=500))
    old.fit(g._x(df), y, logisticregression__sample_weight=w)
    np.testing.assert_allclose(old.predict_proba(g._x(df))[:, 1], qs[0], rtol=1e-4)


def test_boosted_trees_tolerates_a_feature_never_observed_in_training():
    """Regression (20 Nov 2026): a feature that is missing in every training row (e.g. a growth feature at early
    origins) crashed scikit-learn's binning. It is now left out and recorded; prediction still works when the
    column is observed later."""
    import numpy as np
    import polars as pl
    from dfx.models import BoostedTrees
    rng = np.random.default_rng(0)
    n = 400
    df = pl.DataFrame({"ctl_a": rng.normal(size=n), "exp_never": [None] * n}, schema={"ctl_a": pl.Float64, "exp_never": pl.Float64})
    y = (rng.random(n) < 0.3).astype(int)
    m = BoostedTrees(max_iter=10).fit(df, y, np.ones(n))
    assert m.dropped == ["exp_never"] and m.columns == ["ctl_a"]
    later = df.with_columns(pl.lit(1.0).alias("exp_never"))
    p = m.predict_proba(later)
    assert p.shape == (n,) and np.all((p > 0) & (p < 1))


def test_channel_glm_extrapolates_linearly_by_default_and_clamps_only_when_asked():
    """Development diagnostic 20 Nov 2026: a 96-author paper (training maximum 23) received q = 0.985 from the
    unlimited linear tail of the author-count spline. The specification (default) is unchanged; clamp=True is
    the labelled sensitivity option (decision register D10)."""
    import numpy as np
    import polars as pl
    from dfx.glm import ChannelGLM
    rng = np.random.default_rng(1)
    n = 3000
    na = rng.integers(1, 24, n).astype(float)
    df = pl.DataFrame({"ctl_n_authors": na, "ctl_target_subfield": np.full(n, 1101), "ctl_origin_subfield": np.full(n, 2604),
                       "origin_field": np.full(n, 26), "ctl_target_field": np.full(n, 11)})
    y = (rng.random(n) < 1 / (1 + np.exp(-(-4 + 0.15 * na)))).astype(int)
    far = df.head(1).with_columns(pl.lit(96.0).alias("ctl_n_authors"))
    edge = df.head(1).with_columns(pl.lit(float(na.max())).alias("ctl_n_authors"))
    spec = ChannelGLM((), C=10.0).fit(df, y, np.ones(n))
    clamped = ChannelGLM((), C=10.0, clamp=True).fit(df, y, np.ones(n))
    assert spec.predict_proba(far)[0] > spec.predict_proba(edge)[0] + 0.2          # linear tail, unlimited
    assert np.isclose(clamped.predict_proba(far)[0], clamped.predict_proba(edge)[0])  # constant beyond range
    assert np.allclose(spec.predict_proba(df), clamped.predict_proba(df))          # identical inside the range
