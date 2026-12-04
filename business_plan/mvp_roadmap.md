---
title: "Transfer-Radar – MVP- und Entwicklungsroadmap"
date: "Arbeitsfassung 1.0 – 24. November 2026"
lang: de-DE
---

# 1. Ziel und Abgrenzung

**Ziel des MVP:** Bis Ende Juni 2027 erhalten drei bis fünf Designpartner jeden Monat ein begründetes, kalibriertes **Transfer-Radar** für ihre Zielgebiete. Das Radar listet die Arbeiten aus Mathematik und Physik, die am wahrscheinlichsten in den nächsten 12 Monaten erstmals bzw. in den nächsten 36 Monaten bestätigt in diesen Gebieten aufgegriffen werden. Dazu kommen ein Paper-Profil und eine offengelegte Trefferbilanz.

**Erfolgsmaß des MVP:** Der Erfolg wird nicht an der Zahl der Funktionen gemessen. Er bemisst sich am Anteil der Meldungen, die Pilotkunden als **„relevant und neu für uns“** bewerten, und an der Konversion von Piloten in Lizenzen.

**Nicht Ziel des MVP:**

- Manuskript-Upload und Online-Prognose für beliebige Arbeiten;
- weitere Herkunftsfelder;
- LLM-Chat und Embeddings;
- API und SSO;
- Bewertung von Personen;
- Themen-Emergenz-Prognosen;
- Feldpaar-Flüsse und Ankunftspfade.

Die Begründung steht im Businessplan, Abschnitt 9.2.

**Voraussetzung:** Die Produktarbeit beginnt nach der Abgabe des Universitätsprojekts am 16. Dezember 2026. Sie verletzt keine Integritätsregel der Forschung: versiegelte Outcomes ab 2023, Bestätigungsjahre 2019–2021, Freigabe jeder Abrufstufe und jeder Ausgabe (Businessplan, Abschnitt 1.6).

# 2. Ausgangslage im Code: was weiterverwendet wird

| Vorhanden (`src/dfx/`, Stand 23.11.2026) | Verwendung im Produkt |
|---|---|
| `sources/openalex.py`: Client mit Cache (SQLite), Kostenbuch, Ausgabengrenzen, Offline-Modus | unverändert; eigener Produkt-Datenordner und eigenes Profil |
| `harvest.py`: Stufen targets, citers, refs, author_histories, sizes, atlas_text; Wiederaufnahme ohne Doppelabrufe | Stufen citers bis atlas_text wiederverwenden; **neuer Treiber** für die Bewertungskohorte statt der geschichteten Stichprobe |
| `panel.py`: Ereignisse (Kontakt, bestätigte Ankunft), Risikomengen, Labels mit Versiegelung | Ereignislogik unverändert; Stichtag statt Jahresende als Parameter |
| `features/blocks.py`: 35 Merkmale in 8 Blöcken, mit Prüfung auf Informationsgrenze | Definitionen unverändert; **neu:** Streaming-Aufbau je Arbeits-Batch |
| `glm.py` (`ChannelGLM`), `calibrate.py`, `sampling.py` | Training des Produktmodells, Kalibrierung, Kanalbeiträge, Support-Flags |
| `experiment.py`, `evaluate.py` (inkl. Schutz der Bestätigungsjahre) | Backtests, Trefferbilanz; der Schutzmechanismus bleibt aktiv |
| `store.py`, `dfx verify`, Prüfsummen, Backup-Skript | unverändert |
| 87 Tests, synthetisches Korpus (`sources/fake.py`) | Grundlage für Paritäts- und Regressionstests |
| `scripts/predict_new_papers.py` | Vorlage für den Batch-Scorer |
| Zusatzauswertung `analysis/radar.py`, `boot2.py` | Grundlage der Trefferbilanz-Ansicht |

# 3. Phasenplan

| Phase | Zeitraum | Inhalt | Ergebnis | Gate |
|---|---|---|---|---|
| **0 Forschung abschließen** | 17.12.2026 – 22.01.2027 | Modell-Freeze (G3-Record); RQ2 und prospektive Prognosen 2027 auf OSF; Bestätigungslauf 2019–2021 nach Freigabe; Produkt-Datenordner und -profil anlegen; Git-Repository | Saubere Trennung, zeitgestempelte Prognosen | **G0** |
| **1 Validierung und Vorarbeit** | 04.01. – 02.04.2027 | Zeitmaschinen-Demo; Interviews; Concierge-Radare (manuell, kleiner Abruf); technische Vorarbeiten AP3–AP4 offline | Entscheidung Weiter / Umpositionieren / Stopp | **G1** (Tag 90) |
| **2 MVP-Bau** | 05.04. – 25.06.2027 | AP1, AP2, AP5–AP9; Restarbeiten AP3–AP4 | Radar v1 läuft monatlich für die Designpartner | **G2** |
| **3 Piloten und Härtung** | 01.07. – 31.12.2027 | 3–5 Piloten; Rückmeldungen; Monitoring; erste Lizenzen; laufende Trefferbilanz | Belegter Nutzen, erste ARR | **G3** |
| **4 Fokussiertes Wachstum** | 2028 | Weitere Herkunftsfelder, Snapshot-Pipeline, Fokusfilter auf Topic-Ebene, Analogien, Datenfeed für einen Plattformpartner | 10–15 Kunden | **G4** (Finanzierung) |
| **5 Plattform** | 2029+ | Online-Prognose (Kostenstufen und Studenten-Modelle aus der Spezifikation), Ankunftspfade, Patent-Outcome, Verlags- und Förderer-Editionen | Zweites und drittes Segment | — |

**Piloten vor dem fertigen MVP:** Ab Mai 2027 können die ersten bezahlten Piloten als *Concierge-Piloten* laufen. Das Radar wird dann halbautomatisch erzeugt und als Excel- und PDF-Datei geliefert. Das beschleunigt den Umsatz und liefert früh echte Rückmeldungen.

# 4. Arbeitspakete des MVP

PW = Personenwochen. Die Schätzungen gelten für eine Person, die den Code kennt **[S]**.

| AP | Inhalt | Lieferobjekt | PW | Abnahmekriterium |
|---|---|---|---:|---|
| **AP1 Bewertungskohorte** | Neuer Harvest-Treiber: alle Artikel mit Primärthema in Mathematik oder Physik (Konfidenz ≥ 0,9), nach Veröffentlichungsmonat, inkrementell; danach monatlich neue Arbeiten, neue Zitationen und neue Autoren-Werke; Planmodus mit Kostenvorschau | `dfx cohort --plan/--execute`, Kohorte der letzten 24 Monate (rund 440.000 Arbeiten) | 4,5 | Erstbefüllung ≤ 200 US-$; monatliches Delta ≤ 50 US-$; Wiederaufnahme ohne Doppelabrufe (bestehende Tests erweitert) |
| **AP2 Stichtags-Merkmale** | Merkmale zu beliebigem Stichtag *d* statt 31.12.; Aufbau in Batches (z. B. 10.000 Arbeiten), Ausgabe Parquet je Batch | `dfx build --asof YYYY-MM-DD --stream` | 3,5 | Für d = 31.12.T identisch mit dem Forschungs-Build (Paritätstest); Spitzen-RAM ≤ 16 GB |
| **AP3 Produktmodell-Bündel** | Training von M1 (alle Kanäle) für Kontakt 12 Monate und Ankunft 36 Monate auf allen freigegebenen Ursprungsjahren; isotonische Kalibrierung; Support-Grenzen; Modellkarte (Daten, Zeitraum, Güte, bekannte Schwächen) | `bundle/v2027.1/` mit Gewichten, Kalibrierung, Merkmalsversion, `model_card.md` | 3 | Bündel lädt offline; Prognosen reproduzierbar (Hash) |
| **AP4 Validierung** | (a) Stichtage mitten im Jahr in den Entwicklungsjahren 2015–2018 rückblickend testen; (b) ungeschichtete Zufallskohorte (z. B. 20.000 Arbeiten aus 2015–2016) für die Kalibrierung auf der Grundgesamtheit; (c) Trefferbilanz je Zielgebiet automatisieren | Validierungsbericht `validation_v1.md` | 3 | siehe Gate G2 |
| **AP5 Begründungen** | Kanalbeiträge → drei Klartext-Signale je Meldung (z. B. „4 von 31 Referenzen aus Ihrem Zielgebiet“, „Ko-Autor publizierte 2024 in Ihrem Zielgebiet“, „Text ähnelt Ihrem Zielgebiet: Rang 3 von 251“, „bereits 2 Zitationen aus dem Nachbarfeld“); Datenqualitätssymbole | Funktion `explain(paper, target)` | 2 | Rückmeldung von 3 Testnutzern: „verständlich“ ≥ 4 von 5 |
| **AP6 Web-Anwendung** | FastAPI mit serverseitig gerenderten Seiten: Login (Passwort, optional TOTP), Mandanten, Zielgebiets-Auswahl mit Beschreibungen, Radar, Paper-Profil, Trefferbilanz, Rückmeldung, CSV- und Excel-Export, Protokoll aller Anzeigen | Anwendung unter eigener Domain | 5,5 | Usability-Test: 3 von 3 Testnutzern schaffen den Ablauf vom Login bis zum Export ohne Hilfe in < 10 Minuten |
| **AP7 Betrieb** | EU-VM, Deployment-Skript, nächtliche Backups in einen Objektspeicher, Monitoring (Laufstatus, Datenfrische, Speicher), monatliche E-Mail | Betriebshandbuch | 2 | Wiederherstellung aus dem Backup erfolgreich getestet |
| **AP8 Recht und Datenschutz** | Mit externer Kanzlei: AGB, Nutzungsbedingungen (Ausschluss der Personenbewertung), AV-Vertrag, Datenschutzhinweise inkl. Art. 14 DSGVO, TDM-Prüfung, Umgang mit Abstracts | Vertragsvorlagen, Datenschutzkonzept | 1 (intern) | Gutachten liegt vor; offene Punkte geklärt |
| **AP9 Pilot-Materialien** | Onboarding-Workshop, Zielgebiets-Steckbriefe, Pilotvertrag mit Erfolgskriterien, Abschlussbericht-Vorlage | Pilot-Kit | 1,5 | Erster Pilot damit durchgeführt |
| | **Summe** | | **26** | |
| | Puffer (15 %) | | 4 | |
| | **Gesamt** | | **30** | |

**Kapazität:** Die technische Gründungsperson arbeitet in Vollzeit, die vertriebliche Person zu etwa 30 % an Produkt, Workshops und Materialien. Im ersten Quartal 2027 entstehen etwa 8 PW technische Vorarbeit (AP3, AP4, Demo), im zweiten Quartal rund 22 PW. Das ergibt **Pilotfähigkeit Ende Juni 2027**.

# 5. Gates und Abnahmekriterien

| Gate | Zeitpunkt | Kriterien | Folge bei Nichterfüllung |
|---|---|---|---|
| **G0 Forschung sauber** | Ende Januar 2027 | Freeze-Record vorhanden; OSF-Registrierung von RQ2 und prospektiven Prognosen 2027; Bestätigungslauf durchgeführt *oder* bewusst vertagt und dokumentiert; Produkt-Datenordner getrennt | Keine Produktdaten ab 2023 öffnen; Verkaufsaussagen nur mit dem Zusatz „Entwicklungs-Testjahre“ |
| **G1 Markt** | Tag 90 (Anfang April 2027) | Kriterien des Validierungsplans (Weiter / Umpositionieren / Stopp) | Umpositionieren: gleiche Technik, anderes Segment (Institute, Verlage); Stopp: Projekt bleibt Forschung |
| **G2 Technik** | Ende Juni 2027 | (1) **Parität:** Für die 42.000 Arbeiten der Forschungsstichprobe und T = 2018 reproduziert die Produktpipeline mit dem Forschungsmodell dessen Prognosen (Rangkorrelation ≥ 0,999). (2) **Stichtage:** Die Fangquote Top 1 % bei Stichtagen mitten im Jahr erreicht ≥ 90 % des Werts bei Jahresende-Stichtagen. (3) **Grundgesamtheit:** Auf der ungeschichteten Kohorte liegt das Verhältnis beobachtet/erwartet zwischen 0,85 und 1,20, die Fangquote Top 1 % weicht höchstens 5 Prozentpunkte vom gewichteten Schätzwert (44 %) ab. (4) **Betrieb:** Der Monatslauf dauert < 24 Stunden; die Daten sind ≤ 35 Tage alt. (5) **Bestätigung:** Ist der Bestätigungslauf erfolgt, liegt der Skill von M1 nicht mehr als 0,05 unter den Entwicklungswerten | Bei (2): jährliche Stichtage mit Hinweis ausliefern. Bei (3) oder (5): Kommunikation der Güte anpassen, Ursachenanalyse vor weiteren Piloten |
| **G3 Pilot** | Dezember 2027 | ≥ 2 von 3 Piloten erfüllen ihre vereinbarten Erfolgskriterien; ≥ 1 Konversion zur Lizenz; Quote „relevant und neu“ ≥ 25 % | Ursachen klären (Stellvertreter-Problem? Fokusfilter? Segment?); keine Finanzierungsrunde |
| **G4 Wachstum** | Q1 2028 | ARR ≥ 150.000 € **oder** ≥ 6 zahlende Kunden mit Pipeline ≥ 300.000 €; Pilot-Konversion ≥ 40 % | Weiter im Bootstrapping; Einstellungen nur nach ARR-Schwellen |

# 6. Datenplan und laufende Kosten

| Posten | Menge | Kosten **[S]** auf Basis gemessener Werte |
|---|---|---|
| Erstbefüllung der Kohorte (24 Monate) | rund 440.000 Arbeiten × 3,66 Listenabfragen | ≈ 1,6 Mio. Abfragen ≈ 160 US-$; bei 10 Anfragen pro Sekunde rund 45 Stunden |
| Monatliche Aktualisierung | rund 18.000 neue Arbeiten; neue Zitationen für die Kohorte; neue Werke bekannter Autoren | ≈ 20–40 US-$ pro Monat |
| Ungeschichtete Validierungskohorte (AP4b) | 20.000 Arbeiten | ≈ 7 US-$ |
| Concierge-Radare in Phase 1 | 2–3 Zielgebiete, nur jüngste Arbeiten mit Themenfilter | ≤ 20 US-$ |
| Wechsel auf den Snapshot | ab dem zweiten Herkunftsfeld (2028) | kostenlos (AWS Open Data); Rechenzeit und Speicher |
| OpenAlex Member+ (tägliche Synchronisierung) | wenn Kunden tägliche Aktualität brauchen | 10.000 US-$ pro Jahr |
| VM (16–32 vCPU, 64–128 GB RAM, 1–2 TB NVMe) | 1 | 150–250 € pro Monat |
| Objektspeicher für Backups | 1–2 TB | 10–30 € pro Monat |

Grundlage der Kostenschätzung: Forschungsabruf vom 21. und 22. November 2026, 153.846 Anfragen für 42.000 Arbeiten zu 15,38 US-$ (`logs/harvest_20261121.log`). Die Autorenhistorien machen rund 86 % der Anfragen aus. Bei der Bewertungskohorte fallen sie nur für neue Autoren an. Die tatsächlichen Monatskosten dürften daher unter der Hochrechnung liegen.

Jeder Abruf wird wie in der Forschung erst nach Planvorschau, Kostenschätzung und Freigabe gestartet.

# 7. Architekturentscheidungen (kurz begründet)

| Entscheidung | Begründung | Später überprüfen, wenn … |
|---|---|---|
| **Eine VM, keine Microservices** | Ein monatlicher Batch-Lauf und eine kleine Web-Anwendung; Einfachheit vor Skalierung | mehr als 3 Herkunftsfelder oder > 50 Kunden |
| **Parquet + DuckDB, Postgres nur für Anwendungsdaten** | Gleiche Formate wie in der Forschung; schnelle analytische Abfragen ohne Server | Mehrbenutzer-Schreiblast steigt |
| **FastAPI mit serverseitigem HTML** | Ein Code-Stack (Python); wenig Frontend-Aufwand; ausreichend für Listen und Profile | Interaktive Visualisierungen werden Kernfunktion |
| **M1 statt M2 im Produkt** | Exakt erklärbar und kalibriert; M2 bringt rund 5 Prozentpunkte mehr Fangquote, ist aber nicht zerlegbar | Kunden fordern mehr Trefferquote statt Begründung; dann M2 für die Rangfolge und M1 für die Begründung |
| **Monatliche Stichtage** | Scouting-Rhythmus; gemessene Kosten minimal | G2 (2) scheitert → vierteljährlich |
| **Kein LLM in der Prognose** | Keine Zusatzgüte belegt; Kosten und Erklärbarkeit | Klartext-Zusammenfassungen werden gewünscht (nur Darstellung, nicht Prognose) |
| **Abstracts nie anzeigen** | Rechtslage (OpenAlex liefert sie aus rechtlichen Gründen nur invertiert) | Lizenzvereinbarungen mit Verlagen |

# 8. Qualitätssicherung im Betrieb

- **Prognoseprotokoll:** Jede angezeigte Prognose wird mit Zeitstempel, Modellversion und Merkmals-Hash gespeichert. Nur so lässt sich die Trefferbilanz später ehrlich berechnen.
- **Quartalsweise Kalibrierungskontrolle:** Für jedes Zielgebiet mit genügend Ereignissen wird das Verhältnis beobachtet/erwartet der Prognosen von vor 12 Monaten berechnet. Liegt es außerhalb von 0,8–1,25, folgen Hinweis und Nachkalibrierung.
- **Jährliches Neutraining:** wenn ein weiteres Outcome-Jahr vollständig ist. Die Modellkarte wird aktualisiert, alte Bündel bleiben archiviert.
- **Tests:** Die bestehende Testsuite bleibt grün. Neu hinzu kommen Paritäts-, Stichtags- und Mandantentrennungstests.
- **Öffentliche Trefferbilanz:** Einmal jährlich wird ein Bericht über die vorab hinterlegten Prognosen veröffentlicht, auch wenn er schlecht ausfällt.

# 9. Rollen

| Rolle | Person | Anteil im ersten Halbjahr 2027 |
|---|---|---|
| Daten und Modell, Pipeline, Technik | Gründungsperson A (Projektautorin bzw. Projektautor) | 100 % |
| Kunden, Vertrieb, Pilotsteuerung, UX-Feedback | Gründungsperson B (zu finden; idealerweise mit Erfahrung im F&E-Management oder Scouting) | 70 % Kunden, 30 % Produkt |
| Fachlicher Beirat | 1–2 Personen aus Scouting-Praxis und Szientometrie | einige Stunden pro Monat |
| Recht | externe Kanzlei | punktuell |

# 10. Nach dem MVP: priorisierter Rückstau

| Priorität | Funktion | Begründung | Frühestens |
|---|---|---|---|
| 1 | Fokusfilter auf OpenAlex-Topic-Ebene | Subfelder sind für Scouts zu grob | Q3 2027 |
| 2 | Herkunftsfeld Informatik | Bereits auditiert; großer Industriebedarf | Q1 2028 |
| 3 | Herkunftsfelder Chemie, Werkstoffe, Ingenieurwesen | Erschließen Chemie, Elektronik und Maschinenbau | 2028 |
| 4 | Analogien („ähnliche frühere Arbeiten und wohin sie gingen“) | Glaubwürdigkeit der Meldungen | 2028 |
| 5 | Datenfeed für eine Scouting-Plattform | Vertrieb ohne eigene Salesorganisation | 2028 |
| 6 | Rückmeldung als Trainingssignal („Relevanzmodell“) | Wettbewerbsvorteil; Lösung des Stellvertreter-Problems | 2028–2029 |
| 7 | Online-Prognose für einzelne Arbeiten (Kostenstufen T0–T3) | Verlage, Paper-Profil auf Abruf | 2029 |
| 8 | Patent-Outcome (lizenzierte Daten) | Kommerzielle Relevanz | 2029–2030 |
| 9 | Ankunftspfade (RQ2) | Transferstellen, Förderer | nach Abschluss von RQ2 |

# 11. Technische Umsetzungsrisiken

| Risiko | Gegenmaßnahme |
|---|---|
| Speicherbedarf des Merkmalsaufbaus (Forschung: rund 26 GB im Speicher) | Streaming je Batch (AP2); nur jüngste Arbeiten; Logit-Bewertung ist billig |
| Die Stichtagslogik verletzt unbemerkt die Informationsgrenze | Vorhandene Leckage-Tests auf beliebige Stichtage erweitern; Paritätstest |
| Grundgesamtheit verhält sich anders als die geschichtete Stichprobe | AP4b mit klarer Abnahmeschwelle; im Zweifel Nachkalibrierung auf der ungeschichteten Kohorte |
| OpenAlex ändert Schema, Klassifikator oder Preise | Versionierte Rohdaten, Snapshot als Rückfall, Robustheitsprüfung des Klassifikators vor Produktstart |
| Arbeitsbelastung neben dem Studium | Vollzeit über EXIST; Scope strikt nach Must-have |

# 12. Definition of Done für den Pilotstart

- [ ] G0 erfüllt oder dokumentiert vertagt
- [ ] G1 „Weiter“ entschieden
- [ ] Bewertungskohorte aktuell (≤ 35 Tage)
- [ ] Modellbündel v2027.1 mit Modellkarte
- [ ] Validierungsbericht v1 mit allen G2-Kriterien
- [ ] Web-Anwendung mit Radar, Profil, Trefferbilanz, Export, Rückmeldung, Mandantentrennung
- [ ] Prognoseprotokoll aktiv
- [ ] AGB, AV-Vertrag, Datenschutzhinweise und Gutachten zu TDM und Abstracts liegen vor
- [ ] Pilot-Kit und unterschriebener Pilotvertrag mit Erfolgskriterien
