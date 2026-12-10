# Radar und zeitliche Merkmalsverknüpfung – 10.12.2026

## Karte aktualisieren

1. Laufenden Kartenserver mit Strg+C schließen.
2. Aktuellen Stand des GitHub-Repositories laden (`git pull` oder Code → Download ZIP und entpacken).
3. Bisherige `karte/map.sqlite` sichern. Die `map.sqlite` aus dem separat gelieferten Datenbank-ZIP nach `karte/` kopieren.
4. `karte/START_KARTE.bat` starten. Browser mit Strg+F5 neu laden.
5. Gebäude anklicken und Radar oder Fusion auswählen. Der Datumsregler steuert weiterhin die Referenzkarte, nicht die vollständigen Messreihen.

## Inhalt

37.089 Gebäude, 482.157 Radar-Messungen, 13 Termine vom 03.01. bis 27.05.2022. Alle acht exportierten CSV-Dateien wurden geprüft; keine unbekannten Gebäude-IDs, doppelten Gebäude/Szene-Paare oder fehlenden VV/VH-Mediane. Jede Messung erfüllt die technische Mindestregel: mindestens fünf gültige Rasterzellen je Polarisation und vollständige Abdeckung der Auswertungsgeometrie durch den Szenenumriss. Das ist keine unabhängige Validierung der Datenqualität oder Schadenserkennung.

Radar: Sentinel-1A, absteigende Bahn 94, VV/VH, Gebäude plus 10 m Umgebung, Median der dB-Werte. Fünf Vorkriegstermine bilden die Median-Basis. Die Radaransicht zeigt die Messwerte und deren Abweichungen von dieser Basis. Die Kartenfarbe „Nutzbare Radar-Beobachtungstage“ beschreibt Verfügbarkeit über den gesamten Zeitraum.

Fusion: zunächst zeitlich verknüpfte Merkmale, **kein trainiertes Schadensmodell**. Je optischem Datum wird nach Qualitätsfilter (n≥5, f≥0,8) die Szene mit den meisten gültigen Pixeln gewählt. Dazu wird die letzte Radaraufnahme vor oder genau zum optischen Aufnahmezeitpunkt verwendet, höchstens zwölf Tage alt. Kein Zukunftswert, keine zeitliche Interpolation. Angezeigt werden NDVI, ΔNDVI, ΔVV, ΔVH und der Zeitabstand. Die Basismediane benötigen mindestens drei Vorkriegstermine und beziehen sich auf die gesamte Vorkriegsperiode; sie sind für rückblickende Analysen gedacht. Für ein späteres Modell können weitere optische Bänder ergänzt werden.

Radar und optische Messwerte beschreiben unterschiedliche Flächen. Rasterweite ist nicht räumliche Auflösung. Nachbargebäude, Boden, Feuchtigkeit und Aufnahmegeometrie können Radaränderungen beeinflussen. Wiederverwendete Radarwerte sind keine unabhängigen neuen Beobachtungen. Die optische Qualitätsfraktion gilt innerhalb des Rasterausschnitts, nicht zwingend für das gesamte Gebäude. Keine dieser Regeln liefert bereits Schadensklassen. Vor Modelltraining sind zeitlich geeignete Referenzlabels und räumlich getrennte Trainings-/Testgebiete nötig.

## Reproduzieren

Python-Standardbibliothek genügt für Radarimport und Kartenbetrieb. Die Referenzen und optischen Beobachtungen werden aus der bestehenden Datenbank übernommen. Keine großen Rasterdownloads erforderlich.

```bash
python karte/import_radar.py --base karte/map_referenzen.sqlite --archive PFAD_ZUM_RADAR_ZIP --out karte/map_radar.sqlite --report ergebnisse/radar_gesamt_pruefung.json
python karte/server.py --db karte/map_radar.sqlite
```

Der Import verweigert vorhandene Ausgabedateien, prüft IDs, OSM-IDs, Metadaten, Zeitstempel, endliche Werte, Duplikate und die vollständige Gebäude/Szenen-Matrix. Die Zahl acht Exportdateien und 13 Szenen ist auf diesen konkreten Export festgelegt. Für neue Exporte müssen diese Erwartungen ausdrücklich überprüft werden.

## Prüfung

```bash
cd karte
python -m unittest test_radar test_reference_states
```

Integrationstest mit der aktualisierten Datenbank:

```powershell
$env:MAP_TEST_DB="map_radar.sqlite"
python test_map.py
```

Geprüft: 11 Unit-Tests, JavaScript-/Python-Syntax, HTTP-API mit allen 37.089 Gebäuden, 13 Radar-Terminen je Gebäude, fünf Basis-Terminen, Messwertpaaren, Referenzständen und SQLite-Integrität. Der Integrationstest wurde zusätzlich mit der älteren Datenbank ohne Radar ausgeführt. Optische Beobachtungen und Referenzzeilen sind unverändert. Eine visuelle Browserprüfung wurde nicht durchgeführt. Der separate Referenzimport-Test benötigt Shapely; dieser Import wurde für das Radarupdate nicht verändert.
