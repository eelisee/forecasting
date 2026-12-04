"""The university evaluation runner on the synthetic corpus: protocol integrity, outputs, ablation identities."""
import json

import numpy as np
import polars as pl
import pytest

from dfx import experiment
from dfx.errors import ProtocolError
from dfx.pipeline import run_dryrun
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS


@pytest.fixture(scope="module")
def fixture_features(tmp_path_factory):
    from dfx.config import load_settings
    root = tmp_path_factory.mktemp("exp")
    s = load_settings("dryrun", CONFIGS, data_root=root)
    assert run_dryrun(s, fixture=True, echo=lambda m: None, config_dir=CONFIGS)["passed"]
    return s, read_table(Paths(s.data_root).table("features", "features"))


def test_split_respects_the_protocol(fixture_features):
    s, feat = fixture_features
    data = feat.filter(pl.col("y_C_h1").is_not_null())
    parts = experiment.split(data, "y_C_h1", 2017, 1, 20, 0)
    assert parts["tr1"]["origin_year"].max() == 2015 and parts["va"]["origin_year"].unique().to_list() == [2016]
    assert parts["tr2"]["origin_year"].max() == 2016 and parts["te"]["origin_year"].unique().to_list() == [2017]
    assert parts["va"].height == data.filter(pl.col("origin_year") == 2016).height          # never sampled
    per = parts["tr2"].filter(pl.col("y_C_h1") == 0).group_by("paper_id", "origin_year").len()
    assert per["len"].max() <= 20
    for name in ("tr1", "tr2"):        # training weight = paper weight x inverse non-event inclusion probability
        d = parts[name]
        np.testing.assert_allclose(d["_w"].to_numpy(), (d["weight"] * d["w_sample"]).to_numpy())
    for name in ("va", "te"):          # validation and test rows: paper weight only, no sampling
        assert "w_sample" not in parts[name].columns
        np.testing.assert_array_equal(parts[name]["_w"].to_numpy(), parts[name]["weight"].to_numpy())


def test_run_writes_all_outputs_and_the_ablation_is_consistent(fixture_features, tmp_path):
    s, feat = fixture_features
    res = experiment.run(feat, s, tmp_path / "run", test_origins=[2016, 2017], n_boot=30, echo=lambda m: None)
    for f in ("metrics.csv", "pooled.csv", "ablation.csv", "reliability.parquet", "predictions.parquet", "run.json"):
        assert (tmp_path / "run" / f).exists()
    m = res["metrics"]
    assert set(m["model"]) >= {"b0_climatology", "b1_gravity", "m2_boosted", "m1[base]",
                               "m1[social+citation+semantic]"} and m.height == 2 * 2 * 11
    assert m["log_score"].is_finite().all() and (m["share_at_bounds"] == 0).all()
    ab = res["ablation"].filter(pl.col("forecast") == "cal")
    total = ab.filter(pl.col("channel") == "all three")["first_in"][0]
    shap = ab.filter(pl.col("channel") != "all three")["shapley"].sum()
    assert shap == pytest.approx(total, abs=1e-9)                   # Shapley values add up to the joint gain
    for r in ab.filter(pl.col("channel") != "all three").iter_rows(named=True):
        assert r["first_in_lo"] <= r["first_in"] <= r["first_in_hi"]
    pooled = res["pooled"].filter(pl.col("model") == "b1_gravity")
    assert np.allclose(pooled["skill_vs_b1"].to_numpy(), 0.0)
    assert json.loads((tmp_path / "run" / "run.json").read_text())["test_origins"] == [2016, 2017]


def test_run_refuses_confirmation_origins(fixture_features, tmp_path):
    s, feat = fixture_features
    with pytest.raises(ProtocolError):
        experiment.run(feat, s, tmp_path / "x", test_origins=[2018, 2019], n_boot=5, echo=lambda m: None)
    assert not (tmp_path / "x").exists()


def test_m1_contributions_add_up_to_the_linear_predictor(fixture_features):
    from dfx.glm import ChannelGLM
    s, feat = fixture_features
    d = feat.filter(pl.col("y_C_h1").is_not_null() & (pl.col("origin_year") <= 2016))
    m = ChannelGLM(C=0.1).fit(d, d["y_C_h1"].to_numpy().astype(float), d["weight"].to_numpy())
    parts = m.contributions(d)
    eta = sum(parts.values())
    q = m.predict_proba(d)
    np.testing.assert_allclose(1 / (1 + np.exp(-eta)), q, rtol=1e-6, atol=1e-12)
    assert set(parts) == {"intercept", "controls", "social", "citation", "semantic"}


EX_ANTE_BASE = {"ctl_age_months", "ctl_distance", "ctl_n_refs", "ctl_n_authors", "ctl_pub_month", "ctl_no_abstract",
                "ctl_no_known_refs", "ctl_no_authors", "ctl_many_authors", "ctl_date_jan1", "exp_log_n", "exp_growth3"}
EX_ANTE_CHANNELS = {"social": {"team_log_prior_works", "team_share_subfield", "team_share_field", "team_any_subfield",
                               "team_diversity"},
                    "citation": {"ref_share_subfield", "ref_share_field", "ref_diversity"},
                    "semantic": {"lex_similarity", "lex_rank", "lex_unavailable"}}


def test_ex_ante_m1_uses_exactly_the_documented_columns(fixture_features):
    """The column lists here are the ones stated in docs/university_model_design.md, section 4."""
    from dfx.glm import ChannelGLM
    s, feat = fixture_features
    d = feat.filter(pl.col("y_A_h1").is_not_null() & (pl.col("origin_year") <= 2016))
    y, w = d["y_A_h1"].to_numpy().astype(float), d["weight"].to_numpy()
    full = ChannelGLM(timing="ex_ante").fit(d, y, w)
    assert set(full.columns) == EX_ANTE_BASE | set().union(*EX_ANTE_CHANNELS.values())
    assert not any(c.startswith(("pop_", "car_", "step_")) for c in full.columns)
    for ch, cols in EX_ANTE_CHANNELS.items():
        assert set(ChannelGLM((ch,), timing="ex_ante").fit(d, y, w).columns) == EX_ANTE_BASE | cols
    assert {c for c in ChannelGLM(timing="all").fit(d, y, w).columns} >= {"pop_log_cites", "car_log_self_cites",
                                                                         "step_soft_exposure"}


def test_ex_ante_run_is_separate_and_labelled(fixture_features, tmp_path):
    s, feat = fixture_features
    res = experiment.run(feat, s, tmp_path / "ex", outcomes=("A",), test_origins=[2017], n_boot=10,
                         echo=lambda m: None, timing="ex_ante")
    models = set(res["metrics"]["model"])
    assert models == {"b0_climatology"} | {sp.name for sp in experiment.ablation_specs()}
    assert (res["metrics"]["feature_timing"] == "ex_ante").all() and (res["ablation"]["feature_timing"] == "ex_ante").all()
    assert json.loads((tmp_path / "ex" / "run.json").read_text())["feature_timing"] == "ex_ante"
    with pytest.raises(ValueError):
        experiment.run(feat, s, tmp_path / "bad", timing="ex_ante", ablation=False, echo=lambda m: None)
