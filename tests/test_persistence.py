"""Persistence safeguards (20 Nov 2026): table checksums, no silent reuse of a stale panel, run provenance."""
import json

from dfx.offline import build_features_table, evaluate_run, panel_is_current
from dfx.pipeline import run_dryrun
from dfx.store import Paths, file_sha256, read_table, verify_table, write_table
from tests.conftest import CONFIGS

import polars as pl


def test_tables_carry_a_checksum_that_detects_a_changed_file(tmp_path):
    path = tmp_path / "t.parquet"
    write_table(pl.DataFrame({"a": [1, 2, 3]}), path)
    man = json.loads(path.with_suffix(".manifest.json").read_text())
    assert man["sha256"] == file_sha256(path) and verify_table(path) is True
    pl.DataFrame({"a": [1, 2, 4]}).write_parquet(path)            # changed behind the store's back
    assert verify_table(path) is False
    path.with_suffix(".manifest.json").write_text(json.dumps({"rows": 3}))   # manifest from before checksums
    assert verify_table(path) is None
    assert not list(tmp_path.glob("*.tmp"))                         # no temporary file left behind


def test_a_stale_panel_is_rebuilt_and_never_silently_reused(settings, monkeypatch):
    assert run_dryrun(settings, fixture=True, echo=lambda m: None, config_dir=CONFIGS)["passed"]
    monkeypatch.setenv("DFX_OFFLINE", "1")                          # from here on only stored tables are used
    paths = Paths(settings.data_root)
    msgs = []
    build_features_table(settings, rebuild_panel=True, echo=msgs.append)
    assert panel_is_current(paths, settings.contract) == (True, "")
    pairs = paths.table("panel", "pairs")
    before = file_sha256(pairs)
    msgs.clear()
    build_features_table(settings, echo=msgs.append)                # unchanged inputs: reused, no rebuild
    assert file_sha256(pairs) == before and not any("rebuild" in m for m in msgs)
    # a normalized input changes (e.g. a new harvest): the panel must be rebuilt, and the user is told
    t = paths.table("normalized", "targets")
    df = read_table(t)
    first = pl.int_range(pl.len()) == 0
    write_table(df.with_columns(pl.when(first).then(pl.col("n_authors") + 1).otherwise(pl.col("n_authors"))
                                .alias("n_authors")), t)
    assert panel_is_current(paths, settings.contract)[0] is False
    msgs.clear()
    build_features_table(settings, echo=msgs.append)
    assert any(m.startswith("rebuilding the panel: the normalized tables changed") for m in msgs)
    assert panel_is_current(paths, settings.contract) == (True, "")
    # a panel from before this safeguard (no input record) is reused only with a warning
    man = pairs.with_suffix(".manifest.json")
    rec = json.loads(man.read_text()); rec.pop("inputs"); man.write_text(json.dumps(rec))
    msgs.clear()
    build_features_table(settings, echo=msgs.append)
    assert any(m.startswith("warning: the stored panel has no record") for m in msgs)


def test_every_run_records_its_inputs_and_code(settings, monkeypatch):
    assert run_dryrun(settings, fixture=True, echo=lambda m: None, config_dir=CONFIGS)["passed"]
    monkeypatch.setenv("DFX_OFFLINE", "1")
    feat = build_features_table(settings, rebuild_panel=True, echo=lambda m: None)
    settings.evaluation.test_origins = [2017]
    out = evaluate_run(settings, "C", 1, with_m2=False, ablation=False, n_boot=5, echo=lambda m: None)
    run = json.loads((out / "run.json").read_text())
    assert run["inputs"] == {"features_table": feat.name, "features_sha256": file_sha256(feat)}
    prov = run["provenance"]
    assert len(prov["code_sha256"]) == 64 and prov["feature_set"] in feat.name
    assert {"polars", "numpy", "scikit-learn", "scipy", "python"} <= set(prov)


def test_verify_reports_tables_and_the_cache_and_flags_damage(settings):
    from dfx.store import verify_data_root
    assert run_dryrun(settings, fixture=True, echo=lambda m: None, config_dir=CONFIGS)["passed"]
    rows = verify_data_root(settings.data_root)
    kinds = {r["kind"] for r in rows}
    assert kinds == {"table", "sqlite"} and all(r["status"] == "ok" for r in rows)
    t = Paths(settings.data_root).table("normalized", "targets")
    t.write_bytes(t.read_bytes()[:-10] + b"0123456789")               # damaged file
    bad = [r for r in verify_data_root(settings.data_root) if r["status"] != "ok"]
    assert [r["item"] for r in bad] == ["normalized/targets.parquet"] and bad[0]["status"] == "CHECKSUM MISMATCH"
