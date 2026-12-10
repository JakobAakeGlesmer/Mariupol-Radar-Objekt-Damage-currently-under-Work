// GEO402 Mariupol | Pilot: 200 buildings, January-May 2022.
// Paste the whole script into the Google Earth Engine Code Editor.
// Creates one export task; start it manually under Tasks.
// Measurements describe a building AND its 10 m surroundings, not a damage class.
var ASSET = 'projects/geo402-mariupol/assets/mariupol_buildings';
var START = '2022-01-01';
var END_EXCLUSIVE = '2022-06-01';
var ORBIT = 94;
var PASS = 'DESCENDING';
var BUFFER_M = 10;
var LIMIT = 200;
var GRID_CRS = 'EPSG:32637';
var GRID_TRANSFORM = [10, 0, 0, 0, -10, 0];

var allBuildings = ee.FeatureCollection(ASSET);
// bid is the original building_id exported from the map database.
// Sorting only makes this technical pilot reproducible; it is NOT a training/test split.
var buildings = allBuildings.filter(ee.Filter.notNull(['bid']))
  .sort('bid').limit(LIMIT).map(function(f) {
    return ee.Feature(f.geometry().buffer(BUFFER_M, 1), {
      building_id: f.get('bid'), osm_id: f.get('osm_id'), buffer_m: BUFFER_M
    });
  });
var aoi = buildings.geometry().bounds(1);
var scenes = ee.ImageCollection('COPERNICUS/S1_GRD')
  .filterBounds(aoi).filterDate(START, END_EXCLUSIVE)
  .filter(ee.Filter.eq('instrumentMode', 'IW'))
  .filter(ee.Filter.eq('resolution_meters', 10))
  .filter(ee.Filter.eq('platform_number', 'A'))
  .filter(ee.Filter.eq('orbitProperties_pass', PASS))
  .filter(ee.Filter.eq('relativeOrbitNumber_start', ORBIT))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VV'))
  .filter(ee.Filter.listContains('transmitterReceiverPolarisation', 'VH'))
  .sort('system:time_start');

print('BUILDINGS_ALL (expected 37089)', allBuildings.size());
print('BUILDINGS_PILOT (expected 200)', buildings.size());
print('FIRST_INPUT: check bid and osm_id', allBuildings.first());
print('SCENES: expected approximately 13; verify actual count', scenes.size());
print('SCENE_IDS', scenes.aggregate_array('system:index'));
Map.centerObject(aoi, 11);
Map.addLayer(buildings, {color: 'yellow'}, 'Pilot buildings + 10 m');

// COPERNICUS/S1_GRD already contains calibrated, terrain-corrected sigma0 in dB.
// Do NOT apply a second logarithm. No temporal speckle filtering in this pilot.
var reducer = ee.Reducer.median().combine({
  reducer2: ee.Reducer.count(), sharedInputs: true
});
function extract(image) {
  image = ee.Image(image);
  var valid = image.select(['VV', 'VH']).mask().reduce(ee.Reducer.min());
  var data = image.select(['VV', 'VH', 'angle']).updateMask(valid);
  return data.reduceRegions({collection: buildings, reducer: reducer,
    crs: GRID_CRS, crsTransform: GRID_TRANSFORM, tileScale: 4
  }).map(function(f) {
    return ee.Feature(null, {
      building_id: f.get('building_id'), osm_id: f.get('osm_id'),
      day: image.date().format('YYYY-MM-dd'),
      acquired: image.date().format("YYYY-MM-dd'T'HH:mm:ss'Z'"),
      scene: image.get('system:index'), orbit: ORBIT, pass: PASS, platform: 'A',
      vv_db: f.get('VV_median'), vh_db: f.get('VH_median'),
      vv_count: f.get('VV_count'), vh_count: f.get('VH_count'),
      angle_deg: f.get('angle_median'), buffer_m: BUFFER_M,
      grid_m: 10, grid_crs: GRID_CRS,
      full_scene_footprint: image.geometry().contains(f.geometry(), 10)
    });
  });
}
// Check inputs before creating a task. Lists allow collections as mapped results.
ee.Dictionary({buildings: buildings.size(), scenes: scenes.size()}).evaluate(function(info, error) {
  if (error) { print('STOP: input check failed', error); return; }
  if (!info.buildings || !info.scenes) {
    print('STOP: no buildings or scenes. Send the console output for diagnosis.'); return;
  }
  var output = ee.FeatureCollection(scenes.toList(scenes.size()).map(extract)).flatten();
  Export.table.toDrive({collection: output,
    description: 'Mariupol_S1_Pilot_200_2022',
    folder: 'GEO402_Mariupol', fileNamePrefix: 'Mariupol_S1_Pilot_200_2022',
    fileFormat: 'CSV', selectors: ['building_id','osm_id','day','acquired','scene',
      'orbit','pass','platform','vv_db','vh_db','vv_count','vh_count','angle_deg',
      'buffer_m','grid_m','grid_crs','full_scene_footprint']
  });
  print('READY: Tasks > Mariupol_S1_Pilot_200_2022 > RUN. Download CSV from Drive afterwards.');
});
