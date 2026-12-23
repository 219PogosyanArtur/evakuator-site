import os,json,time,threading,datetime as dt
from urllib.request import urlopen
from urllib.parse import urlencode
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
from pathlib import Path
zones=['Север Москвы','Мытищи','Королёв','Пушкино']
def zone(x,y):
    for i,(a,b,c,d) in enumerate([(37.43,55.815,37.71,55.916),(37.68,55.885,37.81,55.963),(37.81,55.89,37.93,55.963),(37.79,55.963,37.91,56.06)]):
        if a<=x<=c and b<=y<=d:return zones[i]
def parse(items,now):
    result=[]
    for f in items:
        p=f['properties']
        if p.get('iconCategory')!=1 or not p.get('startTime'):continue
        t=dt.datetime.fromisoformat(p['startTime'].replace('Z','+00:00')).timestamp()
        if not 0<=now-t<900:continue
        coords=f['geometry']['coordinates']
        x,y=coords[:2] if f['geometry']['type']=='Point' else coords[0][:2]
        z=zone(x,y)
        if z:result.append(dict(id=str(p['id']),x=x,y=y,z=z,t=int(t),name=p.get('from') or ', '.join(p.get('roadNumbers') or []) or z))
    return sorted(result,key=lambda r:-r['t'])
key=os.getenv('TOMTOM_KEY')
bot=os.getenv('BOT_TOKEN')
chat=os.getenv('CHAT_ID')
state=dict(rows=[],status='Проверяем источник' if key else 'Источник ДТП не подключён',checked=0,mapKey=os.getenv('YANDEX_KEY',''),telegram='')
def monitor():
    seen={}
    params=dict(key=key,bbox='37.43,55.815,37.93,56.06',categoryFilter='1',timeValidityFilter='present',language='ru-RU',fields='{incidents{type,geometry{type,coordinates},properties{id,iconCategory,startTime,from,roadNumbers}}}')
    while True:
        try:
            with urlopen('https://api.tomtom.com/traffic/services/5/incidentDetails?'+urlencode(params),timeout=10) as r:
                rows=parse(json.load(r)['incidents'],time.time())
            state.update(rows=rows,status='TomTom · связь есть',checked=int(time.time()))
            if bot and chat:
                seen={k:v for k,v in seen.items() if v>time.time()-3600}
                state['telegram']='Telegram настроен'
                for a in rows:
                    if a['id'] in seen:continue
                    msg='ДТП · {z} · {name}\nhttps://yandex.ru/maps/?rtext=~{y},{x}&rtt=auto'.format(**a)
                    try:
                        with urlopen('https://api.telegram.org/bot'+bot+'/sendMessage',urlencode(dict(chat_id=chat,text=msg)).encode(),timeout=8) as response:
                            if json.load(response)['ok']:seen[a['id']]=time.time()
                    except Exception:state['telegram']='Ошибка отправки в Telegram'
        except Exception as e:state.update(status='Ошибка источника '+str(getattr(e,'code','')),rows=[])
        time.sleep(30)
class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.path=='/':data=Path(__file__).with_name('index.html').read_bytes()
        elif self.path=='/sw.js':data=Path(__file__).with_name('sw.js').read_bytes()
        elif self.path=='/data':data=json.dumps(state).encode()
        else:return self.send_error(404)
        self.send_response(200)
        self.send_header('Content-Type',('text/javascript' if self.path=='/sw.js' else 'text/html' if self.path=='/' else 'application/json')+'; charset=utf-8')
        self.send_header('Cache-Control','no-store')
        self.end_headers()
        self.wfile.write(data)
if __name__=='__main__':
    if key:threading.Thread(target=monitor,daemon=True).start()
    ThreadingHTTPServer(('0.0.0.0',3000),Handler).serve_forever()
