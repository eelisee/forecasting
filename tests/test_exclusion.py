"""The dry-run papers never enter the study sample (sample.exclude_targets_of), on the synthetic corpus."""
import json

import pytest

from dfx.config import load_settings
from dfx.errors import DataContractError
from dfx.harvest import Harvester
from dfx.sources.fake import FakeOpenAlex
from dfx.sources.openalex import OpenAlexClient
from dfx.store import Paths, read_table
from tests.conftest import CONFIGS

YEARS = (2012, 2014)


def harvest_targets(tmp_path, profile, root_name, exclude=None, sample_over=None):
    s = load_settings(profile, CONFIGS, data_root=tmp_path)
    s.data_root = tmp_path / root_name
    s.sample.publication_years = YEARS
    if exclude is not None:
        s.sample.exclude_targets_of = exclude
    for k, v in (sample_over or {}).items():
        setattr(s.sample, k, v)
    client = OpenAlexClient(s.source, s.data_root, transport=FakeOpenAlex().transport(), api_key="fixture-key",
                            sleep=lambda x: None)
    try:
        h = Harvester(s, client, Paths(s.data_root), lambda msg: None)
        h.probe()
        h.subfields()
        h.targets()
    finally:
        client.close()
    path = Paths(s.data_root).table("normalized", "targets")
    return read_table(path), json.loads(path.with_suffix(".manifest.json").read_text())


def test_university_sample_excludes_the_dryrun_papers(tmp_path):
    dry, _ = harvest_targets(tmp_path, "dryrun", "dryrun_fixture")
    uni, man = harvest_targets(tmp_path, "university", "university_fixture")       # exclude_targets_of: [dryrun]
    control, _ = harvest_targets(tmp_path, "university", "control_fixture", exclude=[])
    dry_ids = set(dry["paper_id"].to_list())
    assert dry.height > 0 and uni.height > 0
    assert set(control["paper_id"].to_list()) & dry_ids            # without the rule the samples overlap
    assert not set(uni["paper_id"].to_list()) & dry_ids            # with it they never do
    assert man["excluded_from"] == ["dryrun"] and man["excluded_papers"] == dry.height
    assert man["excluded_papers_drawn_and_skipped"] > 0
    # each cell's population shrinks by the excluded papers recorded in it, so weights describe the rest
    pop = {r["paper_id"]: r["pop_count"] for r in uni.select("paper_id", "pop_count").to_dicts()}
    ctl = {r["paper_id"]: r["pop_count"] for r in control.select("paper_id", "pop_count").to_dicts()}
    assert all(pop[i] <= ctl[i] for i in pop.keys() & ctl.keys())


def test_harvest_stops_when_the_excluded_sample_is_missing(tmp_path):
    with pytest.raises(DataContractError):
        harvest_targets(tmp_path, "university", "university_fixture")
