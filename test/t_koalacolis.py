"""4.97 : bouton « Suivre le colis dans Koalacolis » sur un lot vendu (pas en main propre).
Vrais clics sur les vraies données (export du 07/11). python3 test/t_koalacolis.py"""
import json, re, os, threading, http.server, functools
from urllib.parse import urlparse, unquote_plus, unquote
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lots=json.load(open(ROOT+'/test/lots_2026-11-07.json',encoding='utf-8'))['lots']
stk=json.load(open(ROOT+'/test/stock_2026-11-07.json',encoding='utf-8'))
vendus=[l for l in lots if l['st'] in ('vendu','expedie')]
mp=dict(vendus[1]); mp['cv']='mp'
lots=[mp if l['id']==mp['id'] else l for l in lots]
F={f['id']:f for f in stk['fichiers']}
F['lotsC']={'name':'pks_cindy.json','modifiedTime':'2026-11-07T14:05:00.000Z','data':{'v':'4.89','who':'cindy','count':len(lots),'lots':lots}}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8774),functools.partial(H,directory=ROOT))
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
ok=True
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':1100,'height':860},service_workers='block')
    ctx.route(re.compile(r'https://(?!127).*'),lambda r:r.fulfill(status=404,body=''))
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("if(!sessionStorage.getItem('i')){sessionStorage.setItem('i','1');localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');}")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)) if 'google is not defined' not in str(e) else None)  # script Google bloqué dans le test
    pg.goto('http://127.0.0.1:8774/index.html'); pg.wait_for_timeout(7000)
    print('version :',pg.evaluate('APP_VERSION'))
    # 1. lot vendu sur Vinted : ouverture par l'historique (vrais clics)
    pg.click('.nv[data-t="histo"]'); pg.wait_for_timeout(1000)
    v=vendus[0]
    pg.evaluate("sheetView(%r)"%v['id']); pg.wait_for_selector('.sheet .shT')
    a=pg.locator('#roColis')
    print('1. lot vendu (Vinted) :',a.count(),'bouton | texte :',a.inner_text() if a.count() else '-')
    href=a.get_attribute('href') if a.count() else ''
    nom=unquote(re.search(r'nom=([^#]*)',href).group(1)) if href else ''
    print('   lien :',href[:60],'… | nom transmis :',nom)
    ok&= a.count()==1 and href.startswith('intent://ajout?envoi=1&nom=') and 'package=com.koala.colis' in href and nom.startswith(pg.evaluate("lotTitle(lots.filter(function(x){return x.id===%r})[0])"%v['id']))
    pg.screenshot(path='/tmp/koalacolis_pks.png')
    pg.click('#rox'); pg.wait_for_timeout(400)
    # 2. lot vendu en main propre : pas de bouton
    pg.evaluate("sheetView(%r)"%mp['id']); pg.wait_for_selector('.sheet .shT')
    n=pg.locator('#roColis').count(); print('2. lot en main propre : boutons =',n); ok&= n==0
    pg.click('#rox'); pg.wait_for_timeout(400)
    # 3. lot en vitrine : pas de bouton
    vit=[l for l in lots if l['st']=='vitrine'][0]
    pg.evaluate("sheetView(%r)"%vit['id']); pg.wait_for_selector('.sheet .shT')
    n=pg.locator('#roColis').count(); print('3. lot en vitrine : boutons =',n); ok&= n==0
    print('erreurs JS :',errs); ok&= not errs
print('RÉSULTAT :','OK' if ok else 'ÉCHEC')
