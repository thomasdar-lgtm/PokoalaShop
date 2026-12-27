"""5.06 : fiche carte — une seule liste des 6 variantes, le nom sert d'interrupteur.
Variante inactive : quantités masquées, rien d'effacé ; une variante avec exemplaires ne se désactive pas.
(en-tête repris de t_cote_doute.py : 5.04 : cote incohérente (contrôle TCGplayer) = « ? » sans chiffre, hors total, en fin de scan.
Chochodile sv8-29 (TCGdex 9,19 EUR, Cardmarket 0,03 EUR le 16/12) et Coiffeton sv8-50.
(en-tête repris de t_cote_vignettes.py : 5.02 : cote sur les vignettes de la grille d'extension et dans les résultats de recherche du Stock.
Lecture paresseuse (vignettes visibles). (en-tête repris de t_cm_lien.py : 5.00 : bouton Cardmarket de la grille d'extension -> page exacte (idProduct TCGdex).
(en-tête repris de t_cote.py : 4.98 : cote Cardmarket (TCGdex). Fiche carte du Stock, Cartes du lot, fiche du lot vendu, scan du stock.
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
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8787),functools.partial(H,directory=ROOT))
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
with sync_playwright() as p:
    b=p.chromium.launch(); ctx=b.new_context(viewport={'width':412,'height':860},is_mobile=True,has_touch=True,service_workers='block')
    ctx.route(re.compile(r'https://(?!127).*'),autre)
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');localStorage.setItem('pks_devok','mvdtytc1vf7kr7');")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8787/index.html'); pg.wait_for_timeout(7000)
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1200)
    pg.locator('#q').press_sequentially('Chochodile',delay=40); pg.wait_for_timeout(3000)
    pg.locator('.stkRow[data-stkid]').first.click(); pg.wait_for_timeout(1500)
    def etat():
        return pg.eval_on_selector_all('#sheet .shVr','e=>e.map(r=>r.querySelector(".shVrT").textContent+(r.classList.contains("off")?" (inactive)":" ["+[].map.call(r.querySelectorAll(".qv"),q=>q.textContent).join(" ")+"]"))')
    cid=pg.evaluate("document.querySelector('#sheet [data-stkvt]').getAttribute('data-stkvt').split('|')[0]")
    print('carte',cid,'| lignes :',etat())
    print('   ancienne section « Versions » :',pg.locator('#sheet .addTit').count(),'| défilement de la fiche :',pg.evaluate("(function(){var s=document.querySelector('#sheet .sheet')||document.querySelector('.sheet');return s.scrollHeight+' / '+s.clientHeight})()"))
    pg.screenshot(path='/tmp/var1.png')
    pg.click('#sheet [data-stkvt="%s|r"]'%cid); pg.wait_for_timeout(600); print('après Rev :',etat())
    pg.click('#sheet [data-stkvt="%s|r"]'%cid); pg.wait_for_timeout(600); print('Rev de nouveau :',etat())
    actifs=pg.eval_on_selector_all('#sheet .shVr:not(.off) [data-stkvt]','e=>e.map(x=>x.getAttribute("data-stkvt"))')
    avecq=[a for a in actifs if pg.evaluate("stkVarQ('%s','%s')"%tuple(a.split('|')))]
    if avecq:
        pg.click('#sheet [data-stkvt="%s"]'%avecq[0]); pg.wait_for_timeout(500)
        print('appui sur',avecq[0],'(avec exemplaires) :',etat(),'| message :',pg.evaluate("(document.getElementById('toast')||{}).textContent"))
    print('erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
