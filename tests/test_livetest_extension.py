"""Second live test in the same data root (synthetic corpus): only new requests are paid, the cap is cumulative,
an interrupted extension resumes completely, nothing else may change, unreported costs stop the run."""
import json
import shutil

import httpx
import pytest
import yaml
from typer.testing import CliRunner

from dfx.cli import app
from dfx.config import load_settings
from dfx.errors import BudgetExhausted
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient
from tests.conftest import CONFIGS


def _ids():
    f = FakeOpenAlex()
    ok = sorted(w for w, r in f.works.items() if r["type"] == "article" and r["field"] in (26, 31)
                and 2010 <= r["year"] <= 2014 and r["refs"] and r["authors"] and r["cited_by"])
    return ok[0], ok[1]


def _cfg(tmp_path, ids, **source):
    d = tmp_path / "cfg"
    if not d.exists():
        shutil.copytree(CONFIGS, d)
    p = d / "profiles" / "livetest.yaml"
    y = yaml.safe_load(p.read_text())
    y["sample"].update(target_ids=list(ids), atlas_text_per_subfield=5, exclude_targets_of=[])
    y["source"].update(source)
    p.write_text(yaml.safe_dump(y))
    return d


def _run(tmp_path, cfg, *extra):
    env = {"DFX_DATA_ROOT": str(tmp_path / "data")}
    h = load_settings("livetest", cfg, data_root=tmp_path / "data").config_hash()
    return CliRunner().invoke(app, ["harvest", "--profile", "livetest", "--config-dir", str(cfg), "--fixture",
                                    "--approve", h, *extra], env=env)


def _ledger(tmp_path):
    import sqlite3
    db = sqlite3.connect(tmp_path / "data" / "livetest_fixture" / "raw" / "http_cache.sqlite")
    rows = db.execute("SELECT path, params, cost_usd FROM ledger").fetchall()
    return rows, db.execute("SELECT COUNT(*) FROM (SELECT path, params FROM ledger GROUP BY path, params HAVING COUNT(*) > 1)").fetchone()[0]


def test_second_paper_in_the_same_data_root_pays_only_new_requests(tmp_path):
    a, b = _ids()
    r1 = _run(tmp_path, _cfg(tmp_path, [a]))
    assert r1.exit_code == 0, r1.output
    n1 = len(_ledger(tmp_path)[0])
    r2 = _run(tmp_path, _cfg(tmp_path, [a, b], require_reported_cost=True), "--add-test-papers")
    assert r2.exit_code == 0, r2.output
    assert "Spending already recorded in this data root: $" in r2.output and "remaining under the cap" in r2.output
    rows, dups = _ledger(tmp_path)
    assert dups == 0 and 0 < len(rows) - n1 < 0.3 * n1                    # only paper-dependent requests are new
    import polars as pl
    t = pl.read_parquet(tmp_path / "data" / "livetest_fixture" / "normalized" / "targets.parquet")
    cites = pl.read_parquet(tmp_path / "data" / "livetest_fixture" / "normalized" / "cites.parquet")
    assert sorted(t["paper_id"].to_list()) == sorted([a, b])
    assert b in cites["paper_id"].to_list()                               # citing works mapped to the new paper
    r3 = _run(tmp_path, _cfg(tmp_path, [a, b], require_reported_cost=True))   # rerun: nothing new
    assert r3.exit_code == 0 and "Live requests this run: 0" in r3.output and "tables exist, skipped" in r3.output
    # an extension marked unfinished (interruption) reruns the paper-dependent stages from the cache, for free
    rec_p = tmp_path / "data" / "livetest_fixture" / "harvest_approval.json"
    rec = json.loads(rec_p.read_text()); rec["extension_complete"] = False; rec_p.write_text(json.dumps(rec))
    r4 = _run(tmp_path, _cfg(tmp_path, [a, b], require_reported_cost=True))
    assert r4.exit_code == 0 and "Live requests this run: 0" in r4.output and "citers: started" in r4.output
    assert json.loads(rec_p.read_text())["extension_complete"] is True


def test_extension_rules_and_the_cumulative_cap(tmp_path):
    a, b = _ids()
    assert _run(tmp_path, _cfg(tmp_path, [a])).exit_code == 0
    spent = sum(r[2] for r in _ledger(tmp_path)[0])
    # other settings may not change, earlier papers may not be dropped, caps may not be raised
    assert "refusing to mix" in _run(tmp_path, _cfg(tmp_path, [b]), "--add-test-papers").output
    assert "refusing to mix" in _run(tmp_path, _cfg(tmp_path, [a, b], spend_limit_usd=0.5), "--add-test-papers").output
    assert "refusing to mix" in _run(tmp_path, _cfg(tmp_path, [a, b]), ).output          # flag required
    # cap leaves room for exactly 2 more paid requests: the extension stops cleanly, the cap is never exceeded
    cfg = _cfg(tmp_path, [a, b], spend_limit_usd=round(spent + 0.0002, 6), daily_limit_usd=0.25)
    r = _run(tmp_path, cfg, "--add-test-papers")
    assert r.exit_code == 2 and "Spending limit reached" in r.output
    assert sum(x[2] for x in _ledger(tmp_path)[0]) <= spent + 0.0002 + 1e-12
    # interrupted extension: after the cap is raised back (not above the first run's cap) it resumes all stages
    rec = json.loads((tmp_path / "data" / "livetest_fixture" / "harvest_approval.json").read_text())
    assert rec["extension_complete"] is False


def test_a_paid_response_without_reported_cost_stops_the_run(tmp_path):
    s = load_settings("livetest", CONFIGS, data_root=tmp_path)
    s.source.require_reported_cost = True
    t = httpx.MockTransport(lambda req: httpx.Response(200, json={"meta": {"count": 1}, "results": []}))
    c = OpenAlexClient(s.source, s.data_root, transport=t, api_key="k", sleep=lambda x: None)
    with pytest.raises(BudgetExhausted, match="did not report the cost"):
        c.get("/works", {"filter": "x"})
    assert c.db.execute("SELECT COUNT(*) FROM ledger").fetchone()[0] == 1      # recorded before stopping
