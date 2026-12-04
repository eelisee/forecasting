---
title: "Live-Test vom 20. November 2026 – Testbericht"
geometry: margin=2.2cm
fontsize: 10.5pt
---

**Grundlage.** Ausgewertet wurden der Request-Ledger und der Cache in `data/livetest/raw/http_cache.sqlite`, außerdem die gespeicherten Tabellen in `data/livetest/` und der automatisch erzeugte Bericht `live_test_report.md`/`.json` (er bleibt unverändert).

- Ledger und Cache enthalten je 594 Einträge.
- **Gemessen** heißt: direkt aus diesen Daten abgelesen.
- **Schätzung** heißt: aus dem Testplan (`live_test_plan.md`) oder aus der Hochrechnung (`docs/harvest_plan.md`).
- Die Ausgabe Ihres Terminals liegt mir nicht vor.

# 1. Getestetes Paper und Auswahlgrund

**W2350348863**, „Global Convergence of a New Spectral PRP Conjugate Gradient Method“ (2013).

- **Von OpenAlex beim Abruf bestätigt (gemessen):** Artikel; Primärthema in der Subdisziplin Numerical Analysis (2612), also Mathematik.
- **Population:** Es liegt damit in der freigegebenen Herkunftspopulation (S1: Mathematik und Physik).
- **Ausschlussliste:** Die Liste der 320 Dry-Run-Papers wurde angewandt (Manifest von `targets`).
- **Auswahlregel (ohne Kenntnis des Ergebnisses):** das erste Paper in SHA-256-Reihenfolge der ID unter 47 lokalen Kandidaten mit folgenden Merkmalen:
  - Mathematik;
  - 2012–2014;
  - Abstract vorhanden;
  - kein Dry-Run-Paper.

**Gemessene Eigenschaften des Papers:**

| Merkmal | Wert |
|---|---|
| Autoren | 1 |
| Referenzen in OpenAlex | 0 |
| Zitationen | 0 |
| Abstract | vorhanden (423 Zeichen mit Titel) |
| DOI | keine |

Die Zitations- und Referenzpfade waren deshalb leer (Abschnitt 10).

# 2. Tatsächliche Requests (gemessen)

| Stufe | Requests | Ergebnis |
|---|---|---|
| Probe (Abfrageformen) | 36 | 32 × `/works`, 3 × `/subfields`, 1 kostenloser Einzelabruf; alle 9 Prüfungen bestanden, auch die gebündelte Zitationsabfrage und die gruppierten Zählungen |
| Subdisziplinen | 0 eigene | Liste aus der Probe, aus dem Cache wiederverwendet |
| Ziel-Paper | 1 | `filter=ids.openalex:W2350348863`: genau das gelistete Paper, nichts ersetzt |
| Zitierende Werke | 1 | `cites:W2350348863,…`: 0 Treffer |
| Referenz-Metadaten | 0 | keine Referenzen vorhanden |
| Autorenhistorien | 1 | Autor A5054105179: 66 Werke, eine Seite |
| Größen der Subdisziplinen | 44 | davon 22 Folgeseiten: Paginierung live geprüft |
| Atlas-Texte | 510 | 150 Texte je Subdisziplin |
| AlphaFold-Einzelabruf | 1 | kostenlos |
| **Summe** | **594** | **592 kostenpflichtig, 2 kostenlos** |

# 3. Kumulative Kosten (gemessen)

- **Summe:** USD 0,0592.
- **Herkunft der Zahl:** Für alle 592 kostenpflichtigen Requests hat die API die Kosten selbst gemeldet (USD 0,0001 je Request). Die beiden Einzelabrufe kosteten nichts.
- **Obergrenzen:** Die konfigurierte Grenze von USD 0,25 wurde nicht erreicht. Von Ihrer Freigabe über USD 1,00 sind 5,9 % verbraucht.

# 4. Datenvolumen und Laufzeit (gemessen)

- **Download:** 156,2 MB, davon 148,2 MB (95 %) Atlas-Texte.
- **Plattenplatz:** Cache-Datei 46 MB (30 % des Downloads); `data/livetest` insgesamt 64 MB.
- **Laufzeit des Harvests:** 23:05:23 bis 23:10:15 UTC, also 4 min 52 s. Die Requests selbst summieren sich auf 274 s, davon 251 s für Atlas-Texte.
- **Danach:** Bericht und AlphaFold-Abruf um 23:11:59.

# 5. Abgerufene und normalisierte Datensätze (gemessen)

| Tabelle | Zeilen |
|---|---|
| Ziel-Paper, Autoren, Text | je 1 |
| Werke des Autors | 66 (9 davon vor 2013, für die Teamhistorie) |
| Subdisziplinen | 252 |
| Größen je Subdisziplin und Jahr | 5.750 (250 Subdisziplinen × 23 Jahre) |
| Atlas-Texte | 37.500 (150 × 250 Subdisziplinen) |
| Zitierende Werke, Zitationen, Referenzen | 0 |
| Panel / Features | 2.008 Paare (Ursprungsjahre 2013–2020, 251 Ziel-Subdisziplinen), 0 Ereignisse; 2.008 Feature-Zeilen |

# 6. Fehlende oder nicht auflösbare Datensätze (gemessen)

- **Referenzen:** Der Datensatz enthält in OpenAlex keine Referenzen. Das ist kein Abruffehler; das Merkmal `ctl_no_known_refs` ist 1.
- **Zitationen und DOI:** Das Paper hat keine Zitationen und keine DOI.
- **Leere Subdisziplinen:** Für 1502 Bioengineering und 3614 Radiological and Ultrasound Technology kamen keine Werke zurück, weder für die Größen noch für die Atlas-Texte. Im Dry Run war es ebenso (250 von 252); beide sind offenbar in OpenAlex leer. Die Textmerkmale sind dort als „nicht verfügbar“ markiert.
- **Fehlgeschlagene Requests:** Alle 594 erfassten Antworten haben Status 200. Fehlgeschlagene Versuche oder Wiederholungen würden im Ledger nicht erscheinen.

# 7. Offline-Neuladen (gemessen)

Das Berichtsskript hat mit `DFX_OFFLINE=1` (Netzwerk-Requests verweigert) folgendes ausgeführt:

- alle Harvest-Stufen erneut, nur aus dem Cache: 0 Requests;
- Panel und Features neu aufgebaut: 2.008 Zeilen in 10,2 s;
- Integritätsprüfung: alle Tabellen und der Cache in Ordnung.

Die Prognose für das neue Paper lief ebenfalls offline. Im Ledger und Cache steht kein API-Schlüssel.

# 8. Resume ohne doppelte kostenpflichtige Requests

- **Gemessen:**
  - Jede der 594 Kombinationen aus Pfad und Parametern wurde genau einmal gesendet und bezahlt.
  - Ledger und Cache haben gleich viele Einträge.
  - Zwischen dem Ende des Harvests (23:10:15) und dem AlphaFold-Abruf (23:11:59) gibt es keinen Ledger-Eintrag. Ihr zweiter `dfx harvest`-Aufruf hat also nichts Kostenpflichtiges gesendet. Cache-Treffer werden nicht protokolliert, deshalb ist der zweite Lauf selbst im Ledger nicht sichtbar.
- **Nicht live geprüft:**
  - eine Unterbrechung mitten in einer Stufe (nur im synthetischen Test, bestanden);
  - der Stopp an der Tagesgrenze.

# 9. Schätzung und tatsächliche Kosten

| Stufe | Schätzung (Plan) | Gemessen | Grund |
|---|---|---|---|
| Probe | 19 | 36 | Mein Planwert stammte aus dem Dry Run mit `validate_cites_n: 5`; Live-Test und Universitätsprofile verwenden 20. Schätzfehler, kein Codefehler |
| Subdisziplinen | 3 | 0 | in der Probe abgerufen, aus dem Cache wiederverwendet |
| Zitierende Werke / Referenzen | 1 / 1 | 1 / 0 | Paper ohne Zitationen und Referenzen |
| Autorenhistorien | 5 | 1 | nur ein Autor |
| Größen | 46 | 44 | zwei leere Subdisziplinen |
| Atlas-Texte | 504 | 510 | wenige zusätzliche Stichprobenabrufe |
| **Summe** | **≈ 580, USD 0,058** | **592, USD 0,0592** | **+2 %** |

**Was der Test bestätigt:**

- **Preis:** USD 0,0001 je Listen-Request, von der API gemeldet. Damit stimmt der Preis, der der Harvest-Hochrechnung zugrunde liegt.
- **Feste Kosten** der papierunabhängigen Stufen (Größen, Atlas-Texte).

**Was er nicht bestätigt:**

- **Requests pro Paper** für zitierende Werke, Referenzen und Autorenhistorien. Die Kosten der großen Erhebung hängen vor allem davon ab; sie bleiben Schätzungen aus dem Dry Run.
- **Plattenplatz:** Die Kompression lag hier bei 30 % (textlastig), im Dry Run bei 8,9 % (dort dominierten Autorenhistorien). Die Hochrechnung von etwa 26 GB für S1 beruht weiter auf dem Dry-Run-Wert. Bei 30 % wären es etwa 88 GB (Schätzung).

# 10. Technische und methodische Probleme

- **Technisch:** Im Test trat kein blockierendes Problem auf.
  - Jede neue Datenwurzel kostet 36 Probe-Requests (USD 0,0035).
  - Die Kostengrenze im Code gilt je Datenwurzel. Ihre Freigabe über USD 1,00 ist dagegen kumulativ und muss bei weiteren Tests mitgezählt werden.
- **Methodisch, Auswahlregel:** Die Regel verlangte einen Abstract, aber keine Referenzen oder Zitationen.
  - Gewählt wurde ein Paper ohne beides. Es gehört legitim zur Population (Zitationsschicht 0, 10 % der Stichprobe).
  - Der Zitations- und Referenzpfad wurde deshalb live nicht mit Daten geprüft. Im Dry Run (16./17. Nov.) wurde er mit 320 Papers durchlaufen. Die Funktionen für zitierende Werke, Referenzen, Autorenhistorien, Größen und Atlas-Texte sind gegenüber dem ältesten vorhandenen Backup vom 19. Nov. unverändert (geprüft); ob es zwischen dem 17. und 19. Nov. Änderungen gab, lässt sich aus den Backups nicht feststellen.
  - Fehlende Referenzen in OpenAlex betreffen das Audit-Kriterium P2. Ein Einzelfall erlaubt aber keinen Schluss.
- **Prognose für das Paper** (Kontakt, h = 1, Ursprung 2018; trainiert auf dem Dry Run; gemessen, aber keine Validierung):
  - Höchste Werte: Computer Vision and Pattern Recognition 0,00082, Geophysics 0,00076, Information Systems 0,00048.
  - Applied Mathematics steht auf Rang 16 (0,00010).
  - 195 der 251 Werte liegen auf der Untergrenze der Kalibrierung (0,000031).
  - Erwartete Kontakte 2019: 0,013; beobachtet: 0.
  - Der Mechanismus funktioniert. Ohne Referenzen und Zitationen ist die Prognose nahezu flach.
- **AlphaFold (gemessen):** W3177828909, Artikel von 2021, Primärthema Molecular Biology, Feld Biochemistry, Genetics and Molecular Biology (13).
  - Es liegt damit **außerhalb** der Herkunftspopulation.
  - Es bleibt ein möglicher separater Demonstrationsfall. Als Herkunftspaper wäre eine Änderung des Umfangs nötig, und die ist Ihre Entscheidung.
- **Korrektur im Modellbericht:** Die eigene Subdisziplin des Papers ist als Ziel ausgeschlossen, nicht eingeschlossen; es bleiben also 251 Ziele. `current_model_explained.md`/`.pdf` ist korrigiert, die alte Fassung liegt in `archive/pre-20261120-report-fix/`.

# 11. Bereitschaft für den größeren Harvest

**Live bestätigt:**

- Schlüssel aus der Umgebung, nicht gespeichert;
- alle Abfrageformen;
- Abruf genau der gelisteten IDs, mit Ausschlussliste;
- Paginierung;
- Kostenabrechnung entsprechend der API und Kostengrenze;
- Cache und Ledger konsistent, keine doppelt bezahlten Requests;
- Offline-Neuaufbau, Integritätsprüfung, Prognose für ein neu erhobenes Paper.

**Nicht live bestätigt:**

- zitierende Werke und Referenzen eines Papers mit Daten;
- mehrere Autoren und mehrseitige Autorenhistorien;
- Unterbrechung mitten in einer Stufe;
- Stopp an der Tagesgrenze;
- Verhalten über viele Stunden.

**Einschätzung:** Die Mechanik ist im kleinen Maßstab gegen die echte API funktionsfähig. Für den größeren Harvest fehlen weiterhin dieselben Punkte wie zuvor:

- das Audit und die Feldentscheidungen;
- die Budgetfreigabe;
- vor der finalen Auswertung die Speicherbegrenzung beim Offline-Aufbau.

**Optional:** ein zweiter Mini-Test mit einem Paper, das Referenzen, Zitationen und mehrere Autoren hat. Geschätzt etwa USD 0,06 in einer neuen Datenwurzel, kumulativ dann etwa USD 0,12. Weitere Requests habe ich nicht gesendet.
