"""Coverage audit (Part A, A4): request plan and offline evaluation. Neither mode sends a request.

- plan: every request the audit would make, built from `configs/profiles/audit.yaml`, priced, with its cache status.
  No HTTP client is constructed and no API key is read; the cache is opened read-only (sqlite immutable mode).
- offline evaluation: each criterion applied to the evidence that exists locally (the dry-run sample and the
  population counts its harvest recorded), with uncertainty, the evidence source and the criterion's status
  ('specification', 'proposal' awaiting approval, or 'sensitivity' = an unapproved alternative that never decides
  eligibility). Field-years without local evidence are 'pending'.

Executing the audit is not implemented on purpose: it needs the owner's approval of the plan, the criteria and a cap.
"""
from __future__ import annotations

import csv
import hashlib
import json
import math
import sqlite3
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import numpy as np
import polars as pl

from dfx.config import Settings, load_settings
from dfx.errors import DfxError
from dfx.sources.openalex import cache_key

# ---------------------------------------------------------------------------------------------- constants
SEL_SAMPLE = ("id,publication_date,language,type,cited_by_count,referenced_works,authorships,primary_topic,"
              "primary_location,abstract_inverted_index")
SEL_DEMO = ("id,doi,display_name,type,publication_date,primary_topic,topics,cited_by_count,ids,primary_location,"
            "authorships,referenced_works_count,abstract_inverted_index")
CITING_TYPES = "type:article|review|preprint"
# Kilobytes per call. 'measured' = from the dry-run request ledger of 17 Nov 2026; 'assumed' = not yet measured.
KB_PER_GROUP = 0.118          # measured: 250-group pages averaged 14.7 KB per request, i.e. ~0.118 KB per group
KB_WORK_FULL = 8.15           # measured: target records with authorships, references and abstract
KB_REF_RECORD = 0.62          # measured: reference lookups (id, year, primary topic)
KB_WORK_REFS = 1.2            # assumed: id plus about 33 reference identifiers
KB_AUTHOR = 1.5               # assumed: author record with works_count and counts_by_year
KB_SINGLETON = 15.0           # assumed: one full work record with abstract


class AuditNotApproved(DfxError):
    """Executing the audit is not available: the plan, the criteria and a spending cap must be approved first."""


@dataclass
class Planned:
    category: str                     # probe | audit | free_lookup | paid_demo
    group: str                        # F1..F6, A1..A13, B1..B4, C, C2, D, E1..E3, G1..G3
    path: str
    params: dict[str, Any] | None     # None: built at run time from an earlier response (see depends_on)
    kind: str                         # list | grouped | singleton
    expected_calls: int
    max_calls: int
    kb_per_call: float
    kb_basis: str
    depends_on: str | None = None
    note: str = ""
    field_id: int | None = None
    year: int | None = None
    cached: bool | None = None        # None when it cannot be known before the dependency has been fetched

    def price(self, unit: float) -> float:
        return 0.0 if self.kind == "singleton" else unit


# ---------------------------------------------------------------------------------------------- query forms
def _yr(attr: str, lo: int, hi: int) -> str:        # inclusive range in the 'ineq' form validated by the dry run
    return f"{attr}:>{lo - 1},{attr}:<{hi + 1}"


def _field(fid: int) -> str:                       # field filter form validated by the dry run
    return f"primary_topic.field.id:fields/{fid}"


def _strata(bounds: list[int]) -> list[str]:
    out = []
    for k, lo in enumerate(bounds):
        hi = bounds[k + 1] - 1 if k + 1 < len(bounds) else None
        if hi is not None and hi == lo:
            out.append(f"cited_by_count:{lo}")
        elif hi is None:
            out.append(f"cited_by_count:>{lo - 1}")
        else:
            out.append(f"cited_by_count:>{lo - 1},cited_by_count:<{hi + 1}")
    return out


def _cursor(filter_: str, key: str) -> dict[str, Any]:     # first page of the client's cursor-paged group_by
    return {"filter": filter_, "group_by": key, "per_page": 200, "cursor": "*"}


def _first_page(filter_: str, key: str) -> dict[str, Any]:  # single page, largest groups first
    return {"filter": filter_, "group_by": key, "per_page": 200}


def _count(filter_: str) -> dict[str, Any]:                 # the client's count() form
    return {"filter": filter_, "per_page": 1, "select": "id"}


def _grouped_kb(groups: int) -> float:
    return round(0.5 + KB_PER_GROUP * min(groups, 200), 2)


# ---------------------------------------------------------------------------------------------- plan
def build_plan(s: Settings, dryrun_root: Path | None = None) -> list[Planned]:
    a = s.audit
    if a is None:
        raise DfxError("this profile has no 'audit' section; use --profile audit")
    y0, y1 = a.years
    cy0, cy1 = a.citing_years
    years = list(range(y0, y1 + 1))
    strata = _strata(s.sample.citation_strata)
    n_sub = _subfield_counts(dryrun_root)
    plan: list[Planned] = []
    P = plan.append
    f0 = a.fields[0].id
    probe_year = 2012
    # ---- F: the six query forms not validated by the dry run
    base0 = f"{_field(f0)},type:article,publication_year:{probe_year}"
    P(Planned("probe", "F1", "/works", _cursor(base0, "publication_year"), "grouped", 1, 1, _grouped_kb(1), "measured",
              note="group_by=publication_year"))
    P(Planned("probe", "F2", "/works", _count(base0 + ",referenced_works_count:>0"), "list", 1, 1, 0.5, "measured",
              note="filter referenced_works_count:>0"))
    P(Planned("probe", "F3", "/works", _count(base0 + ",language:en"), "list", 1, 1, 0.5, "measured",
              note="filter language:en"))
    P(Planned("probe", "F4", "/works", _cursor(f"{_field(f0)},publication_year:{probe_year}", "type"), "grouped", 1, 1,
              _grouped_kb(15), "measured", note="group_by=type"))
    P(Planned("probe", "F5", "/works", _first_page(base0, "primary_location.source.host_organization"), "grouped", 1, 1,
              _grouped_kb(200), "measured", note="group_by=primary_location.source.host_organization"))
    author = _probe_author(dryrun_root)
    P(Planned("probe", "F6", "/authors",
              {"filter": f"openalex:A{author}", "per_page": 1, "select": "id,works_count"} if author else None,
              "list", 1, 1, KB_AUTHOR, "assumed", depends_on=None if author else "an author identifier from group C",
              note="authors endpoint with the openalex identifier filter"))
    # ---- A: population counts per field
    for f in a.fields:
        B = f"{_field(f.id)},type:article"
        YR = _yr("publication_year", y0, y1)
        for g, extra, dep in (("A1", "", None), ("A2", ",has_abstract:true", None),
                              ("A3", ",referenced_works_count:>0", "F2"), ("A4", ",language:en", "F3")):
            P(Planned("audit", g, "/works", _cursor(f"{B},{YR}{extra}", "publication_year"), "grouped", 1, 1,
                      _grouped_kb(len(years)), "measured", depends_on=dep, field_id=f.id))
        for k, st in enumerate(strata):
            P(Planned("audit", f"A{5 + k}", "/works", _cursor(f"{B},{YR},{st}", "publication_year"), "grouped", 1, 1,
                      _grouped_kb(len(years)), "measured", field_id=f.id, note=f"citation stratum {k}"))
        for y in years:
            By = f"{B},publication_year:{y}"
            P(Planned("audit", "A9", "/works", _cursor(f"{_field(f.id)},publication_year:{y}", "type"), "grouped", 1, 1,
                      _grouped_kb(15), "measured", depends_on="F4", field_id=f.id, year=y))
            P(Planned("audit", "A10", "/works", _cursor(By, "primary_topic.subfield.id"), "grouped", 1, 1,
                      _grouped_kb(n_sub.get(f.id, 12)), "measured", field_id=f.id, year=y))
            for g, extra, dep in (("A11", "", "F5"), ("A12", ",has_abstract:true", "F5"),
                                  ("A13", ",referenced_works_count:>0", "F5,F2")):
                P(Planned("audit", g, "/works", _first_page(By + extra, "primary_location.source.host_organization"),
                          "grouped", 1, 1, _grouped_kb(200), "measured", depends_on=dep, field_id=f.id, year=y))
    # ---- B: citing side
    CB = f"{CITING_TYPES},{_yr('publication_year', cy0, cy1)}"
    n_cy = cy1 - cy0 + 1
    for g, flt, key, dep in (("B1", CB, "publication_year", None), ("B2", CB + ",has_abstract:true", "publication_year", None),
                             ("B3", CB + ",referenced_works_count:>0", "publication_year", "F2"),
                             ("B4", CB, "type", "F4")):
        P(Planned("audit", g, "/works", _cursor(flt, key), "grouped", 1, 1, _grouped_kb(n_cy if key != "type" else 15),
                  "measured", depends_on=dep))
    # ---- C: seeded quality samples, two per field-year
    for f in a.fields:
        for y in years:
            for j in range(a.samples_per_field_year):
                P(Planned("audit", "C", "/works",
                          {"filter": f"{_field(f.id)},type:article,publication_year:{y}", "sample": 100,
                           "seed": 900_000 + f.id * 1000 + (y % 100) * 10 + j, "per_page": 100, "select": SEL_SAMPLE},
                          "list", 1, 1, round(100 * KB_WORK_FULL, 1), "measured", field_id=f.id, year=y))
    # ---- C2: resolvability subsample (optional): references of sampled papers, looked up by identifier
    if a.resolvability_subsample:
        n_batches = math.ceil(a.resolvability_refs_per_period / 100)
        for f in a.fields:
            for lo, hi in a.periods:
                P(Planned("audit", "C2", "/works", None, "list", n_batches, n_batches, round(100 * KB_REF_RECORD, 1),
                          "measured", depends_on="C", field_id=f.id, year=lo,
                          note=f"up to {a.resolvability_refs_per_period} references of papers sampled in {lo}-{hi}: "
                               "filter=openalex:W..|..(100)&select=id,primary_topic&per_page=100"))
    # ---- D: author output for the cost projection
    n_papers = len(a.cost_projection_years) * a.samples_per_field_year * 100
    for f in a.fields:
        exp_authors = round(n_papers * 4.5)
        P(Planned("audit", "D", "/authors", None, "list", math.ceil(exp_authors / 100),
                  math.ceil(n_papers * a.team_authors_max / 100), round(100 * KB_AUTHOR, 1), "assumed",
                  depends_on="C", field_id=f.id,
                  note=f"team authors (first five and last) of the group-C papers of {a.cost_projection_years}: "
                       "filter=openalex:A..|..(100)&select=id,works_count,counts_by_year&per_page=100; expected "
                       "4.5 distinct team authors per paper (assumed), at most 6"))
    # ---- E: flow probe and flow population counts
    fy0, fy1 = a.flow_years
    flt_e1 = (f"primary_topic.subfield.id:subfields/{a.flow_probe_subfield},{_yr('publication_year', fy0, fy1)},"
              "type:article,referenced_works_count:>0")
    P(Planned("audit", "E1", "/works", {"filter": flt_e1, "sample": 100, "seed": 950_000 + a.flow_probe_subfield,
                                         "per_page": 100, "select": "id,referenced_works"},
              "list", 1, 1, round(100 * KB_WORK_REFS, 1), "assumed", depends_on="F2"))
    P(Planned("audit", "E2", "/works", None, "grouped", 1, 2, _grouped_kb(95), "measured", depends_on="E1",
              note="filter=cited_by:W..|..(the 100 works of E1)&group_by=primary_topic.subfield.id&per_page=200&"
                   "cursor=*; 1 page if at most 200 subfields (measured: 91-95 for 100 works of a field)"))
    P(Planned("audit", "E3", "/works",
              _cursor(f"type:article,{_yr('publication_year', fy0, fy1)},referenced_works_count:>0",
                      "primary_topic.subfield.id"),
              "grouped", 2, 2, _grouped_kb(200), "measured", depends_on="F2",
              note="articles with references per subfield 2008-2011: about 250 groups = 2 pages (measured)"))
    # ---- G: demonstration records
    for doi in a.demo_dois:
        P(Planned("free_lookup", "G1", f"/works/doi:{doi}", {"select": SEL_DEMO}, "singleton", 1, 1, KB_SINGLETON,
                  "assumed", note="single record: free"))
    P(Planned("paid_demo", "G2", "/works",
              {"filter": "title.search:attention is all you need,publication_year:2017", "per_page": 25,
               "select": "id,doi,display_name,type,primary_topic,cited_by_count,primary_location"},
              "list", 1, 1, round(25 * KB_WORK_FULL, 1), "measured"))
    for doi in a.demo_dois:
        P(Planned("paid_demo", "G3", "/works", None, "grouped", 1, 1, _grouped_kb(10), "measured", depends_on="G1",
                  note=f"citing works per year of the record of {doi}: filter=cites:W..,{CITING_TYPES}&"
                       "group_by=publication_year&per_page=200&cursor=*"))
    _mark_cached(plan, s.data_root)
    return plan


def _subfield_counts(dryrun_root: Path | None) -> dict[int, int]:
    try:
        subs = pl.read_parquet(Path(dryrun_root) / "normalized" / "subfields.parquet")
        return dict(subs.group_by("field_id").len().iter_rows())
    except Exception:  # noqa: BLE001 - the plan works without it, with a default
        return {}


def _probe_author(dryrun_root: Path | None) -> int | None:
    try:
        ta = pl.read_parquet(Path(dryrun_root) / "normalized" / "target_authors.parquet")
        return int(ta.filter(pl.col("team")).sort("paper_id", "position")["author_id"][0])
    except Exception:  # noqa: BLE001
        return None


def _mark_cached(plan: list[Planned], data_root: Path) -> None:
    db_path = Path(data_root) / "raw" / "http_cache.sqlite"
    keys: set[str] = set()
    if db_path.exists():
        db = sqlite3.connect(f"file:{db_path}?mode=ro&immutable=1", uri=True)
        try:
            keys = {r[0] for r in db.execute("SELECT key FROM cache")}
        finally:
            db.close()
    for p in plan:
        p.cached = None if p.params is None else (cache_key(p.path, p.params) in keys)


def summarise(plan: list[Planned], unit_price: float) -> dict[str, Any]:
    cats: dict[str, dict[str, Any]] = {}
    for p in plan:
        c = cats.setdefault(p.category, {"requests": 0, "expected_calls": 0, "max_calls": 0, "cached_calls": 0,
                                         "expected_cost_usd": 0.0, "max_cost_usd": 0.0, "expected_mb": 0.0,
                                         "groups": {}})
        g = c["groups"].setdefault(p.group, {"requests": 0, "expected_calls": 0, "max_calls": 0})
        paid_exp = 0 if p.cached else p.expected_calls
        for d in (c, g):
            d["requests"] += 1
            d["expected_calls"] += p.expected_calls
            d["max_calls"] += p.max_calls
        c["cached_calls"] += p.expected_calls if p.cached else 0
        c["expected_cost_usd"] += paid_exp * p.price(unit_price)
        c["max_cost_usd"] += (0 if p.cached else p.max_calls) * p.price(unit_price)
        c["expected_mb"] += p.expected_calls * p.kb_per_call / 1000
    tot = {k: sum(c[k] for c in cats.values()) for k in ("requests", "expected_calls", "max_calls", "cached_calls",
                                                         "expected_cost_usd", "max_cost_usd", "expected_mb")}
    paid = [p for p in plan if p.kind != "singleton"]
    tot["paid_expected_calls"] = sum(p.expected_calls for p in paid if not p.cached)
    tot["paid_max_calls"] = sum(p.max_calls for p in paid if not p.cached)
    tot["free_calls"] = sum(p.expected_calls for p in plan if p.kind == "singleton")
    for c in cats.values():
        for k in ("expected_cost_usd", "max_cost_usd"):
            c[k] = round(c[k], 6)
        c["expected_mb"] = round(c["expected_mb"], 1)
    for k in ("expected_cost_usd", "max_cost_usd"):
        tot[k] = round(tot[k], 6)
    tot["expected_mb"] = round(tot["expected_mb"], 1)
    return {"categories": cats, "total": tot, "unit_price_usd": unit_price}


def render_plan(plan: list[Planned], s: Settings, full: bool = False) -> str:
    summ = summarise(plan, s.source.price_list_usd)
    t = summ["total"]
    cap, daily = s.source.spend_limit_usd, s.source.daily_limit_usd
    lines = ["COVERAGE AUDIT - REQUEST PLAN ONLY. This command sent no request and constructed no HTTP client.",
             f"Profile {s.profile}; data root {s.data_root}; configuration hash {s.config_hash()}.",
             "The API key is not read by this command.",
             f"Unit price: ${s.source.price_list_usd:.4f} per list or grouped call; single-record lookups free.",
             "", f"{'category':<13}{'group':<7}{'requests':>9}{'expected':>10}{'maximum':>9}"]
    for cat in ("probe", "audit", "free_lookup", "paid_demo"):
        c = summ["categories"].get(cat)
        if not c:
            continue
        for g, v in c["groups"].items():
            lines.append(f"{cat:<13}{g:<7}{v['requests']:>9}{v['expected_calls']:>10}{v['max_calls']:>9}")
        lines.append(f"{cat:<13}{'total':<7}{c['requests']:>9}{c['expected_calls']:>10}{c['max_calls']:>9}"
                     f"   cost ${c['expected_cost_usd']:.4f} (max ${c['max_cost_usd']:.4f}), ~{c['expected_mb']} MB")
    lines += ["", f"Paid calls: expected {t['paid_expected_calls']}, maximum {t['paid_max_calls']}; free single-record "
              f"lookups: {t['free_calls']}; already cached: {t['cached_calls']}.",
              f"Cost: expected ${t['expected_cost_usd']:.4f}, maximum ${t['max_cost_usd']:.4f}; download ~{t['expected_mb']} MB "
              "(measured kilobytes per result where available, assumed otherwise; see the request list).",
              f"Configured hard cap for this data root: ${cap:.2f} total, ${daily:.2f} per UTC day.",
              f"Owner-approved audit cap (21 Nov 2026): ${s.audit.proposed_cap_usd:.2f}.",
              ("With the configured cap, an executor would stop before the first paid request."
               if cap < s.source.price_list_usd else
               f"The configured cap {'covers' if cap >= t['max_cost_usd'] else 'does NOT cover'} the maximum cost."),
              "Requests with params '(at run time)' are built from an earlier response (column depends_on)."]
    if full:
        lines += ["", "category | group | field | year | kind | calls exp/max | cached | depends_on | path?params"]
        for p in plan:
            q = "(at run time) " + p.note if p.params is None else "&".join(f"{k}={v}" for k, v in p.params.items())
            lines.append(f"{p.category} | {p.group} | {p.field_id or ''} | {p.year or ''} | {p.kind} | "
                         f"{p.expected_calls}/{p.max_calls} | {'' if p.cached is None else p.cached} | "
                         f"{p.depends_on or ''} | {p.path}?{q}")
    return "\n".join(lines)


def write_plan(plan: list[Planned], s: Settings, out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    js = out_dir / "plan.json"
    js.write_text(json.dumps({"created": datetime.now(timezone.utc).isoformat(timespec="seconds"),
                              "config_hash": s.config_hash(), "summary": summarise(plan, s.source.price_list_usd),
                              "configured_cap_usd": s.source.spend_limit_usd,
                              "plan_digest": plan_requests_digest(plan),
                              "owner_approved_cap_usd": s.audit.proposed_cap_usd,
                              "requests": [asdict(p) for p in plan]}, indent=1, default=str))
    cv = out_dir / "plan_requests.csv"
    with cv.open("w", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["category", "group", "field_id", "year", "kind", "expected_calls", "max_calls", "unit_price_usd",
                    "cached", "depends_on", "kb_per_call", "kb_basis", "path", "params", "note"])
        for p in plan:
            w.writerow([p.category, p.group, p.field_id, p.year, p.kind, p.expected_calls, p.max_calls,
                        p.price(s.source.price_list_usd), p.cached, p.depends_on, p.kb_per_call, p.kb_basis, p.path,
                        "" if p.params is None else json.dumps(p.params), p.note])
    txt = out_dir / "plan.txt"
    txt.write_text(render_plan(plan, s, full=True))
    return {"json": js, "csv": cv, "text": txt}


def plan_requests_digest(plan: list[Planned]) -> str:
    """SHA-256 of exactly what an executor may send: every planned request's group, path, parameters, kind and
    maximum calls. `dfx audit --plan` prints it; `dfx audit --execute --approve <digest>` refuses any other plan."""
    rows = [[p.category, p.group, p.path, p.params, p.kind, p.max_calls, p.depends_on] for p in plan]
    return hashlib.sha256(json.dumps(rows, sort_keys=True, default=str).encode()).hexdigest()


def _price_kind(kind: str) -> str:
    return "singleton" if kind == "singleton" else "list"      # grouped calls are priced as list calls


def execute(s: Settings, plan: list[Planned], client, approve: str | None, out_dir: Path,
            echo=print) -> dict[str, Any]:
    """Send exactly the planned requests that have fixed parameters, in plan order, through the cached client.

    - Approval: `approve` must equal plan_requests_digest(plan); otherwise nothing is sent.
    - Spending: the client checks the profile's caps before every request (BudgetExhausted stops the run cleanly).
    - Pagination: cursor requests follow meta.next_cursor; more pages than the plan's maximum stops that request
      with status 'exceeded_plan' (never continued silently).
    - Resume: every response is cached on arrival; a rerun serves stored pages from the cache at no cost.
    - Requests whose parameters are built from earlier responses (params None) are not sent by this version;
      they are reported as 'not_executed_templated'. A request whose dependency failed is skipped.
    """
    from dfx.errors import BudgetExhausted, SourceError
    digest = plan_requests_digest(plan)
    if approve != digest:
        raise AuditNotApproved(
            f"The plan was not approved: --approve must be the plan digest {digest} printed by `dfx audit --plan`. "
            "Nothing was sent.")
    out_dir.mkdir(parents=True, exist_ok=True)
    log = (out_dir / "executions.jsonl").open("a")
    started = datetime.now(timezone.utc).isoformat(timespec="seconds")
    rows, samples, groups = [], [], []
    failed_groups: dict[str, list[bool]] = {}
    spent0, live0 = client.spent, client.live
    stopped = None

    def record(i: int, p: Planned, page: int, status: str, data: dict | None, err: str = "") -> None:
        meta = (data or {}).get("meta") or {}
        n = len((data or {}).get("results") or (data or {}).get("group_by") or [])
        row = {"request": i, "group": p.group, "category": p.category, "field_id": p.field_id, "year": p.year,
               "kind": p.kind, "page": page, "status": status, "n_results": n, "meta_count": meta.get("count"),
               "error": err[:300]}
        rows.append(row)
        log.write(json.dumps({**row, "ts": datetime.now(timezone.utc).isoformat(timespec="seconds")}) + "\n")
        log.flush()

    for i, p in enumerate(plan):
        if p.params is None:
            record(i, p, 0, "not_executed_templated", None)
            continue
        deps = [d.strip() for d in (p.depends_on or "").split(",") if d.strip()]
        if any(d in failed_groups and all(failed_groups[d]) for d in deps):
            record(i, p, 0, "skipped_dependency_failed", None)
            continue
        params, page, ok = dict(p.params), 0, True
        try:
            while True:
                page += 1
                if page > p.max_calls:
                    record(i, p, page, "exceeded_plan", None, f"more than the planned {p.max_calls} pages")
                    ok = False
                    break
                before = client.live
                data = client.get(p.path, params, kind=_price_kind(p.kind))
                record(i, p, page, "live" if client.live > before else "cached", data)
                if p.group == "C":
                    for w in data.get("results") or []:
                        samples.append({"request": i, "field_id": p.field_id, "year": p.year, "work_id": w.get("id"),
                                        "type": w.get("type"), "language": w.get("language"),
                                        "has_abstract": bool(w.get("abstract_inverted_index")),
                                        "n_refs": len(w.get("referenced_works") or []),
                                        "n_authors": len(w.get("authorships") or [])})
                for g in data.get("group_by") or []:
                    groups.append({"request": i, "group": p.group, "field_id": p.field_id, "year": p.year,
                                   "key": str(g.get("key")), "count": int(g.get("count") or 0)})
                cursor = (data.get("meta") or {}).get("next_cursor")
                if "cursor" not in params or not cursor or not (data.get("group_by") or data.get("results")):
                    break
                params["cursor"] = cursor
        except BudgetExhausted as e:
            record(i, p, page, "stopped_budget", None, client._redact(str(e)))
            stopped = client._redact(str(e))
            break
        except SourceError as e:
            record(i, p, page, "failed", None, client._redact(str(e)))
            ok = False
        failed_groups.setdefault(p.group, []).append(not ok)
    log.close()
    req = pl.DataFrame(rows, infer_schema_length=None)
    from dfx.store import write_table
    write_table(req, out_dir / "requests.parquet", {"plan_digest": digest})
    write_table(pl.DataFrame(samples, schema={"request": pl.Int64, "field_id": pl.Int64, "year": pl.Int64,
                                              "work_id": pl.Utf8, "type": pl.Utf8, "language": pl.Utf8,
                                              "has_abstract": pl.Boolean, "n_refs": pl.Int64, "n_authors": pl.Int64}),
                out_dir / "samples.parquet", {"plan_digest": digest})
    write_table(pl.DataFrame(groups, schema={"request": pl.Int64, "group": pl.Utf8, "field_id": pl.Int64,
                                             "year": pl.Int64, "key": pl.Utf8, "count": pl.Int64}),
                out_dir / "groups.parquet", {"plan_digest": digest})
    res = {"plan_digest": digest, "started": started, "config_hash": s.config_hash(),
           "live_requests_this_run": client.live - live0, "spent_this_run_usd": round(client.spent - spent0, 6),
           "spent_total_usd": round(client.spent, 6), "cap_usd": s.source.spend_limit_usd, "stopped": stopped,
           "status_counts": req.group_by("status").len().sort("status").to_dicts() if req.height else [],
           "complete": stopped is None and not req.filter(pl.col("status").is_in(["failed", "exceeded_plan"])).height}
    res["coverage"] = _sample_coverage(s, pl.read_parquet(out_dir / "samples.parquet"))
    (out_dir / "execution.json").write_text(json.dumps(res, indent=1, default=str))
    (out_dir / "report.md").write_text(_execution_report(res))
    return res


def _sample_coverage(s: Settings, smp: pl.DataFrame) -> list[dict[str, Any]]:
    """Field-year shares from the seeded samples (C), with Wilson intervals, classified against P1 (spec),
    P1-S (decision D1: exclusion below 50%) and P2 (proposal) as configured. Article records only."""
    out = []
    if smp.height == 0:
        return out
    crit = s.audit.criteria
    for (fid, y), g in smp.filter(pl.col("type") == "article").group_by("field_id", "year"):
        n = g.height
        for cid, col in (("P1", "has_abstract"), ("P1S", "has_abstract"), ("P2", "n_refs")):
            c = crit.get(cid)
            if c is None:
                continue
            k = int(g[col].sum()) if col == "has_abstract" else int((g[col] > 0).sum())
            lo, hi = wilson(k / n, n)
            thr = c.exclude_below if c.exclude_below is not None else c.min_share
            out.append({"field_id": fid, "year": y, "criterion": cid, "criterion_status": c.status, "n": n,
                        "share": round(k / n, 4), "lo": round(lo, 4), "hi": round(hi, 4), "threshold": thr,
                        "result": classify(lo, hi, thr)})
    return sorted(out, key=lambda r: (r["criterion"], r["field_id"], r["year"]))


def _execution_report(res: dict[str, Any]) -> str:
    L = ["# Coverage audit - execution report", "",
         f"Plan digest {res['plan_digest']}; configuration hash {res['config_hash']}; started {res['started']}.",
         f"Live requests this run: {res['live_requests_this_run']}; spent this run ${res['spent_this_run_usd']:.4f}; "
         f"recorded in this data root ${res['spent_total_usd']:.4f} of the ${res['cap_usd']:.2f} cap.",
         f"Complete: {res['complete']}." + (f" Stopped: {res['stopped']}" if res["stopped"] else ""), "",
         "| status | rows |", "|---|---|"]
    L += [f"| {r['status']} | {r['len']} |" for r in res["status_counts"]]
    L += ["", "Requests built from earlier responses (C2, D, E2, G3) are not sent by this executor version; the "
          "criteria that need them (P4, P5, flows, demonstration citations) stay pending.", "",
          "## Abstract (P1, P1S) and reference (P2) coverage by field-year; criterion status as configured",
          "", "| criterion | status | field | year | n | share | 95% interval | threshold | result |",
          "|---|---|---|---|---|---|---|---|---|"]
    L += [f"| {r['criterion']} | {r['criterion_status']} | {r['field_id']} | {r['year']} | {r['n']} | {r['share']:.3f} | "
          f"{r['lo']:.3f}-{r['hi']:.3f} | {r['threshold']} | {r['result']} |" for r in res["coverage"]]
    excl = [(r["field_id"], r["year"]) for r in res["coverage"] if r["criterion"] == "P1S" and r["result"] == "fail"]
    L += ["", "Decision D1 (21 Nov 2026): a field-year is excluded only if its abstract coverage is below 50% "
          "(result 'fail': the whole 95% interval below 50%). 'indeterminate' field-years stay in and are reported. "
          "No imputation. The 70% level (P1) is reported, never used to exclude.",
          f"Field-years to exclude (copy into configs/profiles/university.yaml, sample.exclude_field_years): {excl or 'none'}"]
    return "\n".join(L) + "\n"


# ---------------------------------------------------------------------------------------------- offline evaluation
Z = 1.959964
PENDING = "pending"


def wilson(p: float, n: float) -> tuple[float, float]:
    """Wilson 95% interval for a proportion with (effective) sample size n."""
    if not n or n <= 0 or not np.isfinite(p):
        return (float("nan"), float("nan"))
    d = 1 + Z * Z / n
    c = (p + Z * Z / (2 * n)) / d
    h = Z * math.sqrt(p * (1 - p) / n + Z * Z / (4 * n * n)) / d
    return (max(0.0, c - h), min(1.0, c + h))


def weighted_share(x: np.ndarray, w: np.ndarray) -> dict[str, float]:
    """Sampling-weighted share with Kish effective size and a Wilson interval on that size."""
    x, w = np.asarray(x, dtype=float), np.asarray(w, dtype=float)
    if len(x) == 0:
        return {"n": 0, "n_eff": 0.0, "estimate": float("nan"), "lo": float("nan"), "hi": float("nan")}
    p = float(np.average(x, weights=w))
    n_eff = float(w.sum() ** 2 / (w ** 2).sum())
    lo, hi = wilson(p, n_eff)
    return {"n": int(len(x)), "n_eff": round(n_eff, 1), "estimate": p, "lo": lo, "hi": hi}


def classify(lo: float, hi: float, threshold: float) -> str:
    """'pass' if the whole interval is at or above the threshold, 'fail' if it is entirely below, else
    'indeterminate'. A point estimate alone never decides."""
    if not (np.isfinite(lo) and np.isfinite(hi)):
        return PENDING
    if lo >= threshold:
        return "pass"
    if hi < threshold:
        return "fail"
    return "indeterminate"


def _ratio_ci(r: np.ndarray, m: np.ndarray, w: np.ndarray) -> dict[str, float]:
    """Weighted ratio sum(w r) / sum(w m) over papers, with a paper-cluster (linearised) 95% interval."""
    keep = m > 0
    r, m, w = r[keep], m[keep], w[keep]
    if len(m) < 2:
        return {"n_papers": int(len(m)), "references": int(m.sum()), "estimate": float("nan"), "lo": float("nan"),
                "hi": float("nan")}
    R = float((w * r).sum() / (w * m).sum())
    var = len(m) / (len(m) - 1) * float(((w * (r - R * m)) ** 2).sum()) / float((w * m).sum()) ** 2
    se = math.sqrt(var)
    return {"n_papers": int(len(m)), "references": int(m.sum()), "estimate": R, "lo": max(0.0, R - Z * se),
            "hi": min(1.0, R + Z * se)}


def _sha(path: Path) -> str | None:
    return hashlib.sha256(path.read_bytes()).hexdigest() if path.exists() else None


def evaluate_offline(s: Settings, dryrun_root: Path, config_dir: Path = Path("configs")) -> dict[str, Any]:
    """Apply every criterion to the locally available evidence. Never decides field selection."""
    a = s.audit
    if a is None:
        raise DfxError("this profile has no 'audit' section; use --profile audit")
    crit = a.criteria
    uni = load_settings("university", config_dir)
    quotas = [round(uni.sample.papers_per_field_year * sh) for sh in uni.sample.stratum_shares]
    norm = Path(dryrun_root) / "normalized"
    have = (norm / "targets.parquet").exists()
    T = pl.read_parquet(norm / "targets.parquet") if have else None
    years = list(range(a.years[0], a.years[1] + 1))
    src_sample = "dry-run sample (stratified, 20 papers per field-year, weighted; indicative)"
    src_count = "dry-run count calls (population counts on 16 Nov 2026; strata by citation count on that date)"
    fy, fp, pooled = [], [], []

    def row(f, y, cid, evidence, result, **vals):
        c = crit[cid]
        return {"field_id": f.id, "field": f.name, "year": y, "criterion": cid, "criterion_status": c.status,
                "hard": c.hard, "evidence": evidence, "result": result, **vals}

    for f in a.fields:
        d_f = T.filter(pl.col("field_id") == f.id) if have else None
        for y in years:
            d = d_f.filter(pl.col("pub_year") == y) if have else None
            if d is None or d.height == 0:
                for cid, q in (("P1", "A1, A2"), ("P1S", "A1, A2"), ("P2", "A1, A3 (or C)"), ("P3", "A5-A8")):
                    fy.append(row(f, y, cid, f"{PENDING}: needs audit groups {q}", PENDING))
                continue
            w = d["weight"].to_numpy()
            ab = weighted_share(d["has_abstract"].to_numpy(), w)
            fy.append(row(f, y, "P1", src_sample, classify(ab["lo"], ab["hi"], crit["P1"].min_share),
                          threshold=crit["P1"].min_share, **ab))
            fy.append(row(f, y, "P1S", src_sample, classify(ab["lo"], ab["hi"], crit["P1S"].exclude_below),
                          threshold=crit["P1S"].exclude_below, **ab))
            rf = weighted_share((d["n_refs"] > 0).to_numpy(), w)
            fy.append(row(f, y, "P2", src_sample, classify(rf["lo"], rf["hi"], crit["P2"].min_share),
                          threshold=crit["P2"].min_share, **rf))
            cells = d.group_by("stratum").agg(pl.col("pop_count").first(), pl.len().alias("dryrun_papers"))
            pop = {k: (int(p), int(n)) for k, p, n in cells.iter_rows()}
            if len(pop) == len(quotas):
                avail = [max(pop[k][0] - pop[k][1], 0) for k in range(len(quotas))]   # dry-run papers leave the population
                ach = int(sum(min(q, v) for q, v in zip(quotas, avail)))
                fy.append(row(f, y, "P3", src_count, "pass" if ach >= crit["P3"].min_achievable else "fail",
                              threshold=crit["P3"].min_achievable, estimate=ach, n=int(sum(avail)),
                              note=f"available by stratum {avail}; quotas {quotas}"))
            else:
                fy.append(row(f, y, "P3", src_count + "; not every stratum observed", PENDING))
        # pooled abstract coverage over the observed years: a pooled population share below the threshold implies
        # that at least one of those years is below it
        if have and d_f.height:
            ab = weighted_share(d_f["has_abstract"].to_numpy(), d_f["weight"].to_numpy())
            yrs = sorted(d_f["pub_year"].unique().to_list())
            implied = ab["hi"] < crit["P1"].min_share
            se = math.sqrt(ab["estimate"] * (1 - ab["estimate"]) / ab["n_eff"])
            p_below = 0.5 * math.erfc(-(crit["P1"].min_share - ab["estimate"]) / (se * math.sqrt(2)))
            pooled.append({"field_id": f.id, "field": f.name, "years": f"{yrs[0]}-{yrs[-1]}", "criterion": "P1",
                           **ab, "threshold": crit["P1"].min_share, "prob_pooled_below_threshold": p_below,
                           "implies_some_year_fails": implied})
        # P4, P5 per period
        for lo, hi in a.periods:
            d = d_f.filter(pl.col("pub_year").is_between(lo, hi)) if have else None
            covered = sorted(d["pub_year"].unique().to_list()) if d is not None and d.height else []
            base = {"field_id": f.id, "field": f.name, "period": f"{lo}-{hi}",
                    "years_with_evidence": ",".join(map(str, covered))}
            if not covered:
                for cid, q in (("P4", "C"), ("P5", "C, C2")):
                    fp.append({**base, "criterion": cid, "criterion_status": crit[cid].status, "hard": crit[cid].hard,
                               "evidence": f"{PENDING}: needs audit group(s) {q}", "result": PENDING})
                continue
            w = d["weight"].to_numpy()
            au = weighted_share((d["n_authors"] > 0).to_numpy(), w)
            c4 = crit["P4"]
            res4 = ("pass" if au["estimate"] >= c4.min_share and au["lo"] >= c4.lower_bound_min
                    else "fail" if au["hi"] < c4.min_share else "indeterminate")
            fp.append({**base, "criterion": "P4", "criterion_status": c4.status, "hard": c4.hard,
                       "evidence": src_sample + ("; period only partly covered" if len(covered) < hi - lo + 1 else ""),
                       "result": res4, "threshold": c4.min_share, **au})
            refs = pl.read_parquet(norm / "target_refs.parquet").filter(pl.col("paper_id").is_in(d["paper_id"].to_list()))
            found = set(pl.read_parquet(norm / "ref_meta.parquet")["ref_id"].to_list())
            per = (refs.with_columns(pl.col("ref_id").is_in(list(found)).alias("ok")).group_by("paper_id")
                   .agg(pl.len().alias("m"), pl.col("ok").sum().alias("r")).join(d.select("paper_id", "weight"), on="paper_id"))
            rr = _ratio_ci(per["r"].to_numpy().astype(float), per["m"].to_numpy().astype(float), per["weight"].to_numpy())
            fp.append({**base, "criterion": "P5", "criterion_status": crit["P5"].status, "hard": crit["P5"].hard,
                       "evidence": "dry-run reference lookups (all references of the sampled papers; weighted; indicative)"
                       + ("; period only partly covered" if len(covered) < hi - lo + 1 else ""),
                       "result": classify(rr["lo"], rr["hi"], crit["P5"].min_share), "threshold": crit["P5"].min_share,
                       **rr})
    FY, FP, PO = pl.DataFrame(fy, infer_schema_length=None), pl.DataFrame(fp, infer_schema_length=None), pl.DataFrame(pooled)
    fields = _field_verdicts(a, FY, PO)
    scen = _scenarios(a, fields)
    inputs = {str(p): _sha(p) for p in (norm / "targets.parquet", norm / "target_refs.parquet", norm / "ref_meta.parquet",
                                         config_dir / "profiles" / "audit.yaml", config_dir / "profiles" / "university.yaml")}
    return {"field_year": FY, "field_period": FP, "pooled": PO, "fields": fields, "scenarios": scen,
            "inputs_sha256": inputs, "config_hash": s.config_hash(),
            "created": datetime.now(timezone.utc).isoformat(timespec="seconds")}


def _field_verdicts(a, FY: pl.DataFrame, PO: pl.DataFrame) -> dict[int, dict[str, Any]]:
    out = {}
    for f in a.fields:
        d = FY.filter(pl.col("field_id") == f.id)
        def counts(cid):
            return dict(d.filter(pl.col("criterion") == cid).group_by("result").len().iter_rows())
        pooled_fail = bool(PO.height and PO.filter((pl.col("field_id") == f.id) & pl.col("implies_some_year_fails")).height)
        c1, c1s = counts("P1"), counts("P1S")
        strict = ("indicative: fails (pooled dry-run coverage below 70% implies at least one year 2012-2019 below 70%)"
                  if pooled_fail else "indicative: fails (a year below 70%)" if c1.get("fail") else
                  PENDING + ": needs the audit's exact counts")
        sens = ("indicative: excluded (a year below 50%)" if c1s.get("fail") else
                PENDING + ": needs the audit's exact counts")
        out[f.id] = {"field": f.name, "P1_strict_years": c1, "P1S_years": c1s, "P2_years": counts("P2"),
                     "P3_years": counts("P3"), "P1_strict_field_status": strict, "P1S_field_status_unapproved": sens,
                     "years_without_any_local_evidence": int((d.filter(pl.col("criterion") == "P1")["result"] == PENDING).sum())}
    return out


def _scenarios(a, fields: dict[int, dict[str, Any]]) -> list[dict[str, Any]]:
    ids = {f.name: f.id for f in a.fields}
    defs = [("S1", "Mathematics + Physics and Astronomy", [26, 31]),
            ("S2", "S1 + Computer Science", [26, 31, 17]),
            ("S3", "S2 with fewer papers per field-year (cost fallback); coverage status as S2", [26, 31, 17])]
    out = []
    for name, desc, members in defs:
        members = [m for m in members if m in fields]
        for key, label in (("P1_strict_field_status", "P1 70% (reported only, D1)"),
                           ("P1S_field_status_unapproved", "P1-S below 50% excludes (decision D1)")):
            st = [fields[m][key] for m in members]
            verdict = ("indicatively infeasible as specified: " + ", ".join(fields[m]["field"] for m, x in zip(members, st)
                                                                         if x.startswith("indicative"))
                       if any(x.startswith("indicative") for x in st) else "pending the audit")
            out.append({"scenario": name, "description": desc, "rule": label, "verdict": verdict})
    out.append({"scenario": "other", "description": "Computer Science only, or any other field set", "rule": "-",
                "verdict": "outside the specified scenarios: the owner decides; not evaluated automatically"})
    return out


def write_offline(res: dict[str, Any], out_dir: Path) -> dict[str, Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    paths = {"field_year": out_dir / "field_year.csv", "field_period": out_dir / "field_period.csv",
             "pooled": out_dir / "pooled.csv", "summary": out_dir / "summary.json", "report": out_dir / "report.md"}
    res["field_year"].write_csv(paths["field_year"])
    res["field_period"].write_csv(paths["field_period"])
    res["pooled"].write_csv(paths["pooled"])
    paths["summary"].write_text(json.dumps({k: res[k] for k in ("fields", "scenarios", "inputs_sha256", "config_hash",
                                                                "created")}, indent=1, default=str))
    paths["report"].write_text(render_offline(res))
    return paths


def _fmt(v: Any) -> str:
    if v is None or (isinstance(v, float) and not np.isfinite(v)):
        return ""
    if isinstance(v, float) and v.is_integer() and abs(v) >= 100:
        return f"{int(v):,}"
    return f"{v:.2f}" if isinstance(v, float) else (f"{v:,}" if isinstance(v, int) else str(v))


def render_offline(res: dict[str, Any]) -> str:
    FY, FP, PO = res["field_year"], res["field_period"], res["pooled"]
    L = ["# Coverage audit: offline evaluation (no request made)", "",
         f"Created {res['created']}; configuration hash {res['config_hash']}.", "",
         "Status of criteria (decision D1, 21 Nov 2026): **P1** (70%) is reported only. **P1-S** (below 50%) is the exclusion rule; it is",
         "reported but never decides eligibility. **P2-P5** = proposals awaiting approval. Results: `pass` / `fail` only",
         "when the whole 95% interval is on one side of the threshold; `indeterminate` otherwise; `pending` = no local",
         "evidence (needs the audit). Every result here is **indicative**: it rests on the dry-run sample (20 papers",
         "per field-year) or on the dry run's population counts, not on an executed audit.", "",
         "## Field verdicts", "", "| Field | P1 70% (reported only) | P1-S below 50% (decision D1) | Field-years without local evidence |",
         "|---|---|---|---|"]
    for fid, v in res["fields"].items():
        L.append(f"| {v['field']} | {v['P1_strict_field_status']} | {v['P1S_field_status_unapproved']} | "
                 f"{v['years_without_any_local_evidence']} of {sum(v['P1_strict_years'].values())} |")
    L += ["", "## Pooled abstract coverage (dry-run years)", "",
          "A pooled population share below 70% would imply that at least one of those years is below 70% (strict P1",
          "fails). The implication is drawn only when the whole 95% interval is below 70%.", "",
          "| Field | Years | Weighted share | 95% interval | n (effective) | P(pooled share < 70%), normal approx. | Implication drawn |",
          "|---|---|---|---|---|---|---|"]
    for r in PO.iter_rows(named=True):
        L.append(f"| {r['field']} | {r['years']} | {r['estimate']:.3f} | {r['lo']:.3f}-{r['hi']:.3f} | {r['n']} ({r['n_eff']}) | "
                 f"{r['prob_pooled_below_threshold']:.2f} | {'yes' if r['implies_some_year_fails'] else 'no'} |")
    L += ["", "## Field-years with local evidence", "", "| Field | Year | Criterion | Status | Estimate | 95% interval | n (eff.) | Threshold | Result |",
          "|---|---|---|---|---|---|---|---|---|"]
    for r in FY.filter(pl.col("result") != PENDING).sort("field_id", "year", "criterion").iter_rows(named=True):
        L.append(f"| {r['field']} | {r['year']} | {r['criterion']} | {r['criterion_status']} | {_fmt(r.get('estimate'))} | "
                 f"{_fmt(r.get('lo'))}-{_fmt(r.get('hi'))} | {_fmt(r.get('n'))} ({_fmt(r.get('n_eff'))}) | "
                 f"{_fmt(r.get('threshold'))} | {r['result']} |")
    L += ["", "## Per period (P4 authors, P5 resolvable references)", "",
          "| Field | Period | Criterion | Years with evidence | Estimate | 95% interval | Result |", "|---|---|---|---|---|---|---|"]
    for r in FP.sort("field_id", "period", "criterion").iter_rows(named=True):
        L.append(f"| {r['field']} | {r['period']} | {r['criterion']} | {r.get('years_with_evidence') or '-'} | "
                 f"{_fmt(r.get('estimate'))} | {_fmt(r.get('lo'))}-{_fmt(r.get('hi'))} | {r['result']} |")
    L += ["", "## Scenarios (not a selection)", "", "| Scenario | Description | Rule | Verdict |", "|---|---|---|---|"]
    for r in res["scenarios"]:
        L.append(f"| {r['scenario']} | {r['description']} | {r['rule']} | {r['verdict']} |")
    n_pend = FY.filter(pl.col("result") == PENDING).height
    L += ["", "## Pending (needs the executed audit)", "",
          f"- {n_pend} field-year x criterion results have no local evidence (all of Computer Science; 2004-2011 and "
          "2020-2024 for Mathematics and Physics).",
          "- The P1 range rule (at most 15 points across years) cannot be evaluated from samples of 20 per year.",
          "- Exact population shares (A1-A4), type mix (A9), subfield coverage (A10), publishers (A11-A13), citing side",
          "  (B), resolvability subsample (C2), cost projection (D), flow probe (E1-E3), demonstration records (G).",
          "", "## Inputs", ""]
    for k, v in res["inputs_sha256"].items():
        L.append(f"- `{k}`: sha256 {v}")
    return "\n".join(L) + "\n"
