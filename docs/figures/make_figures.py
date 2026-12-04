"""Figures and tables for docs/model_explained.tex, computed from the stored dry-run data only.

Run from the project root (no API request is made; matplotlib is used only for this script):

    uv run --with matplotlib python docs/figures/make_figures.py

Inputs:  data/dryrun/normalized/*.parquet, data/dryrun/panel/*.parquet, data/dryrun/features/features.parquet
Outputs: docs/figures/fig_*.pdf, docs/figures/tab_*.tex and docs/figures/figure_numbers.json

What is and is not computed here
- Counts of citations, events, pairs and labels: all data of the dry run.
- Example paper: one real dry-run paper (OpenAlex W2060660577), its stored citations, events, pairs and features.
- Event rates and feature relationships: development origins only (2012-2018, 1-year horizon), weighted by the
  sampling weights, with 95% intervals from a bootstrap over papers. These are descriptive associations.
- No model is fitted and no forecast is scored. Channel contributions are NOT estimated here (see the report).
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402
import polars as pl  # noqa: E402

EXAMPLE_PAPER = 2060660577          # W2060660577, a dry-run paper chosen because it shows every labelling rule
EXAMPLE_ORIGIN = 2016               # a development origin
DEV_LAST_ORIGIN = 2018              # development origins 2012-2018 (Part A, A4); confirmation origins are not used
BOOT = 1000

# validated reference palette (dataviz skill): slots 1-3 pass all-pairs CVD checks on a light surface
BLUE, ORANGE, AQUA = "#2a78d6", "#eb6834", "#1baf7a"
INK, INK2, MUTED, GRID = "#0b0b0b", "#52514e", "#9a9893", "#e4e3df"

plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.titlesize": 9, "axes.labelsize": 8.5,
    "axes.edgecolor": MUTED, "axes.linewidth": 0.6, "axes.labelcolor": INK2, "xtick.color": INK2,
    "ytick.color": INK2, "xtick.major.width": 0.6, "ytick.major.width": 0.6, "axes.spines.top": False,
    "axes.spines.right": False, "axes.grid": False, "legend.frameon": False, "pdf.fonttype": 42,
    "savefig.bbox": "tight", "savefig.pad_inches": 0.03,
})


def load(root: Path) -> dict[str, pl.DataFrame]:
    n = lambda t: pl.read_parquet(root / "normalized" / f"{t}.parquet")  # noqa: E731
    p = lambda t: pl.read_parquet(root / "panel" / f"{t}.parquet")  # noqa: E731
    return {"targets": n("targets"), "subfields": n("subfields"), "citers": n("citers"),
            "citer_topics": n("citer_topics"), "citations": p("citations"), "events": p("events"),
            "pairs": p("pairs"), "features": pl.read_parquet(root / "features" / "features.parquet"),
            "contract": json.loads((root / "panel" / "pairs.manifest.json").read_text())["contract"]}


def hgrid(ax):
    ax.xaxis.grid(True, color=GRID, linewidth=0.5)
    ax.set_axisbelow(True)


# --------------------------------------------------------------------------------------------- counts
def counts(d: dict, out: Path, nums: dict) -> None:
    cit, ev, T, pairs, con = d["citations"], d["events"], d["targets"], d["pairs"], d["contract"]
    n_cit, n_elig, n_self = cit.height, int(cit["eligible"].sum()), int(cit["self_cite"].sum())
    other = n_cit - n_elig - n_self
    e = ev.join(T.select("paper_id", pl.col("subfield_id").alias("o"), "pub_year", "pub_date"), on="paper_id")
    cross = e.filter(pl.col("subfield_id") != pl.col("o"))
    # why a cross-subfield event does or does not enter a 1-year label (labels need t < year <= t+1 at risk)
    pub_month = pl.col("pub_date").str.slice(5, 2).cast(pl.Int64)

    def reasons(col: str) -> dict[str, int]:
        x = cross.filter(pl.col(col).is_not_null()).with_columns(
            ((pl.col(col) - 1 - pl.col("pub_year")) * 12 + 12 - pub_month).alias("age_prev"))
        r = {"in a 1-year label": 0, "sealed (2023 or later)": 0, "in the publication year": 0,
             "after the age cap": 0}
        for year, pub_year, age_prev in x.select(col, "pub_year", "age_prev").iter_rows():
            if year <= pub_year:
                r["in the publication year"] += 1
            elif year >= con["sealed_from_year"]:
                r["sealed (2023 or later)"] += 1
            elif age_prev > con["age_cap_months"]:
                r["after the age cap"] += 1
            else:
                r["in a 1-year label"] += 1
        return r

    rc, ra = reasons("contact_year"), reasons("confirmed_year")
    lab_c, lab_a = int(pairs["y_C_h1"].sum()), int(pairs["y_A_h1"].sum())
    assert rc["in a 1-year label"] == lab_c and ra["in a 1-year label"] == lab_a, (rc, lab_c, ra, lab_a)
    nums["counts"] = {
        "papers": T.height, "citation_links": n_cit, "eligible": n_elig, "self_citations": n_self,
        "other_ineligible": other, "pairs_rows": pairs.height,
        "contact_all_subfields": int(e["contact_year"].is_not_null().sum()),
        "confirmed_all_subfields": int(e["confirmed_year"].is_not_null().sum()),
        "contact_own_subfield": int(e.filter(pl.col("subfield_id") == pl.col("o"))["contact_year"].is_not_null().sum()),
        "confirmed_own_subfield": int(e.filter(pl.col("subfield_id") == pl.col("o"))["confirmed_year"].is_not_null().sum()),
        "contact_cross": int(cross["contact_year"].is_not_null().sum()),
        "confirmed_cross": int(cross["confirmed_year"].is_not_null().sum()),
        "contact_reasons": rc, "confirmed_reasons": ra,
        "labelled_rows_C_h1": int(pairs["y_C_h1"].is_not_null().sum()),
        "labelled_rows_A_h1": int(pairs["y_A_h1"].is_not_null().sum()),
    }
    c = nums["counts"]

    fig, axes = plt.subplots(3, 1, figsize=(6.3, 5.6), gridspec_kw={"height_ratios": [1.0, 1.25, 1.25], "hspace": 0.75})
    # (a) citation links
    ax = axes[0]
    labels = ["all citation links", "eligible", "self-citations", "other ineligible"]
    vals = [n_cit, n_elig, n_self, other]
    cols = [INK2, BLUE, MUTED, MUTED]
    y = np.arange(len(vals))[::-1]
    ax.barh(y, vals, color=cols, height=0.55)
    for yi, v in zip(y, vals):
        ax.text(v + 80, yi, f"{v:,}", va="center", color=INK, fontsize=8)
    ax.set_yticks(y, labels)
    ax.set_xlim(0, n_cit * 1.15)
    ax.set_title(f"(a) Links from citing works to the {c['papers']} target papers", loc="left", color=INK)
    ax.set_xlabel("citation links")
    hgrid(ax)
    # (b) events by stage
    ax = axes[1]
    stages = ["any subfield, any year", "other subfields only", "inside a 1-year label"]
    cv = [c["contact_all_subfields"], c["contact_cross"], lab_c]
    av = [c["confirmed_all_subfields"], c["confirmed_cross"], lab_a]
    y = np.arange(3)[::-1]
    ax.barh(y + 0.17, cv, height=0.32, color=BLUE, label="contact")
    ax.barh(y - 0.17, av, height=0.32, color=ORANGE, label="confirmed arrival")
    for yi, a, b in zip(y, cv, av):
        ax.text(a + 8, yi + 0.17, f"{a}", va="center", fontsize=8, color=INK)
        ax.text(b + 8, yi - 0.17, f"{b}", va="center", fontsize=8, color=INK)
    ax.set_yticks(y, stages)
    ax.set_xlim(0, max(cv) * 1.15)
    ax.set_xlabel("paper-subfield pairs with an event")
    ax.set_title("(b) Events: from all pairs to the ones a 1-year forecast can be scored on", loc="left", color=INK)
    ax.legend(loc="lower right", fontsize=8)
    hgrid(ax)
    # (c) where the cross-subfield events go
    ax = axes[2]
    order = ["in a 1-year label", "sealed (2023 or later)", "in the publication year", "after the age cap"]
    shades = [BLUE, "#9ec5f4", "#cfccc4", "#e9e7e1"]
    for row, (name, r) in enumerate([("contact", rc), ("confirmed arrival", ra)]):
        left = 0
        for k, col in zip(order, shades):
            v = r[k]
            ax.barh(1 - row, v, left=left, color=col, height=0.5, edgecolor="#fcfcfb", linewidth=1)
            if v >= 12:
                ax.text(left + v / 2, 1 - row, f"{v}", ha="center", va="center", fontsize=7.9,
                        color="white" if col == BLUE else INK)
            left += v
    ax.set_yticks([1, 0], ["contact", "confirmed arrival"])
    ax.set_xlabel("events in other subfields")
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=col, label=k) for k, col in zip(order, shades)], ncol=2, fontsize=7.9,
              loc="upper center", bbox_to_anchor=(0.5, -0.42))
    ax.set_title("(c) Why some events in other subfields never enter a 1-year label", loc="left", color=INK)
    hgrid(ax)
    fig.savefig(out / "fig_counts.pdf")
    plt.close(fig)


# --------------------------------------------------------------------------------------------- example paper
def example(d: dict, out: Path, nums: dict) -> None:
    T, cit, ev, ct, sub, C = d["targets"], d["citations"], d["events"], d["citer_topics"], d["subfields"], d["citers"]
    tau = d["contract"]["confidence_threshold"]
    names = dict(sub.select("subfield_id", "subfield_name").iter_rows())
    fields = dict(sub.select("subfield_id", "field_name").iter_rows())
    t = T.filter(pl.col("paper_id") == EXAMPLE_PAPER).to_dicts()[0]
    conf = {(a, b): v for a, b, v in ct.iter_rows()}
    c = (cit.filter(pl.col("paper_id") == EXAMPLE_PAPER).sort("cite_date")
         .with_columns(pl.col("cite_date").str.to_date().alias("date")))
    e = ev.filter(pl.col("paper_id") == EXAMPLE_PAPER)
    rows = []
    for r in c.iter_rows(named=True):
        rows.append({**r, "conf_own": conf.get((r["citing_id"], r["subfield_id"]), 0.0)})
    order = []
    for r in rows:
        if r["subfield_id"] not in order:
            order.append(r["subfield_id"])
    ypos = {s: len(order) - 1 - i for i, s in enumerate(order)}

    def x(dt):  # decimal year
        return dt.year + (dt.timetuple().tm_yday - 1) / 365.25

    fig, ax = plt.subplots(figsize=(6.4, 3.9))
    t_end = EXAMPLE_ORIGIN + 1.0
    ax.axvspan(t_end, t_end + 1.0, color="#fde3d6", zorder=0)
    ax.axvspan(2023, 2027.0, color="#efeeea", zorder=0)
    ax.axvline(t_end, color=ORANGE, linewidth=1.2, zorder=1)
    pub = x(pl.Series([t["pub_date"]]).str.to_date()[0])
    ax.axvline(pub, color=INK, linewidth=0.9, linestyle=(0, (3, 2)), zorder=1)
    last_origin = t["pub_year"] + (d["contract"]["age_cap_months"] - (12 - int(t["pub_date"][5:7]))) // 12
    ax.axvline(last_origin + 1.0, color=INK2, linewidth=0.9, linestyle=(0, (1, 2)), zorder=1)
    for s in order:
        ax.axhline(ypos[s], color=GRID, linewidth=0.6, zorder=1)
    contact = {r["subfield_id"]: r["first_citer_id"] for r in e.iter_rows(named=True) if r["contact_date"]}
    confirm = {r["subfield_id"]: r["confirmed_date"] for r in e.iter_rows(named=True) if r["confirmed_date"]}
    for r in rows:
        xx, yy = x(r["date"]), ypos[r["subfield_id"]]
        if r["self_cite"]:
            ax.scatter(xx, yy, marker="x", s=30, color=INK2, linewidths=1.2, zorder=3)
        elif not r["eligible"]:
            ax.scatter(xx, yy, marker="x", s=30, color=MUTED, linewidths=1.2, zorder=3)
        elif contact.get(r["subfield_id"]) == r["citing_id"]:
            ax.scatter(xx, yy, s=58, color=BLUE, edgecolor="white", linewidth=0.8, zorder=4)
        elif r["conf_own"] >= tau:
            ax.scatter(xx, yy, s=26, color=BLUE, alpha=0.45, edgecolor="none", zorder=3)
        else:
            ax.scatter(xx, yy, s=30, facecolor="white", edgecolor=BLUE, linewidth=1.1, zorder=3)
    for s, dt in confirm.items():
        dd = pl.Series([dt]).str.to_date()[0]
        ax.scatter(x(dd), ypos[s], marker="s", s=110, facecolor="none", edgecolor=ORANGE, linewidth=1.4, zorder=5)
    ax.set_yticks([ypos[s] for s in order], [f"{names[s]}" for s in order], fontsize=8.1)
    ax.set_xlim(2013, 2027.0)
    ax.set_xticks(range(2013, 2028, 1), [str(v) if v % 2 == 1 else "" for v in range(2013, 2028)])
    ax.set_ylim(-0.7, len(order) - 0.2)
    tr = ax.get_xaxis_transform()
    ax.text(pub, 1.02, "published\n19 Apr 2013", transform=tr, fontsize=7.5, color=INK, ha="center", va="bottom")
    ax.text(t_end - 0.12, 1.02, f"known at the\ncut-off {EXAMPLE_ORIGIN}", transform=tr, fontsize=7.5, color=ORANGE,
            ha="right", va="bottom")
    ax.text(t_end + 0.12, 1.02, f"outcome\nyear {EXAMPLE_ORIGIN + 1}", transform=tr, fontsize=7.5, color=ORANGE,
            ha="left", va="bottom")
    ax.text(last_origin + 1.0, 1.02, f"last origin\n{last_origin} (age cap)", transform=tr, fontsize=7.5, color=INK2,
            ha="center", va="bottom")
    ax.text(2025.0, 1.02, "outcomes sealed\n(2023 and later)", transform=tr, fontsize=7.5, color=INK2, ha="center",
            va="bottom")
    from matplotlib.lines import Line2D
    handles = [Line2D([], [], marker="o", linestyle="", color=BLUE, markersize=7, label="contact (first citer with confidence $\\geq$ 0.9)"),
               Line2D([], [], marker="o", linestyle="", color=BLUE, alpha=0.45, markersize=5, label="later eligible citer, confidence $\\geq$ 0.9"),
               Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=BLUE, markersize=5.5, label="eligible citer, confidence < 0.9"),
               Line2D([], [], marker="x", linestyle="", color=INK2, markersize=5.5, label="self-citation (not eligible)"),
               Line2D([], [], marker="s", linestyle="", markerfacecolor="none", markeredgecolor=ORANGE, markersize=8, label="confirmed arrival")]
    ax.legend(handles=handles, loc="upper center", bbox_to_anchor=(0.42, -0.1), ncol=2, fontsize=7.8)
    ax.tick_params(axis="y", length=0)
    fig.savefig(out / "fig_example_paper.pdf")
    plt.close(fig)

    # tables: risk-set history and features at the example origin
    P = d["pairs"].filter(pl.col("paper_id") == EXAMPLE_PAPER)
    hist = (P.group_by("origin_year").agg(pl.col("age_months").first(), pl.col("at_risk_C").sum().alias("rC"),
                                         pl.col("y_C_h1").sum().alias("eC"), pl.col("at_risk_A").sum().alias("rA"),
                                         pl.col("y_A_h1").sum().alias("eA"),
                                         pl.col("y_C_h1").is_null().all().alias("sealed")).sort("origin_year"))
    lines = ["\\begin{tabular}{@{}l" + "r" * hist.height + "@{}}", "\\toprule",
             "Origin $t$ & " + " & ".join(str(v) for v in hist["origin_year"]) + "\\\\",
             "Age in months & " + " & ".join(str(v) for v in hist["age_months"]) + "\\\\", "\\midrule",
             "Subfields at risk for contact & " + " & ".join(str(v) for v in hist["rC"]) + "\\\\",
             "Contacts in year $t+1$ & " + " & ".join(str(v) for v in hist["eC"]) + "\\\\",
             "Subfields at risk for confirmed arrival & " + " & ".join(str(v) for v in hist["rA"]) + "\\\\",
             "Confirmed arrivals in year $t+1$ & " + " & ".join(str(v) for v in hist["eA"]) + "\\\\",
             "\\bottomrule", "\\end{tabular}"]
    (out / "tab_example_riskset.tex").write_text("\n".join(lines) + "\n")

    F = d["features"].filter((pl.col("paper_id") == EXAMPLE_PAPER) & (pl.col("origin_year") == EXAMPLE_ORIGIN))
    ev_names = {names[s] for s in contact} | {"Architecture"}
    pick = F.with_columns(pl.col("subfield_id").replace_strict(names, default=None).alias("name"))
    pick = pick.filter(pl.col("name").is_in(sorted(ev_names)))   # every subfield reached at some time, plus Architecture
    pick = pick.filter(pl.col("at_risk_C")).sort(["y_C_h1", "lex_rank"], descending=[True, True], nulls_last=True)
    dist = {0: "same field", 1: "same domain", 2: "other domain"}  # distance class
    tl = ["\\begin{tabular}{@{}P{4.3cm} l c c c c c@{}}", "\\toprule",
          "Target subfield $g$ & Distance & Team & Refs. & Soft & Lex. & Contact\\\\",
          f" & & in $g$ & in $g$ & exp. & rank & in {EXAMPLE_ORIGIN + 1}\\\\", "\\midrule"]
    feat_rows = []
    for r in pick.iter_rows(named=True):
        feat_rows.append({k: r[k] for k in ("name", "ctl_distance", "team_any_subfield", "ref_share_subfield",
                                             "step_soft_exposure", "lex_rank", "y_C_h1")})
        arrived = "\\textbf{yes}" if r["y_C_h1"] == 1 else "no"
        team = "yes" if r["team_any_subfield"] else "no"
        tl.append(f"{r['name']} & {dist[r['ctl_distance']]} & {team} & {(r['ref_share_subfield'] or 0):.2f} & "
                  f"{r['step_soft_exposure']:.2f} & {r['lex_rank']:.2f} & {arrived}\\\\")
    tl += ["\\bottomrule", "\\end{tabular}"]
    (out / "tab_example_features.tex").write_text("\n".join(tl) + "\n")
    common = F.select(pl.col("pop_log_cites").first(), pl.col("pop_subfields_reached").first(),
                      pl.col("team_log_prior_works").first(), pl.len()).to_dicts()[0]
    nums["example"] = {"paper": f"W{EXAMPLE_PAPER}", "title": t["title"], "pub_date": t["pub_date"],
                       "origin_subfield": names[t["subfield_id"]], "origin_field": fields[t["subfield_id"]],
                       "cited_by_count": t["cited_by_count"], "n_refs": t["n_refs"], "weight": t["weight"],
                       "citation_links": c.height, "self_citations": int(c["self_cite"].sum()),
                       "eligible": int(c["eligible"].sum()), "last_origin": int(last_origin),
                       "events": e.with_columns(pl.col("subfield_id").replace_strict(names, default=None)).to_dicts(),
                       "riskset": hist.to_dicts(), "origin": EXAMPLE_ORIGIN, "features": feat_rows,
                       "rows_at_origin": common["len"], "pop_cites_at_origin": round(float(np.expm1(common["pop_log_cites"]))),
                       "subfields_reached_at_origin": common["pop_subfields_reached"],
                       "team_prior_works": round(float(np.expm1(common["team_log_prior_works"])))}


# --------------------------------------------------------------------------------------------- relationships
def boot_rate(paper: np.ndarray, w: np.ndarray, y: np.ndarray, mask: np.ndarray, rng) -> tuple[float, float, float]:
    """Weighted event rate within `mask`, with a 95% percentile interval from resampling papers."""
    up, inv = np.unique(paper, return_inverse=True)
    swy = np.bincount(inv, weights=w * y * mask, minlength=len(up))
    sw = np.bincount(inv, weights=w * mask, minlength=len(up))
    est = swy.sum() / sw.sum()
    draws = rng.multinomial(len(up), np.full(len(up), 1 / len(up)), size=BOOT)
    bs = (draws @ swy) / np.maximum(draws @ sw, 1e-300)
    lo, hi = np.percentile(bs, [2.5, 97.5])
    return float(est), float(lo), float(hi)


INDICATORS = [  # (label, channel, polars expression); missing values count as "no"
    ("team has published in $g$", "Social", pl.col("team_any_subfield").fill_null(0) > 0),
    ("team has published in $g$'s field", "Social", pl.col("team_share_field").fill_null(0) > 0),
    ("paper cites work from $g$", "Citation", pl.col("ref_share_subfield").fill_null(0) > 0),
    ("earlier citation from $g$'s field", "Citation", pl.col("step_log_cites_field").fill_null(0) > 0),
    ("earlier citer partly in $g$ (soft exposure)", "Citation", pl.col("step_soft_exposure").fill_null(0) > 0),
    ("$g$ among the 10% lexically closest", "Semantic", pl.col("lex_rank").fill_null(0) >= 0.9),
]


def dev_rows(F: pl.DataFrame, k: str) -> pl.DataFrame:
    return F.filter(pl.col(f"y_{k}_h1").is_not_null() & (pl.col("origin_year") <= DEV_LAST_ORIGIN))


def relationships(d: dict, out: Path, nums: dict) -> None:
    rng = np.random.default_rng(20261117)
    F = d["features"]
    res = {}
    fig, axes = plt.subplots(1, 2, figsize=(6.6, 3.5), sharey=True, gridspec_kw={"wspace": 0.08})
    for ax, (k, title) in zip(axes, [("C", "contact"), ("A", "confirmed arrival")]):
        D = dev_rows(F, k)
        paper, w, y = D["paper_id"].to_numpy(), D["weight"].to_numpy(), D[f"y_{k}_h1"].to_numpy().astype(float)
        base = boot_rate(paper, w, y, np.ones(len(y)), rng)
        res[k] = {"rows": D.height, "events": int(y.sum()), "papers_with_event": D.filter(pl.col(f"y_{k}_h1") == 1)["paper_id"].n_unique(),
                  "overall_per_10k": [v * 1e4 for v in base], "indicators": {}}
        for i, (lab, ch, expr) in enumerate(INDICATORS):
            m = D.select(expr).to_series().to_numpy()
            yes, no = boot_rate(paper, w, y, m, rng), boot_rate(paper, w, y, ~m, rng)
            share = float((w * m).sum() / w.sum())
            res[k]["indicators"][lab] = {"channel": ch, "weighted_share_of_rows": share, "rows_yes": int(m.sum()),
                                         "events_yes": int(y[m].sum()), "events_no": int(y[~m].sum()),
                                         "rate_yes_per_10k": [v * 1e4 for v in yes], "rate_no_per_10k": [v * 1e4 for v in no]}
            yy = len(INDICATORS) - 1 - i
            for est, col, dy in ((yes, BLUE, 0.13), (no, MUTED, -0.13)):
                e0, lo, hi = (max(v * 1e4, 0.06) for v in est)
                ax.plot([lo, hi], [yy + dy, yy + dy], color=col, linewidth=1.2, solid_capstyle="round")
                ax.scatter(e0, yy + dy, s=22, color=col, zorder=3, edgecolor="white", linewidth=0.5)
        ax.axvline(base[0] * 1e4, color=INK2, linewidth=0.7, linestyle=(0, (2, 2)))
        ax.set_xscale("log")
        ax.set_xlim(0.05, 3000)
        ax.set_title(f"{title}: {int(y.sum())} events, {D.height:,} rows", loc="left", color=INK, fontsize=8.5)
        ax.set_xlabel("events per 10,000 at-risk rows (log scale)")
        hgrid(ax)
    shares = {lab: v["weighted_share_of_rows"] for lab, v in res["C"]["indicators"].items()}
    labels = [f"{ch}: {lab}\n({shares[lab]:.1%} of rows)" for lab, ch, _ in INDICATORS][::-1]
    axes[0].set_yticks(range(len(INDICATORS)), labels, fontsize=7.9)
    axes[0].tick_params(axis="y", length=0)
    from matplotlib.lines import Line2D
    axes[0].legend(handles=[Line2D([], [], color=BLUE, marker="o", markersize=4, label="indicator true"),
                            Line2D([], [], color=MUTED, marker="o", markersize=4, label="indicator false"),
                            Line2D([], [], color=INK2, linestyle=(0, (2, 2)), label="all rows")],
                   loc="upper center", bbox_to_anchor=(1.0, -0.17), ncol=3, fontsize=7.8)
    fig.savefig(out / "fig_channel_relationships.pdf")
    plt.close(fig)
    nums["relationships"] = res


# --------------------------------------------------------------------------------------------- overlap
OVERLAP_COLS = [("team_share_subfield", "Social · team in $g$"), ("team_share_field", "Social · team in field"),
                ("ref_share_subfield", "Citation · refs in $g$"), ("ref_share_field", "Citation · refs in field"),
                ("step_soft_exposure", "Citation · soft exposure"), ("step_log_cites_field", "Citation · cites from field"),
                ("lex_similarity", "Semantic · lexical sim."), ("exp_log_n", "Control · size of $g$"),
                ("pop_log_cites", "Control · cites so far")]


def spearman(a: np.ndarray, b: np.ndarray) -> float:
    ok = ~(np.isnan(a) | np.isnan(b))
    ra = pl.Series(a[ok]).rank("average").to_numpy()
    rb = pl.Series(b[ok]).rank("average").to_numpy()
    return float(np.corrcoef(ra, rb)[0, 1])


def overlap(d: dict, out: Path, nums: dict) -> None:
    D = dev_rows(d["features"], "C")
    M = {c: D[c].cast(pl.Float64).fill_null(float("nan")).to_numpy() for c, _ in OVERLAP_COLS}
    k = len(OVERLAP_COLS)
    R = np.eye(k)
    for i in range(k):
        for j in range(i + 1, k):
            R[i, j] = R[j, i] = spearman(M[OVERLAP_COLS[i][0]], M[OVERLAP_COLS[j][0]])
    social = (D["team_any_subfield"].fill_null(0) > 0).to_numpy()
    citation = ((D["ref_share_subfield"].fill_null(0) > 0) | (D["step_soft_exposure"].fill_null(0) > 0)).to_numpy()
    semantic = (D["lex_rank"].fill_null(0) >= 0.9).to_numpy()
    y = D["y_C_h1"].to_numpy() == 1
    w = D["weight"].to_numpy()
    combos = []
    for s in (True, False):
        for c in (True, False):
            for m in (True, False):
                mask = (social == s) & (citation == c) & (semantic == m)
                name = " + ".join([n for n, f in (("Social", s), ("Citation", c), ("Semantic", m)) if f]) or "none of the three"
                combos.append((name, int((mask & y).sum()), float(w[mask & y].sum() / w[y].sum()), float(w[mask].sum() / w.sum())))
    combos.sort(key=lambda r: -r[1])

    fig = plt.figure(figsize=(6.4, 7.6))
    gs = fig.add_gridspec(2, 1, height_ratios=[1.35, 1.0], hspace=0.62)
    ax = fig.add_subplot(gs[0])
    from matplotlib.colors import LinearSegmentedColormap
    cmap = LinearSegmentedColormap.from_list("div", [BLUE, "#f2f1ee", ORANGE])
    cmap.set_bad("#ffffff")
    ax.imshow(np.where(np.eye(k, dtype=bool), np.nan, R), cmap=cmap, vmin=-1, vmax=1)
    for i in range(k):
        for j in range(k):
            if i != j:
                ax.text(j, i, f"{R[i, j]:.2f}".replace("-0.00", "0.00"), ha="center", va="center", fontsize=7.0,
                        color=INK if abs(R[i, j]) < 0.6 else "white")
    lab = [l for _, l in OVERLAP_COLS]
    ax.set_xticks(range(k), lab, rotation=45, ha="right", rotation_mode="anchor", fontsize=7.5)
    ax.set_yticks(range(k), lab, fontsize=7.5)
    ax.tick_params(length=0)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.set_title("(a) Rank correlation between features", loc="left", color=INK)
    ax2 = fig.add_subplot(gs[1])
    yy = np.arange(len(combos))[::-1]
    ax2.barh(yy + 0.18, [r[2] for r in combos], height=0.34, color=BLUE, label=f"1-year contact events (n = {int(y.sum())})")
    ax2.barh(yy - 0.18, [r[3] for r in combos], height=0.34, color=MUTED, label="all at-risk rows")
    for yi, r in zip(yy, combos):
        ax2.text(r[2] + 0.01, yi + 0.18, f"{r[2]:.0%} ({r[1]})", va="center", fontsize=7.3, color=INK)
        ax2.text(r[3] + 0.01, yi - 0.18, f"{r[3]:.1%}", va="center", fontsize=7.3, color=INK2)
    ax2.set_yticks(yy, [r[0] for r in combos], fontsize=7.9)
    ax2.set_xlim(0, 1.08)
    ax2.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
    ax2.set_xlabel("weighted share")
    ax2.set_title("(b) Which channel indicators were present together", loc="left", color=INK)
    ax2.legend(loc="lower right", fontsize=7.8)
    ax2.tick_params(axis="y", length=0)
    hgrid(ax2)
    fig.savefig(out / "fig_channel_overlap.pdf")
    plt.close(fig)
    nums["overlap"] = {"rows": D.height, "spearman": {f"{OVERLAP_COLS[i][0]}~{OVERLAP_COLS[j][0]}": R[i, j]
                                                      for i in range(k) for j in range(i + 1, k)},
                       "combinations": [{"combo": r[0], "events": r[1], "share_events": r[2], "share_rows": r[3]} for r in combos]}


# --------------------------------------------------------------------------------------------- coverage table
COVERAGE = [("team_log_prior_works", "Social", "team: earlier works (log)"), ("team_share_subfield", "Social", "team: share in $g$"),
            ("team_share_field", "Social", "team: share in $g$'s field"), ("team_any_subfield", "Social", "team: any work in $g$"),
            ("ref_share_subfield", "Citation", "references: share in $g$"), ("ref_share_field", "Citation", "references: share in field"),
            ("step_log_cites_field", "Citation", "citations from $g$'s field (log)"), ("step_soft_exposure", "Citation", "soft exposure"),
            ("lex_similarity", "Semantic", "lexical similarity"), ("lex_rank", "Semantic", "lexical rank"),
            ("exp_log_n", "Control", "size of $g$ (log)"), ("pop_log_cites", "Control", "citations so far (log)")]


def coverage(d: dict, out: Path, nums: dict) -> None:
    D = dev_rows(d["features"], "C")
    lines = ["\\begin{tabular}{@{}l l r r r@{}}", "\\toprule",
             "Channel & Feature (column) & Empty & Zero & Median if $>0$\\\\", "\\midrule"]
    cov = {}
    for col, ch, lab in COVERAGE:
        s = D[col].cast(pl.Float64)
        miss = s.is_null().mean()
        nz = s.drop_nulls()
        zero = float((nz == 0).sum() / D.height)
        med = None if col in ("team_any_subfield", "lex_rank") else nz.filter(nz > 0).median()
        cov[col] = {"empty": miss, "zero": zero, "median_positive": med}
        pct = lambda v: f"{100 * v:.1f}\\%"  # noqa: E731
        lines.append(f"{ch} & {lab} & {pct(miss)} & {pct(zero)} & " + (f"{med:.2f}" if med is not None else "--") + "\\\\")
    lines += ["\\bottomrule", "\\end{tabular}"]
    (out / "tab_feature_coverage.tex").write_text("\n".join(lines) + "\n")
    nums["coverage"] = {"rows": D.height, "features": cov}


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--data", type=Path, default=Path("data/dryrun"))
    ap.add_argument("--out", type=Path, default=Path("docs/figures"))
    a = ap.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    d = load(a.data)
    nums: dict = {"source": str(a.data), "development_origins": [2012, DEV_LAST_ORIGIN], "bootstrap_replicates": BOOT}
    for step in (counts, example, relationships, overlap, coverage):
        step(d, a.out, nums)
        print(f"done: {step.__name__}")
    (a.out / "figure_numbers.json").write_text(json.dumps(nums, indent=2, default=str))
    print(f"wrote figures, tables and figure_numbers.json to {a.out}")


if __name__ == "__main__":
    main()
