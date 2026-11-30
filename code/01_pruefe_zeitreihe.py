"""Reproduzierbare Bestandsanalyse der CSV-Exporte; nur Python-Standardbibliothek.
Aufruf: python code/01_pruefe_zeitreihe.py PFAD/Auswertung_gesamt.zip
"""
import argparse,zipfile,csv,io,json,collections,statistics
from pathlib import Path

def main():
 p=argparse.ArgumentParser();p.add_argument('zip');p.add_argument('--out',default='ergebnisse');a=p.parse_args();out=Path(a.out);out.mkdir(parents=True,exist_ok=True)
 days=collections.defaultdict(set);quality=collections.defaultdict(set);statuses=collections.Counter();first=None;issues=[];rows=0
 with zipfile.ZipFile(a.zip) as z:
  files=sorted(n for n in z.namelist() if n.endswith('.csv'))
  for n in files:
   ids=set();count=0
   with z.open(n) as f:
    for r in csv.DictReader(io.TextIOWrapper(f,encoding='utf-8-sig'),delimiter=';'):
     b=r['building_id'];d=r['acquired'][:10];count+=1;ids.add(b);statuses[r['status']]+=1;days[d];quality[d]
     if r['status']=='messwerte':
      days[d].add(b)
      if int(r['gueltige_pixel'])>=5 and float(r['gueltiger_anteil_im_raster'])>=.8:quality[d].add(b)
   if first is None:first=ids
   if ids!=first or count!=len(ids):issues.append(n)
   rows+=count
 if not files:raise ValueError('Keine CSV-Dateien vorhanden.')
 total=len(first);obs=collections.Counter(b for v in days.values() for b in v)
 pre=collections.Counter(b for d,v in days.items() if d<'2022-02-24' for b in v);post=collections.Counter(b for d,v in days.items() if d>='2022-02-24' for b in v)
 summary={'szenen':len(files),'tage':len(days),'gebaeude':total,'zeilen':rows,'status':dict(statuses),'strukturprobleme':issues,'gebaeude_ohne_messwerte':sum(obs[b]==0 for b in first),'gebaeude_mit_3_tagen_vor_und_nach_24_02':sum(pre[b]>=3 and post[b]>=3 for b in first),'median_beobachtungstage':statistics.median(obs[b] for b in first)}
 (out/'pruefbericht.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False),encoding='utf-8')
 with (out/'beobachtungen_pro_tag.csv').open('w',newline='',encoding='utf-8-sig') as f:
  w=csv.writer(f,delimiter=';');w.writerow(['datum','gebaeude_mit_messwert','gebaeude_5pixel_80prozent','gesamt'])
  w.writerows((d,len(days[d]),len(quality[d]),total) for d in sorted(days))
 bars=[]
 for i,d in enumerate(sorted(days)):
  y=55+i*23;n=len(days[d]);q=len(quality[d]);bars.append(f'<text x="8" y="{y+12}" font-size="12">{d}</text><rect x="115" y="{y}" width="{n/total*620:.1f}" height="16" fill="#b6d7ef"/><rect x="115" y="{y}" width="{q/total*620:.1f}" height="16" fill="#176a9a"/><text x="750" y="{y+12}" font-size="12">{n:,}</text>')
 svg='<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 840" style="font-family:Arial"><rect width="840" height="840" fill="white"/><text x="8" y="22" font-size="17">Gebäude mit Beobachtungen je Tag</text><text x="8" y="42" font-size="12">Hell: mindestens 1 gültiges Pixel · Dunkel: ≥5 Pixel und ≥80 % gültig im Rasterausschnitt</text>'+''.join(bars)+'</svg>'
 (out/'beobachtungen_pro_tag.svg').write_text(svg,encoding='utf-8')
 table=''.join(f'<tr><td>{d}</td><td>{len(days[d]):,}</td><td>{len(quality[d]):,}</td></tr>' for d in sorted(days))
 html=f'''<!doctype html><html lang="de"><meta charset="utf-8"><title>Mariupol – erste Datenanalyse</title><style>body{{font:17px/1.5 Arial;max-width:1000px;margin:40px auto;padding:0 24px;color:#18364a}}h1,h2{{color:#005b85}}.box{{background:#edf5fa;padding:20px;border-left:5px solid #176a9a}}table{{border-collapse:collapse;width:100%}}td,th{{border-bottom:1px solid #ccc;padding:8px;text-align:left}}svg{{max-width:900px;width:100%}}</style><h1>Gebäudeschäden in Mariupol</h1><p>Jakob Åke Glesmer · GEO402 · Stand 30.11.2026</p><h2>Erste Analyse: Ist die optische Zeitreihe auswertbar?</h2><div class="box"><b>{len(files)} Szenen · {len(days)} Tage · {total:,} Gebäude</b><p>{summary['gebaeude_mit_3_tagen_vor_und_nach_24_02']:,} Gebäude besitzen an mindestens drei Tagen vor und drei Tagen ab dem 24.02.2022 Messwerte. Median: {summary['median_beobachtungstage']} Beobachtungstage. {summary['gebaeude_ohne_messwerte']} Gebäude ohne Messwerte.</p></div><p>Damit ist für den Großteil der gelieferten Gebäudebasis ein Vorher-Nachher-Vergleich technisch möglich. Das beweist noch keine zuverlässige Schadenserkennung. Ein gültiges Pixel genügt für die hell dargestellte Zählung.</p>{svg}<h2>Was zeigt das hinsichtlich der Forschungsfrage?</h2><ul><li>Die zeitliche Datengrundlage für einen optischen Ansatz ist weitgehend vorhanden.</li><li>Die Zahl nutzbarer Beobachtungen schwankt stark; ein Bilddatum allein garantiert keine verwertbare Beobachtung.</li><li>Zwischen 21.02. und 13.03.2022 fehlt eine Aufnahme: Ein dort liegender Schadenseintritt lässt sich nur als Intervall angeben. Weitere Lücke: 02.–15.04.</li><li>Wie gut KI Schäden erkennt und welchen Zusatznutzen Radar bringt, ist noch offen. Es wurden weder ein Schadensmodell trainiert noch Testgüten berechnet.</li></ul><h2>Nachvollziehbarer Codeablauf</h2><ol><li>planet_auswertung.py liest Gebäude-IDs, Geometrien, SR-Bilder, UDM2-Masken und Zeitstempel ein.</li><li>Gebäude werden in die Rasterprojektion transformiert. Pixelzentren im Gebäude werden ausgewählt, ungültige Pixel ausgeschlossen.</li><li>Pro Gebäude und Szene werden die Mediane der acht Bänder, NDVI und Qualitätszahlen als CSV gespeichert.</li><li>01_pruefe_zeitreihe.py prüft die IDs und zählt pro Datum jedes Gebäude höchstens einmal; es erzeugt dieses Diagramm und die Ergebnistabelle.</li></ol><h2>Grenzen und nächste Schritte</h2><p>CRS der gelieferten Gebäudebasis: EPSG:4326 angenommen, im Original nicht definiert. Gebäude können teilweise außerhalb einer Szene liegen. Der 80-%-Anteil bezieht sich nur auf den Rasterausschnitt. Die dunkle Zusatzschwelle ist eine explorative Qualitätsprüfung, keine validierte Auswahlregel. Feinregistrierung, radiometrische Vergleichbarkeit, Schatten-/Wolkenrandprüfung und Qualität kleiner Gebäude sind noch zu prüfen.</p><p>Nächste Schritte: Tagesauswahl mit Quellen-ID, mehrterminiger Vorkriegsvergleich, datierte Referenzzuordnung, räumlich getrennte Trainings-/Testgebiete, optisches Modell, Radar und Fusion. Fehlende Referenzpunkte sind keine Negativlabels. Keine Schadenswahrscheinlichkeit aus NDVI allein ableiten.</p><h2>Ergebnistabelle</h2><table><tr><th>Datum</th><th>≥1 gültiges Pixel</th><th>≥5 Pixel / ≥80 %</th></tr>{table}</table></html>'''
 (out/'Erste_Analyse.html').write_text(html,encoding='utf-8');print(json.dumps(summary,ensure_ascii=False))
if __name__=='__main__':main()
