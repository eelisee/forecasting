"""Frozen version-1 topic assignments (OpenAlex, frozen 5 October 2026).

Documented by OpenAlex as 12 gzipped CSV files attached to release v2.0.0 of
github.com/ourresearch/openalex-topic-classification, about 740 MB each, with the columns
work_id, topic_1_id, topic_1_score, topic_2_id, topic_2_score, topic_3_id, topic_3_score.
These functions download parts with resume, inspect their real structure, and join them to our works.
Nothing here uses the OpenAlex API budget.
"""
from __future__ import annotations

import csv
import gzip
import hashlib
from pathlib import Path
from typing import Any, Callable

import httpx
import polars as pl

from dfx.sources.openalex import to_int_id

BASE = "https://github.com/ourresearch/openalex-topic-classification/releases/download/v2.0.0/"
PARTS = 12


def part_name(i: int) -> str:
    return f"topics_v1_frozen_part{i:02d}.csv.gz"


def fetch(i: int, dest: Path, echo: Callable[[str], None] = print) -> Path:
    """Download one part. An interrupted download continues where it stopped."""
    dest.mkdir(parents=True, exist_ok=True)
    final, tmp = dest / part_name(i), dest / (part_name(i) + ".part")
    if final.exists():
        echo(f"{final.name}: already present")
        return final
    have = tmp.stat().st_size if tmp.exists() else 0
    with httpx.stream("GET", BASE + part_name(i), headers={"Range": f"bytes={have}-"} if have else {},
                      follow_redirects=True, timeout=120) as r:
        if r.status_code == 200:
            have = 0
        elif r.status_code != 206:
            raise RuntimeError(f"download failed with HTTP {r.status_code} for {part_name(i)}")
        total = have + int(r.headers.get("content-length") or 0)
        with open(tmp, "ab" if have else "wb") as fh:
            done, mark = have, have
            for chunk in r.iter_bytes(1 << 20):
                fh.write(chunk)
                done += len(chunk)
                if done - mark >= 100 << 20:
                    mark = done
                    echo(f"  {part_name(i)}: {done / 1e6:,.0f} of {total / 1e6:,.0f} MB")
    tmp.rename(final)
    sums = dest / "SHA256SUMS"
    if not sums.exists():
        try:
            sums.write_bytes(httpx.get(BASE + "SHA256SUMS", follow_redirects=True, timeout=60).content)
        except httpx.HTTPError:
            pass
    if sums.exists():
        want = {ln.split()[-1].lstrip("*"): ln.split()[0] for ln in sums.read_text().splitlines() if ln.strip()}
        digest = hashlib.sha256()
        with open(final, "rb") as fh:
            for block in iter(lambda: fh.read(1 << 22), b""):
                digest.update(block)
        ok = want.get(final.name) == digest.hexdigest()
        echo(f"{final.name}: checksum {'matches' if ok else 'DOES NOT MATCH or is not listed'}")
    return final


def inspect(path: Path, max_rows: int | None = None) -> dict[str, Any]:
    """Read one part and report its real structure: columns, identifier format, order, adjacent duplicates."""
    rows = dupes = 0
    prev = lo = hi = None
    ordered = True
    with gzip.open(path, "rt", newline="") as fh:
        reader = csv.reader(fh)
        header = next(reader)
        first: list[list[str]] = []
        for rec in reader:
            if len(first) < 3:
                first.append(rec)
            wid = to_int_id(rec[0])
            rows += 1
            if wid is None:
                continue
            if prev is not None:
                ordered &= wid >= prev
                dupes += wid == prev
            prev = wid
            lo = wid if lo is None else min(lo, wid)
            hi = wid if hi is None else max(hi, wid)
            if max_rows and rows >= max_rows:
                break
    return {"file": path.name, "columns": header, "first_rows": first, "rows_read": rows, "sorted_by_work_id": ordered,
            "adjacent_duplicate_ids": dupes, "min_work_id": lo, "max_work_id": hi}


def join(ids: set[int], files: list[Path], out: Path, echo: Callable[[str], None] = print) -> dict[str, Any]:
    """Stream the given parts once and keep the rows for our works. Memory use is the size of `ids`."""
    found: dict[int, list[Any]] = {}
    scanned = repeated = 0
    for f in files:
        with gzip.open(f, "rt", newline="") as fh:
            reader = csv.reader(fh)
            next(reader)
            for rec in reader:
                scanned += 1
                wid = to_int_id(rec[0])
                if wid in ids:
                    repeated += wid in found
                    vals = (rec[1:7] + [""] * 6)[:6]
                    found[wid] = [wid] + [to_int_id(v) if j % 2 == 0 else (float(v) if v else None)
                                          for j, v in enumerate(vals)]
        echo(f"  scanned {f.name}: {len(found):,} of {len(ids):,} works matched so far")
    cols = ["work_id", "topic_1_id", "topic_1_score", "topic_2_id", "topic_2_score", "topic_3_id", "topic_3_score"]
    schema = {c: (pl.Float64 if c.endswith("score") else pl.Int64) for c in cols}
    out.parent.mkdir(parents=True, exist_ok=True)
    pl.DataFrame(list(found.values()), schema=schema, orient="row").write_parquet(out)
    return {"requested": len(ids), "matched": len(found), "match_rate": round(len(found) / max(len(ids), 1), 4),
            "ids_seen_more_than_once": repeated, "rows_scanned": scanned, "parts_scanned": len(files),
            "parts_total": PARTS, "note": "a low match rate is expected until all parts are scanned"}
