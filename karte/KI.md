# Pilot für den 14. März 2022

Die Radar-Datenbank map.sqlite vom 10. Dezember und die separat gelieferte modell.json liegen zusammen im Ordner karte. START_KARTE.bat starten und Strg+F5 drücken. Unter Kartenfarbe ein KI-Modell wählen. Im Reiter KI lassen sich alle drei Schätzungen mit UNOSAT vergleichen, etwa für OSM 327873375. Grau bedeutet keine Schätzung. Beim Datumswechsel schaltet die Kartenfarbe zurück zur Referenz. Die KI-Details bleiben auf den 14. März bezogen.

## Fragestellung und Stichprobe

Lassen sich für UNOSAT Livoberezhnyi am 14.03.2022 mäßig beschädigte, schwer beschädigte oder zerstörte Gebäude zusammen von Gebäuden ohne sichtbaren Schaden unterscheiden? 2.901 von 2.968 Gebäuden erfüllen die Kriterien, davon 549 mit Schaden. Mögliche Schäden, widersprüchliche binäre Zuordnungen und unzureichende Messreihen bleiben außen vor. Fehlende Punkte gelten nie als unbeschädigt. Die Auswahl kann von später beobachteten Schäden abhängen. Die Ergebnisse gelten nur für diese Stichprobe. Im Mai fehlen in diesen datierten UNOSAT-Daten Fälle ohne sichtbaren Schaden.

## Vorgehen

Pro Sensor mindestens drei Termine vor dem 24. Februar. Letzter gültiger Termin ab 24. Februar strikt vor dem Stichtag, hier 13. März für Optik und 4. März für Radar. Optik nutzt acht Bänder und NDVI, mindestens fünf Pixel und 80 % gültigen Anteil im Rasterausschnitt. Pro Tag gewinnt die Szene mit den meisten gültigen Pixeln, danach dem höchsten Anteil. Radar nutzt VV und VH in dB mit mindestens fünf Zellen pro Polarisation und vollständigem Szenenumriss über dem Gebäude samt 10 m Umgebung. Je Variable gehen Differenz zum Vorkriegsmedian, Betrag dieser Differenz und mediane absolute Abweichung der Vorkriegswerte ein. Die Fusion kombiniert diese Merkmale. Die Tabelle im Reiter Fusion dient separat der zeitlichen Zuordnung.

Drei Random Forests mit je 300 Bäumen, mindestens fünf Fällen pro Blatt, ausgeglichenen Klassengewichten und Seed 402. Fünf geografische Streifen von West nach Ost nach Quantilen der Gebäudehüllenmittelpunkte. Jeder Streifen dient einmal als Testgebiet. Die Trainingsgebäude liegen mit ihren Hüllen in Ost-West-Richtung mindestens ca. 100 m außerhalb des jeweiligen Testbereichs. Die Umrechnung nutzt den Breitengrad 47,1°. Jedes Gebäude erhält genau eine Schätzung aus einem Lauf ohne sein Gebiet. Kein nachträglich optimierter Schwellenwert, keine externe Validierung.

## Ergebnisse bei Schwelle 0,5

| Modell | Treffer | Fehlalarme | Übersehen | F1 | Balanced Accuracy |
|---|---:|---:|---:|---:|---:|
| Optik | 74 | 118 | 475 | 0,200 | 0,542 |
| Radar | 20 | 206 | 529 | 0,052 | 0,474 |
| Fusion | 62 | 113 | 487 | 0,171 | 0,532 |

Die Fusion verbessert den gepoolten F1 hier nicht. Ein konstanter Klassifikator erreicht bei Balanced Accuracy 0,5. Die Gebiete enthalten sehr unterschiedliche Anteile beschädigter Gebäude (23 bis 249 Fälle bei jeweils rund 580 Gebäuden). Die Scores sind unkalibriert. Die deutlich ältere Radaraufnahme kann spätere Schäden nicht erfassen. Keine Aussage über den genauen Schadenstag, die Schadensstufe oder die gesamte Stadt.

## Reproduktion im Projektverzeichnis

Getestet mit Python 3.12 und scikit-learn 1.8.0. Das Training benötigt NumPy und scikit-learn. Die fertige Karte benötigt nur Python.

```bash
python -m pip install scikit-learn==1.8.0
python karte/train_models.py karte/map.sqlite karte
python karte/test_map.py
```

Das Training schreibt modell.json mit den Testprognosen und modellvergleich.json mit den aggregierten Ergebnissen in den Zielordner. Die Karte liest die Testprognosen beim Serverstart. Die Datenbank bleibt unverändert. Einzelprognosen lokal behalten. Die Kennzahlen pro Gebiet stehen in [modellvergleich.json](../ergebnisse/modellvergleich.json).
