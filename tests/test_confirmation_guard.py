"""Confirmation origins (2019-2021) cannot be scored before the G3 model freeze (decisions log, PD-1)."""
import json

import pytest

from dfx import evaluate
from dfx.config import load_settings
from dfx.errors import ProtocolError
from tests.conftest import CONFIGS
from tests.test_evaluate import synthetic_features


def frozen(tmp_path, **over):
    rec = {"gate": "G3", "model_set": ["b0_climatology", "b1_gravity"], **over}
    path = tmp_path / "freeze_G3.json"
    path.write_text(json.dumps(rec))
    return path


def test_profiles_keep_confirmation_origins_out_of_the_test_set():
    for profile in ("dryrun", "university"):
        s = load_settings(profile, CONFIGS)
        assert s.evaluation.confirmation_origins == [2019, 2020, 2021]
        assert not set(s.evaluation.test_origins) & set(s.evaluation.confirmation_origins)
        assert s.evaluation.freeze_record is None


def test_development_origins_need_no_freeze_record(settings):
    evaluate.guard_origins(settings, [2012, 2015, 2018])           # no error, nothing written


@pytest.mark.parametrize("origins", [[2019], [2018, 2020], [2021]])
def test_confirmation_origin_without_freeze_record_is_refused(settings, origins):
    with pytest.raises(ProtocolError, match="confirmation origins"):
        evaluate.guard_origins(settings, origins)


def test_missing_or_invalid_freeze_record_is_refused(settings, tmp_path):
    settings.evaluation.freeze_record = tmp_path / "does_not_exist.json"
    with pytest.raises(ProtocolError):
        evaluate.guard_origins(settings, [2019])
    for bad in ({"gate": "G2", "model_set": ["b0"]}, {"gate": "G3", "model_set": []}):
        settings.evaluation.freeze_record = frozen(tmp_path, **bad)
        with pytest.raises(ProtocolError):
            evaluate.guard_origins(settings, [2019])


def test_rolling_origin_refuses_before_fitting_anything(settings, tmp_path, monkeypatch):
    fitted = []
    monkeypatch.setattr(evaluate, "ladder", lambda seed: fitted.append(seed) or [])
    settings.evaluation.test_origins = [2018, 2019]
    with pytest.raises(ProtocolError):
        evaluate.rolling_origin(synthetic_features(), settings, tmp_path)
    assert fitted == [] and not (tmp_path / "metrics.csv").exists()


def test_opening_is_logged_and_a_changed_configuration_cannot_reopen(settings, tmp_path):
    settings.evaluation.freeze_record = frozen(tmp_path)
    evaluate.guard_origins(settings, [2019, 2020, 2021])
    evaluate.guard_origins(settings, [2019, 2020, 2021])           # same configuration: a reproducible re-run
    log = (tmp_path / "freeze_G3.json.openings.jsonl").read_text().splitlines()
    assert len(log) == 2 and json.loads(log[0])["origins"] == [2019, 2020, 2021]
    settings.evaluation.horizon = 3                                 # a different configuration
    with pytest.raises(ProtocolError, match="already opened"):
        evaluate.guard_origins(settings, [2019])


def test_relative_freeze_record_resolves_against_the_project_root(tmp_path):
    import yaml
    cfg = tmp_path / "configs"
    (cfg / "profiles").mkdir(parents=True)
    (cfg / "base.yaml").write_text((CONFIGS / "base.yaml").read_text())
    prof = yaml.safe_load((CONFIGS / "profiles" / "dryrun.yaml").read_text())
    prof["evaluation"]["freeze_record"] = "freeze/G3.json"
    (cfg / "profiles" / "dryrun.yaml").write_text(yaml.safe_dump(prof))
    s = load_settings("dryrun", cfg, data_root=tmp_path / "data")
    assert s.evaluation.freeze_record == (tmp_path / "freeze" / "G3.json").resolve()
