"""Offline stages: risk sets, features and the university evaluation from stored tables only (no API client)."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from pathlib import Path
from typing import Callable

import polars as pl

from dfx import experiment, panel
from dfx.config import Settings
from dfx.errors import DataContractError
from dfx.features import REGISTRY, Ctx, build_features, feature_columns, feature_set_id
from dfx.store import Paths, file_sha256, group_fingerprint, read_table, write_parts, write_table


def features_path(paths: Paths) -> Path:
    return paths.table("features", f"features_{feature_set_id()}")


def panel_is_current(paths: Paths, contract) -> tuple[bool | None, str]:
    """Whether the stored panel was built from the present normalized tables and data contract.
    None: the panel carries no record of its inputs (built before 20 Nov 2026)."""
    m = paths.table("panel", "pairs").with_suffix(".manifest.json")
    rec = json.loads(m.read_text()) if m.exists() else {}
    if "inputs" not in rec:
        return None, "the stored panel has no record of the tables it was built from"
    if rec["inputs"] != group_fingerprint(paths, "normalized"):
        return False, "the normalized tables changed after the panel was built"
    if rec.get("contract") != json.loads(json.dumps(contract.model_dump())):
        return False, "the data contract changed after the panel was built"
    return True, ""


def build_features_table(s: Settings, rebuild_panel: bool = False, echo: Callable[[str], None] = print) -> Path:
    paths = Paths(s.data_root)
    have = paths.has("panel", "citations", "events", "pairs")
    current, why = panel_is_current(paths, s.contract) if have else (None, "")
    if rebuild_panel or not have or current is False:
        if have and current is False and not rebuild_panel:
            echo(f"rebuilding the panel: {why}")
        stats = panel.run(paths, s.contract)
        echo(f"risk sets: {stats['pairs']:,} pairs, {stats['contact_events']} contact events")
    elif current is None:
        echo(f"warning: {why}; it is reused as it is (use --rebuild-panel to rebuild it with a record)")
    pairs_path = paths.table("panel", "pairs")
    if not pairs_path.exists():
        raise DataContractError(f"Missing table {pairs_path}. Run the stage that produces it first.")
    panel_sha, out, ctx = file_sha256(pairs_path), features_path(paths), Ctx(paths, s.contract)
    # One origin year at a time, so that only one year's rows are in memory. Every feature of a row depends on
    # its (paper, subfield, origin year) and the stored tables only, so the rows equal a single-pass build.
    # Each finished year is kept as a checkpoint with its inputs recorded; an interrupted build resumes there.
    years = sorted(pl.scan_parquet(pairs_path).select(pl.col("origin_year").unique()).collect()["origin_year"].to_list())
    tag = {"feature_set": feature_set_id(), "config_hash": s.config_hash(), "panel_sha256": panel_sha}
    parts, n_rows, cols = [], 0, []
    for y in years:
        part = out.with_name(f"{out.stem}.part_{y}.parquet")
        man = part.with_suffix(".manifest.json")
        done = part.exists() and man.exists() and all(json.loads(man.read_text()).get(k) == v for k, v in tag.items())
        if not done:
            feat = build_features(pl.scan_parquet(pairs_path).filter(pl.col("origin_year") == y).collect(), ctx)
            write_table(feat, part, {**tag, "origin_year": y})
        else:
            echo(f"features {y}: stored part reused")
        m = json.loads(man.read_text())
        parts.append(part); n_rows += m["rows"]; cols = cols or m["columns"]
    write_parts(parts, out, {**tag, "blocks": {n: b.version for n, b in REGISTRY.items()},
                             "columns_used": [c for c in cols if c.startswith(tuple(b.prefix for b in REGISTRY.values()))]},
                n_rows)
    return out


def evaluate_run(s: Settings, outcome: str, horizon: int, with_m2: bool, ablation: bool, n_boot: int,
                 echo: Callable[[str], None] = print, timing: str = "all") -> Path:
    if outcome not in experiment.OUTCOMES:
        raise DataContractError(f"outcome must be one of {list(experiment.OUTCOMES)}")
    paths = Paths(s.data_root)
    path = features_path(paths)
    if not path.exists():
        raise DataContractError(f"{path} does not exist; run `dfx build --profile {s.profile}` first.")
    feat = pl.scan_parquet(path)            # read lazily, one origin year at a time (experiment.split)
    tag = "" if timing == "all" else "_exante"
    run_dir = paths.root / "runs" / datetime.now(timezone.utc).strftime(f"eval_{outcome}{horizon}{tag}_%Y%m%dT%H%M%SZ")
    experiment.run(feat, s, run_dir, outcomes=(outcome,), horizons=(horizon,), with_m2=with_m2,
                   ablation=ablation, n_boot=n_boot, echo=echo, timing=timing,
                   inputs={"features_table": path.name, "features_sha256": file_sha256(path)})
    return run_dir
