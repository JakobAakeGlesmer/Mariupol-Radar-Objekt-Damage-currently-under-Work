"""Standalone radar subset for the March pilot. Requires GDAL, NumPy and Pillow."""
import argparse
import json
from pathlib import Path
import numpy as np
from osgeo import gdal,osr
from PIL import Image, ImageDraw
from cohort import cohort

def build(raw, out):
    gdal.UseExceptions()
    out.mkdir(parents=True,exist_ok=True)
    src=osr.SpatialReference()
    src.ImportFromEPSG(4326)
    src.SetAxisMappingStrategy(osr.OAMS_TRADITIONAL_GIS_ORDER)
    dst=osr.SpatialReference()
    dst.ImportFromEPSG(32637)
    project=osr.CoordinateTransformation(src,dst)
    arrays=[]
    for d in ['20220220','20220304']:
        ds=gdal.Open(str(raw/('S1_'+d+'.tif')))
        assert ds.GetSpatialRef().IsSame(dst)
        assert [ds.GetRasterBand(i).GetDescription() for i in (1,2)]==['VV','VH']
        gt=ds.GetGeoTransform()
        assert gt[1:3]==(10,0) and gt[4:]==(0,-10)
        if arrays:assert gt==grid and arrays[0].shape==(2,ds.RasterYSize,ds.RasterXSize)
        grid=gt
        a=ds.ReadAsArray()
        print(d, 'invalid cells per band', ((~np.isfinite(a))|(a<=-9999)).sum(axis=(1,2)))
        arrays.append(a)
    rows=[]
    for r in cohort('karte'):
        x,y,_=project.TransformPoint(r['x'],r['y'])
        geom=r['geom']
        polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
        outlines=[]
        for poly in polys:
            pts=project.TransformPoints(poly[0])
            outlines.append([(round((a-x+80)*1.4),round((y+80-b)*1.4)) for a,b,_ in pts])
        if any(not(0<=a<224 and 0<=b<224) for ring in outlines for a,b in ring):continue
        offsets=(np.arange(224)+.5)/1.4-80
        ix=np.floor((x-grid[0]+offsets)/10).astype(int)
        iy=np.floor((grid[3]-y+offsets)/10).astype(int)
        if ix.min()<0 or iy.min()<0 or ix.max()>=arrays[0].shape[2] or iy.max()>=arrays[0].shape[1]:continue
        if any(not np.isfinite(block).all() or (block<=-9999).any() for block in (arr[:,iy.min():iy.max()+1,ix.min():ix.max()+1] for arr in arrays)):continue
        img=Image.new('RGB',(448,224))
        for j,arr in enumerate(arrays):
            vv,vh=arr[:,iy[:,None],ix]
            rgb=np.stack([(vv+25)/35,(vh+35)/40,(vv-vh+5)/25],axis=2)
            panel=Image.fromarray((np.clip(rgb,0,1)*255).astype('uint8'))
            for ring in outlines:ImageDraw.Draw(panel).line(ring,fill='cyan',width=1)
            img.paste(panel,(224*j,0))
        img.save(out/(r['id']+'_radar.png'),compress_level=2)
        rows.append({k:r[k] for k in ('id','x','fold','label')})
    (out/'manifest.json').write_text(json.dumps(rows))
    print(len(rows),sum(r['label'] for r in rows))
if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('raw',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    if args.out.exists():p.error('Choose a new output directory')
    build(args.raw,args.out)
