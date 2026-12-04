# Large Run S1 – Betriebsanleitung (Stand 21. November 2026)

**Kennzeichnung:** **gemessen** = aus Ledger, Läufen oder Tests; **Schätzung** = hochgerechnet. Nichts davon wurde gegen OpenAlex ausgeführt.

## 1. Entscheidungen (umgesetzt; Details in `docs/decision_register.md`)

- **D1:** Ein Feld-Jahr wird nur bei einer Abstract-Abdeckung unter 50 % ausgeschlossen.
  - Maßgeblich ist das Audit-Ergebnis `fail`: Das ganze 95-%-Intervall liegt unter 50 %.
  - Die 70-%-Regel wird nur berichtet.
  - Ausschlüsse werden in `sample.exclude_field_years` eingetragen.
- **D2:** Nur das Profil `university` (S1, 42.000 Papers). `university_S2` ist archiviert, und Computer Science ist aus dem Audit entfernt.
- **D10:** Prognosen außerhalb des Trainingsbereichs von M1 werden gekennzeichnet (`support_flags.parquet`) und gesondert ausgewertet (`pooled_supported.csv`). M1 selbst ist unverändert.
  - **Offen:** Soll die primäre Auswertung `pooled.csv` (alle Zeilen) bleiben? So ist es spezifiziert und so ist es eingestellt.
- **D6:** Die Feldpaar-Flüsse bleiben im Umfang. Sie werden nach dem Paper-Harvest erhoben und gebaut (Abschnitt 6).

## 2. Kosten und Budget

| | Wert |
|---|---|
| Coverage-Audit (Mathematik und Physik, 2004–2024), Plan | **450 bezahlte Requests, USD 0,0450 erwartet; höchstens 481 Requests, USD 0,0481**; dazu 3 kostenlose Einzelabrufe |
| S1-Harvest (Schätzung aus Dry-Run- und Live-Test-Messungen) | **≈ USD 21,1** erwartet; ≈ USD 25,8 bei 25 % mehr Requests für Autorenhistorien |
| Bisher ausgegeben (gemessen) | Live-Tests USD 0,0601 (`data/livetest`); Dry Run USD 0,2024 (`data/dryrun`) |
| **Freigabe (21.11.2026) und eingestellte Grenzen** | `audit`: **USD 0,10** gesamt / 0,10 täglich. `university`: **USD 27,00** gesamt; Tagesgrenze **USD 1,00** (unverändert aus `base.yaml`; Ihre Entscheidung, siehe unten). Zusammen höchstens USD 30; keine automatische Erhöhung |
| Tagesgrenze | Mit USD 1,00 pro Tag dauert S1 etwa 21–26 Tage. Soll er in etwa 2 Tagen laufen, `daily_limit_usd: 27.00` unter `source:` in `university.yaml` eintragen; die Gesamtgrenze bleibt USD 27 |

**Wie die Grenze gezählt wird:** je Datenwurzel und kumulativ aus deren Ledger. `data/university` beginnt bei 0 USD; die Kosten der Live-Tests stehen im Ledger von `data/livetest`. Die Grenze wird vor jedem kostenpflichtigen Request geprüft und gilt auch nach jedem Neustart. Fehlt die Kostenangabe der API, stoppt der Lauf (`require_reported_cost`).

**Laufzeit (Schätzung):** etwa 29–46 Stunden reine Abrufzeit. Bei USD 1 pro Tag sind das etwa 21–26 Tage, bei USD 27 pro Tag etwa 2 Tage.

**Plattenplatz (Schätzung):** etwa 26–88 GB für den Cache. Für das Backup derselbe Platz noch einmal auf einem anderen Laufwerk, für zwei Spiegelkopien das Doppelte.

**RAM (Schätzung):** etwa 15–25 GB, höchstens etwa 38 GB.

## 3. Ausfallsicherheit (Status geprüft)

| Fall | Was passiert | Status |
|---|---|---|
| Kurzer Netz- oder Serverausfall, Timeout, HTTP 429, HTTP 5xx | Der laufende Prozess wiederholt bis zu 10-mal. Die Wartezeit steigt exponentiell (1, 2, 4 … 256, 300 s) mit bis zu 50 % Zufallsanteil, insgesamt etwa 20 Minuten. Bei 429 gilt die Retry-After-Angabe. Ist das OpenAlex-Budget erschöpft, stoppt der Lauf sauber | implementiert, mit Mocks getestet |
| Längerer Ausfall | Nach den Wiederholungen beendet sich der Prozess mit Fehlermeldung, ohne Daten zu verlieren. `scripts/run_harvest.sh` startet nach 10 Minuten neu, höchstens 12-mal in Folge | implementiert, mit Platzhaltern getestet |
| Tagesgrenze erreicht | Sauberer Stopp. `run_harvest.sh` wartet bis 00:05 UTC und macht weiter | implementiert, mit Platzhaltern getestet |
| Manueller Abbruch (Ctrl-C) und Neustart | Jede Antwort ist sofort gespeichert: Cache und Ledger in einer SQLite-Transaktion. Fertige Stufen werden übersprungen, unterbrochene aus dem Cache wiederholt, bezahlte Requests nicht doppelt ausgeführt | live gemessen (Test 2) und synthetisch getestet |
| Rechnerabsturz oder Stromausfall | SQLite (WAL-Modus) behält alle abgeschlossenen Transaktionen; Tabellen werden atomar geschrieben. Verloren gehen höchstens die Antwort, die gerade unterwegs war (wird erneut abgerufen, Kosten USD 0,0001), und der unfertige Tabellenteil der laufenden Stufe (wird aus dem Cache neu gebaut) | aus dem Code geprüft; ein echter Stromausfall wurde nicht simuliert |
| Backup | `scripts/backup_local.sh <Ziel>`: prüft zuerst mit `dfx verify` und sichert beschädigte Daten nicht. Verweigert Cloud-Ordner und Ziele im Projekt. Prüft den freien Platz und schreibt abwechselnd in zwei Spiegel (`mirror_A`, `mirror_B`), sodass der vorherige gute Stand erhalten bleibt. `run_harvest.sh` sichert nach jeder Sitzung automatisch | Sicherung, Wiederherstellung (Cache byte-identisch, `verify` ohne Fehler) und Verweigerung bei beschädigten Daten getestet |

Ein Request, der beim Timeout schon verarbeitet war, kann einmal doppelt berechnet werden (je USD 0,0001). Das ist nicht vermeidbar und selten.

## 4. Befehle (Projektordner, Terminal mit `OPENALEX_API_KEY`)

**Vorher:** Die Grenzen sind eingetragen (Audit USD 0,10, Harvest USD 27,00). Externes Laufwerk anschließen.

```bash
# 1. Audit
uv run dfx audit --plan --full                                   # Digest notieren
uv run dfx audit --execute --approve <Digest>                    # nach Unterbrechung denselben Befehl erneut
open data/audit/executed/report.md                               # Feld-Jahre "fail" bei P1-S -> exclude_field_years
# 2. Harvest-Plan anzeigen und freigeben
uv run dfx harvest --profile university --show | tail -2         # Hash, bisherige Ausgaben, Rest unter der Grenze
# 3. Start (unbeaufsichtigt, mit Backup nach jeder Sitzung; caffeinate verhindert den Ruhezustand des Macs)
caffeinate -i scripts/run_harvest.sh <Hash> /Volumes/<Laufwerk>/dfx-backups
# 4. Resume: nach jeder Unterbrechung genau derselbe Befehl
caffeinate -i scripts/run_harvest.sh <Hash> /Volumes/<Laufwerk>/dfx-backups
# danach offline
uv run dfx verify --profile university
uv run dfx build --profile university --rebuild-panel
uv run dfx evaluate --profile university --outcome C --horizon 1   # ebenso A, Horizont 3 und 5, --timing ex_ante
```

Ohne Startskript geht der Harvest auch einzeln: `uv run dfx harvest --profile university --approve <Hash>`.

- **Nach einem Verbindungsabbruch:** nichts tun, wenn `run_harvest.sh` läuft. Hat sich das Skript beendet (12 Fehlschläge in Folge), denselben Befehl erneut starten.
- **Nach einem Neustart des Rechners:** Terminal öffnen, in den Projektordner wechseln, `export OPENALEX_API_KEY=…` setzen und den Startbefehl aus Schritt 3 unverändert ausführen. Der erste Lauf prüft die Daten beim Backup mit `dfx verify`.

## 5. Ablauf der Auswertung

Erst wenn der Harvest vollständig ist und die Flüsse erhoben sind (Abschnitt 6), laufen nacheinander:
- `build`
- `evaluate` für beide Outcomes und alle drei Horizonte
- die ex-ante-Variante

## 6. Feldpaar-Flüsse (D6)

- **Status:** Die Flüsse gehören zum Umfang, sind aber noch nicht gebaut. Weder die Stichprobenstufe noch die Features existieren.
- **Erhebung:** eine eigene, papierunabhängige Stufe in eigener Datenwurzel. Sie kann parallel zum Paper-Harvest oder danach laufen.
  - Design laut Simulation: S1200 ist das kleinste, das R1 und R2 erfüllt.
  - Umfang: etwa 6.048 Requests, höchstens 9.072, etwa USD 0,60–0,91 (Schätzung).
  - **Das Design braucht noch Ihre Freigabe.**
- **Integration:** Die Flow-Features werden als zusätzlicher Block gebaut, vor `dfx build` und der finalen Auswertung. Das ist der einzige noch nötige Entwicklungsschritt; den Paper-Harvest verzögert er nicht.
