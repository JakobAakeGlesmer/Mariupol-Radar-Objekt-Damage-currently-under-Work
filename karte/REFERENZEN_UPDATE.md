# Referenzupdate vom 10.12.2026

## Installation

1. Aktuellen Repository-Stand herunterladen (Code > Download ZIP) und entpacken.
2. Die separat bereitgestellte Datenbank `map.sqlite` nach `karte/` kopieren. Vorhandene Datenbank vorher sichern. Den laufenden Kartenserver vor dem Austausch mit Strg+C beenden.
3. `karte/START_KARTE.bat` starten; Browser mit Strg+F5 aktualisieren.

Die Datenbank enthält die bisherigen optischen Messungen und die zusätzlichen Referenzen. Radar und Fusion bleiben ausdrücklich unberechnet. Große PlanetScope-Bilder werden für die Anzeige nicht benötigt.

## Darstellung

Referenz-Tabelle: Quelle, Originalcode, Klasse, Datum und Hinweise. HRW ohne Datumsfeld sowie ungeklärte Codes erscheinen nur als undatierte Belege. Sie verändern keine zeitliche Kartenfarbe. Grau bedeutet unbekannt, nicht unbeschädigt. Violett kennzeichnet unterschiedliche dokumentierte Bewertungen, die auch aus verschiedenen Zeitständen stammen können. Keine Mehrheitsentscheidung oder Gleichsetzung der Klassensysteme.

Mariupol War: Code 1 = Damaged und Code 2 = Destroyed, anhand der vom Nutzer bereitgestellten Originalkarten-Screenshots geprüft (68 Zakhysnykiv Ukrainy Ave., id 3948, sowie 51st School, id 3946). Das Website-Symbol ~ bedeutet laut geprüftem Tooltip „Probably the event happened earlier“. Die Bedeutung des internen exact-Felds wird NICHT abgeleitet: Rohwert bleibt erhalten, alle Termine werden konservativ als Website-Zeitangaben, nicht als exakte Ereignistage, bezeichnet. Medienzeit wird separat angezeigt. Codes 3/4 bleiben ungeprüft. 2024-12-31 wird als auffälliger Platzhalter ausgeschlossen. Originalquelle: https://mariupol-war.in.ua/about/

HRW: Damaged und No Visible Damage unverändert, Beobachtungszeitraum ungeklärt. Azovstal: Schadens- UND Objektcodes unbestätigt, daher reine Rohbelege ohne abgeleitete Gebäudeschadensklasse. Quellenabhängigkeit nicht ausgeschlossen.

## Räumliche Zuordnung

Vorhandene 37.089 Gebäude-IDs bleiben erhalten. Verarbeitung für Flächenvergleiche in EPSG:32637. Punkte: genau ein Schnitt mit Gebäude. Polygone: genau ein Überlappungskandidat mit positiver Fläche >0,01 m² und Schnittfläche/Vereinigungsfläche (IoU) >=0,5. Kein automatischer nächster Nachbar. Schwellenwert ist eine konservative Arbeitsregel, keine validierte Genauigkeitsgarantie. 1 fehlerhaft verschachtelte GeoJSON-Geometrie wird ausgelassen; keine stillschweigende Reparatur. Bericht: `ergebnisse/referenz_import.json`. Nicht zugeordnete Objekte können außerhalb der Gebäudebasis liegen oder durch Lage-/Geometrieunterschiede verfehlt werden.

## Reproduzieren

Python mit shapely und pyproj (Versionen siehe requirements im code-Ordner):

```bash
python karte/import_references.py --base karte/map.sqlite --out karte/map_neu.sqlite --unosat2 daten/Unosat_original2.gpkg --hrw daten/UKR_Mariupol_HRW.gpkg --war daten/buildings.geojson
python -m unittest discover -s karte -p 'test_reference*.py'
```

Das Skript schreibt eine NEUE Datenbank, überschreibt nie die Basis. Anschließend map_neu.sqlite als map.sqlite in einer separaten Kartenkopie verwenden. Alte UNOSAT-Livoberezhnyi-Beobachtungen werden erhalten; zusätzliche Quellen werden vor Reimport quellenweise ersetzt, um Doppelzählung zu vermeiden. Eingabedatei-Hashes sind im Bericht vermerkt. Rohdaten und Datenbank werden nicht nach GitHub hochgeladen.
