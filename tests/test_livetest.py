"""Live-test mode (sample.target_ids) on the synthetic corpus: only the listed paper, population checks, full
pipeline, interruption and resume without paying twice, offline rebuild. No real request is made."""
import pytest

from dfx.config import load_settings
from dfx.errors import DataContractError
from dfx.harvest import Harvester
from dfx.offline import build_features_table
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS


def _client(s, fake, stop_after=None):
    t = fake.transport()
    calls = {"n": 0}
    orig = t.handle_request

    def handle(req):
        calls["n"] += 1
        if stop_after is not None and calls["n"] > stop_after:
            raise KeyboardInterrupt("simulated interruption")
        return orig(req)
    t.handle_request = handle
    return OpenAlexClient(s.source, s.data_root, transport=t, api_key="fixture-key", sleep=lambda x: None), calls


def _setup(tmp_path, eligible=True):
    fake = FakeOpenAlex()
    s = load_settings("livetest", CONFIGS, data_root=tmp_path)
    s.source.max_requests_per_second = 1000
    s.sample.atlas_text_per_subfield = 5
    ok = sorted(w for w, r in fake.works.items() if r["type"] == "article" and r["field"] in (26, 31)
                and 2010 <= r["year"] <= 2014 and r["refs"] and r["authors"])
    bad = sorted(w for w, r in fake.works.items() if r["type"] == "article" and r["field"] not in (26, 31))
    s.sample.target_ids = [ok[0] if eligible else bad[0]]
    return s, fake


def test_a_paper_outside_the_population_stops_the_harvest(tmp_path):
    s, fake = _setup(tmp_path, eligible=False)
    c, _ = _client(s, fake)
    with pytest.raises(DataContractError, match="outside the study population"):
        Harvester(s, c, Paths(s.data_root), lambda m: None).run()


def test_listed_paper_full_pipeline_interrupted_resumed_and_rebuilt_offline(tmp_path, monkeypatch):
    s, fake = _setup(tmp_path)
    # uninterrupted reference run in a separate data root: how many requests the test needs
    s_ref = load_settings("livetest", CONFIGS, data_root=tmp_path / "ref")
    s_ref.source.max_requests_per_second, s_ref.sample.atlas_text_per_subfield = 1000, 5
    s_ref.sample.target_ids = s.sample.target_ids
    ref, calls_ref = _client(s_ref, fake)
    Harvester(s_ref, ref, Paths(s_ref.data_root), lambda m: None).run()
    total = calls_ref["n"]
    assert total > 10
    # interrupted after 60% of the requests, then resumed by running the same stages again
    c1, calls1 = _client(s, fake, stop_after=int(total * 0.6))
    with pytest.raises(KeyboardInterrupt):
        Harvester(s, c1, Paths(s.data_root), lambda m: None).run()
    c2, calls2 = _client(s, fake)
    Harvester(s, c2, Paths(s.data_root), lambda m: None).run()
    assert calls1["n"] + calls2["n"] == total + 1                # only the unanswered request is sent again
    paid = c2.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0]
    assert paid == total                                         # every request paid exactly once
    t = read_table(Paths(s.data_root).table("normalized", "targets"))
    assert t["paper_id"].to_list() == s.sample.target_ids and t["weight"].to_list() == [1.0]
    # a third run sends nothing; the offline rebuild works with the network switched off
    c3, calls3 = _client(s, fake)
    Harvester(s, c3, Paths(s.data_root), lambda m: None).run()
    assert calls3["n"] == 0
    monkeypatch.setenv("DFX_OFFLINE", "1")
    feat = read_table(build_features_table(s, rebuild_panel=True, echo=lambda m: None))
    assert feat["paper_id"].unique().to_list() == s.sample.target_ids and feat.height > 0
