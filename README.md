# Radar des opportunités IT (Formip)

Les opportunités IT publiées en France depuis moins de 30 jours (support, systèmes et réseaux, cybersécurité, cloud),
triées, notées et mises à jour chaque lundi. Affiché sur formip.com, page « Opportunités IT ».

## Mise en route (une seule fois)

1. **GitHub Pages** : Settings > Pages > Source « Deploy from a branch », branche `main`, dossier `/docs`.
2. **Clé Apify** : Settings > Secrets and variables > Actions > New repository secret, nom `APIFY_TOKEN`.
3. **Page Thinkific** : créer une page dont l'adresse est `opportunites-it`, ajouter une section « Custom HTML » et y coller :

```html
<div id="radar-it" data-mode="site"></div>
<script src="https://formip.github.io/radar-emploi-it/radar.js" charset="utf-8" defer></script>
```

Ces deux lignes ne changent jamais : la page charge chaque lundi la nouvelle édition toute seule.
Le radar s'affiche directement dans la page (pas de cadre), en pleine largeur, isolé du thème du site.

## Chaque lundi, automatiquement

L'action « Mise à jour hebdomadaire » (onglet Actions) :
1. `scripts/collect.py` lance les robots Apify (Indeed, HelloWork) sur 13 intitulés de métiers, annonces des 7 derniers jours.
   Budget plafonné par passage (`RADAR_BUDGET_USD`, 3 $ par défaut ; un passage coûte environ 1,6 $), pour garder
   le reste du crédit Apify pour d'autres recherches.
   Section premium : jobs.ch (Suisse romande, en français, cantons GE VD VS NE FR JU) et Indeed Luxembourg,
   au plus 30 % du budget (`RADAR_INTL_USD`, 0,7 $ par défaut, 0 pour la couper). Ces annonces sont écrites à part
   (clé `intl` de offers.json) et n'entrent ni dans les chiffres, ni dans la carte de la France.
2. `scripts/process.py` écarte le hors-sujet, les annonces d'écoles, les doublons et l'étranger ; classe par métier ;
   relève contrat, salaire, expérience, télétravail, certifications, compétences ; conserve les annonces de la semaine
   précédente encore valables ; tient l'historique `data/history.json`.
3. `scripts/build.py` produit `docs/radar.js` (le radar), `docs/offers.json` (les données) et `docs/index.html`.
4. `scripts/email.py` produit l'e-mail de la semaine : `docs/email.html` (à copier dans l'outil d'envoi).

Lancement manuel : Actions > « Mise à jour hebdomadaire » > Run workflow (`full` pour reconstruire 30 jours).
En cas d'échec, GitHub prévient par e-mail ; la page garde alors l'édition précédente.

## Adresses

| Quoi | Adresse |
|---|---|
| Le radar sur le site | https://www.formip.com/pages/opportunites-it |
| Version autonome (secours, tests) | https://formip.github.io/radar-emploi-it/ |
| E-mail de la semaine | https://formip.github.io/radar-emploi-it/email.html |

## Ce qui se règle

| Quoi | Où |
|---|---|
| Liens Formip (newsletter, appel découverte, Pass IT), adresse publique | objet `CONFIG` en tête de `scripts/app.js` |
| Textes, sections, mise en forme | `scripts/radar.html`, `scripts/radar.css` |
| Mots-clés de collecte | liste `KW` de `scripts/collect.py` |
| Budget et volumes | variables `RADAR_BUDGET_USD`, `RADAR_INTL_USD`, `INDEED_LIMIT`, `HW_LIMIT` (Settings > Variables) |
| Chiffres officiels de la section premium (OFS, Statistique Vaud, STATEC) | `scripts/radar.html`, bloc `prem-figs`, à mettre à jour à chaque nouvelle enquête |
| Règles de tri, métiers, certifications reconnues | `scripts/process.py` |
| Conseils de l'e-mail | liste `TIPS` de `scripts/email.py` |

Après une modification des sources, relancer l'action (ou `python3 scripts/build.py docs/offers.json docs/`).

## Coût

Apify : Indeed environ 0,10 $ pour 1 000 annonces, HelloWork environ 1,13 $ pour 1 000 annonces (tarifs relevés en décembre 2026),
jobs.ch environ 4,50 $ pour 1 000 annonces détaillées : soit environ 1,6 $ par semaine, section premium comprise (environ 7 $ par mois). GitHub Pages et Actions : gratuits pour un dépôt public.
