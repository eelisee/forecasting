"""Non-event sampling keeps weighted totals; calibration recovers known probabilities (B10)."""
import numpy as np
import polars as pl
import pytest

from dfx.calibrate import EPS, IsotonicCalibrator, calibration_line, reliability_curve
from dfx.sampling import quotas, sample_nonevents


def candidate_sets(n_papers=300, origins=(2014, 2015), seed=0):
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(n_papers):
        for t in origins:
            for g in range(60):
                dc = 0 if g < 8 else (1 if g < 25 else 2)
                p_true = [0.05, 0.01, 0.002][dc] * (1 + (p % 3))
                rows.append((p, g, t, dc, float(1 + p % 4), int(rng.random() < p_true)))
    return pl.DataFrame(rows, orient="row", schema=["paper_id", "subfield_id", "origin_year", "distance_class",
                                                     "weight", "y"])


def test_quotas_are_equal_across_distance_classes():
    assert quotas(20) == [7, 7, 6] and sum(quotas(21)) == 21


def test_sampling_keeps_events_and_weighted_totals():
    full = candidate_sets()
    s = sample_nonevents(full, "y", 20, seed=3)
    assert s.filter(pl.col("y") == 1).height == full["y"].sum()               # every event kept
    per = s.filter(pl.col("y") == 0).group_by("paper_id", "origin_year", "distance_class").len()
    assert per["len"].max() <= 7
    # weighted counts of non-events per paper-origin and class are exact; so is the weighted event rate
    w_full = full.group_by("distance_class").agg((pl.col("weight")).sum()).sort("distance_class")["weight"]
    w_samp = s.group_by("distance_class").agg((pl.col("weight") * pl.col("w_sample")).sum()).sort("distance_class")
    np.testing.assert_allclose(w_samp.to_series(1).to_numpy(), w_full.to_numpy())
    rate_full = np.average(full["y"], weights=full["weight"])
    rate_s = np.average(s["y"], weights=s["weight"] * s["w_sample"])
    assert rate_s == pytest.approx(rate_full)
    assert s.equals(sample_nonevents(full, "y", 20, seed=3))                 # deterministic


def test_calibrator_recovers_a_known_distortion_and_never_returns_zero():
    rng = np.random.default_rng(7)
    n = 200_000
    p = np.exp(rng.normal(-7.0, 1.2, n)).clip(1e-6, 0.3)
    y = (rng.random(n) < p).astype(float)
    q_raw = np.clip(3.0 * p, 0, 0.99)                                          # forecasts three times too high
    cal = IsotonicCalibrator().fit(q_raw, y, np.ones(n))
    y2 = (rng.random(n) < p).astype(float)
    q_cal = cal.transform(q_raw)
    assert q_cal.min() > 0                                                     # no zero probabilities
    o_e_raw, o_e_cal = y2.sum() / q_raw.sum(), y2.sum() / q_cal.sum()
    assert o_e_raw < 0.4 and abs(o_e_cal - 1) < 0.1
    ll = lambda q: -np.mean(y2 * np.log(q) + (1 - y2) * np.log(1 - q))       # noqa: E731
    assert ll(q_cal) < ll(np.clip(q_raw, EPS, 1 - EPS))


def test_calibration_line_and_reliability_on_perfect_forecasts():
    rng = np.random.default_rng(2)
    p = rng.uniform(0.01, 0.3, 100_000)
    y = (rng.random(p.size) < p).astype(float)
    line = calibration_line(p, y, np.ones(p.size))
    assert abs(line["calib_intercept"]) < 0.05 and abs(line["calib_slope"] - 1) < 0.05
    xs, ys = reliability_curve(p, y, np.ones(p.size))
    assert np.all(np.diff(ys) >= 0) and np.mean(np.abs(ys - xs)) < 0.02


def small_class_world(seed=1):
    """Per paper-origin: 5 same-field, 20 same-domain and 40 cross-domain subfields; a few events."""
    rng = np.random.default_rng(seed)
    rows = []
    for p in range(40):
        for t in (2014, 2015):
            for g in range(65):
                dc = 0 if g < 5 else (1 if g < 25 else 2)
                rows.append((p, g, t, dc, 2.0 + p % 3, int(rng.random() < 0.03), float(rng.normal())))
    return pl.DataFrame(rows, orient="row", schema=["paper_id", "subfield_id", "origin_year", "distance_class",
                                                     "weight", "y", "x"])


def test_inclusion_probabilities_and_weights_are_exact_per_cell():
    full = small_class_world()
    s = sample_nonevents(full, "y", 20, seed=5)
    cells = ["paper_id", "origin_year", "distance_class"]
    avail = full.filter(pl.col("y") == 0).group_by(cells).agg(pl.len().alias("n"))
    got = (s.filter(pl.col("y") == 0).group_by(cells)
           .agg(pl.len().alias("k"), pl.col("w_sample").min().alias("wmin"), pl.col("w_sample").max().alias("wmax")))
    t = avail.join(got, on=cells, how="left").with_columns(
        pl.col("distance_class").replace_strict([0, 1, 2], [7, 7, 6]).alias("quota"))
    assert t.select((pl.col("k") == pl.min_horizontal("n", "quota")).all()).item()   # 7 / 7 / 6, or the whole cell
    assert (t["wmin"] == t["wmax"]).all()
    np.testing.assert_allclose(t["wmin"].to_numpy(), (t["n"] / t["k"]).to_numpy())  # w = 1 / inclusion probability
    small = t.filter(pl.col("distance_class") == 0)                         # 5 subfields < quota 7: taken whole
    assert (small["k"] == small["n"]).all() and (small["wmin"] == 1.0).all()
    assert (s.filter(pl.col("y") == 1)["w_sample"] == 1.0).all()
    assert s.filter(pl.col("y") == 1).height == full["y"].sum()


def test_weighted_sums_are_unbiased_over_repeated_sampling():
    full = small_class_world()
    target = float((full["weight"] * full["x"]).sum())
    est = [float((s["weight"] * s["w_sample"] * s["x"]).sum())
           for s in (sample_nonevents(full, "y", 20, seed=k) for k in range(300))]
    se = np.std(est) / np.sqrt(len(est))
    assert abs(np.mean(est) - target) < 4 * se                               # Horvitz-Thompson: unbiased
