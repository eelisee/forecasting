"""Typed configuration: base.yaml merged with one profile. No scientific parameter lives in code."""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path
from typing import Any

import yaml
from pydantic import BaseModel

from dfx.errors import ConfigError


class SourceCfg(BaseModel):
    base_url: str = "https://api.openalex.org"
    backend: str = "api"
    per_page: int = 100
    or_batch: int = 100
    author_batch: int = 25
    max_requests_per_second: float = 5.0
    timeout_s: float = 60.0
    max_retries: int = 6
    max_backoff_s: float = 60.0           # longest wait between two attempts (plus up to 50% random jitter)
    spend_limit_usd: float = 0.50
    daily_limit_usd: float = 1.00
    price_list_usd: float = 0.0001
    price_search_usd: float = 0.001
    require_reported_cost: bool = False   # stop if a paid response does not report its cost


class ContractCfg(BaseModel):
    confidence_threshold: float = 0.9
    age_cap_months: int = 96
    horizons_years: list[int] = [1, 3, 5]
    citing_types: list[str] = ["article", "review", "preprint"]
    confirm_citers: int = 2
    max_team_authors: int = 6
    first_origin_year: int = 2012
    last_outcome_year: int = 2025
    sealed_from_year: int = 2023
    unsealed: bool = False


class OriginField(BaseModel):
    id: int
    name: str


class SampleCfg(BaseModel):
    origin_fields: list[OriginField]
    publication_years: tuple[int, int]
    papers_per_field_year: int
    citation_strata: list[int] = [0, 1, 5, 20]
    stratum_shares: list[float] = [0.10, 0.20, 0.30, 0.40]
    atlas_text_per_subfield: int = 20
    atlas_text_years: tuple[int, int] = (2008, 2019)
    size_years: tuple[int, int] = (2011, 2021)
    exclude_targets_of: list[str] = []   # profiles whose target papers may never enter this sample
    # Live pipeline tests only: harvest exactly these OpenAlex work ids instead of drawing a sample. Each must be
    # an article in an origin field and the publication-year range; anything else stops the harvest.
    target_ids: list[int] = []
    # field-years excluded after the coverage audit (decision D1: abstract coverage clearly below 50%)
    exclude_field_years: list[tuple[int, int]] = []
    # Version-controlled lists of those papers, <profile>_targets.csv; used first, so the exclusion does not
    # depend on the other profile's data directory surviving.
    exclusion_dir: Path = Path("configs/exclusions")


class HarvestCfg(BaseModel):
    stages: list[str] = ["subfields", "targets", "citers", "refs", "author_histories", "sizes", "atlas_text"]
    validate_cites_n: int = 5
    require_audit: bool = True           # `dfx harvest` refuses without a completed coverage audit


class EvalCfg(BaseModel):
    horizon: int = 1
    test_origins: list[int] = [2016, 2017, 2018]   # development origins; profiles set their own
    # Confirmation origins (Part A, A4 and A7) are scored only after the model set is frozen at gate G3.
    # They were inspected once in the dry-run pilot of 17 Nov 2026 (decisions log, PD-1); they are not untouched.
    confirmation_origins: list[int] = [2019, 2020, 2021]
    # Path to the G3 freeze record (JSON). Without it no confirmation origin can be scored.
    freeze_record: Path | None = None


class Criterion(BaseModel):
    """One audit criterion. `status` says where it comes from: 'specification', 'proposal' (awaiting approval) or
    'sensitivity' (an unapproved alternative that is reported but never decides eligibility)."""
    status: str
    hard: bool = True
    min_share: float | None = None        # pass if the share is at least this
    exclude_below: float | None = None    # sensitivity rule: excluded only below this
    max_range: float | None = None        # largest allowed max - min across the years of the window
    lower_bound_min: float | None = None  # lower 95% bound must be at least this
    min_achievable: int | None = None     # P3: achievable stratified draw per field-year


class AuditCfg(BaseModel):
    """Coverage audit (Part A, A4): candidate fields, years, request design and criteria. Nothing here is a decision;
    it only describes what the audit measures and how. Thresholds marked 'proposal' need the owner's approval."""
    fields: list[OriginField]
    years: tuple[int, int] = (2004, 2024)
    citing_years: tuple[int, int] = (2004, 2025)
    samples_per_field_year: int = 2           # seeded samples of 100 articles each
    cost_projection_years: list[int] = [2006, 2010, 2014, 2018, 2022]
    team_authors_max: int = 6
    periods: list[tuple[int, int]] = [(2004, 2008), (2009, 2013), (2014, 2018), (2019, 2024)]
    resolvability_subsample: bool = True      # optional group C2
    resolvability_refs_per_period: int = 400
    flow_probe_subfield: int = 2604
    flow_years: tuple[int, int] = (2008, 2011)
    demo_dois: list[str] = []
    proposed_cap_usd: float = 0.15            # shown in the plan as a proposal; NOT the configured cap
    criteria: dict[str, Criterion] = {}


class Settings(BaseModel):
    profile: str
    seed: int = 20261116
    data_root: Path = Path("data")
    source: SourceCfg = SourceCfg()
    contract: ContractCfg = ContractCfg()
    sample: SampleCfg
    harvest: HarvestCfg = HarvestCfg()
    evaluation: EvalCfg = EvalCfg()
    planned_targets: list[int] = [42000, 84000]
    audit: AuditCfg | None = None

    def config_hash(self) -> str:
        payload = json.dumps(self.model_dump(mode="json"), sort_keys=True)
        return hashlib.sha256(payload.encode()).hexdigest()[:12]


def _merge(base: dict[str, Any], over: dict[str, Any]) -> dict[str, Any]:
    out = dict(base)
    for key, value in over.items():
        if isinstance(value, dict) and isinstance(out.get(key), dict):
            out[key] = _merge(out[key], value)
        else:
            out[key] = value
    return out


def load_settings(profile: str, config_dir: Path = Path("configs"), data_root: Path | None = None) -> Settings:
    """Load configs/base.yaml, overlay configs/profiles/<profile>.yaml, apply DFX_DATA_ROOT."""
    base_file = config_dir / "base.yaml"
    prof_file = config_dir / "profiles" / f"{profile}.yaml"
    for f in (base_file, prof_file):
        if not f.exists():
            raise ConfigError(f"Missing configuration file: {f}. Run the command from the project root.")
    merged = _merge(yaml.safe_load(base_file.read_text()) or {}, yaml.safe_load(prof_file.read_text()) or {})
    try:
        settings = Settings(**merged)
    except Exception as exc:  # pydantic gives a readable message
        raise ConfigError(f"Invalid configuration: {exc}") from exc
    root = data_root or (Path(os.environ["DFX_DATA_ROOT"]) if os.environ.get("DFX_DATA_ROOT") else settings.data_root)
    if not root.is_absolute():
        root = (config_dir.resolve().parent / root).resolve()
    settings.data_root = root / settings.profile
    if not settings.sample.exclusion_dir.is_absolute():
        settings.sample.exclusion_dir = (config_dir.resolve().parent / settings.sample.exclusion_dir).resolve()
    fr = settings.evaluation.freeze_record
    if fr is not None and not fr.is_absolute():
        settings.evaluation.freeze_record = (config_dir.resolve().parent / fr).resolve()
    return settings
