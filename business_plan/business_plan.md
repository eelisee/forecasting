---
title: "Transfer-Radar"
subtitle: "Businessplan und MVP-Strategie auf Basis des Forschungsprojekts „Forecasting the Interdisciplinary Diffusion of Scientific Ideas“"
date: "Arbeitsfassung 1.0 – 24. November 2026"
lang: de-DE
---

# Lesehinweise

Dieses Dokument ist die strategische Grundlage für eine mögliche Unternehmensgründung. Es richtet sich an mögliche Mitgründerinnen und Mitgründer, Pilotkunden, Partner und Investoren. „Transfer-Radar“ ist ein Arbeitstitel.

Jede wesentliche Aussage ist einer von drei Kategorien zugeordnet:

| Kennzeichen | Bedeutung | Beispiel |
|---|---|---|
| **[F] Fakt** | belegt durch das eigene Projekt (Dateipfad) oder eine externe Quelle (Quellenverzeichnis) | Skill von M1 für den Erstkontakt: 0,278 |
| **[S] Schätzung** | aus Fakten und offengelegten Annahmen berechnet, Rechenweg im Dokument oder Skript | Markt im DACH-Einstiegssegment: 8,6 Mio. € |
| **[H] Hypothese** | plausibel, aber unbelegt; muss validiert werden | Scouting-Teams zahlen 24.000 € pro Jahr |

Zahlen aus dem Forschungsprojekt stammen aus den Dateien im Projektordner (vor allem `reports/final/`, `docs/reports/current_model_explained.md`, `docs/decision_register.md`). Für diesen Plan wurde zusätzlich eine **explorative Zusatzauswertung** der bereits gespeicherten Testprognosen gerechnet (Abschnitt 1.4). Sie liest nur vorhandene Dateien, sendet keine Anfrage an OpenAlex, öffnet keine gesperrten Bestätigungsjahre und verändert nichts am Forschungsprojekt.

Begleitdokumente:

- `executive_summary.md`: Kurzfassung für Entscheider
- `mvp_roadmap.md`: Produkt- und Entwicklungsplan mit Aufwänden und Gates
- `financial_model.md`: alle Finanzannahmen, Tabellen und Szenarien (gerechnet mit `analysis/fin_model.py`)
- `validation_plan.md`: 90-Tage-Plan zur Markt- und Kundenvalidierung mit Entscheidungskriterien

# 0. Das Wichtigste auf einer Seite

**Die Ausgangsfrage** war, ob sich aus dem Forschungsprojekt ein Unternehmen machen lässt, das „die Zukunft der Wissenschaft vorhersagt“. In dieser Allgemeinheit lautet die Antwort Nein: Das Modell sagt nicht voraus, welche Themen boomen, welche Entdeckungen gelingen oder welche Arbeiten viel zitiert werden. Es beantwortet eine engere Frage, und die sehr gut:

> **Wird eine bestimmte Arbeit aus Mathematik oder Physik innerhalb von ein bis drei Jahren in einem bestimmten anderen Fachgebiet aufgegriffen – und in welchem?**

Für diese Frage ist das Modell rückblickend sauber getestet. **[F]**

- Es senkt den Prognosefehler gegenüber typischen Feld-zu-Feld-Raten um 28 % (Erstkontakt) bzw. 50 % (bestätigte Ankunft).
- Mit Information, die schon bei Veröffentlichung feststeht, bleiben 21 % bzw. 28 %.
- Die Wahrscheinlichkeiten sind über fast sechs Größenordnungen gut kalibriert.

Die für diesen Plan gerechnete Zusatzauswertung zeigt, dass sich daraus ein **Monitoring-Werkzeug** bauen lässt. Sortiert man für ein Zielgebiet alle Mathematik- und Physikarbeiten nach der Prognose, so liegen 44 % aller Arbeiten, die im Folgejahr erstmals aus diesem Gebiet zitiert werden, im obersten Prozent der Liste. Ein reiner Textabgleich findet 30 %, eine Sortierung nach Popularität 11 %. **[F, Zusatzauswertung]**

**Empfehlung.** Gründen, aber als spezialisierter B2B-Anbieter mit klarem Einstieg und harten Abbruchkriterien:

1. **Produkt:** Ein „Transfer-Radar“ meldet Technologie- und Forschungsteams monatlich, welche neuen Arbeiten aus Mathematik und Physik mit hoher Wahrscheinlichkeit in ihren Anwendungsfeldern ankommen. Jede Meldung trägt eine kalibrierte Wahrscheinlichkeit, eine Begründung und eine offengelegte Trefferquote.
2. **Erste Zielgruppe:** Technologie-Scouting- und Vorentwicklungsteams in physik- und mathematiknahen Hightech-Unternehmen im deutschsprachigen Raum (Photonik, Halbleiter, Quantentechnologie, Werkstoffe, Simulation). Anwendungsorientierte Forschungsinstitute dienen als Designpartner mit demselben Produkt.
3. **Geschäftsmodell:** Ein bezahlter dreimonatiger Pilot (9.500 €) geht in eine Jahreslizenz über (Team-Lizenz 24.000 €, Institutslizenz 9.600 €, Enterprise ab 48.000 €). Studien dienen nur als Türöffner. **[H]**
4. **Zeit und Geld bis zum pilotfähigen MVP:** etwa sechs Monate ab Januar 2027 mit rund 1,5 Vollzeitkräften (26 bis 30 Personenwochen). Externe Kosten liegen bei etwa 20.000 bis 35.000 €; der Lebensunterhalt kann über ein EXIST-Gründungsstipendium laufen. **[S]**
5. **Wirtschaftliches Potenzial:** Realistisch ist ein wiederkehrender Jahresumsatz von 1 bis 2 Mio. € nach fünf Jahren, im konservativen Fall 0,5 Mio. €. Das ist ein solides Nischengeschäft und ein plausibles Übernahmeziel, aber nach heutigem Stand kein klassischer Venture-Fall. **[S]**
6. **Die größte offene Frage** ist nicht technisch. Offen ist, ob „wird bald in Ihrem Feld zitiert“ für Scouting-Teams so relevant ist, dass sie dafür bezahlen. Das muss vor jeder größeren Investition in 90 Tagen mit echten Gesprächen, einer verblindeten Relevanzprüfung und bezahlten Piloten geprüft werden.
7. **Reihenfolge:** Das Universitätsprojekt (Abgabe 16. Dezember 2026) hat Vorrang. Die Produktarbeit beginnt danach und darf die Forschungsintegrität nicht gefährden, insbesondere nicht die versiegelten Outcomes ab 2023 und die gesperrten Bestätigungsjahre (Abschnitt 1.6).


# 1. Ausgangspunkt: Was das Forschungsprojekt tatsächlich kann

## 1.1 Das Projekt in einem Absatz

Das Projekt (Python-Paket `dfx`, Ordner `/Users/canis/forecasting-scientific-ideas`) prognostiziert für eine wissenschaftliche Arbeit *p*, ein Zielgebiet *g* und einen Prognosezeitpunkt *t* die Wahrscheinlichkeit, dass *p* innerhalb von *h* Jahren in *g* „ankommt“. Zielgebiete sind die übrigen 251 der 252 OpenAlex-Subfelder. Es gibt zwei Ergebnisgrößen **[F]**:

- **Kontakt:** die erste zulässige Zitation aus *g*. Selbstzitationen zählen nicht; das Thema des zitierenden Werks muss *g* mit einer Konfidenz von mindestens 0,9 tragen.
- **Bestätigte Ankunft:** zwei zitierende Werke aus *g* ohne gemeinsame Autoren.

Grundlage ist eine nach Zitationen geschichtete Zufallsstichprobe von 42.000 Artikeln aus Mathematik und Physik (2004–2024). Sie wurde im November 2026 für 15,38 US-$ aus OpenAlex erhoben (153.846 Anfragen) und ergibt 52,6 Mio. Paar-Zeilen mit 35 Merkmalen in acht Blöcken. Die Merkmale fassen drei „Kanäle“ zusammen: sozial (Vorgeschichte des Autorenteams), Zitationen (Referenzen und bisherige Zitationen) und semantisch (TF-IDF-Ähnlichkeit von Titel und Abstract). Das Hauptmodell M1 ist eine regularisierte logistische Regression mit Splines, deren Prognosen sich exakt auf die Kanäle aufteilen lassen. M2 ist ein Boosting-Modell zum Vergleich. Training, Validierung, Kalibrierung und Test laufen strikt zeitlich getrennt.

## 1.2 Statusmatrix: implementiert, untersucht, geplant, nur Idee

| Kategorie | Komponente | Beleg im Projekt |
|---|---|---|
| **1 Implementiert und getestet** | Abruf aus OpenAlex mit Cache, Kostenbuch, Ausgabengrenzen, Wiederaufnahme und Offline-Neuaufbau; real eingesetzt für 42.000 Artikel | `src/dfx/harvest.py`, `logs/harvest_20261121.log` |
| | Ereignisse, Risikomengen, 35 Merkmale, Basismodelle B0/B1, M1 mit acht Kanal-Varianten, M2, Kalibrierung, Bootstrap, Ablation, Ex-ante-Variante | `src/dfx/`, 87 Tests in `tests/` |
| | Vollständige Evaluation für Kontakt und Ankunft, Horizont 1 und 3 Jahre, Testjahre 2015–2018 | `reports/final/results/`, `project_report_en.pdf` |
| | Kennzeichnung von Prognosen außerhalb des Trainingsbereichs (D10) | `support_flags.parquet` je Lauf |
| | Prüfsummen, `dfx verify`, Herkunftsprotokoll, Backup-Skript | `docs/persistence.md` |
| **2 Untersucht, aber nicht produktisiert** | Rangfolge der Zielgebiete einer Arbeit (Top-3-Trefferquote 54–56 % beim Kontakt) | Report, Abschnitt Ranking |
| | Exakte Kanal-Zerlegung jeder Prognose als Begründung | `ChannelGLM.contributions` in `src/dfx/glm.py` |
| | Prognose nur mit Information bei Veröffentlichung (ex ante) | Läufe `C1_exante`, `A1_exante` |
| | Prognose für eine *bereits abgerufene* neue Arbeit (Entwicklungsskript) | `scripts/predict_new_papers.py` |
| | **Neu:** Rangfolge der Arbeiten je Zielgebiet („Radar-Sicht“) | Zusatzauswertung, Abschnitt 1.4 |
| **3 Geplant (spezifiziert, nicht gebaut)** | Günstige Online-Prognose für nicht abgerufene Arbeiten und Manuskripte (Kostenstufen T0–T3, destillierte „Studenten“-Modelle, Bundle, Feld-Atlas) | `docs/model_explained.pdf`, Abschnitt „How the whole prediction process will eventually work“ |
| | Feldpaar-Flüsse (D6), Klassifikator-Robustheit, Establishment-Outcome, Text-Embeddings | `analysis_inventory.md` |
| | RQ2: Ankunftspfade (sozial, Zitation, Venue, „kalt“) | versiegelt bis zur OSF-Registrierung |
| | Bestätigungsjahre 2019–2021 (einmalig nach Modell-Freeze) und prospektive Prognosen 2027–2028 | Entscheidung PD-1, Decisions-Log |
| | Informatik als drittes Herkunftsfeld | im Audit vorgesehen, mit D2 verworfen |
| **4 Nur Idee** | Vorhersage aufstrebender Themen oder Felder als Ganzes | nicht Gegenstand des Modells |
| | Vorhersage von Zitationshöhe, „Impact“ oder Durchbrüchen | nicht Gegenstand des Modells |
| | Verknüpfung mit Patenten oder Firmengründungen | keine Daten im Projekt |
| | Prognosen für alle Wissenschaftsfelder als Herkunft | nur Mathematik und Physik abgerufen |

**Konsequenz für die Produktplanung:** Belastbar sind heute die Kategorien 1 und 2, und nur für Arbeiten aus Mathematik und Physik. Alles in Kategorie 3 ist Entwicklungsarbeit mit eigenem Risiko. Kategorie 4 darf in keiner Verkaufsaussage auftauchen.

## 1.3 Belegte Prognosegüte (Forschungsbericht)

Alle Werte sind kalibriert, auf die Grundgesamtheit gewichtet und über die Testjahre 2015–2018 gepoolt, mit 95-%-Bootstrap-Intervall. „Skill“ bezeichnet die Verringerung des logarithmischen Prognosefehlers gegenüber der Klimatologie B0, also den typischen Raten je Feldpaar. **[F]** (`reports/final/executive_summary.md`)

| Lauf | B1 Größe & Popularität | M1 ohne Kanäle | M1 mit allen Kanälen | M2 Boosting |
|---|---:|---:|---:|---:|
| Kontakt, 1 Jahr | 0,027 | 0,120 | **0,278** [0,268; 0,286] | 0,313 |
| Kontakt, 3 Jahre | 0,021 | 0,127 | **0,285** [0,274; 0,294] | 0,324 |
| Bestätigte Ankunft, 1 Jahr | 0,065 | 0,177 | **0,499** [0,491; 0,508] | 0,530 |
| Kontakt, 1 Jahr, ex ante | – | 0,077 | **0,213** [0,207; 0,221] | – |
| Ankunft, 1 Jahr, ex ante | – | 0,095 | **0,280** [0,268; 0,290] | – |

Weitere belegte Eigenschaften **[F]**:

- **Rangfolge je Arbeit:** In 54–56 % der Fälle mit Kontakt liegt ein tatsächlich erreichtes Gebiet unter den drei höchsten Prognosen von M1. Bei der bestätigten Ankunft sind es 84–87 %. Die Klimatologie erreicht 26–30 %.
- **Kalibrierung:** Die Kalibrierungssteigungen liegen in den Einjahresläufen zwischen 0,948 und 0,997.
- **Schwäche Niveauverschiebung:** 2016 und beim Dreijahreshorizont 2017–2018 unterschätzen alle Modelle die Zahl der Ereignisse um 11–29 %. Die Rangfolge bleibt dabei erhalten.
- **Feldunterschiede:** Physik-Ziele sind leichter zu treffen (Median-Rang 3) als Mathematik-Ziele (Median-Rang 8). Kontakte der Mathematik in Sozial- und Wirtschaftswissenschaften werden um 20–37 % unterschätzt.
- **Größe und Popularität** sagen wenig über das *Wohin*. Das Gravitationsmodell ist beim Top-3-Ranking sogar schlechter als die Klimatologie.
- **Grenzen:** Es gibt keinen unberührten Holdout, weil die Testjahre im Probelauf sichtbar waren (PD-1). Prospektive Prognosen fehlen. Die Stichprobe ist nach der Zitationszahl von 2026 geschichtet.

## 1.4 Neue Zusatzauswertung: die „Radar-Sicht“

Der Forschungsbericht bewertet die Frage aus Sicht einer Arbeit: Wohin wandert *sie*? Ein Kunde, der ein Fachgebiet beobachtet, fragt umgekehrt: **Welche Arbeiten werden bald in *meinem* Gebiet ankommen?** Diese Sicht wurde bisher nicht ausgewertet. Für diesen Plan wurde sie aus den gespeicherten Testprognosen gerechnet (`analysis/radar.py`, `analysis/summ.py`, `analysis/boot2.py`; Ergebnisse in `analysis/radar_outputs/`).

**Methode.**

- **Datenbasis:** Für jedes Testjahr 2015–2018 und jedes der 251 Ziel-Subfelder werden alle Arbeiten, die dieses Gebiet noch nicht erreicht haben, nach ihrer kalibrierten Prognose sortiert.
- **Gewichtung:** Mit den Stichprobengewichten wird die Rangliste auf die Grundgesamtheit hochgerechnet. Das sind rund 1,68 Mio. Mathematik- und Physikarbeiten je Zielgebiet und Jahr, nämlich alle bis zu acht Jahre alten. **[S]**
- **Fangquote:** Gemessen wird, welcher Anteil der tatsächlichen Ereignisse im oberen 1 % bzw. 0,1 % der Liste lag.
- **Präzision:** Gemessen wird außerdem, welcher Anteil der 500 bestplatzierten Arbeiten je Gebiet und Jahr ein Ereignis hatte.
- **Unsicherheit:** 95-%-Intervalle aus 500 Paper-Bootstrap-Replikaten. Das ist eine Näherung mit festen Schwellen.

![Fangquote im obersten Prozent der Rangliste je Ziel-Subfeld; Kontakt innerhalb eines Jahres; Testjahre 2015–2018; gewichtet; 95-%-Intervalle aus 500 Paper-Bootstrap-Replikaten.](figures/fig_radar_capture.png)

| Ergebnisgröße und Modell | Fangquote Top 1 % | Fangquote Top 0,1 % | Präzision Top 500 je Gebiet und Jahr |
|---|---:|---:|---:|
| *Kontakt, 1 Jahr (Basisrate 0,031 %)* | | | |
| Klimatologie B0 | 5,8 % [5,3; 6,4] | 0,7 % | 0,2 % |
| Größe & Popularität B1 | 10,7 % [8,8; 12,6] | 2,8 % | 0,9 % |
| Nur Text + Basisvariablen | 30,0 % [28,2; 31,8] | 9,2 % | 4,1 % [3,4; 4,9] |
| **M1, alle Kanäle** | **44,2 % [42,5; 46,0]** | **15,7 %** | **7,4 % [6,5; 8,4]** |
| M2 Boosting | 49,1 % [47,3; 50,7] | 18,0 % | 8,3 % [7,4; 9,3] |
| *Kontakt, 1 Jahr, nur Information bei Veröffentlichung* | | | |
| Nur Text + Basisvariablen | 22,2 % [20,9; 23,6] | 5,4 % | 2,0 % |
| **M1, alle Kanäle** | **34,2 % [32,7; 35,7]** | **10,0 %** | **4,4 % [3,9; 5,1]** |
| *Kontakt, 3 Jahre* | | | |
| Nur Text + Basisvariablen | 28,3 % | 8,4 % | 10,7 % |
| **M1, alle Kanäle** | **40,4 % [38,6; 42,0]** | **13,2 %** | **17,8 % [15,4; 20,6]** |
| *Bestätigte Ankunft, 1 Jahr (Basisrate 0,017 %)* | | | |
| **M1, alle Kanäle** | **77,3 %** | **36,6 %** | **10,6 %** |
| M1, nur Information bei Veröffentlichung | 43,9 % | 14,7 % | 3,8 % |

Nach Zielfeld (Kontakt, 1 Jahr, M1, Fangquote Top 1 %; Punktschätzer ohne Intervalle) **[F, Zusatzauswertung]**:

| Zielfeld | Fangquote | Zielfeld | Fangquote |
|---|---:|---|---:|
| Medizin | 67 % | Informatik | 42 % |
| Sozialwissenschaften | 65 % | Mathematik (aus Physik) | 40 % |
| Wirtschaftswissenschaften | 59 % | Physik (aus Mathematik) | 35 % |
| Biochemie, Genetik, Molekularbiologie | 57 % | Ingenieurwissenschaften | 34 % |
| Chemie | 55 % | Materialwissenschaften | 34 % |

**Lesart für Kunden.** Eine Liste der 500 aussichtsreichsten Arbeiten pro Zielgebiet und Jahr umfasst etwa 40 Arbeiten pro Monat. Davon erhalten im Mittel rund drei innerhalb eines Jahres ihre erste Zitation aus diesem Gebiet. Innerhalb von drei Jahren ist es etwa jede sechste Arbeit. Bei zufälliger Auswahl wäre es eine von über 3.000. Ein reiner Textabgleich, wie ihn semantische Suchwerkzeuge liefern, findet unter sonst gleichen Bedingungen je nach Maß 32–45 % weniger. **[S]**

**Einschränkungen dieser Auswertung.**

- Sie ist explorativ und nicht vorregistriert.
- Sie nutzt die Entwicklungs-Testjahre, die im Probelauf sichtbar waren.
- Die Präzisionswerte sind Hochrechnungen aus einer Stichprobe von rund 16.000 Arbeiten je Testjahr.
- „Zitiert aus Gebiet *g*“ ist ein Stellvertreter für Relevanz und keine Relevanz an sich (Risiko R2).

Für Verkaufsaussagen sind deshalb die Bestätigungsjahre und die prospektiven Prognosen maßgeblich (Roadmap, Gate G0).

## 1.5 Was daraus für ein Produkt folgt

**Stärken, die ein Produkt tragen können:**

1. Eine präzise, messbare Frage mit einem klaren Ziel: dem *Wohin*.
2. Belegte Überlegenheit gegenüber den naheliegenden Alternativen Popularität und Textähnlichkeit. Die Kanäle verdoppeln etwa die Top-3-Trefferquote.
3. Kalibrierte Wahrscheinlichkeiten statt bloßer Scores.
4. Erklärbarkeit: Jede Prognose lässt sich exakt in Team-Vorgeschichte, Referenzen, Text und frühe Zitationen zerlegen.
5. Sehr günstige Daten. Der Abruf kostete 0,00037 US-$ pro Arbeit (3,66 Listenabfragen), und die Daten stehen unter CC0.
6. Eine reproduzierbare, getestete Pipeline mit 87 Tests, Kostenbuch und Offline-Modus.

**Schwächen, die ein Produkt begrenzen:**

1. Nur Mathematik und Physik als Herkunft.
2. Die Online-Prognose für nicht abgerufene Arbeiten fehlt. Für ein Radar müssen *alle* neuen Arbeiten der Herkunftsfelder laufend abgerufen und bewertet werden; das ist heute nicht gebaut.
3. Jährliche Prognosezeitpunkte statt laufender Aktualisierung.
4. Niveauverschiebungen werden nicht vorhergesehen.
5. Der Ergebnisbegriff „Zitation“ ist nur ein Stellvertreter für Übernahme.
6. Es fehlt eine unberührte oder prospektive Bestätigung.
7. Die Subfeld-Auflösung ist grob. „Electrical and Electronic Engineering“ ist für ein Scouting-Team zu breit und braucht einen zusätzlichen Themenfilter.

## 1.6 Konflikte zwischen Forschung und Produkt und wie man sie löst

Die Forschung hat Integritätsregeln, die ein Produkt nicht verletzen darf **[F]** (Decisions-Log, Decision Register):

| Regel aus der Forschung | Konflikt mit dem Produkt | Empfohlene Lösung |
|---|---|---|
| Zitationen ab 2023 sind für RQ2 versiegelt, bis die Studie auf OSF registriert ist | Ein Produkt braucht aktuelle Daten (2023–2026) für Training und Prognosen | **Erst RQ2 und die prospektiven Prognosen registrieren**, dann Produktdaten ab 2023 öffnen. Produkt und Forschung bekommen getrennte Datenordner und Protokolle |
| Bestätigungsjahre 2019–2021 werden einmalig nach dem Modell-Freeze geöffnet | Das Produktmodell soll alle Jahre zum Training nutzen | Reihenfolge Freeze → Bestätigungslauf (Forschung) → erst dann Neutraining des Produktmodells mit allen Jahren |
| Prospektive Prognosen 2027–2028 sollen veröffentlicht werden | — | **Chance:** Sie sind der glaubwürdigste Leistungsnachweis für Kunden („vorab hinterlegt, später geprüft“) |
| Standing Instructions: keine Anfragen und keine Ausgaben ohne Freigabe; Universitätsabgabe hat Vorrang | Produktentwicklung braucht neue Abrufe | Produktarbeit startet nach dem 16.12.2026; jede Abrufstufe wird wie bisher mit Plan, Kosten und Freigabe gestartet |
| Keine Rangfolge von Mechanismen, keine kausalen Aussagen | Marketing neigt zu „Das Modell weiß, warum …“ | Sprachregeln im Produkt: „Signale“ statt „Ursachen“, Kanalbeiträge als Prognosebeiträge (Abschnitt 9.5) |


# 2. Markt- und Problemverständnis

## 2.1 Vom interessanten Konzept zum bezahlten Problem

„Die Zukunft der Wissenschaft vorhersagen“ ist ein interessantes wissenschaftliches Konzept, aber kein Kaufanlass. Unternehmen und Institutionen kaufen keine Prognosen. Sie kaufen bessere oder schnellere **Entscheidungen**. Die Analyse beginnt deshalb bei den Entscheidungen, die mögliche Kunden regelmäßig treffen und bei denen das *Wohin* einer Forschungsarbeit eine Rolle spielt:

| Entscheidung | Wer trifft sie | Was heute fehlt |
|---|---|---|
| Welche neuen Ergebnisse aus der Grundlagenforschung müssen wir uns ansehen, bevor sie im eigenen Anwendungsfeld Standard werden? | Technologie-Scouts, Vorentwicklung, Corporate Research | Ein Filter, der aus rund 218.000 neuen Mathematik- und Physikartikeln pro Jahr **[F]** die wenigen herausfiltert, die gerade ins eigene Feld wandern |
| Mit welchen Arbeitsgruppen sollten wir kooperieren, und in welche Anwendungsfelder strahlt deren Arbeit aus? | Forschungsinstitute, Transferstellen, Industriekooperationen | Ein Blick nach vorn; heutige Werkzeuge zeigen nur, wo eine Arbeit *bereits* zitiert wurde |
| Welche Gebiete adressieren wir mit Sonderheften, Marketing oder neuen Zeitschriften? | Verlage, Fachgesellschaften | Eine Prognose der Leserschaft außerhalb der Kerndisziplin |
| Welche geförderten Bereiche bauen Brücken in andere Felder? | Forschungsförderer, Ministerien | Frühindikatoren statt Auswertungen mit fünf Jahren Verzug |
| Welche wissenschaftlichen Ergebnisse werden kommerziell relevant? | Deep-Tech-Investoren | Eine Verbindung von Fachgebietstransfer zu Märkten (fehlt im Modell) |

**Warum bestehende Lösungen nicht reichen.**

- **Bibliometrie und Zitationsdatenbanken** (SciVal, InCites, Dimensions) messen, was *bereits passiert* ist. Bis eine Arbeit in einem fremden Feld sichtbar zitiert wird, vergehen typischerweise ein bis drei Jahre.
- **Trend- und Themenindikatoren** (z. B. SciVal Topic Prominence, Clarivate Emerging Topics) arbeiten auf der Ebene von *Themenclustern* und messen Momentum, nicht den Transfer *einer Arbeit* in *ein bestimmtes* Zielgebiet. **[F]** (Quellen 7, 8)
- **KI-Suchwerkzeuge** (Elicit, Undermind, Consensus) finden, was zu einer Frage *passt*, also semantische Ähnlichkeit. In unserer Auswertung entspricht das am ehesten dem Modell „nur Text“. Es findet im obersten Prozent 30 % der künftigen Kontakte, das volle Modell 44 %. **[F, Zusatzauswertung]**
- **Manuelles Scouting** skaliert nicht. Kein Team kann täglich Hunderte neue Physikartikel auf Transferpotenzial lesen.

## 2.2 Sieben Kundenprobleme im Vergleich

Bewertung von 1 (ungünstig) bis 5 (günstig) in sieben Kriterien: Problemstärke, Dringlichkeit, Zahlungsbereitschaft, Erreichbarkeit der Kunden, Wettbewerb (5 = wenig Wettbewerb), technische Machbarkeit mit dem heutigen Stand und Tempo bis zum ersten Umsatz. Die Werte sind begründete Einschätzungen **[H]** und werden im Validierungsplan überprüft.

| # | Kundenproblem (Segment) | Stärke | Dringlichkeit | Zahlung | Erreichbarkeit | Wettbewerb | Machbarkeit | Tempo | **Summe** |
|---|---|:--:|:--:|:--:|:--:|:--:|:--:|:--:|:--:|
| P1 | „Was aus Mathematik und Physik kommt als Nächstes in unserem Anwendungsfeld an?“ (Scouting in physik- und mathematiknaher Industrie) | 4 | 3 | 4 | 3 | 2 | 4 | 3 | **23** |
| P2 | „Welche Grundlagenforschung wird für unsere Anwendungsfelder relevant, und wo strahlt unsere eigene Forschung aus?“ (anwendungsorientierte Forschungsinstitute) | 3 | 2 | 2 | 4 | 3 | 5 | 3 | **22** |
| P3 | „Welche Gebiete werden unsere Artikel erreichen?“ (Physik- und Mathematik-Verlage, Fachgesellschaften) | 3 | 2 | 3 | 3 | 3 | 5 | 2 | **21** |
| P4 | „Welche geförderten Bereiche schlagen Brücken?“ (Förderer, Politik; meist als Studie) | 3 | 2 | 3 | 3 | 3 | 4 | 3 | **21** |
| P5 | „Wohin wirkt die Forschung unserer Hochschule?“ (Forschungsreferate) | 3 | 2 | 2 | 4 | 2 | 4 | 2 | **19** |
| P6 | „Welche Forschung wird investierbar?“ (Deep-Tech-VC) | 2 | 3 | 4 | 2 | 2 | 2 | 2 | **17** |
| P7 | „Wo sollte ich meine Arbeit vorstellen, mit wem kooperieren?“ (einzelne Forschende) | 2 | 1 | 1 | 4 | 2 | 4 | 2 | **16** |

**Begründungen der wichtigsten Bewertungen:**

- **P1, Zahlungsbereitschaft 4:** Scouting ist ein laufendes Budget. Technologie-Scouting- und Innovationsplattformen werden als Abonnements verkauft. Die Marktschätzungen dafür reichen von etwa 150 Mio. bis 3 Mrd. US-$, sind also unzuverlässig, belegen aber, dass gezahlt wird. **[F]** (Quellen 16–18)
- **P1, Wettbewerb 2:** Etablierte Plattformen (ITONICS, Mergeflow, PatSnap) und ein öffentlich verfügbares Werkzeug zur Bewertung des kommerziellen Potenzials von Arbeiten (Scientifiq.ai, Duke University) zielen auf dieselben Käufer. **[F]** (Quellen 13–15, 19)
- **P2, Machbarkeit 5:** Die Abdeckung Mathematik/Physik passt genau. Öffentliche Institute können seit 2026 kleine Aufträge leichter direkt vergeben: Zuwendungsempfänger bis 15.000 € netto, Bundesbehörden bis 50.000 €. **[F]** (Quellen 27, 28)
- **P2, Zahlungsbereitschaft 2:** Die Institutsbudgets für Analysewerkzeuge sind klein und zweckgebunden. **[H]**
- **P5, Wettbewerb 2:** Hochschulen kaufen bereits Research-Intelligence-Lizenzen, etwa SciVal und Scopus. UKRI erneuerte 2025 einen Vertrag über 128.279 £ netto. Clarivate meldet über 100 Institutionen für seine neue KI-Plattform mit „Emerging Topics“. Eine zusätzliche Prognoseschicht ist dort schwer verkäuflich. **[F]** (Quellen 9–11)
- **P6, Machbarkeit 2:** Das Modell sagt Zitationen voraus, keine Gründungen oder Patente. Die Verbindung zur Investierbarkeit ist unbelegt.

## 2.3 Empfehlung

**P1 ist das Einstiegsproblem, P2 dient als Designpartner-Kanal mit identischem Produkt.** Der Vorsprung von P1 in der Summe ist knapp (23 gegen 22). Den Ausschlag geben zwei Punkte:

1. Bei P1 liegen Zahlungsbereitschaft und Budgetwiederkehr höher.
2. P1 und P2 brauchen **dasselbe Produkt**, nämlich ein Radar je Zielgebiet. Anwendungsorientierte Institute scouten selbst für ihre Industriekunden. Sie sind daher gute erste Partner, ohne dass ein zweites Produkt entsteht.

Verlage (P3), Förderer (P4) und Hochschulen (P5) werden **bewusst nicht** bearbeitet, solange P1 nicht entschieden ist. Ausnahme sind eingehende Anfragen nach bezahlten Studien.

Der kritische Prüfpunkt bei P1 ist der **Stellvertreter-Charakter**. Ein Scout will Arbeiten, die für *seine Technologie* relevant werden. Das Modell sagt voraus, dass Arbeiten in *seinem Fachgebiet* zitiert werden. Wenn beides in einer verblindeten Prüfung nicht deutlich zusammenhängt, ist P1 falsch gewählt; dann wird auf P2/P3 umgestellt (Validierungsplan, Entscheidungsregel).


# 3. Zielgruppen und Kundenprofile

## 3.1 Primäres Kundenprofil: Technologie-Scouting in physik- und mathematiknaher Hightech-Industrie

| Merkmal | Ausprägung |
|---|---|
| **Organisation** | Unternehmen ab etwa 500 Beschäftigten mit eigener Vorentwicklung oder eigenem Scouting-Team; Technologiebasis in Photonik und Optik, Halbleitern und Leistungselektronik, Quantentechnologie, Werkstoffen, Sensorik oder Simulations- und Engineering-Software. Start in Deutschland, Österreich und der Schweiz **[H]** |
| **Nutzer** | Technologie-Scouts, Innovationsmanagerinnen, Vorentwicklungsingenieure, Corporate-Research-Analysten; meist naturwissenschaftlich promoviert |
| **Entscheider** | Leitung Technology Scouting, Corporate Research oder CTO-Office |
| **Zahler** | F&E- oder Innovationsbudget der Kostenstelle |
| **Budget** | Werkzeug- und Datenbudgets im niedrigen bis mittleren fünfstelligen Bereich je Team; darüber Einkaufs- und IT-Sicherheitsprozess **[H]** |
| **Kaufprozess** | Erstgespräch → Demo → bezahlter Pilot mit vereinbarten Erfolgskriterien → Sicherheitsfragebogen → Bestellung |
| **Verkaufszyklus** | Pilot drei bis sechs Monate nach Erstkontakt, Jahreslizenz sechs bis zwölf Monate **[H]** |
| **Anforderungen** | (1) **Vertraulichkeit der Beobachtungslisten**, denn welche Felder ein Unternehmen scoutet, verrät seine Strategie; (2) EU-Hosting, kein Training auf Kundendaten ohne Zustimmung; (3) nachvollziehbare Begründung jeder Meldung; (4) Export in vorhandene Werkzeuge (Excel, später ITONICS, Mergeflow); (5) offengelegte Trefferquote |
| **Beispiele für passende Organisationstypen** | Optik- und Photonikhersteller, Halbleiter- und Leistungselektronikhersteller, Lasertechnik, Messtechnik, Chemie- und Werkstoffkonzerne mit Elektronikmaterialien, Anbieter von Simulationssoftware. Es wurde keine Organisation kontaktiert; über ihren Bedarf liegt keine Aussage vor |

## 3.2 Designpartner: anwendungsorientierte Forschungsinstitute

| Merkmal | Ausprägung |
|---|---|
| **Organisation** | Institute der angewandten Forschung (z. B. Fraunhofer-Institute in Photonik, Werkstoffen und Industriemathematik; DLR- und Helmholtz-Institute mit Technologietransfer; universitätsnahe Anwendungszentren) |
| **Nutzer** | Geschäftsfeldentwicklung, Strategie, Transferbeauftragte, Gruppenleitungen |
| **Entscheider/Zahler** | Institutsleitung oder Geschäftsfeldleitung; Institutshaushalt oder Projektmittel |
| **Budget** | Pilot bis 15.000 € netto, weil bis zu dieser Grenze Zuwendungsempfänger seit 2026 ohne formelles Vergabeverfahren direkt beauftragen können **[F]** (Quelle 28) |
| **Verkaufszyklus** | Zwei bis sechs Monate für einen Pilot **[H]** |
| **Anforderungen** | Wissenschaftliche Nachvollziehbarkeit (Methodik, Validierung), Bezug auf eigene Publikationen, kein Ranking von Personen |
| **Warum als Partner** | Gleiche Frage wie die Industrie („Was kommt bei uns an?“), gute Erreichbarkeit über das akademische Netzwerk, glaubwürdige Referenzen für Industriekunden |

## 3.3 Später: Verlage, Förderer, Hochschulen, Investoren

| Segment | Frühester sinnvoller Zeitpunkt | Bedingung |
|---|---|---|
| Physik- und Mathematik-Verlage, Fachgesellschaften | 2028 | Paper-Profil und Portfolioanalyse funktionieren; Abdeckung passt bereits heute |
| Förderer und Politik | ab 2027 als bezahlte Studie, als Produkt ab 2029 | Mehrere Herkunftsfelder; prospektiver Leistungsnachweis |
| Hochschulen (Forschungsreferate) | 2029 | Alle Felder; Kooperation mit einem Research-Intelligence-Anbieter |
| Deep-Tech-Investoren | offen | Verbindung zu Patenten oder Gründungen nachgewiesen |
| Einzelne Forschende | nicht als zahlendes Segment | allenfalls als kostenloser Kanal für Bekanntheit |

# 4. Geschäftsmodell

## 4.1 Optionen im Vergleich

Bewertung von 1 (ungünstig) bis 5 (günstig) für ein Team von zwei bis drei Personen in den ersten zwei Jahren **[H]**. Kriterien: Umsatzpotenzial, Skalierbarkeit, Kundengewinnung (Akquise), Betriebsaufwand (5 = gering) und technische Komplexität (5 = gering).

| Modell | Umsatz | Skalierung | Akquise | Betrieb | Technik | Bewertung |
|---|:--:|:--:|:--:|:--:|:--:|---|
| Self-Service-SaaS (Monatsabo, Kreditkarte) | 2 | 5 | 1 | 4 | 2 | Für Einzelnutzer zu billig, für Teams zu wenig Vertrauen; braucht Online-Prognose für beliebige Arbeiten |
| Institutionelle Jahreslizenz | 3 | 4 | 3 | 4 | 3 | Passt zu Instituten und Hochschulen; Zyklen lang |
| **Team- und Enterprise-Lizenz mit Service** | **4** | **3** | **3** | **3** | **4** | **Empfohlen:** wiederkehrend, wertbasiert bepreist, Service schafft Vertrauen |
| API und Datenfeed | 3 | 5 | 2 | 4 | 2 | Später für Plattformpartner; zu früh, solange der Nutzen nicht belegt ist |
| Datenbasierte Reports (z. B. Quartalsreport „Transfer-Watch“) | 2 | 4 | 3 | 3 | 4 | Gut als Marketing, schwach als Umsatz |
| Individuelle Analysen, Studien, Beratung | 3 | 1 | 4 | 1 | 4 | Schneller erster Umsatz, aber nicht skalierbar |
| **Kombination: bezahlter Pilot → Lizenz; Studien nur als Türöffner** | 4 | 3 | 4 | 3 | 4 | **Empfohlener Pfad** |

## 4.2 Empfehlung und Begründung

**Initiales Geschäftsmodell:** Ein bezahlter, zeitlich begrenzter Pilot mit vorab vereinbarten Erfolgskriterien geht in eine **Jahreslizenz** über. Darin enthalten sind ein Web-Dashboard, monatliche Radare, Exporte und ein Quartalsgespräch.

**Warum dieses Modell:**

1. **Vertrauen vor Software:** Prognosen über Wissenschaft sind erklärungsbedürftig. Ein Pilot mit vereinbarter Messung baut Vertrauen auf, ein Self-Service-Test nicht.
2. **Wertbasierte Bepreisung** ist bei Teams möglich, bei Einzelnutzern nicht. KI-Rechercheassistenten kosten pro Person rund 16 bis 169 US-$ im Monat **[F]** (Quellen 20, 21); in diese Preiswelt sollte ein spezialisiertes Monitoring nicht geraten.
3. **Technisch machbar:** Das Radar bewertet eine *bekannte* Menge von Arbeiten in einem Batch-Lauf. Die viel schwierigere Online-Prognose für beliebige Arbeiten oder Manuskripte wird nicht gebraucht.
4. **Kontrollierter Serviceanteil:** Piloten und Studien finanzieren den Start, sollen aber ab 2028 unter 30 % des Umsatzes liegen.

**Warum die anderen Modelle zunächst nicht:**

- **Self-Service** würde den Online-Prädiktor erfordern (Kategorie 3, nicht gebaut) und lohnt sich bei Einzelpreisen nicht.
- **API-first** setzt Partner voraus, die einem unbekannten Signal vertrauen. Ohne Leistungsnachweis ist das zu früh.
- **Reine Beratung** macht das Unternehmen zu einem Ingenieurbüro für Bibliometrie, mit wenig Unternehmenswert.


# 5. Produktvision und konkreter Kundennutzen

## 5.1 Vision

**Langfristig:** Transfer-Radar wird die Prognoseschicht der Forschungs- und Technologieaufklärung. Jede Organisation, die von Wissenschaft abhängt, sieht, welche Ergebnisse gerade dabei sind, Fachgrenzen zu überschreiten. Sie sieht diese Ergebnisse früher als in rückblickender Bibliometrie, begründet und mit bekannter Trefferquote.

**Konkret im ersten Produkt:** Eine Scouting-Leiterin wählt fünf Zielgebiete, etwa „Electronic, Optical and Magnetic Materials“, „Electrical and Electronic Engineering“ und „Biomedical Engineering“, und optional Fokusbegriffe. Jeden Monat erhält sie eine Liste von 20 bis 50 neuen Arbeiten aus Mathematik und Physik, die mit der höchsten Wahrscheinlichkeit in den nächsten 12 bis 36 Monaten in diesen Gebieten aufgegriffen werden. Zu jeder Arbeit sieht sie:

- die Wahrscheinlichkeit, als Spanne und als Vielfaches der Basisrate;
- die Signale dahinter, z. B. „zwei Autoren haben bereits in Ihrem Zielgebiet publiziert“ oder „ein Viertel der Referenzen stammt aus Ihrem Zielgebiet“;
- die Datenqualität, z. B. „kein Abstract“;
- wie oft solche Meldungen in der Vergangenheit eingetroffen sind.

Sie markiert relevante Arbeiten und exportiert sie in ihr Scouting-Werkzeug. Nach einem Jahr zeigt ein Bericht, wie viele der Meldungen tatsächlich angekommen sind.

## 5.2 Produktfunktionen auf dem Prüfstand

Jede Funktion wird nach Kundenproblem, Nutzen, Status und verbleibendem Entwicklungsaufwand (Tabelle a) sowie nach benötigten Daten, Modellfähigkeit und Messbarkeit (Tabelle b) bewertet.

**a) Problem, Nutzen, Status**

| Funktion | Kundenproblem | Nutzen | Status | Aufwand |
|---|---|---|---|---|
| **F1 Transfer-Radar je Zielgebiet** | Informationsflut; späte Wahrnehmung von Transfers | Kurzliste der wahrscheinlichsten Ankömmlinge | Untersucht (Abschnitt 1.4), nicht produktisiert | **hoch**: alle neuen Arbeiten laufend bewerten, monatliche Stichtage |
| **F2 Paper-Profil** | „Wohin wirkt diese Arbeit?“ | Top-10-Zielgebiete einer Arbeit mit Wahrscheinlichkeit | Untersucht (Top-3 54–56 %); Entwicklungsskript für abgerufene Arbeiten | mittel |
| **F3 Begründung** | Vertrauen; Weitergabe im Unternehmen | Lesbare Signale je Meldung | Implementiert im Modell, nicht in Klartext übersetzt | mittel |
| **F4 Leistungsnachweis je Kunde** | „Kann ich dem trauen?“ | Rückblick für die eigenen Zielgebiete und laufende Trefferbilanz | Analyse gebaut (Zusatzauswertung) | gering |
| **F5 Fokusfilter** | Subfelder sind zu grob | Einschränkung auf Themen oder Begriffe | nicht gebaut | gering bis mittel |
| **F6 Benachrichtigung und Export** | Arbeitsablauf | Monatliche E-Mail, CSV/Excel | nicht gebaut | gering |
| **F7 Rückmeldung** | Lernen aus Kundenwissen | „relevant / nicht relevant“ je Meldung | nicht gebaut | gering |
| F8 Analogien („ähnliche frühere Arbeiten und wohin sie gingen“) | Plausibilisierung | anschauliche Begründung | geplant (Spezifikation), nicht gebaut | mittel |
| F9 Ankunftspfade (RQ2) | „Wie kommt Wissen an?“ | für Transferstellen | geplant, versiegelt | hoch |
| F10 Weitere Herkunftsfelder (Informatik, Chemie, Werkstoffe, Ingenieurwesen, Biologie) | Breite für Industriekunden | mehr Kundensegmente | nicht gebaut; Informatik nur auditiert | hoch je Feld |
| F11 Manuskript-Upload, Online-Prognose | Prüfung vor Veröffentlichung | für Verlage und Autoren | geplant, nicht gebaut | sehr hoch |
| F12 Themen-Emergenz („welches Feld boomt“) | Strategie | — | Idee | — |
| F13 Patent- und Technologiebezug | Kommerzielle Relevanz | näher am Kundennutzen | Idee | hoch, Lizenzfrage |

**b) Daten, Modell, Messung**

| Funktion | Benötigte Daten | Modellfähigkeit | Messbarkeit des Nutzens |
|---|---|---|---|
| **F1 Transfer-Radar je Zielgebiet** | Alle Mathematik- und Physikartikel der letzten 24 Monate mit Referenzen, Autorenhistorien und Zitationen | M1 kalibriert, Rangfolge je Zielgebiet | Fangquote, Präzision je Liste, Kundenrelevanz |
| **F2 Paper-Profil** | wie F1 | M1, Rangfolge je Arbeit | Top-k-Trefferquote |
| **F3 Begründung** | Merkmale | Exakte Kanalbeiträge (M1) | Nutzerbefragung: „verständlich“ |
| **F4 Leistungsnachweis je Kunde** | gespeicherte Prognosen | Evaluationsrahmen | — |
| **F5 Fokusfilter** | OpenAlex-Topics und Schlagwörter | keine (Filter) | Anteil relevanter Treffer |
| **F6 Benachrichtigung und Export** | Ergebnisse | keine | Nutzung |
| **F7 Rückmeldung** | Kundeneingaben | später: Nachjustierung | Anteil bewerteter Meldungen |
| F8 Analogien („ähnliche frühere Arbeiten und wohin sie gingen“) | Text, Atlas | Nächste-Nachbarn-Index | Nutzerbefragung |
| F9 Ankunftspfade (RQ2) | versiegelte Daten ab 2023 | Pfad-Typisierung | — |
| F10 Weitere Herkunftsfelder (Informatik, Chemie, Werkstoffe, Ingenieurwesen, Biologie) | neue Abrufe, neues Training | gleiche Methode | Skill und Fangquote je Feld |
| F11 Manuskript-Upload, Online-Prognose | Online-Merkmale | Kostenstufen, Studenten-Modelle | — |
| F12 Themen-Emergenz („welches Feld boomt“) | — | **nicht Gegenstand des Modells** | — |
| F13 Patent- und Technologiebezug | lizenzierte Patent-Zitationsdaten | neues Outcome | — |

## 5.3 Produktpositionierung in einem Satz

> **Transfer-Radar zeigt Technologie- und Forschungsteams, welche neuen Ergebnisse aus Mathematik und Physik in den nächsten 12 bis 36 Monaten in ihrem Anwendungsfeld ankommen werden – mit kalibrierten Wahrscheinlichkeiten, nachvollziehbaren Gründen und offengelegter Trefferquote.**

Was das Produkt ausdrücklich **nicht** verspricht: Es sagt keine Durchbrüche voraus, bewertet weder Personen noch die Qualität von Forschung und trifft keine kausalen Aussagen darüber, *warum* Wissen wandert.


# 6. Wettbewerb und Marktpositionierung

## 6.1 Wettbewerbsübersicht

Preise sind nur angegeben, soweit sie öffentlich belegt sind. Viele Anbieter veröffentlichen keine Preise. **[F]** mit Quellennummer.

**a) Wer bietet was an**

| Anbieter / Produkt | Zielgruppe | Kernfunktion | Geschäftsmodell, Preisniveau |
|---|---|---|---|
| Elsevier SciVal (mit Scopus; „Topic Prominence“) | Hochschulen, Förderer, Behörden, F&E | Benchmarking; Themencluster mit Momentum-Indikator, der laut Hersteller künftige Förderung anzeigt (7, 39) | Institutionslizenz; z. B. UKRI-Verlängerung SciVal + Scopus 2025: 128.279 £ netto (10) |
| Clarivate InCites „Research Horizon Navigator“, Web of Science Research Intelligence | Hochschulen, Forschungsleitung | Über 9.000 aufkommende Themen aus Ko-Zitationsclustern; KI-Plattform mit über 100 Institutionen seit Mai 2026 (8, 9) | Institutionslizenz, Preis nicht öffentlich |
| Digital Science Dimensions (Altmetric, Industry Partnerships) | Hochschulen, Förderer, Verlage, Industrie | Publikationen, Förderungen, Patente, Studien verknüpft; Analytics und API | Institutionslizenz; britische Behörden kaufen Dimensions über Rahmenverträge; kauft regelmäßig Start-ups zu (12) |
| Offene Infrastruktur (OpenAlex Web, Leiden Ranking Open Edition, The Lens) | alle | Kostenlose Suche und Bibliometrie; The Lens verknüpft Patente und Literatur | frei bzw. institutionelle Toolkits; The Lens seit Juni 2026 im Besitz einer SPIE-Tochter, Konditionen offen (34) |
| KI-Rechercheassistenten (Elicit, Undermind, Consensus, Semantic Scholar) | Forschende, F&E-Teams | Suche, Zusammenfassung, Evidenzsynthese | pro Person; Elicit Pro 49 US-$, Scale 169 US-$ im Monat; Undermind ab 16 US-$ (20, 21) |
| Scouting- und Innovationsplattformen (ITONICS, Mergeflow, PatSnap Eureka, Wellspring) | Industrie: Scouting, Innovation, IP | Trend- und Technologieradare, Patent- und Literaturanalyse, Workflow | Abonnements; ITONICS ab 59 US-$ pro Nutzer und Monat, PatSnap-Analytics-Lizenzen 2.000–8.000 US-$ zusätzlich, Enterprise auf Anfrage (13–15) |
| Scientifiq.ai (Duke University) | Industrie, Transferstellen, Förderer | „Commercial Potential Score“ für Arbeiten vor der ersten Zitation, gelernt aus Patentzitationen; Expertensuche (19) | öffentlich verfügbar, Preismodell nicht genannt |
| Akademische Prognoseforschung (Science4Cast, „human-aware AI“, Impact-Prognose mit Sprachmodellen) | Forschung | Vorhersage künftiger Konzeptverbindungen, Entdeckungen oder Zitationszahlen (22–24) | keine Produkte, aber Belege, dass große Anbieter solche Funktionen bauen könnten |
| Bibliometrie-Beratungen (z. B. CWTS BV, Science-Metrix, Fraunhofer ISI, Technopolis) | Förderer, Ministerien, Hochschulen | Auftragsstudien | Projektpreise; z. B. britische Behörde für bibliometrische Daten 41.242 £ (11) |

**b) Stärken, Schwächen, Abgrenzung**

| Anbieter | Stärken | Schwächen aus Sicht unseres Use Cases | Mögliche Differenzierung |
|---|---|---|---|
| SciVal, InCites, WoS RI | Daten, Vertrieb, Vertrauen in Hochschulen | Themenebene statt Arbeit → Zielgebiet; Momentum statt kalibrierter Wahrscheinlichkeit; wenig Industrie-Scouting-Workflow | Paper-genaue, gebietsspezifische, kalibrierte Prognose mit Trefferbilanz |
| Dimensions | Breite Verknüpfung, API, Industrie-Modul | überwiegend beschreibend | Prognoseschicht, die auf Dimensions-Kunden aufsetzen könnte (Partner- oder Übernahmepfad) |
| KI-Rechercheassistenten | Hervorragende Suche, billig, verbreitet | Ähnlichkeit statt Prognose; reaktiv (man muss fragen) | Proaktiv; belegter Vorsprung vor „nur Text“ (44 % gegen 30 % Fangquote) |
| Scouting-Plattformen | Workflow, Patente, Start-ups, Kundenbeziehungen | Signale meist rückblickend oder semantisch; Wissenschaft ist nur eine Quelle unter vielen | **Signal-Lieferant** statt Konkurrent: Datenfeed in deren Plattformen als zweiter Kanal |
| Scientifiq.ai | Kostenlos, breite Abdeckung, kommerzieller Bezug über Patente | Ein Gesamtscore, nicht *wohin*; Kalibrierung und Bestätigung öffentlich kaum dokumentiert | „In welches Feld, wann, mit welcher Wahrscheinlichkeit, warum“; transparente Validierung |
| Beratungen | Expertise, Glaubwürdigkeit bei Förderern | teuer, einmalig, langsam | Wiederkehrendes Monitoring zu einem Bruchteil der Studienkosten |

## 6.2 Die realistische Marktlücke

Kein öffentlich dokumentiertes Produkt beantwortet heute die Frage **„Welche Arbeiten werden in den nächsten 12 bis 36 Monaten in *meinem* Fachgebiet aufgegriffen?“** mit kalibrierten Wahrscheinlichkeiten, einer exakten Begründung und einer offengelegten, rückblickend und prospektiv geprüften Trefferquote. Das ist eine Aussage über den *recherchierten* Stand. Große Anbieter könnten Vergleichbares bauen, und Clarivate und Elsevier bewegen sich mit „Emerging Topics“ in diese Richtung (Risiko R5).

**Warum ein Kunde Transfer-Radar zusätzlich nutzen sollte:**

1. **Zusätzlich, nicht anstelle:** Das Radar liefert eine priorisierte Kurzliste in die vorhandenen Werkzeuge. Es ersetzt weder Literaturdatenbank noch Scouting-Plattform.
2. **Messbarer Mehrwert:** Jede Meldung hat einen Termin (12 oder 36 Monate). Ob sie eingetroffen ist, lässt sich prüfen. Kaum ein Trendwerkzeug legt seine Trefferquote so offen.
3. **Besser als die naheliegende Alternative:** Gegenüber Textähnlichkeit, wie sie KI-Suchwerkzeuge nutzen, findet das Modell im obersten Prozent rund 47 % mehr künftige Kontakte. Gegenüber Popularität sind es das Vierfache. **[F, Zusatzauswertung]**
4. **Offene Datenbasis:** Es gibt keine Lizenzabhängigkeit von Scopus oder Web of Science, die Kosten sind niedrig, und das Produkt ist mit allen Plattformen kombinierbar.

**Was nicht behauptet wird:** dass es keine Konkurrenz gibt, dass das Modell Durchbrüche erkennt, oder dass die Testergebnisse ohne Bestätigung auf die Zukunft übertragbar sind.

## 6.3 Verteidigungsfähigkeit

Daten sind kein Burggraben, denn OpenAlex ist offen. Verteidigungsfähig sind über die Zeit:

1. **Prospektive, zeitgestempelte Trefferbilanz.** Wer zuerst veröffentlicht und dann prüft, hat einen Vorsprung, den niemand rückwirkend aufholen kann.
2. **Rückmeldedaten von Kunden.** Welche Meldungen waren tatsächlich relevant? Das ist ein proprietäres Trainingssignal, das den Stellvertreter „Zitation“ schrittweise durch „Relevanz für Industrie“ ergänzt.
3. **Methodische Disziplin** bei Kalibrierung, zeitlicher Trennung und Ablation. Sie ist schwer zu kopieren, weil sie Kultur ist und kein Code.
4. **Integrationen** in Scouting-Plattformen, die einen Wechsel teuer machen.


# 7. Marktgröße und wirtschaftliches Potenzial

## 7.1 Warum bottom-up

Veröffentlichte Marktberichte zu „Technology Scouting Software“ widersprechen sich um mehr als eine Größenordnung. Die Schätzungen für 2025 reichen von 143 Mio. US-$ über 1,45 Mrd. US-$ (inklusive Dienstleistungen) bis 3,0 Mrd. US-$ **[F]** (Quellen 16–18). Solche Zahlen taugen nicht als Planungsgrundlage. Die folgende Rechnung multipliziert deshalb **Zahl der möglichen Kundenorganisationen × realistischer Jahresvertragswert (ACV)**. Jede Zahl ist als Quelle oder Annahme gekennzeichnet; das Skript `analysis/fin_model.py` enthält dieselben Werte.

## 7.2 TAM, SAM, SOM

**Total Addressable Market (TAM)** – alle Segmente weltweit, unter der Annahme, dass das Produkt alle Wissenschaftsfelder abdeckt: **rund 217 Mio. € pro Jahr [S]**

| Segment | Anzahl | Quelle | ACV (€) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| Top-2.000 F&E-Investoren weltweit | 2.000 | EU Scoreboard 2025 (25) | 40.000 | 80,0 |
| Weitere F&E-intensive Mittelständler | 5.000 | Annahme | 12.000 | 60,0 |
| Universitäten (Leiden Ranking Open Edition) | 3.049 | CWTS (29) | 12.000 | 36,6 |
| Außeruniversitäre Forschungseinrichtungen | 1.500 | Annahme | 10.000 | 15,0 |
| Förderer und Ministerien | 400 | Annahme | 25.000 | 10,0 |
| Verlage mit relevantem Portfolio | 300 | Annahme | 20.000 | 6,0 |
| Deep-Tech-Investoren | 600 | Annahme | 15.000 | 9,0 |

**Serviceable Available Market (SAM)** – Europa und Nordamerika; Herkunftsfelder bis 2028 auf Physik, Mathematik, Informatik, Chemie, Werkstoffe und Ingenieurwesen erweitert; nur Industrie mit physikalisch-technischer Basis und Forschungseinrichtungen: **rund 62 Mio. € pro Jahr [S]**

| Segment | Anzahl | Quelle | ACV (€) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| Top-F&E-Investoren EU/USA/UK mit physikalisch-technischer Basis (45 % von 1.066) | 480 | Scoreboard 2024 (26) + Annahme | 40.000 | 19,2 |
| Hightech-Mittelstand EU/Nordamerika mit Scouting-Funktion | 2.000 | Annahme | 12.000 | 24,0 |
| Universitäten EU/Nordamerika (35 % von 3.049) | 1.067 | Annahme | 12.000 | 12,8 |
| Forschungsinstitute EU/Nordamerika | 600 | Annahme | 10.000 | 6,0 |

**Einstiegsmarkt (Beachhead)** – deutschsprachiger Raum, nur Mathematik und Physik als Herkunft wie heute: **rund 8,6 Mio. € pro Jahr [S]**

| Segment | Anzahl | Quelle | ACV (€) | Volumen (Mio. €) |
|---|---:|---|---:|---:|
| Hightech-Unternehmen mit physik- und mathematiknaher Technologie und Scouting-Team | 300 | Annahme | 24.000 | 7,2 |
| Anwendungsorientierte Forschungsinstitute | 150 | Annahme | 9.600 | 1,4 |

**Serviceable Obtainable Market (SOM)** nach fünf Jahren (Ende 2031), aus den Szenarien in 7.3: **0,5 Mio. € (konservativ), 2,1 Mio. € (realistisch) bzw. 4,5 Mio. € ARR (optimistisch)**. Das entspricht 0,9 %, 3,4 % bzw. 7,2 % des SAM **[S]**. Der realistische Wert setzt voraus, dass ab 2028 weitere Herkunftsfelder und der europäische Markt erschlossen werden. Im Einstiegsmarkt allein wäre er nicht erreichbar.

## 7.3 Drei Szenarien über fünf Jahre

Annahmen und Rechenweg stehen vollständig in `financial_model.md`. Neue Kunden zählen im Abschlussjahr zur Hälfte, 2027 zu einem Viertel. Ausgewiesen sind Jahreswerte. **[S]**

| Szenario | | 2027 | 2028 | 2029 | 2030 | 2031 |
|---|---|---:|---:|---:|---:|---:|
| **Konservativ** (ohne Finanzierung tragfähig; 20 % Kündigungen pro Jahr) | Abo-Kunden Jahresende | 2 | 7 | 12 | 19 | 26 |
| | Umsatz (T€) | 45 | 128 | 240 | 357 | 496 |
| | ARR Jahresende (T€) | 34 | 118 | 219 | 372 | 528 |
| **Realistisch** (mit Pre-Seed-Finanzierung; 12 % Kündigungen) | Abo-Kunden Jahresende | 3 | 15 | 34 | 59 | 89 |
| | Umsatz (T€) | 70 | 290 | 662 | 1.167 | 1.809 |
| | ARR Jahresende (T€) | 58 | 305 | 758 | 1.368 | 2.116 |
| **Optimistisch** (Finanzierung, Partnerkanal ab 2030; 10 % Kündigungen) | Abo-Kunden Jahresende | 5 | 25 | 59 | 108 | 169 |
| | Umsatz (T€) | 106 | 471 | 1.108 | 2.224 | 3.790 |
| | ARR Jahresende (T€) | 91 | 524 | 1.335 | 2.686 | 4.487 |

Durchschnittlicher ARR je Kunde: 17.000–24.000 €. Personal Ende 2029 (bezahlte Köpfe): Bootstrapping 3, finanziert 6. Wesentliche Kostenblöcke sind Personal (65–75 % der Kosten ab 2029), Vertrieb und Reisen, Infrastruktur und Daten (unter 5 %) sowie Recht und Verwaltung.

![ARR in vier Szenarien (Jahresende). Alle Werte beruhen auf Annahmen aus financial_model.md.](figures/fig_arr_scenarios.png)

**Einordnung.** Selbst das optimistische Szenario ergibt 2031 einen ARR von 4,5 Mio. €. Das reicht für ein profitables, wertvolles Spezialunternehmen und für eine attraktive Übernahme durch einen Research-Intelligence- oder Scouting-Anbieter. Digital Science hat allein 2026 mehrere Unternehmen übernommen **[F]** (Quelle 12). Für eine klassische Venture-Rendite (100 Mio. € Umsatzpfad) müsste das Produkt alle Wissenschaftsfelder, Patente und eine Plattformrolle erreichen. Das ist möglich, aber keine Planungsgrundlage.

# 8. Pricing und Monetarisierung

## 8.1 Preisliste (Vorschlag für 2027)

| Angebot | Inhalt | Preis (netto) | Logik |
|---|---|---:|---|
| **Radar-Pilot** | 3 Monate, bis zu 3 Zielgebiete, Rückblick-Analyse für diese Gebiete, 3 Monatsradare, 2 Workshops, vorab vereinbarte Erfolgskriterien | **9.500 € einmalig** | Unter der Direktauftragsgrenze von 15.000 € für Zuwendungsempfänger **[F]** (Quelle 28); bei Abschluss eines Jahresvertrags binnen 60 Tagen voll anrechenbar |
| **Institutslizenz** | 3 Zielgebiete, 3 Nutzer, Monatsradar, Dashboard, Export | **9.600 € pro Jahr** | Forschungsinstitute; deutlich unter Research-Intelligence-Lizenzen |
| **Team-Lizenz** | 8 Zielgebiete, 10 Nutzer, Monatsradar und Wochenmeldungen, Paper-Profile, Fokusfilter, Quartalsgespräch | **24.000 € pro Jahr** | Hauptprodukt für Industrie-Scouting |
| **Enterprise** | Unbegrenzte Zielgebiete, Datenfeed oder API, Erweiterung um Herkunftsfelder nach Bedarf, SSO, eigene Rückblick-Studien | **ab 48.000 € pro Jahr** | Konzerne mit mehreren Bereichen |
| **Studie / Sonderanalyse** | z. B. „Welche Physik kommt in den nächsten drei Jahren in der Medizintechnik an?“ | **ab 15.000 €** (Ø 18.000 €) | Türöffner; nicht skalieren |
| **Kostenlos** | Öffentliche „Zeitmaschinen-Demo“, vierteljährlicher „Transfer-Watch“-Newsletter für zwei Felder | 0 € | Marketing, kein Free-Tier des Produkts |

## 8.2 Herleitung aus Kundennutzen statt aus Kosten

Die technischen Kosten sind für die Preisbildung irrelevant. Daten kosten unter 0,001 € pro bewerteter Arbeit **[F]**, die Infrastruktur einige Hundert Euro im Monat **[S]**. Maßgeblich ist der Wert für das Scouting-Team **[H]**:

- **Zeitwert:** Ein Team mit zwei Scouts verursacht Vollkosten von rund 220.000 € pro Jahr (Annahme: 110.000 € je Person). Wenn ein Drittel der Zeit in Sichtung fließt und das Radar diesen Aufwand um 20 % senkt, entspricht das etwa 15.000 €.
- **Früherkennungswert:** Ein einziger relevanter Hinweis, der eine Kooperation, Lizenz oder Vorentwicklung ein Jahr früher anstößt, kann ein Vielfaches wert sein. Das ist schwer zu quantifizieren und wird deshalb im Pilot über „relevante und neue Treffer“ gemessen.
- **Preisanker:** Einzelplätze für KI-Rechercheassistenten kosten rund 190–2.000 US-$ im Jahr (20, 21). Zusätzliche Analytics-Lizenzen von PatSnap kosten 2.000–8.000 US-$ (15). Research-Intelligence-Verträge öffentlicher Einrichtungen liegen bei 41.000–128.000 £ (10, 11). 24.000 € für ein Team liegt dazwischen, unter der Schwelle großer Beschaffungsverfahren.

## 8.3 Monetarisierungspfad

1. **2027:** bezahlte Piloten und erste Lizenzen; jede Pilotvereinbarung enthält messbare Erfolgskriterien und eine Konversionsoption.
2. **2028:** Lizenzpreise nach Nutzen staffeln (Zahl der Zielgebiete, Nutzer); erste Enterprise-Verträge; Preiserhöhung für Neukunden um 10–15 %, falls die Konversion über 50 % liegt.
3. **2029:** Datenfeed für ein bis zwei Scouting-Plattformen (Umsatzbeteiligung oder Volumenlizenz); Verlags- und Förderer-Editionen als eigenständige Pakete.
4. **Nicht geplant:** Werbung, Datenverkauf über einzelne Forschende, Bewertung von Personen.


# 9. Das MVP

Dieser Abschnitt fasst das MVP zusammen. Aufwände, Gates und Abnahmekriterien stehen in `mvp_roadmap.md`.

## 9.1 Definition

| Element | Festlegung |
|---|---|
| **Erste Zielgruppe** | 3–5 Designpartner: Technologie-Scouting-Teams in physik- und mathematiknahen Unternehmen sowie 1–2 anwendungsorientierte Forschungsinstitute |
| **Konkretes Problem** | Relevante Ergebnisse aus Mathematik und Physik werden zu spät oder gar nicht bemerkt, weil niemand den Strom von rund 18.000 neuen Artikeln pro Monat in diesen Feldern **[S]** auf Transfer ins eigene Anwendungsfeld prüfen kann |
| **Zentraler Use Case** | Monatliches Transfer-Radar: für 3–8 vom Kunden gewählte Zielgebiete eine Rangliste der Arbeiten (veröffentlicht in den letzten 24 Monaten, Zielgebiet noch nicht erreicht) mit der höchsten Wahrscheinlichkeit, innerhalb von 12 Monaten erstmals bzw. innerhalb von 36 Monaten bestätigt dort aufgegriffen zu werden |
| **Wichtigster Workflow** | Zielgebiete wählen → Radar lesen → Begründung prüfen → relevant markieren → exportieren oder teilen |
| **Notwendige Daten** | OpenAlex: alle Artikel mit Primärthema in Mathematik oder Physik der letzten 24 Monate (rund 440.000 **[S]**) mit Referenzen, Autoren-Vorgeschichte, bisherigen Zitationen und Text; Subfeldgrößen; Atlas-Texte. Monatliche Aktualisierung |
| **Modellfunktionen** | M1 mit allen Kanälen, Kontakt 12 Monate und bestätigte Ankunft 36 Monate, isotonisch kalibriert; Kanalbeiträge; Kennzeichnung außerhalb des Trainingsbereichs. M2 wird im MVP **nicht** ausgeliefert, weil es nicht exakt erklärbar ist; es dient intern als Vergleich |
| **Oberfläche** | Schlanke Web-Anwendung mit Login; Ansichten „Radar“, „Paper-Profil“, „Trefferbilanz“, „Einstellungen“; monatliche E-Mail; CSV- und Excel-Export |
| **Wichtigste Ausgaben** | Rangliste mit Wahrscheinlichkeitsspanne, Vielfachem der Basisrate, drei wichtigsten Signalen, Datenqualitätshinweisen; Paper-Profil mit Top-10-Zielgebieten und Zitationsverlauf; Trefferbilanz (Rückblick und laufend) |
| **Grenzen des MVP** | Nur Mathematik und Physik als Herkunft; nur bei OpenAlex indexierte Artikel; keine Manuskripte; keine Personenrankings; Subfeld-Ebene plus einfacher Themenfilter; Aktualisierung monatlich, nicht täglich |

## 9.2 Priorisierung

| Stufe | Inhalt |
|---|---|
| **Must-have** | (1) Laufende Bewertung der Grundgesamtheit (alle Mathematik- und Physikartikel der letzten 24 Monate); (2) Prognosen zu monatlichen Stichtagen mit dem kalibrierten M1, als Versionsbündel; (3) Radar-Ansicht je Zielgebiet mit Rangliste, Wahrscheinlichkeitsspanne, Top-3-Signalen und Datenqualität; (4) Paper-Profil; (5) Trefferbilanz je Zielgebiet (Rückblick mit Fangquote und Präzision); (6) Login, getrennte Mandanten, vertrauliche Zielgebiete; (7) CSV/Excel-Export; (8) Protokoll jeder ausgegebenen Prognose (Zeitstempel, Modellversion) als Basis der späteren Trefferbilanz |
| **Should-have** | Fokusfilter nach OpenAlex-Topics und Begriffen; Rückmeldung „relevant / nicht relevant“; monatliche E-Mail; Klartext-Begründungen („3 von 28 Referenzen stammen aus Ihrem Zielgebiet“); Vergleichsliste „nur Text“ für Piloten (zur Messung des Mehrwerts) |
| **Later** | Analogien; Wochenmeldungen; Feed und API für Plattformen; SSO; weitere Herkunftsfelder; Ankunftspfade (RQ2); Teams und Kommentare; Verlags- und Förderer-Ansichten |
| **Nicht im MVP** | Manuskript-Upload und Online-Prädiktor (Kostenstufen, Studenten-Modelle); Chat- oder LLM-Oberfläche; Embeddings; Feldpaar-Flüsse; Themen-Emergenz-Prognosen; Bewertung oder Ranking von Personen und Institutionen; Microservices, Kubernetes, Multi-Cloud; eigener Themenklassifikator; mobile App |

## 9.3 Nutzerablauf vom Login bis zum Ergebnis

1. **Login** (E-Mail und Passwort, Zwei-Faktor optional). Jeder Mandant sieht nur seine eigenen Zielgebiete.
2. **Einrichtung beim ersten Login** (gemeinsam im Pilot-Workshop): Die Nutzerin wählt aus den 251 Subfeldern bis zu acht Zielgebiete. Jedes ist mit Klartextbeschreibung und Beispielarbeiten hinterlegt. Optional ergänzt sie Fokusbegriffe, z. B. „Perowskit“, „Leistungshalbleiter“ oder „Quantensensorik“.
3. **Radar-Ansicht** (monatlich aktualisiert): Für jedes Zielgebiet zeigt die Anwendung 20–50 Arbeiten, absteigend nach Wahrscheinlichkeit. Jede Zeile enthält:
   - Titel, Zeitschrift und Datum;
   - das Herkunftsgebiet;
   - die Wahrscheinlichkeitsspanne für einen ersten Kontakt in 12 Monaten und für eine bestätigte Ankunft in 36 Monaten;
   - das Vielfache der Basisrate;
   - drei Signale;
   - Symbole für Datenlücken.
4. **Paper-Profil** (Klick auf eine Arbeit): die zehn wahrscheinlichsten Zielgebiete dieser Arbeit, bisherige Zitationen nach Gebiet im Zeitverlauf, die Kanalbeiträge als Balken und der DOI-Link zur Originalquelle. Das Abstract wird nicht angezeigt (Abschnitt 10.3).
5. **Bewerten:** „relevant“, „nicht relevant“ oder „schon bekannt“. Im Pilot ist das die zentrale Messgröße.
6. **Exportieren oder teilen:** CSV oder Excel; Link auf das Paper-Profil für Kolleginnen mit Zugang.
7. **Trefferbilanz:** je Zielgebiet der Rückblick (z. B. „Von den Arbeiten, die Ende 2017 oben standen, wurden 2018 x % aufgegriffen“) und ab dem dritten Monat die laufende Bilanz der eigenen Meldungen.

## 9.4 Was das MVP anzeigen darf und wie es Unsicherheit zeigt

| Regel | Umsetzung |
|---|---|
| Keine Scheingenauigkeit | Wahrscheinlichkeiten in Spannen („2–5 %“) statt „3,47 %“; dazu das Vielfache der Basisrate („rund 100-mal häufiger als üblich“) |
| Zeitbezug immer sichtbar | „in den nächsten 12 Monaten“ steht an jeder Zahl; nie „wird zitiert“ |
| Prognosegüte sichtbar | Je Zielgebiet: rückblickende Fangquote und Präzision mit Intervall; Hinweis, wenn ein Gebiet zu wenige Ereignisse für eine verlässliche Angabe hat |
| Datenlücken sichtbar | Symbole für „kein Abstract“, „keine Referenzliste“, „keine Autorendaten“, „sehr großes Team“ |
| Prognosen außerhalb des Trainingsbereichs | Mit Warnung angezeigt und in Standardansichten nach unten sortiert (entspricht Entscheidung D10) |
| Bekannte Schwächen offen | Hinweis bei Zielgebieten mit bekannter Unterschätzung, z. B. Kontakte der Mathematik in die Sozial- und Wirtschaftswissenschaften |
| Sprache | „Signale“ statt „Gründe“; keine kausalen Aussagen; keine Qualitätsurteile über Arbeiten oder Personen |
| Modellstand | Version, Trainingszeitraum und Datum der Daten auf jeder Seite |

**Ein MVP ist keine Oberfläche für ein Forschungsmodell.** Der Prüfstein für jede Funktion ist deshalb die Frage, ob sie einem Scout hilft, in weniger Zeit mehr relevante Arbeiten früher zu sehen. Erfüllt eine Funktion das nicht, gehört sie nicht hinein.


# 10. Technische Produktarchitektur und langfristige Entwicklung

## 10.1 Forschungsinfrastruktur gegen Produktinfrastruktur

| Baustein | Heute (Forschung) | Produkt-MVP | Weiterverwenden? |
|---|---|---|---|
| Datenbeschaffung | `dfx harvest`: geschichtete Stichprobe, Cache, Kostenbuch, Ausgabengrenzen, Wiederaufnahme | Neuer Harvest-Modus „Bewertungskohorte“: alle Artikel der Herkunftsfelder nach Veröffentlichungsmonat, inkrementell, Gewicht 1 | **Ja**, Client, Cache, Ledger und Caps unverändert; neuer Stufen-Treiber |
| Datenaktualisierung | einmalig | monatlich: neue Arbeiten, neue Zitationen für die Kohorte, neue Autoren-Werke | Neu (Planer, Delta-Logik) |
| Speicherung | Parquet-Tabellen, SQLite-Cache, Prüfsummen | gleiches Format; DuckDB für Abfragen; Ergebnis-Datenbank (Postgres oder DuckDB-Datei) für die Web-Anwendung | **Ja**, ergänzt |
| Merkmale | 35 Merkmale je (Arbeit, Zielgebiet, Jahr), im Speicher gebaut (26 GB) | Gleiche Definitionen, aber in Blöcken je Arbeits-Batch gestreamt; beliebiger Stichtag statt Jahresende | **Ja** für die Definitionen; neu: Streaming und Stichtage |
| Modelltraining | Rollierende Evaluation; Auswahl der Strafstärke und Kalibrierung auf dem Validierungsjahr | Jährliches Training des Produktmodells auf allen freigegebenen Jahren; Ablage als **versioniertes Bündel** (Gewichte, Kalibrierung, Merkmalsversion, Modellkarte) | **Ja** (`ChannelGLM`, `calibrate.py`); neu: Bündel und Modellkarte |
| Inferenz | Bewertung der Testjahre | Monatlicher Batch-Lauf über die Kohorte (rund 110 Mio. Paarzeilen bei 440.000 Arbeiten **[S]**, Logit-Modell: Minuten bis wenige Stunden) | **Ja**, mit Batch-Treiber |
| Begründungen | `contributions` je Kanal | Übersetzung in Klartext-Signale | Neu (dünne Schicht) |
| Leistungsnachweis | `experiment.py`, Zusatzauswertung `radar.py` | Trefferbilanz je Kunde, automatisiert | **Ja**, ausgebaut |
| API und Backend | keine | Python-Backend (FastAPI) mit serverseitig gerenderten Seiten; kein separates Frontend-Framework im MVP | Neu |
| Benutzerverwaltung | keine | Mandanten, Rollen, Passwort plus optional TOTP | Neu (Standardbibliothek) |
| Abrechnung | keine | Rechnung manuell (wenige Verträge); kein Payment-Provider im MVP | — |
| Monitoring | Prüfungen im Lauf | Datenfrische, Lauf-Status, Verhältnis beobachtet/erwartet der ausgegebenen Prognosen je Quartal, Kalibrierungsdrift | Neu (schlank) |
| Sicherheit | lokal, kein Netz | EU-Hosting, Verschlüsselung, Backups, Zugriffsprotokoll, keine Kundendaten im Training ohne Zustimmung | Neu |
| Tests | 87 Tests, Offline-Modus, synthetisches Korpus | erhalten; zusätzlich Paritätstest Forschung ↔ Produkt (gleiche Prognose für gleiche Eingaben) | **Ja** |

**Grundsatz:** Die bestehende Forschungsimplementierung wird nicht ersetzt, sondern als Bibliothek eingebunden. Die Produktpipeline bekommt einen eigenen Datenordner, ein eigenes Kostenbuch und eigene Profile. Forschungsdaten werden nie überschrieben. So bleiben die Integritätsregeln der Forschung unberührt (Abschnitt 1.6).

## 10.2 Architektur des MVP

```
          OpenAlex API (MVP) / Snapshot (ab Skalierung)
                          │  monatlich, mit Kosten-Caps und Ledger (dfx)
                          ▼
   Rohdaten-Cache ──► normalisierte Parquet-Tabellen ──► Merkmale je Stichtag (gestreamt)
                                                              │
                     Modell-Bündel (M1 + Kalibrierung, Version v2027.x) ◄── jährliches Training
                                                              │
                                                              ▼
                                       Prognosen + Kanalbeiträge + Support-Flags
                                                              │
                                     Ergebnis-Datenbank (Mandanten, Zielgebiete, Feedback)
                                                              │
                     Web-Anwendung (FastAPI, serverseitig) ─ E-Mail ─ CSV/Excel-Export
```

**Betrieb:** eine einzelne virtuelle Maschine bei einem EU-Anbieter (16–32 vCPU, 64–128 GB RAM, 1–2 TB NVMe), etwa 150–250 € pro Monat, dazu Backups in einem Objektspeicher **[S]**. Keine Kubernetes-Cluster, keine Microservices. Eine Skalierung auf mehrere Maschinen wird erst nötig, wenn mehrere Herkunftsfelder hinzukommen.

## 10.3 Datenquellen, Kosten und Rechte

| Quelle | Kosten | Nutzungsrechte | Einschätzung |
|---|---|---|---|
| **OpenAlex API** | 1 US-$ pro Tag kostenlos; Listenabfragen 0,10 US-$ je 1.000; Abruf einzelner Werke per ID oder DOI kostenlos; Vorauszahlung in 1-US-$-Schritten **[F]** (1, 2) | Daten unter CC0; ausdrücklich keine Beschränkung auf persönliche Nutzung **[F]** (1) | **Primärquelle MVP.** Gemessen: 0,00037 US-$ je Arbeit im Forschungsabruf. Erstbefüllung der Kohorte (rund 440.000 Arbeiten) etwa 160 US-$, danach etwa 20–40 US-$ pro Monat **[S]** |
| **OpenAlex Snapshot** | kostenlos über AWS Open Data **[F]** (3) | CC0 | Ab Skalierung (mehrere Herkunftsfelder) günstiger als die API; Aktualisierung im kostenlosen Tarif vierteljährlich |
| **OpenAlex Member / Member+** | 5.000 bzw. 10.000 US-$ pro Jahr; Member+ mit täglicher Synchronisierung **[F]** (1) | CC0 | Ab 2028/29, wenn Kunden tägliche Aktualität brauchen |
| Abstracts in OpenAlex | — | OpenAlex liefert Abstracts aus rechtlichen Gründen nur als invertierten Index **[F]** (4); rund 40 % der Werke haben keines **[F]** (5) | **Nicht anzeigen und nicht weitergeben.** Nur abgeleitete Textmerkmale (TF-IDF-Vektoren) intern nutzen. Kommerzielles Text- und Data-Mining ist nach § 44b UrhG zulässig, solange kein maschinenlesbarer Nutzungsvorbehalt besteht **[F]** (35); Rechtsgutachten vor Produktstart |
| Semantic Scholar API | — | Lizenz beschränkt die Nutzung auf nicht kommerzielle Zwecke; kommerziell nur mit gesonderter Lizenz **[F]** (32) | Nicht verwenden ohne Lizenz |
| Patent-Zitationen „Reliance on Science“ | — | neuere Versionen CC BY-NC, kommerziell nur nach Absprache **[F]** (33) | Für das Patent-Outcome (später) Lizenz nötig |
| The Lens | institutionelle Toolkits | Eigentümerwechsel im Juni 2026; Konditionen nicht abschließend geklärt **[F]** (34) | Beobachten; möglicher Partner (SPIE ist eine Optik-Fachgesellschaft) |
| Scopus, Web of Science | hoch | restriktive Lizenzen für Weiterverwendung | Nicht nötig; der Vorteil offener Daten ist Teil der Positionierung |

**Öffentliche Zugänglichkeit ist nicht gleich uneingeschränkter kommerzieller Nutzbarkeit.** Für OpenAlex-Metadaten ist die kommerzielle Nutzung durch CC0 gedeckt. Für Texte Dritter (Abstracts) gilt das Urheberrecht der Verlage. Für Daten über Personen (Autorennamen, Publikationshistorien) gilt die DSGVO.

**Datenschutz.** Autorennamen und Publikationshistorien sind personenbezogene Daten, auch wenn sie öffentlich sind. Die Verarbeitung für ein B2B-Analyseprodukt lässt sich voraussichtlich auf berechtigtes Interesse stützen. Erforderlich sind eine Interessenabwägung, Informationen nach Art. 14 DSGVO, ein Verfahren für Widersprüche und eine Auftragsverarbeitungsvereinbarung mit Kunden. Im MVP werden Personen nicht gerankt, nicht bewertet und nicht als Suchobjekt angeboten. Signale wie „Team hat in Ihrem Zielgebiet publiziert“ erscheinen auf Ebene der Arbeit. Ein Einsatz zur Bewertung von Personen, etwa bei Einstellungen, wird vertraglich ausgeschlossen. Eine solche Nutzung könnte nach dem AI Act in eine Hochrisiko-Kategorie fallen. Kosten für eine anwaltliche Prüfung von Urheberrecht, DSGVO und Nutzungsbedingungen: rund 5.000–10.000 € **[S]**.

**Abhängigkeit von OpenAlex.** OpenAlex hat 2026 den API-Zugang auf ein nutzungsbasiertes Preismodell umgestellt **[F]** (6). Weitere Änderungen sind möglich. Absicherung: (1) Die Daten sind CC0, eine eigene Kopie ist jederzeit erlaubt. (2) Der Snapshot bleibt kostenlos. (3) Der Pipeline-Code kapselt die Quelle, sodass Crossref als Teilersatz für Referenzen und Metadaten denkbar ist. (4) Ein Member-Vertrag sichert ab 2028 Support und Mitsprache.

## 10.4 Langfristige technische Roadmap

| Phase | Zeitraum | Technischer Schwerpunkt |
|---|---|---|
| 0 | Dez 2026 – Jan 2027 | Forschung abschließen: Freeze, OSF-Registrierung (RQ2, prospektive Prognosen), Bestätigungslauf nach Forschungsplan; Produkt-Datenordner anlegen |
| 1 | Jan – Mär 2027 | Validierung: Zeitmaschinen-Demo aus gespeicherten Daten; Concierge-Radare für 2–3 Zielgebiete mit kleinem Abruf |
| 2 | Apr – Jun 2027 | MVP: Bewertungskohorte, Stichtage, Bündel, Radar-Web-Anwendung, Trefferbilanz |
| 3 | Jul – Dez 2027 | Piloten, Härtung, Monitoring, erste Lizenzen; prospektive Trefferbilanz läuft |
| 4 | 2028 | Weitere Herkunftsfelder (Informatik, Chemie, Werkstoffe, Ingenieurwesen); Snapshot-Pipeline; Analogien; Fokusfilter auf Topic-Ebene; Datenfeed für einen Plattformpartner |
| 5 | 2029+ | Online-Prognose für einzelne Arbeiten und Manuskripte (Kostenstufen, Studenten-Modelle aus der Spezifikation); Ankunftspfade; Patent-Outcome mit lizenzierten Daten; Verlags- und Förderer-Editionen |


# 11. Go-to-Market und Kundengewinnung

## 11.1 Die ersten zehn potenziellen Kunden erreichen

| Weg | Vorgehen | Erwartung **[H]** |
|---|---|---|
| **Eigenes Netzwerk** | Professorinnen und Professoren, Betreuende, Alumni mit Industriekontakten; Industriepartner von Lehrstühlen in Physik und angewandter Mathematik | 10–15 warme Kontakte, 5–8 Gespräche |
| **Transfer- und Gründungsservice der Hochschule** | Vermittlung an Industriepartner; EXIST-Antrag | 3–5 Einführungen |
| **Branchen- und Clusterorganisationen** | Photonik-, Halbleiter- und Quantennetzwerke (z. B. regionale Photonik-Cluster, Branchenverbände der Optik-Industrie, Quanten-Initiativen); Vortragsangebot „Welche Physik kommt in Ihrer Branche an?“ | 1–2 Vorträge, 5–10 Kontakte |
| **Direktansprache auf LinkedIn und per E-Mail** | Rollen „Technology Scout“, „Head of Technology Scouting“, „Innovation Manager“, „Corporate Research“ in Zielunternehmen; personalisiert mit einem Beispiel aus *ihrem* Feld | 8–12 % Antwortquote |
| **Inhalte** | Vierteljährlicher öffentlicher „Transfer-Watch“ (z. B. „10 Physikarbeiten, die 2027 in der Medizintechnik ankommen“) mit offener Nachprüfung im Folgejahr | Glaubwürdigkeit; eingehende Anfragen ab Ausgabe 2–3 |
| **Messen** | Fachmessen der Photonik und Industrie mit Forschungsbezug als Besucher (Gesprächstermine vorab vereinbaren) | 5–10 Gespräche je Messe |

**Rollen, die angesprochen werden:** Leitung Technology Scouting oder Technology Intelligence, Leitung Vorentwicklung oder Corporate Research, CTO-Office; bei Instituten Geschäftsfeldentwicklung und Institutsleitung.

## 11.2 Erstkontakt (Vorlage)

> Betreff: Welche Physik kommt 2027 in [Zielgebiet] an?
>
> Guten Tag Frau [Name],
>
> wir haben an [Universität] ein Prognosemodell entwickelt und an 42.000 Arbeiten rückblickend getestet. Es sagt voraus, welche Arbeiten aus Mathematik und Physik in den nächsten 12–36 Monaten in einem bestimmten Anwendungsfeld aufgegriffen werden. Im obersten Prozent seiner Rangliste lagen 44 % der Arbeiten, die im Folgejahr tatsächlich erstmals aus dem Zielfeld zitiert wurden. Ein reiner Textabgleich fand 30 %.
>
> Für [Zielgebiet, z. B. Electronic, Optical and Magnetic Materials] habe ich eine Rückschau vorbereitet: Was hätte Ihr Team Ende 2016 auf dem Radar gehabt, und was ist davon 2017 tatsächlich angekommen? Hätten Sie 25 Minuten, um sich das anzusehen und mir zu sagen, ob so etwas in Ihrem Scouting hilft? Es geht um Ihr Feedback, nicht um einen Verkauf.
>
> Viele Grüße, [Name]

## 11.3 Den Nutzen demonstrieren

1. **Zeitmaschinen-Demo** (aus vorhandenen Daten, ohne neue Abrufe): Die Rangliste zum Stichtag 31.12.2016 für das Zielgebiet des Gesprächspartners; markiert sind die Arbeiten, die 2017 tatsächlich ankamen. Daneben steht die Liste „nur Text“. Hinweis: Die Demo stammt aus einer Stichprobe; sie illustriert und beweist nichts.
2. **Concierge-Radar** (nach dem Erstgespräch, mit kleinem Abruf): ein aktuelles Radar für ein Zielgebiet des Interessenten, manuell kuratiert, als PDF und Excel.
3. **Verblindeter Relevanztest im Pilot:** Der Kunde bewertet gemischte Listen aus Radar und Textabgleich, ohne die Herkunft zu kennen (Validierungsplan, Experiment E4).

## 11.4 Pilotangebot

- **Umfang:** 3 Monate, bis zu 3 Zielgebiete, Rückblick-Analyse für diese Gebiete, 3 Monatsradare, Auftakt- und Abschlussworkshop.
- **Preis:** 9.500 € netto; bei Jahresvertrag innerhalb von 60 Tagen voll anrechenbar. Für die ersten zwei Designpartner sind 4.500 € gegen das Recht auf eine namentliche Referenz möglich.
- **Erfolgskriterien, vorab gemeinsam festgelegt:** z. B. „mindestens 25 % der gemeldeten Arbeiten werden als relevant *und* neu für uns bewertet“ und „Radar schlägt die Textliste im Blindtest“.
- **Ergebnis:** Abschlussbericht mit Messwerten; Angebot für die Jahreslizenz.

## 11.5 Vertriebskanäle und Partnerschaften

| Kanal | Rolle | Zeitpunkt |
|---|---|---|
| Gründergeführter Direktvertrieb | einziger Kanal bis Ende 2027 | ab Q1 2027 |
| Anwendungsorientierte Forschungsinstitute | Designpartner, Referenzen, später Wiederverkauf an deren Industriekunden | ab Q1 2027 |
| Scouting- und Innovationsplattformen (z. B. ITONICS, Mergeflow) | Datenfeed als Zusatzmodul; Umsatzbeteiligung | ab 2028, nach Leistungsnachweis |
| OpenAlex | Member-Vertrag, Sichtbarkeit in der Community, Datenqualitäts-Feedback | ab 2028 |
| Research-Intelligence-Anbieter (Digital Science, Clarivate, Elsevier) | Integrations- oder Lizenzpartner; möglicher Käufer | ab 2029 |
| Fachgesellschaften und Verlage in Physik und Optik | Pilotprojekte für das Paper-Profil | ab 2028 |

## 11.6 Der 90-Tage-Plan im Überblick

Details, Gesprächsleitfaden und Experimentprotokolle stehen in `validation_plan.md`.

| Woche | Fokus | Messbares Ziel |
|---|---|---|
| 1–2 | Zeitmaschinen-Demo, Zielliste (80 Organisationen, 150 Kontakte), Leitfaden | Demo für 6 Zielgebiete fertig |
| 3–6 | Problem-Interviews | 20 Gespräche, davon ≥ 12 in der Industrie |
| 5–9 | Demos und Concierge-Radare | 10 Demos, 4 Concierge-Radare |
| 8–12 | Pilotangebote, Blindtest | 5 Angebote, 3 bezahlte Piloten oder unterschriebene Absichtserklärungen mit Budget |
| 13 | Entscheidung | Weiter / Umpositionieren / Stoppen nach den Kriterien unten |

**Entscheidungskriterien am Tag 90:**

- **Weiterentwickeln**, wenn *alle* folgenden Bedingungen erfüllt sind:
  - ≥ 3 bezahlte Piloten oder Absichtserklärungen mit Budget (Summe ≥ 15.000 €);
  - ≥ 60 % der Interviewten bewerten das Problem mit ≥ 4 von 5;
  - im Concierge-Blindtest ist die Quote „relevant und neu“ beim Radar mindestens 1,5-mal so hoch wie bei der Textliste;
  - ≥ 3 Organisationen nennen eine Zahlungsbereitschaft von ≥ 15.000 € pro Jahr.
- **Umpositionieren**, wenn das Problem bestätigt ist (≥ 50 % mit ≥ 4 von 5), die Industrie aber nicht zahlt, während Institute, Verlage oder Förderer stärker ziehen (≥ 2 Absichtserklärungen dort). Dann wechselt das Segment bei gleicher Technologie.
- **Stoppen bzw. als Forschung weiterführen**, wenn < 1 bezahlter Pilot zustande kommt, das Problem im Mittel < 3 von 5 bewertet wird *und* der Blindtest keinen Vorsprung gegenüber Text zeigt.


# 12. Finanzplanung

Alle Werte netto in Tausend Euro. Die vollständigen Annahmen, Tabellen bis 2031 und Stresstests stehen in `financial_model.md`; gerechnet wird mit `analysis/fin_model.py` und `analysis/sens.py`. Es handelt sich um Szenarien aus Annahmen **[S]**, nicht um Prognosen.

## 12.1 Zwei Finanzierungswege

**Bootstrapping:** Die Gründung erfolgt im Januar 2027. Von April 2027 bis März 2028 läuft ein EXIST-Gründungsstipendium mit 2 × 2.500 € pro Monat, 30.000 € Sachmitteln und 5.000 € Coaching **[F]** (Quelle 30). Ab April 2028 zahlen sich die Gründer bescheidene Gehälter (48.000 € brutto, ab 2029 54.000 €). Eine erste Einstellung folgt Mitte 2029, und zwar nur, wenn der ARR ≥ 300.000 € beträgt.

**Externe Finanzierung:** Wie beim Bootstrapping, zusätzlich eine Pre-Seed-Runde über 900.000 € im ersten Quartal 2028. Voraussetzung sind die Go-Kriterien und mindestens drei zahlende Kunden. Mögliche Geldgeber sind Business Angels, regionale Seed-Fonds und der High-Tech Gründerfonds, der als Erstinvestor typischerweise 1–3 Mio. € investiert **[F]** (Quelle 31); 900.000 € liegen damit am unteren Rand. Ab April 2028 arbeiten vier, Ende 2029 sechs bezahlte Personen.

## 12.2 Drei-Jahres-Planung (2027–2029)

| | Bootstrapping 2027 | 2028 | 2029 | Finanziert 2027 | 2028 | 2029 |
|---|---:|---:|---:|---:|---:|---:|
| Abo-Kunden Jahresende | 3 | 11 | 21 | 3 | 15 | 34 |
| Ø ARR je Kunde | 19 | 19 | 20 | 19 | 21 | 22 |
| **ARR Jahresende** | **58** | **199** | **430** | **58** | **305** | **758** |
| **Umsatz** | **61** | **218** | **423** | **70** | **290** | **662** |
| davon Piloten und Studien | 46 | 93 | 120 | 56 | 112 | 149 |
| Bruttomarge | 86 % | 91 % | 93 % | 86 % | 91 % | 93 % |
| Personal (inkl. EXIST-Stipendien) | 45 | 102 | 173 | 45 | 232 | 412 |
| Sachkosten | 27 | 45 | 59 | 27 | 104 | 175 |
| Provisionen | 0 | 0 | 0 | 0 | 20 | 36 |
| **Operatives Ergebnis (EBIT)** | **−11** | **71** | **191** | **−2** | **−66** | **39** |
| Zuschüsse (EXIST) | 71 | 24 | 0 | 71 | 24 | 0 |
| Eigenkapital | 12,5 | 0 | 0 | 12,5 | 900 | 0 |
| **Kassenbestand Jahresende** | **73** | **167** | **359** | **82** | **940** | **979** |
| Bezahlte Köpfe Jahresende | 0 | 2 | 3 | 0 | 4 | 6 |

**Lesehilfe.**

- Die EXIST-Stipendien fließen an die Gründer, nicht an die GmbH. Sie sind zur Transparenz als Personalkosten *und* als Zuschuss gebucht, also kassenneutral.
- Ohne EXIST müsste der Lebensunterhalt der Gründer 2027 anders gedeckt werden. Das wären rund 45.000 € zusätzlicher Finanzierungsbedarf.
- Die Bruttomarge ist hoch, weil Daten und Rechenleistung billig sind. Sie berücksichtigt externe Lieferkosten von Piloten und Studien, aber nicht die Arbeitszeit der Gründer; diese steckt im Personal.

![Kassenbestand zum Jahresende in drei Fällen.](figures/fig_cash.png)

## 12.3 Cash-Bedarf

| Fall | Tiefster Kassenstand bis 2031 | Bewertung |
|---|---:|---|
| Bootstrapping, kapazitätsbegrenzte Nachfrage | +73 T€ (Ende 2027) | Tragfähig, wenn EXIST bewilligt wird und 2027 drei Piloten zustande kommen |
| Bootstrapping, konservative Nachfrage | +57 T€ | Tragfähig, aber Gründergehälter bleiben bis 2031 niedrig; das Geschäft bleibt sehr klein |
| Finanziert, realistische Nachfrage | +82 T€ | Die Finanzierung beschleunigt den ARR 2031 von 1,0 auf 2,1 Mio. € |
| **Finanziert, aber konservative Nachfrage** | **−601 T€ (2031)** | **Die Kasse wird 2030 negativ**, wenn Personal nach Plan statt nach Nachfrage eingestellt wird |

**Konsequenz:** Externes Kapital erst aufnehmen, wenn die Nachfrage belegt ist. Danach Einstellungen an ARR-Schwellen koppeln. Vorgeschlagene Regel: Die dritte Person kommt ab 250.000 € ARR, die fünfte ab 600.000 €, Vertriebsstellen erst bei einer Pilot-Konversionsrate ≥ 40 %.

Im Jahresverlauf liegt der Tiefpunkt der Kasse vor Eingang der ersten Pilotzahlungen im zweiten Quartal 2027. Gedeckt wird er durch die Stammeinlage (12.500 € der 25.000 €) und die EXIST-Sachmittel. Ein Gesellschafterdarlehen von 10.000–15.000 € als Reserve ist sinnvoll **[S]**.

## 12.4 Wichtigste Unsicherheiten

![Auswirkung einzelner Annahmen auf den ARR Ende 2029 im Szenario „realistisch, finanziert“.](figures/fig_sensitivity.png)

1. **Zeitpunkt des Vertriebsstarts** ist der größte Hebel. Ein Jahr Verzug senkt den ARR 2029 von 758 auf 305 T€. Die 90-Tage-Validierung und frühe Piloten sind deshalb wichtiger als Produktpolitur.
2. **Zahl der Neukunden:** ±30 % ergeben 531 bzw. 986 T€.
3. **Preisniveau:** ±20 % ergeben 606 bzw. 910 T€. Ob 24.000 € pro Team erzielbar sind, ist unbelegt **[H]**.
4. **Kündigungsquote:** über drei Jahre ein kleiner Hebel (713–780 T€), langfristig aber entscheidend für den Unternehmenswert.
5. **Gründerkapazität:** Im Bootstrapping tragen zwei Personen Produkt, Daten, Vertrieb und Verwaltung. Fällt eine Person aus oder fehlt eine vertriebsstarke Mitgründungsperson, gilt praktisch das konservative Szenario.


# 13. Risiken und kritische Erfolgsfaktoren

Eintrittswahrscheinlichkeit (W) und Schaden (S) von 1 (gering) bis 5 (hoch). Die Spalte „Herkunft“ unterscheidet Risiken, die **bereits in der Forschung sichtbar** sind (F), von solchen, die **erst im kommerziellen Betrieb** entstehen (K).

| # | Risiko | Herkunft | W | S | W×S | Gegenmaßnahme |
|---|---|:--:|:--:|:--:|:--:|---|
| R1 | **Prognosegüte auf unberührten Daten schlechter** als in den Entwicklungs-Testjahren (PD-1: Testjahre waren sichtbar) | F | 2 | 4 | 8 | Bestätigungsjahre 2019–2021 nach Freeze öffnen (Forschungsplan); prospektive Prognosen 2027 hinterlegen; Verkaufsaussagen erst nach Bestätigung mit Zahlen versehen |
| R2 | **Stellvertreter-Problem:** „zitiert aus Feld *g*“ ist für Scouts nicht gleich „relevant für uns“ | K | 3 | 5 | **15** | Verblindeter Relevanztest vor jeder Investition (E4); Fokusfilter; Kundenrückmeldung als zweites Trainingssignal; Ausweichsegmente P2/P3, für die Zitation selbst die Zielgröße ist |
| R3 | **Fehlende Zahlungsbereitschaft:** „interessant, aber nicht budgetiert“ | K | 3 | 5 | **15** | Bezahlte Piloten statt kostenloser Tests; Preis unter Beschaffungsschwellen; harte Abbruchkriterien am Tag 90 |
| R4 | **Lange Verkaufszyklen** in Konzernen und öffentlichen Einrichtungen | K | 4 | 3 | 12 | Piloten unter 15.000 €; Institute als schnellere Designpartner; Bootstrapping, bis der Zyklus bekannt ist |
| R5 | **Starke Wettbewerber** bauen Ähnliches (Clarivate und Elsevier „Emerging Topics“, Scientifiq.ai, Scouting-Plattformen mit KI) | K | 3 | 3 | 9 | Fokus auf das *Wohin* je Arbeit und auf eine offengelegte Trefferbilanz; Partnerschaft statt Konkurrenz mit Plattformen; Übernahme als möglicher Ausgang |
| R6 | **Abdeckung nur Mathematik und Physik** begrenzt den Markt | F | 5 | 3 | **15** | Einstiegssegment passend gewählt; Erweiterung ab 2028 je Feld mit eigener Validierung |
| R7 | **Datenqualität:** fehlende Abstracts (37 % der Mathematik-, 26 % der Physikartikel in der Stichprobe), fehlende Referenzen (rund 13 %), Klassifikatorwechsel im Oktober 2026 (nur 37 % behalten das Subfeld) | F | 4 | 3 | 12 | Lücken kennzeichnen statt imputieren (bereits Praxis); Robustheitsprüfung alter gegen neuer Klassifikator vor Produktstart; Prognosen je Datenqualitätsklasse auswerten |
| R8 | **Abhängigkeit von OpenAlex** (Preis- oder Zugangsänderungen; Umstellung auf Nutzungspreise 2026) | K | 3 | 3 | 9 | CC0 erlaubt eigene Kopie; Snapshot-Pipeline; Member-Vertrag; Quelle im Code gekapselt |
| R9 | **Recht:** Urheberrecht an Abstracts, TDM-Nutzungsvorbehalte, DSGVO für Autorendaten, Missbrauch zur Personenbewertung | K | 2 | 4 | 8 | Abstracts nie anzeigen; Rechtsgutachten; DSGVO-Konzept; Nutzungsausschluss für Personalentscheidungen |
| R10 | **Erklärbarkeit und Überinterpretation:** Kunden lesen 4 % als „sicher“ oder Kanalbeiträge als Ursachen | F/K | 3 | 4 | 12 | Darstellungsregeln (Abschnitt 9.4); Schulung im Pilot-Workshop; Basisraten-Vergleich statt nackter Zahlen |
| R11 | **Niveauverschiebungen und Kalibrierungsdrift** (2016: alle Modelle 11–16 % zu niedrig; Horizont 3: bis 29 %) | F | 4 | 2 | 8 | Rangfolge statt absoluter Zahlen als Hauptausgabe; quartalsweise Kontrolle beobachtet/erwartet; jährliche Nachkalibrierung |
| R12 | **Übertragbarkeit von der Stichprobe auf die Grundgesamtheit:** Training auf einer nach Zitationen von 2026 geschichteten Stichprobe | F | 3 | 3 | 9 | Gewichte sind korrekt hergeleitet; Abnahmetest der Kalibrierung auf einer ungeschichteten Kohorte eines vollständig beobachteten Jahres (Gate G2) |
| R13 | **Hohe Kosten oder Rechenaufwand der Aktualisierung** bei Wachstum | K | 2 | 2 | 4 | Daten kosten Cent-Beträge; Speicherbedarf durch Streaming lösen; Snapshot ab mehreren Feldern |
| R14 | **Konflikt Forschung ↔ Produkt** (versiegelte Outcomes, Bestätigungsjahre, Zeit des Gründungsteams) | F | 3 | 4 | 12 | Reihenfolge nach Abschnitt 1.6; getrennte Datenordner; Universitätsabgabe hat Vorrang |
| R15 | **Team:** eine technische Gründungsperson ohne vertriebsstarke Partnerin oder Partner; Doppelbelastung mit Studium | K | 4 | 5 | **20** | Vertriebsstarke Mitgründerin oder starken Mitgründer suchen (wichtigste Personalentscheidung); EXIST für Vollzeit; Beirat aus der Scouting-Praxis |
| R16 | **Selbstverstärkung:** Weit verbreitete Prognosen könnten das Zitierverhalten beeinflussen | K | 1 | 2 | 2 | Bei geringer Verbreitung vernachlässigbar; Evaluation auf nicht gemeldeten Arbeiten möglich |

**Kritische Erfolgsfaktoren** (in dieser Reihenfolge):

1. Eine verkaufsstarke zweite Person im Gründungsteam.
2. Belegte Relevanz für Scouts in einem Blindtest.
3. Erste drei bezahlte Piloten in 2027.
4. Eine öffentliche, prospektive Trefferbilanz.
5. Disziplin, nichts außerhalb des MVP zu bauen, bevor die Nachfrage belegt ist.

# 14. Langfristige Unternehmensstrategie (drei bis fünf Jahre)

## 14.1 Wachstumspfad

| Phase | Zeitraum | Ziel | Was hinzukommt | Wirtschaftliche Begründung |
|---|---|---|---|---|
| **Einstieg** | 2027 | 3–5 Designpartner, 3 zahlende Kunden | Radar-MVP für Mathematik und Physik | Belegt Zahlungsbereitschaft; liefert Rückmeldedaten |
| **Fokussiertes Wachstum** | 2028 | 10–15 Kunden, deutschsprachiger Raum und Benelux | Herkunftsfelder Informatik, Chemie, Werkstoffe, Ingenieurwesen; Analogien; Datenfeed für einen Plattformpartner | Jedes zusätzliche Herkunftsfeld vergrößert den adressierbaren Industriemarkt; Informatik ist bereits auditiert |
| **Europa und Plattform** | 2029 | 30+ Kunden, ARR 0,5–0,8 Mio. € | Online-Prognose für einzelne Arbeiten; Verlags-Edition (Paper-Profil für Portfolios); Förderer-Edition (Portfolio-Prognosen) | Höherer ACV im Enterprise-Geschäft; zweiter und dritter Kundentyp ohne neues Kernmodell |
| **Prognoseschicht** | 2030–2031 | ARR 1–2 Mio. € (realistisch) | Patent- und Technologie-Outcome mit lizenzierten Daten; Ankunftspfade (RQ2) für Transferstellen; API für Research-Intelligence-Anbieter | Näher am kommerziellen Kundennutzen; Integrationen erhöhen die Wechselkosten |

**Vergleichbare Wege.** Kleine, datengetriebene Anbieter haben im Research-Intelligence-Markt auf ähnliche Weise Fuß gefasst:

- Altmetric begann 2011 als Nebenprojekt, lieferte Kennzahlen auf Artikelebene zunächst an Verlage und wurde 2012 Teil von Digital Science **[F]** (Quelle 37).
- Overton verkauft Zitationen in Politikdokumenten an Hochschulen und bepreist nach Publikationsvolumen **[F]** (Quelle 36).

Beide zeigen, dass ein enges, gut gemessenes Signal ein eigenständiges Geschäft tragen kann. Beide zeigen aber auch, dass die Größe solcher Geschäfte begrenzt bleibt, solange sie ein Signal und keine Plattform sind.

## 14.2 Wettbewerbsvorteil aufbauen

- **Zeit als Vorteil:** Jeder Monat mit veröffentlichten und später geprüften Prognosen verlängert eine Trefferbilanz, die Wettbewerber nicht nachholen können.
- **Rückmeldedaten:** Kundenbewertungen „relevant / nicht relevant“ werden über die Jahre zu einem Datensatz, den nur Transfer-Radar besitzt. Er erlaubt Modelle, die nicht nur Zitation, sondern Industrierelevanz vorhersagen.
- **Methodenkompetenz:** Kalibrierung, zeitlich saubere Evaluation und Kanal-Zerlegung sind schwer zu kopieren und bei großen Anbietern selten Kernkompetenz.
- **Offene Daten als Kostenvorteil:** Es gibt keine Lizenzgebühren an Datenmonopole. Gegenüber Plattformen ist das Unternehmen deshalb ein neutraler Partner.

## 14.3 Wertvolle Kompetenzen und Partnerschaften

| Kompetenz oder Partner | Warum langfristig wertvoll |
|---|---|
| Modelle für Wissenstransfer über Feldgrenzen hinweg | Kern des Produkts; Übertragbarkeit auf Patente, Normen und Politikdokumente |
| Laufend gepflegte Kohorte mit Merkmalen für alle Felder | Basis für jede weitere Prognose; nach Aufbau billig zu betreiben |
| OpenAlex (Member) | Datenqualität, Frühinformation über Änderungen |
| Scouting-Plattformen | Vertrieb ohne eigene große Salesorganisation |
| Fachgesellschaften in Physik und Optik | Zugang zu Verlagen und Industrie; SPIE besitzt inzwischen The Lens (34) |
| Research-Intelligence-Konzerne | Integrations- oder Übernahmepartner |

## 14.4 Was bewusst nicht verfolgt wird

- Eine allgemeine „KI für Wissenschaft“-Plattform mit Chat, Literaturzusammenfassung und Schreibhilfe: Der Markt ist besetzt (Elicit, Undermind, Jenni AI und andere), der eigene Vorteil fehlt.
- Bewertung von Forschenden oder Institutionen: Das widerspricht der Bewegung für verantwortliche Forschungsbewertung (CoARA) **[F]** (Quelle 38), birgt Rechtsrisiken und würde das Vertrauen der wissenschaftlichen Partner zerstören.
- Vorhersage von „Durchbrüchen“ oder Themen-Hypes: Dafür gibt es keine belegte Modellgrundlage.


# 15. Strategische Entscheidung und klare Empfehlung

**1. Ist aus dem Forschungsprojekt realistisch ein Unternehmen entwickelbar?**
Ja, unter drei Bedingungen:

- Es wird als **spezialisierter B2B-Anbieter** einer Prognoseschicht aufgebaut, nicht als allgemeine Plattform „zur Vorhersage der Wissenschaft“.
- Die Gründung startet erst nach dem Abschluss des Universitätsprojekts.
- In den ersten 90 Tagen wird belegt, dass zahlende Kunden das Signal nutzen.

Die Technologie ist der stärkste Teil des Vorhabens: rückblickend sauber getestet, kalibriert, erklärbar, billig zu betreiben. Der schwächste Teil ist der unbelegte Zusammenhang zwischen „wird im Feld zitiert“ und „ist für Kunden relevant“. Realistisch ist ein profitables Nischenunternehmen mit 1–2 Mio. € ARR nach fünf Jahren und einer plausiblen Übernahmeperspektive. Ein Venture-Fall ist es nur, wenn die Expansion auf alle Felder und Patente gelingt.

**2. Welches konkrete Produkt sollte zuerst entstehen?**
Das **Transfer-Radar**: monatliche, begründete und kalibrierte Ranglisten neuer Arbeiten aus Mathematik und Physik, die in den nächsten 12–36 Monaten in den vom Kunden gewählten Zielgebieten ankommen. Dazu gehören das Paper-Profil und eine offengelegte Trefferbilanz.

**3. Welche Zielgruppe zuerst?**
Technologie-Scouting- und Vorentwicklungsteams in physik- und mathematiknahen Hightech-Unternehmen im deutschsprachigen Raum. Anwendungsorientierte Forschungsinstitute dienen als Designpartner mit demselben Produkt.

**4. Welches Geschäftsmodell?**
Ein bezahlter Pilot (9.500 €, anrechenbar) geht in eine Jahreslizenz über (Institut 9.600 €, Team 24.000 €, Enterprise ab 48.000 €). Studien dienen nur als Türöffner. Es gibt kein Self-Service-Abo, kein API-first und keine Beratung als Hauptgeschäft.

**5. Welcher Use Case bestimmt das MVP?**
„Zeig mir jeden Monat die 20–50 Arbeiten aus Mathematik und Physik, die am wahrscheinlichsten als Nächstes in meinem Anwendungsfeld aufgegriffen werden, und warum.“

**6. Welche Funktionen müssen dafür entwickelt werden?**

1. Laufende Bewertung aller Mathematik- und Physikartikel der letzten 24 Monate (neuer Harvest-Modus, monatliche Aktualisierung).
2. Prognosen zu beliebigen Stichtagen mit dem kalibrierten M1 als versioniertes Bündel.
3. Radar-Ansicht mit Spannen, Basisraten-Vielfachem, Klartext-Signalen und Datenqualität.
4. Paper-Profil.
5. Trefferbilanz je Zielgebiet.
6. Mandantenfähiger Login und Export.
7. Protokoll aller ausgegebenen Prognosen.
8. Soll-Funktionen: Fokusfilter, Rückmeldung, E-Mail.

**7. Was sollte ausdrücklich noch nicht gebaut werden?**
Manuskript-Upload und Online-Prädiktor, LLM-Chat, Embeddings, Feldpaar-Flüsse, Ankunftspfade (RQ2), Themen-Emergenz-Prognosen, weitere Herkunftsfelder (vor 2028), API, SSO, Bewertung von Personen, Microservices und eigene Klassifikatoren.

**8. Wie viel Zeit und Geld bis zum marktfähigen MVP?** **[S]**

- **Zeit:** rund sechs Monate ab Januar 2027, davon drei Monate Validierung parallel zu Vorarbeiten und drei Monate Bau. Der Aufwand liegt bei 26–30 Personenwochen, also etwa 1,5 Vollzeitkräften.
- **Externe Kosten** bis zum Pilotstart: etwa 20.000–35.000 €. Darin enthalten sind Recht und Datenschutz (8.000–12.000 €), Gründung und Steuerberatung (3.000–5.000 €), Infrastruktur und Daten (2.000–4.000 €), Reisen und Messen (5.000–10.000 €) sowie Software (1.000–2.000 €).
- **Lebensunterhalt** der Gründer: im besten Fall über EXIST (2 × 2.500 € pro Monat).
- **Zu Marktgehältern** voll gerechnet entspräche das MVP etwa 110.000–140.000 €.

**9. Größte offene Fragen vor einer größeren Investition**

1. Halten Scouts die Radar-Meldungen in einem Blindtest für deutlich relevanter als eine Textliste?
2. Zahlen mindestens drei Organisationen ≥ 15.000 € pro Jahr?
3. Bestätigt sich die Prognosegüte auf den Bestätigungsjahren 2019–2021 und auf einer ungeschichteten Kohorte?
4. Funktionieren monatliche Stichtage so gut wie die jährlichen?
5. Wie lang ist der Verkaufszyklus tatsächlich?
6. Sind die Rechtsfragen geklärt (Abstracts, TDM, DSGVO)?
7. Findet sich eine vertriebsstarke Mitgründerin oder ein vertriebsstarker Mitgründer?

**10. Die nächsten fünf konkreten Schritte**

| # | Schritt | Wann | Ergebnis |
|---|---|---|---|
| 1 | **Universitätsprojekt abschließen** und keine Produktarbeit davor beginnen | bis 16.12.2026 | Abgabe, Präsentation |
| 2 | **Forschungsintegrität sichern:** Modell-Freeze; RQ2 und prospektive Prognosen 2027 auf OSF registrieren; Bestätigungslauf nach eigener Freigabe; Produkt-Datenordner anlegen | Dezember 2026 – Januar 2027 | Saubere Trennung; zeitgestempelte Prognosen als späterer Leistungsnachweis |
| 3 | **Zeitmaschinen-Demo und Ein-Seiten-Leistungsnachweis** aus den vorhandenen Ergebnissen bauen, ohne neue Abrufe | Januar 2027, 1–2 Wochen | Verkaufsmaterial für sechs Zielgebiete |
| 4 | **90-Tage-Validierung starten:** Zielliste mit 80 Organisationen, 20 Interviews, 10 Demos, 3 Pilotangebote | Januar – März 2027 | Entscheidung Weiter / Umpositionieren / Stopp nach den definierten Kriterien |
| 5 | **Gründungsgrundlagen:** EXIST-Antrag über den Gründungsservice der Hochschule; Suche nach einer vertriebsstarken Mitgründungsperson; Rechtsberatung zu TDM und DSGVO (rund 5.000 €) | ab Januar 2027 | Finanzierter Lebensunterhalt ab etwa April 2027; vollständiges Team |


# Anhang

## A. Glossar

| Begriff | Bedeutung |
|---|---|
| Kontakt | Erste zulässige Zitation einer Arbeit aus einem Zielgebiet (ohne Selbstzitationen) |
| Bestätigte Ankunft | Zitationen aus dem Zielgebiet durch zwei Werke ohne gemeinsame Autoren |
| Subfeld / Zielgebiet | Eines der 252 OpenAlex-Subfelder (z. B. „Electrical and Electronic Engineering“) |
| Skill | Verringerung des logarithmischen Prognosefehlers gegenüber einem Vergleichsmodell; 0,28 = 28 % weniger Fehler |
| Klimatologie (B0) | Vergleichsmodell, das nur typische Raten je Feldpaar und Alter kennt |
| Kalibrierung | Prognostizierte Wahrscheinlichkeiten stimmen mit beobachteten Häufigkeiten überein |
| Fangquote (Top x %) | Anteil aller tatsächlichen Ereignisse, die im obersten x % der Rangliste lagen |
| Präzision (Top N) | Anteil der N bestplatzierten Arbeiten, die tatsächlich ein Ereignis hatten |
| Ex ante | Nur Information, die bei Veröffentlichung feststeht (Team-Vorgeschichte, Referenzen, Text) |
| ARR | Annual Recurring Revenue: wiederkehrender Jahresumsatz aus laufenden Verträgen |
| ACV | Annual Contract Value: durchschnittlicher Jahreswert eines Vertrags |
| PD-1 | Protokollabweichung: Testjahre 2019–2021 wurden im Probelauf einmal eingesehen |

## B. Methodik der Zusatzauswertung „Radar-Sicht“

- **Eingabe:** `data/university/runs/eval_*/predictions.parquet` (kalibrierte Prognosen, `forecast = cal`), `normalized/targets.parquet` (Veröffentlichungsjahr, Feld), `normalized/subfields.parquet`.
- **Verfahren:** Je Lauf, Modell, Testjahr und Zielgebiet werden die Zeilen nach Prognose sortiert. Die kumulierten Stichprobengewichte ergeben den Anteil an der Grundgesamtheit. Eine Zeile zählt zum obersten x %, wenn die kumulierte Masse *vor* ihr kleiner als x % ist. Gepoolt wird über Zielgebiete und Testjahre (Summe der gewichteten Ereignisse).
- **Unsicherheit:** Poisson-Bootstrap über Arbeiten (500 Replikate) mit festen Schwellen. Das ist eine Näherung; die Schwellen werden nicht je Replikat neu bestimmt.
- **Skripte:** `analysis/radar.py`, `analysis/summ.py`, `analysis/boot2.py`. Die Laufzeit beträgt Sekunden. Es gibt keine Netzwerkanfrage, und im Projektordner wird nichts verändert.
- **Status:** explorativ, nicht vorregistriert, auf den Entwicklungs-Testjahren 2015–2018. Nicht Teil des Forschungsberichts.

## C. Quellen

**Eigenes Projekt** (Pfade relativ zu `/Users/canis/forecasting-scientific-ideas`):
`reports/final/executive_summary.md`; `reports/final/project_report_en.pdf` (Abschnitte Results, Patterns, Discussion, Limitations); `reports/final/analysis_inventory.md`; `reports/final/results/`; `docs/reports/current_model_explained.md`; `docs/model_explained.pdf` (Abschnitt „How the whole prediction process will eventually work“); `docs/decision_register.md`; `docs/reports/live_test_bericht.md` und `live_test2_bericht.md`; `docs/harvest_plan.md`; `logs/harvest_20261121.log`; `logs/final_progress.log`; Decisions-Log im Claude-Projekt „Research Forecasting“.

**Externe Quellen** (abgerufen am 24.11.2026):

1. OpenAlex: Pricing Overview. https://help.openalex.org/access/pricing/
2. OpenAlex: Example costs. https://help.openalex.org/access/example-costs/
3. OpenAlex: Snapshot. https://help.openalex.org/access/snapshot/ ; Download-Anleitung: https://help.openalex.org/tutorials/download-the-snapshot/
4. OpenAlex: Work attributes (abstract_inverted_index). https://help.openalex.org/data/works/attributes/
5. „OpenAlex: Features, advantages and limitations of an open database …“, arXiv:2512.16434. https://arxiv.org/abs/2512.16434
6. OpenAlex Blog: New Features and Usage-Based Pricing (Februar 2026). https://blog.openalex.org/openalex-api-new-features-and-usage-based-pricing/
7. Elsevier: SciVal Topics / Topic Prominence. https://www.elsevier.com/products/scival/overview/topic-prominence
8. Clarivate: Research Horizon Navigator. https://clarivate.com/blog/unlocking-emerging-topics-in-research-with-research-horizon-navigator
9. Clarivate: Pressemitteilung vom 22.10.2026 zu Web of Science Research Intelligence. https://clarivate.com/?p=292819
10. UK Find a Tender: UKRI-5448 SciVal and Scopus renewal (2025). https://www.find-tender.service.gov.uk/Notice/076339-2025
11. UK Find a Tender: DSIT Bibliometric data (2025). https://www.find-tender.service.gov.uk/Notice/054893-2025
12. Digital Science übernimmt Jenni AI (29.10.2026). https://www.unite.ai/?p=497221 ; Ontopic (25.03.2026): https://www.digital-science.com/press-releases/digital-science-acquires-ontopic/
13. Capterra: ITONICS Pricing. https://www.capterra.com/p/169061/ITONICS-Enterprise/
14. Capterra: Mergeflow. https://www.capterra.co.nz/software/217363/mergeflow
15. PricingSaaS: PatSnap. https://pricingsaas.com/companies/patsnap ; SoftwareFinder: PatSnap. https://softwarefinder.com/artificial-intelligence/patsnap
16. LP Information: Global Technology Scouting Software Market Growth 2025–2031. https://www.marketresearch.com/LP-Information-Inc-v4134/Global-Technology-Scouting-Software-Growth-39249693
17. WiseGuy Reports: Technology Scouting Software Market. https://www.wiseguyreports.com/reports/technology-scouting-software-market
18. Mordor Intelligence: Technology Scouting-as-a-Service Market. https://www.mordorintelligence.com/industry-reports/technology-scouting-as-a-service-market
19. Duke Fuqua Insights: „Can AI Predict the Commercial Value of the Next Scientific Breakthrough?“ (Juni 2025). https://www.fuqua.duke.edu/duke-fuqua-insights/can-AI-predict-commercial-value-next-scientific-breakthrough
20. Softwares.com: Elicit pricing (geprüft Oktober 2026). https://www.softwares.com/software/elicit/pricing
21. EveryDev: Undermind. https://www.everydev.ai/tools/undermind
22. Krenn et al. (2023): Forecasting the future of artificial intelligence … Nature Machine Intelligence 5, 1326. https://doi.org/10.1038/s42256-023-00735-0
23. Sourati & Evans (2023): Accelerating science with human-aware artificial intelligence. Nature Human Behaviour 7, 1682. https://doi.org/10.1038/s41562-023-01648-z
24. Gu & Krenn (2024): Forecasting high-impact research topics via machine learning on evolving knowledge graphs. arXiv:2402.08640. https://arxiv.org/abs/2402.08640
25. European Commission JRC: 2025 EU Industrial R&D Investment Scoreboard. https://iri.jrc.ec.europa.eu/data
26. Knowledge4Policy: The 2024 EU Industrial R&D Investment Scoreboard. https://knowledge4policy.ec.europa.eu/node/85955_da
27. Umweltbundesamt: Vergabebeschleunigungsgesetz, Direktaufträge bis 50.000 € (2026). https://www.umweltbundesamt.de/themen/gutachten-des-uba-zu-umweltanforderungen-bei
28. EXIST: Handreichung Vergabe (28.08.2026). https://exist.de/wp-content/uploads/2026/08/20260828_Hanreichung-Vergabe.pdf
29. CWTS Leiden Ranking Open Edition. https://open.leidenranking.com/
30. Förderdatenbank des Bundes: EXIST-Gründungsstipendium. https://www.foerderdatenbank.de/FDB/Content/DE/Foerderprogramm/Bund/BMWi/exist-gruendungsstipendium.html
31. Munich Startup: HTGF startet Seedfonds V (01.09.2026). https://www.munich-startup.de/news/htgf-neuer-seedfonds-v
32. Semantic Scholar API License Agreement. https://api.semanticscholar.org/license
33. Marx & Fuegi: Reliance on Science (Zenodo, Lizenzhinweis). https://zenodo.org/records/8278104
34. CASRAI: Cambia sells The Lens (2026). https://casrai.org/news/cambia-sells-the-lens-ownership-change-2026
35. CMS: Text und Data Mining nach dem neuen Urheberrecht (§ 44b UrhG). https://cms.law/de/deu/legal-updates/text-und-data-mining-nach-dem-neuen-urheberrecht
36. Overton: Pricing. https://overton.io
37. Digital Science: Support for Altmetric (2012). https://digital-science.com/?p=8235
38. Physics Today: Global movement to reform researcher assessment gains traction (CoARA). https://physicstoday.aip.org/news/global-movement-to-reform-researcher-assessment-gains-traction
39. Klavans & Boyack (2017): Research portfolio analysis and topic prominence. arXiv:1709.03453. https://arxiv.org/abs/1709.03453
