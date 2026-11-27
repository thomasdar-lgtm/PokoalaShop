"""4.94 : Règne Delta sort de l'attente (source provisoire pika-collect retirée).
Appareil pas encore basculé : nettoyage unique du cache (pika + échecs TCGdex me06),
puis images TCGdex seulement. Appareil déjà basculé : rien n'est retiré.
python3 test/t_me6_final.py"""
import json, re, os, threading, http.server, functools
from urllib.parse import urlparse, unquote_plus
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lots=json.load(open(ROOT+'/test/lots_2026-11-07.json',encoding='utf-8'))['lots']
stk=json.load(open(ROOT+'/test/stock_2026-11-07.json',encoding='utf-8'))
F={f['id']:f for f in stk['fichiers']}
F['lotsC']={'name':'pks_cindy.json','modifiedTime':'2026-11-07T14:05:00.000Z','data':{'v':'4.93','who':'cindy','count':len(lots),'lots':lots}}
SYM=re.search(r"CACHE_SYM = '([^']+)'",open(ROOT+'/sw.js').read()).group(1)
PNG=open(ROOT+'/icons/'+sorted(os.listdir(ROOT+'/icons'))[0],'rb').read()
REQ=[]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8777),functools.partial(H,directory=ROOT))
threading.Thread(target=srv.serve_forever,daemon=True).start()
def drive(route):
    r=route.request; u=urlparse(r.url)
    if r.method!='GET': return route.fulfill(status=200,content_type='application/json',body='{"id":"x"}')
    m=re.search(r'/files/([^/?]+)$',u.path)
    if m and 'alt=media' in u.query:
        f=F.get(m.group(1)); return route.fulfill(status=200 if f else 404,content_type='application/json',body=json.dumps(f['data']) if f else '')
    q=re.search(r"q=([^&]*)",u.query); qq=unquote_plus(q.group(1)) if q else ''
    c=re.search(r"name contains '([^']*)'",qq); e=re.search(r"name = '([^']*)'",qq)
    out=[{'id':k,'name':f['name'],'modifiedTime':f['modifiedTime']} for k,f in F.items() if (c and c.group(1) in f['name']) or (e and e.group(1)==f['name'])]
    return route.fulfill(status=200,content_type='application/json',body=json.dumps({'files':out}))
def img(route):
    u=route.request.url
    if 'me06' in u or 'pika' in u: REQ.append(u)
    return route.fulfill(status=200,content_type='image/png',body=PNG)
REMPLIR="""Promise.all([caches.open('pokoalashop-img2').then(c=>Promise.all([
  c.put('https://pika-collect.fr/img/card-images/me06/001-480.webp',new Response('x')),
  c.put('https://assets.tcgdex.net/fr/me/me06/001/low.webp',new Response('404')),
  c.put('https://assets.tcgdex.net/fr/me/me05/001/low.webp',new Response('ok'))])),
  caches.open(%r).then(c=>c.put('https://assets.tcgdex.net/univ/me/me06/symbol.webp',new Response('404')))])"""%SYM
LIRE="Promise.all(['pokoalashop-img2',%r].map(n=>caches.open(n).then(c=>c.keys()))).then(a=>[].concat(...a).map(r=>r.url).sort())"%SYM
with sync_playwright() as p:
    b=p.chromium.launch()
    for nom,tcgok in [('pas encore basculé',None),('déjà basculé','{"me6":"2026-11-27T08:00:00Z"}')]:
        REQ.clear()
        ctx=b.new_context(viewport={'width':1100,'height':860},service_workers='block')
        ctx.route(re.compile(r'https://(?!127).*'),lambda r:r.fulfill(status=404,body=''))
        ctx.route('**/www.googleapis.com/**',drive)
        ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
        for h in ['assets.tcgdex.net','pika-collect.fr','images.pokemontcg.io']: ctx.route('**/%s/**'%h,img)
        init="localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');localStorage.setItem('pks_tcgchk',String(Date.now()));"
        if tcgok: init+="localStorage.setItem('pks_tcgok',%r);"%tcgok
        ctx.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i','1');"+init+"}")
        pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
        pg.goto('http://127.0.0.1:8777/index.html'); pg.wait_for_timeout(300)
        pg.evaluate(REMPLIR)                   # cache tel qu'il pouvait etre avant la mise a jour
        pg.wait_for_timeout(8000)
        print('[%s] tcgok : %s'%(nom,pg.evaluate("localStorage.getItem('pks_tcgok')")))
        print('   cache après démarrage :',pg.evaluate(LIRE))
        REQ.clear()
        pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1200)
        pg.click('.stkSet[data-stkset="me6"]'); pg.wait_for_timeout(2500)
        print('   images me06 demandées : TCGdex %d | pika-collect %d'%(sum('assets.tcgdex.net/fr/me/me06/' in u for u in REQ),sum('pika' in u for u in REQ)))
        pg.locator('[data-stkid]').first.click(); pg.wait_for_timeout(1200)
        print('   fiche : image',pg.eval_on_selector('#sheet .shImg','i=>i.currentSrc') if pg.query_selector('#sheet .shImg') else 'aucune')
        print('   erreurs JS :',[e for e in errs if 'google is not defined' not in e])
        ctx.close()
    b.close()
srv.shutdown()
