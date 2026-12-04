# Zweiter Live-Test – Plan (vor der Ausführung)

**Status:** vorbereitet und auf dem synthetischen Korpus geprobt. Es wurde kein Request gesendet. Der Test läuft in Ihrem Terminal, weil der API-Schlüssel nur dort liegt.

## Ausgewähltes Paper und Eignung

**W2088770862.** Die folgenden Angaben stammen aus dem Cache der Dry-Run-Abfrage vom 16./17. Nov.; es wurde dafür kein neuer Request gesendet.

| Merkmal | Wert |
|---|---|
| Typ und Datum | Artikel, 30.07.2014 |
| Primärthema | Astronomy and Astrophysics (3103), Feld Physics and Astronomy (Wert 0,94) |
| Autoren | 3 |
| Referenzen | 28 |
| Zitationen | von mindestens einem Dry-Run-Paper zitiert, also mindestens 1 |
| Ausschluss | kein Dry-Run-Paper, nicht das Paper aus Test 1 |

**Feste Auswahlregel (ohne Kenntnis des Ergebnisses).** In Frage kamen alle Werke, die im Dry Run als zitierende Werke erfasst wurden und alle folgenden Bedingungen erfüllen:

- Mathematik oder Physik, Wert des Primärthemas ≥ 0,9;
- Artikel, 2004–2018;
- 2–6 Autoren;
- selbst von mindestens einem Dry-Run-Paper zitiert;
- weder Dry-Run-Paper noch Test-1-Paper.

Dabei gilt:
- Referenzen sind durch die Konstruktion sicher, denn das Werk zitiert ein Dry-Run-Paper.
- Mindestens eine Zitation ist ebenfalls sicher, denn ein Dry-Run-Paper zitiert das Werk.
- Ergebnis: 20 Kandidaten, davon das erste in SHA-256-Reihenfolge der ID.
- Mit der strengeren Bedingung „von mindestens 2 Dry-Run-Papers zitiert“ gab es keinen Kandidaten.

**Prüfung beim Abruf.** Der Harvest prüft vor dem Speichern erneut Artikeltyp, Feld, Jahr und Ausschlussliste. Liegt das Paper inzwischen außerhalb der Population, stoppt er; der Umfang wird nicht angepasst.

**Was das Paper nicht abdeckt:** Mit 28 Referenzen wird das Bündeln von mehr als 100 Referenzen pro Request nicht geprüft.

## Kumulative Kostenbegrenzung (geprüft)

- **Wie die Grenze wirkt:** Sie wird je Datenwurzel aus deren Ledger gelesen und vor jedem kostenpflichtigen Request geprüft.
- **Gleiche Datenwurzel:** Test 2 läuft deshalb in `data/livetest`. Der Ledger enthält dort Test 1 mit USD 0,0592. Bei `spend_limit_usd: 0.25` bleiben genau **USD 0,1908**; das ist auf einer Kopie des Ledgers nachgerechnet.
- **Keine Umgehung durch neue Datenwurzel:** Eine neue Datenwurzel würde bei 0 beginnen und wird deshalb nicht benutzt.
- **`dfx harvest --add-test-papers` erlaubt nur:**
  - die Erweiterung von `sample.target_ids`, wobei alle bisherigen Papers bleiben;
  - strengere Sicherungen.
- **Abgelehnt wird:** jede andere Änderung, das Erhöhen der Grenzen oder das Entfernen von Papers.
- **Neue Sicherung `source.require_reported_cost: true`:** Meldet die API für einen kostenpflichtigen Request keine Kosten, wird der Request mit dem Listenpreis erfasst und der Lauf sofort gestoppt.
- **Neu abgerufen werden nur die papierabhängigen Stufen** (Ziel-Papers, zitierende Werke, Referenzen, Autorenhistorien). Probe, Größen und Atlas-Texte kommen aus dem Cache.
- **Wiederaufnahme:** Wird die Erweiterung unterbrochen, führt der nächste Lauf diese Stufen erneut aus dem Cache aus; gespeicherte Antworten kosten nichts.
- **Tests:** synthetisch geprüft mit 87 Tests, davon 3 neue.

## Erwartete Requests (Schätzung)

| Stufe | Erwartet | Obergrenze (Schätzung) |
|---|---|---|
| Ziel-Papers (beide IDs, ein Request) | 1 | 1 |
| Zitierende Werke (beide Papers gebündelt, 100 je Seite) | 1–2 | 5 |
| Referenz-Metadaten (28 IDs) | 1 | 1 |
| Autorenhistorien (3 neue Autoren, 100 Werke je Seite; Autor aus Test 1 im Cache) | 3–10 | 45 |
| Probe, Größen, Atlas-Texte | 0 (Cache) | 0 |
| **Summe** | **etwa 6–14 (USD 0,0006–0,0014)** | **etwa 52 (USD 0,0052)** |

Die Obergrenze liegt weit unter dem Rest von USD 0,1908. Ein größerer Harvest ist ausgeschlossen: Es werden nur die gelisteten IDs abgerufen, und die Stufen ohne Paperbezug werden nicht wiederholt.

## Befehle (Projektordner, Terminal mit OPENALEX_API_KEY)

```bash
uv run dfx harvest --profile livetest --show | tail -2
#   erwartet: "Already spent in .../data/livetest: $0.0592; cap $0.25; remaining $0.1908" - sonst NICHT weiter
uv run dfx harvest --profile livetest --approve <Hash> --add-test-papers
uv run dfx harvest --profile livetest --approve <Hash>       # Resume-Prüfung: "Live requests this run: 0"
uv run python archive/deferred_non_university/scripts/live_test2_report.py                     # Messbericht (offline)
```
