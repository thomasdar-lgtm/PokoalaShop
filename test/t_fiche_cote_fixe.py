"""5.07 : l'en-tête de la fiche carte (cote) ne change pas de hauteur : ni à la lecture de la cote, ni en activant Holo/Reverse.
(en-tête repris de t_fiche_variantes.py : 5.06 : fiche carte — une seule liste des 6 variantes, le nom sert d'interrupteur.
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
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8788),functools.partial(H,directory=ROOT))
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
    pg.goto('http://127.0.0.1:8788/index.html'); pg.wait_for_timeout(7000)
    pg.click('.nv[data-t="stock"]'); pg.wait_for_timeout(1200)
    pg.locator('#q').press_sequentially('Chochodile',delay=40); pg.wait_for_timeout(3000)
    def mes(t):
        r=pg.evaluate("(function(){var i=document.querySelector('#sheet .shImg'),h=document.querySelector('#sheet .shHd2');return [Math.round(i.getBoundingClientRect().top),Math.round(h.getBoundingClientRect().height),document.getElementById('shCote').innerText.replace(/\\n/g,' | ')]})()")
        print('  %-28s image à %d px, en-tête %d px  [%s]'%(t,r[0],r[1],r[2])); return r[0]
    pg.evaluate("cotes={}; coteDb().then(function(db){db.transaction('c','readwrite').objectStore('c').clear()})"); pg.wait_for_timeout(300)
    pg.locator('.stkRow[data-stkid="sv8-29"]').first.click(); pg.wait_for_timeout(450)
    a=mes('ouverture (cote en lecture)'); pg.wait_for_timeout(3000)
    b1=mes('cote lue')
    pg.click('#sheet [data-stkvt="sv8-29|h"]'); pg.wait_for_timeout(700); c1=mes('Holo activé')
    pg.click('#sheet [data-stkvt="sv8-29|h"]'); pg.wait_for_timeout(700); d1=mes('Holo désactivé')
    pg.click('#sheet [data-stkvt="sv8-29|r"]'); pg.wait_for_timeout(700); e1=mes('Reverse (avec exemplaires ?)')
    print('décalage maximal :',max(a,b1,c1,d1,e1)-min(a,b1,c1,d1,e1),'px')
    print('erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
