# Données de test réelles

Exports fournis par Thomas, utilisés pour les tests Playwright (jamais lus par l'app).

| Fichier | Contenu | Source |
|---|---|---|
| `lots_2026-11-07.json` | 603 lots (527 Cindy, 76 Thomas), v4.78 | Compte › Données › Télécharger mes données |
| `stock_2026-11-07.json` | 31 fichiers `pkstk*` de Drive (9 couches de stock, journal complet), exporté depuis l'appareil `mw4pmh3rylp1ug` (sans nom, sans fichier de stock) | Compte › Stock › Télécharger le stock (4.79) |

## Tests
- `t_export_stock.py` : export du stock (vrais clics, Drive simulé, contrôle qu'aucune écriture n'a lieu). Lancer `python3 test/t_export_stock.py` (succès) puis `python3 test/t_export_stock.py m2` (lecture en échec ⇒ pas de fichier).
- `t_identite.py <scénario>` (4.80) : `s25`, `vide`, `oppo` (confirmation < 24 h), `normal` (pas de question), `nouveau`, `saisie` (reprise puis saisie avec la couche illisible sur Drive : la couche écrite doit valoir Drive + la saisie), `nom` / `nomvide` (4.81, nom de l'appareil dans Compte).
- `t_scans_me6.py` (4.82) : non publié ⇒ 1 seule demande API, images pika, aucune image TCGdex ; rechargement < 1 h ⇒ 0 demande ; publication + clic « Vérifier les nouvelles cartes » ⇒ bascule, purge des caches, images TCGdex ; ensuite plus aucune vérification.
- `t_retour.py [ext extplus recherche zoom bouton compte jamais rechext croix clavier onglet vitrine]` (4.83) : gestes retour, écran après chaque retour, et nombre d'entrées ajoutées sans activation (doit rester 0). Playwright n'applique pas le saut d'entrées de Chrome : on le détecte via `navigator.userActivation.isActive` après 6 s d'attente.
- `t_fiche_entete.py` (4.84) : défilement de la fiche carte (téléphone 412×640, tablette 1100×800), l'en-tête reste en haut et la flèche retour reste utilisable.
- `t_sources_images.py` (4.86) : toutes les sources d'images en échec, on compte les demandes par source pour EV06–EV10 (pokemon.fr seulement pour EV06).
- `t_fiche_hd.py` (4.88) : vrais serveurs TCGdex/pokemon.fr, taille réelle de l'image de la fiche (EV01, EV06 : 600×825 attendu) ; Foudre Noire : `zsv10pt5-80` affichée une fois, stock et total inchangés, aucune écriture. Un premier chargement peut échouer par le réseau du bac à sable (le secours pokemon.fr 245×342 s'affiche alors) : relancer.
- `t_lot_extension.py` (4.89) : « Cartes du lot » — nom/code d'extension seul, comptes comparés au stock, tri par numéro, collisions (`mew`, `arceus`), limite (abaissée à 50 pour l'éprouver), « + » depuis la section extension.
- `t_canal.py` (4.90) : canal de vente — anciens lots = Vinted Thomas sans écriture, vente simple (Main propre), présélection mémorisée, vente multiple (appui long, Vinted Cindy), Modifier (pas d'écriture si inchangé), filtre et totaux de l'historique, fiche, export CSV. À la souris, le clic suivant un appui long est absorbé (`suppressClick`) : le test le consomme par un clic neutre.
- `t_mcd26.py` (4.91/4.95) : Collection McDonald's 2026 — recherche (FR, EN, code), grille de 15, variantes (Normale / Holo), images Pokécardex réelles (vignettes 214×299, fiche 444×620), aucune autre source demandée.
- `t_planches.py` (4.96) : planches photos Stock — recherche « Pikachu » (argument facultatif), bouton « Photos pour Vinted », cases, Tout cocher/décocher, 4 cartes → 1 planche 3×2 (1896×1958), tout → planches de 9 (1896×2925), téléchargement réel, cartes sans image listées. Service worker ACTIF : vérifie que les réponses opaques mises en cache par les vignettes ne bloquent pas la lecture CORS. Scrydex n'est pas joignable depuis l'environnement de dev (30th-c-008 laissée de côté ici).
- `t_me6_noms.py` (4.93) : recherche Stock par nom anglais des dresseurs/énergies de Règne Delta.
- `t_me6_final.py` (4.94) : sortie d'attente de Règne Delta — appareil pas encore basculé (purge unique du cache, `tcgok` posé) et déjà basculé (rien retiré) ; images TCGdex seulement. `t_scans_me6.py` (4.82) ne s'applique plus tant que `TCG_ATTENTE` est vide.
- Pièges : enregistrer la route « tout le reste » AVANT celle de googleapis (la dernière route gagne) ; viewport ≥ 600 px de petit côté (sinon `#rotMsg` bloque les clics) ; l'erreur JS `google is not defined` vient du faux script GIS vide.

## Constats sur l'export des lots du 07/11 (non corrigés)
- 3 lots en vitrine avec une `dtVente`.
- 134 lots dont `nb` ≠ somme du détail `cards`.
- Carte `svp-205` absente des fichiers `cards/`.

## Constats sur l'export du stock du 07/11 (non corrigés)
- 9 couches de stock (`pkstk_<dev>`) + l'ancien `pkstk.json` ; noms : Tablette `mtvdndft2yzrn6`, S25 `mtvdozdjnkqs97` (ancien) et `mvz6xb9bmb5lvt` (depuis le 03/11), Oppo `mvdtytc1vf7kr7` ; sans nom : `mtvf7stmqr0ucf`, `mutq5nh2thcvoy`, `mv3ts0p6nvymjb`, `mvxtmpzk2ex8ad`.
- Deux fichiers portent le même nom `pkstkmv_mvz6xb9bmb5lvt_2026-11.json` (S25, créés le 03/11 à 13:39) : le petit (1 mouvement) est inclus dans le grand (28) ⇒ aucune perte, mais un doublon de fichier qui ne devrait pas exister.
- Anciens journaux non migrés (pas de `_fait`) : `mtvdozdjnkqs97`, `mtvf7stmqr0ucf`, `mutq5nh2thcvoy` (appareils qui n'ont plus tourné depuis 4.52).
- `t_cote.py` (4.98) : cote Cardmarket (vraie API TCGdex) — fiche carte Dracaufeu, carte mal rattachée Coiffeton sv8-50 (« ? » + lien Cardmarket), Cartes du lot (pastilles, cache sans nouvelle demande), fiche d'un lot vendu (total), scan complet du stock (~60 s, 3395 cartes), arrêt d'un scan, hors ligne avec cote périmée. Service worker bloqué : dans un contexte de test, les images opaques en cache (~7 Mo comptés chacune) épuisent le quota et IndexedDB refuse alors les écritures.
- `t_cm_lien.py` (5.00) : bouton Cardmarket → page exacte (idProduct), repli recherche pour sm115 et mcd26.
- `t_cote_vignettes.py` (5.02) : cote sur les vignettes de la grille sv8 (lecture paresseuse : demandes seulement pour les vignettes visibles) et dans les résultats de recherche « Dracaufeu ».
- `t_lot_cm.py` (5.03) : boutons Cardmarket sur chaque carte d'un lot (fiche d'un lot vendu de l'Historique + « Cartes du lot » d'un lot en vitrine), page exacte, la fiche reste ouverte et les quantités ne bougent pas.
- `t_cote_doute.py` (5.04) : cote incohérente (Chochodile sv8-29) : « ? » sans chiffre sur la vignette et dans la fiche, scan avec les cotes incohérentes en fin de liste.
- `t_fiche_variantes.py` (5.06) : fiche carte — 6 variantes dans une seule liste, activer/désactiver Reverse par son nom, refus de désactiver une variante qui a des exemplaires.
- `t_fiche_cote_fixe.py` (5.07) : position de l'image de la fiche carte mesurée à l'ouverture, après lecture de la cote, après Holo activé/désactivé et Reverse : décalage 0 px.
