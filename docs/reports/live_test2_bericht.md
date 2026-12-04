---
title: "Zweiter Live-Test (20. November 2026) und Übersicht beider Tests"
geometry: margin=2.2cm
fontsize: 10.5pt
---

**Grundlage.** Alle Zahlen sind **gemessen**. Sie stammen aus:
- dem Ledger und Cache in `data/livetest/raw/http_cache.sqlite` (603 Einträge in beiden Tabellen);
- den Tabellen in `data/livetest/`;
- `harvest_approval.json`;
- `live_test2_report.json`, erzeugt durch `archive/deferred_non_university/scripts/live_test2_report.py`.

Schätzungen sind als solche gekennzeichnet. Für diesen Bericht wurde kein Request gesendet.

# 1. Paper und Auswahlregel

**W2088770862**, „Natural inflation with multiple sub-Planckian axions“, Phys. Rev. D 90, 023545 (2014), DOI 10.1103/physrevd.90.023545.

- **Einordnung:** Artikel; Primärthema Astronomy and Astrophysics (3103), Feld Physics and Astronomy.
- **Prüfung beim Abruf:** Der Harvest hat Typ, Feld, Jahr und Ausschlussliste erneut geprüft. Das Paper liegt in der genehmigten Herkunftspopulation.
- **Feste Auswahlregel (ohne Kenntnis des Ergebnisses), angewandt auf lokale Daten ohne Request.** In Frage kamen Werke aus dem Dry Run, die
  - selbst ein Dry-Run-Paper zitieren und von einem Dry-Run-Paper zitiert werden;
  - in Mathematik oder Physik liegen (Wert des Primärthemas ≥ 0,9);
  - Artikel von 2004–2018 sind;
  - 2–6 Autoren haben.
- **Ergebnis:** 20 Kandidaten; genommen wurde das erste in SHA-256-Reihenfolge der ID (Plan: `live_test2_plan.md`).

# 2. Requests und Kosten (Test 2)

| Stufe | Requests | Kosten USD | Ergebnisse | MB | Sekunden |
|---|---|---|---|---|---|
| Ziel-Papers (beide IDs in einem Request) | 1 | 0,0001 | 2 | 0,02 | 0,4 |
| Zitierende Werke (gebündelt, 3 Seiten) | 3 | 0,0003 | 229 | 2,50 | 1,7 |
| Referenz-Metadaten (ein Request mit 28 IDs) | 1 | 0,0001 | 27 | 0,02 | 0,2 |
| Autorenhistorien (3 Autoren, einer mit 2 Seiten) | 4 | 0,0004 | 324 | 1,56 | 2,2 |
| **Summe** | **9** | **0,0009** | | **4,09** | **4,5** |

- **Kostenangabe:** Für alle 9 Requests hat die API die Kosten selbst gemeldet.
- **Laufzeit:** 23:32:47 bis 23:32:51 UTC.
- **Aus dem Cache, ohne Kosten:** Probe, Größen der Subdisziplinen und Atlas-Texte.
- **Vergleich mit der Schätzung:** Geschätzt waren 6–14 Requests (USD 0,0006–0,0014); gemessen wurden 9 (USD 0,0009).

# 3. Abgerufen und normalisiert

| Prüfpunkt | Ergebnis |
|---|---|
| Referenzen | 28 gelistet. **27 aufgelöst**; 1 Referenz liefert OpenAlex nicht |
| Zitierende Werke | **229 gespeichert und dem Paper zugeordnet**, alle mit Metadaten und Themen. 222 haben Autorendaten, bei 7 liefert OpenAlex keine. OpenAlex zählt insgesamt 254 Zitationen; der Abruf ist auf Artikel, Reviews und Preprints beschränkt |
| Verwertbarkeit der Zitationen | 212 der 229 sind als Ereignisse zulässig (Typ, Datum, keine Selbstzitation); 9 sind Selbstzitationen |
| Ziel-Subdisziplinen der Zitationen | nur zwei: Nuclear and High Energy Physics (152) und die eigene, Astronomy and Astrophysics (77) |
| Ereignisse | Kontakt und bestätigte Ankunft in 3106 (2014) sowie in der eigenen Subdisziplin. Die eigene ist als Ziel ausgeschlossen |
| Autoren | **3 von 3** erfasst, alle im Team. Historien mit 29, 79 und 159 Werken |
| Panel / Features (offline neu aufgebaut) | 4.008 Zeilen für 2 Papers |

# 4. Persistenz, Wiederaufnahme, Offline-Neuaufbau

- **Doppelabrufe:** Kein Request wurde doppelt bezahlt; Ledger und Cache stimmen überein.
- **Erweiterung:** Sie ist als abgeschlossen markiert.
- **Wiederholung:** Ihr zweiter Lauf erzeugte keinen Ledger-Eintrag.
- **Erzwungener Offline-Lauf:** Die papierabhängigen Stufen wurden mit verweigertem Netz erneut ausgeführt: 0 Requests. Damit ist jede Antwort beider Tests gespeichert.
- **Offline-Neuaufbau:** Panel und Features neu aufgebaut, 4.008 Zeilen in 11,7 s.
- **Integritätsprüfung:** in Ordnung.

# 5. Übersicht beider Tests

| | Test 1 (W2350348863) | Test 2 (W2088770862) | Zusammen |
|---|---|---|---|
| Paper | Mathematik 2013; 1 Autor, 0 Referenzen, 0 Zitationen | Physik 2014; 3 Autoren, 28 Referenzen, 254 Zitationen | |
| Requests (bezahlt) | 594 (592) | 9 (9) | 603 (601) |
| Kosten USD | 0,0592 | 0,0009 | **0,0601** von 0,25 (Rest 0,1899) |
| Download MB | 156,2 | 4,1 | 160,3 |
| Live geprüft | Abfrageformen, Abruf gelisteter IDs, Ausschlussliste, Paginierung (Größen), Atlas-Texte, Cache, Offline-Neuaufbau | Referenzen, zitierende Werke (Bündelung, Paginierung, Zuordnung), mehrere Autoren, mehrseitige Autorenhistorie, Erweiterung mit kumulativer Grenze, Wiederaufnahme ohne Doppelabrufe | |

**Nicht live geprüft** (mit Mocks bzw. synthetisch getestet):
- Unterbrechung mitten in einer Stufe;
- Stopp an der Tagesgrenze;
- Bündeln von mehr als 100 Referenzen pro Request;
- Laufzeitverhalten über viele Stunden;
- der Speicherbedarf des Offline-Aufbaus bei voller Stichprobe (bekannter Blocker).
