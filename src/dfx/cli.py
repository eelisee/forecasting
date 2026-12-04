"""Command-line entry point. Run every command from the project root: `uv run dfx <command>`."""
from __future__ import annotations

import importlib
import json
import os
import platform
import shutil
import sys
from pathlib import Path

import typer

from dfx import __version__
from dfx.config import load_settings
from dfx.errors import BudgetExhausted, DfxError

app = typer.Typer(add_completion=False, no_args_is_help=True, help="Forecasting the diffusion of scientific ideas.")
CONFIG = typer.Option(Path("configs"), "--config-dir", help="Directory holding base.yaml and profiles/.")
PROFILE = typer.Option("dryrun", "--profile", help="Configuration profile.")


def _guard(fn):  # turn known errors into short messages; exit code 2 for budget stops, 1 otherwise
    try:
        return fn()
    except BudgetExhausted as exc:
        typer.secho(f"\nStopped cleanly: {exc}", fg=typer.colors.YELLOW)
        raise typer.Exit(2)
    except DfxError as exc:
        typer.secho(f"\nError: {exc}", fg=typer.colors.RED)
        raise typer.Exit(1)
    except KeyboardInterrupt:
        typer.secho("\nInterrupted. Completed requests are cached; run the same command again to resume.",
                    fg=typer.colors.YELLOW)
        raise typer.Exit(130)


@app.command()
def doctor(profile: str = PROFILE, config_dir: Path = CONFIG) -> None:
    """Check the local environment. Makes no API request."""
    ok = True

    def line(label: str, good: bool, detail: str, required: bool = True) -> None:
        nonlocal ok
        ok &= good or not required
        mark = "ok  " if good else ("FAIL" if required else "note")
        typer.echo(f"[{mark}] {label}: {detail}")

    line("dfx", True, __version__)
    line("python", sys.version_info >= (3, 10), platform.python_version())
    line("platform", True, f"{platform.system()} {platform.machine()}")
    for mod in ("httpx", "pydantic", "yaml", "polars", "numpy", "sklearn", "typer"):
        try:
            m = importlib.import_module(mod)
            line(mod, True, getattr(m, "__version__", "installed"))
        except Exception as exc:  # noqa: BLE001
            line(mod, False, f"cannot import ({exc})")
    try:
        import lightgbm
        import numpy as np
        x = np.random.default_rng(0).normal(size=(200, 3))
        lightgbm.LGBMClassifier(n_estimators=5, verbose=-1).fit(x, (x[:, 0] > 0).astype(int))
        line("lightgbm", True, f"{lightgbm.__version__}, trains (CPU)", required=False)
    except Exception as exc:  # noqa: BLE001
        line("lightgbm", False, "not usable yet; optional until the model increment. Install with "
             f"`uv sync --extra gbm` and, on macOS, `brew install libomp` ({type(exc).__name__})", required=False)
    line("OPENALEX_API_KEY", bool(os.environ.get("OPENALEX_API_KEY")),
         "set (value not shown)" if os.environ.get("OPENALEX_API_KEY") else
         "not set in this terminal; needed for `dfx probe` and `dfx dryrun`, not for `--fixture`", required=False)
    try:
        s = load_settings(profile, config_dir)
        s.data_root.mkdir(parents=True, exist_ok=True)
        free = shutil.disk_usage(s.data_root).free / 1e9
        line("data root", free > 5, f"{s.data_root} ({free:,.0f} GB free)")
        line("spending limit", True, f"${s.source.spend_limit_usd:.2f} total, ${s.source.daily_limit_usd:.2f} per day")
    except DfxError as exc:
        line("configuration", False, str(exc))
    typer.echo("\nEnvironment is ready." if ok else "\nFix the FAIL lines above before continuing.")
    raise typer.Exit(0 if ok else 1)


@app.command()
def probe(profile: str = PROFILE, config_dir: Path = CONFIG, fixture: bool = typer.Option(False, "--fixture")) -> None:
    """Ask OpenAlex a few cheap questions (about 40 list calls) and record which query forms work."""
    from dfx.harvest import Harvester
    from dfx.pipeline import make_client
    from dfx.store import Paths

    def run() -> None:
        s = load_settings(profile, config_dir)
        if fixture:
            s.data_root = s.data_root.with_name(s.data_root.name + "_fixture")
        _need_key(fixture)
        client = make_client(s, fixture)
        try:
            Harvester(s, client, Paths(s.data_root), typer.echo).probe()
            typer.echo(f"Spent ${client.spent:.4f} so far in {s.data_root}")
        finally:
            client.close()

    _guard(run)


def _need_key(fixture: bool) -> None:
    if not fixture and not os.environ.get("OPENALEX_API_KEY"):
        typer.secho('OPENALEX_API_KEY is not set in this terminal. Run:  export OPENALEX_API_KEY="your key"',
                    fg=typer.colors.RED)
        raise typer.Exit(1)


@app.command()
def dryrun(profile: str = PROFILE, config_dir: Path = CONFIG,
           fixture: bool = typer.Option(False, "--fixture", help="Use the synthetic corpus: offline, free.")) -> None:
    """Run every stage on a small sample and check the success criteria. Safe to repeat: it resumes."""
    from dfx.pipeline import run_dryrun

    def run() -> None:
        s = load_settings(profile, config_dir)
        if fixture:
            s.data_root = s.data_root.with_name(s.data_root.name + "_fixture")
        _need_key(fixture)
        typer.echo(f"Profile {s.profile} | data root {s.data_root} | spending limit ${s.source.spend_limit_usd:.2f}")
        result = run_dryrun(s, fixture, typer.echo, config_dir)
        n_fail = sum(not c["pass"] for c in result["checks"].values())
        colour = typer.colors.GREEN if result["passed"] else typer.colors.RED
        typer.secho(f"\nDry run {'PASSED' if result['passed'] else f'FAILED ({n_fail} checks)'} "
                    f"in {result['seconds']} s", fg=colour)
        if not result["passed"]:
            raise typer.Exit(1)

    _guard(run)


@app.command()
def harvest(profile: str = typer.Option("university", "--profile", help="A university harvest profile."),
            config_dir: Path = CONFIG,
            approve: str = typer.Option("", "--approve", help="The configuration hash shown by --show (freezes it)."),
            show: bool = typer.Option(False, "--show", help="Print the configuration and its hash. Sends nothing."),
            fixture: bool = typer.Option(False, "--fixture", help="Synthetic corpus: offline, free (for testing)."),
            add_test_papers: bool = typer.Option(False, "--add-test-papers",
                help="Live tests only: add papers to sample.target_ids in the same data root, so the spending "
                     "recorded there keeps counting against the same cap. Nothing else may change.")) -> None:
    """University harvest: every stage in order, resumable (rerun the same command; stored responses are free).

    Refused unless (1) --approve equals the hash of the configuration as it is now, so any later change to the
    profile needs a new approval, and (2) a completed coverage audit exists for this project (not for --fixture).
    The spending caps of the profile are enforced before every request."""
    from dfx.harvest import Harvester
    from dfx.pipeline import make_client
    from dfx.store import Paths

    def run() -> None:
        s = load_settings(profile, config_dir)
        h = s.config_hash()
        if fixture:
            s.data_root = s.data_root.with_name(s.data_root.name + "_fixture")
        if show:
            typer.echo(json.dumps(s.model_dump(mode="json"), indent=1, default=str))
            typer.echo(f"\nConfiguration hash: {h}  (pass to --approve to run this exact configuration)")
            db = s.data_root / "raw" / "http_cache.sqlite"
            if db.exists():                       # read-only: what this data root has already spent
                import sqlite3
                con = sqlite3.connect(f"file:{db}?mode=ro&immutable=1", uri=True)
                spent = float(con.execute("SELECT COALESCE(SUM(cost_usd), 0) FROM ledger").fetchone()[0])
                con.close()
                typer.echo(f"Already spent in {s.data_root}: ${spent:.4f}; cap ${s.source.spend_limit_usd:.2f}; "
                           f"remaining ${max(s.source.spend_limit_usd - spent, 0):.4f}")
            return
        if approve != h:
            typer.secho(f"Not approved: --approve must be {h}, the hash of profile '{profile}' as it is now. "
                        "Nothing was sent.", fg=typer.colors.RED)
            raise typer.Exit(1)
        audit_done = s.data_root.parent / "audit" / "executed" / "execution.json"
        if s.harvest.require_audit and not fixture and not (
                audit_done.exists() and json.loads(audit_done.read_text()).get("complete")):
            typer.secho(f"No completed coverage audit at {audit_done}. The audit is the gate before the harvest. "
                        "Nothing was sent.", fg=typer.colors.RED)
            raise typer.Exit(1)
        _need_key(fixture)
        paths = Paths(s.data_root)
        rec = paths.root / "harvest_approval.json"
        force: bool | set[str] = False
        if rec.exists() and json.loads(rec.read_text())["config_hash"] != h and not add_test_papers:
            old = json.loads(rec.read_text())
            if _operational_change_problem(old["settings"], s.model_dump(mode="json")) is None:
                # only the daily limit, retry settings or a lower total cap changed: the data are the same
                history = old.get("history", [{k: old[k] for k in ("config_hash", "approved_at")}])
                history.append({"config_hash": h, "approved_at": __import__("datetime").datetime.now(
                    __import__("datetime").timezone.utc).isoformat(timespec="seconds"), "operational_change": True})
                rec.write_text(json.dumps({**old, "config_hash": h, "approved_at": history[-1]["approved_at"],
                                           "settings": s.model_dump(mode="json"), "history": history},
                                          indent=1, default=str))
                typer.echo(f"Configuration {old['config_hash']} -> {h}: only operational settings changed "
                           "(daily limit, retries); data settings and total cap unchanged or lower. Continuing.")
        if rec.exists() and json.loads(rec.read_text())["config_hash"] != h:
            old = json.loads(rec.read_text())
            problem = _test_extension_problem(old["settings"], s.model_dump(mode="json")) if add_test_papers else \
                "use --add-test-papers only for adding live-test papers"
            if problem:
                typer.secho(f"This data root was harvested with configuration {old['config_hash']}; refusing to mix it "
                            f"with {h}: {problem}. Nothing was sent.", fg=typer.colors.RED)
                raise typer.Exit(1)
            history = old.get("history", [{k: old[k] for k in ("config_hash", "approved_at")}])
            history.append({"config_hash": h, "approved_at": __import__("datetime").datetime.now(
                __import__("datetime").timezone.utc).isoformat(timespec="seconds"),
                "added_target_ids": sorted(set(s.sample.target_ids) - set(old["settings"]["sample"]["target_ids"]))})
            rec.write_text(json.dumps({"config_hash": h, "profile": profile, "approved_at": history[-1]["approved_at"],
                                       "settings": s.model_dump(mode="json"), "history": history,
                                       "extension_complete": False}, indent=1, default=str))
            force = {"targets", "citers", "refs", "author_histories"}     # paper-dependent stages only
        elif rec.exists() and json.loads(rec.read_text()).get("extension_complete") is False:
            force = {"targets", "citers", "refs", "author_histories"}     # resume an interrupted extension
        elif add_test_papers:
            typer.secho("--add-test-papers needs a data root already harvested with a smaller target list.",
                        fg=typer.colors.RED)
            raise typer.Exit(1)
        if not rec.exists():
            rec.write_text(json.dumps({"config_hash": h, "profile": profile,
                                       "approved_at": __import__("datetime").datetime.now(
                                           __import__("datetime").timezone.utc).isoformat(timespec="seconds"),
                                       "settings": s.model_dump(mode="json")}, indent=1, default=str))
        client = make_client(s, fixture)
        typer.echo(f"Profile {profile} | config {h} | data root {s.data_root} | cap ${s.source.spend_limit_usd:.2f}"
                   f" (daily ${s.source.daily_limit_usd:.2f})")
        typer.echo(f"Spending already recorded in this data root: ${client.spent:.4f}; remaining under the cap: "
                   f"${max(s.source.spend_limit_usd - client.spent, 0):.4f}")
        try:
            hv = Harvester(s, client, paths, typer.echo)
            hv.probe()
            hv.run(force)
            if force:
                r = json.loads(rec.read_text()); r["extension_complete"] = True
                rec.write_text(json.dumps(r, indent=1, default=str))
        finally:
            typer.echo(f"Spent in this data root: ${client.spent:.4f}")
            client.close()
        typer.echo(f"Harvest complete. Live requests this run: {client.live}. Next: dfx build --profile {profile}")

    _guard(run)


def _operational_change_problem(old: dict, new: dict) -> str | None:
    """Allowed between two runs in one data root without new data: the daily limit, retry settings, a lower (never
    higher) total cap, and switching require_reported_cost on. Returns the reason for refusing, or None."""
    ops = ("daily_limit_usd", "max_retries", "max_backoff_s", "require_reported_cost", "spend_limit_usd")
    strip = lambda d: {**d, "source": {k: v for k, v in d["source"].items() if k not in ops}}  # noqa: E731
    if strip(old) != strip(new):
        return "data settings differ"
    if new["source"]["spend_limit_usd"] > old["source"]["spend_limit_usd"]:
        return "the total spending cap may not be raised"
    if old["source"].get("require_reported_cost") and not new["source"].get("require_reported_cost"):
        return "source.require_reported_cost may not be switched off"
    return None


def _test_extension_problem(old: dict, new: dict) -> str | None:
    """Allowed between two live-test runs in one data root: more target ids (a superset) and tighter safeguards.
    Returns the reason for refusing, or None."""
    o_ids, n_ids = old["sample"].get("target_ids") or [], new["sample"].get("target_ids") or []
    if not o_ids or not set(o_ids) < set(n_ids):
        return "the new sample.target_ids must contain every earlier test paper and at least one more"
    if new["source"]["spend_limit_usd"] > old["source"]["spend_limit_usd"] or \
            new["source"]["daily_limit_usd"] > old["source"]["daily_limit_usd"]:
        return "the spending caps may not be raised when papers are added"
    strip = lambda d: {**d, "sample": {k: v for k, v in d["sample"].items() if k != "target_ids"},  # noqa: E731
                       "source": {k: v for k, v in d["source"].items()
                                  if k not in ("spend_limit_usd", "daily_limit_usd", "require_reported_cost")}}
    if strip(old) != strip(new):
        return "settings other than sample.target_ids and the safeguards differ"
    if old["source"].get("require_reported_cost") and not new["source"].get("require_reported_cost"):
        return "source.require_reported_cost may not be switched off"
    return None


@app.command("budget")
def budget_cmd(profile: str = PROFILE, config_dir: Path = CONFIG,
               fixture: bool = typer.Option(False, "--fixture")) -> None:
    """Show what has been spent in this data root and the projection for the university sample. No API request."""
    from dfx import budget
    from dfx.sources.openalex import OpenAlexClient
    from dfx.store import Paths, read_table

    def run() -> None:
        s = load_settings(profile, config_dir)
        if fixture:
            s.data_root = s.data_root.with_name(s.data_root.name + "_fixture")
        paths = Paths(s.data_root)
        client = OpenAlexClient(s.source, s.data_root, api_key="")
        try:
            n = read_table(paths.table("normalized", "targets")).height if paths.has("normalized", "targets") else 0
            subs = read_table(paths.table("normalized", "subfields")).height if paths.has("normalized", "subfields") else 252
            typer.echo(budget.render(budget.report(client, s, n, subs, config_dir)))
        finally:
            client.close()

    _guard(run)


def _offline() -> None:
    os.environ["DFX_OFFLINE"] = "1"      # the API client refuses any request that is not already cached


@app.command()
def verify(profile: str = PROFILE, config_dir: Path = CONFIG) -> None:
    """Read-only integrity check of the profile's data: table checksums and the SQLite cache. Writes nothing."""
    from dfx.store import verify_data_root

    def run() -> None:
        s = load_settings(profile, config_dir)
        rows = verify_data_root(s.data_root)
        for r in rows:
            typer.echo(f"{r['status']:<22} {r['kind']:<6} {r['item']}" + (f"  ({r['note']})" if r.get("note") else ""))
        bad = [r for r in rows if r["status"].startswith(("CHECKSUM", "INTEGRITY"))]
        typer.echo(f"{len(rows)} items checked; {len(bad)} problems; "
                   f"{sum(r['status'] == 'no checksum recorded' for r in rows)} tables written before checksums existed.")
        if bad:
            raise typer.Exit(1)

    _guard(run)


@app.command()
def build(profile: str = PROFILE, config_dir: Path = CONFIG,
          rebuild_panel: bool = typer.Option(False, help="Recompute events and risk sets even if they exist.")) -> None:
    """Risk sets and features from the stored tables. Offline: makes no API request."""
    from dfx.offline import build_features_table

    def run() -> None:
        _offline()
        s = load_settings(profile, config_dir)
        path = build_features_table(s, rebuild_panel, typer.echo)
        typer.echo(f"Features written to {path}")

    _guard(run)


@app.command()
def evaluate(profile: str = PROFILE, config_dir: Path = CONFIG,
             outcome: str = typer.Option("C", help="C (contact) or A (confirmed arrival)."),
             horizon: int = typer.Option(1, help="Horizon in years."),
             m2: bool = typer.Option(True, help="Include the boosted model."),
             ablation: bool = typer.Option(True, help="Fit M1 on all eight channel subsets."),
             boot: int = typer.Option(200, help="Paper-cluster bootstrap replicates."),
             timing: str = typer.Option("all", help="all (primary) or ex_ante (secondary: blocks known at publication)."),
             ) -> None:
    """University evaluation on the development origins. Offline; refuses confirmation origins before G3."""
    from dfx.offline import evaluate_run

    def run() -> None:
        _offline()
        s = load_settings(profile, config_dir)
        out = evaluate_run(s, outcome, horizon, m2, ablation, boot, typer.echo, timing)
        typer.echo(f"Results written to {out}")

    _guard(run)


@app.command()
def audit(profile: str = typer.Option("audit", "--profile", help="Profile with an 'audit' section."),
          config_dir: Path = CONFIG,
          plan: bool = typer.Option(False, "--plan", help="Print and save the request plan. Sends nothing."),
          full: bool = typer.Option(False, "--full", help="With --plan: print every request."),
          offline: bool = typer.Option(False, "--offline", help="Evaluate the criteria on local evidence only."),
          execute: bool = typer.Option(False, "--execute", help="Send the planned requests (needs --approve)."),
          approve: str = typer.Option("", "--approve", help="With --execute: the plan digest printed by --plan.")) -> None:
    """Coverage audit. --plan and --offline never send a request. --execute sends exactly the approved plan's
    fixed requests, within the profile's spending cap, and can be rerun to resume (stored pages are free)."""
    from dfx import audit as A

    def run() -> None:
        s = load_settings(profile, config_dir)
        dry = s.data_root.parent / "dryrun"
        if execute:
            from dfx.sources.openalex import OpenAlexClient
            _need_key(False)
            p = A.build_plan(s, dry)
            client = OpenAlexClient(s.source, s.data_root)
            client.stage = "audit"
            res = A.execute(s, p, client, approve or None, s.data_root / "executed", typer.echo)
            typer.echo((s.data_root / "executed" / "report.md").read_text())
            if not res["complete"]:
                raise typer.Exit(2)
            return
        _offline()
        if not (plan or offline):
            typer.echo("Choose --plan and/or --offline. Nothing was done.")
            raise typer.Exit(1)
        if plan:
            p = A.build_plan(s, dry)
            typer.echo(A.render_plan(p, s, full=full))
            out = A.write_plan(p, s, s.data_root / "plan")
            typer.echo(f"\nPlan written to {out['text'].parent}")
            typer.echo(f"Plan digest (pass to --execute --approve after review): {A.plan_requests_digest(p)}")
        if offline:
            res = A.evaluate_offline(s, dry, config_dir)
            out = A.write_offline(res, s.data_root / "offline")
            typer.echo(out["report"].read_text())
            typer.echo(f"Offline evaluation written to {out['report'].parent}")

    _guard(run)


@app.command("labels-v1")
def labels_v1_cmd(parts: str = typer.Option("0", help="Parts to use, e.g. '0' or '0,1,2' or 'all'."),
                  profile: str = PROFILE, config_dir: Path = CONFIG,
                  download: bool = typer.Option(True, help="Download missing parts (about 740 MB each).")) -> None:
    """Inspect the frozen version-1 topic labels and join them to the harvested works. Uses no API budget."""
    from dfx import labels_v1
    from dfx.store import Paths, read_table

    def run() -> None:
        s = load_settings(profile, config_dir)
        paths = Paths(s.data_root)
        dest = s.data_root.parent / "labels_v1"
        idx = list(range(labels_v1.PARTS)) if parts == "all" else [int(p) for p in parts.split(",")]
        files = [labels_v1.fetch(i, dest, typer.echo) if download else dest / labels_v1.part_name(i) for i in idx]
        info = labels_v1.inspect(files[0])
        typer.echo(json.dumps(info, indent=2))
        ids: set[int] = set()
        for name, col in (("targets", "paper_id"), ("citers", "citing_id")):
            if paths.has("normalized", name):
                ids |= set(read_table(paths.table("normalized", name))[col].to_list())
        if not ids:
            typer.echo("No harvested works yet; run the dry run first to test the join.")
            return
        stats = labels_v1.join(ids, files, paths.table("normalized", "labels_v1"), typer.echo)
        typer.echo(json.dumps(stats, indent=2))
        (dest / "validation.json").write_text(json.dumps({"inspect": info, "join": stats}, indent=2))

    _guard(run)


if __name__ == "__main__":
    app()
