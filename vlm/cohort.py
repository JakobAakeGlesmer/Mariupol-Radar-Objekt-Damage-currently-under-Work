"""Build a common spatial split from the March UNOSAT pilot, without RF scores."""
import json, sqlite3, math
from pathlib import Path
import numpy as np

def cohort(root):
    root=Path(root)
    pilot=json.loads((root/'modell.json').read_text(encoding='utf8'))['buildings']
    conn=sqlite3.connect((root/'map.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    result=[]
    for bid,g in conn.execute('select bid,geom from buildings order by bid'):
        if bid not in pilot:continue
        record=pilot[bid]
        geom=json.loads(g)
        polys=geom['coordinates'] if geom['type']=='MultiPolygon' else [geom['coordinates']]
        pts=np.array([p for poly in polys for p in poly[0]])
        x,y=(pts.min(axis=0)+pts.max(axis=0))/2
        result.append(dict(id=bid,x=x,y=y,fold=record['fold'],label=record['label'],geom=geom))
    conn.close()
    assert len(result)==2901 and sum(r['label'] for r in result)==549
    return result

def split(rows,fold):
    # 160 m square chips, guard interval also covers small projection rotations.
    test=[r for r in rows if r['fold']==fold]
    lo=min(r['x'] for r in test)
    hi=max(r['x'] for r in test)
    guard=250/(111320*math.cos(math.radians(47.1)))
    train=[r for r in rows if r['x']<lo-guard or r['x']>hi+guard]
    assert {r['label'] for r in train}=={0,1} and {r['label'] for r in test}=={0,1}
    return train,test

if __name__=='__main__':
    rows=cohort('karte')
    for f in range(1,6):
        train,test=split(rows,f)
        assert not {r['id'] for r in train}.intersection(r['id'] for r in test)
        print(f,len(train),len(test),sum(r['label'] for r in test))
