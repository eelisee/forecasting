"""The version-controlled list of the 320 dry-run papers (configs/exclusions/dryrun_targets.csv)."""
import hashlib
import json
import shutil

import polars as pl
import pytest

from dfx.config import load_settings
from dfx.errors import DataContractError
from dfx.harvest import Harvester
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS
from tests.test_exclusion import harvest_targets

LIST = CONFIGS / "exclusions" / "dryrun_targets.csv"
META = CONFIGS / "exclusions" / "dryrun_targets.meta.json"
DRYRUN_TABLE = CONFIGS.parent / "data" / "dryrun" / "normalized" / "targets.parquet"


def listed_ids() -> list[int]:
    return pl.read_csv(LIST)["paper_id"].to_list()


def test_list_holds_exactly_the_320_dryrun_papers_and_its_checksum():
    df = pl.read_csv(LIST)
    assert df.height == 320 and df["paper_id"].n_unique() == 320
    assert df.select(pl.col("paper_id", "field_id", "pub_year", "stratum").is_null().any()).row(0) == (False,) * 4
    assert set(df["field_id"].to_list()) == {26, 31} and df["pub_year"].min() == 2012 and df["pub_year"].max() == 2019
    meta = json.loads(META.read_text())
    assert meta["rows"] == 320 and hashlib.sha256(LIST.read_bytes()).hexdigest() == meta["sha256_csv"]


@pytest.mark.skipif(not DRYRUN_TABLE.exists(), reason="the dry-run data table is not in this checkout")
def test_list_equals_the_stored_dryrun_sample():
    t = read_table(DRYRUN_TABLE).select("paper_id", "field_id", "pub_year", "stratum").sort("paper_id")
    assert t.equals(pl.read_csv(LIST).select(t.columns).sort("paper_id"))


class StubClient:
    """Returns every listed paper plus other works on each sampling page."""
    stage, live, hits, spent = "test", 0, 0, 0.0

    def __init__(self, ids):
        self.ids = ids

    def get(self, path, params=None, kind="list"):
        return {"results": [{"id": f"https://openalex.org/W{i}"} for i in self.ids]}


def test_all_320_papers_are_excluded_even_without_the_dryrun_data(tmp_path):
    s = load_settings("university", CONFIGS, data_root=tmp_path)      # tmp_path has no dryrun/ directory
    ids = listed_ids()
    others = list(range(1, 501))
    h = Harvester(s, StubClient(ids + others), Paths(s.data_root), lambda m: None)
    excluded = h._excluded_targets()
    assert set(excluded["paper_id"].to_list()) == set(ids)
    assert h.exclusion_sources["dryrun"].startswith("list dryrun_targets.csv (320 papers")
    got = h._sample("filter", 400, "id", seed=1, exclude=frozenset(ids), n_excluded=len(ids))
    assert len(got) == 400 and not set(got) & set(ids)
    assert h.skipped_excluded >= 320


def test_university_harvest_uses_the_list_after_the_dryrun_data_is_gone(tmp_path):
    dry, _ = harvest_targets(tmp_path, "dryrun", "dryrun_fixture")
    exdir = tmp_path / "exclusions"
    exdir.mkdir()
    dry.select("paper_id", "field_id", "pub_year", "stratum").write_csv(exdir / "dryrun_fixture_targets.csv")
    shutil.move(str(tmp_path / "dryrun_fixture"), str(tmp_path / "archived_elsewhere"))
    s_over = {"exclusion_dir": exdir}
    uni, man = harvest_targets(tmp_path, "university", "university_fixture", sample_over=s_over)
    assert not set(uni["paper_id"].to_list()) & set(dry["paper_id"].to_list())
    assert man["excluded_papers"] == dry.height and man["excluded_papers_drawn_and_skipped"] > 0
    assert man["exclusion_sources"]["dryrun_fixture"].startswith("list ")


def test_list_and_table_must_agree(tmp_path):
    dry, _ = harvest_targets(tmp_path, "dryrun", "dryrun_fixture")
    exdir = tmp_path / "exclusions"
    exdir.mkdir()
    dry.select("paper_id", "field_id", "pub_year", "stratum").head(dry.height - 1).write_csv(
        exdir / "dryrun_fixture_targets.csv")                          # one paper missing from the list
    with pytest.raises(DataContractError, match="disagree"):
        harvest_targets(tmp_path, "university", "university_fixture", sample_over={"exclusion_dir": exdir})
