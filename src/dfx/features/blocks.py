"""Feature blocks of the university model: controls, exposure, popularity (controls); team history and
carriers (social); references and stepping stones (citation); lexical similarity (semantic).
Venue, demand, generality and analogues are deferred to the research release (decisions log, 19 Nov 2026).

Leakage rule: anything dated is compared with the row's origin year before it is aggregated.
Missing values stay empty (null); an explicit indicator column says why where the reason matters.
"""
from __future__ import annotations

import numpy as np
import polars as pl
from sklearn.feature_extraction.text import TfidfVectorizer

from dfx.features.base import KEYS, Channel, Ctx, FeatureBlock, Tier, Timing, register

PO = ["paper_id", "origin_year"]
MANY_AUTHORS = 50   # data contract (A4): papers with more authors are kept but flagged


def rao_stirling(items: pl.DataFrame, subfields: pl.DataFrame, key: str = "paper_id") -> pl.DataFrame:
    """Rao-Stirling diversity sum_ij d_ij p_i p_j over the subfields in `items` (one row per item, column
    subfield_id), with taxonomy disparity d = 0 same subfield, 1/3 same field, 2/3 same domain, 1 otherwise.

    Closed form: 1 - (sum_s p_s^2 + sum_F P_F^2 + sum_D P_D^2) / 3. Items without a known subfield are ignored;
    a key with no known item gets null.
    """
    x = items.filter(pl.col("subfield_id").is_not_null()).join(
        subfields.select("subfield_id", "field_id", "domain_id"), on="subfield_id", how="inner")
    if x.height == 0:
        return pl.DataFrame(schema={key: pl.Int64, "rs": pl.Float64})
    parts = []
    for level in ("subfield_id", "field_id", "domain_id"):
        parts.append(x.group_by(key, level).agg(pl.len().alias("k"))
                     .with_columns((pl.col("k") / pl.col("k").sum().over(key)) ** 2)
                     .group_by(key).agg(pl.col("k").sort().sum().alias(level)))   # fixed order: reproducible rounding
    out = parts[0].join(parts[1], on=key).join(parts[2], on=key)
    return out.select(key, (1 - (pl.col("subfield_id") + pl.col("field_id") + pl.col("domain_id")) / 3).alias("rs"))


def _upto(po: pl.DataFrame, dated: pl.DataFrame, year_col: str) -> pl.DataFrame:
    """Rows of `dated` joined to each paper-origin, keeping only records dated up to the origin year."""
    return po.join(dated, on="paper_id", how="inner").filter(pl.col(year_col) <= pl.col("origin_year"))


@register
class Controls(FeatureBlock):
    """Paper and pair facts fixed at publication, the subfield identities, and data-quality indicators."""
    name, prefix, version = "controls", "ctl_", "2"
    channel, timing, tier = Channel.CONTROLS, Timing.EX_ANTE, Tier.T0
    categorical = ("ctl_origin_subfield", "ctl_target_subfield", "ctl_target_field")

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        known = (ctx.t("target_refs").join(ctx.t("ref_meta").filter(pl.col("subfield_id").is_not_null())
                                           .select("ref_id"), on="ref_id")
                 .group_by("paper_id").agg(pl.len().alias("n_known")))
        t = ctx.t("targets").join(known, on="paper_id", how="left").select(
            "paper_id", pl.col("n_refs").alias("ctl_n_refs"), pl.col("n_authors").alias("ctl_n_authors"),
            pl.col("pub_date").str.slice(5, 2).cast(pl.Int64).alias("ctl_pub_month"),
            (~pl.col("has_abstract").fill_null(False)).cast(pl.Int8).alias("ctl_no_abstract"),
            (pl.col("n_known").fill_null(0) == 0).cast(pl.Int8).alias("ctl_no_known_refs"),
            (pl.col("n_authors").fill_null(0) == 0).cast(pl.Int8).alias("ctl_no_authors"),
            (pl.col("n_authors").fill_null(0) > MANY_AUTHORS).cast(pl.Int8).alias("ctl_many_authors"),
            pl.col("pub_date").str.ends_with("-01-01").fill_null(False).cast(pl.Int8).alias("ctl_date_jan1"))
        return pairs.select(*KEYS, pl.col("age_months").alias("ctl_age_months"),
                            pl.col("distance_class").alias("ctl_distance"),
                            pl.col("origin_subfield").alias("ctl_origin_subfield"),
                            pl.col("subfield_id").alias("ctl_target_subfield"),
                            pl.col("t_field").alias("ctl_target_field")).join(t, on="paper_id", how="left")


@register
class Exposure(FeatureBlock):
    """Size of the target subfield in the origin year, and its growth over the preceding three years.

    Growth is null unless both t and t-3 lie inside the harvested size years.
    """
    name, prefix, version = "exposure", "exp_", "2"
    channel, timing, tier = Channel.CONTROLS, Timing.EX_ANTE, Tier.T0

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        sy = ctx.t("subfield_year")
        y0, y1 = (int(sy["year"].min()), int(sy["year"].max())) if sy.height else (None, None)
        now = sy.rename({"year": "origin_year"})
        then = sy.with_columns((pl.col("year") + 3).alias("origin_year")).rename({"n_works": "n_then"}).drop("year")
        out = (pairs.select(KEYS).join(now, on=["subfield_id", "origin_year"], how="left")
               .join(then, on=["subfield_id", "origin_year"], how="left")
               .with_columns(pl.col("n_works").fill_null(0).cast(pl.Float64).log1p().alias("exp_log_n")))
        covered = ((pl.col("origin_year") - 3 >= y0) & (pl.col("origin_year") <= y1)) if y0 is not None else pl.lit(False)
        growth = (pl.col("n_works").fill_null(0).cast(pl.Float64).log1p()
                  - pl.col("n_then").fill_null(0).cast(pl.Float64).log1p())
        return out.with_columns(pl.when(covered).then(growth).otherwise(None).alias("exp_growth3")).select(
            *KEYS, "exp_log_n", "exp_growth3")


@register
class Popularity(FeatureBlock):
    """Diffusion state at the cut-off: citations so far and in year t; subfields reached, also by distance class."""
    name, prefix, version = "popularity", "pop_", "2"
    channel, timing, tier = Channel.CONTROLS, Timing.ACCUMULATED, Tier.T2

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        po = pairs.select(PO).unique()
        cites = _upto(po, ctx.t("citations").filter(pl.col("eligible")).select("paper_id", "cite_year"), "cite_year")
        agg = cites.group_by(PO).agg(pl.len().alias("n"), (pl.col("cite_year") == pl.col("origin_year")).sum().alias("n_last"))
        ev = ctx.t("events").filter(pl.col("contact_year").is_not_null()).select("paper_id", "subfield_id", "contact_year")
        # distance class of each reached subfield relative to the paper's origin subfield (A5: "by distance class")
        org = ctx.t("targets").select("paper_id", pl.col("subfield_id").alias("o_sub"), pl.col("field_id").alias("o_f"),
                                      pl.col("domain_id").alias("o_d"))
        subs = ctx.t("subfields").select("subfield_id", pl.col("field_id").alias("g_f"), pl.col("domain_id").alias("g_d"))
        reached = (_upto(po, ev, "contact_year").join(org, on="paper_id", how="left").join(subs, on="subfield_id", how="left")
                   .group_by(PO).agg(pl.len().alias("n_reached"),
                                     ((pl.col("g_f") == pl.col("o_f")) & (pl.col("subfield_id") != pl.col("o_sub")))
                                     .sum().alias("n_same_field"),
                                     (pl.col("g_d") != pl.col("o_d")).sum().alias("n_cross_domain")))
        return (pairs.select(KEYS).join(agg, on=PO, how="left").join(reached, on=PO, how="left")
                .with_columns(pl.col("n").fill_null(0).cast(pl.Float64).log1p().alias("pop_log_cites"),
                              pl.col("n_last").fill_null(0).cast(pl.Float64).log1p().alias("pop_log_cites_last"),
                              pl.col("n_reached").fill_null(0).cast(pl.Float64).alias("pop_subfields_reached"),
                              pl.col("n_same_field").fill_null(0).cast(pl.Float64).alias("pop_reached_same_field"),
                              pl.col("n_cross_domain").fill_null(0).cast(pl.Float64).alias("pop_reached_cross_domain"))
                .select(*KEYS, "pop_log_cites", "pop_log_cites_last", "pop_subfields_reached",
                        "pop_reached_same_field", "pop_reached_cross_domain"))


@register
class References(FeatureBlock):
    """Where the paper's references lie: share in g and in g's field; Rao-Stirling diversity of the references.
    All null for a paper without a reference of known subfield (see ctl_no_known_refs)."""
    name, prefix, version = "references", "ref_", "2"
    channel, timing, tier = Channel.CITATION, Timing.EX_ANTE, Tier.T1

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        r = ctx.t("target_refs").join(ctx.t("ref_meta").filter(pl.col("subfield_id").is_not_null()), on="ref_id")
        div = rao_stirling(r.select("paper_id", "subfield_id"), ctx.t("subfields")).rename({"rs": "ref_diversity"})
        tot = r.group_by("paper_id").agg(pl.len().alias("n"))
        by_sub = r.group_by("paper_id", "subfield_id").agg(pl.len().alias("k_sub"))
        by_field = r.group_by("paper_id", "field_id").agg(pl.len().alias("k_field")).rename({"field_id": "t_field"})
        return (pairs.select(*KEYS, "t_field").join(tot, on="paper_id", how="left")
                .join(by_sub, on=["paper_id", "subfield_id"], how="left")
                .join(by_field, on=["paper_id", "t_field"], how="left")
                .join(div, on="paper_id", how="left")
                .with_columns((pl.col("k_sub").fill_null(0) / pl.col("n")).alias("ref_share_subfield"),
                              (pl.col("k_field").fill_null(0) / pl.col("n")).alias("ref_share_field"))
                .select(*KEYS, "ref_share_subfield", "ref_share_field", "ref_diversity"))


@register
class SteppingStones(FeatureBlock):
    name, prefix = "stepping_stones", "step_"
    channel, timing, tier = Channel.CITATION, Timing.ACCUMULATED, Tier.T2

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        po = pairs.select(PO).unique()
        c = ctx.t("citations").filter(pl.col("eligible"))
        by_field = (_upto(po, c.select("paper_id", "cite_year", "field_id"), "cite_year")
                    .group_by(*PO, "field_id").agg(pl.len().alias("k")).rename({"field_id": "t_field"}))
        soft = (_upto(po, c.select("paper_id", "citing_id", "cite_year"), "cite_year")
                .join(ctx.t("citer_topics"), on="citing_id").group_by(*PO, "subfield_id")
                .agg(pl.col("conf").sum().alias("step_soft_exposure")))
        return (pairs.select(*KEYS, "t_field").join(by_field, on=[*PO, "t_field"], how="left")
                .join(soft, on=KEYS, how="left")
                .with_columns(pl.col("k").fill_null(0).cast(pl.Float64).log1p().alias("step_log_cites_field"),
                              pl.col("step_soft_exposure").fill_null(0.0))
                .select(*KEYS, "step_log_cites_field", "step_soft_exposure"))


@register
class TeamHistory(FeatureBlock):
    """Earlier works (published in years before the paper's year) of the first five authors and the last:
    how many; share in g and in g's field; any in g; Rao-Stirling diversity of their subfields."""
    name, prefix, version = "team_history", "team_", "2"
    channel, timing, tier = Channel.SOCIAL, Timing.EX_ANTE, Tier.T1

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        team = ctx.t("target_authors").filter(pl.col("team")).select("paper_id", "author_id")
        p_year = ctx.t("targets").select("paper_id", pl.col("pub_year").alias("p_year"))
        h = (team.join(p_year, on="paper_id").join(ctx.t("author_works"), on="author_id")
             .filter((pl.col("work_id") != pl.col("paper_id")) & (pl.col("pub_year") < pl.col("p_year")))
             .unique(["paper_id", "work_id"]))
        tot = h.group_by("paper_id").agg(pl.len().alias("n"))
        by_sub = h.group_by("paper_id", "subfield_id").agg(pl.len().alias("k_sub"))
        by_field = h.group_by("paper_id", "field_id").agg(pl.len().alias("k_field")).rename({"field_id": "t_field"})
        div = rao_stirling(h.select("paper_id", "subfield_id"), ctx.t("subfields")).rename({"rs": "team_diversity"})
        return (pairs.select(*KEYS, "t_field").join(tot, on="paper_id", how="left")
                .join(by_sub, on=["paper_id", "subfield_id"], how="left")
                .join(by_field, on=["paper_id", "t_field"], how="left")
                .join(div, on="paper_id", how="left")
                .with_columns(pl.col("n").fill_null(0).cast(pl.Float64).log1p().alias("team_log_prior_works"),
                              (pl.col("k_sub").fill_null(0) / pl.col("n")).alias("team_share_subfield"),
                              (pl.col("k_field").fill_null(0) / pl.col("n")).alias("team_share_field"),
                              (pl.col("k_sub").fill_null(0) > 0).cast(pl.Float64).alias("team_any_subfield"))
                .select(*KEYS, "team_log_prior_works", "team_share_subfield", "team_share_field", "team_any_subfield",
                        "team_diversity"))


@register
class Carriers(FeatureBlock):
    """Self-citations of the paper from g dated up to the cut-off: the authors themselves carrying the work into g.

    A self-citing work shares an author with the paper (data contract, A4). It never counts towards an event;
    here it is a feature, as A4 specifies. g is the citing work's primary subfield.
    """
    name, prefix, version = "carriers", "car_", "1"
    channel, timing, tier = Channel.SOCIAL, Timing.ACCUMULATED, Tier.T2

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        po = pairs.select(PO).unique()
        sc = ctx.t("citations").filter(pl.col("self_cite") & pl.col("subfield_id").is_not_null()).select(
            "paper_id", "subfield_id", "cite_year")
        k = _upto(po, sc, "cite_year").group_by(KEYS).agg(pl.len().alias("k"))
        return (pairs.select(KEYS).join(k, on=KEYS, how="left")
                .with_columns(pl.col("k").fill_null(0).cast(pl.Float64).log1p().alias("car_log_self_cites"),
                              (pl.col("k").fill_null(0) > 0).cast(pl.Float64).alias("car_any_self_cite"))
                .select(*KEYS, "car_log_self_cites", "car_any_self_cite"))


@register
class Lexical(FeatureBlock):
    """TF-IDF cosine between the paper and each subfield's centroid, refitted per origin year on texts up to it."""
    name, prefix, version = "lexical", "lex_", "2"
    channel, timing, tier = Channel.SEMANTIC, Timing.EX_ANTE, Tier.T0

    def compute(self, pairs: pl.DataFrame, ctx: Ctx) -> pl.DataFrame:
        # Data contract (A4): text features from English texts only. A record without a language is kept.
        english = ctx.t("targets").filter(pl.col("language").is_null() | (pl.col("language") == "en")).select("paper_id")
        atlas = ctx.t("atlas_text")
        ptext = ctx.t("target_text").filter(pl.col("text").str.len_chars() > 0).join(english, on="paper_id")
        frames = []
        for origin in sorted(pairs["origin_year"].unique().to_list()):
            docs = atlas.filter(pl.col("pub_year") <= origin)
            papers = ptext.join(pairs.filter(pl.col("origin_year") == origin).select("paper_id").unique(), on="paper_id")
            if docs.height < 20 or papers.height == 0:
                continue
            vec = TfidfVectorizer(min_df=2, max_features=30000, sublinear_tf=True, stop_words="english")
            x = vec.fit_transform(docs["text"].to_list())
            subs = docs["subfield_id"].to_numpy()
            ids = np.unique(subs)
            cent = np.vstack([np.asarray(x[subs == s].mean(axis=0)).ravel() for s in ids])
            cent /= np.maximum(np.linalg.norm(cent, axis=1, keepdims=True), 1e-12)
            sim = vec.transform(papers["text"].to_list()) @ cent.T
            frames.append(pl.DataFrame({
                "paper_id": np.repeat(papers["paper_id"].to_numpy(), len(ids)),
                "subfield_id": np.tile(ids, papers.height),
                "origin_year": np.full(papers.height * len(ids), origin, dtype=np.int64),
                "lex_similarity": np.asarray(sim).ravel(),
            }))
        base = pairs.select(KEYS)
        if not frames:
            return base.with_columns(pl.lit(None, dtype=pl.Float64).alias("lex_similarity"),
                                     pl.lit(None, dtype=pl.Float64).alias("lex_rank"),
                                     pl.lit(1.0).alias("lex_unavailable"))
        out = base.join(pl.concat(frames), on=KEYS, how="left")
        n_avail = pl.col("lex_similarity").is_not_null().sum().over(PO)
        return out.with_columns(
            pl.when(pl.col("lex_similarity").is_not_null())
            .then(pl.col("lex_similarity").rank("average").over(PO) / n_avail).otherwise(None).alias("lex_rank"),
            pl.col("lex_similarity").is_null().cast(pl.Float64).alias("lex_unavailable"))
