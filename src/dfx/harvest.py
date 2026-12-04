"""Capability probe and harvest stages.

Resumability: every HTTP response is cached by the client before it is used. A stage that is interrupted can be
run again; cached pages are replayed for free and the stage continues with the first page it has not seen.
A stage whose output tables exist is skipped unless `force` is set.
"""
from __future__ import annotations

import json
import math
from collections import Counter, defaultdict
from typing import Any, Callable, Iterable

import polars as pl

from dfx.config import Settings
from dfx.errors import DataContractError, DfxError, SourceError
from dfx.sources.openalex import OpenAlexClient, to_int_id
from dfx.store import Paths, read_table, write_table

SEL_TARGET = ("id,doi,display_name,publication_year,publication_date,type,language,cited_by_count,primary_location,"
              "authorships,primary_topic,topics,referenced_works,abstract_inverted_index")
SEL_CITER = "id,publication_year,publication_date,type,primary_location,authorships,primary_topic,topics,referenced_works"
SEL_REF = "id,publication_year,type,primary_topic"
SEL_AUTHW = "id,publication_year,type,primary_topic,authorships"
SEL_TEXT = "id,publication_year,display_name,primary_topic,abstract_inverted_index"
FIELD_FORMATS = ("fields/{id}", "{id}", "https://openalex.org/fields/{id}")


def abstract_text(inv: dict[str, list[int]] | None) -> str | None:
    if not inv:
        return None
    pos = sorted((p, w) for w, ps in inv.items() for p in ps)
    return " ".join(w for _, w in pos)


def parse_work(w: dict[str, Any]) -> dict[str, Any]:
    pt = w.get("primary_topic") or {}
    conf: dict[int, float] = defaultdict(float)
    for t in w.get("topics") or []:
        sid = to_int_id((t.get("subfield") or {}).get("id"))
        if sid is not None:
            conf[sid] += float(t.get("score") or 0.0)
    authors = [to_int_id((a.get("author") or {}).get("id")) for a in w.get("authorships") or []]
    src = ((w.get("primary_location") or {}).get("source") or {}).get("id")
    return {
        "work_id": to_int_id(w.get("id")), "doi": w.get("doi"), "title": w.get("display_name") or w.get("title"),
        "pub_date": w.get("publication_date"), "pub_year": w.get("publication_year"), "type": w.get("type"),
        "language": w.get("language"), "source_id": to_int_id(src), "cited_by_count": w.get("cited_by_count"),
        "subfield_id": to_int_id((pt.get("subfield") or {}).get("id")),
        "field_id": to_int_id((pt.get("field") or {}).get("id")),
        "domain_id": to_int_id((pt.get("domain") or {}).get("id")),
        "primary_score": float(pt["score"]) if pt.get("score") is not None else None,
        "conf": dict(conf), "authors": [a for a in authors if a is not None],
        "refs": [r for r in (to_int_id(x) for x in w.get("referenced_works") or []) if r is not None],
        "abstract": abstract_text(w.get("abstract_inverted_index")),
    }


def _chunks(items: list[int], size: int) -> Iterable[list[int]]:
    for i in range(0, len(items), size):
        yield items[i:i + size]


class Harvester:
    def __init__(self, settings: Settings, client: OpenAlexClient, paths: Paths,
                 echo: Callable[[str], None] = print) -> None:
        self.s, self.c, self.p, self.echo = settings, client, paths, echo
        self.caps: dict[str, Any] = {"field_fmt": "fields/{id}", "ids_key": "openalex", "cites_or": True,
                                     "range": "ineq", "author_key": "author.id"}
        report = self.p.root / "raw" / "probe_report.json"
        if report.exists():
            self.caps.update(json.loads(report.read_text()).get("caps", {}))
        self.type_flt = "type:" + "|".join(self.s.contract.citing_types)
        self.skipped_excluded = 0

    # ------------------------------------------------------------------ small helpers
    def _field(self, fid: int) -> str:
        return self.caps["field_fmt"].format(id=fid)

    def _subfield(self, sid: int) -> str:
        return self.caps["field_fmt"].replace("fields", "subfields").format(id=sid)

    def _range(self, attr: str, lo: int, hi: int | None) -> str:
        """Inclusive range filter in the form the probe found to work."""
        if hi is not None and hi == lo:
            return f"{attr}:{lo}"
        if hi is None:
            return f"{attr}:>{lo - 1}"
        if self.caps["range"] == "dash":
            return f"{attr}:{lo}-{hi}"
        return f"{attr}:>{lo - 1},{attr}:<{hi + 1}"

    def _progress(self, label: str, i: int, n: int) -> None:
        if i == n or i % max(1, n // 10) == 0:
            self.echo(f"  {label}: {i}/{n} batches | live requests {self.c.live}, cached {self.c.hits}, "
                      f"spent ${self.c.spent:.4f} of ${self.s.source.spend_limit_usd:.2f}")

    def _sample(self, flt: str, want: int, select: str, seed: int, exclude: frozenset[int] = frozenset(),
                n_excluded: int = 0) -> dict[int, dict[str, Any]]:
        """Seeded random sample of `want` works; ids in `exclude` (n_excluded of them in this filter) are skipped."""
        got: dict[int, dict[str, Any]] = {}
        for attempt in range(math.ceil(want / 100) + 3):
            if len(got) >= want:
                break
            page = self.c.get("/works", {"filter": flt, "sample": min(100, want + n_excluded),
                                         "seed": seed + 7919 * attempt, "per_page": 100, "select": select})
            for w in page.get("results") or []:
                r = parse_work(w)
                if r["work_id"] in exclude:
                    self.skipped_excluded += 1
                elif r["work_id"] is not None and len(got) < want:
                    got.setdefault(r["work_id"], r)
        return got

    def _fixed_targets(self, skip: frozenset[int]) -> dict[int, dict[str, Any]]:
        """The papers listed in sample.target_ids, fetched in one request and checked against the population
        definition (article, origin field, publication years, not an excluded paper). Weight 1 each."""
        s = self.s.sample
        ids = sorted(set(s.target_ids))
        if len(ids) > 100:
            raise DataContractError("sample.target_ids is for small live tests (at most 100 papers)")
        page = self.c.get("/works", {"filter": "ids.openalex:" + "|".join(f"W{i}" for i in ids),
                                     "per_page": 100, "select": SEL_TARGET})
        got: dict[int, dict[str, Any]] = {}
        fields = {f.id for f in s.origin_fields}
        for w in page.get("results") or []:
            r = parse_work(w)
            problems = [m for ok, m in ((r["work_id"] not in skip, "is an excluded (dry-run) paper"),
                                        (r["type"] == "article", f"has type {r['type']}"),
                                        (r["field_id"] in fields, f"has primary field {r['field_id']}"),
                                        (s.publication_years[0] <= (r["pub_year"] or 0) <= s.publication_years[1],
                                         f"was published in {r['pub_year']}")) if not ok]
            if problems:
                raise DataContractError(f"W{r['work_id']} is outside the study population: {'; '.join(problems)}. "
                                        "The scope is not changed for a test paper.")
            k = sum((r["cited_by_count"] or 0) >= lo for lo in s.citation_strata) - 1
            r.update(stratum=k, pop_count=None, incl_prob=1.0)
            got[r["work_id"]] = r
        missing = set(ids) - set(got)
        if missing:
            raise DataContractError(f"OpenAlex returned no record for {sorted(missing)}")
        return got

    def _excluded_targets(self) -> pl.DataFrame:
        """Target papers of earlier runs that must stay out of this sample (sample.exclude_targets_of).

        Source per profile: the version-controlled list `<exclusion_dir>/<profile>_targets.csv` if it exists,
        otherwise that profile's targets table in the data root. When both exist they must hold the same papers.
        """
        frames = []
        self.exclusion_sources: dict[str, str] = {}
        cols = ["paper_id", "field_id", "pub_year", "stratum"]
        for name in self.s.sample.exclude_targets_of:
            if self.p.root.name.endswith("_fixture"):
                name += "_fixture"
            listed = self.s.sample.exclusion_dir / f"{name}_targets.csv"
            table = Paths(self.p.root.parent / name).table("normalized", "targets")
            if listed.exists():
                df = pl.read_csv(listed, schema_overrides={c: pl.Int64 for c in cols}).select(cols)
                if df["paper_id"].is_duplicated().any() or df.select(pl.all().is_null().any()).row(0) != (False,) * 4:
                    raise DataContractError(f"{listed} has duplicate or empty entries; restore it from version control.")
                if table.exists():
                    in_table = set(read_table(table)["paper_id"].to_list())
                    if in_table != set(df["paper_id"].to_list()):
                        raise DataContractError(
                            f"{listed} and {table} disagree ({len(in_table ^ set(df['paper_id'].to_list()))} papers "
                            "differ). The exclusion list must match the profile's sample exactly; resolve this first.")
                self.exclusion_sources[name] = f"list {listed.name} ({df.height} papers"
                self.exclusion_sources[name] += ", matches the data table)" if table.exists() else ")"
            elif table.exists():
                df = read_table(table).select(cols)
                self.exclusion_sources[name] = f"data table {table} ({df.height} papers)"
            else:
                raise DataContractError(
                    f"Neither {listed} nor {table} exists. The papers of profile '{name}' must be excluded from this "
                    "sample (sample.exclude_targets_of); restore the list from version control first.")
            frames.append(df)
        if not frames:
            return pl.DataFrame(schema={"paper_id": pl.Int64, "field_id": pl.Int64, "pub_year": pl.Int64,
                                        "stratum": pl.Int64})
        return pl.concat(frames).unique("paper_id")

    # ------------------------------------------------------------------ probe
    def probe(self) -> dict[str, Any]:
        """Ask the API a few cheap questions so the harvest uses query forms that are known to work."""
        self.c.stage = "probe"
        rep: dict[str, Any] = {"checks": {}, "caps": dict(self.caps)}
        f0 = self.s.sample.origin_fields[0].id
        year = self.s.sample.publication_years[0]

        def check(name: str, fn: Callable[[], dict[str, Any]]) -> None:
            try:
                rep["checks"][name] = {"ok": True, **fn()}
            except DfxError as exc:
                rep["checks"][name] = {"ok": False, "error": str(exc)[:300]}
                if not isinstance(exc, SourceError):
                    raise

        def basic() -> dict[str, Any]:
            page = self.c.get("/works", {"filter": f"publication_year:{year}", "per_page": 1, "select": "id"})
            meta = page.get("meta") or {}
            return {"count": meta.get("count"), "cost_reported_by_api": "cost_usd" in meta}

        def field_format() -> dict[str, Any]:
            for fmt in FIELD_FORMATS:
                try:
                    n = self.c.count("/works", {"filter": f"primary_topic.field.id:{fmt.format(id=f0)},publication_year:{year}"})
                except SourceError:
                    continue
                if n > 0:
                    rep["caps"]["field_fmt"] = self.caps["field_fmt"] = fmt
                    return {"format": fmt, "works": n}
            raise SourceError("no field filter format returned results")

        targets: dict[int, dict[str, Any]] = {}

        def sampling() -> dict[str, Any]:
            sel = "id,cited_by_count,referenced_works,authorships"
            for form in ("ineq", "dash"):
                self.caps["range"] = form
                flt = (f"primary_topic.field.id:{self._field(f0)},publication_year:{year},type:article,"
                       + self._range("cited_by_count", 10, 39))
                try:
                    a = self._sample(flt, self.s.harvest.validate_cites_n, sel, 1)
                    b = self._sample(flt, self.s.harvest.validate_cites_n, sel, 2)
                except SourceError:
                    continue
                if a:
                    rep["caps"]["range"] = form
                    targets.update(a)
                    return {"sampled": len(a), "seeds_differ": set(a) != set(b), "range_form": form}
            raise SourceError("seeded sampling with a citation-count range returned nothing in either filter form")

        def author_filter() -> dict[str, Any]:
            author = next(a for r in targets.values() for a in r["authors"])
            for key in ("author.id", "authorships.author.id"):
                try:
                    n = self.c.count("/works", {"filter": f"{key}:A{author}"})
                except SourceError:
                    continue
                if n > 0:
                    rep["caps"]["author_key"] = self.caps["author_key"] = key
                    return {"filter_key": key, "works": n}
            raise SourceError("no author filter returned works")

        def ids_filter() -> dict[str, Any]:
            ids = list(targets)[:3]
            for key in ("openalex", "ids.openalex", "openalex_id"):
                try:
                    page = self.c.get("/works", {"filter": f"{key}:" + "|".join(f"W{i}" for i in ids),
                                                 "per_page": 100, "select": "id"})
                except SourceError:
                    continue
                if len(page.get("results") or []) == len(ids):
                    rep["caps"]["ids_key"] = self.caps["ids_key"] = key
                    return {"filter_key": key}
            raise SourceError("no identifier filter returned the requested works")

        def cites_or() -> dict[str, Any]:
            ids = list(targets)
            batch = set(ids)
            mapped: dict[int, int] = defaultdict(int)
            unmapped = 0
            flt = "cites:" + "|".join(f"W{i}" for i in ids) + "," + self.type_flt
            for w in self.c.results("/works", {"filter": flt, "select": "id,referenced_works"}):
                hit = batch & {to_int_id(r) for r in w.get("referenced_works") or []}
                unmapped += not hit
                for t in hit:
                    mapped[t] += 1
            single = {i: self.c.count("/works", {"filter": f"cites:W{i},{self.type_flt}"}) for i in ids}
            ok = unmapped == 0 and all(mapped[i] == single[i] for i in ids)
            rep["caps"]["cites_or"] = self.caps["cites_or"] = ok
            return {"batched_equals_single": ok, "unmapped_citers": unmapped,
                    "per_target": {str(i): [mapped[i], single[i]] for i in ids}}

        def grouped() -> dict[str, Any]:
            g = self.c.group_by("/works", {"filter": f"publication_year:{year},{self.type_flt}"},
                                "primary_topic.subfield.id")
            return {"groups": len(g), "mode": self.c.group_mode}

        def subfields() -> dict[str, Any]:
            return {"subfields": sum(1 for _ in self.c.results("/subfields", {}))}

        def singleton() -> dict[str, Any]:
            i = next(iter(targets))
            w = self.c.get(f"/works/W{i}", kind="singleton")
            return {"returned_same_id": to_int_id(w.get("id")) == i}

        for name, fn in [("basic_list", basic), ("field_filter", field_format), ("seeded_sample", sampling),
                         ("id_filter", ids_filter), ("author_filter", author_filter),
                         ("batched_cites", cites_or), ("grouped_counts", grouped),
                         ("subfields_endpoint", subfields), ("single_record", singleton)]:
            check(name, fn)
            state = "ok" if rep["checks"][name]["ok"] else "FAILED"
            self.echo(f"  probe {name}: {state} {json.dumps({k: v for k, v in rep['checks'][name].items() if k != 'ok'})[:160]}")
        (self.p.root / "raw" / "probe_report.json").write_text(json.dumps(rep, indent=2))
        return rep

    # ------------------------------------------------------------------ stages
    def subfields(self) -> None:
        rows = [{
            "subfield_id": to_int_id(s.get("id")), "subfield_name": s.get("display_name"),
            "field_id": to_int_id((s.get("field") or {}).get("id")), "field_name": (s.get("field") or {}).get("display_name"),
            "domain_id": to_int_id((s.get("domain") or {}).get("id")), "domain_name": (s.get("domain") or {}).get("display_name"),
        } for s in self.c.results("/subfields", {})]
        write_table(pl.DataFrame(rows).unique("subfield_id").sort("subfield_id"), self.p.table("normalized", "subfields"))

    def targets(self) -> None:
        s = self.s.sample
        got: dict[int, dict[str, Any]] = {}
        requested = 0
        # Papers of earlier runs (the dry run) leave the population: they are never drawn, and each cell's
        # population count is reduced by the excluded papers recorded in that cell, so the weights stay correct.
        excluded = self._excluded_targets()
        skip = frozenset(excluded["paper_id"].to_list())
        in_cell = Counter(zip(excluded["field_id"].to_list(), excluded["pub_year"].to_list(),
                              excluded["stratum"].to_list()))
        self.skipped_excluded = 0
        excl = {(int(f), int(y)) for f, y in s.exclude_field_years}
        cells = [(f, y, k) for f in s.origin_fields for y in range(s.publication_years[0], s.publication_years[1] + 1)
                 for k in range(len(s.citation_strata)) if (f.id, y) not in excl]
        if s.target_ids:                    # live pipeline test: the listed papers, nothing drawn
            got, requested, cells = self._fixed_targets(skip), len(s.target_ids), []
        for n, (f, y, k) in enumerate(cells, 1):
            lo = s.citation_strata[k]
            hi = s.citation_strata[k + 1] - 1 if k + 1 < len(s.citation_strata) else None
            cond = self._range("cited_by_count", lo, hi)
            flt = f"primary_topic.field.id:{self._field(f.id)},publication_year:{y},type:article,{cond}"
            m = in_cell[(f.id, y, k)]
            pop = max(self.c.count("/works", {"filter": flt}) - m, 0)
            want = min(round(s.papers_per_field_year * s.stratum_shares[k]), pop)
            requested += want
            sample = self._sample(flt, want, SEL_TARGET, self.s.seed % 100000 + f.id * 1000 + (y % 100) * 10 + k,
                                  exclude=skip, n_excluded=m)
            for wid, r in sample.items():
                r.update(stratum=k, pop_count=pop, incl_prob=len(sample) / pop if pop else None)
                got.setdefault(wid, r)
            self._progress("targets", n, len(cells))
        rows = list(got.values())
        cap = self.s.contract.max_team_authors
        scalars = ["work_id", "doi", "title", "pub_date", "pub_year", "type", "language", "source_id", "cited_by_count",
                   "subfield_id", "field_id", "domain_id", "primary_score", "stratum", "pop_count", "incl_prob"]
        df = pl.DataFrame([{**{c: r[c] for c in scalars}, "n_refs": len(r["refs"]), "n_authors": len(r["authors"]),
                            "has_abstract": r["abstract"] is not None} for r in rows], infer_schema_length=None)
        df = df.rename({"work_id": "paper_id"}).with_columns((1.0 / pl.col("incl_prob")).alias("weight"))
        write_table(df, self.p.table("normalized", "targets"),
                    {"requested": requested, "excluded_from": list(s.exclude_targets_of),
                     "exclusion_sources": getattr(self, "exclusion_sources", {}),
                     "excluded_papers": len(skip), "excluded_papers_drawn_and_skipped": self.skipped_excluded})
        write_table(pl.DataFrame([{"paper_id": r["work_id"], "ref_id": x} for r in rows for x in r["refs"]],
                                 schema={"paper_id": pl.Int64, "ref_id": pl.Int64}),
                    self.p.table("normalized", "target_refs"))
        # all authors are kept (needed to recognise self-citations); `team` marks the first five and the last
        team = [{"paper_id": r["work_id"], "author_id": a, "position": i,
                 "team": i < cap - 1 or i == len(r["authors"]) - 1}
                for r in rows for i, a in enumerate(r["authors"])]
        write_table(pl.DataFrame(team, schema={"paper_id": pl.Int64, "author_id": pl.Int64, "position": pl.Int64,
                                               "team": pl.Boolean}),
                    self.p.table("normalized", "target_authors"))
        write_table(pl.DataFrame([{"paper_id": r["work_id"], "text": " ".join(x for x in (r["title"], r["abstract"]) if x)}
                                  for r in rows], schema={"paper_id": pl.Int64, "text": pl.String}),
                    self.p.table("normalized", "target_text"))

    def citers(self) -> None:
        ids = pl.read_parquet(self.p.table("normalized", "targets"))["paper_id"].to_list()
        size = self.s.source.or_batch if self.caps.get("cites_or", True) else 1
        citers: dict[int, dict[str, Any]] = {}
        cites: set[tuple[int, int]] = set()
        unmapped = 0
        batches = list(_chunks(ids, size))
        for n, batch in enumerate(batches, 1):
            bset = set(batch)
            flt = "cites:" + "|".join(f"W{i}" for i in batch) + "," + self.type_flt
            for w in self.c.results("/works", {"filter": flt, "select": SEL_CITER}):
                r = parse_work(w)
                hit = bset & set(r["refs"])
                if not hit or r["work_id"] is None:
                    unmapped += 1
                    continue
                citers.setdefault(r["work_id"], r)
                cites.update((r["work_id"], t) for t in hit)
            self._progress("citers", n, len(batches))
        rows = list(citers.values())
        write_table(pl.DataFrame([{"citing_id": r["work_id"], "pub_date": r["pub_date"], "pub_year": r["pub_year"],
                                   "type": r["type"], "source_id": r["source_id"], "subfield_id": r["subfield_id"],
                                   "field_id": r["field_id"], "primary_score": r["primary_score"],
                                   "n_authors": len(r["authors"])} for r in rows],
                                 schema={"citing_id": pl.Int64, "pub_date": pl.String, "pub_year": pl.Int64,
                                         "type": pl.String, "source_id": pl.Int64, "subfield_id": pl.Int64,
                                         "field_id": pl.Int64, "primary_score": pl.Float64, "n_authors": pl.Int64}),
                    self.p.table("normalized", "citers"), {"unmapped_citers": unmapped, "batch_size": size})
        write_table(pl.DataFrame([{"citing_id": r["work_id"], "subfield_id": s, "conf": c} for r in rows
                                  for s, c in r["conf"].items()],
                                 schema={"citing_id": pl.Int64, "subfield_id": pl.Int64, "conf": pl.Float64}),
                    self.p.table("normalized", "citer_topics"))
        write_table(pl.DataFrame([{"citing_id": r["work_id"], "author_id": a} for r in rows for a in r["authors"]],
                                 schema={"citing_id": pl.Int64, "author_id": pl.Int64}),
                    self.p.table("normalized", "citer_authors"))
        write_table(pl.DataFrame(sorted(cites), schema={"citing_id": pl.Int64, "paper_id": pl.Int64}, orient="row"),
                    self.p.table("normalized", "cites"))

    def refs(self) -> None:
        ids = pl.read_parquet(self.p.table("normalized", "target_refs"))["ref_id"].unique().sort().to_list()
        rows = []
        batches = list(_chunks(ids, self.s.source.or_batch))
        for n, batch in enumerate(batches, 1):
            flt = f"{self.caps['ids_key']}:" + "|".join(f"W{i}" for i in batch)
            for w in self.c.results("/works", {"filter": flt, "select": SEL_REF}):
                r = parse_work(w)
                rows.append({"ref_id": r["work_id"], "pub_year": r["pub_year"], "subfield_id": r["subfield_id"],
                             "field_id": r["field_id"]})
            self._progress("refs", n, len(batches))
        write_table(pl.DataFrame(rows, schema={"ref_id": pl.Int64, "pub_year": pl.Int64, "subfield_id": pl.Int64,
                                               "field_id": pl.Int64}).unique("ref_id"),
                    self.p.table("normalized", "ref_meta"), {"requested": len(ids)})

    def author_histories(self) -> None:
        ids = (pl.read_parquet(self.p.table("normalized", "target_authors")).filter(pl.col("team"))["author_id"]
               .unique().sort().to_list())
        rows: set[tuple[int, int, int | None, int | None, int | None]] = set()
        batches = list(_chunks(ids, self.s.source.author_batch))
        for n, batch in enumerate(batches, 1):
            bset = set(batch)
            flt = (f"{self.caps['author_key']}:" + "|".join(f"A{i}" for i in batch)
                   + f",publication_year:<{self.s.contract.last_outcome_year + 1}")
            for w in self.c.results("/works", {"filter": flt, "select": SEL_AUTHW}):
                r = parse_work(w)
                for a in bset & set(r["authors"]):
                    rows.add((a, r["work_id"], r["pub_year"], r["subfield_id"], r["field_id"]))
            self._progress("author histories", n, len(batches))
        write_table(pl.DataFrame(sorted(rows, key=lambda x: (x[0], x[1] or 0)), orient="row",
                                 schema={"author_id": pl.Int64, "work_id": pl.Int64, "pub_year": pl.Int64,
                                         "subfield_id": pl.Int64, "field_id": pl.Int64}),
                    self.p.table("normalized", "author_works"), {"authors": len(ids)})

    def sizes(self) -> None:
        rows = []
        y0, y1 = self.s.sample.size_years
        for n, y in enumerate(range(y0, y1 + 1), 1):
            g = self.c.group_by("/works", {"filter": f"publication_year:{y},{self.type_flt}"}, "primary_topic.subfield.id")
            rows += [{"subfield_id": to_int_id(k), "year": y, "n_works": v} for k, v in g.items() if to_int_id(k) is not None]
            self._progress("subfield sizes", n, y1 - y0 + 1)
        write_table(pl.DataFrame(rows, schema={"subfield_id": pl.Int64, "year": pl.Int64, "n_works": pl.Int64}),
                    self.p.table("normalized", "subfield_year"))

    def atlas_text(self) -> None:
        subs = pl.read_parquet(self.p.table("normalized", "subfields"))["subfield_id"].to_list()
        a, b = self.s.sample.atlas_text_years
        rows = []
        for n, sid in enumerate(subs, 1):
            flt = (f"primary_topic.subfield.id:{self._subfield(sid)},{self._range('publication_year', a, b)},"
                   "type:article,has_abstract:true")
            for wid, r in self._sample(flt, self.s.sample.atlas_text_per_subfield, SEL_TEXT, self.s.seed % 100000 + sid).items():
                rows.append({"work_id": wid, "pub_year": r["pub_year"], "subfield_id": sid,
                             "text": " ".join(x for x in (r["title"], r["abstract"]) if x)})
            self._progress("atlas text", n, len(subs))
        write_table(pl.DataFrame(rows, schema={"work_id": pl.Int64, "pub_year": pl.Int64, "subfield_id": pl.Int64,
                                               "text": pl.String}), self.p.table("normalized", "atlas_text"))

    OUTPUTS = {"subfields": ["subfields"], "targets": ["targets", "target_refs", "target_authors", "target_text"],
               "citers": ["citers", "citer_topics", "citer_authors", "cites"], "refs": ["ref_meta"],
               "author_histories": ["author_works"], "sizes": ["subfield_year"], "atlas_text": ["atlas_text"]}

    def run(self, force: bool | set[str] = False) -> None:
        """force=True reruns every stage, a set reruns those stages; responses already cached cost nothing."""
        for stage in self.s.harvest.stages:
            again = force is True or (isinstance(force, set) and stage in force)
            if not again and self.p.has("normalized", *self.OUTPUTS[stage]):
                self.echo(f"[harvest] {stage}: tables exist, skipped")
                continue
            self.echo(f"[harvest] {stage}: started")
            self.c.stage = stage
            getattr(self, stage)()
            self.echo(f"[harvest] {stage}: done | spent so far ${self.c.spent:.4f}")
