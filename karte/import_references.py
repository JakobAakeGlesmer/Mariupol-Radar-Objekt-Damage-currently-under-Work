"""Add reference evidence to a COPY of an existing map database.
Never treats missing evidence as intact; source polygons need one overlap and IoU >= .5.
"""
import argparse, collections, hashlib, json, sqlite3
from pathlib import Path
from datetime import date
from shapely import STRtree, transform
from shapely.geometry import shape
from pyproj import Transformer
from build_map import read_gpkg


def polygon_match(g, geoms, tree):
    if not g.is_valid or g.is_empty: return None, 'invalid_geometry'
    hits=[int(i) for i in tree.query(g,predicate='intersects') if g.intersection(geoms[i]).area>.01]
    if not hits:return None,'no_overlap'
    if len(hits)>1:return None,'multiple_overlap'
    i=hits[0]
    if g.intersection(geoms[i]).area/g.union(geoms[i]).area<.5:return None,'low_overlap'
    return i,'matched'


def valid_day(value):
    if not value or value=='2024-12-31':return None
    try:return date.fromisoformat(str(value)[:10]).isoformat()
    except ValueError:return None


def update(base, out, unosat2, hrw, war):
    if out.exists():raise ValueError('Output exists; choose a NEW filename.')
    src=sqlite3.connect(f'file:{base.resolve()}?mode=ro',uri=True)
    db=sqlite3.connect(out);src.backup(db);src.close()
    db.row_factory=sqlite3.Row
    try:
        fields={r[1] for r in db.execute('pragma table_info(refs)')}
        for field in ['note','raw_label']:
            if field not in fields:db.execute('ALTER TABLE refs ADD COLUMN '+field+' TEXT')
        rows=db.execute('SELECT i,bid,geom FROM buildings ORDER BY i').fetchall()
        tr=Transformer.from_crs(4326,32637,always_xy=True).transform
        project=lambda g:transform(g,tr,interleaved=False)
        geoms=[project(shape(json.loads(r['geom']))) for r in rows];tree=STRtree(geoms)
        report={'policy':'Unique point intersection; polygons: one positive-area overlap and IoU >=0.5. No nearest-neighbour or majority vote. Undated evidence excluded from time slider.','sources':{}}
        def add(i,source,sid,day,label,note,raw,epoch='assessment'):
            db.execute('INSERT INTO refs(i,source,source_id,day,label,confidence,epoch,note,raw_label) VALUES(?,?,?,?,?,?,?,?,?)',(rows[i]['i'],source,str(sid),day,label,None,epoch,note,str(raw)))
        for source,path in [('UNOSAT Azovstal (Codes ungeprüft)',unosat2),('HRW',hrw),('Mariupol War',war)]:
            db.execute('DELETE FROM refs WHERE source=?',(source,))
            counts=collections.Counter();assigned=set()
            if source=='Mariupol War':
                inputs=[]
                for f in json.loads(path.read_text())['features']:
                    try:inputs.append((f['properties'],shape(f['geometry'])))
                    except (ValueError,TypeError):counts['malformed_geometry']+=1
            else:inputs=read_gpkg(path)
            for d,g in inputs:
                g=project(g)
                if source.startswith('UNOSAT'):
                    hits=tree.query(g,predicate='intersects')
                    i=int(hits[0]) if len(hits)==1 else None
                    status='matched' if i is not None else 'no_overlap' if len(hits)==0 else 'multiple_overlap'
                else:i,status=polygon_match(g,geoms,tree)
                counts[status]+=1
                if i is None:continue
                assigned.add(rows[i]['i'])
                if source.startswith('UNOSAT'):
                    add(i,source,d['fid'],None,'Ungeprüfter UNOSAT-Code',f"Quelldatum: {d.get('SensorDate')}; Objektcode: {d.get('SiteID')}. Schadens- und Objektcodes nicht entschlüsselt; keine Gebäudeschadensklasse abgeleitet.",d.get('Main_Damag'))
                elif source=='HRW':
                    add(i,source,d['fid'],None,d['damage_typ'],'Beobachtungszeitraum in der Datei nicht angegeben. Nicht im zeitlichen Kartenstand berücksichtigt.',d['damage_typ'])
                else:
                    for n in [1,2,3]:
                        raw=d.get('status'+str(n))
                        if raw is None:continue
                        label={'1':'Damaged','2':'Destroyed','Знищено':'Destroyed'}.get(str(raw),'Ungeprüfter Mariupol-War-Code')
                        day=valid_day(d.get('date'+str(n))) if label in ['Damaged','Destroyed'] else None
                        note='Website-Zeitangabe; kein gesicherter exakter Ereignistag. Ereignis kann früher liegen.'
                        if label.startswith('Ungeprüfter'):note='Statuscode noch nicht entschlüsselt; nicht als Schaden interpretiert. Quelldatum: '+str(d.get('date'+str(n)))
                        note+=' | Medienzeit: '+str(d.get('time'+str(n)))+' | exact-Rohwert: '+str(d.get('exact'+str(n)))
                        add(i,source,d['id'],day,label,note,raw,'status'+str(n))
                        counts['observations']+=1
            report['sources'][source]={'file':path.name,'sha256':hashlib.sha256(path.read_bytes()).hexdigest(),'counts':dict(counts),'distinct_buildings':len(assigned)}
        db.execute('UPDATE buildings SET refs=(SELECT count(*) FROM refs WHERE refs.i=buildings.i)')
        meta=json.loads(db.execute("SELECT value FROM meta WHERE key='summary'").fetchone()[0]);meta['reference_import']=report
        meta['reference_policy']=report['policy']
        db.execute("UPDATE meta SET value=? WHERE key='summary'",(json.dumps(meta),));db.commit()
        assert db.execute('pragma integrity_check').fetchone()[0]=='ok'
    except Exception:
        db.close();out.unlink(missing_ok=True);raise
    db.close();return report

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--base',type=Path,required=True);p.add_argument('--out',type=Path,required=True)
    for key in ['unosat2','hrw','war']:p.add_argument('--'+key,type=Path,required=True)
    a=p.parse_args();print(json.dumps(update(a.base,a.out,a.unosat2,a.hrw,a.war),ensure_ascii=False,indent=2))
