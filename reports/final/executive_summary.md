# Executive Summary: Wohin wandern Ideen?

**Stand:** 23. November 2026. Alle Evaluationsläufe sind abgeschlossen: Kontakt und bestätigte Ankunft mit Horizont 1 und 3 Jahre sowie die Ex-ante-Varianten für Horizont 1. Für Horizont 5 ist auf den Entwicklungsjahren kein Testjahr auswertbar.

## Fragestellung
Lässt sich vorhersagen, ob und wohin eine Arbeit aus Mathematik oder Physik in eine andere Subdisziplin gelangt? Verbessern soziale, zitationsbasierte und semantische Information diese Vorhersage über Basisraten hinaus (RQ1)?

## Daten und Design
- 42.000 Arbeiten aus Mathematik und Physik (2004–2024), aus OpenAlex erhoben für USD 15,38. Die 320 Arbeiten des Probelaufs sind ausgeschlossen.
- Prognosen für jedes Paar aus Arbeit und einer der 251 übrigen Subdisziplinen, jährlich ab 2012.
- Zwei Outcomes:
  - **Kontakt:** die erste Zitation aus dem Zielgebiet.
  - **Bestätigte Ankunft:** Zitationen durch zwei Werke ohne gemeinsame Autoren.
- Training nur mit Information bis zum Prognosezeitpunkt; bewertet auf den Testjahren 2015–2018 (bei Horizont 3: 2016–2018).
- Die Bestätigungsjahre 2019–2021 sind gesperrt. Die Prognosen sind nicht prospektiv validiert.

## Ergebnisse

Skill gegenüber der Klimatologie (kalibriert, gewichtet, 95 %-Intervall):

| Lauf | B1 Gravitation | M1 ohne Kanäle | M1 alle drei Kanäle | M2 Boosting |
|---|---|---|---|---|
| Kontakt, h = 1 | 0,027 | 0,120 | **0,278** [0,268; 0,286] | 0,313 |
| Kontakt, h = 3 | 0,021 | 0,127 | **0,285** [0,274; 0,294] | 0,324 |
| Ankunft, h = 1 | 0,065 | 0,177 | **0,499** [0,491; 0,508] | 0,530 |
| Ankunft, h = 3 | 0,060 | 0,175 | **0,495** [0,484; 0,506] | 0,520 |
| Kontakt, h = 1, ex ante | – | 0,077 | **0,213** [0,207; 0,221] | – |
| Ankunft, h = 1, ex ante | – | 0,095 | **0,280** [0,268; 0,290] | – |

1. **RQ1 ist mit Ja zu beantworten.** Die drei Kanäle verbessern die Prognose für beide Outcomes und beide Horizonte deutlich: um 28 % beim Kontakt und um 50 % bei der bestätigten Ankunft.
2. **Schon bei Veröffentlichung ist viel vorhersehbar.** Mit Information, die bei Veröffentlichung feststeht, bleiben 21 % (Kontakt) und 28 % (Ankunft). Team-Vorgeschichte, Referenzen und Text tragen dazu etwa gleich viel bei; der Text ist trotz einfacher TF-IDF-Repräsentation gleichauf.
3. **Frühe Zitationen bringen den Rest.** Die Zitationen bis zum Prognosezeitpunkt erklären den Vorsprung des Zitationskanals im Hauptlauf. Bei der bestätigten Ankunft überschneiden sie sich teilweise mit dem Ereignis selbst. Der Hauptwert von 0,499 ist dort eher eine Obergrenze, der Ex-ante-Wert von 0,280 die vorsichtige Gegenschätzung ohne jede spätere Information.
4. **Größe und Popularität verraten kaum das Wohin.** Das Gravitationsmodell und M1 ohne Kanäle sind beim Top-3-Ranking in allen Läufen schlechter als die Klimatologie.
5. **Mathematik streut weiter als Physik.** 46 % der Kontakte aus der Mathematik gehen in andere Domänen (Lebens-, Gesundheits-, Sozialwissenschaften), aus der Physik 16 %. Die Medizin ist nach der Mathematik selbst ihr häufigstes Zielfeld. Die Ziele der Physik sind leichter zu treffen (Median-Rang 3 statt 8 beim Kontakt). Die Kontakte der Mathematik in Sozial- und Wirtschaftswissenschaften und in die Psychologie unterschätzt das Modell um 20–37 %.
6. **Das Modell ist gut beim Ranking, schwach bei Niveauänderungen.** In 54–56 % der Fälle mit Kontakt (Ankunft: 84–87 %) liegt ein erreichtes Gebiet unter den drei höchsten Prognosen von M1. Beim Kontakt 2016 und bei Horizont 3 in den Jahren 2017 und 2018 unterschätzen aber alle Modelle die Zahl der Ereignisse um 11–29 %.
7. **Die Ergebnisse sind stabil.** Die Rangfolge der Modelle ist in jedem Testjahr gleich. Ohne die 0,40–0,56 % Beobachtungen außerhalb des Trainingsbereichs (D10) ändert sich kein Skill um mehr als 0,002.

**Korrigierter Befund aus dem ersten Entwurf:** Dass die Mathematik in der Stichprobe 47 % mehr Kontakte erzeugt, liegt an der Schichtung nach Zitationen. Gewichtet sind die Raten fast gleich: Kontakt 0,032 % gegenüber 0,030 %, Ankunft 0,016 % gegenüber 0,018 %. Der höhere Skill der Mathematik verschwindet ex ante.

**Kernaussage:** Wohin eine Arbeit wandert, lässt sich vor allem aus den Wegen ablesen, die sie mitbringt, und aus den ersten Schritten, die sie schon gemacht hat. Die mitgebrachten Wege sind ihre Referenzen, die Vorgeschichte ihrer Autoren und ihr Text. Größe und Popularität tragen dazu kaum bei.

## Grenzen
- Horizont 5 ist nicht auswertbar; Horizont 3 hat nur drei Testjahre.
- RQ2, die D6-Flüsse, der Klassifikatorvergleich, Establishment und Embeddings sind nicht umgesetzt.
- Es gibt keinen unberührten Holdout: Die Testjahre waren im Probelauf mit 320 Arbeiten sichtbar.
- Die Stichprobe ist nach der Zitationszahl von 2026 geschichtet.
- Die Werte je Zielfeld und je Testjahr haben keine Intervalle. Unterschiede zwischen den Feldern wurden nicht formal getestet.
- Alle Ergebnisse beschreiben Prognosegüte, keine kausalen Effekte.

## Dateien
- Report: `reports/final/project_report.pdf` (Quelle: `project_report.tex` und `sections/`)
- Analyseinventar: `reports/final/analysis_inventory.md`
- Ergebnisse: `data/university/runs/eval_*` und `reports/final/results/`
