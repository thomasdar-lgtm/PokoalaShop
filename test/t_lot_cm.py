"""5.03 : boutons Cardmarket de chaque carte d'un lot : fiche d'un lot vendu (Historique) et « Cartes du lot » d'un lot en vitrine.
(en-tête repris de t_cm_lien.py : 5.00 : bouton Cardmarket de la grille d'extension -> page exacte (idProduct TCGdex).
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
srv=http.server.ThreadingHTTPServer(('127.0.0.1',8784),functools.partial(H,directory=ROOT))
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
    ctx.route('**/www.cardmarket.com/**',lambda r:r.fulfill(status=200,content_type='text/html',body='<p>cm</p>'))
    ctx.route('**/www.googleapis.com/**',drive)
    ctx.route('**/accounts.google.com/**',lambda r:r.fulfill(status=200,body=''))
    ctx.add_init_script("localStorage.setItem('pks_tk',JSON.stringify({t:'TOK',e:Date.now()+3600e3}));localStorage.setItem('pks_who','cindy');localStorage.setItem('pks_dev','mvdtytc1vf7kr7');localStorage.setItem('pks_devnom','Oppo');localStorage.setItem('pks_devok','mvdtytc1vf7kr7');")
    pg=ctx.new_page(); errs=[]; pg.on('pageerror',lambda e:errs.append(str(e)))
    pg.goto('http://127.0.0.1:8784/index.html'); pg.wait_for_timeout(7000)
    pg.click('.nv[data-t="histo"]'); pg.wait_for_timeout(1500)
    g=pg.evaluate("(function(){var g=histoGroups();for(var i=0;i<g.length;i++)for(var j=0;j<g[i].items.length;j++){var l=g[i].items[j];if(l.cards&&Object.keys(l.cards).length>2)return [g[i].key,l.id];}return null})()")
    pg.locator('[data-histo="%s"]'%g[0]).first.click(); pg.wait_for_timeout(800)
    pg.locator('[data-hview="%s"] .hvMain'%g[1]).first.click(); pg.wait_for_timeout(3000)
    n=pg.locator('#roCards .cmR').count(); print('fiche du lot',g[1],':',n,'boutons Cardmarket pour',pg.locator('#roCards .roC').count(),'lignes')
    for k in range(min(3,n)):
        btn=pg.locator('#roCards .cmR').nth(k)
        nom=btn.evaluate("x=>x.closest('.roC').querySelector('b').textContent+' '+x.closest('.roC').querySelector('.cote').textContent")
        with ctx.expect_page(timeout=15000) as np: btn.click()
        print('  ',nom,'→',np.value.url); np.value.close()
    print('   fiche toujours ouverte :',pg.locator('#roCards').count()==1)
    pg.screenshot(path='/tmp/lot_cm.png')
    pg.click('#rox'); pg.wait_for_timeout(500)
    pg.click('.nv[data-t="vitrine"]'); pg.wait_for_timeout(1200)
    pg.locator('[data-pk="mskl4ab8v7lw"]').click(); pg.wait_for_timeout(3000)
    n=pg.locator('#pk_res .cmS').count(); print('Cartes du lot (vitrine) :',n,'boutons pour',pg.locator('#pk_res .pkR').count(),'lignes')
    btn=pg.locator('#pk_res .cmS').first
    nom=btn.evaluate("x=>x.closest('.pkR').querySelector('.pkT b').textContent+' '+x.closest('.pkR').querySelector('.cote').textContent")
    q0=pg.inner_text('#pk_res .pkQ')
    with ctx.expect_page(timeout=15000) as np: btn.click()
    print('  ',nom,'→',np.value.url); np.value.close()
    print('   quantité inchangée :',pg.inner_text('#pk_res .pkQ')==q0)
    pg.screenshot(path='/tmp/pick_cm.png')
    print('erreurs JS :',[e for e in errs if 'google is not defined' not in e])
    b.close()
srv.shutdown()
