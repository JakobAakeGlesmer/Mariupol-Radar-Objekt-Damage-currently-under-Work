"""Gebaeudeweise Planet-SR-Messwerte, keine Schadensklassifikation."""
import argparse,csv,json,sqlite3,sys
from pathlib import Path
import numpy as np
import rasterio
from rasterio.features import geometry_window,geometry_mask
from rasterio.errors import WindowError
from shapely import wkb
from shapely.geometry import mapping
from shapely import transform
from pyproj import Transformer

BANDS=['coastal_blue','blue','green_i','green','yellow','red','rededge','nir']
def buildings(path):
    c=sqlite3.connect(f'file:{Path(path).as_posix()}?mode=ro',uri=True)
    layers=c.execute('select table_name,column_name,srs_id from gpkg_geometry_columns').fetchall()
    if len(layers)!=1: raise ValueError('Bitte GeoPackage mit genau einem Gebaeudelayer waehlen.')
    table,col,srs=layers[0]
    q=lambda x:'"'+x.replace('"','""')+'"'
    fields=[r[1] for r in c.execute('pragma table_info('+q(table)+')')]
    if 'building_id' not in fields: raise ValueError('building_id fehlt. Bitte Gebaeudebasis.gpkg mit den eindeutigen IDs verwenden.')
    if srs==0:
        print('ACHTUNG: CRS fehlt. Fuer die zuvor gepruefte Gebaeudebasis wird EPSG:4326 angenommen; Original bleibt unveraendert.')
        crs='EPSG:4326'
    else:
        row=c.execute('select organization,organization_coordsys_id,definition from gpkg_spatial_ref_sys where srs_id=?',(srs,)).fetchone()
        crs=f'EPSG:{row[1]}' if row[0].upper()=='EPSG' else row[2]
    result=[]
    for bid,b in c.execute('select building_id,'+q(col)+' from '+q(table)):
        off=8+{0:0,1:32,2:48,3:48,4:64}[(b[3]>>1)&7]
        g=wkb.loads(b[off:])
        if g.is_empty or not g.is_valid: raise ValueError(f'Ungueltige Geometrie: {bid}. Zuerst pruefen/reparieren.')
        result.append((str(bid),g))
    c.close()
    if len({b for b,g in result})!=len(result):raise ValueError('building_id ist nicht eindeutig.')
    return result,crs

def main():
    a=argparse.ArgumentParser();a.add_argument('--root',default=r'D:\jakob\Downloads\Mariupol_Data_psscene_analytic_8b_sr_udm2');a.add_argument('--buildings');a.add_argument('--all',action='store_true');a.add_argument('--out');args=a.parse_args()
    if not args.buildings:
        from tkinter import Tk,filedialog
        app=Tk();app.withdraw();args.buildings=filedialog.askopenfilename(title='Gebaeudebasis.gpkg mit building_id auswaehlen',filetypes=[('GeoPackage','*.gpkg')]);app.destroy()
        if not args.buildings:return
    root=Path(args.root);images=sorted(root.rglob('*_3B_AnalyticMS_SR_8b_clip.tif'))
    if not images:raise ValueError('Keine 8-Band-SR-TIFFs im angegebenen Ordner gefunden.')
    if not args.all:
        images=[p for p in images if p.name.startswith('20220214_081950_57_227b_')]
        if not images:raise ValueError('Die fuer den Test vorgesehene Szene fehlt.')
    rows,crs=buildings(args.buildings)
    if not args.all:rows=rows[:200]
    out=Path(args.out) if args.out else root/('Auswertung_gesamt' if args.all else 'Auswertung_test')
    out.mkdir(parents=True,exist_ok=True)
    (out/'lauf_info.json').write_text(json.dumps({'buildings':str(Path(args.buildings).resolve()),'crs_interpretiert':str(crs),'test':not args.all,'n_buildings':len(rows),'n_scenes':len(images),'method':'Pixelzentren innerhalb Polygon; alle 8 SR-Baender > 0; UDM2 clear=1 und UDM1=0; keine Wolkenpufferung, Registrierung oder sensoruebergreifende Harmonisierung; SR-Rohwerte, NDVI pixelweise; keine Schadenslabels'},indent=2),encoding='utf-8')
    for n,p in enumerate(images,1):
        scene=p.name.split('_3B_')[0];mask=p.with_name(scene+'_3B_udm2_clip.tif');meta=p.with_name(scene+'_metadata.json')
        if not mask.exists() or not meta.exists():raise ValueError(f'Maske oder Metadaten fehlen fuer {scene}')
        date=json.loads(meta.read_text())['properties']['acquired']
        target=out/(scene+'.csv');temp=target.with_suffix('.tmp')
        if target.exists():raise ValueError(f'{target} existiert bereits. Neuen Ausgabeordner waehlen oder alte Ergebnisse verschieben.')
        with rasterio.open(p) as src,rasterio.open(mask) as udm,temp.open('w',newline='',encoding='utf-8-sig') as f:
            if src.count!=8 or udm.count!=8 or src.crs!=udm.crs or src.transform!=udm.transform or src.shape!=udm.shape:raise ValueError('Bild/Maske oder Baender passen nicht.')
            if list(src.descriptions)!=BANDS:raise ValueError('Unerwartete Bandreihenfolge; manuell pruefen.')
            transformer=Transformer.from_crs(crs,src.crs,always_xy=True)
            w=csv.writer(f,delimiter=';');w.writerow(['building_id','scene_id','acquired','status','pixelzentren_im_polygon_im_raster','gueltige_pixel','gueltiger_anteil_im_raster']+[b+'_median_raw' for b in BANDS]+['ndvi_median'])
            for bid,g in rows:
                g=transform(g,transformer.transform,interleaved=False)
                try:win=geometry_window(src,[mapping(g)])
                except WindowError:
                    w.writerow([bid,scene,date,'ausserhalb',0,0,'']+['']*9);continue
                inside=geometry_mask([mapping(g)],out_shape=(int(win.height),int(win.width)),transform=src.window_transform(win),invert=True)
                total=int(inside.sum())
                if not total:
                    w.writerow([bid,scene,date,'kein_pixelzentrum',0,0,'']+['']*9);continue
                data=src.read(window=win);quality=udm.read([1,8],window=win)
                valid=inside & np.all(data>0,axis=0) & (quality[0]==1) & (quality[1]==0)
                count=int(valid.sum());stats=['']*9
                if count:
                    values=data[:,valid].astype('float64');stats=list(np.median(values,axis=1));stats.append(float(np.median((values[7]-values[5])/(values[7]+values[5]))))
                w.writerow([bid,scene,date,'messwerte' if count else 'keine_gueltigen_pixel',total,count,count/total]+stats)
        temp.replace(target);print(f'{n}/{len(images)} fertig: {target.name}',flush=True)
    print('Fertig. Ergebnisse:',out)
if __name__=='__main__':
    try:main()
    except Exception as e:print('FEHLER:',e,file=sys.stderr);sys.exit(1)
