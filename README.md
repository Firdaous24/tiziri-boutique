# Tiziri

Boutique en ligne de démonstration pour une marque **fictive** de mode féminine et de mode pudique
installée à Casablanca : abayas, robes, kimonos, ensembles et accessoires. J'ai conçu, dessiné et
développé ce site comme projet concept, dans un style éditorial inspiré des magazines.

Site en ligne : https://firdaous24.github.io/tiziri-boutique/

![Accueil de Tiziri sur ordinateur et sur mobile](docs/apercu-accueil.png)

> Tiziri n'existe pas. Toutes les pages portent `noindex`, aucun numéro de téléphone n'est publié,
> les formulaires n'envoient rien et aucune commande n'est livrée. Les boutons d'appel et WhatsApp
> sont affichés en « aperçu » : ils n'ouvrent aucun lien et expliquent simplement ce qu'ils feraient.

« Tiziri » signifie « clair de lune » en tamazight (ⵜⵉⵣⵉⵔⵉ).

## Pages

- **Accueil** : vidéo plein écran, collection en défilement horizontal, catégories, lookbook, journal, lettre d'information.
- **Boutique** : filtres par catégorie, taille, famille de couleurs, prix et nouveautés, tri ; tout est gardé dans l'URL, sans rechargement.
- **20 fiches produit** générées à partir d'un seul modèle : galeries par couleur, zoom et visionneuse, guide des tailles, conseiller de taille, stock par taille, « Compléter le look », avis d'exemple, pièces associées.
- **Lookbook** avec points cliquables sur les photos, **Journal** (3 articles), **La Maison**, **Contact**, **FAQ**.
- **Recherche**, **Favoris**, **Commande**, **Suivre ma commande**, **Mentions légales et crédits**, page **404**.

## Fonctionnalités

- **Panier** sur toutes les pages : taille, couleur, quantité, sous-total, jauge de livraison offerte, animation vers le sac. Il est gardé dans le navigateur (`localStorage`) et le site fonctionne même si le stockage est bloqué.
- **Commande** : coordonnées, livraison ou retrait en boutique, ville classée par zone de livraison, emballage cadeau avec message, code promo, notes, paiement à la livraison. La confirmation affiche un numéro `TZ-AAMMJJ-XXXX` et un récapitulatif.
- **« Commander via WhatsApp »** : en mode aperçu, la confirmation montre le message complet qu'une vraie boutique recevrait, sans rien ouvrir ni envoyer.
- **Zones de livraison** : Casablanca 25 MAD (24 h), Rabat–Salé–Témara–Kénitra 35 MAD (24–48 h), Marrakech 40 MAD (48 h), autres villes 50 MAD (2 à 4 jours ouvrés). Livraison offerte dès 1 000 MAD d'articles ; la date estimée saute les dimanches.
- **Codes promo** (vérifiés dans le navigateur, rien n'est encaissé) : `BIENVENUE10` (−10 %), `TIZIRI100` (−100 MAD dès 800 MAD), `LIVRAISON` (livraison offerte). Acheter un look complet retire 10 % sur ces pièces.
- **Recherche** avec suggestions en direct (photo, nom, prix) et page de résultats.
- **Vue rapide**, **pastilles de couleur**, **conseiller de taille** (taille, poids, coupe préférée), **favoris**, **pièces vues récemment**.
- Barre « Ajouter au panier » fixe sur mobile, **méga-menu** sur ordinateur, menu mobile avec sous-menus.
- **Pop-up de bienvenue** (après 25 s ou à l'intention de sortie, une seule fois) qui enregistre le code `BIENVENUE10`.
- **Suivi de commande** de démonstration : il retrouve les commandes passées depuis ce navigateur et les fait avancer en accéléré.
- **Formulaires** (contact, lettre, avis, alerte de retour en stock, commande) : validation complète, puis message de démonstration. Rien n'est envoyé.
- Navigation complète au clavier, respect de `prefers-reduced-motion`, aucun cookie ni outil de mesure d'audience.

![Vue rapide sur ordinateur et conseiller de taille sur mobile](docs/apercu-vue-rapide.png)

## Technologies

- HTML, CSS et JavaScript sans framework ni dépendance (`style.css`, `app.js`).
- Pages générées par un script Python (`build.py`, bibliothèque standard uniquement).
- Polices Cormorant et Jost auto-hébergées, photos en WebP (480, 800 et 1 200 px), vidéo MP4 et WebM.
- Outils facultatifs en Python : Pillow et imageio-ffmpeg pour les médias, Playwright pour les captures et les tests.
- Hébergement statique sur GitHub Pages.

## Lancer le site en local

Le site est fait pour être servi depuis `/tiziri-boutique/`, comme sur GitHub Pages. Le plus simple
est de lancer un serveur depuis le dossier **qui contient** le clone :

```bash
git clone https://github.com/Firdaous24/tiziri-boutique.git
python -m http.server 8791 --bind 127.0.0.1
```

Puis ouvrir http://127.0.0.1:8791/tiziri-boutique/

On peut aussi lancer le serveur depuis le dossier du projet et ouvrir http://127.0.0.1:8791/ :
tout fonctionne, sauf la mise en forme de la page 404, prévue pour `/tiziri-boutique/`.

## Régénérer les pages

Les fichiers `.html` sont **générés** : on ne les modifie pas à la main.

```bash
python build.py          # Python 3.8 ou plus
```

À relancer après une modification de `build.py`, de `style.css` ou de `app.js` (chaque page charge
ces deux fichiers avec une empreinte `?v=…`). Le script écrit aussi `robots.txt`, `sitemap.xml`,
`site.webmanifest` et `assets/catalog.json`.

Par défaut, l'adresse publique est celle de GitHub Pages. Pour une autre adresse, en PowerShell :

```powershell
$env:SITE_URL = 'https://exemple.org/'; $env:SITE_ROOT = '/'; python build.py
```

Tout le contenu se trouve dans `build.py` : réglages (zones, frais, codes promo, emballage cadeau,
retours), catalogue (`PRODUCTS`), articles du journal, composants communs et une fonction `build_*`
par page.

## Organisation

| Chemin | Contenu |
|---|---|
| `build.py` | Réglages, catalogue, contenus et génération des pages |
| `style.css` | Variables de design, composants, pages, points de rupture, mouvements réduits |
| `app.js` | Comportements : en-tête, recherche, panier, filtres, fiche produit, commande, formulaires… |
| `assets/media/`, `assets/video/` | Photos WebP et vidéo d'accueil |
| `assets/fonts/` | Cormorant et Jost, avec leurs licences OFL |
| `CREDITS.md` | Source et licence de chaque photo et vidéo |
| `docs/` | Captures d'écran du README |
| `tools/` | Scripts de médias, d'icônes, de captures et de contrôle qualité |

## Outils et contrôles

Avec le serveur local lancé (voir plus haut) :

```bash
python tools/check_links.py      # liens, ancres, images, un seul h1, identifiants uniques
python tools/qa_flow.py          # Chromium, Firefox et WebKit, en 1 440 et 390 px
python tools/shoot.py index boutique 1440 390 --base http://127.0.0.1:8791/tiziri-boutique/ --out _review/
```

`qa_flow.py` parcourt toutes les pages (débordement horizontal, erreurs de console, requêtes en
échec, liens) puis teste les filtres, la fiche produit, le panier, les favoris, la recherche, la vue
rapide, le conseiller de taille, les avis, les alertes de stock, la commande (zones, codes promo,
cadeau, aperçu WhatsApp), le suivi, le pop-up, les formulaires, le menu mobile, le stockage bloqué
et les mouvements réduits. Il échoue si une requête tente d'envoyer quoi que ce soit.

Autres scripts :

- `tools/make_media.py` télécharge les photos (Pexels) et les extraits vidéo (Mixkit), les recadre, écrit les WebP, monte la vidéo d'accueil avec ffmpeg et réécrit `CREDITS.md`. Les sources sont gardées dans `.media-cache/`, qui n'est pas versionné.
- `tools/make_icons.py` génère les favicons PNG et l'image de partage `assets/og-image.jpg` (serveur lancé depuis le dossier du projet, sur http://127.0.0.1:8791/).
- `tools/make_mockups.py` produit les maquettes de présentation (ordinateur et mobile) ; elles utilisent la police Inter (`tools/fonts/`, licence OFL).
- `tools/deploy.py` et `netlify.toml` permettent aussi un déploiement sur Netlify, facultatif.

Pour les outils : `pip install pillow numpy imageio-ffmpeg playwright` puis `playwright install`.

## Photos, vidéos et licences

- Photos : [Pexels](https://www.pexels.com/), sous la [licence Pexels](https://www.pexels.com/license/).
- Vidéo d'accueil : extraits [Mixkit](https://mixkit.co/), sous la [licence Mixkit Stock Video Free](https://mixkit.co/license/#videoFree).
- Polices : Cormorant, Jost et Inter, sous licence SIL Open Font License 1.1.
- Logos WhatsApp et Instagram : Font Awesome Free 6.5.1 (CC BY 4.0).

Les photos et vidéos ont été recadrées, redimensionnées, réencodées et, pour certaines variantes de
couleur, recolorées. Elles restent soumises à leur licence d'origine et ne sont pas couvertes par le
code de ce dépôt. Les personnes photographiées ne sont pas liées à Tiziri, qui est une marque
fictive. Le détail, photo par photo, est dans [CREDITS.md](CREDITS.md).
