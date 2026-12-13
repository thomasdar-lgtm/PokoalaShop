"""4.98 : cote Cardmarket (TCGdex). Fiche carte du Stock, Cartes du lot, fiche du lot vendu, scan du stock.
Vraie API TCGdex, vrais clics. python3 test/t_cote.py
(ancien en-tête : 4.96 : planches photos des cartes en stock (Stock › recherche › « Photos pour Vinted »).
Vrais clics, vraies images (TCGdex, Pokécardex, pokemontcg.io), service worker ACTIF :
les vignettes mettent d'abord les images en cache (réponses opaques), puis les planches
doivent quand même se lire en CORS. python3 test/t_planches.py [recherche]"""
import json, re, os, sys, time, threading, http.server, functools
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
REEL=('assets.tcgdex.net','api.tcgdex.net','api.tcgdex.net','pokecardex-scans.b-cdn.net','images.pokemontcg.io','assets.pokemon.com')
def autre(r):
    h=urlparse(r.request.url).hostname or ''
    if h in REEL: return r.continue_()
    return r.fulfill(status=404,body='')
API=[]
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,service_workers='block')
    # SW bloqué : les images opaques mises en cache comptent ~7 Mo chacune et épuisent le petit quota d'un contexte de test
    ctx.route(re.compile(r'https://(?!127).*'),autre)
    ctx.route('**/api.tcgdex.net/v2/en/cards/**',lambda r:(API.append(r.request.url),r.continue_()))
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');localStorage.setItem('pks_devok','mvdtytc1vf7kr7');")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8777/index.html'); pg.wait_for_timeout(7000)
    # 1. fiche carte du Stock
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1200)
    pg.locator('#q').press_sequentially('Dracaufeu',delay=40); pg.wait_for_timeout(3000)
    pg.locator('.stkRow[data-stkid]').first.click(); pg.wait_for_timeout(500)
    pg.wait_for_function("!document.querySelector('#shCote .cote') || ![].some.call(document.querySelectorAll('#shCote .cote'),function(x){return x.textContent==='…'})",timeout=30000)
    pg.wait_for_timeout(500); pg.screenshot(path=ROOT+'/test/_cote_entete1.png')
    print('1. fiche',pg.inner_text('#sheet .shTi b'),'→',pg.inner_text('#shCote').replace('\n',' | '))
    pg.click('#shBack'); pg.wait_for_timeout(500)
    # 1b. carte mal rattachee par TCGdex (Coiffeton commune sv8-50 a 17 EUR) : marquee « ? »
    pg.fill('#q',''); pg.locator('#q').press_sequentially('Coiffeton',delay=40); pg.wait_for_timeout(3000)
    pg.locator('.stkRow[data-stkid="sv8-50"]').first.click(); pg.wait_for_timeout(500)
    pg.wait_for_function("![].some.call(document.querySelectorAll('#shCote .cote'),function(x){return x.textContent==='…'})",timeout=30000)
    pg.wait_for_timeout(500)
    print('1b. fiche Coiffeton sv8-50 →',pg.inner_text('#shCote').replace('\n',' | '),'| lien :',pg.get_attribute('#shCote .cmBtn','href'),'| info-bulle :',pg.get_attribute('#shCote .cote.dt','title'))
    pg.screenshot(path=ROOT+'/test/_cote_entete.png')
    pg.click('#shBack'); pg.wait_for_timeout(500)
    pg.fill('#q',''); pg.wait_for_timeout(300)
    # 2. Cartes du lot (lot en vitrine avec cartes)
    pg.click('.nv[data-t="vitrine"]'); pg.wait_for_timeout(1200)
    pg.locator('[data-pk="mskl4ab8v7lw"]').click(); pg.wait_for_timeout(2000)
    pg.wait_for_function("![].some.call(document.querySelectorAll('#pk_res .cote'),function(x){return x.textContent==='…'})",timeout=60000)
    rows=pg.eval_on_selector_all('#pk_res .pkR','e=>e.map(x=>x.querySelector(".pkT b").textContent+" | "+x.querySelector(".pkD").textContent)')
    print('2. Cartes du lot :',len(rows),'lignes'); [print('   ',r) for r in rows[:6]]
    print('   pastilles ≥ 0,50 € :',pg.locator('#pk_res .cote.haut').count(),'| « cote ? » :',pg.locator('#pk_res .cote.inc').count())
    n0=len(API); pg.locator('#pk_res [data-pick$="|1"]:not([disabled])').first.click(); pg.wait_for_timeout(800)
    print('   après un + : nouvelles demandes API =',len(API)-n0,'(cache)')
    pg.locator('#pk_res [data-pick$="|-1"]:not([disabled])').first.click(); pg.wait_for_timeout(800)
    pg.click('#k_pk'); pg.wait_for_timeout(800)
    if pg.locator('#sheet').is_visible(): pg.keyboard.press('Escape')
    pg.evaluate("closeSheet()"); pg.wait_for_timeout(500)
    # 3. fiche d'un lot vendu avec cartes (Historique)
    pg.click('.nv[data-t="histo"]'); pg.wait_for_timeout(1500)
    g=pg.evaluate("(function(){var g=histoGroups();for(var i=0;i<g.length;i++)for(var j=0;j<g[i].items.length;j++){var l=g[i].items[j];if(l.cards&&Object.keys(l.cards).length>2)return [g[i].key,l.id];}return null})()")
    pg.locator('[data-histo="%s"]'%g[0]).first.click(); pg.wait_for_timeout(800)
    lid=g[1]; pg.locator('[data-hview="%s"] .hvMain'%lid).first.click(); pg.wait_for_timeout(1500)
    pg.wait_for_function("(function(){var t=document.getElementById('roCote');return t&&t.textContent.indexOf('lecture')<0})()",timeout=60000)
    print('3. fiche du lot',lid,':',pg.inner_text('#roCote'),'|',pg.eval_on_selector_all('#roCards .roC','e=>e.slice(0,4).map(x=>x.querySelector("b").textContent+" "+x.querySelector(".rx").textContent+" "+x.querySelector(".cote").textContent)'))
    pg.click('#rox'); pg.wait_for_timeout(500)
    # 4. scan complet du stock
    pg.click('#btnAcc'); pg.wait_for_timeout(800)
    pg.click('#a_cote'); t0=time.time()
    pg.wait_for_selector('#cs_ok',timeout=900000)
    print('4. scan :',round(time.time()-t0),'s |',pg.inner_text('#cs_z .shS'))
    print('   5 premières :',pg.eval_on_selector_all('#cs_z .roC','e=>e.slice(0,5).map(x=>x.querySelector("b").textContent+" — "+x.querySelector("small").textContent+" — "+x.querySelector(".cote").textContent)'))
    pg.wait_for_timeout(5000)
    print('   en cache IndexedDB (5 s après) :',pg.evaluate("coteDb().then(function(db){return new Promise(function(ok){var q=db.transaction('c').objectStore('c').count();q.onsuccess=function(){ok(q.result)}})})"))
    pg.click('#cs_ok'); pg.wait_for_timeout(400)
    # 5. arrêt d'un scan (cache vide)
    pg.evaluate("for(var k in cotes) cotes[k].t = 0;"); pg.click('#btnAcc'); pg.wait_for_timeout(600); pg.click('#a_cote')
    pg.wait_for_selector('#cs_stop',timeout=60000); pg.wait_for_timeout(1500); pg.click('#cs_stop'); pg.wait_for_selector('#cs_ok',timeout=60000)
    print('5. arrêt :',pg.inner_text('#cs_z .shS'))
    # 6. hors ligne avec une cote périmée : la dernière cote connue reste, avec sa date
    pg.click('#cs_ok'); pg.wait_for_timeout(400)
    pg.evaluate("for(var k in cotes) cotes[k].t = 0;")
    ctx.unroute('**/api.tcgdex.net/v2/en/cards/**'); ctx.route('**/api.tcgdex.net/v2/en/cards/**',lambda r:r.abort())
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1200)
    pg.fill('#q',''); pg.locator('#q').press_sequentially('Dracaufeu',delay=40); pg.wait_for_timeout(2500)
    pg.locator('.stkRow[data-stkid]').first.click(); pg.wait_for_timeout(3000)
    print('6. hors ligne :',pg.inner_text('#shCote').replace('\n',' | '))
    print('demandes API au total :',len(API),'| erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
