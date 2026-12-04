import json, matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib import font_manager as fmg
plt.rcParams.update({"font.family": "Inter", "font.size": 9.5, "axes.edgecolor": "#b5b4ae", "axes.labelcolor": "#52514e",
                     "xtick.color": "#52514e", "ytick.color": "#52514e", "axes.spines.top": False, "axes.spines.right": False,
                     "figure.facecolor": "#ffffff", "axes.facecolor": "#ffffff", "savefig.dpi": 200})
BLUE, ORANGE, AQUA, YELLOW, GRAY, DGRAY, INK, INK2 = "#2a78d6", "#eb6834", "#1baf7a", "#eda100", "#c3c2b7", "#8a8984", "#0b0b0b", "#52514e"

# ---- Fig 1: Radar capture@1 % (contact h=1), measured on stored test forecasts 2015-2018, 500 paper-bootstrap
rows = [("Klimatologie (nur Feldpaar-Raten)", 0.058, 0.053, 0.064, GRAY),
        ("Größe & Popularität (Gravitationsmodell)", 0.107, 0.088, 0.126, GRAY),
        ("Nur Text (TF-IDF) + Basisvariablen", 0.300, 0.282, 0.318, DGRAY),
        ("Volles Modell M1 – nur Info bei Veröffentlichung", 0.342, 0.327, 0.357, "#86b6ef"),
        ("Volles Modell M1 – alle Info bis Prognosezeitpunkt", 0.442, 0.425, 0.460, BLUE)]
fig, ax = plt.subplots(figsize=(7.2, 3.0))
for i, (lab, v, lo, hi, c) in enumerate(rows):
    ax.barh(i, v, color=c, height=0.56, edgecolor="white", linewidth=2)
    ax.plot([lo, hi], [i, i], color=INK, lw=1)
    ax.text(hi + 0.01, i, f"{v*100:.0f} %", va="center", fontsize=9, color=INK)
ax.set_yticks(range(len(rows)), [r[0] for r in rows], fontsize=8.8)
ax.set_xlim(0, 0.55); ax.xaxis.set_major_formatter(matplotlib.ticker.PercentFormatter(1.0, decimals=0))
ax.set_xlabel("Anteil der Erstkontakte des Folgejahres in den oberen 1 %", fontsize=8.5)
ax.grid(axis="x", color="#ecebe7", lw=0.8); ax.set_axisbelow(True)
fig.suptitle("Top 1 % der Rangliste je Ziel-Subfeld: Anteil der gefundenen Erstkontakte", x=0.015, ha="left", fontsize=10, color=INK)
fig.tight_layout(); fig.savefig("out/fig/fig_radar_capture.png"); fig.savefig("out/fig/fig_radar_capture.pdf")

# ---- Fig 2: ARR scenarios
fin = json.load(open("out/fin_results.json"))
yrs = [r["year"] for r in fin["scenarios"]["realistisch"]]
fig, ax = plt.subplots(figsize=(7.2, 3.2))
series = [("optimistisch (mit Finanzierung)", fin["scenarios"]["optimistisch"], AQUA, "-"),
          ("realistisch (mit Finanzierung)", fin["scenarios"]["realistisch"], BLUE, "-"),
          ("Bootstrapping", fin["scenarios"]["bootstrap"], YELLOW, "--"),
          ("konservativ", fin["scenarios"]["konservativ"], ORANGE, "-")]
for lab, s, c, ls in series:
    v = [r["arr_end"] / 1e6 for r in s]
    ax.plot(yrs, v, color=c, lw=2, ls=ls, marker="o", ms=4.5, markeredgecolor="white", markeredgewidth=1.5)
    ax.text(yrs[-1] + 0.12, v[-1], f"{lab}: {v[-1]:.1f} Mio. €".replace(".", ","), va="center", fontsize=8.5, color=INK)
ax.set_xticks(yrs); ax.set_xlim(2026.8, 2033.6); ax.set_ylabel("ARR zum Jahresende (Mio. €)")
ax.grid(axis="y", color="#ecebe7", lw=0.8); ax.set_axisbelow(True)
ax.set_title("Wiederkehrender Jahresumsatz (ARR) in vier Szenarien – Annahmen, keine Prognose", loc="left", fontsize=10, color=INK)
fig.tight_layout(); fig.savefig("out/fig/fig_arr_scenarios.png"); fig.savefig("out/fig/fig_arr_scenarios.pdf")

# ---- Fig 3: cash
fig, ax = plt.subplots(figsize=(7.2, 3.0))
for lab, key, c, ls in [("Finanziert, realistische Nachfrage", "funded", BLUE, "-"), ("Bootstrapping", "bootstrap", YELLOW, "--"),
                        ("Finanziert, aber konservative Nachfrage", "funded_konservativ", ORANGE, "-")]:
    v = [r["cash_end"] / 1e3 for r in fin["pnl"][key]]
    ax.plot(yrs, v, color=c, lw=2, ls=ls, marker="o", ms=4.5, markeredgecolor="white", markeredgewidth=1.5)
    ax.text(yrs[-1] + 0.12, v[-1], lab, va="center", fontsize=8.5, color=INK)
ax.axhline(0, color=INK2, lw=0.8)
ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda x, p: f"{x:,.0f}".replace(",", ".")))
ax.set_xticks(yrs); ax.set_xlim(2026.8, 2033.8); ax.set_ylabel("Kassenbestand Jahresende (T€)")
ax.grid(axis="y", color="#ecebe7", lw=0.8); ax.set_axisbelow(True)
ax.set_title("Kassenbestand: Finanzierung lohnt nur, wenn die Nachfrage validiert ist", loc="left", fontsize=10, color=INK)
fig.tight_layout(); fig.savefig("out/fig/fig_cash.png"); fig.savefig("out/fig/fig_cash.pdf")

# ---- Fig 4: sensitivity (funded realistic, ARR 2029)
sens = json.load(open("out/sensitivity.json"))["funded"]
base = sens["base"][0] / 1e3
pairs = [("Vertrieb 1 Jahr verzögert", None), ("Neukunden -30 %", "Neukunden +30 %"), ("Abo-Preise -20 %", "Abo-Preise +20 %"),
         ("Churn 25 % statt 12 %", "Churn 6 %")]
fig, ax = plt.subplots(figsize=(7.2, 2.6))
labels = ["Vertriebsstart 1 Jahr später", "Neukunden ±30 %", "Abo-Preise ±20 %", "Churn 25 % / 6 %"]
for i, (lo_k, hi_k) in enumerate(pairs):
    lo = sens[lo_k][0] / 1e3; hi = sens[hi_k][0] / 1e3 if hi_k else base
    ax.barh(i, lo - base, left=base, color=ORANGE, height=0.5, edgecolor="white", linewidth=2)
    if hi_k: ax.barh(i, hi - base, left=base, color=BLUE, height=0.5, edgecolor="white", linewidth=2)
    ax.text(lo - 12, i, f"{lo:.0f}", ha="right", va="center", fontsize=8.5, color=INK)
    if hi_k: ax.text(hi + 12, i, f"{hi:.0f}", ha="left", va="center", fontsize=8.5, color=INK)
ax.axvline(base, color=INK, lw=1); ax.text(base + 8, 3.42, f"Basis {base:.0f} T€", ha="left", va="center", fontsize=8.5, color=INK)
ax.set_yticks(range(len(labels)), labels); ax.set_ylim(3.7, -0.5); ax.set_xlim(150, 1150)
ax.set_xlabel("ARR Ende 2029 (T€), Szenario „realistisch, finanziert“")
ax.set_title("Was das Ergebnis am stärksten bewegt", loc="left", fontsize=10, color=INK)
fig.tight_layout(); fig.savefig("out/fig/fig_sensitivity.png"); fig.savefig("out/fig/fig_sensitivity.pdf")
print("ok")
