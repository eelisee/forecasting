"""Erzeugt financial_model.md aus out/fin_tables.md (fin_model.py) und out/sensitivity.json (sens.py)."""
import json
S, cur = {}, None
for line in open("out/fin_tables.md").read().splitlines(keepends=True):
    if line.startswith("### "):
        cur = line[4:].strip(); S[cur] = ""
    elif cur:
        S[cur] += line
sens = json.load(open("out/sensitivity.json"))
def sens_table(mode):
    d = sens[mode]; b = d["base"]
    rows = "| Annahme geändert | ARR Ende 2029 (T€) | Kasse Ende 2029 (T€) | Tiefster Kassenstand 2027–2029 (T€) |\n|---|---:|---:|---:|\n"
    rows += f"| **Basis** | **{b[0]/1e3:.0f}** | **{b[1]/1e3:.0f}** | **{b[2]/1e3:.0f}** |\n"
    for k, v in d.items():
        if k == "base": continue
        rows += f"| {k} | {v[0]/1e3:.0f} | {v[1]/1e3:.0f} | {v[2]/1e3:.0f} |\n"
    return rows.replace("-30 %", "−30 %").replace("-20 %", "−20 %")
md = f'''---
title: "Transfer-Radar – Finanzmodell"
date: "Arbeitsfassung 1.0 – 24. November 2026"
lang: de-DE
---

# 1. Zweck und Grundsätze

Dieses Dokument legt alle Annahmen und Ergebnisse der Finanzplanung offen. Gerechnet wird mit `analysis/fin_model.py` (Szenarien, GuV, Kasse, Marktgrößen) und `analysis/sens.py` (Sensitivitäten). Wer eine Annahme ändern will, ändert sie im Skript und erzeugt die Tabellen neu.

- **Alle Beträge** sind netto in Euro, Jahreswerte 2027–2031, in Tausend Euro (T€), sofern nicht anders angegeben.
- **Kennzeichnung:** **[F]** belegt, **[S]** berechnet, **[H]** Annahme oder Hypothese. Fast alle Treiber der Umsatzplanung sind **[H]**. Das Modell zeigt Konsequenzen von Annahmen; es sagt nichts voraus.
- **Keine Scheingenauigkeit:** Ausgewiesen werden ganze Tausender. Die Kundenzahlen sind rechnerische Mittelwerte (z. B. 10,6 Kunden) und keine Zusage.

# 2. Annahmenregister

## 2.1 Preise (netto) **[H]**

| Produkt | Preis | Herleitung |
|---|---:|---|
| Radar-Pilot (3 Monate, einmalig) | 9.500 € | Unter der Direktauftragsgrenze von 15.000 € für Zuwendungsempfänger **[F]**; anrechenbar auf die Lizenz |
| Institutslizenz (pro Jahr) | 9.600 € | Bruchteil öffentlicher Research-Intelligence-Verträge (41.000–128.000 £ **[F]**) |
| Team-Lizenz (pro Jahr) | 24.000 € | Rund 15 % der Sichtungskosten eines Zwei-Personen-Scouting-Teams (Businessplan 8.2) |
| Enterprise (pro Jahr) | 48.000 € | Mehrere Bereiche, Feed oder API, Erweiterungen |
| Studie (Durchschnitt) | 18.000 € | Unterer Bereich bibliometrischer Auftragsstudien |

Vereinfachung: Im Modell kosten alle Piloten 9.500 €. Werden die ersten beiden Designpartner-Piloten zu 4.500 € verkauft (Businessplan 11.4), sinkt der Umsatz 2027 um 10 T€.

## 2.2 Neukunden pro Jahr (Abo) und Kündigungen **[H]**

| Szenario | Team-Lizenzen 2027–2031 | Institutslizenzen | Enterprise | Piloten | Studien | Kündigungen pro Jahr |
|---|---|---|---|---|---|---:|
| Konservativ | 1, 3, 4, 5, 6 | 1, 2, 3, 3, 4 | 0, 0, 0, 1, 1 | 2, 4, 5, 5, 5 | 1, 1, 2, 2, 2 | 20 % |
| Realistisch (finanziert) | 2, 7, 12, 16, 20 | 1, 4, 6, 8, 10 | 0, 1, 3, 5, 7 | 4, 8, 10, 10, 10 | 1, 2, 3, 3, 3 | 12 % |
| Optimistisch (finanziert) | 3, 12, 22, 32, 40 | 2, 6, 10, 14, 18 | 0, 2, 5, 9, 14 | 5, 12, 14, 14, 14 | 2, 3, 4, 4, 4 | 10 % |
| Bootstrapping | 2, 5, 7, 9, 11 | 1, 3, 4, 5, 6 | 0, 0, 1, 1, 2 | 3, 6, 7, 7, 7 | 1, 2, 3, 3, 3 | 12 % |

Zusätzlich gibt es im optimistischen Szenario Partnerumsätze über Plattform-Feeds: 150 T€ (2030) und 400 T€ (2031).

**Erlösrealisierung:** Neue Abo-Kunden zählen im Abschlussjahr zur Hälfte, 2027 zu einem Viertel, weil Abschlüsse erst nach der 90-Tage-Validierung und den Piloten möglich sind. Bestandskunden zählen voll, abzüglich Kündigungen.

**Plausibilitätsprüfung des Vertriebstrichters (realistisch, 2028)** **[S]**:

- **Ziel:** 12 neue Abo-Kunden.
- **Pilotweg:** Bei 50 % Pilotkonversion bringen 8 Piloten 4 Kunden.
- **Direktweg:** Die übrigen 8 Kunden kommen direkt, über Institute oder über Studien.
- **Vorlauf:** Dafür sind rund 30–40 qualifizierte Gelegenheiten und rund 120 Erstgespräche im Jahr nötig. Das ist mit einer Gründungsperson im Vertrieb und einer Business-Development-Stelle ab Mitte 2028 machbar, aber ambitioniert.

## 2.3 Personal **[H]**

Arbeitgeberkosten: +21 % auf das Bruttogehalt.

| Rolle | Bootstrapping | Finanziert |
|---|---|---|
| Gründungsperson A (Daten/ML, Technik) | Jan.–Mär. 2027 unbezahlt; Apr. 2027 – Mär. 2028 EXIST (2.500 € pro Monat); ab Apr. 2028 48.000 €, ab 2029 54.000 € | wie Bootstrapping bis Mär. 2028; ab Apr. 2028 60.000 € |
| Gründungsperson B (Vertrieb/Produkt) | wie A | wie A |
| Data Engineer | ab Jul. 2029, 70.000 € | ab Apr. 2028, 72.000 € |
| Business Development DACH | — | ab Jul. 2028, 70.000 € + 8 % Provision auf neuen ARR |
| Full-Stack-Entwicklung | ab Jan. 2031, 68.000 € | ab Apr. 2029, 68.000 € |
| Analyst/in Customer Success | ab Apr. 2030, 55.000 € | ab Jul. 2029, 55.000 € |
| ML Engineer | — | ab Jan. 2030, 75.000 € |
| Account Executive | — | ab Apr. 2030, 72.000 € |
| Analyst/in Research | — | ab Jan. 2031, 58.000 € |

**EXIST** **[F]**: Stipendium 2.500 € pro Monat für Personen mit Hochschulabschluss, Sachausgaben bis 30.000 € für Teams, Coaching 5.000 €, Laufzeit 12 Monate (Quelle 30 im Businessplan). Im Modell wird ein Start im April 2027 angenommen; der Antrag läuft über die Hochschule, die Bewilligung ist nicht sicher **[H]**. Die Stipendien fließen an die Personen, nicht an die GmbH. Sie werden im Modell **als Personalkosten und als Zuschuss** gebucht, damit das operative Ergebnis die Gründerzeit zeigt (kassenneutral).

## 2.4 Sachkosten (T€ pro Jahr) **[H]**

| Posten | Bootstrapping 2027–2031 | Finanziert 2027–2031 | Bemerkung |
|---|---|---|---|
| Infrastruktur und Daten | 4, 8, 12, 16, 20 | 4, 12, 25, 32, 40 | Gemessen: Daten unter 0,001 € je Arbeit **[F]**; VM 150–250 € pro Monat; finanziert ab 2029 inkl. OpenAlex Member+ (10.000 US-$) |
| Software und Tools | 3, 5, 7, 9, 11 | 3, 8, 12, 16, 20 | Repository, E-Mail, CRM, Monitoring, Buchhaltung |
| Marketing, Vertrieb, Reisen | 8, 15, 20, 26, 32 | 8, 40, 70, 95, 120 | Messen, Reisen zu Piloten, Website, Inhalte |
| Recht, Steuer, Verwaltung, Versicherung | 12, 14, 16, 18, 20 | 12, 25, 35, 40, 45 | 2027 inkl. Gründung, AGB, AV-Vertrag, TDM- und DSGVO-Gutachten; finanziert inkl. Beteiligungsverträgen und ISO-27001-Vorbereitung |
| Büro | 0, 3, 4, 8, 10 | 0, 9, 18, 24, 30 | 2027 Gründerzentrum oder Hochschule |
| Externe Leistungen | 0, 0, 0, 5, 8 | 0, 10, 15, 20, 25 | Design, Sicherheitsprüfung |

**Herstellkosten (für die Bruttomarge):** 70 % der Infrastruktur- und Datenkosten, 10 % der Pilot- und Studienumsätze (Reisen, externe Daten) und 2 % des Umsatzes für Zahlungsverkehr und Tools.

## 2.5 Kapital **[H]**

- **Gründung als GmbH:** Stammkapital 25.000 €, davon 12.500 € bei Gründung eingezahlt.
- **Finanzierter Fall:** Pre-Seed 900.000 € im ersten Quartal 2028, nur nach G4 (Roadmap). Mögliche Investoren sind Business Angels, regionale Seed-Fonds und der HTGF; der HTGF investiert als Erstinvestor typischerweise 1–3 Mio. € **[F]** (Quelle 31 im Businessplan). Die Bewertung ist nicht Gegenstand dieses Modells.

# 3. Ergebnisse: Drei- und Fünf-Jahres-Planung

## 3.1 Bootstrapping (Nachfrage kapazitätsbegrenzt)

{S["Bootstrapping (Nachfrage kapazitätsbegrenzt)"]}
## 3.2 Externe Finanzierung (Pre-Seed 900 T€ im Q1 2028, realistische Nachfrage)

{S["Externe Finanzierung (Pre-Seed 900 T€ im Q1 2028, realistische Nachfrage)"]}
## 3.3 Stresstest: Finanzierung aufgenommen, aber Nachfrage nur konservativ

{S["Stresstest: externe Finanzierung, aber konservative Nachfrage"]}
**Lehre:** Wird nach Plan statt nach Nachfrage eingestellt, ist die Kasse 2030 leer. Deshalb gelten Einstellungsschwellen: die dritte Person ab 250 T€ ARR, die fünfte ab 600 T€, Vertriebsstellen erst bei einer Pilotkonversion von mindestens 40 %.

## 3.4 Stresstest: Bootstrapping mit konservativer Nachfrage

{S["Stresstest: Bootstrapping mit konservativer Nachfrage"]}
**Lehre:** Ohne Fremdkapital bleibt das Unternehmen auch bei schwacher Nachfrage zahlungsfähig. Es bleibt dann aber ein sehr kleines Geschäft mit niedrigen Gründergehältern.

## 3.5 Finanziert mit optimistischer Nachfrage

{S["Funded mit optimistischer Nachfrage"]}
Hinweis: In diesem Fall ist der Personalplan derselbe wie im realistischen Fall. Bei dieser Nachfrage müsste früher eingestellt werden; das Ergebnis ist daher zu günstig dargestellt.

# 4. Cash-Bedarf

| Fall | Tiefster Kassenstand zum Jahresende | Externer Finanzierungsbedarf |
|---|---:|---|
| Bootstrapping | +73 T€ (2027) | keiner, wenn EXIST bewilligt wird; sonst rund 45 T€ für den Lebensunterhalt 2027 plus Reserve |
| Bootstrapping, konservativ | +57 T€ | keiner |
| Finanziert, realistisch | +82 T€ (2027) | 900 T€ Pre-Seed decken bis zur Gewinnschwelle 2029 |
| Finanziert, aber konservative Nachfrage | −601 T€ (2031) | Anschlussfinanzierung oder Kostensenkung ab 2029 nötig |

**Unterjährig:** Der Kassentiefpunkt liegt im zweiten Quartal 2027 vor den ersten Pilotzahlungen. Er wird durch die Stammeinlage und die EXIST-Sachmittel gedeckt. Ein Gesellschafterdarlehen von 10–15 T€ als Reserve wird empfohlen **[S]**.

**Gewinnschwelle (operativ, ohne Zuschüsse)** **[S]**:

| Fall | Gewinnschwelle | Bedingung |
|---|---|---|
| Bootstrapping | 2028 | niedrige Gründergehälter |
| Finanziert, realistisch | 2029 | ARR ≈ 0,75 Mio. € |
| Finanziert, konservativ | nicht erreicht | — |

# 5. Sensitivitäten

## 5.1 Finanziert, realistisch

{sens_table("funded")}
## 5.2 Bootstrapping

{sens_table("bootstrap")}
**Lesart:**

1. **Der Zeitpunkt des Vertriebsstarts dominiert alles.** Ein Jahr Verzug senkt den ARR 2029 um mehr als die Hälfte und bringt die Bootstrapping-Kasse 2029 nahe null. Deshalb kommen die 90-Tage-Validierung und Concierge-Piloten vor dem Produktbau.
2. **Neukundenzahl und Preis** wirken ähnlich stark. Beide sind unbelegt; der Validierungsplan misst beide direkt.
3. **Kündigungen** sind über drei Jahre ein kleiner Hebel, für den Unternehmenswert aber zentral.
4. **Gehälter** verschieben die Kasse, nicht den ARR.

# 6. Unit Economics (vorläufig) **[H]**

| Kennzahl | Wert | Herleitung |
|---|---:|---|
| Ø ACV | 19–24 T€ | Mix aus Instituts-, Team- und Enterprise-Lizenzen |
| Bruttomarge Abo | > 90 % | Daten < 0,001 € je Arbeit; VM < 3.000 € pro Jahr für alle Kunden |
| Vertriebskosten je Neukunde (CAC) | 8–15 T€ | gründergeführter Vertrieb: rund 40–60 Stunden je Abschluss, Reisen, Pilot-Workshops |
| Amortisation der CAC | 5–9 Monate | CAC / (ACV × Bruttomarge / 12) |
| Kundenlebenswert (LTV) bei 12 % Kündigungen | ≈ 150–180 T€ | ACV × Bruttomarge / Kündigungsquote |
| LTV / CAC | > 10 | **Vorsicht:** Gründerzeit ist unterbewertet; der Wert wird mit echten Vertriebsdaten neu gerechnet |

# 7. Daten- und Betriebskosten im Detail **[S]**

Grundlage sind die gemessenen Werte aus dem Forschungsabruf (21./22.11.2026): 153.846 Anfragen für 42.000 Arbeiten, 15,38 US-$, also 3,66 Anfragen bzw. 0,00037 US-$ je Arbeit **[F]**.

| Posten | Volumen | Kosten |
|---|---|---|
| Erstbefüllung Kohorte (24 Monate Mathematik + Physik) | rund 440.000 Arbeiten | rund 160 US-$ |
| Kohorte 8 Jahre (falls nötig) | rund 1,7 Mio. Arbeiten | rund 620 US-$ |
| Monatliche Aktualisierung | rund 18.000 neue Arbeiten plus Zitationen | 20–40 US-$ pro Monat |
| Snapshot (statt API) | vollständige Datenbank | kostenlos, Rechenzeit |
| OpenAlex Member / Member+ | — | 5.000 / 10.000 US-$ pro Jahr **[F]** |
| VM und Backup | 1 Maschine | 2.000–3.300 € pro Jahr |

# 8. Was wahr sein muss, damit der realistische Fall eintritt

1. Mindestens drei bezahlte Piloten im Jahr 2027 und eine Pilotkonversion von mindestens 50 %.
2. Ein durchschnittlicher Vertragswert von mindestens 20 T€; Team-Lizenzen zu 24 T€ lassen sich verkaufen.
3. Weitere Herkunftsfelder ab 2028, damit der Markt über den deutschsprachigen Raum und Mathematik/Physik hinaus wächst.
4. Eine Kündigungsquote von höchstens 15 %, also ein dauerhafter Nutzen und kein Neuheitseffekt.
5. Ein vollständiges Gründungsteam mit Vertriebsstärke bis Mitte 2027.

Fällt einer dieser Punkte aus, gilt näherungsweise das konservative Szenario. Dann empfiehlt sich Bootstrapping ohne Fremdkapital oder eine Umpositionierung (Validierungsplan).

# 9. Marktgrößen (aus demselben Skript)

## 9.1 TAM

{S["Markt TAM: 216.6 Mio. EUR"]}
## 9.2 SAM

{S["Markt SAM: 62.0 Mio. EUR"]}
## 9.3 Einstiegsmarkt

{S["Markt Beachhead: 8.6 Mio. EUR"]}'''
md = md.replace("Mio. EUR", "Mio. €")
open("financial_model.md", "w").write(md)
print(len(md.split()))
