"""4.91 / 4.95 : Collection McDonald's 2026 (mcd26, M26) ajoutée à la main.
Recherche Stock (nom FR, nom EN, code), grille de l'extension, variantes,
aucune demande d'image vouée à l'échec, « Cartes du lot ». python3 test/t_mcd26.py"""
import json, re, os, threading, http.server, functools
from urllib.parse import urlparse, unquote_plus
from playwright.sync_api import sync_playwright
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
lots=json.load(open(ROOT+'/test/lots_2026-11-07.json',encoding='utf-8'))['lots']
stk=json.load(open(ROOT+'/test/stock_2026-11-07.json',encoding='utf-8'))
F={f['id']:f for f in stk['fichiers']}
F['lotsC']={'name':'pks_cindy.json','modifiedTime':'2026-11-07T14:05:00.000Z','data':{'v':'4.90','who':'cindy','count':len(lots),'lots':lots}}
IMG=[]
class H(http.server.SimpleHTTPRequestHandler):
    def log_message(self,*a): pass
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8775),functools.partial(H,directory=ROOT))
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
def autre(r):
    if 'mcd26' in r.request.url or '/mc/' in r.request.url: IMG.append(r.request.url)
    return r.fulfill(status=404,body='')
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,service_workers='block')
    ctx.route(re.compile(r'https://(?!127).*'),autre)
    ctx.route('**/pokecardex-scans.b-cdn.net/**',lambda r:(IMG.append(r.request.url),r.continue_()))   # 4.95 : vrai serveur
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8775/index.html'); pg.wait_for_timeout(7000)
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1500)
    # 4.92 : rangee avec les autres collections McDonald's (titre de serie puis extensions)
    ordre=pg.evaluate("""(function(){var o=[];document.querySelectorAll('#view .stkSerie, #view .stkSet[data-stkset]').forEach(function(x){
      o.push(x.hasAttribute('data-stkset')?x.getAttribute('data-stkset'):'['+x.textContent.trim()+']');});return o;})()""")
    j=[k for k,v in enumerate(ordre) if v.startswith('[McDonald')]
    print('titres « McDonald\'s » :',len(j),'| suite :',ordre[j[0]:j[0]+4] if j else ordre[:8])
    print('extension en tête de liste :',pg.eval_on_selector_all('.stkSet[data-stkset]','e=>e.slice(0,2).map(x=>x.getAttribute("data-stkset")+" "+x.textContent.replace(/\\s+/g," ").trim().slice(0,60))'))
    for saisie in ['Mimiqui','Mimikyu','Superdofin m26','ronflex m26']:
        pg.fill('#q',''); pg.locator('#q').press_sequentially(saisie,delay=40); pg.wait_for_timeout(1500)
        ids=pg.eval_on_selector_all('[data-stkid]','e=>e.map(x=>x.getAttribute("data-stkid"))')
        print('« %s » → %d résultats, dont M26 : %s'%(saisie,len(ids),[i for i in ids if i.startswith('mcd26')]))
    pg.fill('#q',''); pg.click('#qClr') if pg.is_visible('#qClr') else None; pg.wait_for_timeout(600)
    pg.click('.stkSet[data-stkset="mcd26"]'); pg.wait_for_timeout(1500)
    ids=pg.eval_on_selector_all('[data-stkid]','e=>e.map(x=>x.getAttribute("data-stkid"))')
    print('grille M26 :',len(ids),'cartes',ids[:3],'…')
    pg.wait_for_timeout(2500)
    vig=pg.evaluate("""(function(){var a=[].slice.call(document.querySelectorAll('[data-stkid^="mcd26-"] img'));
      return [a.length,a.filter(function(i){return i.complete&&i.naturalWidth>0}).length,a[0]?a[0].naturalWidth+'x'+a[0].naturalHeight:'',a[0]?a[0].currentSrc:''];})()""")
    print('  vignettes : %d images, %d affichées, %s, %s'%tuple(vig))
    for cid in ['mcd26-1','mcd26-5']:
        pg.locator('[data-stkid="%s"]'%cid).first.click(); pg.wait_for_timeout(900)
        print('  fiche %s : %s | variantes : %s'%(cid,pg.inner_text('#sheet .shHd2').replace('\n',' '),sorted(set(pg.eval_on_selector_all('#sheet [data-stkd]','e=>e.map(x=>x.getAttribute("data-stkd").split("|")[1])')))))
        pg.wait_for_function("(function(){var i=document.querySelector('#sheet .shImg');return i&&i.complete&&i.naturalWidth>0})()",timeout=20000)
        print('    image de la fiche :',pg.eval_on_selector('#sheet .shImg','i=>i.naturalWidth+"x"+i.naturalHeight+" "+i.currentSrc'))
        pg.click('#shBack'); pg.wait_for_timeout(500)
    autres=[u for u in IMG if 'pokecardex-scans' not in u]
    print('demandes d\'images M26 : Pokécardex %d | autres sources %s'%(len(IMG)-len(autres),autres))
    print('erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
