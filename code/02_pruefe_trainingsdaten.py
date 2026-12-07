"""Audit dated optical/reference pairs. No training and no new damage labels."""
import argparse,csv,json,sqlite3
from collections import defaultdict,Counter
from datetime import date,timedelta
from pathlib import Path
from statistics import median

METRICS=('ndvi','blue','green','red','nir','coastal','green_i','yellow','rededge')
DAMAGE={'Destroyed','Severe Damage','Moderate Damage'}

def features(observations,reference_day,min_pixels=5,min_fraction=.8,window=30):
    latest=date.fromisoformat(reference_day)
    start=max(date(2022,2,24),latest-timedelta(days=window-1)).isoformat()
    chosen={}
    # Sort once: most valid pixels, then fraction, then stable scene ID.
    for r in sorted(observations,key=lambda r:(r['day'],-r['n'],-r['f'],r['scene'])):
        if r['day']>reference_day or r['n']<min_pixels or r['f']<min_fraction:continue
        chosen.setdefault(r['day'],r)
    before=[r for d,r in chosen.items() if '2022-01-01'<=d<='2022-02-23']
    after=[r for d,r in chosen.items() if start<=d<=reference_day]
    out={'n_baseline_days':len(before),'n_recent_days':len(after),
         'last_optical_day':max((r['day'] for r in after),default=''),
         'recent_window_start':start}
    out['lag_days']=(latest-date.fromisoformat(out['last_optical_day'])).days if after else ''
    for m in METRICS:
        b=median(r[m] for r in before) if before else None
        a=median(r[m] for r in after) if after else None
        out[m+'_baseline']=b;out[m+'_recent']=a
        out[m+'_delta']=a-b if a is not None and b is not None else None
    return out

def run(database,out):
    out.mkdir(parents=True,exist_ok=True)
    c=sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro',uri=True);c.row_factory=sqlite3.Row
    groups=defaultdict(list)
    for r in c.execute('SELECT * FROM refs ORDER BY i,day'):groups[(r['i'],r['day'])].append(dict(r))
    buildings={r['i']:dict(r) for r in c.execute('SELECT i,bid,osm FROM buildings')}
    result=[];cached_i=None;observations=[]
    for (i,day),refs in sorted(groups.items()):
        if i!=cached_i:
            observations=[dict(r) for r in c.execute('SELECT * FROM obs WHERE i=?',(i,))];cached_i=i
        labels=sorted({r['label'] for r in refs})
        label=labels[0] if len(labels)==1 else 'DISAGREEMENT'
        binary=1 if label in DAMAGE else 0 if label=='No Visible Damage' else ''
        f=features(observations,day)
        reasons=[]
        if binary=='':reasons.append('uncertain_or_disagreeing_label')
        if f['n_baseline_days']<3:reasons.append('fewer_than_3_baseline_days')
        if f['n_recent_days']<1:reasons.append('no_recent_optical_day')
        row={'building_id':buildings[i]['bid'],'osm_id':buildings[i]['osm'],'reference_day':day,
             'label_original':label,'all_labels':' | '.join(labels),'damage_candidate':binary,
             'reference_point_ids':' | '.join(sorted({r['source']+':'+r['source_id'] for r in refs})),
             'confidence':' | '.join(sorted({r['confidence'] or 'unknown' for r in refs})),
             'eligible_exploration':int(not reasons),'exclusion_reasons':' | '.join(reasons),**f}
        result.append(row)
    c.close()
    if not result:raise ValueError('No dated reference observations')
    target=out/'trainingsdaten_pruefung.csv'
    with target.open('w',newline='',encoding='utf-8-sig') as file:
        w=csv.DictWriter(file,fieldnames=list(result[0]),delimiter=';');w.writeheader();w.writerows(result)
    dates={}
    for day in sorted({r['reference_day'] for r in result}):
        rows=[r for r in result if r['reference_day']==day]
        dates[day]={'pairs':len(rows),'labels':dict(Counter(r['label_original'] for r in rows)),
                    'eligible_labels':dict(Counter(r['label_original'] for r in rows if r['eligible_exploration'])),
                    'eligible_with_3_recent_days':sum(r['eligible_exploration'] and r['n_recent_days']>=3 for r in rows),
                    'recent_day_counts':dict(Counter(r['n_recent_days'] for r in rows))}
    summary={'buildings_with_dated_references':len({r['building_id'] for r in result}),
             'building_date_pairs':len(result),'dates':dates,
             'method':{'baseline':'2022-01-01 to 2022-02-23','recent_window_days':30,'minimum_valid_pixels':5,
                       'minimum_valid_fraction_in_raster':.8,'minimum_baseline_days':3,'minimum_recent_days':1},
             'interpretation':'Exploratory candidates only. No Visible Damage is not confirmed undamaged. Reference-selected sample, repeated buildings and incomplete spatial matching prevent population-level performance claims. No model trained.'}
    (out/'trainingsdaten_pruefung.json').write_text(json.dumps(summary,ensure_ascii=False,indent=2),encoding='utf-8')
    lines=['# Prüfung optischer Trainingsdaten','',
      'Diese Prüfung verbindet datierte UNOSAT-Beobachtungen mit optischen Messwerten bis zum jeweiligen Referenzdatum. Sie trainiert kein Modell.','',
      f"{summary['buildings_with_dated_references']:,} Gebäude, {len(result):,} Gebäude-Datum-Paare.",'',
      '| Referenzdatum | Paare | Schaden, geeignet* | Kein sichtbarer Schaden, geeignet* | Geeignete Paare mit ≥3 aktuellen Tagen |',
      '|---|---:|---:|---:|---:|']
    for day,d in dates.items():
        eligible=d['eligible_labels'];lines.append(f"| {day} | {d['pairs']} | {sum(eligible.get(k,0) for k in DAMAGE)} | {eligible.get('No Visible Damage',0)} | {d['eligible_with_3_recent_days']} |")
    lines+=['','*Geeignet bedeutet hier ausschließlich: eindeutige binäre Kandidatenklasse, mindestens drei Vorkriegstage und mindestens ein gültiger Tag im 30-Tage-Fenster bis zum Referenzdatum. Kein Nachweis zuverlässiger Schadenserkennung.',
      '', '## Konsequenzen für das nächste Modell','',
      '- Mai enthält in den hier eingebundenen datierten Bewertungen keine Negativklasse. März-Negativlabels dürfen nicht nach Mai übertragen werden.',
      '- Ein März-Vergleich ist allenfalls eine explorative Auswertung innerhalb dieser Referenzstichprobe. Die Auswahl der Gebäude kann von später festgestellten Schäden abhängen.',
      '- Ein einzelner aktueller Aufnahmetag trägt einen Vorher-Nachher-Vergleich, aber keinen belastbaren Verlauf nach Kriegsbeginn.',
      '- Die Raster-Messwerte müssen vor Training auf Lageabweichungen, Mischpixel und radiometrische Unterschiede geprüft werden. Der Qualitätsanteil garantiert keine vollständige Gebäudeabdeckung.',
      '- Für Mai werden datierte Bewertungen von Gebäuden ohne sichtbaren Schaden benötigt. HRW ist erst nach Prüfung des Aufnahmezeitraums nutzbar.',
      '- Alle Termine desselben Gebäudes müssen im selben räumlichen Trainings-/Validierungs-/Testbereich bleiben. Hyperparameter und Schwellenwerte nicht an Testgebäuden festlegen.',
      '- Possible Damage und abweichende Klassen werden nicht binär umgedeutet. Originalklassen, Sicherheit, Referenzpunkte und Ausschlussgründe stehen in der CSV.',
      '- Die Zielvariable damage_candidate unterscheidet sichtbaren Schaden von keinem sichtbaren Schaden; sie bedeutet nicht zerstört/nicht zerstört.',
      '', '## Reproduktion','',
      '```sh','python code/02_pruefe_trainingsdaten.py --db karte/map.sqlite --out ergebnisse/trainingsdaten','```','',
      'Nur Python-Standardbibliothek erforderlich. Die Datenbank wird schreibgeschützt geöffnet; Berichte im Ausgabeordner werden ersetzt. Spektralbänder bleiben Produkt-Rohwerte, NDVI ist dimensionslos. Es werden Tagesmediane der bereits gebäudeweise extrahierten Werte verwendet. Zeitfenster und Schwellen sind explorativ festgelegt, nicht optimiert.']
    (out/'TRAININGSDATEN_BERICHT.md').write_text('\n'.join(lines)+'\n',encoding='utf-8')
    print(json.dumps(summary,ensure_ascii=False,indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--db',type=Path,required=True);p.add_argument('--out',type=Path,default=Path('ergebnisse/trainingsdaten'));a=p.parse_args();run(a.db,a.out)
