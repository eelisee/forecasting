import copy, json
import fin_model as fm

def run(mode, scen, mod):
    S0, P0, PL0 = copy.deepcopy(fm.SCEN), copy.deepcopy(fm.PRICE), copy.deepcopy(fm.PLANS)
    try:
        mod()
        r = fm.pnl(mode, scen)
        return r[2]["arr_end"], r[2]["cash_end"], min(x["cash_end"] for x in r[:3])
    finally:
        fm.SCEN.clear(); fm.SCEN.update(S0); fm.PRICE.clear(); fm.PRICE.update(P0); fm.PLANS.clear(); fm.PLANS.update(PL0)

def scale_new(scen, f):
    def m():
        for k, v in fm.SCEN[scen]["new"].items():
            fm.SCEN[scen]["new"][k] = [x * f for x in v]
    return m
def price(f):
    def m():
        for k in ("inst", "team", "ent"): fm.PRICE[k] *= f
    return m
def churn(scen, c):
    def m(): fm.SCEN[scen]["churn"] = c
    return m
def delay(scen):
    def m():
        for k, v in fm.SCEN[scen]["new"].items(): fm.SCEN[scen]["new"][k] = [0] + v[:-1]
        fm.SCEN[scen]["pilots"] = [max(1, fm.SCEN[scen]["pilots"][0]//2)] + fm.SCEN[scen]["pilots"][:-1]
    return m
def salary(mode, f):
    def m(): fm.PLANS[mode] = [(r[0], r[1]*f, *r[2:]) for r in fm.PLANS[mode]]
    return m
out = {}
for mode, scen in (("bootstrap", "bootstrap"), ("funded", "realistisch")):
    base = run(mode, scen, lambda: None)
    cases = {"Neukunden -30 %": scale_new(scen, 0.7), "Neukunden +30 %": scale_new(scen, 1.3),
             "Abo-Preise -20 %": price(0.8), "Abo-Preise +20 %": price(1.2),
             "Churn 25 % statt 12 %": churn(scen, 0.25), "Churn 6 %": churn(scen, 0.06),
             "Vertrieb 1 Jahr verzögert": delay(scen), "Gehälter +20 %": salary("bootstrap" if mode=="bootstrap" else "funded", 1.2)}
    out[mode] = {"base": base, **{k: run(mode, scen, f) for k, f in cases.items()}}
json.dump(out, open("out/sensitivity.json", "w"), indent=1)
for mode, d in out.items():
    print(mode)
    for k, (arr, cash, mn) in d.items():
        print(f"  {k:28s} ARR2029 {arr/1e3:7.0f}  Cash2029 {cash/1e3:7.0f}  MinCash {mn/1e3:7.0f}")
