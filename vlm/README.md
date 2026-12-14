# Qwen-Pilot zum 14.03.2022

## Gemeinsamer Datensatz vom 14.12.2026

Mariupol_Qwen_6_Varianten.zip enthält chips und charts für dieselben 2.883 IDs, davon 544 mit dokumentiertem Schaden und 2.339 ohne sichtbaren Schaden. Beide Ordner im Projektverzeichnis entpacken. Ältere Einzeldownloads sind dafür entbehrlich. Der GPU-Funktionstest in Start_Qwen.ipynb benötigt das gemeinsame Daten-ZIP und das GitHub-Repository als ZIP. Das Notebook wurde auf Syntax geprüft, noch nicht auf einer GPU ausgeführt. Die bisherigen Kartenprognosen stammen weiterhin vom Random Forest.

Zur Reproduktion mit GDAL, NumPy und Pillow aus dem Projektverzeichnis die Radarpaare mit radar_pairs.py erstellen und anschließend ausführen:

```bash
python vlm/optical_pairs.py february upload radar_ready/chips ready/chips
```

february enthält die beiden Original-TIFFs vom 14.02. Im Ordner upload liegen Planet_Maerz_klein.tif und die Originalmaske 20220313_081518_44_227b_3B_udm2_clip.tif. Der März-Ausschnitt reicht von 385500/5222100 bis 401400/5214600 in EPSG:32637. Alle vier Raster wurden anhand der Geotransformation auf denselben Pixelbereich zugeschnitten. Für RGB gilt für beide Aufnahmen dieselbe feste Darstellung clip((SR-Rohwert − 150)/1950, 0, 1) hoch 0,8. Ungültige Pixel bleiben schwarz. Mindestens 90 % des Ausschnitts und 95 % des zentralen 32 × 32-Bildbereichs müssen klar und gültig sein. Von 2.887 Radarpaaren entfielen eines im Februar und drei im März. In der Reihenfolge der fünf Testgebiete verbleiben 575, 580, 578, 571 und 579 Fälle. Zum Packen des Datensatzes wurden die Diagramme auf die IDs aus ready/chips/manifest.json begrenzt und dieses Manifest für beide Ordner verwendet. Die nachstehende frühere Rasterio-Variante mit vollständigen TIFFs verwendet andere RGB-Skalierung. Für die Reproduktion des aktuellen Pakets gilt der GDAL-Weg oben.

## Ursprünglicher Versuchsplan

Geplant sind zwei getrennte Experimente mit jeweils drei unabhängigen LoRA-Adaptern pro Testgebiet. Jeder Lauf beginnt mit Qwen2.5-VL-3B-Instruct. Optik und Radar sehen je ein Bild, die Fusion erhält beide Bilder in derselben Anfrage. UNOSAT Livoberezhnyi liefert ausschließlich die Zielklasse für die Verlustfunktion und die spätere Prüfung. Kein Kartenhintergrund, keine Referenzmarkierung, keine RF-Scores im Prompt. Die Zuordnung stammt aus dem geprüften März-Pilotbestand in modell.json. Klasse 1 umfasst mäßigen und schweren Schaden sowie Zerstörung, Klasse 0 bedeutet kein sichtbarer Schaden. Keine Aussage über den Schadenstag.

## Stand

Die 5.802 Diagramme wurden aus 2.901 Gebäuden erstellt. Die fünf räumlichen Gruppen stammen aus dem RF-Pilot. Der Ausschlussabstand beträgt hier ca. 250 m in Ost-West-Richtung. Der Bildlauf kann die gemeinsame Stichprobe verkleinern. Der Vergleich verwendet hierfür --common bei allen sechs Varianten. Für einen direkten RF-Vergleich müsste auch dieser auf denselben Gebäuden mit demselben Abstand neu trainiert werden.

Die Diagramme zeigen Rot, NIR und NDVI bzw. VV und VH auf festen Skalen. Die orange Linie markiert den 24. Februar. Frühere Werte werden auf die Achsengrenzen begrenzt, ebenso alle weiteren Punkte. Nur ein optischer und ein Radar-Termin nach dem 24. Februar liegen vor dem Stichtag. Die Bildpaare nutzen RGB bzw. eine feste Farbkodierung aus VV, VH und VV minus VH. Die Experimente unterscheiden sich auch in zeitlicher Abdeckung und Kanälen. Ein Unterschied lässt sich nicht allein der Darstellungsart zuschreiben. Radar vom 4. März kann spätere Schäden übersehen.

## Vorbereitung im Repository-Hauptordner

1. Das Diagramm-ZIP hier entpacken, sodass charts/manifest.json vorliegt. Alternativ mit NumPy und Pillow ab 10.1 sowie karte/map.sqlite und karte/modell.json über `python vlm/charts.py` erzeugen.
2. 01_export_s1.js im Earth Engine Code Editor ausführen. Unter Tasks beide Exporte starten und S1_20220220.tif und S1_20220304.tif in raw/ speichern.
3. In raw/ zusätzlich die PlanetScope-Dateien zu 20220214_081950_57_227b und 20220313_081518_44_227b mit den Endungen _3B_AnalyticMS_SR_8b_clip.tif und _3B_udm2_clip.tif ablegen. Unterordner sind erlaubt. Lokale Dateien und Modellgewichte privat halten.
4. Mit Rasterio, NumPy und Pillow `python vlm/chips.py` ausführen. 160 m große Ausschnitte enthalten den cyanfarbenen Gebäudeumriss. Die Darstellung vergrößert Pixel, erzeugt keine zusätzliche räumliche Information. Registrierung, Wolkenmaske und Ausrichtung vor Training stichprobenartig kontrollieren.

## GPU-Lauf

Ein CUDA-kompatibles PyTorch mit passender torchvision-Version bereitstellen. Vorgesehene weitere Pakete über `python -m pip install transformers==4.57.1 peft==0.17.1 accelerate scikit-learn pillow numpy` installieren. Das Modell muss von Hugging Face geladen werden können. Die GPU-Umgebung und der Bildexport wurden noch nicht praktisch getestet.

Zunächst `python vlm/qwen.py charts optical 1 --smoke` für vier Trainingseinträge und zwei Testeinträge ausführen. Die Ausgabe dient nur dem Funktionstest. Danach den Bildtest mit `python vlm/qwen.py chips fusion 1 --common --smoke` ausführen. Erst wenn beide Tests und die Bildkontrolle passen, die vollständigen Läufe in Bash starten.

```bash
set -e
for source in charts chips; do
  for sensor in optical radar fusion; do
    for fold in 1 2 3 4 5; do
      python vlm/qwen.py "$source" "$sensor" "$fold" --common
    done
  done
done
python vlm/evaluate.py
```

30 Trainingsläufe mit einer Epoche, LoRA-Rang 8 und Lernrate 0,00005. Klassifikation über die beiden nächsten Token 0 und 1. Der Score ist unkalibriert. Schwelle 0,5 vorab festgelegt. Keine Optimierung an Testgebieten. runs/results.json enthält gepoolte Kennzahlen und Konfusionsmatrizen. Für die Karte bleiben die bisherigen RF-Ergebnisse aktiv. Bislang wurden die Diagramme und räumlichen Gruppen geprüft sowie der Auswertungscode mit synthetischen Vorhersagen getestet. Es liegen noch keine Qwen-Ergebnisse vor.

## Radar-Zwischenstand vom 14.12.2026

Mit den beiden Exporten vom 20.02. und 04.03.2022 lassen sich die Radarpaare separat erzeugen. GDAL mit Python-Bindings, NumPy und Pillow werden benötigt.

```bash
python vlm/radar_pairs.py raw radar_ready/chips
python vlm/qwen.py radar_ready/chips radar 1 --smoke
```

Das separat bereitgestellte Radar-ZIP kann alternativ nach radar_ready entpackt werden. Es enthält nur Radar und ein Manifest. Für den endgültigen Vergleich weiterhin chips.py mit beiden Sensoren und die gemeinsame Stichprobe verwenden. Der erste Schritt wurde ausgeführt, das GPU-Training steht aus.

Beide Bilder haben 1538 × 684 Zellen, EPSG:32637 und 10 m Rasterweite. Links steht der Februar, rechts der März. Cyan markiert den OSM-Grundriss. 14 Gebäude überschreiten den Ausschnitt von 160 × 160 m. Von 2.901 Diagrammfällen bleiben 2.887 vollständige Radarpaare, davon 545 mit Schaden. Keine ungültigen Rasterwerte in den ausgelieferten Ausschnitten. Diese Prüfung belegt keine räumliche Genauigkeit der Schadenszuordnung.
