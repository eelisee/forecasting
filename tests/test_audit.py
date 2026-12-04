"""Coverage audit: the plan sends nothing and is priced correctly; the offline evaluation keeps the specification,
the proposals and the unapproved sensitivity rule apart."""
import json
import socket
import sqlite3

import httpx
import numpy as np
import polars as pl
import pytest
from typer.testing import CliRunner

from dfx import audit as A
from dfx.cli import app
from dfx.config import load_settings
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient, cache_key
from dfx.store import Paths, write_table
from tests.conftest import CONFIGS

SECRET = "never-show-this-key-123"


@pytest.fixture(autouse=True)
def restore_offline_flag(monkeypatch):
    """The CLI switches on DFX_OFFLINE for its whole process; registering it here restores it after each test."""
    monkeypatch.setenv("DFX_OFFLINE", "0")


@pytest.fixture
def s(tmp_path):
    return load_settings("audit", CONFIGS, data_root=tmp_path)


@pytest.fixture
def no_network(monkeypatch):
    def refuse(*a, **k):
        raise AssertionError("network access attempted")
    monkeypatch.setattr(socket, "socket", refuse)
    monkeypatch.setattr(socket, "create_connection", refuse)
    monkeypatch.setattr(httpx.Client, "__init__", refuse)
    monkeypatch.setattr(httpx.HTTPTransport, "handle_request", refuse)
    monkeypatch.setenv("OPENALEX_API_KEY", SECRET)


def by_cat(plan, cat, attr):
    return sum(getattr(p, attr) for p in plan if p.category == cat)


def test_audit_profile_spends_at_most_the_approved_cap(s):
    assert s.source.spend_limit_usd == 0.10 and s.source.daily_limit_usd == 0.10   # owner approval, 21 Nov 2026
    assert s.audit.proposed_cap_usd == s.source.spend_limit_usd
    assert s.audit.criteria["P1"].status.startswith("reported only") and s.audit.criteria["P1S"].status.startswith("decision D1")
    assert {s.audit.criteria[c].status for c in ("P2", "P3", "P4", "P5")} == {"proposal"}


def test_plan_counts_and_cost_are_exact(s):
    plan = A.build_plan(s)
    assert (by_cat(plan, "probe", "expected_calls"), by_cat(plan, "probe", "max_calls")) == (6, 6)
    assert (by_cat(plan, "audit", "expected_calls"), by_cat(plan, "audit", "max_calls")) == (440, 471)   # D2: no CS
    assert (by_cat(plan, "free_lookup", "expected_calls"), by_cat(plan, "paid_demo", "expected_calls")) == (3, 4)
    assert all(p.kind == "singleton" for p in plan if p.category == "free_lookup")
    summ = A.summarise(plan, s.source.price_list_usd)
    t = summ["total"]
    assert (t["paid_expected_calls"], t["paid_max_calls"], t["free_calls"]) == (450, 481, 3)
    expected = sum(p.expected_calls * (0 if p.kind == "singleton" else 0.0001) for p in plan)
    assert t["expected_cost_usd"] == pytest.approx(expected) == pytest.approx(0.0450)
    assert t["max_cost_usd"] == pytest.approx(0.0481)
    s.audit.resolvability_subsample = False                           # without the optional group C2
    t2 = A.summarise(A.build_plan(s), 0.0001)["total"]
    assert (t2["paid_expected_calls"], t2["paid_max_calls"]) == (418, 449)


def test_plan_uses_only_validated_or_probed_query_forms(s):
    plan = A.build_plan(s)
    for p in plan:
        if p.params is None:
            assert p.depends_on, p.group                              # built at run time from an earlier response
            continue
        flt = p.params.get("filter", "")
        if "referenced_works_count" in flt:
            assert p.group == "F2" or "F2" in (p.depends_on or "")
        if p.params.get("group_by") == "type":
            assert p.group == "F4" or "F4" in (p.depends_on or "")
        if "host_organization" in str(p.params.get("group_by")):
            assert p.group == "F5" or "F5" in (p.depends_on or "")
    seeds = [p.params["seed"] for p in plan if p.group == "C"]
    assert len(seeds) == len(set(seeds)) == 84 and min(seeds) >= 900_000     # never a harvest seed


def test_plan_mode_makes_no_network_call_and_never_shows_the_key(s, no_network, tmp_path):
    plan = A.build_plan(s)
    text = A.render_plan(plan, s, full=True)
    files = A.write_plan(plan, s, tmp_path / "plan")
    assert "PLAN ONLY" in text and SECRET not in text
    assert all(SECRET not in f.read_text() for f in files.values())
    res = CliRunner().invoke(app, ["audit", "--plan", "--full", "--profile", "audit", "--config-dir", str(CONFIGS)],
                             env={"DFX_DATA_ROOT": str(tmp_path / "root"), "OPENALEX_API_KEY": SECRET})
    assert res.exit_code == 0, res.output
    assert "sent no request" in res.output and SECRET not in res.output
    assert "The configured cap covers the maximum cost." in res.output             # 0.10 >= plan maximum


def test_cache_key_is_the_clients_key(s):
    c = OpenAlexClient(s.source.model_copy(update={"spend_limit_usd": 1.0, "daily_limit_usd": 1.0}), s.data_root,
                       transport=FakeOpenAlex(n_works=50).transport(), api_key="k", sleep=lambda x: None)
    q = {"filter": "publication_year:2010", "per_page": 1, "select": "id"}
    c.get("/works", q)
    c.close()
    keys = [r[0] for r in sqlite3.connect(s.data_root / "raw" / "http_cache.sqlite").execute("SELECT key FROM cache")]
    assert keys == [cache_key("/works", q)]


def test_cached_requests_are_marked_and_not_charged(s):
    plan = A.build_plan(s)
    first = next(p for p in plan if p.group == "A1")
    db_path = s.data_root / "raw" / "http_cache.sqlite"
    db_path.parent.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(db_path)
    db.execute("CREATE TABLE cache (key TEXT PRIMARY KEY, stage TEXT, path TEXT, params TEXT, body BLOB, fetched_at TEXT)")
    db.execute("INSERT INTO cache VALUES (?, 'audit', '/works', '', x'00', '')", (cache_key(first.path, first.params),))
    db.commit(); db.close()
    plan2 = A.build_plan(s)
    marked = [p for p in plan2 if p.cached]
    assert len(marked) == 1 and marked[0].group == "A1" and marked[0].field_id == first.field_id
    assert A.summarise(plan2, 0.0001)["total"]["expected_cost_usd"] == pytest.approx(0.0449)


def test_execute_is_refused_without_key_or_approval(tmp_path):
    res = CliRunner().invoke(app, ["audit", "--execute", "--profile", "audit", "--config-dir", str(CONFIGS)],
                             env={"DFX_DATA_ROOT": str(tmp_path), "OPENALEX_API_KEY": ""})
    assert res.exit_code == 1 and "OPENALEX_API_KEY is not set" in res.output
    s = load_settings("audit", CONFIGS, data_root=tmp_path)
    with pytest.raises(A.AuditNotApproved, match="Nothing was sent"):
        A.execute(s, A.build_plan(s, None), None, "wrong-digest", tmp_path / "x")


def test_classification_needs_the_whole_interval():
    assert A.classify(0.71, 0.80, 0.70) == "pass"
    assert A.classify(0.50, 0.69, 0.70) == "fail"
    assert A.classify(0.60, 0.80, 0.70) == "indeterminate"
    lo, hi = A.wilson(0.5, 100)
    assert lo == pytest.approx(0.4038, abs=1e-3) and hi == pytest.approx(0.5962, abs=1e-3)


def synthetic_dryrun(root, share_abstract=0.60, n=400):
    """One field-year (Mathematics 2012) with many papers: strict P1 clearly fails, P1-S clearly passes."""
    rng = np.random.default_rng(0)
    p = Paths(root)
    has_abs = rng.random(n) < share_abstract
    write_table(pl.DataFrame({"paper_id": np.arange(1, n + 1), "field_id": 26, "pub_year": 2012, "weight": 1.0,
                              "has_abstract": has_abs, "n_refs": 20, "n_authors": 3,
                              "stratum": np.arange(n) % 4, "pop_count": 50_000}), p.table("normalized", "targets"))
    write_table(pl.DataFrame({"paper_id": np.repeat(np.arange(1, n + 1), 2), "ref_id": np.arange(2 * n)}),
                p.table("normalized", "target_refs"))
    write_table(pl.DataFrame({"ref_id": np.arange(2 * n)}), p.table("normalized", "ref_meta"))


def test_offline_keeps_strict_rule_primary_and_sensitivity_separate(s, tmp_path):
    synthetic_dryrun(tmp_path / "dry")
    res = A.evaluate_offline(s, tmp_path / "dry", CONFIGS)
    FY = res["field_year"]
    assert FY.height == 2 * 21 * 4                                   # field x year x {P1, P1S, P2, P3}
    r = {c: FY.filter((pl.col("field_id") == 26) & (pl.col("year") == 2012) & (pl.col("criterion") == c)).row(0, named=True)
         for c in ("P1", "P1S", "P2", "P3")}
    assert r["P1"]["result"] == "fail" and r["P1S"]["result"] == "pass"
    assert (r["P1"]["criterion_status"], r["P1S"]["criterion_status"], r["P2"]["criterion_status"]) == \
           (s.audit.criteria["P1"].status, s.audit.criteria["P1S"].status, "proposal")
    v = res["fields"][26]
    assert v["P1_strict_field_status"].startswith("indicative: fails")   # the passing sensitivity rule is not used
    assert not v["P1S_field_status_unapproved"].startswith("indicative: fails")
    s1 = [x for x in res["scenarios"] if x["scenario"] == "S1" and x["rule"].startswith("P1 70%")][0]
    assert s1["verdict"].startswith("indicatively infeasible") and "Mathematics" in s1["verdict"]
    assert any(x["scenario"] == "other" and "owner decides" in x["verdict"] for x in res["scenarios"])
    out = A.write_offline(res, tmp_path / "out")
    assert "below 50% (decision D1)" in out["report"].read_text()
    assert json.loads(out["summary"].read_text())["inputs_sha256"]


def test_offline_without_any_local_evidence_is_all_pending(s, tmp_path):
    res = A.evaluate_offline(s, tmp_path / "nothing", CONFIGS)
    assert res["field_year"]["result"].unique().to_list() == ["pending"]
    assert all(v["P1_strict_field_status"].startswith("pending") for v in res["fields"].values())
