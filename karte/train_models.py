"""Spatial out-of-fold comparison for UNOSAT Livoberezhnyi on 14 March."""
import json, sqlite3, sys, math
from pathlib import Path
from collections import defaultdict, Counter
from statistics import median
import numpy as np
import sklearn
from sklearn.ensemble import RandomForestClassifier
from sklearn.metrics import (precision_score, recall_score, f1_score, balanced_accuracy_score,
                             roc_auc_score, average_precision_score, confusion_matrix)

DAY='2022-03-14'
START='2022-02-24'
LABELS={'No Visible Damage':0,'Moderate Damage':1,'Severe Damage':1,'Destroyed':1}
OPT='blue green red nir coastal green_i yellow rededge ndvi'.split()
SAR=['vv_db','vh_db']

def features(rows,keys):
    pre=[r for r in rows if r['day']<START]
    post=[r for r in rows if START<=r['day']<DAY]
    if len(pre)<3 or not post:return
    result=[]
    for k in keys:
        base=median(r[k] for r in pre)
        delta=post[-1][k]-base
        result.extend([delta,abs(delta),median(abs(r[k]-base) for r in pre)])
    return result

def groups(db,table,condition,order):
    out=defaultdict(dict)
    sql=f"""SELECT * FROM {table} WHERE day < ? AND {condition}
          AND i IN (SELECT i FROM refs WHERE day=? AND source='UNOSAT Livoberezhnyi')
          ORDER BY i,day,{order}"""
    for r in db.execute(sql,(DAY,DAY)):
        out[r['i']].setdefault(r['day'],r)
    return out

def bounds(geom):
    g=json.loads(geom)
    polys=g['coordinates'] if g['type']=='MultiPolygon' else [g['coordinates']]
    xs=[p[0]*111320*math.cos(math.radians(47.1)) for poly in polys for p in poly[0]]
    return min(xs),max(xs)

def splits(intervals):
    centers=intervals.mean(axis=1)
    bins=np.searchsorted(np.quantile(centers,[.2,.4,.6,.8]),centers)
    for fold in range(5):
        test=np.flatnonzero(bins==fold)
        lo,hi=intervals[test,0].min(),intervals[test,1].max()
        train=np.flatnonzero((intervals[:,1]<lo-100)|(intervals[:,0]>hi+100))
        yield train,test

def scores(y,p):
    h=p>=.5
    return {**{f.__name__:round(float(f(y,h)),4) for f in
            [precision_score,recall_score,f1_score,balanced_accuracy_score]},
            'auc':round(float(roc_auc_score(y,p)),4),'ap':round(float(average_precision_score(y,p)),4),
            'confusion':confusion_matrix(y,h).tolist()}

def main(path,dest):
    db=sqlite3.connect(path.resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    labels=defaultdict(set)
    for i,label in db.execute("SELECT i,label FROM refs WHERE source='UNOSAT Livoberezhnyi' AND day=?",(DAY,)):
        labels[i].add(LABELS.get(label))
    opt=groups(db,'obs','n>=5 AND f>=0.8','n DESC,f DESC,scene')
    sar=groups(db,'radar','vv_count>=5 AND vh_count>=5 AND full_scene_footprint=1 AND vv_db IS NOT NULL AND vh_db IS NOT NULL','scene')
    rows=[]
    for i,bid,g in db.execute('SELECT i,bid,geom FROM buildings ORDER BY bid'):
        if labels.get(i) not in ({0},{1}):continue
        a=features(opt[i].values(),OPT)
        b=features(sar[i].values(),SAR)
        if a and b:rows.append((bid,bounds(g),next(iter(labels[i])),a,b))
    ids,limits,y,a,b=map(np.array,zip(*rows))
    results={'day':DAY,'n':len(y),'positive':int(y.sum()),'sklearn':sklearn.__version__,
             'reference_buildings':len(labels),'folds':[],'metrics':{}}
    models={'optical':a,'radar':b,'fusion':np.column_stack((a,b))}
    pred={k:np.full(len(y),np.nan) for k in models}
    folds=np.zeros(len(y),int)
    for n,(train,test) in enumerate(splits(limits),1):
        folds[test]=n
        record={'fold':n,'train':len(train),'test':len(test),'positive':int(y[test].sum())}
        for k,x in models.items():
            model=RandomForestClassifier(n_estimators=300,min_samples_leaf=5,class_weight='balanced',random_state=402,n_jobs=3)
            model.fit(x[train],y[train])
            pred[k][test]=model.predict_proba(x[test])[:,1]
            record[k]=scores(y[test],pred[k][test])
        results['folds'].append(record)
    for k,p in pred.items():
        assert np.isfinite(p).all()
        results['metrics'][k]=scores(y,p)
    data={bid:{'fold':int(folds[j]),'label':int(y[j]),**{k:float(v[j]) for k,v in pred.items()}} for j,bid in enumerate(ids)}
    dest.mkdir(parents=True,exist_ok=True)
    (dest/'modell.json').write_text(json.dumps({'summary':results,'buildings':data}),encoding='utf8')
    (dest/'modellvergleich.json').write_text(json.dumps(results,indent=2),encoding='utf8')
    print(results['n'],results['positive'],results['metrics'])
if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
