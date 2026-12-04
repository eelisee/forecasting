"""Safeguards added for the large run (21 Nov 2026): bounded retries with jitter after network failures,
field-year exclusion (decision D1) and flags for forecasts outside the training range (decision D10)."""
import httpx
import numpy as np
import polars as pl
import pytest

from dfx.config import load_settings
from dfx.errors import SourceError
from dfx.glm import ChannelGLM
from dfx.harvest import Harvester
from dfx.pipeline import make_client
from dfx.sources.openalex import OpenAlexClient
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS


def test_network_failures_are_retried_with_bounded_jittered_backoff(tmp_path):
    s = load_settings("dryrun", CONFIGS, data_root=tmp_path)
    s.source.max_retries, s.source.max_backoff_s, s.source.max_requests_per_second = 5, 4.0, 1e6
    calls, waits = {"n": 0}, []

    def flaky(req):
        calls["n"] += 1
        if calls["n"] <= 3:
            raise httpx.ConnectError("network down")
        return httpx.Response(200, json={"meta": {"count": 1, "cost_usd": 0.0001}, "results": []})
    c = OpenAlexClient(s.source, s.data_root, transport=httpx.MockTransport(flaky), api_key="k", sleep=waits.append)
    c.get("/works", {"filter": "x"})
    assert calls["n"] == 4 and len(waits) == 3
    assert all(d <= w <= 1.5 * d for w, d in zip(waits, [1.0, 2.0, 4.0]))       # 1, 2, 4 s plus at most 50%
    assert c.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 1          # paid once
    down = OpenAlexClient(s.source, tmp_path / "b", transport=httpx.MockTransport(
        lambda r: (_ for _ in ()).throw(httpx.ReadTimeout("timeout"))), api_key="k", sleep=lambda x: None)
    with pytest.raises(SourceError, match="after 5 attempts"):
        down.get("/works", {"filter": "y"})
    assert down.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 0       # nothing recorded or charged


def test_excluded_field_years_are_not_sampled(tmp_path):
    s = load_settings("dryrun", CONFIGS, data_root=tmp_path / "dryrun_fixture")
    s.sample.exclude_field_years = [(26, 2015)]
    s.harvest.stages = ["subfields", "targets"]
    Harvester(s, make_client(s, True), Paths(s.data_root), lambda m: None).run()
    t = read_table(Paths(s.data_root).table("normalized", "targets"))
    assert t.filter((pl.col("field_id") == 26) & (pl.col("pub_year") == 2015)).height == 0
    assert t.filter((pl.col("field_id") == 26) & (pl.col("pub_year") == 2016)).height > 0


def test_forecasts_outside_the_training_range_are_flagged_not_changed():
    rng = np.random.default_rng(2)
    n = 2000
    df = pl.DataFrame({"ctl_n_authors": rng.integers(1, 24, n).astype(float), "ctl_target_subfield": np.full(n, 1101),
                       "ctl_origin_subfield": np.full(n, 2604), "origin_field": np.full(n, 26), "ctl_target_field": np.full(n, 11)})
    y = (rng.random(n) < 0.2).astype(int)
    m = ChannelGLM((), C=1.0).fit(df, y, np.ones(n))
    new = pl.concat([df.head(3), df.head(1).with_columns(pl.lit(96.0).alias("ctl_n_authors"))])
    assert m.outside_support(new).tolist() == [False, False, False, True]
    assert np.allclose(m.predict_proba(new)[:3], m.predict_proba(df.head(3)))
