"""Append PlanetScope pairs from a full February scene and a March crop to a new chip set."""
import argparse,json,shutil
from pathlib import Path
import numpy as np
from osgeo import gdal,osr
from PIL import Image,ImageDraw
from cohort import cohort,split

def window(path,bands):
    ds=gdal.Open(str(path))
    assert ds.GetSpatialRef().GetAuthorityCode(None)=='32637'
    gt=ds.GetGeoTransform()
    assert gt[1:3]==(3,0) and gt[4:]==(0,-3)
    col,row=(385500-gt[0])/3,(gt[3]-5222100)/3
    assert col==int(col) and row==int(row) and min(col,row)>=0
    assert int(col)+5300<=ds.RasterXSize and int(row)+2500<=ds.RasterYSize
    assert ds.RasterCount==8
    return ds.ReadAsArray(int(col),int(row),5300,2500,band_list=bands)

def build(feb,march,radar,out):
    gdal.UseExceptions()
    src=osr.SpatialReference()
    src.ImportFromEPSG(4326)
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst=osr.SpatialReference()
    dst.ImportFromEPSG(32637)
    project=osr.CoordinateTransformation(src,dst)
    layers=[]
    for image,mask in [(feb/'20220214_081950_57_227b_3B_AnalyticMS_SR_8b_clip.tif',feb/'20220214_081950_57_227b_3B_udm2_clip.tif'),
                       (march/'Planet_Maerz_klein.tif',march/'20220313_081518_44_227b_3B_udm2_clip.tif')]:
        rgb=window(image,[6,4,2])
        clear,flags=window(mask,[1,8])
        usable=(clear==1)&(flags==0)&(rgb>0).all(0)
        layers.append((rgb,usable))
    radar_rows={r['id']:r for r in json.loads((radar/'manifest.json').read_text())}
    out.mkdir(parents=True,exist_ok=False)
    rows=[]
    rejected=[0,0]
    offsets=(np.arange(224)+.5)/1.4-80
    for r in cohort('karte'):
        if r['id'] not in radar_rows:continue
        assert radar_rows[r['id']]=={k:r[k] for k in ('id','x','fold','label')}
        x,y,_=project.TransformPoint(r['x'],r['y'])
        ix=np.floor((x-385500+offsets)/3).astype(int)
        iy=np.floor((5222100-y+offsets)/3).astype(int)
        assert ix.min()>=0 and iy.min()>=0 and ix.max()<5300 and iy.max()<2500
        masks=[v[iy[:,None],ix] for _,v in layers]
        failures=[m.mean()<.90 or m[96:128,96:128].mean()<.95 for m in masks]
        if any(failures):
            for j,f in enumerate(failures):rejected[j]+=int(f)
            continue
        geom=r['geom']
        polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
        img=Image.new('RGB',(448,224))
        for j,(arr,_) in enumerate(layers):
            rgb=arr[:,iy[:,None],ix]
            rgb[:,~masks[j]]=0
            panel=Image.fromarray((np.clip((rgb.astype('float32')-150)/1950,0,1)**0.8*255).astype('uint8').transpose(1,2,0))
            for poly in polys:
                pts=project.TransformPoints(poly[0])
                ring=[(round((a-x+80)*1.4),round((y+80-b)*1.4)) for a,b,_ in pts]
                ImageDraw.Draw(panel).line(ring,fill='cyan',width=1)
            img.paste(panel,(224*j,0))
        img.save(out/(r['id']+'_optical.png'),compress_level=2)
        shutil.copyfile(radar/(r['id']+'_radar.png'),out/(r['id']+'_radar.png'))
        rows.append(radar_rows[r['id']])
    for fold in range(1,6):
        train,test=split(rows,fold)
        print(fold,len(train),len(test),sum(r['label'] for r in test))
    (out/'manifest.json').write_text(json.dumps(rows))
    print(len(rows),sum(r['label'] for r in rows),'rejected by date',rejected)
if __name__=='__main__':
    p=argparse.ArgumentParser()
    for key in ['feb','march','radar','out']:p.add_argument(key,type=Path)
    build(**vars(p.parse_args()))
