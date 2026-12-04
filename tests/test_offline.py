"""Offline guarantee: building features and evaluating need no network, and DFX_OFFLINE refuses live requests."""
import socket

import pytest

from dfx.errors import SourceError
from dfx.offline import build_features_table, evaluate_run, features_path
from dfx.pipeline import run_dryrun
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS


def test_offline_mode_serves_the_cache_and_refuses_everything_else(settings, monkeypatch):
    fake = FakeOpenAlex(n_works=300)
    c = OpenAlexClient(settings.source, settings.data_root, transport=fake.transport(), api_key="k", sleep=lambda s: None)
    q = {"filter": "publication_year:2010", "per_page": 1, "select": "id"}
    c.get("/works", q)
    monkeypatch.setenv("DFX_OFFLINE", "1")
    assert c.get("/works", q) and c.hits == 1                     # cached: served
    with pytest.raises(SourceError, match="Offline mode"):
        c.get("/works", {**q, "filter": "publication_year:2011"})
    assert fake.requests == 1                                      # nothing else was sent


def test_build_and_evaluate_run_with_the_network_switched_off(settings, monkeypatch):
    assert run_dryrun(settings, fixture=True, echo=lambda m: None, config_dir=CONFIGS)["passed"]
    def no_network(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", no_network)
    monkeypatch.setattr(socket, "create_connection", no_network)
    monkeypatch.setenv("DFX_OFFLINE", "1")
    before = read_table(Paths(settings.data_root).table("panel", "pairs")).height
    path = build_features_table(settings, rebuild_panel=True, echo=lambda m: None)
    assert path == features_path(Paths(settings.data_root)) and read_table(path).height == before
    assert (Paths(settings.data_root).root / "features" / "features.parquet").exists()   # the old table is kept
    settings.evaluation.test_origins = [2017]
    out = evaluate_run(settings, "C", 1, with_m2=False, ablation=False, n_boot=10, echo=lambda m: None)
    assert (out / "pooled.csv").exists() and (out / "metrics.csv").exists()
