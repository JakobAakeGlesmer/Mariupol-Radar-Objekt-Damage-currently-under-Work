# GEO402 – Gebäudeschäden in Mariupol
Jakob Åke Glesmer · Universität Jena

Ziel: Gebäudeschäden aus optischen und Radar-Zeitreihen vergleichen und den Zusatznutzen der Fusion untersuchen.

## KI-Pilot vom 13.12.2026

Optik, Radar und Fusion sind für 2.901 Gebäude im räumlichen Test vergleichbar. Siehe [Einrichtung und Auswertung](karte/KI.md). Frühere Angaben zum ausstehenden Training beziehen sich auf die vorherigen Projektstände.

## Früherer Stand
Die PlanetScope-Messwerte wurden erfolgreich für 37.089 Gebäude und 100 Szenen (33 Tage, Januar–Mai 2022) extrahiert. Dieses Paket enthält den ausgeführten Extraktionscode und eine reproduzierbare erste Analyse der Beobachtungsverfügbarkeit. Es enthält noch kein trainiertes KI-Modell und keine validierte Schadenskarte.

## Erste Visualisierung öffnen
`ergebnisse/Erste_Analyse.html` im Browser öffnen. Die Grafik ist eingebettet; kein Server und keine Internetverbindung nötig. CSV, SVG und JSON stehen zusätzlich separat bereit.

## Analyse reproduzieren
Voraussetzung: Python 3, für diese Bestandsanalyse keine Zusatzpakete.
Im Projektordner:
```sh
python code/01_pruefe_zeitreihe.py "PFAD/ZU/Auswertung_gesamt.zip"
```
Windows mit py-Launcher:
```bat
py -3 code/01_pruefe_zeitreihe.py "D:\jakob\Downloads\Mariupol_Data_psscene_analytic_8b_sr_udm2\Auswertung_gesamt.zip"
```
Den ZIP-Pfad an den tatsächlichen Speicherort anpassen. Ausgaben werden in `ergebnisse` neu erzeugt (bestehende Analyseberichte dort ersetzt).

## Extraktion reproduzieren
Die GeoTIFFs bleiben lokal und werden nicht in diesem Repository gespeichert.
```sh
python -m pip install -r code/requirements.txt
python code/planet_auswertung.py --root "PFAD/ZUM/PLANETORDNER" --buildings "PFAD/ZUR/Gebaeudebasis.gpkg" --all --out "NEUER_AUSGABEORDNER"
```
Es werden eine Gebäudebasis mit eindeutigem `building_id` und die zusammengehörigen SR-8-Band-TIFFs, UDM2-TIFFs sowie metadata.json benötigt. Unterordner werden durchsucht. Der fehlende CRS der konkret geprüften Gebäudebasis wird als EPSG:4326 interpretiert; für andere Daten nicht ungeprüft übernehmen.

## Code erklären
- Eingabe: GeoPackage-Geometrien und IDs, Szenen-Metadaten, SR-Raster und UDM2.
- Verarbeitung: Koordinaten transformieren; Bildfenster je Gebäude lesen; Pixelzentren im Polygon auswählen; clear=1, UDM1=0, alle acht SR-Werte >0.
- Merkmale: Median der acht SR-Rohwertbänder und pixelweiser NDVI-Median, gültige Pixel und Status.
- Analyse: vollständige IDs prüfen; Gebäude mit Beobachtung pro Tag zählen (keine Doppelzählung von Szenen); vor/nach 24.02. vergleichen.
- Ausgabe: Szenen-CSV, Tages-CSV, Prüfbericht, SVG und HTML.

## Methodische Grenzen
Messwerte sind keine Schadenslabels. Status `messwerte` bedeutet mindestens ein gültiges Pixel. Die zusätzliche Schwelle ≥5 Pixel und ≥80% ist explorativ; Anteil nur im Rasterausschnitt, keine garantierte Gesamtgebäudeabdeckung. Noch keine Feinregistrierung oder radiometrische Harmonisierung, kein Umgebungsring. Maskenfehler und Mischpixel bleiben möglich. Fehlende Referenzpunkte ≠ unbeschädigt. Zeitlich und räumlich unabhängige Evaluation bleibt erforderlich.

## GitHub
Repository: https://github.com/JakobAakeGlesmer/GEO402-Mariupol

Rohdaten sind nicht enthalten. Die Analyse benötigt die lokal erzeugte Datei `Auswertung_gesamt.zip`; für eine erneute Extraktion werden zusätzlich die lizenzierten PlanetScope-Daten und `Gebaeudebasis.gpkg` benötigt. Zugriff und Nutzungsrechte müssen für eine unabhängige Reproduktion gesondert bereitgestellt bzw. geklärt werden.

## Weitere Arbeit
Tagesweise Messreihen zusammenstellen, Lagegenauigkeit prüfen, datierte Referenzlabels zuordnen, optische Modelle und Radar-/Fusionsmodelle mit räumlich getrennten Testgebäuden vergleichen. Eine erste lokale interaktive Gebäudekarte ist unter `karte/` implementiert: Grundrisse anklicken, optische Messreihen und eindeutig zugeordnete UNOSAT-Beobachtungen ansehen. Radar und Fusion bleiben noch offen. Start und Datenaufbereitung: [Kartenanleitung](karte/ANLEITUNG.md). Die Datenbank wird separat bereitgestellt und nicht in Git gespeichert.


## Datierte Referenzkarte
Die Karte unterstützt eine Datumsauswahl, Schadensfarben aus UNOSAT und einen anklickbaren Beobachtungsverlauf je Gebäude. Maßgeblich ist die letzte dokumentierte Bewertung bis zum gewählten Datum, nicht ein interpolierter Zustand. Die vorhandene `map.sqlite` bleibt kompatibel. Anleitung: [karte/ANLEITUNG.md](karte/ANLEITUNG.md).
