"""Radar observations and causal feature pairing. No damage classifier."""
from datetime import datetime, timezone
from statistics import median


def timestamp(value):
    t=datetime.fromisoformat(value.replace('Z','+00:00'))
    if t.tzinfo is None: raise ValueError('Acquisition time requires a timezone')
    return t.astimezone(timezone.utc)


def radar_series(rows):
    rows=[dict(r) for r in rows]
    usable=[r for r in rows if r['vv_db'] is not None and r['vh_db'] is not None and r['vv_count']>=5 and r['vh_count']>=5 and r['full_scene_footprint']]
    baseline=[r for r in usable if r['day']<'2022-02-24']
    base={k:median(r[k] for r in baseline) if len(baseline)>=3 else None for k in ['vv_db','vh_db']}
    for r in rows:
        r['usable']=r in usable
        for k in base:r['delta_'+k]=r[k]-base[k] if r[k] is not None and base[k] is not None and r['usable'] else None
    return {'observations':rows,'baseline':base,'baseline_count':len(baseline),
            'policy':'Single track; >=5 valid cells in both bands and full scene footprint. Baseline median of >=3 pre-war dates. Footprint is not a valid-pixel fraction.'}


def pair_features(optical, radar, max_days=12):
    """Use only radar acquired at or before each optical acquisition, never future scenes."""
    rs=radar_series(radar)
    rr=[r for r in rs['observations'] if r['usable']]
    # Fixed optical quality gate for feature construction, regardless of UI toggle.
    candidates=sorted((dict(r) for r in optical if r['n']>=5 and r['f']>=.8),key=lambda r:(r['day'],-r['n'],-r['f'],r['scene']))
    days={}
    for r in candidates: days.setdefault(r['day'],r)
    chosen=list(days.values()); pre=[r for r in chosen if r['day']<'2022-02-24']
    base=median(r['ndvi'] for r in pre) if len(pre)>=3 else None
    pairs=[]
    for o in chosen:
        t=timestamp(o['acquired'])
        matches=[r for r in rr if 0<=(t-timestamp(r['acquired'])).total_seconds()<=max_days*86400]
        if not matches:continue
        r=max(matches,key=lambda r:(timestamp(r['acquired']),r['vv_count'],r['scene']))
        pairs.append({'optical_day':o['day'],'optical_scene':o['scene'],'radar_day':r['day'],'radar_scene':r['scene'],
            'lag_days':round((t-timestamp(r['acquired'])).total_seconds()/86400,3),
            'ndvi':o['ndvi'],'delta_ndvi':o['ndvi']-base if base is not None else None,
            'vv_db':r['vv_db'],'vh_db':r['vh_db'],'delta_vv_db':r['delta_vv_db'],'delta_vh_db':r['delta_vh_db']})
    return {'pairs':pairs,'max_lag_days':max_days,'optical_baseline_count':len(pre),'radar_baseline_count':rs['baseline_count'],
            'policy':'Feature pairing only, no prediction. Latest prior radar <=12 days; no temporal interpolation. Full pre-war baseline is a retrospective reference, not a causal pre-war forecast.'}
