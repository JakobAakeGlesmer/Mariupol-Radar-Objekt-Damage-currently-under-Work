"""Build paired, north-up 160 m chips. Run from repo root with raw/ populated."""
from contextlib import ExitStack
from pathlib import Path
import json
import numpy as np
from PIL import Image,ImageDraw
import rasterio as rio
from rasterio.warp import transform,transform_geom
from rasterio.vrt import WarpedVRT
from rasterio.windows import from_bounds
from cohort import cohort

def main():
    raw=Path('raw')
    out=Path('chips');out.mkdir(exist_ok=True)
    crs='EPSG:32637'
    rows=[]
    with ExitStack() as stack:
        def load(name):
            matches=list(raw.rglob(name))
            if len(matches)!=1:raise ValueError((name,len(matches)))
            ds=stack.enter_context(rio.open(matches[0]))
            return stack.enter_context(WarpedVRT(ds,crs=crs,add_alpha=True))
        optical=[(load(s+'_3B_AnalyticMS_SR_8b_clip.tif'),load(s+'_3B_udm2_clip.tif'))
                 for s in ['20220214_081950_57_227b','20220313_081518_44_227b']]
        radars=[load('S1_'+d+'.tif') for d in ['20220220','20220304']]
        for r in cohort('karte'):
            xs,ys=transform('EPSG:4326',crs,[r['x']],[r['y']])
            x,y=xs[0],ys[0]
            bounds=(x-80,y-80,x+80,y+80)
            geom=transform_geom('EPSG:4326',crs,r['geom'])
            polygons=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
            outlines=[[(round((a-x+80)*1.4),round((y+80-b)*1.4)) for a,b in poly[0]] for poly in polygons]
            if any(not(0<=a<224 and 0<=b<224) for ring in outlines for a,b in ring):continue
            def read(ds,bands):
                w=from_bounds(*bounds,transform=ds.transform)
                if min(w.col_off,w.row_off)<0 or w.col_off+w.width>ds.width or w.row_off+w.height>ds.height:raise IndexError
                return ds.read(bands,window=w,out_shape=(len(bands),224,224)).astype('float32')
            def panel(c):
                img=Image.fromarray((np.clip(c,0,1)*255).astype('uint8').transpose(1,2,0))
                for ring in outlines:ImageDraw.Draw(img).line(ring,fill='cyan',width=1)
                return img
            try:
                imgs=[]
                for ds,mask in optical:
                    rgb=read(ds,[6,4,2])
                    valid=(read(mask,[1])[0]==1)&(read(mask,[8])[0]==0)&(rgb>0).all(0)
                    if valid.mean()<.9 or valid[96:128,96:128].mean()<.95:raise IndexError
                    rgb[:,~valid]=0
                    imgs.append(panel(rgb/4000))
                for ds in radars:
                    vv,vh=read(ds,[1,2])
                    if not np.isfinite([vv,vh]).all() or min(vv.min(),vh.min())<=-9999:raise IndexError
                    imgs.append(panel(np.stack([(vv+25)/35,(vh+35)/40,(vv-vh+5)/25])))
            except IndexError:continue
            for k,typ in enumerate(['optical','radar']):
                img=Image.new('RGB',(448,224))
                for j in range(2):img.paste(imgs[2*k+j],(224*j,0))
                img.save(out/(r['id']+'_'+typ+'.png'))
            rows.append({k:r[k] for k in ('id','x','fold','label')})
    if not rows:raise ValueError('No usable chips')
    (out/'manifest.json').write_text(json.dumps(rows))
    print(len(rows))
if __name__=='__main__':main()
