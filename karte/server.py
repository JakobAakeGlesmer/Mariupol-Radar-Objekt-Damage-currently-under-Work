"""Local read-only map server; Python standard library only."""
import argparse,json,sqlite3,webbrowser,threading
from pathlib import Path
from http.server import ThreadingHTTPServer,BaseHTTPRequestHandler
from urllib.parse import urlparse,parse_qs
from reference_states import summarize
from radar_data import radar_series, pair_features

ROOT=Path(__file__).resolve().parent
def start(database,port,open_browser):
    model_path=database.with_name('modell.json')
    pilot=json.loads(model_path.read_text(encoding='utf8')) if model_path.exists() else {}
    def connect():
        c=sqlite3.connect(f'file:{database.resolve().as_posix()}?mode=ro',uri=True);c.row_factory=sqlite3.Row;return c
    class Handler(BaseHTTPRequestHandler):
        def do_GET(self):
            u=urlparse(self.path);q=parse_qs(u.query)
            try:
                if u.path in ('/','/index.html','/app.js','/radar_ui.js','/style.css'):
                    name='index.html' if u.path=='/' else u.path[1:]
                    data=(ROOT/name).read_bytes();mime={'html':'text/html; charset=utf-8','js':'text/javascript; charset=utf-8','css':'text/css; charset=utf-8'}[name.split('.')[-1]]
                else:
                    with connect() as c:
                        if u.path=='/api/meta':
                            result=json.loads(c.execute("SELECT value FROM meta WHERE key='summary'").fetchone()[0])
                            result['pilot']=pilot.get('summary')
                            result['reference_dates']=[r[0] for r in c.execute('SELECT DISTINCT day FROM refs WHERE day IS NOT NULL ORDER BY day')]
                        elif u.path=='/api/reference-states':
                            cutoff=q.get('date',[''])[0]
                            result={'date':cutoff,'states':summarize(c.execute('SELECT * FROM refs').fetchall(),cutoff)}
                        elif u.path=='/api/buildings':
                            result=[dict(r) for r in c.execute('SELECT * FROM buildings')]
                            radar_counts={}
                            if c.execute("SELECT 1 FROM sqlite_master WHERE name='radar' AND type='table'").fetchone():
                                radar_counts=dict(c.execute('SELECT i,count(DISTINCT day) FROM radar WHERE vv_db IS NOT NULL AND vh_db IS NOT NULL AND vv_count>=5 AND vh_count>=5 AND full_scene_footprint=1 GROUP BY i'))
                            for r in result:
                                r['pilot']=pilot.get('buildings',{}).get(r['bid'])
                                r['geom']=json.loads(r['geom']);r['radar_days']=radar_counts.get(r['i'],0)
                        elif u.path=='/api/building':
                            i=int(q.get('id',['-1'])[0]);strict=q.get('strict',['0'])[0]=='1'
                            obs=[dict(r) for r in c.execute('SELECT * FROM obs WHERE i=? ORDER BY day,n DESC,f DESC,scene',(i,))]
                            chosen={}
                            for r in obs:
                                if strict and (r['n']<5 or r['f']<.8):continue
                                if r['day'] not in chosen:chosen[r['day']]=r
                            result={'observations':list(chosen.values()),'all_scene_count':len(obs),'references':[dict(r) for r in c.execute('SELECT * FROM refs WHERE i=? ORDER BY day,source_id,epoch',(i,))]}
                            radar=[]
                            if c.execute("SELECT 1 FROM sqlite_master WHERE name='radar' AND type='table'").fetchone():
                                radar=[dict(r) for r in c.execute('SELECT * FROM radar WHERE i=? ORDER BY acquired,scene',(i,))]
                            result['radar']=radar_series(radar)
                            result['fusion']=pair_features(obs,radar)
                        else:self.send_error(404);return
                    data=json.dumps(result,ensure_ascii=False,separators=(',',':')).encode();mime='application/json; charset=utf-8'
                self.send_response(200);self.send_header('Content-Type',mime);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
            except (ValueError,KeyError):self.send_error(400)
            except Exception as e:print(e);self.send_error(500,'Map data unavailable')
        def log_message(self,*args):pass
    if not database.exists():raise FileNotFoundError('map.sqlite fehlt. Fertiges Kartenpaket entpacken oder build_map.py ausfuehren.')
    http=ThreadingHTTPServer(('127.0.0.1',port),Handler)
    url=f'http://127.0.0.1:{port}';print('Karte: '+url+' | Beenden: Strg+C',flush=True)
    if open_browser:threading.Timer(.7,lambda:webbrowser.open(url)).start()
    try:http.serve_forever()
    except KeyboardInterrupt:pass
    finally:http.server_close()

if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--db',type=Path,default=ROOT/'map.sqlite');a.add_argument('--port',type=int,default=8765);a.add_argument('--no-browser',action='store_true');p=a.parse_args();start(p.db,p.port,not p.no_browser)

