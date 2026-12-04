---
title: "Transfer-Radar – Executive Summary"
date: "Arbeitsfassung 1.0 – 24. November 2026"
lang: de-DE
---

**Kennzeichnung:** **[F]** belegt (eigenes Projekt oder Quelle im Businessplan), **[S]** berechnet aus offengelegten Annahmen, **[H]** Hypothese, die noch validiert werden muss.

## Die Idee in einem Satz

> **Transfer-Radar zeigt Technologie- und Forschungsteams, welche neuen Ergebnisse aus Mathematik und Physik in den nächsten 12 bis 36 Monaten in ihrem Anwendungsfeld ankommen werden – mit kalibrierten Wahrscheinlichkeiten, nachvollziehbaren Gründen und offengelegter Trefferquote.**

## Ausgangspunkt: was belegt ist

Das Forschungsprojekt sagt vorher, ob und wohin eine Arbeit aus Mathematik oder Physik in eines der 251 anderen OpenAlex-Subfelder wandert. Grundlage sind 42.000 Arbeiten (2004–2024), Abrufkosten 15,38 US-$, und eine zeitlich saubere Evaluation auf den Testjahren 2015–2018. **[F]**

- **Prognosegüte:** Das Hauptmodell senkt den Prognosefehler gegenüber typischen Feld-zu-Feld-Raten um 28 % beim Erstkontakt und um 50 % bei der bestätigten Ankunft. Mit Information, die schon bei Veröffentlichung feststeht, bleiben 21 % bzw. 28 %.
- **Rangfolge je Arbeit:** In 54–56 % der Fälle liegt ein tatsächlich erreichtes Zielgebiet unter den drei höchsten Prognosen, bei der bestätigten Ankunft in 84–87 %.
- **Radar-Sicht (neu für diesen Plan):** Je Zielgebiet nach Prognose sortiert, finden sich im obersten Prozent 44 % der Arbeiten, die im Folgejahr erstmals aus diesem Gebiet zitiert werden [42,5; 46,0]. Ein reiner Textabgleich findet 30 %, eine Sortierung nach Popularität 11 %. Unter den 500 bestplatzierten Arbeiten je Gebiet und Jahr hat jede 14. im Folgejahr einen solchen Kontakt, bei einer Basisrate von rund 1 zu 3.300; innerhalb von drei Jahren ist es etwa jede sechste. **[F, explorative Zusatzauswertung]**
- **Grenzen:**
  - nur Mathematik und Physik als Herkunft;
  - keine unberührte oder prospektive Bestätigung;
  - Zitation ist nur ein Stellvertreter für Relevanz;
  - eine Online-Prognose für beliebige neue Arbeiten ist noch nicht gebaut.

Das Modell sagt **nicht** voraus, welche Themen boomen, welche Arbeiten viel zitiert werden oder wo Durchbrüche entstehen.

## Problem und erste Zielgruppe

Technologie-Scouting-Teams in physik- und mathematiknahen Unternehmen (Photonik, Halbleiter, Quantentechnologie, Werkstoffe, Simulation) können den Strom von rund 18.000 neuen Mathematik- und Physikartikeln pro Monat **[S]** nicht auf Transfer ins eigene Feld prüfen. Bestehende Werkzeuge zeigen, was schon zitiert wurde (Bibliometrie), was ähnlich klingt (KI-Suche) oder welche Themencluster Momentum haben (Emerging Topics). Keines liefert eine kalibrierte Prognose, welche *einzelne* Arbeit wann in *welchem* Feld ankommt. **[F/H]**

**Erste Zielgruppe:** Scouting- und Vorentwicklungsteams im deutschsprachigen Raum. Anwendungsorientierte Forschungsinstitute dienen als Designpartner mit demselben Produkt. Verlage, Förderer, Hochschulen und Investoren folgen erst später. **[H]**

## Produkt und Geschäftsmodell

- **MVP:** Monatliches Radar je Zielgebiet (20–50 Arbeiten) mit Wahrscheinlichkeitsspanne, Vielfachem der Basisrate, drei Klartext-Signalen und Datenqualitätshinweisen. Dazu kommen ein Paper-Profil und eine Trefferbilanz. Weitergenutzt werden die bestehende Pipeline, die Merkmale, das erklärbare Modell M1 und die Kalibrierung. Neu gebaut werden die laufende Bewertung aller neuen Arbeiten, monatliche Stichtage und eine schlanke Web-Anwendung.
- **Preise [H]:**

  | Angebot | Preis (netto) |
  |---|---:|
  | Pilot, 3 Monate (anrechenbar) | 9.500 € |
  | Institutslizenz | 9.600 € pro Jahr |
  | Team-Lizenz | 24.000 € pro Jahr |
  | Enterprise | ab 48.000 € pro Jahr |

- **Bewusst nicht im MVP:** Manuskript-Upload, LLM-Chat, weitere Herkunftsfelder, API, Personenrankings.

## Wettbewerb

Es gibt reichlich Konkurrenz um Aufmerksamkeit und Budget, aber nach der Recherche kein Produkt mit dieser konkreten Prognoseleistung **[F/H]**:

- Elsevier SciVal (Topic Prominence) und Clarivate (Emerging Topics, Web of Science Research Intelligence) arbeiten auf Themenebene.
- Digital Science (Dimensions) ist überwiegend beschreibend.
- KI-Suchwerkzeuge (Elicit, Undermind) messen Ähnlichkeit.
- Scouting-Plattformen (ITONICS, Mergeflow, PatSnap) bieten Workflow.
- Scientifiq.ai (Duke) vergibt einen kommerziellen Potenzialscore ohne Zielgebiet.

Scouting-Plattformen sind eher Partner als Gegner: Das Radar kann als Datenfeed in sie einfließen.

## Markt und Finanzen [S]

- **Marktgröße (bottom-up):**
  - TAM 217 Mio. € pro Jahr;
  - SAM 62 Mio. € (Europa und Nordamerika, nach Erweiterung der Herkunftsfelder);
  - Einstiegsmarkt 8,6 Mio. € (deutschsprachiger Raum, Mathematik und Physik).
- **ARR Ende 2031:** konservativ 0,5 Mio. €, realistisch 2,1 Mio. €, optimistisch 4,5 Mio. €.
- **Bootstrapping:** Mit EXIST-Stipendium ist das Unternehmen ab 2028 operativ profitabel, bei bescheidenen Gründergehältern. Der ARR liegt Ende 2029 bei 0,43 Mio. €.
- **Pre-Seed (900 T€, Q1 2028, nur nach Validierung):** ARR Ende 2029 bei 0,76 Mio. €, Gewinnschwelle 2029. Bei nur konservativer Nachfrage ist die Kasse 2030 leer; deshalb gelten Einstellungen nur ab ARR-Schwellen.
- **Größter Hebel:** der Zeitpunkt des Vertriebsstarts. Ein Jahr Verzug senkt den ARR 2029 um mehr als die Hälfte.

## Größte Risiken

1. Das Stellvertreter-Problem („zitiert im Feld“ ≠ „relevant für uns“).
2. Fehlende Zahlungsbereitschaft.
3. Ein Gründungsteam ohne Vertriebsstärke.
4. Die Begrenzung auf zwei Herkunftsfelder.
5. Konflikte mit der Forschungsintegrität (versiegelte Outcomes ab 2023, Bestätigungsjahre).

Gegenmaßnahmen sind ein verblindeter Relevanztest, bezahlte Piloten, die Suche nach einer Mitgründungsperson, eine Feldererweiterung ab 2028 und eine klare Reihenfolge Forschung → Produkt.

## Empfehlung

**Gründen, aber stufenweise und mit harten Kriterien.** Realistisch ist ein profitables Spezialunternehmen mit 1–2 Mio. € ARR nach fünf Jahren und einer plausiblen Übernahmeperspektive durch Research-Intelligence- oder Scouting-Anbieter. Ein Venture-Fall ist es nur bei erfolgreicher Expansion auf alle Felder und Patente.

| Schritt | Wann | Ergebnis |
|---|---|---|
| 1. Universitätsprojekt abschließen; keine Produktarbeit davor | bis 16.12.2026 | Abgabe |
| 2. Forschung sichern: Freeze, OSF-Registrierung (RQ2, prospektive Prognosen 2027), Bestätigungslauf nach Freigabe, getrennte Produktdaten | Dez. 2026 – Jan. 2027 | Integrität und künftiger Leistungsnachweis |
| 3. Zeitmaschinen-Demo und Leistungsnachweis aus vorhandenen Daten | Jan. 2027 | Verkaufsmaterial, keine Abrufkosten |
| 4. 90-Tage-Validierung: 20 Interviews, 10 Demos, Blindtest, 3 bezahlte Piloten als Ziel | Jan. – März 2027 | Weiter / Umpositionieren / Stopp |
| 5. EXIST-Antrag, Mitgründungsperson mit Vertriebsstärke, Rechtsprüfung (TDM, DSGVO) | ab Jan. 2027 | Finanzierter Vollzeitstart, vollständiges Team |

**Bis zum pilotfähigen MVP** [S]:

- **Zeit:** rund sechs Monate, Ende Juni 2027.
- **Aufwand:** 26–30 Personenwochen.
- **Externe Kosten:** 20.000–35.000 €.
- **Lebensunterhalt:** im besten Fall über EXIST.
