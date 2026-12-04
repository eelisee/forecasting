"""The dry run: every stage on a small sample, with automatic checks of the success criteria."""
from __future__ import annotations

import json
import time
from datetime import datetime, timezone
from pathlib import Path
from typing import Any, Callable

import numpy as np
import polars as pl

from dfx import budget, panel
from dfx.config import Settings
from dfx.evaluate import MAX_SHARE_AT_BOUNDS, forecast_problems, rolling_origin
from dfx.features import KEYS, REGISTRY, Ctx, build_features, feature_columns
from dfx.harvest import Harvester
from dfx.models import Forecaster
from dfx.sources.openalex import OpenAlexClient
from dfx.store import Paths, read_table, write_table


def make_client(settings: Settings, fixture: bool) -> OpenAlexClient:
    if fixture:
        from dfx.sources.fake import FakeOpenAlex
        return OpenAlexClient(settings.source, settings.data_root, transport=FakeOpenAlex().transport(),
                              api_key="fixture-key", sleep=lambda s: None)
    return OpenAlexClient(settings.source, settings.data_root)


def run_dryrun(settings: Settings, fixture: bool = False, echo: Callable[[str], None] = print,
               config_dir: Path = Path("configs")) -> dict[str, Any]:
    t0 = time.monotonic()
    paths = Paths(settings.data_root)
    client = make_client(settings, fixture)
    checks: dict[str, dict[str, Any]] = {}

    def check(name: str, ok: bool, detail: str) -> None:
        checks[name] = {"pass": bool(ok), "detail": detail}
        echo(f"  [{'PASS' if ok else 'FAIL'}] {name}: {detail}")

    try:
        echo(f"\n== 1. Probe ({'synthetic fixture' if fixture else 'OpenAlex API'}) ==")
        harvester = Harvester(settings, client, paths, echo)
        rep = harvester.probe()
        failed = [k for k, v in rep["checks"].items() if not v["ok"]]
        check("probe", not failed, "all query forms work" if not failed else f"failed: {failed}")
        mode = "batched (100 papers per request)" if harvester.caps["cites_or"] else "one request per paper (fallback)"
        check("batched_cites", True, f"citing works retrieved in mode: {mode}")

        echo("\n== 2. Harvest ==")
        harvester.run()
        targets = read_table(paths.table("normalized", "targets"))
        planned = (len(settings.sample.origin_fields) * settings.sample.papers_per_field_year
                   * (settings.sample.publication_years[1] - settings.sample.publication_years[0] + 1))
        asked = json.loads(paths.table("normalized", "targets").with_suffix(".manifest.json").read_text())["requested"]
        check("targets", targets.height >= 0.95 * asked,
              f"{targets.height} papers sampled of {asked} requested ({planned} planned; strata smaller than "
              "their quota are taken whole)")
        man = json.loads(paths.table("normalized", "citers").with_suffix(".manifest.json").read_text())
        n_cit = man["rows"]
        check("citation_mapping", man["unmapped_citers"] <= 0.01 * max(n_cit, 1),
              f"{n_cit} citing works, {man['unmapped_citers']} could not be mapped to a target")
        ref_man = json.loads(paths.table("normalized", "ref_meta").with_suffix(".manifest.json").read_text())
        check("reference_lookup", ref_man["rows"] >= 0.9 * max(ref_man["requested"], 1),
              f"{ref_man['rows']} of {ref_man['requested']} referenced works found")

        echo("\n== 3. Save and reload ==")
        bad = []
        for f in sorted((paths.root / "normalized").glob("*.parquet")):
            rows = json.loads(f.with_suffix(".manifest.json").read_text())["rows"]
            if pl.read_parquet(f).height != rows:
                bad.append(f.name)
        check("save_reload", not bad, "every table reloads with its recorded row count" if not bad else f"mismatch: {bad}")
        before = client.live
        client.stage = "resume_check"
        harvester.subfields()
        check("cache_resume", client.live == before, f"repeating a finished stage made {client.live - before} new requests")

        echo("\n== 4. Paper-subfield observations ==")
        stats = panel.run(paths, settings.contract)
        pairs = read_table(paths.table("panel", "pairs"))
        check("events", stats["contact_events"] > 0 and stats["confirmed_events"] > 0,
              f"{stats['contact_events']} contact and {stats['confirmed_events']} confirmed-arrival events; "
              f"{stats['self_citations']} self-citations excluded")
        h = settings.evaluation.horizon
        labelled = {k: int(pairs[f"y_{k}_h{h}"].is_not_null().sum()) for k in ("C", "A")}
        leak = pairs.filter(~pl.col("at_risk_C") & pl.col(f"y_C_h{h}").is_not_null()).height
        sealed = pairs.filter((pl.col("origin_year") + h >= settings.contract.sealed_from_year)
                              & pl.col(f"y_C_h{h}").is_not_null()).height
        check("risk_sets", min(labelled.values()) > 0 and leak == 0,
              f"{pairs.height:,} pairs; labelled rows {labelled}; labels on pairs not at risk: {leak}")
        check("sealing", settings.contract.unsealed or sealed == 0, f"labels using 2023+ citations: {sealed}")

        echo("\n== 5. Features ==")
        ctx = Ctx(paths, settings.contract)
        feat = build_features(pairs, ctx)
        cols = feature_columns(feat)
        write_table(feat, paths.table("features", "features"), {"blocks": list(REGISTRY), "columns": cols})
        check("features", feat.height == pairs.height and len(cols) >= 10,
              f"{len(cols)} columns from {len(REGISTRY)} blocks, {feat.height:,} rows")
        cut = min(settings.evaluation.test_origins)
        future_free = Ctx(paths, settings.contract, overrides={
            "citations": ctx.t("citations").filter(pl.col("cite_year") <= cut),
            "events": ctx.t("events").with_columns(
                pl.when(pl.col("contact_year") <= cut).then(pl.col("contact_year")).otherwise(None).alias("contact_year")),
            "atlas_text": ctx.t("atlas_text").filter(pl.col("pub_year") <= cut)})
        early = pairs.filter(pl.col("origin_year") <= cut)
        a = build_features(early, future_free).sort(KEYS).select(cols).to_numpy()
        b = feat.filter(pl.col("origin_year") <= cut).sort(KEYS).select(cols).to_numpy()
        same = bool(np.allclose(np.nan_to_num(a.astype(float), nan=-9.0), np.nan_to_num(b.astype(float), nan=-9.0)))
        check("no_leakage", same, f"features up to origin {cut} are unchanged when all later records are removed")

        echo("\n== 6. Model and evaluation ==")
        run_dir = paths.root / "runs" / datetime.now(timezone.utc).strftime("dryrun_%Y%m%dT%H%M%SZ")
        run_dir.mkdir(parents=True, exist_ok=True)
        metrics, model = rolling_origin(feat, settings, run_dir)
        done = [m for m in metrics if m.get("model")]
        valid = all(0 < m["min_q"] and m["max_q"] < 1 for m in done)
        problems = [f"{m['outcome']} {m['test_origin']} {m['model']}: {'; '.join(p)}"
                    for m in done if (p := forecast_problems(m))]
        check("evaluation", bool(done) and valid and not problems,
              f"{len(done)} model-origin-outcome results; every model ranks its training rows at least as well as "
              f"chance and puts at most {MAX_SHARE_AT_BOUNDS:.1%} of forecasts on the clipping bounds"
              if bool(done) and valid and not problems else
              f"{len(problems)} of {len(done)} results are numerically unsound: " + " | ".join(problems[:4]))
        for m in done:
            if m["test_origin"] == max(settings.evaluation.test_origins):
                top = "n/a" if m["top3_hit"] is None else f"{m['top3_hit']:.2f}"
                echo(f"     {m['outcome']:<18}{m['model']:<16} log score {m['log_score']:.5f}  "
                     f"skill {m['skill_vs_climatology']:+.3f}  O/E {m['observed_over_expected']:.2f}  top-3 {top}  "
                     f"train AUC {m['train_auc']:.3f}  at bounds {m['share_at_bounds']:.2%}")
        if model is not None:
            sample = feat.filter(pl.col("origin_year") == max(settings.evaluation.test_origins)).head(5000)
            model.save(run_dir / "model.joblib")
            same_pred = bool(np.array_equal(model.predict_proba(sample), Forecaster.load(run_dir / "model.joblib").predict_proba(sample)))
            check("model_reload", same_pred, "the saved model reloads and reproduces its forecasts exactly")
        else:
            check("model_reload", False, "no model was fitted")

        echo("\n== 7. API budget ==")
        subs = read_table(paths.table("normalized", "subfields")).height
        bud = budget.report(client, settings, targets.height, subs, config_dir)
        check("budget", client.spent <= settings.source.spend_limit_usd + 1e-9,
              f"${client.spent:.4f} spent in total, limit ${settings.source.spend_limit_usd:.2f}; "
              f"{bud['total_requests']} requests logged")
        if fixture:
            echo("(synthetic corpus: the figures below only show the report's format)")
        echo(budget.render(bud))
        result = {"profile": settings.profile, "fixture": fixture, "config_hash": settings.config_hash(),
                  "passed": all(c["pass"] for c in checks.values()), "checks": checks, "panel": stats,
                  "probe": rep, "metrics": metrics, "budget": bud, "seconds": round(time.monotonic() - t0, 1)}
        (run_dir / "report.json").write_text(json.dumps(result, indent=2, default=str))
        (run_dir / "budget.txt").write_text(budget.render(bud))
        echo(f"\nReport written to {run_dir}")
        return result
    finally:
        client.close()
