"""Parquet tables with atomic writes and a JSON manifest per table."""
from __future__ import annotations

import hashlib
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import polars as pl

from dfx.errors import DataContractError

GROUPS = ("raw", "normalized", "panel", "features", "runs")


class Paths:
    def __init__(self, data_root: Path) -> None:
        self.root = Path(data_root)
        for g in GROUPS:
            (self.root / g).mkdir(parents=True, exist_ok=True)

    def table(self, group: str, name: str) -> Path:
        return self.root / group / f"{name}.parquet"

    def has(self, group: str, *names: str) -> bool:
        return all(self.table(group, n).exists() for n in names)


def write_table(df: pl.DataFrame, path: Path, meta: dict[str, Any] | None = None) -> None:
    """Write to a temporary file, rename, then write the manifest last."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    df.write_parquet(tmp, compression="zstd")
    os.replace(tmp, path)
    manifest = {"rows": df.height, "columns": df.columns, "sha256": file_sha256(path),
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), **(meta or {})}
    mtmp = path.with_name(path.name + ".manifest.tmp")
    mtmp.write_text(json.dumps(manifest, indent=2))
    os.replace(mtmp, path.with_suffix(".manifest.json"))


def write_parts(parts: list[Path], path: Path, meta: dict[str, Any] | None = None, rows: int | None = None,
                remove_parts: bool = True) -> None:
    """Stream part files (one per origin year) into one table: temporary file, rename, manifest last, like
    write_table, but the parts are never held in memory together."""
    path.parent.mkdir(parents=True, exist_ok=True)
    tmp = path.with_name(path.name + ".tmp")
    if parts:
        pl.scan_parquet(parts).sink_parquet(tmp, compression="zstd")
    else:
        pl.DataFrame().write_parquet(tmp)
    os.replace(tmp, path)
    cols = pl.read_parquet_schema(path) if parts else {}
    manifest = {"rows": rows if rows is not None else pl.scan_parquet(path).select(pl.len()).collect().item(),
                "columns": list(cols), "sha256": file_sha256(path), "parts": len(parts),
                "created": datetime.now(timezone.utc).isoformat(timespec="seconds"), **(meta or {})}
    mtmp = path.with_name(path.name + ".manifest.tmp")
    mtmp.write_text(json.dumps(manifest, indent=2))
    os.replace(mtmp, path.with_suffix(".manifest.json"))
    if remove_parts:
        for p in parts:
            p.unlink(missing_ok=True)
            p.with_suffix(".manifest.json").unlink(missing_ok=True)


def file_sha256(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def group_fingerprint(paths: Paths, group: str) -> dict[str, str]:
    """sha256 of every table of a group, by table name: the record of what a derived table was built from."""
    return {p.stem: file_sha256(p) for p in sorted((paths.root / group).glob("*.parquet"))}


def verify_table(path: Path) -> bool | None:
    """True if the file matches the checksum in its manifest, False if not, None if the manifest has none
    (tables written before 20 Nov 2026)."""
    m = path.with_suffix(".manifest.json")
    rec = json.loads(m.read_text()).get("sha256") if m.exists() else None
    return None if rec is None else rec == file_sha256(path)


def read_table(path: Path) -> pl.DataFrame:
    if not path.exists():
        raise DataContractError(f"Missing table {path}. Run the stage that produces it first.")
    return pl.read_parquet(path)


def verify_data_root(root: Path) -> list[dict[str, Any]]:
    """Read-only integrity check of a data root: every stored input table (raw, normalized, panel, features)
    against its manifest checksum, and the SQLite response cache with `PRAGMA integrity_check` (opened
    read-only and immutable; nothing is written). Run outputs under runs/ are results, not inputs, and are
    not checked."""
    import sqlite3
    root = Path(root)
    out: list[dict[str, Any]] = []
    for g in (g for g in GROUPS if g != "runs"):
        for f in sorted((root / g).rglob("*.parquet")):
            ok = verify_table(f)
            out.append({"item": str(f.relative_to(root)), "kind": "table",
                        "status": {True: "ok", False: "CHECKSUM MISMATCH", None: "no checksum recorded"}[ok]})
    for db in sorted(root.rglob("*.sqlite")):
        try:
            con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
            res = con.execute("PRAGMA integrity_check").fetchone()[0]
            n = con.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table'").fetchone()[0]
            con.close()
            status = "ok" if res == "ok" else f"INTEGRITY FAILURE: {res}"
        except sqlite3.DatabaseError as e:
            status, n = f"INTEGRITY FAILURE: {e}", 0
        wal = db.with_name(db.name + "-wal")
        note = f"{n} tables" + (f"; write-ahead log of {wal.stat().st_size:,} bytes present, not checked"
                                if wal.exists() and wal.stat().st_size else "")
        out.append({"item": str(db.relative_to(root)), "kind": "sqlite", "status": status, "note": note})
    return out
