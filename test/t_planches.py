"""4.96 : planches photos des cartes en stock (Stock › recherche › « Photos pour Vinted »).
Vrais clics, vraies images (TCGdex, Pokécardex, pokemontcg.io), service worker ACTIF :
les vignettes mettent d'abord les images en cache (réponses opaques), puis les planches
doivent quand même se lire en CORS. python3 test/t_planches.py [recherche]"""
import json, re, os, sys, threading, http.server, functools
from urllib.parse import urlparse, unquote_plus
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Q=sys.argv[1] if len(sys.argv)>1 else 'Pikachu'
lots=json.load(open(ROOT+'/test/lots_2026-11-07.json',encoding='utf-8'))['lots']
stk=json.load(open(ROOT+'/test/stock_2026-11-07.json',encoding='utf-8'))
F={f['id']:f for f in stk['fichiers']}
F['lotsC']={'name':'pks_cindy.json','modifiedTime':'2026-11-07T14:05:00.000Z','data':{'v':'4.90','who':'cindy','count':len(lots),'lots':lots}}
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8776),functools.partial(H,directory=ROOT))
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
REEL=('assets.tcgdex.net','api.tcgdex.net','pokecardex-scans.b-cdn.net','images.pokemontcg.io','assets.pokemon.com')
def autre(r):
    h=urlparse(r.request.url).hostname or ''
    if h in REEL: return r.continue_()
    return r.fulfill(status=404,body='')
def tailles(pg):
    return pg.evaluate("""Promise.all(plcBlobs.map(function(b){return createImageBitmap(b).then(function(i){return i.width+'x'+i.height+' '+Math.round(b.size/1024)+' Ko'})}))""")
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,accept_downloads=True)
    ctx.route(re.compile(r'https://(?!127).*'),autre)
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');localStorage.setItem('pks_devok','mvdtytc1vf7kr7');")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8776/index.html'); pg.wait_for_timeout(3000)
    pg.reload(); pg.wait_for_timeout(6000)   # 2e chargement : le service worker controle la page
    print('service worker actif :',pg.evaluate('!!navigator.serviceWorker.controller'))
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1500)
    pg.locator('#q').press_sequentially(Q,delay=40); pg.wait_for_timeout(2500)
    pg.wait_for_timeout(4000)  # vignettes chargees (et mises en cache, opaques)
    btn=pg.locator('[data-plcopen]')
    print('bouton :',btn.inner_text().replace('\n',' · ') if btn.count() else 'ABSENT')
    btn.click(); pg.wait_for_timeout(1200)
    n=pg.locator('#sheet .plcI').count(); on=pg.locator('#sheet .plcI.on').count()
    print('fiche : %d cartes, %d cochées · bouton « %s »'%(n,on,pg.inner_text('#plc_go')))
    print('bandeaux (5 premiers) :',pg.eval_on_selector_all('#sheet .plcI small','e=>e.slice(0,5).map(x=>x.textContent)'))
    pg.click('#plc_none'); print('après Tout décocher :',pg.locator('#sheet .plcI.on').count(),'| bouton désactivé :',pg.is_disabled('#plc_go'))
    pg.click('#plc_all'); print('après Tout cocher :',pg.locator('#sheet .plcI.on').count())
    # cas 1 : 4 cartes -> une planche
    pg.click('#plc_none')
    for k in range(min(4,n)): pg.locator('#sheet .plcI').nth(k).click()
    print('sélection de 4 :',pg.inner_text('#plc_go'))
    pg.click('#plc_go'); pg.wait_for_selector('#plc_dl',timeout=90000)
    print('  résultat :',pg.inner_text('#plc_z .shS'),'|',tailles(pg),'| avertissement :',pg.locator('#plc_z .stkWarn').all_inner_texts())
    print('  bouton Partager :',pg.locator('#plc_sh').count(),'(Chromium de test sans partage de fichiers)')
    with pg.expect_download() as d: pg.click('#plc_dl')
    fn=ROOT+'/test/_planche_test.jpg'; d.value.save_as(fn); print('  téléchargé :',d.value.suggested_filename,os.path.getsize(fn)//1024,'Ko')
    # cas 2 : tout -> planches de 9
    pg.click('#plc_back'); pg.click('#plc_all'); pg.click('#plc_go'); pg.wait_for_selector('#plc_dl',timeout=180000)
    print('tout coché :',pg.inner_text('#plc_z .shS'),'|',tailles(pg),'| avertissement :',pg.locator('#plc_z .stkWarn').all_inner_texts())
    pg.screenshot(path=ROOT+'/test/_planches_fiche.png')
    print('cartes sans image :',pg.evaluate("""(async function(){var r=[];for(var i=0;i<stkPlcListe.length;i++){var c=stkPlcListe[i];var b=await plcImage(c);
      if(!b) r.push(c.i+' '+c.n+' sources='+JSON.stringify(cardSrcs(c,true)));}return r;})()"""))
    print('erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
