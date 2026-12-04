# Analyseinventar (Stand 23. November 2026)

Für jede Analyse ist angegeben, ob sie vor diesem Abschluss existierte, neu ausgeführt wurde oder fehlt. Grundlage sind die Dateien im Projekt, nicht frühere Zusammenfassungen.

## Bereits vorhanden (vor dem 22. November)

| Analyse | Daten | Ort | Verwendbar für den Report? |
|---|---|---|---|
| Modellbeschreibung (implementierter Stand) | Code | `docs/reports/current_model_explained.pdf` | ja, Grundlage für Abschnitt 4 |
| Ausführliche Modellerklärung (Spezifikation, 42 Seiten, Stand 17. Nov.) | — | `docs/model_explained.pdf` | nur ergänzend; beschreibt auch nicht umgesetzte Teile (z. B. LightGBM, Embeddings, Distillation) |
| Entwicklungsdiagnosen und Dry-Run-Vorhersagen | Dry Run, 320 Papers | `docs/phase4/`, `docs/reports/dryrun_predictions/` | nur als Entwicklungsbefund; keine Evidenz |
| Coverage-Audit (ausgeführt am 21. Nov., USD 0,0331) | OpenAlex-Stichproben | `data/audit/executed/report.md` | ja (Datenqualität, Entscheidung D1) |
| Live-Tests (2 Papers, USD 0,0601) | — | `docs/reports/live_test*_bericht.pdf` | nur technisch |
| Harvest S1 (vollständig, 21.–22. Nov., USD 15,3845) | 42.000 Papers | `data/university/`, `logs/harvest_20261121.log` | ja |

## Englische Fassung des Reports (23. Nov.)

`reports/final/project_report_en.pdf` (Quelle `project_report_en.tex`, `sections_en/`) ist die überarbeitete, ausführlichere und in sich geschlossene Fassung auf Englisch. Sie enthält zusätzlich Hintergrund und Begriffe, die vollständige Methode (Merkmale, Modelle, Kalibrierung, Metriken mit Formeln, gewählte Einstellungen), Abbildungen und ein Glossar. Tabellen werden mit `scripts/report_tables_en.py` (nach `tables_en/`), Abbildungen mit `scripts/report_figures_en.py` (nach `figures_en/`) direkt aus den Ergebnisdateien erzeugt. Die deutsche Fassung `project_report.pdf` bleibt unverändert.

## Für diesen Abschluss neu ausgeführt (abgeschlossen 22. Nov., 22:41 UTC)

| Analyse | Status | Ergebnisse |
|---|---|---|
| Beschreibung der Datengrundlage (Abdeckung, Umfang, Kosten) | ausgeführt (offline) | Report, Abschnitt 2; `reports/final/results/data_targets_by_field_year.csv` |
| `dfx verify` und Feature-Aufbau (`scripts/run_final_analysis.sh`, Mac) | ausgeführt: 52.644.909 Paare, 13 Feature-Teile | `data/university/`, `logs/final_*.log` |
| Kontakt h = 1 (C1) | abgeschlossen | `data/university/runs/eval_C1_20261122T171642Z/` |
| Bestätigte Ankunft h = 1 (A1) | abgeschlossen | `data/university/runs/eval_A1_20261122T183400Z/` |
| Kontakt h = 3 (C3) | abgeschlossen; Testjahr 2015 entfällt (keine Trainingsjahre) | `data/university/runs/eval_C3_20261122T194727Z/` |
| Bestätigte Ankunft h = 3 (A3) | abgeschlossen; Testjahr 2015 entfällt | `data/university/runs/eval_A3_20261122T203526Z/` |
| Ex-ante-Kanalzerlegung Kontakt und Ankunft h = 1 (B0 und acht M1-Varianten) | abgeschlossen | `eval_C1_exante_20261122T211732Z/`, `eval_A1_exante_20261122T220108Z/` |
| h = 5 (C5, A5) | ausgeführt, kein Testjahr auswertbar, keine Prognosen | `eval_C5_*`, `eval_A5_*` |
| Zusammenfassungen je Lauf: Ursprungsfeld (gleiche Schätzformel und gleicher Bootstrap), Zielfeld, Ränge der Ereignisse (`scripts/final_summaries.py`) | ausgeführt | `reports/final/results/<Lauf>/` |
| Kontakt h = 1 nach Ursprungsfeld, eigenständig nachgerechnet (`scripts/field_skill_c1.py`) | ausgeführt; stimmt mit `results/C1/pooled_by_origin_field.csv` und für beide Felder zusammen mit `pooled.csv` überein | `reports/final/results/C1_skill_by_origin_field.csv` |
| Gewichtete Ereignisraten je Ursprungsfeld (C1, A1) | ausgeführt (VM, gestreamt aus `predictions.parquet`) | Report, Abschnitt 4.8 |
| Verteilung der Kontakte und Ankünfte nach Abstand, nur Ereignisse bis 2022, gewichtet und ungewichtet | ausgeführt | `reports/final/results/events_by_distance_to2022.csv` |
| Je Testjahr: Skill, O/E, Kalibrierungssteigung, Top-3/Top-10 | ausgewertet aus `metrics.csv` (Punktschätzer) | Report, Abschnitte 4.6–4.7 |
| Reliabilitätsdiagramme | Daten liegen vor (`reliability.csv`), nicht grafisch ausgewertet | — |

**Hinweis zum versiegelten Zeitraum:** `reports/final/results/events_by_distance.csv` (aus `final_summaries.py`) zählt alle Ereignisse des Panels, auch Kontakte aus 2023–2026, also aus dem versiegelten Zeitraum. Die Datei wird im Report nicht verwendet. Die Evaluation selbst ist davon nicht betroffen, weil die Labels dort maskiert sind. Für den Report wurde stattdessen `events_by_distance_to2022.csv` erzeugt.

### Abdeckung der priorisierten Analysen

| Priorität | Stand |
|---|---|
| Modellgüte für beide primären Outcomes, nach Horizont und Feld | ausgeführt für h = 1 und h = 3; h = 5 nicht auswertbar |
| `pooled.csv` gegen `pooled_supported.csv` | für alle sechs Läufe ausgeführt (Abweichung ≤ 0,0014) |
| Stabilität, Kalibrierung, Ablation | für alle Läufe ausgeführt |
| Zeitliche Muster | Testjahre 2015–2018 (h = 3: 2016–2018) |
| Zielfeld- und Abstandsmuster | ausgeführt (Zielfelder ohne Intervalle) |
| Ex-ante-Variante (Kopplung bei der bestätigten Ankunft) | ausgeführt |
| RQ2, fünf Ebenen | keine Ebene ausführbar (nicht implementiert, Outcomes versiegelt) |
| D6-Flüsse | nicht ausführbar ohne neue OpenAlex-Anfragen |
| alter gegen neuen Klassifikator | nicht ausgeführt (Download nötig) |

## Nicht vorhanden bzw. nicht ausführbar

| Analyse | Grund |
|---|---|
| RQ2 (Ankunftspfade, fünf analytische Ebenen) | Nicht implementiert. Laut Spezifikation an versiegelte Outcomes ab 2023 und eine OSF-Registrierung gebunden (`unsealed: false`). Keine Ergebnisse; das wird im Report offen gesagt |
| Feldpaar-Flüsse (D6) | Nicht implementiert. Das freigegebene Design erfordert eine eigene OpenAlex-Erhebung; neue Anfragen waren für diesen Abschluss ausgeschlossen |
| Robustheitsprüfung alter gegen neuen OpenAlex-Klassifikator | Nicht ausgeführt. `dfx labels-v1` ist vorhanden, braucht aber den Download der eingefrorenen Label-Dateien (rund 740 MB je Teil) |
| Establishment-Outcome | nicht implementiert |
| Embeddings | nicht implementiert; der semantische Kanal nutzt TF-IDF |
| Horizont 5 Jahre | Auf den Entwicklungs-Testjahren 2015–2018 nicht auswertbar: Das Training bräuchte Ursprungsjahre bis 2011, das erste Ursprungsjahr ist 2012. Die Läufe C5 und A5 wurden ausgeführt und haben alle Testjahre übersprungen |
| Bestätigungsjahre 2019–2021 | Bis zum Modell-Freeze gesperrt (Entscheidung PD-1) |
| Prospektive Prognosen 2027–2028 | nicht durchgeführt |
