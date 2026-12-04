"""LaTeX tables for the English final report (reports/final/tables_en/), generated from the result files in
reports/final/results/ so that every number in a table is copied, not typed. Usage: python3 scripts/report_tables_en.py <repo>"""
import csv, json, os, sys
ROOT = sys.argv[1] if len(sys.argv) > 1 else "."
RES = os.path.join(ROOT, "reports/final/results"); OUT = os.path.join(ROOT, "reports/final/tables_en")
os.makedirs(OUT, exist_ok=True)
MAIN = "m1[social+citation+semantic]"
RUNS = [("C1", "Contact, $h=1$"), ("C3", "Contact, $h=3$"), ("A1", "Arrival, $h=1$"), ("A3", "Arrival, $h=3$"),
        ("C1_exante", "Contact, $h=1$, ex ante"), ("A1_exante", "Arrival, $h=1$, ex ante")]
def rd(*p): return list(csv.DictReader(open(os.path.join(RES, *p))))
def f3(x): return f"{float(x):.3f}".replace("-", "$-$")
def ci(r, k="skill_vs_b0"): return f"{f3(r[k])} [{f3(r[k+'_lo'])}, {f3(r[k+'_hi'])}]"
def n(x): return f"{int(x):,}"
def pooled(tag, fn="pooled.csv"): return {r["model"]: r for r in rd(tag, fn) if r["forecast"] == "cal"}
def metrics(tag): return [r for r in rd(tag, "metrics.csv") if r["forecast"] == "cal"]
def w(name, s): open(os.path.join(OUT, name), "w").write(s)

# runs overview
lines = []
for tag, lab in RUNS:
    m = metrics(tag); b0 = [r for r in m if r["model"] == "b0_climatology"]
    yrs = sorted(int(r["test_origin"]) for r in b0); p = pooled(tag)
    lines.append(f"{lab} & {yrs[0]}--{yrs[-1]} & {n(list(p.values())[0]['papers'])} & {n(sum(int(r['rows']) for r in b0))} & {n(sum(int(r['events']) for r in b0))} & {len(p)}\\\\")
w("runs.tex", "\n".join(lines))

# main skill table
lines = []
for tag, lab in RUNS:
    p = pooled(tag)
    cells = [ci(p[m]) if m in p else "--" for m in ("b1_gravity", "m1[base]", MAIN, "m2_boosted")]
    vb1 = ci(p[MAIN], "skill_vs_b1") if p[MAIN].get("skill_vs_b1") not in (None, "") else "--"
    lines.append(f"{lab} & " + " & ".join(cells) + f" & {vb1}\\\\" + ("\\midrule" if tag == "A3" else ""))
w("main.tex", "\n".join(lines))

# M1 subsets
subs = [("m1[base]", "Base only"), ("m1[semantic]", "+ semantic"), ("m1[social]", "+ social"), ("m1[citation]", "+ citation"),
        ("m1[social+semantic]", "+ social + semantic"), ("m1[citation+semantic]", "+ citation + semantic"),
        ("m1[social+citation]", "+ social + citation"), (MAIN, "+ all three channels")]
P = {tag: pooled(tag) for tag, _ in RUNS}
w("subsets.tex", "\n".join(f"{lab} & " + " & ".join(f3(P[t][m]["skill_vs_b0"]) for t, _ in RUNS) + "\\\\" for m, lab in subs))

# ablation with intervals
lines = []
for tag, lab in RUNS:
    ab = {r["channel"]: r for r in rd(tag, "ablation.csv") if r["forecast"] == "cal"}
    for i, (c, cl) in enumerate((("social", "social"), ("citation", "citation"), ("semantic", "semantic"))):
        r = ab[c]
        lines.append(f"{lab if i == 0 else ''} & {cl} & {ci(r, 'first_in')} & {ci(r, 'last_in')} & {ci(r, 'shapley')}\\\\")
    lines.append(f" & all three & \\multicolumn{{3}}{{c}}{{{ci(ab['all three'], 'first_in')}}}\\\\" + ("\\midrule" if tag != "A1_exante" else ""))
w("ablation.tex", "\n".join(lines))

# per year
lines = []
for tag, lab in RUNS:
    m = metrics(tag); b0 = {r["test_origin"]: float(r["log_score"]) for r in m if r["model"] == "b0_climatology"}
    get = lambda mod, t: next((r for r in m if r["model"] == mod and r["test_origin"] == t), None)
    for i, t in enumerate(sorted(b0)):
        sk = lambda mod: f3(1 - float(get(mod, t)["log_score"]) / b0[t]) if get(mod, t) else "--"
        oe = lambda mod: f3(get(mod, t)["observed_over_expected"]) if get(mod, t) else "--"
        top = lambda mod: f3(get(mod, t)["top3_hit"]) if get(mod, t) else "--"
        e = get("b0_climatology", t)
        lines.append(f"{lab if i == 0 else ''} & {t} & {n(e['events'])} & {sk('b1_gravity')} & {sk('m1[base]')} & {sk(MAIN)} & {sk('m2_boosted')} & {oe(MAIN)} & {f3(get(MAIN, t)['calib_slope'])} & {top('b0_climatology')} & {top(MAIN)} & {top('m2_boosted')}\\\\")
    lines[-1] += "\\midrule" if tag != "A1_exante" else ""
w("years.tex", "\n".join(lines))

# by origin field
lines = []
for tag, lab in RUNS:
    rows = [r for r in rd(tag, "pooled_by_origin_field.csv") if r["forecast"] == "cal"]
    g = lambda f, mod: next((r for r in rows if r["origin_field"] == f and r["model"] == mod), None)
    cell = lambda f: " & ".join([f3(g(f, "b1_gravity")["skill_vs_b0"]) if g(f, "b1_gravity") else "--", f3(g(f, "m1[base]")["skill_vs_b0"]),
                                 ci(g(f, MAIN)), f3(g(f, "m2_boosted")["skill_vs_b0"]) if g(f, "m2_boosted") else "--"])
    lines.append(f"{lab} & {cell('26')} & {cell('31')}\\\\" + ("\\midrule" if tag == "A3" else ""))
w("fields.tex", "\n".join(lines))

# event ranks
lines = []
for tag, lab in RUNS:
    rr = {r["o_field"]: r for r in rd(tag, "main_m1_event_ranks.csv")}
    cell = lambda f: f"{n(rr[f]['events'])} & {100*int(rr[f]['top3'])/int(rr[f]['events']):.1f}\\% & {100*int(rr[f]['top10'])/int(rr[f]['events']):.1f}\\% & {float(rr[f]['median_rank']):.0f}"
    lines.append(f"{lab} & {cell('26')} & {cell('31')}\\\\")
w("ranks.tex", "\n".join(lines))

# primary vs supported (D10)
lines = []
for tag, lab in RUNS:
    p, s = pooled(tag), pooled(tag, "pooled_supported.csv"); o = json.load(open(os.path.join(RES, tag, "run.json")))["outside_support"]
    d = max(abs(float(p[m]["skill_vs_b0"]) - float(s[m]["skill_vs_b0"])) for m in p)
    m2 = (f"{f3(p['m2_boosted']['skill_vs_b0'])} / {f3(s['m2_boosted']['skill_vs_b0'])}" if "m2_boosted" in p else "--")
    lines.append(f"{lab} & {n(o['rows'])} & {100*o['rows']/o['of_rows']:.2f}\\% & {f3(p[MAIN]['skill_vs_b0'])} / {f3(s[MAIN]['skill_vs_b0'])} & {m2} & {d:.4f}\\\\")
w("support.tex", "\n".join(lines))

# calibration effect raw vs cal
lines = []
for tag, lab in RUNS:
    d = {(r["forecast"], r["model"]): r for r in rd(tag, "pooled.csv")}
    cells = []
    for mod in (MAIN, "m2_boosted"):
        cells.append(f"{f3(d[('raw', mod)]['skill_vs_b0'])} / {f3(d[('cal', mod)]['skill_vs_b0'])}" if ("cal", mod) in d else "--")
    lines.append(f"{lab} & " + " & ".join(cells) + "\\\\")
w("calib.tex", "\n".join(lines))

# selected settings
lines = []
for tag, lab in RUNS:
    m = metrics(tag); sets = {}
    for r in m:
        if r["model"] in ("b0_climatology", MAIN, "m2_boosted"):
            s = json.loads(r["settings"]); sets.setdefault(r["model"], []).append(s)
    kap = sorted({s["kappa"] for s in sets["b0_climatology"]}); C = sorted({s["C"] for s in sets[MAIN]})
    if "m2_boosted" in sets:
        lv = sorted({s["max_leaf_nodes"] for s in sets["m2_boosted"]}); l2 = sorted({s["l2_regularization"] for s in sets["m2_boosted"]})
        it = [s["max_iter"] for s in sets["m2_boosted"]]
        m2 = f"{', '.join(str(x) for x in lv)} & {', '.join(f'{x:g}' for x in l2)} & {min(it)}--{max(it)}"
    else: m2 = "-- & -- & --"
    lines.append(f"{lab} & {', '.join(f'{x:g}' for x in kap)} & {', '.join(f'{x:g}' for x in C)} & {m2}\\\\")
w("settings.tex", "\n".join(lines))
print("tables written to", OUT)
