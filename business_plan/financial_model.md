---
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


| | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---:|---:|---:|---:|---:|
| Umsatz gesamt (T€) | 61 | 218 | 423 | 655 | 937 |
| davon Abos (T€) | 14 | 125 | 303 | 534 | 816 |
| davon Piloten & Studien (T€) | 46 | 93 | 120 | 120 | 120 |
| ARR zum Jahresende (T€) | 58 | 199 | 430 | 690 | 1.025 |
| Abo-Kunden zum Jahresende | 3,0 | 10,6 | 21,4 | 33,8 | 48,7 |
| Ø ARR je Kunde (T€) | 19 | 19 | 20 | 20 | 21 |
| Bruttomarge | 86 % | 91 % | 93 % | 94 % | 95 % |
| Personalkosten (T€) | 45 | 102 | 173 | 265 | 364 |
| Sachkosten (T€) | 27 | 45 | 59 | 82 | 101 |
| Provisionen (T€) | 0 | 0 | 0 | 0 | 0 |
| Operatives Ergebnis (EBIT, T€) | −11 | 71 | 191 | 308 | 472 |
| Zuschüsse (EXIST inkl. Stipendien, T€) | 71 | 24 | 0 | 0 | 0 |
| Eigenkapital-Zufluss (T€) | 12,5 | 0 | 0 | 0 | 0 |
| Kassenbestand Jahresende (T€) | 73 | 167 | 359 | 666 | 1.138 |
| Köpfe (bezahlt) Jahresende | 0 | 2 | 3 | 4 | 5 |


## 3.2 Externe Finanzierung (Pre-Seed 900 T€ im Q1 2028, realistische Nachfrage)


| | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---:|---:|---:|---:|---:|
| Umsatz gesamt (T€) | 70 | 290 | 662 | 1.167 | 1.809 |
| davon Abos (T€) | 14 | 178 | 513 | 1.018 | 1.660 |
| davon Piloten & Studien (T€) | 56 | 112 | 149 | 149 | 149 |
| ARR zum Jahresende (T€) | 58 | 305 | 758 | 1.368 | 2.116 |
| Abo-Kunden zum Jahresende | 3,0 | 14,6 | 33,9 | 58,8 | 88,8 |
| Ø ARR je Kunde (T€) | 19 | 21 | 22 | 23 | 24 |
| Bruttomarge | 86 % | 91 % | 93 % | 95 % | 96 % |
| Personalkosten (T€) | 45 | 232 | 412 | 622 | 714 |
| Sachkosten (T€) | 27 | 104 | 175 | 227 | 280 |
| Provisionen (T€) | 0 | 20 | 36 | 49 | 60 |
| Operatives Ergebnis (EBIT, T€) | −2 | −66 | 39 | 269 | 755 |
| Zuschüsse (EXIST inkl. Stipendien, T€) | 71 | 24 | 0 | 0 | 0 |
| Eigenkapital-Zufluss (T€) | 12,5 | 900 | 0 | 0 | 0 |
| Kassenbestand Jahresende (T€) | 82 | 940 | 979 | 1.248 | 2.003 |
| Köpfe (bezahlt) Jahresende | 0 | 4 | 6 | 8 | 9 |


## 3.3 Stresstest: Finanzierung aufgenommen, aber Nachfrage nur konservativ


| | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---:|---:|---:|---:|---:|
| Umsatz gesamt (T€) | 45 | 128 | 240 | 357 | 496 |
| davon Abos (T€) | 8 | 72 | 157 | 274 | 413 |
| davon Piloten & Studien (T€) | 37 | 56 | 84 | 84 | 84 |
| ARR zum Jahresende (T€) | 34 | 118 | 219 | 372 | 528 |
| Abo-Kunden zum Jahresende | 2,0 | 6,6 | 12,3 | 18,8 | 26,1 |
| Ø ARR je Kunde (T€) | 17 | 18 | 18 | 20 | 20 |
| Bruttomarge | 84 % | 87 % | 87 % | 89 % | 91 % |
| Personalkosten (T€) | 45 | 232 | 412 | 622 | 714 |
| Sachkosten (T€) | 27 | 104 | 175 | 227 | 280 |
| Provisionen (T€) | 0 | 7 | 8 | 12 | 12 |
| Operatives Ergebnis (EBIT, T€) | −27 | −214 | −355 | −504 | −510 |
| Zuschüsse (EXIST inkl. Stipendien, T€) | 71 | 24 | 0 | 0 | 0 |
| Eigenkapital-Zufluss (T€) | 12,5 | 900 | 0 | 0 | 0 |
| Kassenbestand Jahresende (T€) | 57 | 767 | 412 | −92 | −601 |
| Köpfe (bezahlt) Jahresende | 0 | 4 | 6 | 8 | 9 |


**Lehre:** Wird nach Plan statt nach Nachfrage eingestellt, ist die Kasse 2030 leer. Deshalb gelten Einstellungsschwellen: die dritte Person ab 250 T€ ARR, die fünfte ab 600 T€, Vertriebsstellen erst bei einer Pilotkonversion von mindestens 40 %.

## 3.4 Stresstest: Bootstrapping mit konservativer Nachfrage


| | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---:|---:|---:|---:|---:|
| Umsatz gesamt (T€) | 45 | 128 | 240 | 357 | 496 |
| davon Abos (T€) | 8 | 72 | 157 | 274 | 413 |
| davon Piloten & Studien (T€) | 37 | 56 | 84 | 84 | 84 |
| ARR zum Jahresende (T€) | 34 | 118 | 219 | 372 | 528 |
| Abo-Kunden zum Jahresende | 2,0 | 6,6 | 12,3 | 18,8 | 26,1 |
| Ø ARR je Kunde (T€) | 17 | 18 | 18 | 20 | 20 |
| Bruttomarge | 84 % | 89 % | 91 % | 93 % | 93 % |
| Personalkosten (T€) | 45 | 102 | 173 | 265 | 364 |
| Sachkosten (T€) | 27 | 45 | 59 | 82 | 101 |
| Provisionen (T€) | 0 | 0 | 0 | 0 | 0 |
| Operatives Ergebnis (EBIT, T€) | −27 | −19 | 8 | 10 | 31 |
| Zuschüsse (EXIST inkl. Stipendien, T€) | 71 | 24 | 0 | 0 | 0 |
| Eigenkapital-Zufluss (T€) | 12,5 | 0 | 0 | 0 | 0 |
| Kassenbestand Jahresende (T€) | 57 | 62 | 71 | 81 | 112 |
| Köpfe (bezahlt) Jahresende | 0 | 2 | 3 | 4 | 5 |


**Lehre:** Ohne Fremdkapital bleibt das Unternehmen auch bei schwacher Nachfrage zahlungsfähig. Es bleibt dann aber ein sehr kleines Geschäft mit niedrigen Gründergehältern.

## 3.5 Finanziert mit optimistischer Nachfrage


| | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---:|---:|---:|---:|---:|
| Umsatz gesamt (T€) | 106 | 471 | 1.108 | 2.224 | 3.790 |
| davon Abos (T€) | 23 | 303 | 903 | 1.869 | 3.185 |
| davon Piloten & Studien (T€) | 84 | 168 | 205 | 205 | 205 |
| ARR zum Jahresende (T€) | 91 | 524 | 1.335 | 2.686 | 4.487 |
| Abo-Kunden zum Jahresende | 5,0 | 24,5 | 59,0 | 108,1 | 169,3 |
| Ø ARR je Kunde (T€) | 18 | 21 | 23 | 23 | 24 |
| Bruttomarge | 88 % | 93 % | 95 % | 96 % | 97 % |
| Personalkosten (T€) | 45 | 232 | 412 | 622 | 714 |
| Sachkosten (T€) | 27 | 104 | 175 | 227 | 280 |
| Provisionen (T€) | 0 | 35 | 65 | 108 | 144 |
| Operatives Ergebnis (EBIT, T€) | 34 | 101 | 456 | 1.267 | 2.652 |
| Zuschüsse (EXIST inkl. Stipendien, T€) | 71 | 24 | 0 | 0 | 0 |
| Eigenkapital-Zufluss (T€) | 12,5 | 900 | 0 | 0 | 0 |
| Kassenbestand Jahresende (T€) | 118 | 1.142 | 1.599 | 2.866 | 5.518 |
| Köpfe (bezahlt) Jahresende | 0 | 4 | 6 | 8 | 9 |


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

| Annahme geändert | ARR Ende 2029 (T€) | Kasse Ende 2029 (T€) | Tiefster Kassenstand 2027–2029 (T€) |
|---|---:|---:|---:|
| **Basis** | **758** | **979** | **82** |
| Neukunden −30 % | 531 | 785 | 78 |
| Neukunden +30 % | 986 | 1174 | 86 |
| Abo-Preise −20 % | 606 | 850 | 79 |
| Abo-Preise +20 % | 910 | 1109 | 85 |
| Churn 25 % statt 12 % | 713 | 930 | 82 |
| Churn 6 % | 780 | 1003 | 82 |
| Vertrieb 1 Jahr verzögert | 305 | 436 | 49 |
| Gehälter +20 % | 758 | 854 | 82 |

## 5.2 Bootstrapping

| Annahme geändert | ARR Ende 2029 (T€) | Kasse Ende 2029 (T€) | Tiefster Kassenstand 2027–2029 (T€) |
|---|---:|---:|---:|
| **Basis** | **430** | **359** | **73** |
| Neukunden −30 % | 301 | 226 | 68 |
| Neukunden +30 % | 559 | 491 | 77 |
| Abo-Preise −20 % | 344 | 270 | 70 |
| Abo-Preise +20 % | 516 | 447 | 76 |
| Churn 25 % statt 12 % | 398 | 320 | 73 |
| Churn 6 % | 445 | 377 | 73 |
| Vertrieb 1 Jahr verzögert | 199 | 13 | 9 |
| Gehälter +20 % | 430 | 307 | 73 |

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


| Segment | Anzahl | Quelle | ACV (EUR) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| Top-2.000 F&E-Investoren weltweit | 2.000 | EU Scoreboard 2025 | 40.000 | 80,0 |
| Weitere F&E-intensive Mittelständler weltweit | 5.000 | Annahme | 12.000 | 60,0 |
| Universitäten (Leiden Ranking Open Edition) | 3.049 | CWTS 2025/26 | 12.000 | 36,6 |
| Außeruniversitäre Forschungseinrichtungen | 1.500 | Annahme | 10.000 | 15,0 |
| Forschungsförderer und Ministerien | 400 | Annahme | 25.000 | 10,0 |
| Wissenschaftsverlage mit relevantem Portfolio | 300 | Annahme | 20.000 | 6,0 |
| Deep-Tech-Investoren | 600 | Annahme | 15.000 | 9,0 |


## 9.2 SAM


| Segment | Anzahl | Quelle | ACV (EUR) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| Top-F&E-Investoren EU/USA/UK mit physikalisch-technischer Basis (45 % von 1.066) | 480 | Scoreboard 2024 + Annahme | 40.000 | 19,2 |
| Hightech-Mittelstand EU/Nordamerika mit Scouting-Funktion | 2.000 | Annahme | 12.000 | 24,0 |
| Universitäten EU/Nordamerika (35 % von 3.049) | 1.067 | Annahme | 12.000 | 12,8 |
| Forschungsinstitute EU/Nordamerika | 600 | Annahme | 10.000 | 6,0 |


## 9.3 Einstiegsmarkt


| Segment | Anzahl | Quelle | ACV (EUR) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| DACH-Hightech mit physik-/mathematiknaher Technologie und Scouting-Team | 300 | Annahme | 24.000 | 7,2 |
| Anwendungsorientierte Forschungsinstitute DACH | 150 | Annahme | 9.600 | 1,4 |
