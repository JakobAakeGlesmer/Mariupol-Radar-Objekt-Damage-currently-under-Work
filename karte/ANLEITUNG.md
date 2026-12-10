# Interaktive Gebäudekarte – Mariupol

## Fertiges Kartenpaket starten (Windows)
1. Die gesamte ZIP-Datei über **Alle extrahieren** entpacken.
2. Im entpackten Ordner `START_KARTE.bat` doppelklicken. Python 3 muss installiert sein, Zusatzpakete sind zum Betrachten nicht nötig.
3. Das Browserfenster öffnet sich unter `http://127.0.0.1:8765`. Falls nicht, die Adresse selbst öffnen. Das schwarze Konsolenfenster offen lassen.
4. In der Karte zoomen und einen Grundriss anklicken. Alternativ im Suchfeld eine OSM-ID eingeben, beispielsweise `103404674`, und den Treffer auswählen.
5. Unter **Optik** Messgröße und Qualitätsfilter wählen. Unter **Referenz** stehen die zugeordneten UNOSAT-Originalbewertungen. **Radar** und **Fusion** sind ausdrücklich noch nicht berechnet.
6. Zum Beenden im Konsolenfenster Strg+C drücken.

Alternativ: `python server.py` bzw. `py -3 server.py`. Bei belegtem Port: `py -3 server.py --port 8767`.

Die Anwendung läuft vollständig lokal, ohne Internet, Basiskartenanbieter, API-Schlüssel oder Upload. Gezeigt werden die OSM-Grundrisse des vorhandenen Gebäudeausschnitts, keine vollständige Stadtkarte mit Straßen und Satellitenhintergrund. Der Maßstab ist näherungsweise für Mariupol berechnet.

## Datenstand
- 37.089 Gebäude aus der übergebenen Gebäudebasis; 100 PlanetScope-Szenen, 33 Tage vom 13.01. bis 28.05.2022.
- 1.423.028 gültige Szenenmessungen. Pro Gebäude und Tag wird nach angewandtem Filter die Szene mit der höchsten gültigen Pixelzahl gewählt, dann nach gültigem Anteil und Szenen-ID. Dies ist eine erste reproduzierbare Auswahl, kein Mosaik und keine harmonisierte Zeitreihe.
- Alle acht spektralen Medianwerte bleiben als Produkt-Rohwerte erhalten. NDVI wurde im Extraktionsschritt pixelweise berechnet und anschließend als Median zusammengefasst.
- Zusatzfilter: mindestens fünf gültige Pixel und 80 % gültiger Anteil. Der Nenner umfasst nur Polygonpixel im jeweiligen Rasterausschnitt; vollständige Gebäudeabdeckung ist nicht garantiert.
- 3.060 UNOSAT-Punkte wurden eindeutig 2.968 Gebäudegrundrissen zugeordnet. 6.119 datierte Bewertungen bleiben einzeln erhalten. Mehrere Punkte/Bewertungen sind keine unabhängigen Quellenstimmen.
- 2.581 Gebäudepunkte ohne Polygonzuordnung und zwei mehrdeutige Zuordnungen bleiben ausgeschlossen; 17 Straßen-/Feldpunkte wurden ausgeschlossen. Eine Bewertung ohne Datum bleibt ausgeschlossen.
- Referenzquelle: `Unosat_Original.gpkg`, UNOSAT Livoberezhnyi, https://unosat.org/products/3300 . Alte und spätere Bewertung werden jeweils mit ihrem eigenen Datum angezeigt. Nicht pauschal den 12. Mai verwenden.
- OSM-Grundrisse: © OpenStreetMap-Mitwirkende, ODbL, https://www.openstreetmap.org/copyright . Herkunft und Erstellungsstand des konkreten Exports sind zusätzlich zu dokumentieren.
- PlanetScope: vom Nutzer bereitgestellte SR-8-Band-Daten und Qualitätsmasken. Keine Rohbilder in der Karte. Vor einer Weitergabe der abgeleiteten Daten gelten die Bedingungen des Planet-Zugangs.

## Interpretation und Grenzen
**Die optischen Messpunkte sind keine Schadensstufen.** Es wurde kein Schadenserkennungsmodell trainiert oder validiert. Wolkenmaskenfehler, Schatten, Vegetation, Mischpixel, Lageabweichungen und radiometrische Unterschiede können die Zeitreihe beeinflussen.

UNOSAT wird ausschließlich per eindeutiger Punkt-in-Polygon-Zuordnung verbunden. Keine automatische Nächster-Nachbar-Zuordnung. Nicht zugeordnete Punkte können außerhalb der Gebäudebasis liegen oder Lageabweichungen haben; sie sind nicht automatisch fehlerhaft. Originalklassen und Widersprüche bleiben sichtbar. „No Visible Damage“ bedeutet kein sichtbarer Schaden bei dieser Beobachtung, nicht nachgewiesene Unversehrtheit. Das Datum bezeichnet die Aufnahme/Bewertung, nicht den exakten Schadenseintritt. Alte Negativbewertungen im schadensselektierten Datensatz sind keine repräsentative Stichprobe unbeschädigter Gebäude.

Azovstal mit numerischen Codes, Mariupol War und HRW sind noch nicht integriert: Codes, Datumsbedeutung bzw. Zeitbezug sind vor einer gemeinsamen Referenzbewertung zu prüfen. Sentinel-1 und Fusion folgen nach Datenaufbereitung und unabhängiger Modellprüfung. Der Zeitraum 21.02.–13.03.2022 ist ohne Zwischenaufnahmen; Schadenszeitpunkte können nur eingegrenzt werden.

## Aus Quelldaten reproduzieren
Zum Erstellen: `python -m pip install shapely==2.2.0 pyproj==3.8.0`

```sh
python build_map.py --buildings "PFAD/Gebaeudebasis.gpkg" --observations "PFAD/Auswertung_gesamt.zip" --unosat "PFAD/Unosat_Original.gpkg" --assume-buildings-crs EPSG:4326
python test_map.py
python server.py
```

Die CRS-Annahme gilt nur für die hier geprüfte Gebäudebasis mit undefiniertem CRS. Bei anderen Daten zuerst prüfen. Vorhandene Ausgabedatenbanken werden nicht überschrieben; für Neuberechnung `--out` mit einem neuen Dateinamen verwenden und `server.py --db` darauf richten.

`build_map.py` liest GeoPackage-Geometrien, transformiert Koordinaten, importiert die vollständigen Szenen-CSV-Dateien und ordnet Referenzpunkte räumlich zu. `server.py` liest die SQLite-Datenbank, wählt Tagesmessungen und liefert Daten lokal an `app.js`. `app.js` zeichnet Grundrisse, Diagramme und Referenztabellen.

Die Datenbank wird nicht mit Git versioniert. Für unabhängige Reproduktion müssen Quelldaten oder das separat bereitgestellte Kartenpaket verfügbar sein. Backend/API, Datenauswahl und Datenbankintegrität sind automatisiert geprüft; visuelle Browserprüfung war in der Erstellungsumgebung nicht möglich.


## Update: datierte Referenzkarte
Oben die Kartenfarbe **UNOSAT-Schadensklassen bis Datum** wählen. Datum direkt eingeben, Zeitschieber bewegen oder **Abspielen** drücken. Die Farben zeigen die letzte dokumentierte Bewertung jedes Referenzpunktes bis zum gewählten Datum; das ist keine Bestätigung des Gebäudezustands an diesem Datum. Im Detail stehen die tatsächlichen Beobachtungsdaten. Vor der ersten Bewertung bleibt ein Gebäude grau. Es wird weder interpoliert noch ein Schaden rückwirkend eingetragen.

Grün = kein sichtbarer Schaden; Gelb = möglicher Schaden; Orange = mäßiger Schaden; Rot = schwerer Schaden; Dunkelrot = zerstört; Violett = abweichende Bewertungen; Grau = unbekannt. Nicht zugeordnete Originalklassen bleiben gesondert gekennzeichnet. Mehrere Referenzpunkte werden nicht per Mehrheit zusammengefasst. Unterschiedliche Klassen können unterschiedliche Gebäudeteile oder Beobachtungsdaten betreffen; deshalb heißt Violett „abweichende Bewertungen“, nicht nachgewiesener Quellenfehler.

Die Zeitleiste im Referenz-Reiter zeigt auch spätere Beobachtungen ausgegraut; sie beeinflussen die Kartenfarbe bis dahin nicht. In der Originaltabelle sind sämtliche Bewertungen weiterhin sichtbar. Die anderen Kartenfarben (optische Beobachtungstage und Referenzzuordnung verfügbar) beziehen sich weiterhin auf den gesamten Zeitraum. Radar und Fusion bleiben unberechnet.

**Vorhandene Datenbank weiterverwenden:** `map.sqlite` bleibt unverändert. Server schließen, die aktualisierten Dateien des Ordners `karte` an dieselbe Stelle kopieren (Datenbank behalten), `START_KARTE.bat` starten und im Browser Strg+F5 drücken. Keine erneute Satellitendatenverarbeitung nötig.

Tests: `python test_reference_states.py` prüft zukünftige Labels, gleiche Tage mit abweichenden Klassen, Duplikate und unbekannte Klassen. `python test_map.py` prüft zusätzlich historische Referenzstände gegen die tatsächliche Datenbank.


## Referenzupdate 10.12.2026

Installation, Klassen und Grenzen: [REFERENZEN_UPDATE.md](REFERENZEN_UPDATE.md). Diese Beschreibung ersetzt frühere Aussagen, wonach nur UNOSAT angezeigt wird.
