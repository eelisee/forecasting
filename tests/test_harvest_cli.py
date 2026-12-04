"""University harvest command: approval of the exact configuration, audit gate, resumable run (synthetic corpus)."""
import json

from typer.testing import CliRunner

from dfx.cli import app
from dfx.config import load_settings
from tests.conftest import CONFIGS


def _hash(tmp_path, profile="dryrun"):
    return load_settings(profile, CONFIGS, data_root=tmp_path).config_hash()


def test_harvest_needs_the_hash_of_the_current_configuration_and_a_completed_audit(tmp_path):
    env = {"DFX_DATA_ROOT": str(tmp_path), "OPENALEX_API_KEY": "k"}
    r = CliRunner().invoke(app, ["harvest", "--profile", "university", "--config-dir", str(CONFIGS), "--approve", "x"], env=env)
    assert r.exit_code == 1 and "Not approved" in r.output and "Nothing was sent" in r.output
    h = _hash(tmp_path, "university")
    r = CliRunner().invoke(app, ["harvest", "--profile", "university", "--config-dir", str(CONFIGS), "--approve", h], env=env)
    assert r.exit_code == 1 and "No completed coverage audit" in r.output


def test_harvest_runs_resumes_for_free_and_refuses_a_changed_configuration(tmp_path):
    env = {"DFX_DATA_ROOT": str(tmp_path)}
    h = _hash(tmp_path)
    args = ["harvest", "--profile", "dryrun", "--config-dir", str(CONFIGS), "--fixture", "--approve", h]
    r1 = CliRunner().invoke(app, args, env=env)
    assert r1.exit_code == 0, r1.output
    assert "Harvest complete" in r1.output
    r2 = CliRunner().invoke(app, args, env=env)                      # rerun: every stage is already stored
    assert r2.exit_code == 0 and r2.output.count("tables exist, skipped") >= 5
    rec = json.loads((tmp_path / "dryrun_fixture" / "harvest_approval.json").read_text())
    assert rec["config_hash"] == h
    rec["config_hash"] = "another"
    rec["settings"]["sample"]["papers_per_field_year"] += 1          # a genuinely different data configuration
    (tmp_path / "dryrun_fixture" / "harvest_approval.json").write_text(json.dumps(rec))
    r3 = CliRunner().invoke(app, args, env=env)
    assert r3.exit_code == 1 and "refusing to mix" in r3.output


def test_daily_limit_can_change_but_total_cap_and_data_settings_cannot(tmp_path):
    """21 Nov 2026: a new daily limit continues in the same data root; a higher total cap or other data settings
    are refused."""
    import shutil
    import yaml
    cfg = tmp_path / "cfg"
    shutil.copytree(CONFIGS, cfg)
    prof = cfg / "profiles" / "dryrun.yaml"

    def setp(**src):
        y = yaml.safe_load(prof.read_text()); y.setdefault("source", {}).update(src); prof.write_text(yaml.safe_dump(y))

    def run():
        h = load_settings("dryrun", cfg, data_root=tmp_path).config_hash()
        return CliRunner().invoke(app, ["harvest", "--profile", "dryrun", "--config-dir", str(cfg), "--fixture",
                                        "--approve", h], env={"DFX_DATA_ROOT": str(tmp_path)})
    setp(spend_limit_usd=0.5, daily_limit_usd=1.0)
    assert run().exit_code == 0
    setp(daily_limit_usd=35.0)                                   # operational change: continues
    r = run()
    assert r.exit_code == 0 and "only operational settings changed" in r.output and "tables exist, skipped" in r.output
    setp(spend_limit_usd=0.6)                                    # total cap raised: refused
    r = run()
    assert r.exit_code == 1 and "refusing to mix" in r.output
    setp(spend_limit_usd=0.4)                                    # lower total cap: allowed
    assert run().exit_code == 0
    y = yaml.safe_load(prof.read_text()); y["sample"]["papers_per_field_year"] += 1; prof.write_text(yaml.safe_dump(y))
    r = run()
    assert r.exit_code == 1 and "refusing to mix" in r.output     # data settings changed: refused
