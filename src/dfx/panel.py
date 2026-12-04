"""Eligibility, events, risk sets and labels (Part A, section A3 of the specification)."""
from __future__ import annotations

from collections import defaultdict

import polars as pl

from dfx.config import ContractCfg
from dfx.store import Paths, group_fingerprint, read_table, write_parts, write_table


def build_events(paths: Paths, contract: ContractCfg) -> tuple[pl.DataFrame, pl.DataFrame]:
    """Return (citations, events).

    citations: one row per (paper, citing work) with eligibility and self-citation flags.
    events:    one row per (paper, subfield) with the contact and confirmed-arrival dates, if any.
    """
    n = lambda name: read_table(paths.table("normalized", name))  # noqa: E731
    pub = dict(n("targets").select("paper_id", "pub_date").iter_rows())
    p_auth: dict[int, set[int]] = defaultdict(set)
    for pid, aid in n("target_authors").select("paper_id", "author_id").iter_rows():
        p_auth[pid].add(aid)
    c_auth: dict[int, set[int]] = defaultdict(set)
    for cid, aid in n("citer_authors").iter_rows():
        c_auth[cid].add(aid)
    conf: dict[int, list[tuple[int, float]]] = defaultdict(list)
    for cid, sid, v in n("citer_topics").iter_rows():
        conf[cid].append((sid, v))
    info = {r[0]: r[1:] for r in n("citers").select("citing_id", "pub_date", "pub_year", "type", "subfield_id",
                                                     "field_id").iter_rows()}
    types, tau = set(contract.citing_types), contract.confidence_threshold - 1e-9
    cit_rows, ev_rows = [], []
    by_paper: dict[int, list[int]] = defaultdict(list)
    for cid, pid in n("cites").iter_rows():
        by_paper[pid].append(cid)
    for pid, cids in by_paper.items():
        contact: dict[int, tuple[str, int]] = {}
        primary: dict[int, list[tuple[str, int]]] = defaultdict(list)
        for cid in cids:
            date, year, typ, sub, field = info[cid]
            self_cite = bool(p_auth[pid] & c_auth[cid])
            eligible = typ in types and date is not None and date >= pub[pid] and not self_cite
            cit_rows.append((pid, cid, date, year, sub, field, eligible, self_cite))
            if not eligible:
                continue
            for sid, v in conf[cid]:
                if v >= tau and (sid not in contact or (date, cid) < contact[sid]):
                    contact[sid] = (date, cid)
            if sub is not None:
                primary[sub].append((date, cid))
        confirmed: dict[int, tuple[str, int]] = {}
        for sid, lst in primary.items():
            lst.sort()
            if contract.confirm_citers == 2:      # exact: earliest date at which two author-disjoint citers exist
                for j, (date, cid) in enumerate(lst):
                    if any(not (c_auth[cid] & c_auth[prev]) for _, prev in lst[:j]):
                        confirmed[sid] = (date, cid)
                        break
            else:                                  # greedy for three or more mutually disjoint citers
                chosen: list[int] = []
                for date, cid in lst:
                    if all(not (c_auth[cid] & c_auth[o]) for o in chosen):
                        chosen.append(cid)
                        if len(chosen) == contract.confirm_citers:
                            confirmed[sid] = (date, cid)
                            break
        for sid in set(contact) | set(confirmed):
            cd, cc = contact.get(sid, (None, None))
            ad, ac = confirmed.get(sid, (None, None))
            ev_rows.append((pid, sid, cd, int(cd[:4]) if cd else None, cc, ad, int(ad[:4]) if ad else None, ac))
    citations = pl.DataFrame(cit_rows, orient="row", schema={
        "paper_id": pl.Int64, "citing_id": pl.Int64, "cite_date": pl.String, "cite_year": pl.Int64,
        "subfield_id": pl.Int64, "field_id": pl.Int64, "eligible": pl.Boolean, "self_cite": pl.Boolean})
    events = pl.DataFrame(ev_rows, orient="row", schema={
        "paper_id": pl.Int64, "subfield_id": pl.Int64, "contact_date": pl.String, "contact_year": pl.Int64,
        "first_citer_id": pl.Int64, "confirmed_date": pl.String, "confirmed_year": pl.Int64,
        "confirming_citer_id": pl.Int64})
    return citations, events


def build_pairs(targets: pl.DataFrame, subfields: pl.DataFrame, events: pl.DataFrame, contract: ContractCfg,
                origin_years: list[int] | None = None) -> pl.DataFrame:
    """One row per (paper, target subfield, origin year) at risk for at least one outcome, with labels.

    A label is null when the pair is not at risk for that outcome, when the outcome window is not yet complete,
    or when the window needs citations from the sealed period and the contract is not unsealed.
    """
    t = (targets.filter(pl.col("subfield_id").is_not_null() & pl.col("pub_date").is_not_null())
         .select("paper_id", "pub_year", pl.col("pub_date").str.slice(5, 2).cast(pl.Int64).alias("pub_month"),
                 pl.col("subfield_id").alias("origin_subfield"), pl.col("field_id").alias("origin_field"),
                 pl.col("domain_id").alias("origin_domain"), "weight"))
    years = origin_years if origin_years is not None else list(range(contract.first_origin_year, contract.last_outcome_year))
    origins = pl.DataFrame({"origin_year": years}, schema={"origin_year": pl.Int64})
    po = (t.join(origins, how="cross")
          .with_columns(((pl.col("origin_year") - pl.col("pub_year")) * 12 + 12 - pl.col("pub_month")).alias("age_months"))
          .filter((pl.col("origin_year") >= pl.col("pub_year")) & (pl.col("age_months") <= contract.age_cap_months)))
    subs = subfields.select("subfield_id", pl.col("field_id").alias("t_field"), pl.col("domain_id").alias("t_domain"))
    pairs = (po.join(subs, how="cross").filter(pl.col("subfield_id") != pl.col("origin_subfield"))
             .join(events.select("paper_id", "subfield_id", "contact_year", "confirmed_year"),
                   on=["paper_id", "subfield_id"], how="left"))
    cols = []
    for k, col in (("C", "contact_year"), ("A", "confirmed_year")):
        risk = pl.col(col).is_null() | (pl.col(col) > pl.col("origin_year"))
        cols.append(risk.alias(f"at_risk_{k}"))
        for h in contract.horizons_years:
            end = pl.col("origin_year") + h
            observable = end <= contract.last_outcome_year
            if not contract.unsealed:
                observable = observable & (end < contract.sealed_from_year)
            hit = (pl.col(col).is_not_null() & (pl.col(col) <= end)).cast(pl.Int8)
            cols.append(pl.when(risk & observable).then(hit).otherwise(None).alias(f"y_{k}_h{h}"))
    dist = (pl.when(pl.col("t_field") == pl.col("origin_field")).then(0)
            .when(pl.col("t_domain") == pl.col("origin_domain")).then(1).otherwise(2).alias("distance_class"))
    return (pairs.with_columns(*cols, dist).filter(pl.col("at_risk_C") | pl.col("at_risk_A"))
            .drop("contact_year", "confirmed_year", "pub_month"))


def run(paths: Paths, contract: ContractCfg) -> dict[str, int]:
    inputs = group_fingerprint(paths, "normalized")
    citations, events = build_events(paths, contract)
    write_table(citations, paths.table("panel", "citations"))
    write_table(events, paths.table("panel", "events"))
    # one origin year at a time (memory); the rows are the same as in one pass, grouped by origin year
    targets, subs = read_table(paths.table("normalized", "targets")), read_table(paths.table("normalized", "subfields"))
    parts, n_pairs = [], 0
    for y in range(contract.first_origin_year, contract.last_outcome_year):
        chunk = build_pairs(targets, subs, events, contract, origin_years=[y])
        if chunk.height:
            parts.append(paths.root / "panel" / f"pairs.part_{y}.parquet")
            chunk.write_parquet(parts[-1], compression="zstd")
            n_pairs += chunk.height
    write_parts(parts, paths.table("panel", "pairs"), {"contract": contract.model_dump(), "inputs": inputs}, n_pairs)
    return {"citations": citations.height, "eligible_citations": int(citations["eligible"].sum()),
            "self_citations": int(citations["self_cite"].sum()),
            "contact_events": int(events["contact_year"].is_not_null().sum()),
            "confirmed_events": int(events["confirmed_year"].is_not_null().sum()), "pairs": n_pairs}
