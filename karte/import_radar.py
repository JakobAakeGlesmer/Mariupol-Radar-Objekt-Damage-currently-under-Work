"""Validate complete Earth Engine batch ZIP and add radar to a NEW map database."""
import argparse, csv, io, json, math, sqlite3, zipfile, hashlib
from pathlib import Path
from collections import Counter
from radar_data import timestamp


def number(s,integer=False):
    if s=='':return None
    x=float(s)
    if not math.isfinite(x):raise ValueError('Nonfinite number')
    if integer and (x<0 or x!=int(x)):raise ValueError('Invalid count')
    return int(x) if integer else x


def update(base, archive, out):
    if out.exists():raise ValueError('Output exists; choose a NEW filename')
    src=sqlite3.connect(f'file:{base.resolve()}?mode=ro',uri=True)
    db=sqlite3.connect(out);src.backup(db);src.close()
    try:
        ids={bid:(i,str(osm)) for i,bid,osm in db.execute('select i,bid,osm from buildings')}
        db.execute('DROP TABLE IF EXISTS radar')
        db.execute('''CREATE TABLE radar(i INTEGER,day TEXT,acquired TEXT,scene TEXT,vv_db REAL,vh_db REAL,vv_count INTEGER,vh_count INTEGER,angle_deg REAL,full_scene_footprint INTEGER, PRIMARY KEY(i,scene))''')
        counts=Counter(); dates=Counter(); scenes={}; buildings=Counter(); batches=[]; per_building={}
        with zipfile.ZipFile(archive) as z:
            names=sorted(n for n in z.namelist() if n.lower().endswith('.csv'))
            if len(names)!=8:raise ValueError('Expected exactly eight batch CSV files; exclude pilot')
            for name in names:
                batch=[];batchids=set()
                with io.TextIOWrapper(z.open(name),encoding='utf-8-sig',newline='') as f:
                    for r in csv.DictReader(f):
                        bid=r['building_id']
                        if bid not in ids:raise ValueError('Unknown building ID')
                        i,osm=ids[bid]
                        if str(r['osm_id'])!=osm:raise ValueError('OSM ID mismatch')
                        expected={'orbit':'94','pass':'DESCENDING','platform':'A','buffer_m':'10','grid_m':'10','grid_crs':'EPSG:32637'}
                        if any(r[k]!=v for k,v in expected.items()):raise ValueError('Unexpected processing metadata')
                        t=timestamp(r['acquired']);day=t.date().isoformat()
                        if day!=r['day'] or not '2022-01-01'<=day<'2022-06-01':raise ValueError('Date mismatch or out of range')
                        if r['full_scene_footprint'] not in ['true','false']:raise ValueError('Invalid footprint flag')
                        vv=number(r['vv_db']);vh=number(r['vh_db']);nv=number(r['vv_count'],True);nh=number(r['vh_count'],True);angle=number(r['angle_deg'])
                        nv=nv or 0;nh=nh or 0
                        if (vv is not None and nv==0) or (vh is not None and nh==0):raise ValueError('Value without pixels')
                        full=int(r['full_scene_footprint']=='true')
                        batch.append((i,day,r['acquired'],r['scene'],vv,vh,nv,nh,angle,full))
                        if r['scene'] in scenes and scenes[r['scene']]!=r['acquired']:raise ValueError('Inconsistent scene timestamp')
                        scenes[r['scene']]=r['acquired'];dates[day]+=1;buildings[bid]+=1;batchids.add(bid)
                        per_building.setdefault(bid,set()).add(r['scene'])
                        counts['rows']+=1;counts['missing_vv_vh']+=int(vv is None or vh is None);counts['incomplete_footprint']+=1-full
                        counts['quality_usable']+=int(vv is not None and vh is not None and nv>=5 and nh>=5 and full)
                db.executemany('INSERT INTO radar VALUES(?,?,?,?,?,?,?,?,?,?)',batch)
                batches.append({'file':name,'rows':len(batch),'buildings':len(batchids)})
                print(name,len(batch),flush=True)
        if set(buildings)!=set(ids):raise ValueError('Incomplete building set')
        if len(scenes)!=13 or len(dates)!=13:raise ValueError('Expected 13 scenes on 13 dates')
        if any(s!=set(scenes) for s in per_building.values()):raise ValueError('Building missing a scene')
        report={'counts':dict(counts),'buildings':len(buildings),'dates':dict(sorted(dates.items())),'scenes':scenes,'batches':batches,
                'archive_sha256':hashlib.sha256(archive.read_bytes()).hexdigest(),'processing':expected,
                'limitations':'Building plus 10 m context; 10 m grid is not effective spatial resolution. No damage classification.'}
        meta=json.loads(db.execute("select value from meta where key='summary'").fetchone()[0]);meta['radar']=report
        db.execute("update meta set value=? where key='summary'",(json.dumps(meta),));db.commit()
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    except Exception:
        db.close();out.unlink(missing_ok=True);raise
    db.close();return report

if __name__=='__main__':
    p=argparse.ArgumentParser()
    for name in ['base','archive','out']:p.add_argument('--'+name,type=Path,required=True)
    p.add_argument('--report',type=Path)
    a=p.parse_args();report=update(a.base,a.archive,a.out)
    if a.report:a.report.write_text(json.dumps(report,indent=2),encoding='utf-8')
    print(json.dumps(report['counts']))
