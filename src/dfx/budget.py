"""Measured API consumption and its extrapolation to the planned university sample."""
from __future__ import annotations

import math
from pathlib import Path
from typing import Any

from dfx.config import Settings, load_settings
from dfx.sources.openalex import OpenAlexClient

MEASURED_PER_PAPER = ("citers", "refs", "author_histories")
# Not exercised by the dry run; figures are the specification's estimates and are labelled as such.
NOT_YET_MEASURED = {"field flows and venue tables (estimate from the specification)": 17000,
                    "coverage audit (estimate from the specification)": 2000}


def _fixed_calls(u: Settings, n_subfields: int, group_pages: int) -> dict[str, int]:
    """Calls that follow from the university configuration by arithmetic, not from measurement."""
    s = u.sample
    years = s.publication_years[1] - s.publication_years[0] + 1
    cells = len(s.origin_fields) * years * len(s.citation_strata)
    size_years = s.size_years[1] - s.size_years[0] + 1
    return {
        "targets: one count call per sampling cell": cells,
        "subfields list": math.ceil(n_subfields / u.source.per_page),
        "subfield sizes": size_years * group_pages,
        "atlas text": n_subfields * math.ceil(s.atlas_text_per_subfield / 100),
    }


def report(client: OpenAlexClient, settings: Settings, n_targets: int, n_subfields: int,
           config_dir: Path = Path("configs")) -> dict[str, Any]:
    stages = client.stage_summary()
    by = {s["stage"]: s for s in stages}
    price = settings.source.price_list_usd
    rates = {st: by.get(st, {}).get("requests", 0) / max(n_targets, 1) for st in MEASURED_PER_PAPER}
    size_years = settings.sample.size_years[1] - settings.sample.size_years[0] + 1
    group_pages = max(1, round(by.get("sizes", {}).get("requests", size_years) / size_years))
    out: dict[str, Any] = {
        "measured": stages,
        "total_requests": sum(s["requests"] for s in stages),
        "total_cost_usd": round(sum(s["cost_usd"] for s in stages), 6),
        "requests_with_cost_reported_by_api": sum(s["cost_reported_by_api"] for s in stages),
        "target_papers": n_targets,
        "calls_per_target_paper": {k: round(v, 4) for k, v in rates.items()},
        "megabytes_per_target_paper": round(sum(s["megabytes"] for s in stages) / max(n_targets, 1), 4),
        "projection": [],
    }
    try:
        uni = load_settings("university", config_dir)
    except Exception:  # the projection is optional; the measurement above is not
        return out
    fixed = _fixed_calls(uni, n_subfields, group_pages)
    for n in settings.planned_targets:
        per_paper = {f"{st} (measured rate)": round(rates[st] * n) for st in MEASURED_PER_PAPER}
        sample_calls = {"targets: sample calls": math.ceil(n / 100) + len(uni.sample.origin_fields)}
        lines = {**sample_calls, **per_paper, **fixed, **NOT_YET_MEASURED}
        calls = sum(lines.values())
        out["projection"].append({
            "target_papers": n, "calls": calls, "cost_usd": round(calls * price, 2),
            "days_on_free_budget": round(calls * price / 1.0, 1), "lines": lines,
        })
    return out


def render(rep: dict[str, Any]) -> str:
    rows = ["Measured in this data root", f"{'stage':<18}{'requests':>10}{'cost $':>10}{'MB':>9}{'seconds':>9}"]
    for s in rep["measured"]:
        rows.append(f"{s['stage']:<18}{s['requests']:>10}{s['cost_usd']:>10.4f}{s['megabytes']:>9.1f}{s['seconds']:>9.1f}")
    rows.append(f"{'total':<18}{rep['total_requests']:>10}{rep['total_cost_usd']:>10.4f}")
    rows.append(f"cost reported by the API on {rep['requests_with_cost_reported_by_api']} of {rep['total_requests']} "
                "requests; the rest use the configured list price")
    rows.append(f"calls per target paper: {rep['calls_per_target_paper']}")
    for p in rep["projection"]:
        rows.append(f"\nProjection for {p['target_papers']:,} target papers: {p['calls']:,} calls, "
                    f"${p['cost_usd']:.2f}, {p['days_on_free_budget']} days on the free budget")
        for k, v in p["lines"].items():
            rows.append(f"  {k:<62}{v:>9,}")
    return "\n".join(rows)
