"""Dated reference evidence, not interpolated building condition."""
from collections import defaultdict
from datetime import date

CLASSES={
    'Damaged':('damaged','Beschädigt (ohne Schweregrad)','#d68b39'),
    'No Visible Damage':('no_visible','Kein sichtbarer Schaden','#3e986c'),
    'Possible Damage':('possible','Möglicher Schaden','#dfbe3b'),
    'Moderate Damage':('moderate','Mäßiger Schaden','#e6943c'),
    'Severe Damage':('severe','Schwerer Schaden','#d6573e'),
    'Destroyed':('destroyed','Zerstört','#8d2847'),
}

def summarize(rows,cutoff):
    date.fromisoformat(cutoff)
    points=defaultdict(list)
    for row in rows:
        r=dict(row)
        if r['day'] and r['day']<=cutoff:
            points[(r['i'],r['source'],r['source_id'])].append(r)
    grouped=defaultdict(list)
    for (i,source,sid),observations in points.items():
        last=max(r['day'] for r in observations)
        grouped[i].extend(r for r in observations if r['day']==last)
    states={}
    for i,observations in grouped.items():
        labels=sorted({r['label'] for r in observations})
        if len(labels)>1:code,title,color='mixed','Abweichende Bewertungen','#8759ae'
        else:code,title,color=CLASSES.get(labels[0],('unmapped','Klasse nicht zugeordnet','#667a89'))
        days=sorted({r['day'] for r in observations})
        states[i]={'code':code,'title':title,'color':color,'labels':labels,'first_day':days[0],'last_day':days[-1],
                   'points':len({(r['source'],r['source_id']) for r in observations}),
                   'observations':observations}
    return states
