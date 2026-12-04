"""Audit executor on a mocked API: exactly the plan, spending cap before every request, clean stop, resume
without re-downloading, pagination limits, no key in any output. No real request is made."""
import json

import httpx
import pytest

from dfx import audit as A
from dfx.config import load_settings
from dfx.errors import BudgetExhausted
from dfx.sources.openalex import OpenAlexClient
from tests.conftest import CONFIGS

KEY = "SECRET-TEST-KEY-123456"


class MockAPI:
    """Answers every /works form the plan uses. group_by with a cursor: two pages (200 + 50 groups)."""
    def __init__(self, fail_at: int | None = None, extra_pages: bool = False):
        self.calls, self.fail_at, self.extra_pages = 0, fail_at, extra_pages
        self.two_pages: set[str] = set()        # cursor queries the plan expects to need a second page

    def __call__(self, request: httpx.Request) -> httpx.Response:
        self.calls += 1
        if self.fail_at is not None and self.calls == self.fail_at:
            raise KeyboardInterrupt("simulated interruption")
        q = dict(request.url.params)
        assert KEY not in str(request.url.path)
        if request.url.path.startswith("/works/"):
            return httpx.Response(200, json={"id": "https://openalex.org/W1", "type": "article"})
        if "group_by" in q:
            cur = q.get("cursor")
            two = q["filter"] + "|" + q["group_by"] in self.two_pages or self.extra_pages
            if cur == "*" and not two:
                return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 120, "next_cursor": None},
                                                 "group_by": [{"key": f"k{i}", "count": 10} for i in range(120)]})
            if cur == "*":
                return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 250, "next_cursor": "c2"},
                                                 "group_by": [{"key": f"k{i}", "count": 10} for i in range(200)]})
            if cur == "c2":
                nxt = "c3" if self.extra_pages else None
                return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 250, "next_cursor": nxt},
                                                 "group_by": [{"key": f"m{i}", "count": 5} for i in range(50)]})
            if cur == "c3":
                return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "next_cursor": "c4"}, "group_by": [{"key": "z", "count": 1}]})
            return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 9}, "group_by": [{"key": "k", "count": 9}]})
        if "sample" in q:
            seed = int(q["seed"])
            works = [{"id": f"W{seed}{i}", "type": "article", "language": "en",
                      "abstract_inverted_index": {"a": [0]} if i < 80 else None,
                      "referenced_works": ["W9"] * (i % 3), "authorships": [{}, {}]} for i in range(100)]
            return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 100}, "results": works})
        return httpx.Response(200, json={"meta": {"cost_usd": 0.0001, "count": 5000}, "results": [{"id": "W0"}]})


def _setup(tmp_path, cap: float, api: MockAPI):
    s = load_settings("audit", CONFIGS, data_root=tmp_path)
    s.source.spend_limit_usd = cap
    s.source.daily_limit_usd = cap
    s.source.max_requests_per_second = 1000
    plan = A.build_plan(s, None)
    api.two_pages = {p.params["filter"] + "|" + p.params["group_by"] for p in plan
                     if p.params is not None and "cursor" in p.params and p.max_calls >= 2}
    client = OpenAlexClient(s.source, s.data_root, transport=httpx.MockTransport(api), api_key=KEY,
                            sleep=lambda x: None)
    return s, plan, client


def _pages(p):
    return 2 if "cursor" in p.params and p.max_calls >= 2 else 1


def _unique(plan, paid_only=False):
    seen = {}
    for p in plan:
        if p.params is not None and not (paid_only and p.kind == "singleton"):
            seen[(p.path, json.dumps(sorted((k, str(v)) for k, v in p.params.items())))] = _pages(p)
    return seen


def _expected_live(plan):
    """Distinct fixed-parameter requests (a request planned twice is answered from the cache the second time)."""
    return sum(_unique(plan).values())


def test_executes_exactly_the_plan_within_the_cap_and_leaks_no_key(tmp_path):
    api = MockAPI()
    s, plan, client = _setup(tmp_path, 1.0, api)
    res = A.execute(s, plan, client, A.plan_requests_digest(plan), tmp_path / "executed")
    n = _expected_live(plan)
    paid = sum(_unique(plan, paid_only=True).values())
    assert res["complete"] and api.calls == n == res["live_requests_this_run"]
    assert res["spent_this_run_usd"] == pytest.approx(paid * s.source.price_list_usd)
    statuses = {r["status"]: r["len"] for r in res["status_counts"]}
    assert statuses["not_executed_templated"] == sum(p.params is None for p in plan)
    assert set(statuses) <= {"live", "cached", "not_executed_templated"}
    cov = [r for r in res["coverage"] if r["criterion"] == "P1"]
    assert cov and all(r["n"] == 200 and r["share"] == 0.8 and r["result"] == "pass" for r in cov)
    for f in (tmp_path / "executed").iterdir():
        assert KEY not in f.read_bytes().decode("latin-1")
    assert KEY not in (tmp_path / "audit" / "raw" / "http_cache.sqlite").read_bytes().decode("latin-1") \
        if (tmp_path / "audit" / "raw" / "http_cache.sqlite").exists() else True


def test_cap_is_enforced_before_every_request_and_the_run_resumes_without_redownloading(tmp_path):
    api = MockAPI()
    s, plan, client = _setup(tmp_path, 0.0100, api)               # room for exactly 100 paid calls
    res = A.execute(s, plan, client, A.plan_requests_digest(plan), tmp_path / "executed")
    assert not res["complete"] and "Spending limit reached" in res["stopped"]
    assert client.spent <= 0.0100 + 1e-12
    first_calls = api.calls
    paid = client.db.execute("SELECT COUNT(*) FROM ledger WHERE cost_usd > 0").fetchone()[0]
    assert paid == 100                                             # the 101st paid call was never sent
    # owner raises the cap and reruns the same command: stored pages come from the cache
    s.source.spend_limit_usd = s.source.daily_limit_usd = 1.0
    client2 = OpenAlexClient(s.source, s.data_root, transport=httpx.MockTransport(api), api_key=KEY, sleep=lambda x: None)
    res2 = A.execute(s, plan, client2, A.plan_requests_digest(plan), tmp_path / "executed")
    assert res2["complete"] and api.calls == _expected_live(plan)  # nothing was downloaded twice
    assert client2.hits >= first_calls


def test_an_interrupted_run_resumes_and_only_the_unanswered_request_is_repeated(tmp_path):
    api = MockAPI(fail_at=40)
    s, plan, client = _setup(tmp_path, 1.0, api)
    with pytest.raises(KeyboardInterrupt):
        A.execute(s, plan, client, A.plan_requests_digest(plan), tmp_path / "executed")
    api.fail_at = None
    client2 = OpenAlexClient(s.source, s.data_root, transport=httpx.MockTransport(api), api_key=KEY, sleep=lambda x: None)
    res = A.execute(s, plan, client2, A.plan_requests_digest(plan), tmp_path / "executed")
    assert res["complete"] and api.calls == _expected_live(plan) + 1     # 39 stored, 1 unanswered, rest new
    ledger = client2.db.execute("SELECT COUNT(*), SUM(cost_usd) FROM ledger").fetchone()
    assert ledger[0] == _expected_live(plan)                              # each request paid once


def test_more_pages_than_planned_stop_that_request_and_are_reported(tmp_path):
    api = MockAPI(extra_pages=True)
    s, plan, client = _setup(tmp_path, 1.0, api)
    res = A.execute(s, plan, client, A.plan_requests_digest(plan), tmp_path / "executed")
    statuses = {r["status"] for r in res["status_counts"]}
    assert any(p.params is not None and "cursor" in p.params for p in plan)
    assert "exceeded_plan" in statuses and not res["complete"]          # never continued silently


def test_a_changed_plan_is_not_approved_by_an_old_digest(tmp_path):
    s, plan, client = _setup(tmp_path, 1.0, MockAPI())
    old = A.plan_requests_digest(plan)
    plan[0].params = {**plan[0].params, "filter": plan[0].params.get("filter", "") + ",is_oa:true"}
    with pytest.raises(A.AuditNotApproved):
        A.execute(s, plan, client, old, tmp_path / "executed")
