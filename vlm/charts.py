"""Create fixed-scale charts. No building ID, class, fold, location or model score in pixels."""
import sqlite3,json
from pathlib import Path
from datetime import date
from PIL import Image,ImageDraw,ImageFont
from cohort import cohort

def chart(rows,radar):
    img=Image.new('RGB',(448,336),'white')
    draw=ImageDraw.Draw(img)
    font=ImageFont.load_default(size=15)
    def label(x,y,t):draw.text((x,y),t,fill='#183044',font=font)
    channels=[('vv_db','VV dB',-35,20),('vh_db','VH dB',-35,20)] if radar else [
        ('red','Red',0,8000),('nir','NIR',0,8000),('ndvi','NDVI',-1,1)]
    x=lambda d:64+5*(date.fromisoformat(d)-date(2022,1,1)).days
    for j,(key,name,lo,hi) in enumerate(channels):
        h=282//len(channels)
        top=10+h*j
        y=lambda v:top+(h-18)*(hi-min(hi,max(lo,v)))/(hi-lo)
        label(2,top,str(hi));label(2,top+h//2-8,name);label(2,top+h-30,str(lo))
        for tick in [lo,(hi+lo)/2,hi]:
            draw.line((64,y(tick),424,y(tick)),fill='#ccdae2')
        draw.line((334,top,334,top+h-18),fill='#cc6100',width=2)
        for r in rows:
            a,b=x(r['day']),y(r[key])
            draw.ellipse((a-4,b-4,a+4,b+4),fill='#115387')
    for day,t in [('2022-01-01','01 Jan'),('2022-02-01','01 Feb'),('2022-02-24','24 Feb'),('2022-03-14','14 Mar')]:
        label(x(day)-23,296,t)
    return img

def main():
    out=Path('charts');out.mkdir(exist_ok=True)
    db=sqlite3.connect(Path('karte/map.sqlite').resolve().as_uri()+'?mode=ro',uri=True)
    db.row_factory=sqlite3.Row
    manifest=[]
    for r in cohort('karte'):
        i=db.execute('select i from buildings where bid=?',(r['id'],)).fetchone()[0]
        for typ,sql in [('optical','obs WHERE n>=5 AND f>=0.8 AND i=? AND day<? ORDER BY day,n DESC,f DESC,scene'),
                        ('radar','radar WHERE vv_count>=5 AND vh_count>=5 AND full_scene_footprint=1 AND vv_db IS NOT NULL AND vh_db IS NOT NULL AND i=? AND day<? ORDER BY day,scene')]:
            days={}
            for row in db.execute('SELECT * FROM '+sql,(i,'2022-03-14')):days.setdefault(row['day'],row)
            assert sum(d<'2022-02-24' for d in days)>=3
            assert max(days)==('2022-03-13' if typ=='optical' else '2022-03-04')
            chart(days.values(),typ=='radar').save(out/(r['id']+'_'+typ+'.png'),compress_level=2)
        manifest.append({k:r[k] for k in ('id','x','fold','label')})
    (out/'manifest.json').write_text(json.dumps(manifest),encoding='utf8')
    print(len(manifest))
if __name__=='__main__':main()
