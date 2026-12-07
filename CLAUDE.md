# PoKoalaShop — brief de reprise (v4.97, 07/12/2026)

> Fichier chargé automatiquement à chaque session. **À mettre à jour à chaque version** (repères, constantes, en attente), dans le même commit que `index.html`.

## 1. Contexte
- PWA de gestion des lots Pokémon TCG vendus sur Vinted (Thomas + Cindy) + module Stock (inventaire des cartes).
- Hébergée sur GitHub Pages, données synchronisées sur Google Drive (appDataFolder).
- Thomas n'a pas de bagage en code : Claude écrit tout le code **et gère les dépôts GitHub** (push direct).
- 3 appareils : **S25** (téléphone de Thomas), **tablette** (vue grand écran), **Oppo** (dédié à PoKoalaShop, outil de Cindy).
- Exigence n°1 : fiabilité des données. « Pas de pertes, pas de confusion, pas de mélanges, rien. Tout doit être propre. »

## 2. Règles de travail (impératives)
- Brièveté : pas d'explications superflues, seulement des livrables vérifiés.
- Un correctif à la fois, vérifié avant de passer au suivant.
- Toujours incrémenter la version ; `APP_VERSION` (index.html) = `CACHE_VERSION` (sw.js).
- index.html + sw.js livrés/poussés ensemble ; `node --check` sur le JS avant chaque livraison.
- Fichiers de données d'abord, index.html en dernier.
- Nouvelle fonctionnalité : cadrer d'abord (questions → récap → attendre validation).
- Vérifier les collisions (ids, classes CSS, noms de fonctions) avant d'ajouter.
- Les tests suivent le vrai chemin de l'app (Playwright, vrais clics/saisies).
- Mesurer avant de diagnostiquer ; ne jamais corriger un problème local en changeant un mécanisme global.
- Reconnaître honnêtement les échecs.
- Mises à jour : jamais d'installation sans son accord (bannière « Installer »).

## 3. Dépôt et livraison
- Dépôt : `https://github.com/thomasdar-lgtm/PokoalaShop.git`, branche `main` (respecter cette casse).
- Contenu : `index.html` (~350 Ko, tout le code), `sw.js`, `manifest.json`, `icons/`, `pks_sets.json`, `pks_names.json`, `pks_familles.json`, `pks_especes.json`, `cards/<setId>.json` (≈205 fichiers).
- Méthode : cloner, travailler dans une copie, recopier dans le clone, puis commits séparés dans l'ordre :
  1. données (si besoin) ; 2. `sw.js` ; 3. `index.html`.
- Messages de commit en français, préfixés `vX.YZ : …`, terminés par les lignes d'attribution demandées par la session.
- Vérification après push : `git show origin/main:index.html | grep APP_VERSION` et idem `sw.js`.
- Accès réseau de l'environnement de dev (vérifié le 08/11) : GitHub, `api.tcgdex.net`, `assets.tcgdex.net`, `www.pokepedia.fr`, `api.pokemontcg.io`, `images.pokemontcg.io`, `pokeapi.co`, `assets.pokemon.com`, `pika-collect.fr`, `pokescam.com`. **Non joignable** : `www.pokemon.com`. `pokecardex-scans.b-cdn.net` (ajouté le 28/11 ; `www.pokecardex.com` joignable mais son API est derrière Cloudflare : ne pas contourner). WebFetch ne renvoie que des résumés : préférer `curl`.
- Données de test réelles et tests Playwright : dossier `test/` (voir `test/LISEZMOI.md`). Les noms d'acheteurs ne sont pas sensibles (accord de Thomas) : les exports peuvent être poussés.

## 4. Architecture générale
### Constantes clés
`APP_VERSION '4.97'` · `CARDS_VER '19'` · `SETS_VER '21'` · `FAM_VER '11'` · `ESP_VER '2'` · `PREFIX 'pks_'` · `SOLO 'cindy'` · `POLL_MS 45000` · `RELECT_MAX 10 min` · `BAK_KEEP 10`, `BAK_EVERY 6 h` · `TCGDEX 'https://api.tcgdex.net/v2/fr'`.
- Les fichiers de données sont chargés avec `?v=<VER>` : modifier un fichier de données ⇒ incrémenter la constante correspondante.

### Service worker (sw.js)
- `CACHE_NAME = 'pokoalashop-v' + CACHE_VERSION` (coquille), `CACHE_DATA` (données, non versionné), `CACHE_IMG = 'pokoalashop-img2'`, `CACHE_SYM` (symboles d'extension).
- **Pas de `skipWaiting` à l'installation** (depuis 4.71) : skipWaiting uniquement sur message `'skipWaiting'` envoyé par la page.

### Stockage local
- localStorage, préfixe `LS` = `pks_` : `who`, `tk` (jeton), `dev` (id appareil), `devnom` (nom appareil), `jal` (6 derniers démarrages), `autoN`, `mvp` (mouvements en attente), `mvmig`, `mvf`, `oldstk`, `xc`, `lastbak`, `tri`, `nvtri`, `filt`, `cols`, `group`, `invdir`, `sort`, `stkc`, + clés cache/pending des lots.
- IndexedDB `pokoalashop` (v1), store `ph` (photos).
- `stoProt()` demande `navigator.storage.persist` (activé sur le S25) ; `stoPetit()` mesure le localStorage (~0,9 Mo / 5 Mo). L'étape « migrer les copies locales vers IndexedDB » est reportée : à reprendre si on approche 3 Mo.

### Identité
- `pks_who` : thomas / cindy. Fichiers lots : `pks_thomas.json`, `pks_cindy.json` (`SOLO='cindy'` évite le double comptage).
- `DEV = devId()` : identifiant d'appareil pour les fichiers Stock et Journal ; nom lisible via `devNom()` (stocké dans les fichiers stock sous `nom`). Appareils nommés : Tablette, S25, Oppo (`mvdtytc1vf7kr7`). Plusieurs anciens identifiants sans nom : voir `test/LISEZMOI.md`.
- **Reprise d'identité (4.80)** : `idVerifier()` (appelé après la 1re lecture réussie du stock) — si l'appareil n'a aucune trace `pkstk*_<DEV>` sur Drive, aucune saisie en attente et `pks_devok ≠ DEV`, fenêtre « Quel appareil es-tu ? » (`sheetIdChoix`, noms des couches + dernière activité, « Nouvel appareil » pose `devok`). Confirmation si activité < 24 h (`ID_RECENT`). `idReprendre` relit la couche choisie, la pose dans le cache `stkc`, écrit `dev`/`devnom`/`devok`, puis recharge. Pas de bouton manuel (refusé par Thomas).
- **Nom dans Compte (4.81)** : `devZone(edit)` dans `#a_devz`, sous la ligne de connexion. Nom grisé en lecture seule + bouton « Modifier » (`#a_devmod`) ; champ `#f_devnom` + « Annuler » (`#a_devx`) / « Enregistrer » (`#a_devnom`) seulement en modification, ou directement si aucun nom.

## 5. Synchronisation des lots
- `listFiles()` : strict (une erreur Drive ≠ liste vide), paginé (pageSize 1000 + nextPageToken), filtre les noms commençant par `pks_`.
- Écritures en attente `pendLots` + relecture de confirmation `pendConfirm`.
- Interrogation légère : `sigFichiers(fs)` (signature `id@modifiedTime`), `lotsSig`/`lotsSigAt`. Lecture complète si la signature change, s'il y a des écritures en attente, ou au-delà de `RELECT_MAX`.
- Sauvegardes automatiques `bak_` (10 gardées, toutes les 6 h).

## 6. Stock
### Fichiers
- Un fichier par appareil : `pkstk_<DEV>.json` (`STK_MINE`). Fusion des couches de tous les appareils à l'affichage.
- `driveList(prefix)` → `driveListQ` : strict, paginé, avec modifiedTime, filtre par préfixe. Une lecture en échec lève une erreur ⇒ l'état précédent est conservé.
- Ancien fichier `pkstk.json` (`STK_LEGACY`) : recherche stricte ; `legacyVerifie` revérifie chaque session un « non » mémorisé.
- Mode léger : `stkSig`/`stkSigAt`, `stkFetch(leger)` appelé par `stkSync(force)`.
- `stkView()` = fonction centrale d'affichage du module.

### Journal des mouvements (depuis 4.52)
- Fichiers mensuels `pkstkmv_<dev>_<AAAA-MM>.json` ; marqueur de migration `pkstkmv_<dev>_fait.json` ; anciens fichiers `pkstkmv_<dev>.json` migrés vers des mois `legacy`.
- Dédoublonnage par clé `t|c|v|e|d` ; `mvFusionMois` relit → écrit → vérifie.
- Fonctions : `mvSave`, `mvMigrer`, `mvIndex`, `mvChargerMois`. L'état `mvJ` est libéré en quittant l'écran.
- UI : panneau de dates (mois → jours), rien n'est chargé avant le choix, recherche de carte sur toutes les dates, nom de l'appareil sur chaque ligne, tri via `mvMs`/`mvOrdre` (ne pas soustraire des chaînes ISO).

### Variantes et états
- Variantes `VAR_ORDRE` (n = Normale, holo, reverse, …) ; variantes rares `VAR_RARE {p: Pokéball, m: Master Ball, c: …}` avec teintes discrètes (brique, violet, or) : classes `.stkV.vp/.vm/.vc`, `.shVrN.vp…`.
- États `ETS` (NM, …).
- Holo/Normale : en activant Holo (via `data-stkvt`), Normale se décoche tout de suite s'il n'y a aucun exemplaire Normal. Décochage différé `autoN` (`autoNNote`, `autoNAppliquer`) appliqué au changement d'écran, d'onglet ou au passage en arrière-plan. Un choix manuel de Normale retire la carte d'`autoN`. Analyse en lecture seule : `sheetHoloDiag` (histogramme par semaine).

### Recherche Stock
- Index multi-extensions `pks_names.json`. Un code d'extension (ex. « DLR ») ne fait que restreindre une recherche par nom.
- Espèces `pks_especes.json` v2 : `e` = nom FR/EN normalisé → espèce FR normalisée, `o` = ordre d'évolution PokeAPI. Fonctions `espLoad`, `especeDe(nom)` (mot entier, préfixe « Primo »), `especesDe`, `especeBase`, `carteDuMembre(c, mn)`. Corrigé : « mélofée » ne remonte plus « méloco ».
- Pastilles famille : `famPastilles`, première pastille **Tous** (`STK_TOUS = '*'`), `stkFamNoms`, `famNomOk`. Tri `parNumero` : extension principale avant sous-extensions, puis `rangEvo` (Nidoran ♂ = 33,5), puis numéro. Limite 1500 résultats en « Tous », 400 sinon.
- Cellule stickers dans les résultats : `stkStickBase`, `stkStickCell`, `stkStickMaj`, `data-stkstq` (affiche aussi 0). `STICK_SEPARE`, `STICK_FUSION` (Nidoran).
- Champs de recherche (`champRecherche` : `#q`, `#stkq`, `.fxW`) : Entrée ferme le clavier, une nouvelle saisie remonte en haut (`hautResultats`), zone de toucher agrandie des boutons effacer (`::after` sur `.srch .clr`, `.fxW .fx`, `.stkSrch .sx`).

### « Jamais fait »
- Exclut les cartes non-Pokémon (dresseurs, énergies) ; les objets restent avec le Pokémon ; les noms à suffixe sont rattachés à la famille (`faitsFam`).

## 7. Autres fonctions
- **Cartes du lot par extension (4.89)** : dans `pickRender` (« Cartes du lot », champ `#f_pick`), `pickExtension(q)` reconnaît une extension tapée seule — nom complet ou code ≥ 3 lettres, normalisés — et `pickParExtension` liste tout son stock > 0 hors lot (Pokémon, dresseurs, énergies), trié par `pickTriExtension` (ordre du fichier `cards/`, puis variante `VAR_ORDRE`, puis état). Section « <nom> (<code>) — en stock (N) », max `PICK_MAX` = 400 avec message (affinage proposé « <code> pikachu », chemin nom + code de `stkParse`). Collisions avec un nom de carte (`mew` = code de 151, `arceus`, `tempete`, `detectivepikachu`) : résultats par nom d'abord, puis la section extension. `pickRows(keys, inLot, ordre)` : `ordre` vrai = pas de tri alphabétique. Test : `test/t_lot_extension.py`.
- **Canal de vente (4.90)** : champ de lot `cv` = `vt` Vinted Thomas / `vc` Vinted Cindy / `mp` Main propre (`CANAUX`, `canalDe(l)` : **absent = `vt`**, les ventes d'avant 4.90 ne sont pas réécrites). Choix obligatoire à la vente (`sheetSell` `#f_cv`, `sheetMultiSell` `#ms_cv`, sélecteur `canalChoix`/`canalLier`/`canalLu`), présélection du dernier canal (`pks_cvlast`) ; libellé « Acheteur » sans « pseudo Vinted » en main propre (`achLbl`). `sheetEdit` : `#f_cvz` visible si vendu, `cv` écrit **seulement s'il change**. Historique : `canalBarre()` (filtre `data-cvf` mémorisé `pks_cvf` + totaux par canal sur toutes les ventes), étiquette `canalTag` (`.cvTag.cv_vt/vc/mp`) dans les lignes et `sheetView` ; export CSV : colonne « Canal ». Test : `test/t_canal.py`.
- **Acheteurs** : `achListe`, suggestions `achSugg(inp, apres)` — **préfixe uniquement**, 6 max, dans les fiches Vendre / Vente multiple / Modifier. Plus de statut « expédié » : un lot est marqué vendu et part dans l'historique.
- **Mises à jour (4.71)** : `prete()` → `checkUpdate` quand `reg.waiting` ; bannière « Version X prête · Installer » ; `majInstaller()` envoie skipWaiting, pose `majDemandee`, recharge (sans purge de cache). `controllerchange` ne recharge que si `majDemandee`. Bouton `majBox`/`majBouton` (Vérifier / Installer) en haut de Compte. `hardReload` = « Réinstallation complète » (dans Dépannage).
- **Compte (4.69/4.70)** : ligne d'état · Nom de l'appareil · Mise à jour · Cet appareil (stockage) · Données · Stock (Vérifier le stock, **Télécharger le stock** `stkExport` : copie brute de tous les fichiers `pkstk*` + saisies en attente, lecture seule, tout ou rien) · Dépannage replié (`#a_dep`, `#a_depC`) : analyse holo, Désélectionner Normale, Derniers démarrages, Diagnostic images, Réinstallation, infos fichiers. Plus de liens vers les autres apps.
- **Démarrage / hors ligne** : journal de démarrage `jalDebut`/`jal`/`sheetJal` ; `gisCharger()` avec onerror et repli `demarrer()` après 3 s ; `sessionConnue`, `jetonStocke`, drapeau `demarre` ; `reauth()` sort sans consommer le délai anti-rafale si `!tokenClient`. La vitrine se met à jour en < 5 s.
- **Portrait sur téléphone (4.74)** : `estTelephone()` (petit côté < 600), `verrouPortrait()` (refusé par le S25) et message de secours `#rotMsg` « Tourne ton téléphone ». En pratique Thomas utilise une **routine Samsung** (elle reste active tant que l'app n'est pas complètement fermée ; accepté).
- **Images** : vignettes TCGdex `/low.webp` → pokemon.fr → pokemontcg.io ; fiche détaillée (4.88) TCGdex `/high.webp` (600×825) → pokemon.fr (245×342 seulement, mesuré le 08/11) → TCGdex `/low.webp` → pokemontcg.io (test réel : `test/t_fiche_hd.py`) ; la visionneuse reprend la chaîne depuis la source affichée. pokemon.fr (`assets.pokemon.com/.../cms2-fr-fr/...`) **ne répond plus après SV06** (SV07–SV10 et Méga-Évolution : 404, mesuré le 08/11) : `PKM_CODES` limité à `sv1`–`sv6` depuis 4.86. Test : `test/t_sources_images.py`.
- **Scans en attente de TCGdex (4.82)** : `TCG_ATTENTE` — **vide depuis 4.94** (mécanisme conservé, modèle d'entrée en commentaire ; me6 y a été du 07/11 au 27/11 avec pika-collect `…/me06/%03d-480.webp`). Sortie d'attente : retirer l'entrée, la mettre dans `TCG_FINIS` (motifs de purge) ; `tcgNettoyer()` (démarrage +3 s) purge une seule fois le cache des appareils sans `tcgok[sid]` puis pose `tcgok` (test : `test/t_me6_final.py`). Tant que `pks_tcgok[sid]` est absent, `cardSrcs` ne demande **pas** TCGdex : source provisoire puis pokemontcg.io. `tcgVerifier(manuel)` (démarrage +9 s, retour dans l'app, bouton « Vérifier les nouvelles cartes » ; max 1×/h via `pks_tcgchk` sauf manuel) : `GET /sets/me06`, exige `cards[0].image === g1` puis l'image `…/001/low.webp` en CORS ⇒ pose `tcgok`, `tcgPurger` retire du cache images + symboles les entrées pika et TCGdex me06 (un 404 opaque mis en cache masquerait sinon les nouveaux scans), toast « Scans TCGdex disponibles ». Adresse différente ⇒ pas de bascule, toast (manuel) « données à mettre à jour ». `pika-collect.fr` retiré d'`IMAGE_HOSTS` (sw.js) en 4.94.
- **Scans Pokécardex pour une extension absente de TCGdex (4.95)** : `IMG_PROV[sid]` = `https://pokecardex-scans.b-cdn.net/sets/<CODE>/FR/%n.jpg?class=` ; `imgProv(c, big)` ajoute `md` (214×299, vignettes) ou `hd` (444×620, fiche, puis `md` en secours) ; `cardSrcs` ne demande alors **que** Pokécardex. Chemin `/FR/` : si le scan français manque, Pokécardex renvoie le scan US (mêmes octets). Hôte ajouté à `IMAGE_HOSTS` (sw.js). Aujourd'hui : `mcd26` (code `M26`), scans **anglais** seulement au 28/11.
- **Planches photos pour Vinted (4.96)** : dans les résultats de recherche du Stock, bouton `.plcB` « Photos pour Vinted » (`data-plcopen`) si au moins une carte en stock. `stkPlcListe` = cartes en stock dans l'ordre affiché (rempli par `stkRenderSearch`), `stkPlcNom` = nom cherché. Fiche : `plcOuvrir` → `plcChoix` (grille `.plcG` / `.plcI[data-plc]`, tout coché par défaut, `#plc_all` / `#plc_none`, `#plc_go`), `plcCreer` : images HD lues en `fetch` CORS (`plcImage`, chaîne `cardSrcs(c,true)` sans pokemon.fr qui n'a pas de CORS, 4 en parallèle, 15 s max), `plcDessiner` : cellules 600×825 + bandeau 118 px (variantes en stock `plcVariantes` = `VAR_FULL` jointes par « + », puis nom · N° · extension), JPEG 0,92. ≤ 6 cartes : une planche (3 colonnes max) ; au-delà : planches de 9 (1896×2925). « Enregistrer » (`#plc_dl`, téléchargements `PoKoalaShop_<nom>[_i].jpg`), « Partager » (`#plc_sh`, `navigator.share` fichiers, seulement si `canShare`), « Modifier » (`#plc_back`). Cartes sans image : ignorées + message. **sw.js** : une demande CORS ne reçoit plus une réponse opaque du cache images (elle est redemandée au réseau). Test : `test/t_planches.py`.
- **Lien Koalacolis (4.97)** : dans `sheetView`, sur un lot vendu (`vendu`/`expedie`) dont le canal n'est **pas** main propre, bouton `#roColis` (classe `.vintB`) « Suivre le colis dans Koalacolis ». `koalacolisLien(l)` = `intent://ajout?envoi=1&nom=<lotTitle · acheteur>#Intent;scheme=koalacolis;package=com.koala.colis;S.browser_fallback_url=<page des versions Koalacolis>;end` : ouvre l'appli Android Koalacolis (dépôt `koalacolis`, ≥ 1.5.0) sur « Nouveau colis », nom et « J'envoie » remplis. Aucun retour de Koalacolis vers PoKoalaShop (choix de Thomas). Test : `test/t_koalacolis.py`.
- **Geste retour (4.83)** : le gestionnaire `popstate` n'ajoute **jamais** d'entrée d'historique. Avant 4.83 il en réajoutait une à chaque retour (fiche, confirmation, sélection, recherche) : ajoutée sans activation utilisateur, elle faisait marquer par Chrome l'entrée courante « à sauter » ⇒ le retour suivant sautait l'écran et l'app se fermait. Règle : une fenêtre ajoute son entrée à l'ouverture (geste), le retour la consomme. `sheetPushed` : la fiche n'empile qu'une entrée (une fiche qui en remplace une autre la réutilise ; `openSheetKeep` empile si elle ouvre) et `closeSheet` ne revient en arrière que si elle a empilé. Retour sur une confirmation par-dessus une fiche : ferme les deux. Recherche `#q` (4.87) : la 1re lettre saisie ajoute une entrée `{d:5}` (`qPushed`, état dessous dans `qUnder`) ; le retour efface la recherche ; vider le champ (croix `#qClr`, clavier) la retire via `qDrop()` ; changement d'onglet : entrées recherche + panneau retirées en un seul `history.go(-n)`. La recherche dans une extension (`#stkq`) n'a pas d'entrée : le retour quitte l'extension. Test : `test/t_retour.py` (attend 6 s avant chaque retour pour reproduire la règle de Chrome via `navigator.userActivation`).
- **Fiche carte du Stock (4.84)** : l'en-tête `.shHd2` (flèche retour `#shBack`, nom, numéro) est `position:sticky; top:0` dans `.sheet` (conteneur qui défile, sur téléphone comme sur tablette). Sur téléphone (4.85), la poignée `.grab` de cette fiche est aussi collante (`.sheet:has(> .shHd2) > .grab`, `box-sizing:content-box`, 19 px, barre dessinée en dégradé) et l'en-tête colle à `top:19px` : le haut ne bouge plus du tout. Test : `test/t_fiche_entete.py` (positions avant/après + espace poignée/en-tête = 0).
- **Vérification des nouvelles cartes (4.77)** : `xGet(u)` en `cache: 'no-store'` ; `majManuel` récupère le résultat même si une vérification auto tourne ; message « N extensions vérifiées ».

## 8. Ajouter une extension (procédure Règne Delta, 4.78)
1. `cards/<id>.json` : objets `{i:'me6-N', n: nom FR (« ex » → « -ex »), e: nom EN ou '', u:'N', s:'me6', r: rareté en anglais, g: 'https://assets.tcgdex.net/fr/me/me06/%03d', v: 3 ou 4, d:1}`.
2. `pks_sets.json` : insérer `{id, name, serie, date, code, syms:[…], n, t:'me06'}` **en tête de sa série** (la liste du Stock suit l'ordre du fichier et ouvre un titre de série à chaque changement de `serie` : une extension placée ailleurs crée un second titre ; ex. `mcd26` juste avant `2024sv`, corrigé en 4.92) et ajouter n à `cardCount`.
3. `pks_names.json` : ajouter les clés FR/EN normalisées.
4. Incrémenter `SETS_VER` et `CARDS_VER`, version app, puis pousser (données → sw.js → index.html).
- Attention aux collisions de normalisation (Nidoran♀ / Nidoran♂ : corrigées à la main).
- **Contrôle d'intégrité des `cards/`** (4.88, à refaire après tout ajout) : aucun identifiant en double (dans et entre fichiers) ; numéro de l'identifiant = `u` (zéros de tête ignorés ; seule exception légitime : `cel25c-<n>_A…`) ; `pks_names.json` sans doublon dans une liste ni identifiant inconnu. Corrigé le 08/11 : entrée parasite `zsv10pt5-80` « Lançargot » (u 60) retirée de Foudre Noire, et de la clé `lancargot` de `pks_names.json`.

## 9. En attente
- Règne Delta (me6, DLR, 141 cartes) : scans provisoires pika-collect depuis 4.82. **TCGdex FR a publié me06 (vérifié le 27/11, `cards[0].image` = `g1`, image 200)** : l'app bascule seule. Noms EN des 27 cartes dresseurs/énergies (16 noms distincts) ajoutés en 4.93 depuis TCGdex EN. Source provisoire retirée en 4.94 (`TCG_FINIS.me6`). **Règne Delta : terminé.**
- **Collection McDonald's 2026** (`mcd26`, code `M26`, sortie FR le 24/11/2026, 15 cartes) ajoutée à la main en 4.91 (`g` vide, `mcd26` dans `NO_PTCG`) ; **scans Pokécardex anglais** depuis 4.95 (`IMG_PROV.mcd26`, voir § 7 : Pokécardex n'avait pas les scans FR au 28/11). Quand les scans FR existeront : vérifier que `/sets/M26/FR/1.jpg` diffère de `/US/`, puis purger une fois le cache (`tcgPurger(['pokecardex-scans.b-cdn.net/sets/M26/'])`, comme `TCG_FINIS`). Liste FR/EN et 7 holos (n° 2, 3, 4, 5, 6, 8, 12 : `v:4` ; autres `v:1`) d'après les sites spécialisés (Pokémon n'a pas dit lesquelles sont brillantes). Absente de TCGdex au 27/11 (dernière : `2024sv`). Quand TCGdex la publiera, `majCartes` affichera « Nouvelle extension à intégrer : Collection McDonald's 2026 » : **garder nos identifiants `mcd26-N`** (le stock y est rattaché), poser `t` = identifiant TCGdex dans `pks_sets.json`, remplir `g` des 15 cartes, retirer `mcd26` de `NO_PTCG` et d'`IMG_PROV` (purge du cache des URL Pokécardex M26).
- Côté Thomas/Cindy : donner le nom du Pokémon dont Cindy a saisi 2 Pokéball non pris en compte (à chercher dans le journal) ; vérifier que le total « Exemplaires » est identique sur les 3 appareils ; relancer l'analyse holo dans 1–2 semaines (la ligne « Normale encore cochée sans exemplaire » doit rester à 0).
- **Foudre Noire n°80 (Fossile Plaque Ancien)** : la tablette a 2 exemplaires Normale NM saisis sur `zsv10pt5-80` (avant le journal, donc sans trace de date). Jusqu'en 4.87 une fausse « Lançargot » portait aussi cet identifiant : ces 2 exemplaires ont pu être saisis en croyant toucher Lançargot. Stock non modifié ; à vérifier physiquement par Thomas.
- Ixon de Galar : le journal montre +2 Pokéball saisis sur la tablette le 16/09 à 18:32 (probables erreurs de clic), puis −2 sur le S25.
- APK écarté : on reste en PWA.
- **Changements d'identifiant d'appareil (01/11, 02/11, 06/11)** : cause = effacement des données de Chrome sur le S25 (pour le dev de Koalarcade). Toutes les PWA `thomasdar-lgtm.github.io` partagent le même stockage local : effacer les données du site efface aussi PoKoalaShop (identifiant, nom, saisies non envoyées). Consigne donnée : tester les autres apps en navigation privée. S25 actuel = `mw4pmh3rylp1ug`, renommé « S25 » à la main avant la 4.80 (donc déjà une trace sur Drive : pas de question, comportement normal). Deux couches « S25 » coexistent (`mvz6xb9bmb5lvt` jusqu'au 05/11, `mw4pmh3rylp1ug` ensuite) : additionnées, aucun impact sur les totaux.

## 10. Repères de versions récentes
4.52 journal mensuel · 4.60 fiabilisation des listes Stock · 4.69–4.70 réorganisation de Compte · 4.71 mises à jour sur accord · 4.74 portrait · 4.77 vérification des nouvelles cartes · 4.78 Règne Delta · 4.79 export du stock · 4.80 reprise d'identité · 4.81 nom de l'appareil verrouillé · 4.82 scans provisoires Règne Delta + bascule TCGdex · 4.83 geste retour · 4.84 en-tête fixe de la fiche carte · 4.85 poignée fixe aussi · 4.86 plus de demandes pokemon.fr pour EV07–EV10 · 4.87 le retour efface la recherche · 4.88 carte parasite Foudre Noire + fiche en haute définition · 4.89 cartes du lot par extension · 4.90 canal de vente · 4.91 Collection McDonald's 2026 · 4.92 McDonald's 2026 rangée avec sa série · 4.93 noms anglais Règne Delta · 4.94 Règne Delta sur TCGdex seul, source provisoire retirée · 4.95 scans Pokécardex (anglais) pour McDonald's 2026 · 4.96 planches photos pour Vinted · **4.97 lien « Suivre le colis » vers Koalacolis (actuelle)**.
