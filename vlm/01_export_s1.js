// Earth Engine Code Editor. Run, then Tasks > Run for both images.
var roi = ee.Geometry.Rectangle([37.495,47.081,37.696,47.140], null, false);
var scenes = {
  '20220220':'S1A_IW_GRDH_1SDV_20220220T033955_20220220T034020_041991_05004F_3BF7',
  '20220304':'S1A_IW_GRDH_1SDV_20220304T033954_20220304T034019_042166_050642_F9A9'
};
Map.centerObject(roi,11);
Object.keys(scenes).forEach(function(day){
  var img = ee.Image('COPERNICUS/S1_GRD/'+scenes[day]).select(['VV','VH']).toFloat();
  print(day,img);
  Map.addLayer(img.select('VV'),{min:-25,max:5},day);
  Export.image.toDrive({image:img.unmask(-9999),description:'S1_'+day,
    folder:'GEO402_Mariupol',region:roi,crs:'EPSG:32637',
    crsTransform:[10,0,0,0,-10,0],fileFormat:'GeoTIFF',
    formatOptions:{noData:-9999}});
});
