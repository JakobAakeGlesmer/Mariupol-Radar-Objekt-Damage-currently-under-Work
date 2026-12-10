# Sentinel-1 pilot – 10 December 2026

## Run

1. Select the registered noncommercial project `geo402-mariupol` in the Earth Engine Code Editor.
2. Open `01_sentinel1_pilot.js` here, click Raw, copy the complete script into a new Code Editor script and click Run.
3. Check console counts: 37,089 input buildings, 200 pilot buildings and a nonzero scene count (inventory over the Mariupol search rectangle found 13 scenes on descending relative orbit 94). Scene counts can differ with the exact selected footprint.
4. Open Tasks and RUN `Mariupol_S1_Pilot_200_2022`. Export is CSV to Google Drive, folder `GEO402_Mariupol`.
5. Wait for task completion, download the CSV, and inspect measurements and building IDs before processing all buildings. Empty medians mean missing observations, not intact buildings or zero backscatter.

## Method and limitations

Sentinel-1A IW GRD VV+VH, relative orbit 94 descending, 2022-01-01 through 2022-05-31. Other orbits are deliberately excluded to avoid mixing viewing geometries. This is a technical pilot, not evidence that orbit 94 is optimal. Compare coverage and quality before the full run.

Per-scene median of sigma0 in dB and valid-cell count over the OSM polygon buffered by 10 m. Fixed 10 m sampling grid in EPSG:32637. This grid spacing is NOT the effective spatial resolution, and neighbouring buildings/ground contribute to the signal. The 10 m buffer is an exploratory parameter requiring sensitivity analysis. The angle band is approximate and coarser than the radar bands. Geometry coverage is only a scene-footprint flag, not a valid-pixel fraction. No fine registration, layover/shadow correction, radiometric terrain flattening, temporal speckle filtering or change detection is added here. Earth Engine's documented GRD preprocessing is used. Values are already dB and must not be logged again.

The 200 buildings are sorted by persistent ID for a reproducible technical test, not a representative sample or spatial validation split. Every record preserves scene ID, time, orbit, platform, grid and buffer for later quality checks. Multiple scenes on a date are not yet merged. No reference labels enter this extraction.

## Next stages

Validate output, run the full building set in manageable batches, import radar observations into the local map, compute pre-war baselines per consistent track, then construct time-aligned optical/radar features. A fused damage classifier requires independent spatial holdout evaluation. Neither a radar change nor a combined feature table is itself a destruction prediction.

## Official sources

- https://developers.google.com/earth-engine/datasets/catalog/COPERNICUS_S1_GRD
- https://developers.google.com/earth-engine/guides/sentinel1
- https://developers.google.com/earth-engine/guides/reducers_reduce_region

Validation so far: JavaScript syntax checked locally. Export has NOT yet been executed against the uploaded Earth Engine asset; remote evaluation and CSV checks remain required.


## Pilot result and full export (10 December 2026)

The returned pilot CSV was checked: 2,600 records, 200 known building IDs, 13 scenes/dates per building, no duplicate building-scene pairs, no missing or nonfinite VV/VH medians. All scene footprints cover the extraction geometries. Valid sampling-cell counts range from 9 to 108. Five dates precede 24 February and eight follow it. See `ergebnisse/radar_pilot_pruefung.json`. This verifies extraction, not damage-detection accuracy.

Use `02_sentinel1_alle_gebaeude.js` for the full export. It creates eight Drive CSV tasks of up to 5,000 buildings each. Start each once under Tasks. Do not mix in the earlier pilot CSV when importing these batches. For 37,089 buildings and 13 scenes, expect 482,157 rows in total, but preserve blank measurements where coverage or masks differ from the pilot. Check actual scene counts and coverage. Full batch execution is not yet verified. The script creates measurement exports only; no classifier or fusion prediction has been trained.


## Full import and map integration (10 December 2026)

All eight returned batches passed validation: 482,157 rows, 37,089 buildings, 13 dates. Radar series and prior-only optical/radar feature pairing are now available in the map. This supersedes the pending-execution notes above. See `../karte/RADAR_UPDATE.md` for reproduction, quality rules and limitations, and `../ergebnisse/radar_gesamt_pruefung.json` for the report. Feature pairing is not a trained damage-fusion model.
