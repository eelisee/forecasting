"""Finanzmodell Transfer-Radar (Arbeitstitel). Alle Werte in EUR, Jahreswerte 2027-2031.
Alle Annahmen stehen in diesem Skript; die Markdown-Tabellen in financial_model.md werden daraus erzeugt.
Aufruf: python3 fin_model.py  -> out/fin_results.json, out/fin_tables.md
"""
import json
from pathlib import Path

YEARS = [2027, 2028, 2029, 2030, 2031]
EMP = 1.21  # Arbeitgeberanteil Sozialversicherung u. a. (Annahme 21 %)

PRICE = {  # Listenpreise netto (Annahme, siehe Pricing-Kapitel)
    "pilot": 9_500,        # 3-Monats-Pilot, einmalig
    "inst": 9_600,         # Institutslizenz pro Jahr
    "team": 24_000,        # Team-Abo pro Jahr
    "ent": 48_000,         # Enterprise pro Jahr
    "study": 18_000,       # Studie / Sonderanalyse, Durchschnitt
}

# Neue Abo-Kunden pro Jahr und Kündigungsquote (Logo-Churn) je Szenario
SCEN = {
    "konservativ": dict(new={"team": [1, 3, 4, 5, 6], "inst": [1, 2, 3, 3, 4], "ent": [0, 0, 0, 1, 1]},
                         pilots=[2, 4, 5, 5, 5], studies=[1, 1, 2, 2, 2], churn=0.20, partner=[0, 0, 0, 0, 0]),
    "realistisch": dict(new={"team": [2, 7, 12, 16, 20], "inst": [1, 4, 6, 8, 10], "ent": [0, 1, 3, 5, 7]},
                         pilots=[4, 8, 10, 10, 10], studies=[1, 2, 3, 3, 3], churn=0.12, partner=[0, 0, 0, 0, 0]),
    "optimistisch": dict(new={"team": [3, 12, 22, 32, 40], "inst": [2, 6, 10, 14, 18], "ent": [0, 2, 5, 9, 14]},
                          pilots=[5, 12, 14, 14, 14], studies=[2, 3, 4, 4, 4], churn=0.10,
                          partner=[0, 0, 0, 150_000, 400_000]),
    # Bootstrapping: gleiche Nachfrage-Logik, aber vertriebs- und kapazitätsbegrenzt
    "bootstrap": dict(new={"team": [2, 5, 7, 9, 11], "inst": [1, 3, 4, 5, 6], "ent": [0, 0, 1, 1, 2]},
                       pilots=[3, 6, 7, 7, 7], studies=[1, 2, 3, 3, 3], churn=0.12, partner=[0, 0, 0, 0, 0]),
}


def revenue(s):
    """Neue Kunden zählen im Abschlussjahr zur Hälfte (Abschluss im Jahresmittel)."""
    stock = {k: 0.0 for k in ("team", "inst", "ent")}
    rows = []
    for i, y in enumerate(YEARS):
        rec, arr_end, cust_end = 0.0, 0.0, 0.0
        for k in stock:
            retained = stock[k] * (1 - s["churn"])
            new = s["new"][k][i]
            f = 0.25 if i == 0 else 0.5   # 2027: Abschlüsse erst ab Q3/Q4 (nach 90-Tage-Validierung und Piloten)
            rec += PRICE[k] * (retained + f * new)
            stock[k] = retained + new
            arr_end += PRICE[k] * stock[k]
            cust_end += stock[k]
        pil = PRICE["pilot"] * s["pilots"][i]
        stu = PRICE["study"] * s["studies"][i]
        rows.append(dict(year=y, subs=rec, pilots=pil, studies=stu, partner=s["partner"][i],
                         revenue=rec + pil + stu + s["partner"][i], arr_end=arr_end + s["partner"][i],
                         customers_end=cust_end, new_customers=sum(s["new"][k][i] for k in s["new"]),
                         arpa=(arr_end / cust_end) if cust_end else 0.0))
    return rows


def staff(plan):
    """plan: Liste (Rolle, Jahresbrutto, Start-Jahr, Start-Monat 1-12). Ergibt Personalkosten je Jahr und FTE Jahresende."""
    cost = {y: 0.0 for y in YEARS}
    fte = {y: 0.0 for y in YEARS}
    for role, gross, y0, m0, *rest in plan:
        y1 = rest[0] if rest else 9999
        for y in YEARS:
            if y < y0 or y > y1:
                continue
            months = 12 if y > y0 else 13 - m0
            cost[y] += gross * months / 12 * EMP
            fte[y] += 1
    return cost, fte


# Personalpläne (Annahmen). Gründer: Jan-Mär 2027 unbezahlt, Apr 2027 - Mär 2028 EXIST-Stipendium (nicht in der GuV)
PLANS = {
    "bootstrap": [("Gründer/in A (Daten/ML, CEO/CTO)", 48_000, 2028, 4, 2028), ("Gründer/in A", 54_000, 2029, 1),
                  ("Gründer/in B (Vertrieb/Produkt)", 48_000, 2028, 4, 2028), ("Gründer/in B", 54_000, 2029, 1),
                  ("Data Engineer", 70_000, 2029, 7), ("Analyst/in Customer Success", 55_000, 2030, 4),
                  ("Full-Stack-Entwickler/in", 68_000, 2031, 1)],
    "funded": [("Gründer/in A (Daten/ML, CEO/CTO)", 60_000, 2028, 4), ("Gründer/in B (Vertrieb/Produkt)", 60_000, 2028, 4),
               ("Data Engineer", 72_000, 2028, 4), ("Business Development (DACH)", 70_000, 2028, 7),
               ("Full-Stack-Entwickler/in", 68_000, 2029, 4), ("Analyst/in Customer Success", 55_000, 2029, 7),
               ("ML Engineer", 75_000, 2030, 1), ("Account Executive", 72_000, 2030, 4),
               ("Analyst/in Research", 58_000, 2031, 1)],
}

OPEX = {  # Sachkosten je Jahr (Annahmen)
    "bootstrap": {"Infrastruktur & Daten": [4_000, 8_000, 12_000, 16_000, 20_000],
                  "Software & Tools": [3_000, 5_000, 7_000, 9_000, 11_000],
                  "Marketing, Vertrieb, Reisen": [8_000, 15_000, 20_000, 26_000, 32_000],
                  "Recht, Steuer, Verwaltung, Versicherung": [12_000, 14_000, 16_000, 18_000, 20_000],
                  "Büro": [0, 3_000, 4_000, 8_000, 10_000],
                  "Externe Leistungen": [0, 0, 0, 5_000, 8_000]},
    "funded": {"Infrastruktur & Daten": [4_000, 12_000, 25_000, 32_000, 40_000],
               "Software & Tools": [3_000, 8_000, 12_000, 16_000, 20_000],
               "Marketing, Vertrieb, Reisen": [8_000, 40_000, 70_000, 95_000, 120_000],
               "Recht, Steuer, Verwaltung, Versicherung": [12_000, 25_000, 35_000, 40_000, 45_000],
               "Büro": [0, 9_000, 18_000, 24_000, 30_000],
               "Externe Leistungen": [0, 10_000, 15_000, 20_000, 25_000]},
}
# EXIST: Sachmittel 30 k + Coaching 5 k (anteilig Apr 2027 - Mär 2028) und Stipendien 2 x 2.500 EUR/Monat.
# Die Stipendien fließen an die Gründer, nicht an die GmbH; sie werden hier zur Transparenz als Personalkosten
# UND als Zuschuss gebucht (kassenneutral), damit das operative Ergebnis die Gründerzeit nicht verschweigt.
EXIST_STIP = [2 * 2_500 * 9, 2 * 2_500 * 3, 0, 0, 0]
GRANTS = {m: [26_250 + EXIST_STIP[0], 8_750 + EXIST_STIP[1], 0, 0, 0] for m in ("bootstrap", "funded")}
EQUITY = {"bootstrap": [12_500, 0, 0, 0, 0], "funded": [12_500, 900_000, 0, 0, 0]}   # Stammeinlage; Pre-Seed Q1 2028
VARIABLE_SALES = 0.08  # Provision auf neuen ARR (nur funded, ab Vertriebsstelle)


def pnl(mode, scen):
    rev = revenue(SCEN[scen])
    pers, fte = staff(PLANS[mode])
    out, cash, cum_min = [], 0.0, 0.0
    prev_arr = 0.0
    for i, r in enumerate(rev):
        y = r["year"]
        opex = sum(v[i] for v in OPEX[mode].values())
        var = VARIABLE_SALES * max(r["arr_end"] - prev_arr, 0) if (mode == "funded" and y >= 2028) else 0.0
        prev_arr = r["arr_end"]
        cogs = 0.7 * OPEX[mode]["Infrastruktur & Daten"][i] + 0.10 * (r["pilots"] + r["studies"]) + 0.02 * r["revenue"]
        gm = r["revenue"] - cogs
        total_cost = pers[y] + EXIST_STIP[i] + opex + var
        ebit = r["revenue"] - total_cost
        cashflow = ebit + GRANTS[mode][i] + EQUITY[mode][i]
        cash += cashflow
        cum_min = min(cum_min, cash)
        out.append(dict(year=y, revenue=r["revenue"], subs=r["subs"], services=r["pilots"] + r["studies"],
                        arr_end=r["arr_end"], customers_end=r["customers_end"], arpa=r["arpa"],
                        cogs=cogs, gross_margin=gm / r["revenue"] if r["revenue"] else 0.0,
                        personnel=pers[y] + EXIST_STIP[i], opex=opex, variable=var, total_cost=total_cost + 0.0,
                        ebit=ebit, grants=GRANTS[mode][i], equity=EQUITY[mode][i], cash_end=cash, fte_end=fte[y]))
    return out


def fmt(x, unit="k"):
    if unit == "k":
        return f"{x/1000:,.0f}".replace(",", ".")
    return f"{x:,.0f}".replace(",", ".")


def table(rows, cols, years=3):
    head = "| | " + " | ".join(str(r["year"]) for r in rows[:years]) + " |\n|---|" + "---:|" * years + "\n"
    body = ""
    for label, key, kind in cols:
        vals = []
        for r in rows[:years]:
            v = r[key]
            if kind == "pct":
                t = f"{v*100:.0f} %"
            elif kind == "n":
                t = f"{v:.0f}"
            elif kind == "f":
                t = f"{v:.1f}".replace(".", ",")
            elif key == "equity" and v % 1000:
                t = f"{v/1000:.1f}".replace(".", ",")
            else:
                t = fmt(v)
            vals.append(t.replace("-", "−") if t.startswith("-") else t)
        body += f"| {label} | " + " | ".join(vals) + " |\n"
    return head + body


MARKET = {  # (Anzahl Organisationen, Quelle/Annahme, ACV EUR)
    "TAM": [("Top-2.000 F&E-Investoren weltweit", 2000, "EU Scoreboard 2025", 40_000),
            ("Weitere F&E-intensive Mittelständler weltweit", 5000, "Annahme", 12_000),
            ("Universitäten (Leiden Ranking Open Edition)", 3049, "CWTS 2025/26", 12_000),
            ("Außeruniversitäre Forschungseinrichtungen", 1500, "Annahme", 10_000),
            ("Forschungsförderer und Ministerien", 400, "Annahme", 25_000),
            ("Wissenschaftsverlage mit relevantem Portfolio", 300, "Annahme", 20_000),
            ("Deep-Tech-Investoren", 600, "Annahme", 15_000)],
    "SAM": [("Top-F&E-Investoren EU/USA/UK mit physikalisch-technischer Basis (45 % von 1.066)", 480, "Scoreboard 2024 + Annahme", 40_000),
            ("Hightech-Mittelstand EU/Nordamerika mit Scouting-Funktion", 2000, "Annahme", 12_000),
            ("Universitäten EU/Nordamerika (35 % von 3.049)", 1067, "Annahme", 12_000),
            ("Forschungsinstitute EU/Nordamerika", 600, "Annahme", 10_000)],
    "Beachhead": [("DACH-Hightech mit physik-/mathematiknaher Technologie und Scouting-Team", 300, "Annahme", 24_000),
                  ("Anwendungsorientierte Forschungsinstitute DACH", 150, "Annahme", 9_600)],
}


def market():
    return {k: dict(rows=v, total=sum(n * acv for _, n, _, acv in v)) for k, v in MARKET.items()}


if __name__ == "__main__":
    res = {"scenarios": {s: revenue(SCEN[s]) for s in SCEN},
           "pnl": {"bootstrap": pnl("bootstrap", "bootstrap"), "funded": pnl("funded", "realistisch"),
                   "funded_konservativ": pnl("funded", "konservativ"), "bootstrap_konservativ": pnl("bootstrap", "konservativ"),
                   "funded_optimistisch": pnl("funded", "optimistisch")},
           "market": market(),
           "assumptions": {"price": PRICE, "emp": EMP, "scen": SCEN, "plans": PLANS, "opex": OPEX,
                           "grants": GRANTS, "equity": EQUITY}}
    Path("out").mkdir(exist_ok=True)
    Path("out/fin_results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    cols = [("Umsatz gesamt (T€)", "revenue", "k"), ("davon Abos (T€)", "subs", "k"), ("davon Piloten & Studien (T€)", "services", "k"),
            ("ARR zum Jahresende (T€)", "arr_end", "k"), ("Abo-Kunden zum Jahresende", "customers_end", "f"),
            ("Ø ARR je Kunde (T€)", "arpa", "k"), ("Bruttomarge", "gross_margin", "pct"),
            ("Personalkosten (T€)", "personnel", "k"), ("Sachkosten (T€)", "opex", "k"), ("Provisionen (T€)", "variable", "k"),
            ("Operatives Ergebnis (EBIT, T€)", "ebit", "k"), ("Zuschüsse (EXIST inkl. Stipendien, T€)", "grants", "k"),
            ("Eigenkapital-Zufluss (T€)", "equity", "k"), ("Kassenbestand Jahresende (T€)", "cash_end", "k"),
            ("Köpfe (bezahlt) Jahresende", "fte_end", "n")]
    md = "### Bootstrapping (Nachfrage kapazitätsbegrenzt)\n\n" + table(res["pnl"]["bootstrap"], cols, 5)
    md += "\n### Externe Finanzierung (Pre-Seed 900 T€ im Q1 2028, realistische Nachfrage)\n\n" + table(res["pnl"]["funded"], cols, 5)
    md += "\n### Stresstest: externe Finanzierung, aber konservative Nachfrage\n\n" + table(res["pnl"]["funded_konservativ"], cols, 5)
    md += "\n### Stresstest: Bootstrapping mit konservativer Nachfrage\n\n" + table(res["pnl"]["bootstrap_konservativ"], cols, 5)
    md += "\n### Funded mit optimistischer Nachfrage\n\n" + table(res["pnl"]["funded_optimistisch"], cols, 5)
    scols = [("Neue Abo-Kunden", "new_customers", "n"), ("Abo-Kunden Jahresende", "customers_end", "f"),
             ("Umsatz (T€)", "revenue", "k"), ("ARR Jahresende (T€)", "arr_end", "k"), ("Ø ARR je Kunde (T€)", "arpa", "k")]
    for s in ("konservativ", "realistisch", "optimistisch"):
        md += f"\n### Szenario {s}: Umsatz 2027-2031\n\n" + table(res["scenarios"][s], scols, 5)
    mk = market()
    for k, v in mk.items():
        md += f"\n### Markt {k}: {v['total']/1e6:.1f} Mio. EUR\n\n| Segment | Anzahl | Quelle | ACV (EUR) | Volumen (Mio. EUR) |\n|---|---:|---|---:|---:|\n"
        for name, n, src, acv in v["rows"]:
            vol = f"{n * acv / 1e6:.1f}".replace(".", ",")
            md += f"| {name} | {fmt(n, 'n')} | {src} | {fmt(acv, 'n')} | {vol} |\n"
    Path("out/fin_tables.md").write_text(md)
    print(md)
    for k, v in res["pnl"].items():
        print(k, "min cash", min(r["cash_end"] for r in v), "cum EBIT 3y", sum(r["ebit"] for r in v[:3]))
