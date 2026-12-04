from pathlib import Path

import pytest

from dfx.config import load_settings

CONFIGS = Path(__file__).resolve().parents[1] / "configs"


@pytest.fixture
def settings(tmp_path):
    return load_settings("dryrun", CONFIGS, data_root=tmp_path)
