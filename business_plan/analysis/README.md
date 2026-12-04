# Analyse-Skripte zum Businessplan

Alle Skripte lesen nur vorhandene Dateien; keines sendet eine Anfrage an OpenAlex oder verändert das Forschungsprojekt.

## Zusatzauswertung „Radar-Sicht“ (Abschnitt 1.4 des Businessplans)

Benötigt Python 3 mit `polars` und `numpy`. Aufruf aus einem beliebigen Ordner, Ausgaben in `<out>`:

```bash
P=/Users/canis/forecasting-scientific-ideas
python3 radar.py $P eval_C1_20261122T171642Z C1 "b0_climatology,b1_gravity,m1[base],m1[semantic],m1[social+citation+semantic],m2_boosted" <out>
python3 radar.py $P eval_A1_20261122T183400Z A1 "b0_climatology,b1_gravity,m1[semantic],m1[social+citation+semantic],m2_boosted" <out>
python3 radar.py $P eval_C1_exante_20261122T211732Z C1x "b0_climatology,m1[base],m1[semantic],m1[social+citation+semantic]" <out>
python3 radar.py $P eval_A1_exante_20261122T220108Z A1x "b0_climatology,m1[semantic],m1[social+citation+semantic]" <out>
python3 radar.py $P eval_C3_20261122T194727Z C3 "b0_climatology,b1_gravity,m1[semantic],m1[social+citation+semantic],m2_boosted" <out>
cd <out> && python3 summ.py          # -> radar_summary.csv (Fangquoten, Lift je Lauf/Modell/Zielfeld)
python3 boot2.py $P eval_C1_20261122T171642Z C1 "m1[social+citation+semantic],m1[semantic],b1_gravity,b0_climatology,m2_boosted" 500 <out>
```

Die Ergebnisse vom 24.11.2026 liegen in `radar_outputs/`.

## Finanzmodell

```bash
python3 fin_model.py      # -> out/fin_results.json, out/fin_tables.md
python3 sens.py           # -> out/sensitivity.json
python3 build_fin_md.py   # -> financial_model.md
python3 charts.py         # -> out/fig/*.png (Abbildungen des Businessplans)
```

Alle Annahmen (Preise, Neukunden, Kündigungen, Personal, Sachkosten, Marktgrößen) stehen oben in `fin_model.py`.
