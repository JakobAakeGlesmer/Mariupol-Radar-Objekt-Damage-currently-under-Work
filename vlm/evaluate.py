"""Compare the six out-of-fold runs on exactly the same IDs."""
from pathlib import Path
import json,math
from sklearn.metrics import confusion_matrix,precision_score,recall_score,f1_score,balanced_accuracy_score,average_precision_score,roc_auc_score
from cohort import split

def compare(root=Path('.')):
    charts,chips=[json.loads((root/s/'manifest.json').read_text()) for s in ['charts','chips']]
    byid={r['id']:r for r in charts}
    assert len({r['id'] for r in chips})==len(chips)
    assert all(byid[r['id']]==r for r in chips)
    result={}
    for folder in ['charts','chips']:
        for mode in ['optical','radar','fusion']:
            pred={}
            for f in range(1,6):
                _,test=split(chips,f)
                scores=json.loads((root/'runs'/'common'/folder/mode/str(f)/'pred.json').read_text())
                assert set(scores)=={r['id'] for r in test} and not set(scores)&set(pred)
                assert all(math.isfinite(v) and 0<=v<=1 for v in scores.values())
                pred.update(scores)
            y=[r['label'] for r in chips]
            p=[pred[r['id']] for r in chips]
            h=[int(v>=.5) for v in p]
            result[folder+'_'+mode]=dict(n=len(y),positive=sum(y),matrix=confusion_matrix(y,h).tolist(),
                precision=precision_score(y,h,zero_division=0),recall=recall_score(y,h),f1=f1_score(y,h),
                balanced_accuracy=balanced_accuracy_score(y,h),ap=average_precision_score(y,p),auc=roc_auc_score(y,p))
    return result
if __name__=='__main__':
    report=json.dumps(compare(),indent=2)
    Path('runs/results.json').write_text(report)
    print(report)
