"""Integration checks against the locally generated map database."""
import json,sqlite3,subprocess,sys,urllib.request
from pathlib import Path
ROOT=Path(__file__).resolve().parent
p=subprocess.Popen([sys.executable,str(ROOT/'server.py'),'--no-browser','--port','8766'],stdout=subprocess.PIPE,text=True)
try:
    print(p.stdout.readline().strip())
    opener=urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path):
        with opener.open('http://127.0.0.1:8766'+path,timeout=30) as r:return json.load(r)
    meta=get('/api/meta');buildings=get('/api/buildings')
    assert meta['reference_dates']==sorted(meta['reference_dates'])
    assert get('/api/reference-states?date=2022-02-23')['states']=={}
    refstates=get('/api/reference-states?date=2022-05-28')['states']
    assert len(refstates)==2968
    march=get('/api/reference-states?date=2022-03-14')['states']
    assert all(v['last_day']<='2022-03-14' for v in march.values())
    assert len(buildings)==meta['buildings']==37089
    assert meta['scenes']==100 and len(meta['dates'])==33
    sample=next(b for b in buildings if b['refs'] and b['days']>20)
    data=get('/api/building?id='+str(sample['i']))
    strict=get('/api/building?id='+str(sample['i'])+'&strict=1')
    assert len(data['observations'])==sample['days']
    assert len(data['references'])==sample['refs']
    assert all(r['n']>=5 and r['f']>=.8 for r in strict['observations'])
    assert len({r['day'] for r in data['observations']})==len(data['observations'])
    c=sqlite3.connect(ROOT/'map.sqlite')
    assert c.execute('PRAGMA integrity_check').fetchone()[0]=='ok'
    for r in data['observations']:
        best=c.execute('SELECT scene FROM obs WHERE i=? AND day=? ORDER BY n DESC,f DESC,scene LIMIT 1',(sample['i'],r['day'])).fetchone()[0]
        assert r['scene']==best
    missing=next(b for b in buildings if not b['days'])
    assert get('/api/building?id='+str(missing['i']))['observations']==[]
    assert get('/api/building?id=-1')=={'observations':[],'all_scene_count':0,'references':[]}
    with opener.open('http://127.0.0.1:8766/') as r:assert b'canvas' in r.read()
    print('PASS: API, complete building count, empty series, date selection, quality filter, reference count, historical reference states and database integrity.')
finally:
    p.terminate();p.wait(timeout=5)

