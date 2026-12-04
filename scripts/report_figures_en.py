"""Figures for the English final report (reports/final/figures_en/). Reads only the small result files in
reports/final/results/ (no predictions, no requests). Usage: python3 scripts/report_figures_en.py <repo root>"""
import csv, sys, os
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle

ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
RES = os.path.join(ROOT, "reports/final/results"); OUT = os.path.join(ROOT, "reports/final/figures_en")
os.makedirs(OUT, exist_ok=True)
BLUE, ORANGE, AQUA, YELLOW = "#2a78d6", "#eb6834", "#1baf7a", "#eda100"
INK, INK2, GRID = "#0b0b0b", "#52514e", "#e4e3df"
plt.rcParams.update({"font.family": "serif", "font.size": 9, "axes.edgecolor": INK2, "axes.labelcolor": INK,
                     "xtick.color": INK2, "ytick.color": INK2, "axes.spines.top": False, "axes.spines.right": False,
                     "legend.frameon": False, "savefig.bbox": "tight"})
RUNS = [("C1", "Contact, h=1"), ("C3", "Contact, h=3"), ("A1", "Arrival, h=1"), ("A3", "Arrival, h=3"),
        ("C1_exante", "Contact, h=1, ex ante"), ("A1_exante", "Arrival, h=1, ex ante")]
MAIN = "m1[social+citation+semantic]"

def rd(*p): return list(csv.DictReader(open(os.path.join(RES, *p))))
def pooled(tag):
    return {r["model"]: r for r in rd(tag, "pooled.csv") if r["forecast"] == "cal"}

# ---------------------------------------------------------------- fig 1: design timeline
fig, ax = plt.subplots(figsize=(6.4, 3.0))
rows = [("Publication years of the sample", [(2004, 2024, "#c9dbf3", "papers published 2004-2024")]),
        ("Forecast (origin) years", [(2012, 2018, "#c9dbf3", "development"), (2019, 2021, "#d9d8d3", "locked")]),
        ("Example: test year T = 2016, h = 1", [(2012, 2014, BLUE, "train"), (2015, 2015, YELLOW, "V"), (2016, 2016, ORANGE, "T")]),
        ("Outcome window of the test year", [(2017, 2017, ORANGE, "")]),
        ("Citations usable as outcomes", [(2004, 2022, "#c9dbf3", "observable"), (2023, 2025, "#d9d8d3", "sealed")])]
for i, (lab, segs) in enumerate(rows):
    y = len(rows) - 1 - i
    ax.text(2003.3, y, lab, ha="right", va="center", color=INK)
    for a, b, col, txt in segs:
        ax.add_patch(Rectangle((a - 0.45, y - 0.32), b - a + 0.9, 0.64, color=col, lw=0))
        dark = col in (BLUE, ORANGE)
        ax.text((a + b) / 2, y, txt, ha="center", va="center", fontsize=8, color="white" if dark else INK)
ax.annotate("V = validation year\nT = test year", xy=(2015, 2), xytext=(2017.8, 2),
            fontsize=8, color=INK2, va="center")
ax.annotate("event in 2017?", xy=(2017.5, 1), xytext=(2018.0, 1), fontsize=8, color=INK2, va="center")
ax.annotate("2019-2021:\nconfirmation", xy=(2021.5, 3), xytext=(2021.8, 3), fontsize=8, color=INK2, va="center")
ax.set_xlim(2003.5, 2027.5); ax.set_ylim(-0.6, len(rows) - 0.4)
ax.set_xticks([2004, 2008, 2012, 2015, 2018, 2021, 2023, 2025]); ax.set_yticks([])
ax.spines["left"].set_visible(False); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.set_xlabel("Year")
fig.savefig(os.path.join(OUT, "fig1_design.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 2: skill by run and model
models = [("b1_gravity", "B1 gravity", YELLOW, "s"), ("m1[base]", "M1 base (no channels)", AQUA, "^"),
          (MAIN, "M1 all three channels", BLUE, "o"), ("m2_boosted", "M2 gradient boosting", ORANGE, "D")]
fig, ax = plt.subplots(figsize=(7.2, 3.6))
for i, (tag, lab) in enumerate(RUNS):
    p = pooled(tag); y = len(RUNS) - 1 - i
    for j, (m, ml, col, mk) in enumerate(models):
        if m not in p: continue
        v, lo, hi = (float(p[m][k]) for k in ("skill_vs_b0", "skill_vs_b0_lo", "skill_vs_b0_hi"))
        yy = y + 0.27 - 0.18 * j
        ax.plot([lo, hi], [yy, yy], color=col, lw=2, solid_capstyle="round")
        ax.plot(v, yy, mk, color=col, ms=6, mec="white", mew=1, label=ml if i == 0 else None)
        if m == MAIN: ax.text(lo - 0.008, yy, f"{v:.3f}", va="center", ha="right", fontsize=7.5, color=INK)
ax.set_yticks(range(len(RUNS))); ax.set_yticklabels([l for _, l in RUNS][::-1])
ax.axvline(0, color=INK2, lw=0.8); ax.set_xlim(-0.01, 0.6); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.set_xlabel("Skill against the climatology B0 (share of log loss removed), 95% bootstrap interval")
ax.legend(loc="lower right", fontsize=8)
fig.savefig(os.path.join(OUT, "fig2_skill.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 3: channel decomposition (Shapley)
ch = [("social", "Social", BLUE), ("citation", "Citation", ORANGE), ("semantic", "Semantic (TF-IDF)", AQUA)]
fig, ax = plt.subplots(figsize=(7.2, 2.9))
for i, (tag, lab) in enumerate(RUNS):
    ab = {r["channel"]: r for r in rd(tag, "ablation.csv") if r["forecast"] == "cal"}
    y = len(RUNS) - 1 - i; left = 0.0
    for c, cl, col in ch:
        v = float(ab[c]["shapley"])
        ax.barh(y, v, left=left, height=0.6, color=col, edgecolor="white", lw=1.5, label=cl if i == 0 else None)
        if v > 0.03: ax.text(left + v / 2, y, f"{v:.3f}", ha="center", va="center", fontsize=7, color="white")
        left += v
    ax.text(left + 0.006, y, f"total {float(ab['all three']['first_in']):.3f}", va="center", fontsize=7.5, color=INK)
ax.set_yticks(range(len(RUNS))); ax.set_yticklabels([l for _, l in RUNS][::-1])
ax.set_xlim(0, 0.47); ax.grid(axis="x", color=GRID, lw=0.6); ax.set_axisbelow(True)
ax.set_xlabel("Shapley share of the gain of M1 over M1 base (share of the base model's log loss)")
ax.legend(loc="lower center", bbox_to_anchor=(0.5, 1.0), ncol=3, fontsize=8)
fig.savefig(os.path.join(OUT, "fig3_channels.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 4: skill per test year
fig, axs = plt.subplots(2, 2, figsize=(7.2, 4.6), sharey="row")
for ax, (tag, lab) in zip(axs.ravel(), RUNS[:4]):
    rows_ = [r for r in rd(tag, "metrics.csv") if r["forecast"] == "cal"]
    b0 = {r["test_origin"]: float(r["log_score"]) for r in rows_ if r["model"] == "b0_climatology"}
    yrs_ = sorted(b0)
    for m, ml, col, mk in models:
        v = [1 - float(r["log_score"]) / b0[r["test_origin"]] for t in yrs_ for r in rows_ if r["model"] == m and r["test_origin"] == t]
        ax.plot([int(t) for t in yrs_], v, "-" + mk, color=col, lw=2, ms=6, mec="white", mew=1, label=ml)
    ax.set_title(lab, fontsize=9, color=INK); ax.set_xticks([int(t) for t in yrs_])
    ax.grid(axis="y", color=GRID, lw=0.6); ax.set_axisbelow(True); ax.set_xlim(2014.6, 2018.4)
axs[0, 0].set_ylabel("Skill vs B0"); axs[1, 0].set_ylabel("Skill vs B0")
axs[0, 0].set_ylim(0, 0.6); axs[1, 0].set_ylim(0, 0.6)
h, l = axs[0, 0].get_legend_handles_labels(); fig.legend(h, l, loc="lower center", ncol=4, fontsize=8, bbox_to_anchor=(0.5, -0.03))
fig.tight_layout(rect=(0, 0.05, 1, 1))
fig.savefig(os.path.join(OUT, "fig4_years.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 5: reliability (CORP) curves
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.4))
for ax, tag, lab in ((axs[0], "C1", "Contact, h=1"), (axs[1], "A1", "Arrival, h=1")):
    rel = rd(tag, "reliability.csv")
    for m, ml, col in (("b0_climatology", "B0 climatology", INK2), (MAIN, "M1 all three channels", BLUE), ("m2_boosted", "M2", ORANGE)):
        pts = [(float(r["forecast_value"]), float(r["observed_rate"])) for r in rel if r["model"] == m and r["forecast"] == "cal"]
        pts = [(x, y) for x, y in pts if x > 0 and y > 0]
        ax.plot([p[0] for p in pts], [p[1] for p in pts], "-", color=col, lw=2, label=ml)
    ax.plot([1e-6, 1], [1e-6, 1], ":", color=INK2, lw=1)
    ax.set_xscale("log"); ax.set_yscale("log"); ax.set_xlim(1e-6, 1); ax.set_ylim(1e-6, 1)
    ax.set_title(lab, fontsize=9, color=INK); ax.set_xlabel("Forecast probability (calibrated)")
    ax.grid(color=GRID, lw=0.6); ax.set_axisbelow(True)
axs[0].set_ylabel("Observed event rate (isotonic fit)"); axs[1].legend(loc="upper left", fontsize=8)
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig5_reliability.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 6: distance of contacts and arrivals
dist = rd("events_by_distance_to2022.csv")
cls = [("same field", "Other subfield of the same field", "#b4cdee"), ("same domain", "Other field, same domain", "#5b97de"), ("other domain", "Other domain", "#1d4f91")]
fig, ax = plt.subplots(figsize=(7.2, 2.2))
bars = [("26", "contacts_w", "Mathematics: contacts"), ("26", "confirmed_w", "Mathematics: arrivals"),
        ("31", "contacts_w", "Physics: contacts"), ("31", "confirmed_w", "Physics: arrivals")]
for i, (f, col_, lab) in enumerate(bars):
    y = len(bars) - 1 - i; left = 0
    for c, cl, colr in cls:
        v = float([r for r in dist if r["o_field"] == f and r["distance"] == c][0][col_ + "_share"])
        ax.barh(y, v, left=left, height=0.62, color=colr, edgecolor="white", lw=1.5, label=cl if i == 0 else None)
        ax.text(left + v / 2, y, f"{100*v:.0f}%", ha="center", va="center", fontsize=7.5, color="white" if c != "same field" else INK)
        left += v
ax.set_yticks(range(len(bars))); ax.set_yticklabels([b[2] for b in bars][::-1]); ax.set_xlim(0, 1)
ax.set_xticks([0, .25, .5, .75, 1]); ax.set_xticklabels(["0%", "25%", "50%", "75%", "100%"])
ax.legend(loc="upper center", bbox_to_anchor=(0.5, -0.25), ncol=3, fontsize=8)
fig.savefig(os.path.join(OUT, "fig6_distance.pdf")); plt.close(fig)

# ---------------------------------------------------------------- fig 7: destination fields (C1, main M1)
dest = rd("C1", "main_m1_by_destination_field.csv")
fig, axs = plt.subplots(1, 2, figsize=(7.2, 3.6))
for ax, (f, lab, col) in zip(axs, (("26", "Papers from Mathematics", BLUE), ("31", "Papers from Physics", ORANGE))):
    rr = [r for r in dest if r["o_field"] == f]; tot = sum(float(r["observed_w"]) for r in rr)
    rr = sorted(rr, key=lambda r: -float(r["observed_w"]))[:10]
    for k, r in enumerate(rr):
        s = float(r["observed_w"]) / tot; oe = float(r["observed_w"]) / float(r["expected_w"])
        ax.barh(9 - k, s, color=col, height=0.62)
        ax.text(s + 0.004, 9 - k, f"{100*s:.1f}%  (O/E {oe:.2f})", va="center", fontsize=7, color=INK)
    names = [r["field_name"].replace("Biochemistry, Genetics and Molecular Biology", "Biochem., Genetics, Mol. Biol.")
             .replace("Economics, Econometrics and Finance", "Economics, Econometrics, Fin.")
             .replace("Agricultural and Biological Sciences", "Agricultural and Biol. Sci.") for r in rr]
    ax.set_yticks(range(9, -1, -1)); ax.set_yticklabels(names, fontsize=7.5)
    ax.set_xlim(0, 0.34); ax.set_title(lab, fontsize=9, color=INK); ax.set_xticks([0, .1, .2, .3]); ax.set_xticklabels(["0%", "10%", "20%", "30%"])
    ax.set_xlabel("Share of weighted contacts")
fig.tight_layout(); fig.savefig(os.path.join(OUT, "fig7_destinations.pdf")); plt.close(fig)
print("figures written to", OUT)
