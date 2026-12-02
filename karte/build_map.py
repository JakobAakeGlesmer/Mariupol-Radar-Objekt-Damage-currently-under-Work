"""Build a local map database. Source observations remain separate from predictions."""
import argparse, csv, io, json, sqlite3, zipfile
from pathlib import Path
from collections import Counter
from shapely import wkb, transform, STRtree
from shapely.geometry import mapping
from pyproj import Transformer

def read_gpkg(path, assumed_crs=None):
    c=sqlite3.connect(f'file:{Path(path).resolve().as_posix()}?mode=ro',uri=True)
    c.row_factory=sqlite3.Row
    layers=c.execute('SELECT table_name,column_name,srs_id FROM gpkg_geometry_columns').fetchall()
    if len(layers)!=1: raise ValueError('Exactly one layer required')
    table,col,srs=layers[0]
    if srs==0 and assumed_crs is None: raise ValueError('Undefined CRS: specify --assume-buildings-crs after checking coordinates')
    src=assumed_crs if srs==0 else 'EPSG:'+str(srs)
    tr=Transformer.from_crs(src,4326,always_xy=True)
    q=lambda s:'"'+s.replace('"','""')+'"'
    rows=[]
    for row in c.execute('SELECT * FROM '+q(table)):
        d=dict(row); b=d.pop(col)
        off=8+{0:0,1:32,2:48,3:48,4:64}[(b[3]>>1)&7]
        g=transform(wkb.loads(b[off:]),tr.transform,interleaved=False)
        if g.is_empty or not g.is_valid: raise ValueError('Invalid geometry')
        rows.append((d,g))
    c.close(); return rows

def main():
    p=argparse.ArgumentParser();p.add_argument('--buildings',required=True);p.add_argument('--observations',required=True)
    p.add_argument('--unosat');p.add_argument('--assume-buildings-crs');p.add_argument('--out',default=str(Path(__file__).with_name('map.sqlite')))
    a=p.parse_args();out=Path(a.out)
    if out.exists(): raise ValueError('Output already exists; choose a new path')
    rows=read_gpkg(a.buildings,a.assume_buildings_crs);ids={str(d['building_id']):i for i,(d,g) in enumerate(rows)}
    if len(ids)!=len(rows): raise ValueError('building_id must be unique')
    db=sqlite3.connect(out)
    db.executescript('''CREATE TABLE buildings(i INTEGER PRIMARY KEY,bid TEXT,osm TEXT,name TEXT,geom TEXT,days INTEGER DEFAULT 0,refs INTEGER DEFAULT 0);
    CREATE TABLE obs(i INTEGER,day TEXT,scene TEXT,acquired TEXT,n INTEGER,f REAL,ndvi REAL,blue REAL,green REAL,red REAL,nir REAL,coastal REAL,green_i REAL,yellow REAL,rededge REAL);
    CREATE TABLE refs(i INTEGER,source TEXT,source_id TEXT,day TEXT,label TEXT,confidence TEXT,epoch TEXT);
    CREATE TABLE meta(key TEXT PRIMARY KEY,value TEXT);''')
    db.executemany('INSERT INTO buildings(i,bid,osm,name,geom) VALUES(?,?,?,?,?)',[(i,str(d['building_id']),str(d.get('osm_id','')),d.get('name') or '',json.dumps(mapping(g),separators=(',',':'))) for i,(d,g) in enumerate(rows)])
    dates=set();scenes=0;statuses=Counter()
    with zipfile.ZipFile(a.observations) as z:
        for name in sorted(z.namelist()):
            if not name.lower().endswith('.csv'):continue
            batch=[];seen=set();scenes+=1
            with io.TextIOWrapper(z.open(name),encoding='utf-8-sig',newline='') as f:
                for r in csv.DictReader(f,delimiter=';'):
                    bid=r['building_id']
                    if bid not in ids or bid in seen: raise ValueError('Unknown or repeated building ID')
                    seen.add(bid);date=r['acquired'][:10];dates.add(date);statuses[r['status']]+=1
                    if r['status']!='messwerte':continue
                    vals=[float(r[k]) for k in ['gueltiger_anteil_im_raster','ndvi_median','blue_median_raw','green_median_raw','red_median_raw','nir_median_raw','coastal_blue_median_raw','green_i_median_raw','yellow_median_raw','rededge_median_raw']]
                    batch.append((ids[bid],date,r['scene_id'],r['acquired'],int(r['gueltige_pixel']),*vals))
            if len(seen)!=len(ids):raise ValueError('Incomplete scene')
            db.executemany('INSERT INTO obs VALUES('+','.join(['?']*15)+')',batch);db.commit()
            if scenes%10==0:print(f'{scenes} scenes imported',flush=True)
    db.execute('CREATE INDEX obs_i_day ON obs(i,day)')
    db.execute('UPDATE buildings SET days=(SELECT count(DISTINCT day) FROM obs WHERE obs.i=buildings.i)')
    audit=Counter()
    if a.unosat:
        geoms=[g for d,g in rows];tree=STRtree(geoms)
        for d,point in read_gpkg(a.unosat):
            if d.get('d_SiteID') in ('Road','Field'):audit['non_building_excluded']+=1;continue
            hits=tree.query(point,predicate='intersects')
            if len(hits)!=1:audit['no_polygon_match' if len(hits)==0 else 'ambiguous_polygon_match']+=1;continue
            audit['matched_points']+=1;i=int(hits[0])
            for epoch,date,label,conf in [('initial',d['SensorDate'],d['d_Main_Dam'],d['d_Confiden']),('later',d['SensorDa_1'],d['d_Main_D_1'],d['d_Confid_1'])]:
                if date and label:
                    db.execute('INSERT INTO refs VALUES(?,?,?,?,?,?,?)',(i,'UNOSAT Livoberezhnyi',str(d['fid']),date,label,conf,epoch));audit['dated_observations']+=1
                elif label:audit['undated_observations_excluded']+=1
    db.execute('CREATE INDEX refs_i ON refs(i)')
    db.execute('UPDATE buildings SET refs=(SELECT count(*) FROM refs WHERE refs.i=buildings.i)')
    meta={'buildings':len(rows),'scenes':scenes,'dates':sorted(dates),'statuses':dict(statuses),'reference_audit':dict(audit),'assumed_buildings_crs':a.assume_buildings_crs,'reference_policy':'Unique point-in-polygon only; no nearest-building assignment. Observation dates, not event dates. Original labels retained; no majority vote. Azovstal numeric codes and Mariupol War dates not yet validated.'}
    db.execute('INSERT INTO meta VALUES(?,?)',('summary',json.dumps(meta)));db.commit();db.close()
    print(json.dumps(meta,indent=2));print(out)

if __name__=='__main__':main()

