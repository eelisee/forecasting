"""End to end on the synthetic corpus: the dry run passes, resumes after a budget stop, and repeats for free."""
import sqlite3

import pytest

from dfx.errors import BudgetExhausted
from dfx.pipeline import run_dryrun
from tests.conftest import CONFIGS


def ledger_rows(settings):
    return sqlite3.connect(settings.data_root / "raw" / "http_cache.sqlite").execute("SELECT COUNT(*) FROM ledger").fetchone()[0]


def test_dryrun_stops_on_budget_resumes_and_repeats_for_free(settings):
    quiet = lambda msg: None  # noqa: E731
    settings.source.spend_limit_usd = 0.006                 # enough for the probe, not for the harvest
    with pytest.raises(BudgetExhausted):
        run_dryrun(settings, fixture=True, echo=quiet, config_dir=CONFIGS)
    spent_rows = ledger_rows(settings)
    assert 0 < spent_rows <= 70          # 60 paid list calls plus free single-record lookups

    settings.source.spend_limit_usd = 0.50                  # "credits added": the same command continues
    result = run_dryrun(settings, fixture=True, echo=quiet, config_dir=CONFIGS)
    assert result["passed"], {k: v for k, v in result["checks"].items() if not v["pass"]}
    total = ledger_rows(settings)
    assert total > spent_rows
    assert result["budget"]["projection"] and result["budget"]["projection"][0]["calls"] > 0

    again = run_dryrun(settings, fixture=True, echo=quiet, config_dir=CONFIGS)
    assert again["passed"] and ledger_rows(settings) == total   # nothing was requested a second time
