# Prüfung optischer Trainingsdaten

Diese Prüfung verbindet datierte UNOSAT-Beobachtungen mit optischen Messwerten bis zum jeweiligen Referenzdatum. Sie trainiert kein Modell.

2,968 Gebäude, 5,866 Gebäude-Datum-Paare.

| Referenzdatum | Paare | Schaden, geeignet* | Kein sichtbarer Schaden, geeignet* | Geeignete Paare mit ≥3 aktuellen Tagen |
|---|---:|---:|---:|---:|
| 2022-03-14 | 2968 | 549 | 2352 | 0 |
| 2022-05-07 | 378 | 364 | 0 | 364 |
| 2022-05-08 | 787 | 768 | 0 | 768 |
| 2022-05-12 | 1733 | 1637 | 0 | 1637 |

*Geeignet bedeutet hier ausschließlich: eindeutige binäre Kandidatenklasse, mindestens drei Vorkriegstage und mindestens ein gültiger Tag im 30-Tage-Fenster bis zum Referenzdatum. Kein Nachweis zuverlässiger Schadenserkennung.

## Konsequenzen für das nächste Modell

- Mai enthält in den hier eingebundenen datierten Bewertungen keine Negativklasse. März-Negativlabels dürfen nicht nach Mai übertragen werden.
- Ein März-Vergleich ist allenfalls eine explorative Auswertung innerhalb dieser Referenzstichprobe. Die Auswahl der Gebäude kann von später festgestellten Schäden abhängen.
- Ein einzelner aktueller Aufnahmetag trägt einen Vorher-Nachher-Vergleich, aber keinen belastbaren Verlauf nach Kriegsbeginn.
- Die Raster-Messwerte müssen vor Training auf Lageabweichungen, Mischpixel und radiometrische Unterschiede geprüft werden. Der Qualitätsanteil garantiert keine vollständige Gebäudeabdeckung.
- Für Mai werden datierte Bewertungen von Gebäuden ohne sichtbaren Schaden benötigt. HRW ist erst nach Prüfung des Aufnahmezeitraums nutzbar.
- Alle Termine desselben Gebäudes müssen im selben räumlichen Trainings-/Validierungs-/Testbereich bleiben. Hyperparameter und Schwellenwerte nicht an Testgebäuden festlegen.
- Possible Damage und abweichende Klassen werden nicht binär umgedeutet. Originalklassen, Sicherheit, Referenzpunkte und Ausschlussgründe stehen in der CSV.
- Die Zielvariable damage_candidate unterscheidet sichtbaren Schaden von keinem sichtbaren Schaden; sie bedeutet nicht zerstört/nicht zerstört.

## Reproduktion

```sh
python code/02_pruefe_trainingsdaten.py --db karte/map.sqlite --out ergebnisse/trainingsdaten
```

Nur Python-Standardbibliothek erforderlich. Die Datenbank wird schreibgeschützt geöffnet; Berichte im Ausgabeordner werden ersetzt. Spektralbänder bleiben Produkt-Rohwerte, NDVI ist dimensionslos. Es werden Tagesmediane der bereits gebäudeweise extrahierten Werte verwendet. Zeitfenster und Schwellen sind explorativ festgelegt, nicht optimiert.
