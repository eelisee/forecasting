"""Client behaviour: cache, spending limit, clean stop, resume, retries, key secrecy."""
import sqlite3

import httpx
import pytest

from dfx.errors import BudgetExhausted, SourceError
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient, to_int_id

KEY = "super-secret-key"


def client(settings, fake, **over):
    cfg = settings.source.model_copy(update=over)
    return OpenAlexClient(cfg, settings.data_root, transport=fake.transport(), api_key=KEY, sleep=lambda s: None)


def q(i):
    return {"filter": f"publication_year:{2010 + i}", "per_page": 1, "select": "id"}


def test_ids():
    assert to_int_id("https://openalex.org/W123") == 123
    assert to_int_id("https://openalex.org/subfields/2604") == 2604
    assert to_int_id("A77") == 77 and to_int_id(None) is None


def test_cache_means_no_request_is_paid_twice(settings):
    fake = FakeOpenAlex(n_works=300)
    c = client(settings, fake)
    a, b = c.get("/works", q(0)), c.get("/works", q(0))
    assert a == b and c.live == 1 and c.hits == 1 and fake.requests == 1
    assert abs(c.spent - 0.0001) < 1e-9


def test_spending_limit_stops_cleanly_and_resumes(settings):
    fake = FakeOpenAlex(n_works=300)
    c = client(settings, fake, spend_limit_usd=0.0003)
    for i in range(3):
        c.get("/works", q(i))
    with pytest.raises(BudgetExhausted):
        c.get("/works", q(3))
    assert fake.requests == 3          # the refused request was never sent
    c.close()
    c2 = client(settings, fake, spend_limit_usd=0.001)
    for i in range(5):
        c2.get("/works", q(i))
    assert fake.requests == 5 and c2.hits == 3 and c2.live == 2
    assert abs(c2.spent - 0.0005) < 1e-9


def test_daily_limit(settings):
    c = client(settings, FakeOpenAlex(n_works=300), daily_limit_usd=0.0001)
    c.get("/works", q(0))
    with pytest.raises(BudgetExhausted):
        c.get("/works", q(1))


def test_server_errors_are_retried(settings):
    fake = FakeOpenAlex(n_works=300)
    fake.fail_next = 2
    c = client(settings, fake)
    assert c.get("/works", q(0))["meta"]["count"] >= 0
    assert fake.requests == 3 and c.live == 1


def test_exhausted_openalex_budget_is_a_clean_stop(settings):
    fake = FakeOpenAlex(n_works=300)
    fake.exhaust_after = 1
    c = client(settings, fake)
    c.get("/works", q(0))
    with pytest.raises(BudgetExhausted):
        c.get("/works", q(1))


def test_singleton_is_free(settings):
    c = client(settings, FakeOpenAlex(n_works=300))
    c.get("/works/W5", kind="singleton")
    assert c.spent == 0.0


def test_key_never_stored_or_shown(settings):
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(400, text=f"bad request for {request.url}")

    c = OpenAlexClient(settings.source, settings.data_root, transport=httpx.MockTransport(handler), api_key=KEY,
                       sleep=lambda s: None)
    with pytest.raises(SourceError) as err:
        c.get("/works", q(0))
    assert KEY not in str(err.value)
    c.close()
    c = client(settings, FakeOpenAlex(n_works=300))
    c.get("/works", q(0))
    c.close()
    db = sqlite3.connect(settings.data_root / "raw" / "http_cache.sqlite")
    dump = " ".join(str(r) for t in ("cache", "ledger") for r in db.execute(f"SELECT * FROM {t}").fetchall()
                    if not isinstance(r, bytes))
    assert KEY not in dump
