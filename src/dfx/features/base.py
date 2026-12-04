"""Feature-block interface (Part B, section B6). A block declares channel, timing and cost tier."""
from __future__ import annotations

from enum import Enum
from typing import Any

import polars as pl

from dfx.config import ContractCfg
from dfx.errors import DataContractError
from dfx.store import Paths, read_table

KEYS = ["paper_id", "subfield_id", "origin_year"]


class Channel(str, Enum):
    CONTROLS = "controls"
    SOCIAL = "social"
    CITATION = "citation"
    SEMANTIC = "semantic"
    VENUE = "venue"
    DEMAND = "demand"
    GENERALITY = "generality"
    ANALOGUES = "analogues"


class Timing(str, Enum):
    EX_ANTE = "ex_ante"
    ACCUMULATED = "accumulated"


class Tier(int, Enum):
    T0 = 0  # text only
    T1 = 1  # paper record
    T2 = 2  # diffusion state
    T3 = 3  # privileged, offline only


class Ctx:
    """Read access to stored tables for bulk feature computation. `overrides` lets tests swap a table."""

    def __init__(self, paths: Paths, contract: ContractCfg, overrides: dict[str, pl.DataFrame] | None = None) -> None:
        self.paths, self.contract = paths, contract
        self._cache: dict[str, pl.DataFrame] = dict(overrides or {})

    def t(self, name: str) -> pl.DataFrame:
        if name not in self._cache:
            group = "panel" if name in ("citations", "events", "pairs") else "normalized"
            self._cache[name] = read_table(self.paths.table(group, name))
        return self._cache[name]


class FeatureBlock:
    name: str = ""
    version: str = "1"
    prefix: str = ""
    channel: Channel
    timing: Timing
    tier: Tier
    categorical: tuple[str, ...] = ()   # identifier columns that models must treat as categories, not numbers

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        """Bulk: exactly one row per key in `pairs`, using only records dated up to each row's origin year."""
        raise NotImplementedError

    def compute_online(self, paper: Any, ctx: Any) -> pl.DataFrame:
        """One paper against all subfields. Arrives with the bundle and predictor (increment 9)."""
        raise NotImplementedError(f"online path for block '{self.name}' is part of increment 9")


REGISTRY: dict[str, FeatureBlock] = {}


def register(cls: type[FeatureBlock]) -> type[FeatureBlock]:
    REGISTRY[cls.name] = cls()
    return cls


def build_features(pairs: pl.DataFrame, ctx: Ctx, blocks: list[str] | None = None) -> pl.DataFrame:
    out = pairs
    for name in blocks or list(REGISTRY):
        block = REGISTRY[name]
        f = block.compute(pairs, ctx)
        if f.select(KEYS).is_duplicated().any():
            raise DataContractError(f"feature block '{name}' returned duplicate keys")
        bad = [c for c in f.columns if c not in KEYS and not c.startswith(block.prefix)]
        if bad:
            raise DataContractError(f"feature block '{name}' returned columns without its prefix: {bad}")
        out = out.join(f, on=KEYS, how="left")
    return out


def feature_columns(df: pl.DataFrame) -> list[str]:
    prefixes = tuple(b.prefix for b in REGISTRY.values())
    return [c for c in df.columns if c.startswith(prefixes)]


def feature_set_id() -> str:
    """Short hash of the registered blocks and their versions: names the stored feature table."""
    import hashlib
    sig = "|".join(f"{n}:{b.version}" for n, b in sorted(REGISTRY.items()))
    return hashlib.sha256(sig.encode()).hexdigest()[:8]


def categorical_columns(df: pl.DataFrame) -> list[str]:
    cats = {c for b in REGISTRY.values() for c in b.categorical}
    return [c for c in feature_columns(df) if c in cats]


def timings_of(columns: list[str]) -> dict[str, str]:
    """Column -> 'ex_ante' (known at publication) or 'accumulated' (describes diffusion under way at the cut-off)."""
    by_prefix = {b.prefix: b.timing.value for b in REGISTRY.values()}
    return {c: next(t for p, t in by_prefix.items() if c.startswith(p)) for c in columns}


def channels_of(columns: list[str]) -> dict[str, str]:
    by_prefix = {b.prefix: b.channel.value for b in REGISTRY.values()}
    return {c: next(ch for p, ch in by_prefix.items() if c.startswith(p)) for c in columns}
