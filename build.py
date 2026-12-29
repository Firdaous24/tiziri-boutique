"""Generate the Tiziri boutique demo site (static HTML pages, robots.txt, sitemap.xml, manifest).

    python build.py

Run it after changing content here or after editing style.css / app.js: the pages link
those files with a content hash (?v=...), so browsers always fetch the latest version.
SITE_URL is the public address (canonical links, sitemap, share image) and SITE_ROOT the
path the site is served from (used by the 404 page). Both default to the GitHub Pages site:

    SITE_URL=https://firdaous24.github.io/tiziri-boutique/ SITE_ROOT=/tiziri-boutique/ python build.py
"""
import hashlib
import json
import os
from datetime import date
from html import escape
from pathlib import Path
from urllib.parse import quote, urlsplit

ROOT = Path(__file__).parent

# ---------------------------------------------------------------------------
# Site settings
# ---------------------------------------------------------------------------
# "Tiziri" means "moonlight" in Tamazight.
SITE_NAME = 'Tiziri'
TAGLINE = 'Élégance pudique, allure moderne'
SITE_URL = (os.environ.get('SITE_URL') or os.environ.get('URL') or 'https://firdaous24.github.io/tiziri-boutique/').rstrip('/') + '/'
SITE_ROOT = os.environ.get('SITE_ROOT') or urlsplit(SITE_URL).path or '/'   # only the 404 page uses it
DEMO = True                                    # keeps noindex (concept site)
FOOTER_CREDIT = 'Projet concept · Design & développement par Firdaous'
# Demo site: no phone number is published. The call and WhatsApp buttons are shown as
# previews ("aperçu"): they open no link and only explain what they would do.
PHONE = None
WHATSAPP = None
ADDRESS = ('9, rue des Jasmins', 'Gauthier, Casablanca')   # fictional address
INSTAGRAM = '@tiziri.maison'                               # fictional handle, not linked
HOURS = [('Lundi – samedi', '10 h 30 – 20 h'), ('Dimanche', 'Fermé')]
CURRENCY = 'MAD'
FREE_SHIPPING_FROM = 1000                                  # MAD of articles, anywhere in Morocco
GIFT_WRAP = 30                                             # MAD
RETURNS_DAYS = 14
# Delivery zones: (key, label, fee in MAD, (min, max) working days, cities)
ZONES = [
    ('casablanca', 'Casablanca et environs', 25, (1, 1), ['Casablanca', 'Mohammédia', 'Bouskoura', 'Dar Bouazza']),
    ('rabat', 'Rabat, Salé, Témara et Kénitra', 35, (1, 2), ['Rabat', 'Salé', 'Témara', 'Kénitra']),
    ('marrakech', 'Marrakech', 40, (2, 2), ['Marrakech']),
    ('autres', 'Autres villes du Maroc', 50, (2, 4), ['Agadir', 'Béni Mellal', 'Dakhla', 'El Jadida', 'Essaouira', 'Fès', 'Ifrane',
                                                    'Laâyoune', 'Meknès', 'Nador', 'Oujda', 'Safi', 'Tanger', 'Taroudant', 'Tétouan']),
]
MIN_FEE = min(z[2] for z in ZONES)
# Promo codes, checked in the browser at checkout (demo shop: nothing is charged)
PROMOS = {
    'BIENVENUE10': {'type': 'percent', 'value': 10, 'label': '−10 % sur les articles'},
    'TIZIRI100': {'type': 'amount', 'value': 100, 'min': 800, 'label': '−100 MAD dès 800 MAD d’achat'},
    'LIVRAISON': {'type': 'shipping', 'label': 'Livraison offerte'},
}
WELCOME_CODE = 'BIENVENUE10'
BUNDLE_DISCOUNT = 10                                       # % off the pieces of a look bought together
FORMS = None                                               # demo: forms send nothing ('netlify' = Netlify Forms)
YEAR = date.today().year

# ---------------------------------------------------------------------------
# Catalogue
# ---------------------------------------------------------------------------
CATEGORIES = [
    ('abayas', 'Abayas', 'Ouvertes ou fermées, en satin, crêpe ou dentelle.'),
    ('robes', 'Robes', 'Des lignes longues et fluides, du lin au satin.'),
    ('kimonos', 'Kimonos', 'La pièce qui se pose sur tout, du matin au soir.'),
    ('ensembles', 'Ensembles', 'Deux pièces assorties, à porter ensemble ou séparément.'),
    ('accessoires', 'Accessoires', 'Foulards, étoles, bijoux et paniers.'),
]
CAT_NAME = {k: n for k, n, _ in CATEGORIES}
CAT_SINGULAR = {'abayas': 'Abaya', 'robes': 'Robe', 'kimonos': 'Kimono', 'ensembles': 'Ensemble', 'accessoires': 'Accessoire'}

# key: (label, CSS swatch)
COLORS = {
    'noir': ('Noir', '#151311'),
    'ivoire': ('Ivoire', '#F2ECE1'),
    'ecru': ('Écru', '#E6DAC3'),
    'sable': ('Sable', '#C9B597'),
    'lin': ('Lin naturel', '#CBBEA6'),
    'perle': ('Gris perle', '#A8A8A4'),
    'nuit': ('Bleu nuit', '#1F2A44'),
    'indigo': ('Indigo', '#2D3B6E'),
    'celadon': ('Céladon', '#92C6C0'),
    'lilas': ('Lilas', '#B6A6BA'),
    'safran': ('Safran', '#C9A23C'),
    'terracotta': ('Terracotta', '#B4643F'),
    'or': ('Or', '#C6A15B'),
    'naturel': ('Paille naturelle', '#D2B47C'),
    'noir-ivoire': ('Noir & ivoire', 'linear-gradient(135deg,#151311 50%,#F2ECE1 50%)'),
    'noir-ambre': ('Noir & ambre', 'linear-gradient(135deg,#151311 50%,#B9822E 50%)'),
    'noir-or': ('Noir & or', 'linear-gradient(135deg,#151311 50%,#C6A15B 50%)'),
    'nuit-ciel': ('Nuit & ciel', 'linear-gradient(135deg,#1F2A44 50%,#AFC9E2 50%)'),
    'rose': ('Rose poudré', '#D3A3AE'),
    'emeraude': ('Émeraude', '#1E5A44'),
    'bordeaux': ('Bordeaux', '#5A1E2A'),
    'sauge': ('Sauge', '#93B79E'),
    'olive': ('Olive', '#727A3E'),
}
# Filter groups: a product colour counts in these families
COLOR_FAMILY = {
    'noir': 'noir', 'noir-ivoire': 'noir', 'noir-ambre': 'noir', 'noir-or': 'noir',
    'ivoire': 'clair', 'ecru': 'clair', 'sable': 'sable', 'lin': 'sable', 'naturel': 'sable', 'perle': 'gris',
    'nuit': 'bleu', 'indigo': 'bleu', 'nuit-ciel': 'bleu', 'celadon': 'vert', 'lilas': 'rose',
    'safran': 'chaud', 'terracotta': 'chaud', 'or': 'chaud', 'bordeaux': 'chaud',
    'rose': 'rose', 'emeraude': 'vert', 'sauge': 'vert', 'olive': 'vert',
}
FAMILIES = [('noir', 'Noir', '#151311'), ('clair', 'Ivoire & écru', '#EEE6D8'), ('sable', 'Sable & lin', '#C9B597'),
            ('gris', 'Gris', '#A8A8A4'), ('bleu', 'Bleus', '#2D3B6E'), ('vert', 'Verts', '#4F8A6E'),
            ('rose', 'Rose & lilas', '#C7A3B5'), ('chaud', 'Tons chauds', '#A4552F')]
SIZES = ['XS', 'S', 'M', 'L', 'XL', 'TU']

CARE_SATIN = 'Lavage à la main à froid ou cycle délicat 30 °C, à l’envers. Séchage à plat, repassage doux sur l’envers.'
CARE_CREPE = 'Cycle délicat 30 °C dans un filet. Ne pas essorer. Repassage à basse température.'
CARE_LIN = 'Lavage en machine 30 °C. Le lin se froisse joliment : un coup de vapeur suffit.'

PRODUCTS = [
    dict(slug='abaya-nour', name='Abaya Nour', cat='abayas', price=1290, colors=['noir-ivoire'],
         stock={'S': 3, 'M': 5, 'L': 2, 'XL': 0}, imgs=['p-abaya-nour-1', 'p-abaya-nour-2', 'p-abaya-nour-3'],
         new=True, best=True, pop=96, material='Satin fluide',
         desc='Une abaya ouverte en satin fluide, bordée d’un large revers ivoire qui dessine la silhouette à chaque pas.',
         details=['Satin de polyester fluide, revers contrasté ivoire', 'Manches bouffantes resserrées aux poignets',
                  'Broderie perlée en bas de pan', 'Longueur 145 cm en taille M', 'Robe intérieure vendue séparément'], care=CARE_SATIN),
    dict(slug='abaya-ambre', name='Abaya Ambre', cat='abayas', price=1190, colors=['noir-ambre'],
         stock={'S': 2, 'M': 4, 'L': 3, 'XL': 1}, imgs=['p-abaya-ambre-1', 'p-abaya-ambre-2', 'p-abaya-ambre-3'],
         new=True, best=False, pop=81, material='Crêpe & satin',
         desc='Crêpe noir mat et doublure satin ambre : un éclat chaud qui n’apparaît qu’en mouvement.',
         details=['Crêpe de polyester mat, parementure en satin ambre', 'Coupe ouverte, manches larges',
                  'Longueur 146 cm en taille M', 'Se porte sur une robe ou un ensemble'], care=CARE_CREPE),
    dict(slug='abaya-saphir', name='Abaya Saphir', cat='abayas', price=1390, colors=['nuit', 'bordeaux'],
         stock={'S': 1, 'M': 3, 'L': 2, 'XL': 2}, imgs=['p-abaya-saphir-1', 'p-abaya-saphir-2', 'p-abaya-saphir-3'],
         vimgs={'bordeaux': ['p-abaya-saphir-bordeaux-1', 'p-abaya-saphir-bordeaux-2', 'p-abaya-saphir-bordeaux-3']},
         new=False, best=True, pop=90, material='Satin duchesse',
         desc='Un satin à reflets profonds, bleu nuit ou bordeaux, rehaussé d’une broderie perlée ton sur ton le long du devant.',
         details=['Satin duchesse souple', 'Broderie perlée ton sur ton', 'Fermeture invisible à pressions',
                  'Longueur 147 cm en taille M'], care=CARE_SATIN),
    dict(slug='abaya-perle', name='Abaya Perle', cat='abayas', price=990, colors=['perle'],
         stock={'S': 4, 'M': 6, 'L': 4, 'XL': 3}, imgs=['p-abaya-perle-1', 'p-abaya-perle-2', 'p-abaya-perle-3'],
         new=False, best=True, pop=99, material='Crêpe léger',
         desc='Notre basique le plus aimé : un crêpe gris perle léger, une coupe évasée qui tombe parfaitement. Livrée avec son voile assorti.',
         details=['Crêpe léger, toucher mat', 'Coupe évasée, manches kimono', 'Voile assorti 180 × 70 cm inclus',
                  'Longueur 145 cm en taille M'], care=CARE_CREPE),
    dict(slug='abaya-indigo', name='Abaya Fès brodée', cat='abayas', price=1490, colors=['indigo', 'emeraude'],
         stock={'S': 0, 'M': 2, 'L': 1, 'XL': 0}, imgs=['p-abaya-indigo-1', 'p-abaya-indigo-2', 'p-abaya-indigo-3'],
         vimgs={'emeraude': ['p-abaya-indigo-emeraude-1', 'p-abaya-indigo-emeraude-2', 'p-abaya-indigo-emeraude-3']},
         new=True, best=False, pop=88, material='Satin brodé',
         desc='Des manches entièrement brodées de fil écru, inspirées des motifs de Fès, sur un satin indigo ou émeraude.',
         details=['Satin indigo ou émeraude, broderie au fil écru', 'Manches évasées entièrement brodées', 'Édition limitée : 40 pièces',
                  'Longueur 146 cm en taille M'], care=CARE_SATIN),
    dict(slug='abaya-dentelle', name='Abaya Dentelle', cat='abayas', price=1590, colors=['noir'],
         stock={'S': 2, 'M': 2, 'L': 1, 'XL': 1}, imgs=['p-abaya-dentelle-1', 'p-abaya-dentelle-2', 'p-abaya-dentelle-3'],
         new=True, best=False, pop=84, material='Mousseline & dentelle',
         desc='Mousseline noire et dentelle de Calais, en couches légères qui flottent : la pièce des grands soirs.',
         details=['Mousseline de soie synthétique, dentelle', 'Deux épaisseurs, doublure intégrée', 'Pans asymétriques',
                  'Longueur 148 cm en taille M'], care='Nettoyage à sec recommandé, ou lavage à la main à froid.'),
    dict(slug='robe-celeste', name='Robe Céleste', cat='robes', price=890, colors=['celadon', 'rose'],
         stock={'XS': 2, 'S': 4, 'M': 3, 'L': 2, 'XL': 0}, imgs=['p-robe-celeste-1', 'p-robe-celeste-2', 'p-robe-celeste-3'],
         vimgs={'rose': ['p-robe-celeste-rose-1', 'p-robe-celeste-rose-2', 'p-robe-celeste-rose-3']},
         new=False, best=True, pop=94, material='Satin drapé',
         desc='Une robe mi-longue en satin céladon ou rose poudré, drapée à la taille, aux manches bouffantes fermées par un poignet boutonné.',
         details=['Satin de polyester, drapé sur le côté', 'Manches longues bouffantes', 'Fente discrète au dos',
                  'Longueur 120 cm en taille M'], care=CARE_SATIN),
    dict(slug='robe-plume', name='Robe Plume', cat='robes', price=950, colors=['ivoire'],
         stock={'XS': 1, 'S': 3, 'M': 2, 'L': 2, 'XL': 1}, imgs=['p-robe-plume-1', 'p-robe-plume-2', 'p-robe-plume-3'],
         new=True, best=False, pop=79, material='Satin & plumes',
         desc='Satin ivoire, col cranté et poignets ourlés de plumes : une robe-chemise qui fait son effet sans en faire trop.',
         details=['Satin ivoire, plumes d’autruche aux poignets (amovibles)', 'Col cranté, boutonnage caché',
                  'Longueur 125 cm en taille M'], care='Retirer les plumes avant lavage. Lavage à la main à froid.'),
    dict(slug='robe-lin', name='Robe Lin Sahel', cat='robes', price=690, colors=['lin'],
         stock={'XS': 3, 'S': 5, 'M': 6, 'L': 4, 'XL': 2}, imgs=['p-robe-lin-1', 'p-robe-lin-2'],
         new=False, best=False, pop=86, material='Lin lavé',
         desc='Un lin lavé couleur sable, un grand nœud au dos et des boutons de bois : la robe des jours chauds.',
         details=['100 % lin lavé', 'Boutons en bois au dos, ceinture à nouer', 'Poches côté',
                  'Longueur 130 cm en taille M'], care=CARE_LIN),
    dict(slug='robe-dune', name='Robe Dune', cat='robes', price=790, colors=['ecru'],
         stock={'XS': 2, 'S': 4, 'M': 4, 'L': 3, 'XL': 2}, imgs=['p-robe-dune-1', 'p-robe-dune-2'],
         new=False, best=False, pop=77, material='Coton gaufré',
         desc='Une maxi-robe en coton gaufré écru, froncée sous la poitrine, qui bouge comme le sable.',
         details=['Coton gaufré, doublure coton', 'Manches longues, poignets élastiqués', 'Jupe ample à volant',
                  'Longueur 138 cm en taille M'], care='Lavage en machine 30 °C, séchage à plat.'),
    dict(slug='kimono-sable', name='Kimono Sable', cat='kimonos', price=1090, colors=['sable'],
         stock={'S': 3, 'M': 5, 'L': 4, 'XL': 2}, imgs=['p-kimono-sable-1', 'p-kimono-sable-2', 'p-kimono-sable-3', 'p-kimono-sable-4'],
         new=True, best=True, pop=97, material='Crêpe souple',
         desc='Un kimono long couleur sable, ample et souple, qui se pose sur une robe noire comme sur un jean.',
         details=['Crêpe souple, tombé lourd', 'Revers brodé ton sur ton', 'Manches trois-quarts larges',
                  'Longueur 140 cm en taille M'], care=CARE_CREPE),
    dict(slug='kimono-nuit', name='Kimono Nuit', cat='kimonos', price=990, colors=['noir'],
         stock={'S': 2, 'M': 3, 'L': 3, 'XL': 1}, imgs=['p-kimono-nuit-1', 'p-kimono-nuit-2'],
         new=False, best=False, pop=73, material='Crêpe',
         desc='L’essentiel noir : un kimono en crêpe aux manches évasées, finitions perlées aux poignets.',
         details=['Crêpe de polyester', 'Poignets brodés de perles', 'Longueur 142 cm en taille M'], care=CARE_CREPE),
    dict(slug='kimono-or', name='Kimono Or', cat='kimonos', price=1150, colors=['noir-or'],
         stock={'S': 1, 'M': 2, 'L': 2, 'XL': 0}, imgs=['p-kimono-or-1', 'p-kimono-or-2', 'p-kimono-or-3'],
         new=True, best=False, pop=80, material='Crêpe & galon doré',
         desc='Un kimono noir à col châle, souligné d’un galon doré tissé main, comme un caftan réinventé.',
         details=['Crêpe noir, galon doré tissé', 'Col châle, manches droites', 'Longueur 143 cm en taille M'], care=CARE_CREPE),
    dict(slug='ensemble-azur', name='Ensemble Azur', cat='ensembles', price=1090, colors=['nuit-ciel'],
         stock={'XS': 1, 'S': 2, 'M': 3, 'L': 2, 'XL': 1}, imgs=['p-ensemble-azur-1', 'p-ensemble-azur-2', 'p-ensemble-azur-3'],
         new=True, best=False, pop=83, material='Satin bicolore',
         desc='Une chemise bleu nuit aux poignets de plumes et une longue jupe satin bleu ciel : deux pièces, mille façons.',
         details=['Chemise en satin bleu nuit, poignets plumes', 'Jupe longue en satin bleu ciel, taille élastiquée',
                  'Vendu en ensemble'], care=CARE_SATIN),
    dict(slug='ensemble-cape', name='Ensemble Cape Ivoire', cat='ensembles', price=1450, colors=['ivoire'],
         stock={'XS': 1, 'S': 2, 'M': 2, 'L': 1, 'XL': 0}, imgs=['p-ensemble-cape-1', 'p-ensemble-cape-2'],
         new=False, best=True, pop=92, material='Crêpe perlé',
         desc='Une cape courte semée de perles et un pantalon large assorti : l’allure d’un tailleur, la douceur d’un caftan.',
         details=['Crêpe ivoire, perles cousues main', 'Cape à fentes pour les bras', 'Pantalon large taille haute',
                  'Vendu en ensemble'], care='Nettoyage à sec recommandé.'),
    dict(slug='ensemble-safran', name='Tailleur Safran', cat='ensembles', price=1190, colors=['safran'],
         stock={'XS': 2, 'S': 3, 'M': 3, 'L': 2, 'XL': 1}, imgs=['p-ensemble-safran-1', 'p-ensemble-safran-2'],
         new=False, best=False, pop=75, material='Lin & viscose',
         desc='Veste ceinturée longue et pantalon droit couleur safran : le tailleur des journées qui comptent.',
         details=['55 % lin, 45 % viscose', 'Veste longue ceinturée, poches plaquées', 'Pantalon droit taille haute'], care=CARE_LIN),
    dict(slug='etole-douceur', name='Étole Douceur', cat='accessoires', price=290, colors=['terracotta', 'olive'],
         stock={'TU': 12}, imgs=['p-etole-1', 'p-etole-2'], vimgs={'olive': ['p-etole-olive-1', 'p-etole-olive-2']},
         new=False, best=False, pop=70, material='Laine mélangée',
         desc='Une grande étole frangée, chaude sans être lourde, qui se noue en hijab ou se jette sur les épaules.',
         details=['70 % laine, 30 % viscose', '190 × 70 cm, franges nouées', 'Taille unique'], care='Lavage à la main à froid.'),
    dict(slug='panier-medina', name='Panier Médina', cat='accessoires', price=390, colors=['naturel'],
         stock={'TU': 8}, imgs=['p-panier-1', 'p-panier-2'],
         new=False, best=False, pop=72, material='Doum tressé',
         desc='Tressé à la main en feuilles de doum par une coopérative de la région d’Essaouira.',
         details=['Doum tressé main', '40 × 32 cm, anses longues', 'Taille unique'], care='Dépoussiérer avec un pinceau sec.'),
    dict(slug='creoles-lune', name='Créoles Lune', cat='accessoires', price=450, colors=['or'],
         stock={'TU': 6}, imgs=['p-creoles-1', 'p-creoles-2'],
         new=False, best=False, pop=78, material='Laiton doré',
         desc='Des créoles sculptées, ajourées comme un moucharabieh, en laiton doré à l’or fin.',
         details=['Laiton doré à l’or fin 3 microns', 'Diamètre 2,2 cm', 'Fermoir à charnière'], care='Éviter l’eau et le parfum.'),
    dict(slug='foulard-soie', name='Foulard Soie', cat='accessoires', price=320, colors=['lilas', 'sauge'],
         stock={'TU': 15}, imgs=['p-foulard-1', 'p-foulard-2'], vimgs={'sauge': ['p-foulard-sauge-1', 'p-foulard-sauge-2']},
         new=False, best=False, pop=74, material='Soie',
         desc='Un foulard en soie lavée, d’une douceur rare, qui ne glisse pas et ne froisse presque pas.',
         details=['100 % soie lavée', '180 × 70 cm, ourlets roulottés main', 'Taille unique'], care='Lavage à la main à froid.'),
]
BY_SLUG = {p['slug']: p for p in PRODUCTS}
for i, p in enumerate(PRODUCTS):
    p['order'] = i
    p.setdefault('vimgs', {})
    assert all(len(v) == len(p['imgs']) for v in p['vimgs'].values()), p['slug']


def imgs_of(p, color=None):
    """The photos of a product in one of its colours (the first colour by default)."""
    if color is None or color == p['colors'][0]:
        return p['imgs']
    return p['vimgs'][color]


# "Compléter le look": two pieces that go with each product (bought together: -BUNDLE_DISCOUNT %)
LOOK_WITH = {
    'abaya-nour': ['foulard-soie', 'creoles-lune'], 'abaya-ambre': ['kimono-or', 'creoles-lune'],
    'abaya-saphir': ['foulard-soie', 'panier-medina'], 'abaya-perle': ['etole-douceur', 'panier-medina'],
    'abaya-indigo': ['foulard-soie', 'creoles-lune'], 'abaya-dentelle': ['creoles-lune', 'foulard-soie'],
    'robe-celeste': ['kimono-sable', 'creoles-lune'], 'robe-plume': ['foulard-soie', 'creoles-lune'],
    'robe-lin': ['panier-medina', 'kimono-sable'], 'robe-dune': ['etole-douceur', 'panier-medina'],
    'kimono-sable': ['robe-dune', 'panier-medina'], 'kimono-nuit': ['robe-plume', 'creoles-lune'],
    'kimono-or': ['abaya-dentelle', 'creoles-lune'], 'ensemble-azur': ['foulard-soie', 'creoles-lune'],
    'ensemble-cape': ['creoles-lune', 'panier-medina'], 'ensemble-safran': ['foulard-soie', 'panier-medina'],
    'etole-douceur': ['robe-dune', 'panier-medina'], 'panier-medina': ['robe-lin', 'foulard-soie'],
    'creoles-lune': ['robe-plume', 'foulard-soie'], 'foulard-soie': ['abaya-perle', 'creoles-lune'],
}
assert all(s in BY_SLUG and all(o in BY_SLUG for o in v) for s, v in LOOK_WITH.items())

# ---------------------------------------------------------------------------
# Sample reviews. Concept site: these are written examples, labelled "Avis exemples"
# everywhere they appear, and never put in structured data.
# ---------------------------------------------------------------------------
REVIEWERS = [('Salma B.', 'Casablanca'), ('Imane E.', 'Rabat'), ('Kenza M.', 'Marrakech'), ('Houda A.', 'Tanger'),
             ('Sara L.', 'Casablanca'), ('Nadia K.', 'Fès'), ('Yasmine T.', 'Agadir'), ('Meryem O.', 'Kénitra'),
             ('Ghita R.', 'Casablanca'), ('Asmae Z.', 'Meknès'), ('Loubna H.', 'Rabat'), ('Hajar F.', 'Oujda'),
             ('Rim S.', 'Salé'), ('Chaimae D.', 'El Jadida'), ('Zineb N.', 'Casablanca'), ('Oumaima J.', 'Tétouan')]
REVIEW_TEXTS = {  # (rating, title, text, fit)
    'abayas': [
        (5, 'Un tombé parfait', 'Le tissu est lourd juste ce qu’il faut, l’abaya ne colle pas et ne se froisse presque pas. Je l’ai portée toute une journée de mariage.', 'Conforme'),
        (5, 'Encore plus belle en vrai', 'Les photos ne rendent pas justice aux finitions. La longueur est idéale avec des talons plats, je mesure 1,65 m.', 'Conforme'),
        (4, 'Très belle, un peu longue', 'Magnifique pièce, mais un peu longue pour moi (1,58 m). La retouche offerte en boutique a tout réglé en deux jours.', 'Taille grand'),
        (5, 'Livraison rapide', 'Commandée le lundi, reçue le mardi à Rabat. Le livreur a attendu que j’essaie avant de payer, très appréciable.', 'Conforme'),
        (4, 'Élégante et confortable', 'Coupe ample mais structurée, on se sent habillée sans être engoncée. J’aurais aimé des poches.', 'Conforme'),
        (3, 'Jolie mais j’ai dû échanger', 'La qualité est là, mais j’ai pris ma taille habituelle et c’était trop large. L’échange s’est fait sans souci.', 'Taille grand'),
    ],
    'robes': [
        (5, 'Ma robe préférée', 'Le satin est doux et ne fait pas « brillant bon marché ». Les manches sont superbes. Plein de compliments.', 'Conforme'),
        (4, 'Belle coupe', 'Très flatteuse, la taille est bien marquée. Le tissu demande un peu de soin au repassage.', 'Conforme'),
        (5, 'Parfaite pour les fêtes', 'Portée pour l’Aïd avec un kimono par-dessus : élégante et couvrante. Taille juste.', 'Conforme'),
        (4, 'Un peu juste aux épaules', 'Très belle robe, mais j’ai les épaules larges : la taille au-dessus aurait été plus confortable.', 'Taille petit'),
        (5, 'Qualité au rendez-vous', 'Coutures nettes, doublure agréable, rien ne dépasse. On sent que c’est fait avec soin.', 'Conforme'),
    ],
    'kimonos': [
        (5, 'Se porte avec tout', 'Sur une robe noire, sur un jean, au bureau ou le soir : c’est la pièce que je porte le plus.', 'Conforme'),
        (5, 'Le tombé est superbe', 'Long, fluide, il bouge très bien. La couleur est exactement celle des photos.', 'Conforme'),
        (4, 'Très beau, assez ample', 'Coupe généreuse : j’ai pris un S au lieu d’un M sur les conseils de la boutique et c’est parfait.', 'Taille grand'),
        (4, 'Belle matière', 'Le crêpe est agréable et ne marque pas. Il faut juste le laver délicatement.', 'Conforme'),
        (5, 'Coup de cœur', 'Les finitions aux poignets sont magnifiques. Emballage soigné, avec un petit mot.', 'Conforme'),
    ],
    'ensembles': [
        (5, 'Deux pièces, mille tenues', 'Je porte le haut et le bas séparément la moitié du temps. Très bon investissement.', 'Conforme'),
        (4, 'Très chic', 'L’ensemble fait son effet. Le pantalon est un peu long, mais la retouche est offerte.', 'Taille grand'),
        (5, 'Parfait pour un événement', 'Porté pour des fiançailles, on m’a demandé l’adresse de la boutique toute la soirée.', 'Conforme'),
        (4, 'Belle qualité', 'Tissu épais et agréable, coupe moderne. Taille un peu petit à la poitrine.', 'Taille petit'),
        (5, 'Service au top', 'Conseillée sur WhatsApp pour la taille, livrée en 24 h à Casablanca. Rien à redire.', 'Conforme'),
    ],
    'etole-douceur': [
        (5, 'Douce et chaude', 'Elle ne gratte pas du tout, même portée en hijab toute la journée.', ''),
        (4, 'Grande et enveloppante', 'Très belle couleur. Les franges bouloches un peu après quelques lavages.', ''),
        (5, 'Cadeau réussi', 'Offerte à ma mère avec l’emballage cadeau : elle l’adore.', ''),
    ],
    'panier-medina': [
        (5, 'Solide et joli', 'Très bien tressé, il tient sa forme même chargé. Parfait pour le marché comme pour la plage.', ''),
        (4, 'Bel artisanat', 'On sent le travail à la main. Les anses sont longues, il se porte bien à l’épaule.', ''),
        (5, 'Mon sac de l’été', 'Léger, grand, et il va avec tout. Bonne odeur de doum à la réception.', ''),
    ],
    'creoles-lune': [
        (5, 'Délicates et légères', 'On les oublie une fois portées. Le motif ajouré est encore plus joli en vrai.', ''),
        (4, 'Très jolies', 'Belle dorure, bien finies. Un peu petites pour moi, mais très élégantes.', ''),
        (5, 'Parfaites avec un foulard', 'Elles dépassent juste ce qu’il faut sous le hijab. Je les porte tous les jours.', ''),
    ],
    'foulard-soie': [
        (5, 'Ne glisse pas', 'Enfin un foulard en soie qui tient sans épingles toute la journée. La couleur est sublime.', ''),
        (5, 'Une douceur rare', 'Très agréable sur la peau, il ne chauffe pas en été.', ''),
        (4, 'Très beau', 'Belle qualité, ourlets bien faits. Un peu transparent dans les tons clairs.', ''),
    ],
}
REVIEW_DATES = ['2026-11-28', '2026-11-14', '2026-10-30', '2026-10-09', '2026-09-21', '2026-08-30']


def reviews_of(p):
    """Deterministic sample reviews for a product: (name, city, date, rating, title, text, size, fit)."""
    pool = REVIEW_TEXTS.get(p['slug']) or REVIEW_TEXTS[p['cat']]
    seed = int(hashlib.sha256(p['slug'].encode()).hexdigest(), 16)
    n = min(len(pool), 3 + seed % 4)
    start = seed % len(pool)
    picked = [pool[(start + k) % len(pool)] for k in range(n)]
    sizes = [s for s in p['stock'] if s != 'TU']
    out = []
    for k, (rating, title, text, fit) in enumerate(picked):
        who, city = REVIEWERS[(seed // 7 + k * 5) % len(REVIEWERS)]
        size = sizes[(seed // 11 + k) % len(sizes)] if sizes else ''
        out.append((who, city, REVIEW_DATES[k % len(REVIEW_DATES)], rating, title, text, size, fit))
    return out


def rating_of(p):
    r = reviews_of(p)
    return round(sum(x[3] for x in r) / len(r), 1), len(r)

SIZE_GUIDE = [  # size, FR equivalent, chest, hips, abaya length
    ('XS', '34 – 36', '80 – 84', '88 – 92', '140 cm'),
    ('S', '36 – 38', '84 – 88', '92 – 96', '142 cm'),
    ('M', '38 – 40', '88 – 94', '96 – 102', '145 cm'),
    ('L', '42 – 44', '94 – 100', '102 – 108', '148 cm'),
    ('XL', '44 – 46', '100 – 108', '108 – 116', '150 cm'),
]

# ---------------------------------------------------------------------------
# Media: responsive WebP renditions made by tools/make_media.py
# ---------------------------------------------------------------------------
def webp_size(path):
    """Width and height of a .webp file, read from its header."""
    b = Path(path).read_bytes()[:30]
    kind = b[12:16]
    if kind == b'VP8 ':
        return int.from_bytes(b[26:28], 'little') & 0x3FFF, int.from_bytes(b[28:30], 'little') & 0x3FFF
    if kind == b'VP8L':
        bits = int.from_bytes(b[21:25], 'little')
        return (bits & 0x3FFF) + 1, ((bits >> 14) & 0x3FFF) + 1
    if kind == b'VP8X':
        return int.from_bytes(b[24:27], 'little') + 1, int.from_bytes(b[27:30], 'little') + 1
    raise ValueError(f'not a WebP file: {path}')


_variants = {}


def variants(name):
    """[(width, height, path)] for assets/media/<name>-<w>.webp, smallest first."""
    if name not in _variants:
        found = []
        for w in (480, 800, 1200):
            p = ROOT / 'assets' / 'media' / f'{name}-{w}.webp'
            if p.exists():
                vw, vh = webp_size(p)
                found.append((vw, vh, f'assets/media/{name}-{w}.webp'))
        if not found:
            raise FileNotFoundError(f'no renditions for {name}: run python tools/make_media.py')
        found.sort()
        _variants[name] = [v for i, v in enumerate(found) if i == 0 or v[0] != found[i - 1][0]]
    return _variants[name]


def srcset(name):
    return ', '.join(f'{p} {vw}w' for vw, _, p in variants(name))


def picture(name, alt, sizes='100vw', cls='', lazy=True, priority=False, extra=''):
    vs = variants(name)
    w, h, _ = vs[-1]
    src = next((p for vw, _, p in vs if vw >= 800), vs[-1][2])
    attrs = [f'src="{src}"', f'srcset="{srcset(name)}"', f'sizes="{sizes}"', f'width="{w}"', f'height="{h}"', f'alt="{escape(alt)}"']
    if cls:
        attrs.append(f'class="{cls}"')
    attrs.append('fetchpriority="high"' if priority else ('loading="lazy" decoding="async"' if lazy else 'decoding="async"'))
    if extra:
        attrs.append(extra)
    return f'<img {" ".join(attrs)}>'


def smallest(name):
    return variants(name)[0][2]


def largest(name):
    return variants(name)[-1][2]


HERO_POSTER = 'hero-poster'
HERO_MOBILE = 'lb-porte'
HERO_VIDEO = [(f, t) for f, t in [('assets/video/hero.webm', 'video/webm'), ('assets/video/hero.mp4', 'video/mp4')] if (ROOT / f).exists()]
SHARE_IMAGE = 'assets/og-image.jpg'

# ---------------------------------------------------------------------------
# Icons: thin line icons drawn for this site (24 × 24, stroke), plus two brand logos
# (Font Awesome Free 6.5.1, CC BY 4.0) for WhatsApp and Instagram.
# ---------------------------------------------------------------------------
LINE = {
    'bag': '<path d="M5 8.5h14l-1.1 11.5H6.1z"/><path d="M9 8.5V7a3 3 0 0 1 6 0v1.5"/>',
    'heart': '<path d="M12 19.5s-7.5-4.6-7.5-10.1A4.2 4.2 0 0 1 12 7a4.2 4.2 0 0 1 7.5 2.4c0 5.5-7.5 10.1-7.5 10.1z"/>',
    'menu': '<path d="M3.5 9h17M3.5 15h17"/>',
    'close': '<path d="M6 6l12 12M18 6 6 18"/>',
    'plus': '<path d="M12 5v14M5 12h14"/>',
    'minus': '<path d="M5 12h14"/>',
    'arrow': '<path d="M4 12h15.5M14 6.5l5.5 5.5-5.5 5.5"/>',
    'arrow-left': '<path d="M20 12H4.5M10 6.5 4.5 12l5.5 5.5"/>',
    'chevron-down': '<path d="m6 9.5 6 6 6-6"/>',
    'chevron-left': '<path d="m14.5 6-6 6 6 6"/>',
    'chevron-right': '<path d="m9.5 6 6 6-6 6"/>',
    'truck': '<path d="M2.5 6.5h11v9h-11zM13.5 9.5h4l3 3.2v2.8h-7"/><circle cx="6.5" cy="17.5" r="1.7"/><circle cx="16.5" cy="17.5" r="1.7"/>',
    'return': '<path d="M5 10h10.5a4.5 4.5 0 0 1 0 9H9"/><path d="M8.5 6 4.5 10l4 4"/>',
    'gem': '<path d="M6.5 4.5h11l3.5 5-9 10.5-9-10.5z"/><path d="M3 9.5h18M9.5 4.5 12 20l2.5-15.5"/>',
    'ruler': '<path d="m3.5 15.5 12-12 5 5-12 12z"/><path d="m7.5 11.5 2 2M10.5 8.5l2 2M13.5 5.5l2 2"/>',
    'filter': '<path d="M3.5 7h9M17.5 7h3M3.5 17h3M11.5 17h9"/><circle cx="15" cy="7" r="2.2"/><circle cx="9" cy="17" r="2.2"/>',
    'zoom': '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.8-4.8M10.5 7.5v6M7.5 10.5h6"/>',
    'check': '<path d="m5 12.5 4.5 4.5L19 7.5"/>',
    'trash': '<path d="M4.5 7h15M9.5 7V4.5h5V7M6.5 7l1 13h9l1-13"/>',
    'phone': '<path d="M6.5 3.5h3l1.5 4-2 1.3a10.5 10.5 0 0 0 6.2 6.2l1.3-2 4 1.5v3a2 2 0 0 1-2.2 2A16.5 16.5 0 0 1 4.5 5.7a2 2 0 0 1 2-2.2z"/>',
    'mail': '<path d="M3.5 6h17v12h-17z"/><path d="m3.5 7 8.5 6.5L20.5 7"/>',
    'pin': '<path d="M12 21s-6.5-6.4-6.5-11.3a6.5 6.5 0 0 1 13 0C18.5 14.6 12 21 12 21z"/><circle cx="12" cy="9.8" r="2.3"/>',
    'clock': '<circle cx="12" cy="12" r="8.5"/><path d="M12 7.5V12l3 2"/>',
    'cash': '<path d="M2.5 7h19v10h-19z"/><circle cx="12" cy="12" r="2.4"/><path d="M5.5 10v4M18.5 10v4"/>',
    'store': '<path d="M4 9.5 5.5 4.5h13L20 9.5M4 9.5h16M5 9.5V20h14V9.5M10 20v-5.5h4V20"/>',
    'moon': '<path d="M19.5 14.6A8 8 0 1 1 9.4 4.5a6.4 6.4 0 0 0 10.1 10.1z"/>',
    'pause': '<path d="M9 6v12M15 6v12"/>',
    'play': '<path d="m8 5.5 11 6.5-11 6.5z"/>',
    'user': '<circle cx="12" cy="8.5" r="3.8"/><path d="M4.5 20c.8-3.8 3.8-6 7.5-6s6.7 2.2 7.5 6"/>',
    'sparkle': '<path d="M12 3.5c.7 4.6 2.6 6.6 7.5 8.5-4.9 1.9-6.8 3.9-7.5 8.5-.7-4.6-2.6-6.6-7.5-8.5 4.9-1.9 6.8-3.9 7.5-8.5z"/>',
    'search': '<circle cx="10.5" cy="10.5" r="6.5"/><path d="m20 20-4.8-4.8"/>',
    'eye': '<path d="M2.5 12S6 5.5 12 5.5 21.5 12 21.5 12 18 18.5 12 18.5 2.5 12 2.5 12z"/><circle cx="12" cy="12" r="2.8"/>',
    'gift': '<path d="M3.5 8.5h17v4h-17zM5 12.5h14V20H5zM12 8.5V20"/><path d="M12 8.5C10.5 5 7 4.5 7 6.6S10 8.5 12 8.5zM12 8.5c1.5-3.5 5-4 5-1.9S14 8.5 12 8.5z"/>',
    'tag': '<path d="M3.5 12.2V4.5h7.7l9.3 9.3-7.7 7.7z"/><circle cx="8" cy="9" r="1.4"/>',
    'bell': '<path d="M6.5 16.5V11a5.5 5.5 0 0 1 11 0v5.5l1.5 1.5h-14z"/><path d="M10 20.5h4"/>',
    'box': '<path d="m12 3.5 8 4v9l-8 4-8-4v-9z"/><path d="m4 7.5 8 4 8-4M12 11.5v9"/>',
    'star': '<path d="m12 3.8 2.5 5.2 5.7.8-4.1 4 1 5.6-5.1-2.7-5.1 2.7 1-5.6-4.1-4 5.7-.8z"/>',
    'tape': '<path d="M4 7.5h11a5 5 0 0 1 0 10H4z"/><path d="M8 7.5v3M11 7.5v2M14 7.5v3"/>',
}
_brand = {}


def icon(name, cls='icon'):
    if name in LINE:
        return (f'<svg class="{cls}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.3" '
                f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{LINE[name]}</svg>')
    if name not in _brand:
        svg = (ROOT / 'assets' / 'icons' / f'{name}.svg').read_text(encoding='utf-8')
        view_box = svg.split('viewBox="', 1)[1].split('"', 1)[0]
        paths = svg[svg.index('<path'):svg.rindex('</svg>')]
        _brand[name] = (view_box, paths)
    view_box, paths = _brand[name]
    return f'<svg class="{cls} icon-brand" viewBox="{view_box}" fill="currentColor" aria-hidden="true" focusable="false">{paths}</svg>'


def logo(cls='logo'):
    return f'<a class="{cls}" href="index.html" aria-label="{SITE_NAME}, accueil"><span class="logo-word">{SITE_NAME}</span></a>'


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------
PREVIEW_NOTE = {
    'whatsapp': 'Aperçu : ce site de démonstration n’est relié à aucun numéro WhatsApp.',
    'phone': 'Aperçu : ce site de démonstration ne publie aucun numéro de téléphone.',
}


def preview_btn(kind, label, cls='link-btn', with_icon=True):
    """Call or WhatsApp button shown as a preview: it opens no link, a click shows a short notice."""
    ic = icon('whatsapp-brands' if kind == 'whatsapp' else 'phone') if with_icon else ''
    return (f'<button class="{cls} is-preview" type="button" data-preview="{PREVIEW_NOTE[kind]}">'
            f'{ic}{label}<span class="preview-tag">aperçu</span></button>')


EXT = ' target="_blank" rel="noopener"'


def mad(n):
    return f'{n:,}'.replace(',', '&#8239;') + '&nbsp;MAD'


def mad_plain(n):
    return f'{n:,}'.replace(',', ' ') + ' MAD'


def file_hash(name):
    return hashlib.sha256((ROOT / name).read_bytes()).hexdigest()[:10]


def product_url(p):
    return f'produit-{p["slug"]}.html'


def split_words(text, cls='', start=0):
    """Wrap each word in a mask so CSS can reveal the line word by word. *word* = italic."""
    out, i = [], start
    for word in text.split():
        italic = word.startswith('*') and word.endswith('*')
        w = word.strip('*')
        inner = f'<em>{w}</em>' if italic else w
        out.append(f'<span class="w"><span style="--i:{i}">{inner}</span></span>')
        i += 1
    return f'<span class="{cls}">{" ".join(out)}</span>' if cls else ' '.join(out)


def kicker(text, cls=''):
    return f'<p class="kicker{" " + cls if cls else ""}">{text}</p>'


def section_head(kick, title, intro='', cls='', link=None, heading_id=None):
    intro_html = f'<p class="section-intro reveal">{intro}</p>' if intro else ''
    link_html = f'<a class="link-arrow reveal" href="{link[0]}">{link[1]} {icon("arrow")}</a>' if link else ''
    hid = f' id="{heading_id}"' if heading_id else ''
    return (f'<div class="section-head{" " + cls if cls else ""}"><div>{kicker(kick, "reveal")}'
            f'<h2 class="section-title split"{hid}>{split_words(title)}</h2>{intro_html}</div>{link_html}</div>')


def stock_total(p):
    return sum(p['stock'].values())


def badge_for(p):
    if stock_total(p) <= 4:
        return 'Dernières pièces'
    if p['new']:
        return 'Nouveau'
    if p['best']:
        return 'Best-seller'
    return ''


def heart_button(p, cls='heart-btn'):
    return (f'<button class="{cls}" type="button" data-wish="{p["slug"]}" aria-pressed="false" '
            f'aria-label="Ajouter « {escape(p["name"])} » aux favoris">{icon("heart")}</button>')


def img_src(name):
    vs = variants(name)
    return next((p for vw, _, p in vs if vw >= 800), vs[-1][2])


def swatches(p, current=None):
    """One colour: a dot and its name. Several: buttons that switch the card photos."""
    current = current or p['colors'][0]
    if len(p['colors']) == 1:
        c = p['colors'][0]
        return (f'<span class="card-swatches"><span class="sw" style="--sw:{COLORS[c][1]}" aria-hidden="true"></span>'
                f'<span class="sw-label">{COLORS[c][0]}</span></span>')
    btns = []
    for i, c in enumerate(p['colors']):
        im = imgs_of(p, c)
        second = (f' data-src2="{img_src(im[1])}" data-srcset2="{srcset(im[1])}"' if len(im) > 1 else '')
        btns.append(f'<button class="sw-btn" type="button" data-swatch="{c}" data-label="{escape(COLORS[c][0])}" '
                    f'data-src1="{img_src(im[0])}" data-srcset1="{srcset(im[0])}"{second} data-thumb="{smallest(im[0])}" '
                    f'aria-pressed="{"true" if c == current else "false"}" aria-label="{escape(COLORS[c][0])}">'
                    f'<span class="sw" style="--sw:{COLORS[c][1]}"></span></button>')
    return (f'<span class="card-swatches" role="group" aria-label="Couleurs de « {escape(p["name"])} »">{"".join(btns)}'
            f'<span class="sw-label" data-sw-label>{COLORS[current][0] if current != p["colors"][0] else str(len(p["colors"])) + " couleurs"}</span></span>')


def stars(r, cls='stars'):
    label = f'{r:.1f}'.replace('.', ',')
    return f'<span class="{cls}" style="--r:{r}" role="img" aria-label="Note : {label} sur 5"></span>'


def product_card(p, heading='h3', lazy=True, sizes='(max-width: 640px) 50vw, (max-width: 1100px) 33vw, 25vw', extra_cls='', hidden=False, color=None):
    color = color or p['colors'][0]
    imgs = imgs_of(p, color)
    url = product_url(p) + (f'?couleur={color}' if color != p['colors'][0] else '')
    badge = badge_for(p)
    badge_html = f'<span class="card-badge">{badge}</span>' if badge else ''
    second = picture(imgs[1], '', sizes, 'card-img card-img-2', lazy=True) if len(imgs) > 1 else ''
    sizes_avail = [s for s in p['stock']]
    quick = ''.join(
        f'<button class="qa-size" type="button" data-quick="{s}"{" disabled" if p["stock"][s] == 0 else ""} '
        f'aria-label="Ajouter « {escape(p["name"])} » en taille {s if s != "TU" else "unique"} au panier">{s if s != "TU" else "Taille unique"}</button>'
        for s in sizes_avail)
    data = (f'data-slug="{p["slug"]}" data-name="{escape(p["name"])}" data-cat="{p["cat"]}" data-price="{p["price"]}" '
            f'data-sizes="{" ".join(s for s in sizes_avail if p["stock"][s] > 0)}" '
            f'data-stock="{" ".join(f"{s}:{q}" for s, q in p["stock"].items())}" '
            f'data-colors="{" ".join(sorted({COLOR_FAMILY[c] for c in p["colors"]}))}" '
            f'data-color="{color}" data-color-label="{escape(COLORS[color][0])}" '
            f'data-new="{1 if p["new"] else 0}" data-pop="{p["pop"]}" data-order="{p["order"]}" '
            f'data-img="{smallest(imgs[0])}" data-url="{product_url(p)}"'
            + (f' data-color-url="?couleur={color}"' if color != p['colors'][0] else ''))
    return (f'<article class="card reveal{" " + extra_cls if extra_cls else ""}" {data}{" hidden" if hidden else ""}>'
            f'<div class="card-media"><a class="card-link" href="{url}" tabindex="-1" aria-hidden="true">'
            f'{picture(imgs[0], p["name"], sizes, "card-img card-img-1", lazy=lazy)}{second}</a>{badge_html}{heart_button(p)}'
            f'<button class="qv-btn" type="button" data-qv="{p["slug"]}" aria-haspopup="dialog" aria-label="Aperçu rapide de « {escape(p["name"])} »">{icon("eye")}<span>Aperçu</span></button>'
            f'<div class="quick-add" role="group" aria-label="Ajout rapide, choisir la taille"><span class="qa-label">Ajout rapide</span><div class="qa-sizes">{quick}</div></div></div>'
            f'<div class="card-info"><{heading} class="card-name"><a href="{url}">{p["name"]}</a></{heading}>'
            f'<p class="card-price">{mad(p["price"])}</p>'
            f'<p class="card-meta">{p["material"]}</p>{swatches(p, color)}</div></article>')


# ---------------------------------------------------------------------------
# Page shell
# ---------------------------------------------------------------------------
NAV = [('boutique', 'Boutique', 'boutique.html'), ('nouveautes', 'Nouveautés', 'boutique.html?nouveautes=1'),
       ('lookbook', 'Lookbook', 'lookbook.html'), ('a-propos', 'La Maison', 'a-propos.html'), ('contact', 'Contact', 'contact.html')]


def head(slug, title, description, preload=None, extra_head=''):
    page_url = SITE_URL + ('' if slug == 'index' else f'{slug}.html')
    full_title = f'{title} | {SITE_NAME}' if slug != 'index' else f'{SITE_NAME} | Mode féminine & modest fashion à Casablanca'
    share = SITE_URL + SHARE_IMAGE + (f'?v={file_hash(SHARE_IMAGE)}' if (ROOT / SHARE_IMAGE).exists() else '')
    tags = [
        '<meta charset="utf-8">',
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">',
        '<meta http-equiv="Content-Security-Policy" content="form-action &#39;self&#39;">',   # the search form opens recherche.html
    ]
    if DEMO:
        tags.append('<meta name="robots" content="noindex,nofollow">')
    tags += [
        f'<title>{escape(full_title)}</title>',
        f'<meta name="description" content="{escape(description)}">',
        f'<link rel="canonical" href="{page_url}">',
        '<meta property="og:type" content="website">',
        f'<meta property="og:site_name" content="{SITE_NAME}">',
        f'<meta property="og:title" content="{escape(full_title)}">',
        f'<meta property="og:description" content="{escape(description)}">',
        f'<meta property="og:url" content="{page_url}">',
        f'<meta property="og:image" content="{share}">',
        '<meta property="og:image:type" content="image/jpeg">',
        '<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">',
        f'<meta property="og:image:alt" content="{SITE_NAME} : abayas, robes et kimonos, Casablanca">',
        '<meta property="og:locale" content="fr_MA">',
        '<meta name="twitter:card" content="summary_large_image">',
        f'<meta name="twitter:title" content="{escape(full_title)}">',
        f'<meta name="twitter:description" content="{escape(description)}">',
        f'<meta name="twitter:image" content="{share}">',
        '<meta name="theme-color" content="#F6F1E9">',
        '<link rel="icon" href="favicon.svg" type="image/svg+xml">',
        '<link rel="icon" href="favicon-32.png" sizes="32x32" type="image/png">',
        '<link rel="apple-touch-icon" href="apple-touch-icon.png">',
        '<link rel="manifest" href="site.webmanifest">',
        '<link rel="preload" href="assets/fonts/cormorant-latin-var.woff2" as="font" type="font/woff2" crossorigin>',
        '<link rel="preload" href="assets/fonts/jost-latin-var.woff2" as="font" type="font/woff2" crossorigin>',
        # Italic too: page titles set words in italic, and a late italic re-wraps them (layout shift)
        '<link rel="preload" href="assets/fonts/cormorant-italic-latin-var.woff2" as="font" type="font/woff2" crossorigin>',
    ]
    if preload:
        for name, media, sizes in preload:
            m = f' media="{media}"' if media else ''
            tags.append(f'<link rel="preload" as="image" imagesrcset="{srcset(name)}" imagesizes="{sizes}"{m} fetchpriority="high">')
    tags += [
        f'<link rel="stylesheet" href="style.css?v={file_hash("style.css")}">',
        f'<script src="app.js?v={file_hash("app.js")}" defer></script>',
        '<script>document.documentElement.classList.add("js")</script>',
    ]
    return '\n'.join(tags) + extra_head


ANNOUNCE = [f'Livraison offerte dès {mad(FREE_SHIPPING_FROM)} partout au Maroc', 'Paiement à la livraison, en espèces ou par carte',
            f'Échanges et retours sous {RETURNS_DAYS} jours']


MEGA_PICKS = [('Nouveautés', 'boutique.html?nouveautes=1'), ('Best-sellers', 'boutique.html?tri=popularite'),
              ('Moins de 500 MAD', 'boutique.html?prix-max=500'), ('Le lookbook', 'lookbook.html'), ('Le journal', 'journal.html')]


def mega_menu():
    counts = {k: sum(1 for p in PRODUCTS if p['cat'] == k) for k, _, _ in CATEGORIES}
    cats = ''.join(f'<li><a href="boutique.html?categorie={k}"><span>{n}</span><sup>{counts[k]}</sup></a></li>' for k, n, _ in CATEGORIES)
    picks = ''.join(f'<li><a href="{h}">{t}</a></li>' for t, h in MEGA_PICKS)
    fams = ''.join(f'<li><a href="boutique.html?couleur={k}"><span class="sw" style="--sw:{c}" aria-hidden="true"></span>{n}</a></li>'
                   for k, n, c in FAMILIES)
    return f'''<div class="mega" id="mega" hidden data-mega>
    <div class="mega-inner">
      <div class="mega-col mega-cats"><p class="mega-label">Catégories</p><ul>{cats}</ul>
        <a class="link-arrow" href="boutique.html">Toute la boutique {icon('arrow')}</a></div>
      <div class="mega-col"><p class="mega-label">Sélections</p><ul class="mega-list">{picks}</ul></div>
      <div class="mega-col"><p class="mega-label">Par couleur</p><ul class="mega-list mega-colors">{fams}</ul></div>
      <a class="mega-feature" href="boutique.html?nouveautes=1">
        <span class="mega-img">{picture('lb-porte', '', '22vw')}</span>
        <span class="mega-cap"><span class="mega-label">Hiver {YEAR}</span><span class="mega-title">La nouvelle <em>collection</em></span></span>
      </a>
    </div>
  </div>'''


def header(active, overlay=False):
    cur = ' aria-current="page"'
    items = []
    for i, (key, label, href) in enumerate(NAV):
        link = f'<a class="nav-link" href="{href}"{cur if key == active else ""}>{label}</a>'
        if key == 'boutique':
            items.append(f'<li class="has-mega" style="--i:{i}">{link}<button class="mega-toggle" type="button" aria-expanded="false" aria-controls="mega" '
                         f'aria-label="Catégories de la boutique" data-mega-toggle>{icon("chevron-down")}</button></li>')
        else:
            items.append(f'<li style="--i:{i}">{link}</li>')
    msgs = ''.join(f'<p class="announce-msg{" is-on" if i == 0 else ""}">{m}</p>' for i, m in enumerate(ANNOUNCE))
    search = (f'<a class="hdr-btn hdr-search{{}}" href="recherche.html" data-search-open aria-label="Rechercher" aria-haspopup="dialog">'
              f'{icon("search")}<span class="hdr-label">Rechercher</span></a>')
    return f'''<a class="skip-link" href="#main">Aller au contenu</a>
<div class="announce" data-announce aria-label="Informations">{msgs}</div>
<header class="site-header{" is-overlay" if overlay else ""}" id="site-header">
  <div class="header-inner">
    <div class="header-start">
      <button class="burger" id="burger" type="button" aria-controls="menu" aria-expanded="false" aria-label="Ouvrir le menu"><span></span><span></span></button>
      {search.format(' hdr-search-m')}
      <nav class="main-nav" aria-label="Navigation principale"><ul>{''.join(items)}</ul></nav>
    </div>
    {logo()}
    <div class="header-actions">
      {search.format(' hdr-search-d')}
      <a class="hdr-btn hdr-wish" href="favoris.html" aria-label="Favoris : 0" data-wish-link>{icon('heart')}<span class="hdr-label">Favoris</span><span class="count" data-wish-count>0</span></a>
      <button class="hdr-btn hdr-bag" type="button" id="bag-btn" aria-controls="cart" aria-haspopup="dialog" aria-expanded="false" aria-label="Panier : 0 article">{icon('bag')}<span class="hdr-label">Panier</span><span class="count" data-cart-count>0</span></button>
    </div>
  </div>
  {mega_menu()}
</header>
{mobile_menu(active)}'''


def mobile_menu(active):
    links = []
    for i, (key, label, href) in enumerate(NAV + [('journal', 'Le journal', 'journal.html'), ('faq', 'FAQ', 'faq.html'), ('favoris', 'Mes favoris', 'favoris.html')]):
        sub = ''
        if key == 'boutique':
            sub = '<ul class="menu-sub">' + ''.join(f'<li><a href="boutique.html?categorie={k}">{n}</a></li>' for k, n, _ in CATEGORIES) + '</ul>'
        links.append(f'<li style="--i:{i}"><a href="{href}"{" aria-current=page" if key == active else ""}>{label}</a>{sub}</li>')
    return f'''<div class="menu" id="menu" hidden>
  <div class="menu-inner">
    <ul class="menu-links">{''.join(links)}</ul>
    <div class="menu-foot">
      <p><a href="suivi.html">{icon('box')}Suivre ma commande</a></p>
      <p>{ADDRESS[0]}, {ADDRESS[1]}</p>
      <p>{preview_btn('whatsapp', 'WhatsApp', 'plain-btn')} · {preview_btn('phone', 'Téléphone', 'plain-btn', with_icon=False)}</p>
    </div>
  </div>
</div>'''


def newsletter():
    attrs, hidden = netlify_attrs('newsletter')
    return f'''<section class="newsletter section" aria-labelledby="nl-title">
  <div class="container nl-grid">
    <div>
      {kicker('La lettre', 'reveal')}
      <h2 class="nl-title split" id="nl-title">{split_words('Une lettre, *une fois* par mois.')}</h2>
      <p class="reveal nl-lead">Nouvelles collections, ventes privées et coulisses de l’atelier. Rien de plus, promis.</p>
    </div>
    <form class="nl-form reveal" id="newsletter-form" data-form="newsletter"{attrs} data-success="Merci ! Site de démonstration : aucune inscription n’est enregistrée." novalidate>
      {hidden}
      <div class="field nl-field"><label for="n-email">Votre e-mail</label>
        <div class="nl-row"><input id="n-email" name="email" type="email" autocomplete="email" placeholder="prenom@exemple.com" required data-rule="email" aria-describedby="n-email-error">
        <button class="btn btn-ink" type="submit">S’inscrire</button></div>
        <span class="field-error" id="n-email-error"></span></div>
      <p class="form-banner" role="alert" hidden>Vérifiez votre adresse e-mail.</p>
      <div class="form-success" role="status" tabindex="-1" hidden></div>
      <p class="form-note">En vous inscrivant, vous acceptez de recevoir notre lettre. Désinscription en un clic. <a href="mentions.html#donnees">Confidentialité</a></p>
    </form>
  </div>
</section>'''


def footer(popup=True):
    shop = ''.join(f'<li><a href="boutique.html?categorie={k}">{n}</a></li>' for k, n, _ in CATEGORIES)
    hrs = ''.join(f'<li><span>{d}</span><span>{h}</span></li>' for d, h in HOURS)
    return f'''<footer class="site-footer">
  <div class="container footer-grid">
    <div class="footer-brand">
      <p class="footer-tag">{TAGLINE}.</p>
      <p>Abayas, robes, kimonos et ensembles dessinés à Casablanca, pour les femmes qui aiment la pudeur avec allure.</p>
      <p class="footer-insta">{icon('instagram-brands')}<span>{INSTAGRAM}</span></p>
    </div>
    <nav aria-label="La boutique"><h2 class="footer-heading">La boutique</h2><ul class="footer-links"><li><a href="boutique.html?nouveautes=1">Nouveautés</a></li>{shop}<li><a href="lookbook.html">Lookbook</a></li><li><a href="journal.html">Le journal</a></li></ul></nav>
    <nav aria-label="Aide"><h2 class="footer-heading">Aide</h2><ul class="footer-links">
      <li><a href="suivi.html">Suivre ma commande</a></li><li><a href="faq.html#livraison">Livraison</a></li><li><a href="faq.html#retours">Échanges &amp; retours</a></li>
      <li><a href="faq.html#tailles">Guide des tailles</a></li><li><a href="faq.html">Questions fréquentes</a></li><li><a href="contact.html">Contact</a></li></ul></nav>
    <div><h2 class="footer-heading">La boutique de Gauthier</h2>
      <ul class="footer-contact">
        <li>{icon('pin')}<span>{ADDRESS[0]}<br>{ADDRESS[1]}</span></li>
        <li>{icon('phone')}{preview_btn('phone', 'Téléphone', 'plain-btn', with_icon=False)}</li>
        <li>{icon('whatsapp-brands')}{preview_btn('whatsapp', 'Écrire sur WhatsApp', 'plain-btn', with_icon=False)}</li>
      </ul>
      <ul class="footer-hours">{hrs}</ul>
    </div>
  </div>
  <p class="footer-word" aria-hidden="true">{SITE_NAME}</p>
  <div class="container footer-bottom">
    <p>© <span data-year>{YEAR}</span> {SITE_NAME} · Casablanca</p>
    <p class="footer-credit">{FOOTER_CREDIT}</p>
    <p><a href="mentions.html">Mentions légales &amp; crédits</a></p>
  </div>
</footer>
<button class="wa-float is-preview" type="button" data-preview="{PREVIEW_NOTE['whatsapp']}" aria-label="WhatsApp (aperçu)">{icon('whatsapp-brands')}<span class="preview-tag" aria-hidden="true">aperçu</span></button>
<div class="toast" role="status" aria-live="polite" data-toast><span data-toast-msg></span><button class="toast-action" type="button" data-toast-action hidden></button></div>
{cart_drawer()}
{search_dialog()}
{quick_view_dialog()}
{popup_dialog() if popup else ''}'''


def search_dialog():
    chips = ''.join(f'<li><button class="chip-btn" type="button" data-search-term="{t}">{t}</button></li>'
                    for t in ['Abaya', 'Kimono', 'Satin', 'Lin', 'Brodée', 'Foulard', 'Rose poudré'])
    return f'''<dialog class="search" id="search" aria-labelledby="search-title">
  <div class="search-inner">
    <h2 class="sr-only" id="search-title">Rechercher</h2>
    <form class="search-form" action="recherche.html" method="get" role="search" data-search-form>
      <label class="sr-only" for="search-input">Rechercher une pièce</label>
      {icon('search', 'icon search-icon')}
      <input id="search-input" name="q" type="search" autocomplete="off" spellcheck="false" placeholder="Abaya, satin, kimono…" maxlength="60"
        role="combobox" aria-expanded="false" aria-controls="search-list" aria-autocomplete="list" aria-describedby="search-help">
      <button class="icon-btn" type="button" data-search-close aria-label="Fermer la recherche">{icon('close')}</button>
    </form>
    <p class="sr-only" id="search-help">Les suggestions s’affichent pendant la saisie. Flèches pour les parcourir, Entrée pour ouvrir.</p>
    <p class="sr-only" role="status" aria-live="polite" data-search-status></p>
    <div class="search-body">
      <div class="search-hints" data-search-hints><p class="search-label">Recherches fréquentes</p><ul class="search-chips">{chips}</ul></div>
      <ul class="search-list" id="search-list" role="listbox" aria-label="Suggestions" data-search-list hidden></ul>
      <div class="search-empty" data-search-empty hidden>
        <p class="search-empty-title">Aucun résultat</p>
        <p>Aucune pièce ne correspond à « <span data-search-q></span> ». Essayez « abaya », « satin » ou « foulard ».</p>
      </div>
      <a class="link-arrow search-all" href="recherche.html" data-search-all hidden>Voir tous les résultats {icon('arrow')}</a>
    </div>
  </div>
</dialog>'''


def quick_view_dialog():
    return f'''<dialog class="modal qv" id="quick-view" aria-labelledby="qv-title">
  <div class="qv-grid">
    <div class="qv-media">
      <div class="qv-main"><img data-qv-img alt="" width="600" height="800" decoding="async"></div>
      <ol class="qv-thumbs" data-qv-thumbs aria-label="Photos"></ol>
    </div>
    <div class="qv-info">
      <button class="icon-btn qv-close" type="button" data-modal-close aria-label="Fermer l’aperçu">{icon('close')}</button>
      <p class="kicker" data-qv-kicker></p>
      <h2 class="qv-title" id="qv-title" data-qv-name>Aperçu</h2>
      <p class="qv-price" data-qv-price></p>
      <p class="qv-rating" data-qv-rating></p>
      <form class="qv-form" data-qv-form novalidate>
        <fieldset class="opt-group" data-qv-color-group><legend>Couleur : <strong data-qv-color-name></strong></legend><div class="color-opts" data-qv-colors></div></fieldset>
        <fieldset class="opt-group" data-qv-size-group><legend>Taille : <strong data-qv-size-name>à choisir</strong></legend><div class="size-opts" data-qv-sizes></div>
          <p class="opt-error" data-qv-size-error role="alert" hidden>Choisissez votre taille.</p></fieldset>
        <p class="stock" data-qv-stock><span class="stock-dot" aria-hidden="true"></span><span data-qv-stock-text></span></p>
        <button class="btn btn-ink btn-block btn-add" type="submit" data-qv-add>{icon('bag')}<span>Ajouter au panier</span></button>
      </form>
      <a class="link-arrow qv-link" href="boutique.html" data-qv-link>Voir la fiche complète {icon('arrow')}</a>
    </div>
  </div>
</dialog>'''


def popup_dialog():
    attrs, hidden = netlify_attrs('bienvenue')
    return f'''<dialog class="modal popup" id="nl-popup" aria-labelledby="pop-title" aria-describedby="pop-lead" data-popup>
  <div class="popup-grid">
    <div class="popup-media" aria-hidden="true">{picture('lb-soie', '', '(max-width: 700px) 1px, 320px', 'popup-img')}</div>
    <div class="popup-body">
      <button class="icon-btn popup-close" type="button" data-modal-close aria-label="Fermer">{icon('close')}</button>
      <p class="kicker">Bienvenue chez {SITE_NAME}</p>
      <h2 class="popup-title" id="pop-title">−10&nbsp;% sur votre <em>première commande</em></h2>
      <p class="popup-lead" id="pop-lead">Inscrivez-vous à notre lettre mensuelle : votre code s’affiche aussitôt et s’applique tout seul à la commande.</p>
      <form class="popup-form" id="popup-form" data-form="bienvenue"{attrs} data-success="Merci ! Site de démonstration : aucune inscription n’est enregistrée." novalidate>
        {hidden}<input type="hidden" name="source" value="Pop-up de bienvenue">
        <div class="field nl-field"><label for="p-email">Votre e-mail</label>
          <div class="nl-row"><input id="p-email" name="email" type="email" autocomplete="email" placeholder="prenom@exemple.com" required data-rule="email" aria-describedby="p-email-error">
          <button class="btn btn-ink" type="submit">Recevoir mon code</button></div>
          <span class="field-error" id="p-email-error"></span></div>
        <p class="form-banner" role="alert" hidden>Vérifiez votre adresse e-mail.</p>
        <div class="form-success" role="status" tabindex="-1" hidden></div>
      </form>
      <div class="popup-code" data-popup-code hidden>
        <p class="popup-code-label">Votre code de bienvenue</p>
        <p class="popup-code-value"><strong>{WELCOME_CODE}</strong><button class="link-btn" type="button" data-copy="{WELCOME_CODE}">Copier</button></p>
        <p class="popup-code-note">Il est déjà enregistré : il s’appliquera à votre commande.</p>
      </div>
      <button class="link-btn popup-no" type="button" data-modal-close>Non merci</button>
    </div>
  </div>
</dialog>'''


def cart_drawer():
    return f'''<dialog class="drawer" id="cart" aria-labelledby="cart-title" data-free-from="{FREE_SHIPPING_FROM}" data-bundle="{BUNDLE_DISCOUNT}">
  <div class="drawer-inner">
    <div class="drawer-head">
      <h2 class="drawer-title" id="cart-title" tabindex="-1">Votre panier <span data-cart-title-count></span></h2>
      <button class="icon-btn" type="button" data-drawer-close aria-label="Fermer le panier">{icon('close')}</button>
    </div>
    <div class="ship-meter" data-ship-meter>
      <p class="ship-text" data-ship-text></p>
      <div class="ship-bar" role="progressbar" aria-label="Progression vers la livraison offerte" aria-valuemin="0" aria-valuemax="{FREE_SHIPPING_FROM}" aria-valuenow="0" data-ship-bar><span></span></div>
    </div>
    <div class="cart-empty" data-cart-empty>
      <p class="cart-empty-title">Votre panier est vide.</p>
      <p>Laissez-vous tenter par la nouvelle collection.</p>
      <a class="btn btn-ink" href="boutique.html">Découvrir la boutique {icon('arrow')}</a>
    </div>
    <ul class="cart-list" data-cart-list aria-label="Articles du panier"></ul>
    <div class="cart-foot" data-cart-foot hidden>
      <div class="sum-row"><span>Sous-total</span><span data-cart-subtotal></span></div>
      <div class="sum-row sum-discount" data-cart-bundle-row hidden><span>Remise look (−{BUNDLE_DISCOUNT}&nbsp;%)</span><span data-cart-bundle></span></div>
      <p class="cart-note">{icon('cash')}Paiement à la livraison · Livraison dès {mad(MIN_FEE)}, calculée à l’étape suivante</p>
      <a class="btn btn-ink btn-block" href="commande.html" data-checkout-link>Passer commande {icon('arrow')}</a>
      <button class="link-btn" type="button" data-drawer-close>Continuer mes achats</button>
    </div>
  </div>
  <template id="cart-item-tpl"><li class="cart-item"><a class="ci-thumb"><img alt="" width="96" height="128" loading="lazy" decoding="async"></a>
    <div class="ci-info"><p class="ci-name"><a></a></p><p class="ci-variant"></p><p class="ci-bundle" hidden>{icon('sparkle')}<span></span></p><p class="ci-unit"></p>
      <div class="qty"><button class="qty-btn" type="button" data-qty="-1">{icon('minus')}</button><span class="qty-val" aria-live="polite"></span><button class="qty-btn" type="button" data-qty="1">{icon('plus')}</button></div></div>
    <div class="ci-side"><p class="ci-line"></p><button class="ci-remove" type="button" data-remove>Retirer</button></div></li></template>
</dialog>'''


def french_spacing(html):
    """No line break inside « … » or before ? and ! (French typography)."""
    return (html.replace('« ', '«\u00a0').replace(' »', '\u00a0»')
                .replace(' ?', '\u00a0?').replace(' !', '\u00a0!'))


def write(slug, title, description, body, active=None, preload=None, extra_head='', overlay=False, base_href=None, body_cls='', popup=True):
    head_html = head(slug, title, description, preload, extra_head)
    if base_href is not None:
        viewport = '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        base = ('<script>if(location.protocol!=="file:"){var b=document.createElement("base");'
                f'b.href={json.dumps(base_href)};document.head.appendChild(b)}}</script>')
        head_html = head_html.replace(viewport, viewport + '\n' + base, 1)
    html = f'''<!doctype html>
<html lang="fr">
<head>
{head_html}
</head>
<body class="page-{slug.split("-")[0] if slug.startswith(("produit-", "journal-")) else slug}{" " + body_cls if body_cls else ""}" data-catalog="{CATALOG}?v={file_hash(CATALOG)}">
{header(active if active is not None else slug, overlay)}
<main id="main">
{body}
</main>
{footer(popup)}
</body>
</html>
'''
    html = french_spacing(html)
    (ROOT / f'{slug}.html').write_text(html, encoding='utf-8')


# ---------------------------------------------------------------------------
# Forms
# ---------------------------------------------------------------------------
def netlify_attrs(name):
    if FORMS != 'netlify':
        return '', ''
    attrs = f' name="{name}" method="POST" data-netlify="true" netlify-honeypot="bot-field" data-submit="netlify"'
    hidden = (f'<input type="hidden" name="form-name" value="{name}">'
              '<p class="hp-field" hidden><label>Ne pas remplir ce champ : <input name="bot-field" tabindex="-1" autocomplete="off"></label></p>')
    return attrs, hidden


def field(id_, label, control, optional=False, cls='', hint=''):
    opt = ' <span class="optional">(facultatif)</span>' if optional else ''
    hint_html = f'<span class="field-hint" id="{id_}-hint">{hint}</span>' if hint else ''
    return (f'<div class="field{" " + cls if cls else ""}"><label for="{id_}">{label}{opt}</label>{control}{hint_html}'
            f'<span class="field-error" id="{id_}-error"></span></div>')


def desc_by(id_, hint=False):
    return f'aria-describedby="{id_}-error{" " + id_ + "-hint" if hint else ""}"'


FORM_NOTE = 'Site de démonstration : rien n’est envoyé, vos informations ne quittent pas votre navigateur.'


# ---------------------------------------------------------------------------
# Shared sections
# ---------------------------------------------------------------------------
def marquee(items=None, cls=''):
    items = items or [n for _, n, _ in CATEGORIES] + ['Fait à Casablanca']
    row = ''.join(f'<span class="mq-item">{t}</span><span class="mq-star" aria-hidden="true">{icon("sparkle")}</span>' for t in items)
    return (f'<section class="marquee{" " + cls if cls else ""}" aria-label="{escape(", ".join(items))}">'
            f'<div class="mq-track" aria-hidden="true"><div class="mq-row">{row}</div><div class="mq-row">{row}</div></div></section>')


VALUES = [
    ('gem', 'Qualité', 'Crêpes, satins, lins et soies choisis pour leur tombé, finitions contrôlées pièce par pièce dans notre atelier de Casablanca.'),
    ('truck', 'Livraison partout au Maroc', f'En 24 à 72 h, de Tanger à Dakhla. Offerte dès {mad(FREE_SHIPPING_FROM)}, et vous payez à la livraison.'),
    ('return', f'Retours sous {RETURNS_DAYS} jours', 'Une taille à ajuster ? Échange ou remboursement, simplement, sans justification.'),
]


def values_section(cls=''):
    cols = ''.join(f'<li class="value reveal"><span class="value-icon">{icon(ic)}</span><h3>{t}</h3><p>{d}</p></li>' for ic, t, d in VALUES)
    return f'''<section class="values section{" " + cls if cls else ""}" aria-label="Nos engagements">
  <div class="container"><ul class="values-grid" data-stagger="0.12">{cols}</ul></div>
</section>'''


def breadcrumbs(items):
    parts = []
    for i, (label, href) in enumerate(items):
        if href and i < len(items) - 1:
            parts.append(f'<a href="{href}">{label}</a>')
        else:
            parts.append(f'<span aria-current="page">{label}</span>')
    return f'<nav class="crumbs" aria-label="Fil d’Ariane">{"<span aria-hidden=true>/</span>".join(parts)}</nav>'


def page_hero(crumb_items, kick, title, intro='', img=None, alt='', cls=''):
    media = ''
    if img:
        media = f'<div class="ph-media img-reveal">{picture(img, alt, "(max-width: 900px) 100vw, 50vw", lazy=False, priority=True)}</div>'
    return f'''<section class="page-hero{" has-media" if img else ""}{" " + cls if cls else ""}">
  <div class="container ph-grid">
    <div class="ph-text">
      {breadcrumbs(crumb_items)}
      {kicker(kick, 'anim anim-1')}
      <h1 class="page-title split">{split_words(title)}</h1>
      {f'<p class="page-intro anim anim-3">{intro}</p>' if intro else ''}
    </div>
    {media}
  </div>
</section>'''


def size_guide_dialog():
    rows = ''.join(f'<tr><th scope="row">{s}</th><td>{fr}</td><td>{c}</td><td>{h}</td><td>{l}</td></tr>' for s, fr, c, h, l in SIZE_GUIDE)
    return f'''<dialog class="modal" id="size-guide" aria-labelledby="sg-title">
  <div class="modal-inner">
    <div class="modal-head"><h2 class="modal-title" id="sg-title">Guide des tailles</h2>
      <button class="icon-btn" type="button" data-modal-close aria-label="Fermer le guide des tailles">{icon('close')}</button></div>
    <p class="modal-lead">Mesures du corps, en centimètres. Entre deux tailles ? Nos abayas et kimonos sont amples : prenez la plus petite.</p>
    {size_table(rows)}
    <ul class="sg-tips">
      <li><strong>Poitrine</strong> : mesurez à l’endroit le plus fort, mètre bien horizontal.</li>
      <li><strong>Hanches</strong> : à l’endroit le plus large, pieds joints.</li>
      <li><strong>Longueur</strong> : de l’épaule au sol, pour une abaya portée avec des talons plats.</li>
    </ul>
    <p class="modal-foot">Un doute ? {preview_btn('whatsapp', 'Demandez-nous conseil sur WhatsApp', 'link-btn', with_icon=False)}</p>
  </div>
</dialog>'''


def size_table(rows):
    return (f'<div class="table-wrap"><table class="size-table"><caption class="sr-only">Correspondance des tailles</caption>'
            f'<thead><tr><th scope="col">Taille</th><th scope="col">Équivalent FR</th><th scope="col">Poitrine</th><th scope="col">Hanches</th><th scope="col">Longueur abaya</th></tr></thead>'
            f'<tbody>{rows}</tbody></table></div>')


def lightbox():
    return f'''<dialog class="lightbox" id="lightbox" aria-label="Image agrandie">
  <button class="icon-btn lb-close" type="button" data-lightbox-close aria-label="Fermer l’image">{icon('close')}</button>
  <button class="icon-btn lb-nav lb-prev" type="button" data-lightbox-prev aria-label="Image précédente">{icon('chevron-left')}</button>
  <figure><img alt=""><figcaption class="lb-caption"></figcaption></figure>
  <button class="icon-btn lb-nav lb-next" type="button" data-lightbox-next aria-label="Image suivante">{icon('chevron-right')}</button>
</dialog>'''


# ---------------------------------------------------------------------------
# Pages
# ---------------------------------------------------------------------------
INSTA = [('detail-broderie', 'Manche brodée d’une abaya indigo'), ('rack-minimal', 'Portant minimaliste, chapeau et panier'),
         ('p-etole-1', 'Étoles frangées sur une chaise blanche'), ('lb-kimono-dos', 'Kimono sable vu de dos'),
         ('lb-porte', 'Robe fluide sous une arche'), ('p-creoles-1', 'Créoles dorées sur une pierre blanche')]


def build_index():
    # The <video> is created by app.js (desktop only, never with reduced motion or Save-Data): an empty
    # video element in the HTML holds back the page's load event in WebKit.
    video_data = ''.join(f' data-video-{t.split("/")[1]}="{f}"' for f, t in HERO_VIDEO)
    new = [p for p in PRODUCTS if p['new']]
    best = [BY_SLUG[s] for s in ('abaya-perle', 'robe-celeste', 'kimono-sable', 'ensemble-cape')]
    hcards = ''.join(
        f'<li class="hs-item"><span class="hs-num">{i:02d}</span>{product_card(p, sizes="(max-width: 700px) 78vw, 30vw", extra_cls="card-xl")}</li>'
        for i, p in enumerate(new, 1))
    counts = {k: sum(1 for p in PRODUCTS if p['cat'] == k) for k, _, _ in CATEGORIES}
    cat_imgs = {'abayas': 'cat-abayas', 'robes': 'cat-robes', 'kimonos': 'cat-kimonos', 'ensembles': 'cat-ensembles', 'accessoires': 'cat-accessoires'}
    cat_tiles = ''.join(
        f'<li class="cat cat-{k}"><a class="cat-link" href="boutique.html?categorie={k}">'
        f'<span class="cat-media img-reveal">{picture(cat_imgs[k], "", "(max-width: 700px) 100vw, 40vw")}</span>'
        f'<span class="cat-text"><span class="cat-name">{n}</span><span class="cat-count">{counts[k]} pièces</span>'
        f'<span class="cat-desc">{d}</span><span class="cat-go">Découvrir {icon("arrow")}</span></span></a></li>'
        for k, n, d in CATEGORIES)
    insta = ''.join(f'<li class="reveal"><a class="insta-tile" href="lookbook.html" aria-label="{escape(alt)} (voir le lookbook)">'
                    f'{picture(img, alt, "(max-width: 700px) 50vw, 17vw")}<span class="insta-over" aria-hidden="true">{icon("instagram-brands")}</span></a></li>'
                    for img, alt in INSTA)
    title = split_words('L’élégance *au* *clair* *de* *lune.*')
    body = f'''<section class="hero" aria-label="Nouvelle collection">
  <div class="hero-media" aria-hidden="true" data-hero-media{video_data}>
    <picture>
      <source media="(max-width: 767px)" srcset="{srcset(HERO_MOBILE)}" sizes="100vw">
      {picture(HERO_POSTER, '', '100vw', 'hero-poster', lazy=False, priority=True)}
    </picture>
  </div>
  <div class="hero-shade" aria-hidden="true"></div>
  <div class="container hero-inner">
    <p class="hero-kicker anim anim-1"><span>Collection Hiver {YEAR}</span><span class="dot" aria-hidden="true"></span><span>Casablanca</span></p>
    <h1 class="hero-title split">{title}</h1>
    <div class="hero-bottom anim anim-3">
      <p class="hero-lead">Abayas, robes et kimonos aux lignes pures, pour celles qui aiment la pudeur avec allure.</p>
      <a class="btn btn-light" href="boutique.html">Découvrir la collection {icon('arrow')}</a>
    </div>
  </div>
  <button class="hero-toggle anim anim-4" type="button" data-video-toggle hidden aria-label="Mettre la vidéo en pause">{icon('pause', 'icon i-pause')}{icon('play', 'icon i-play')}</button>
  <a class="hero-scroll anim anim-4" href="#manifeste" aria-label="Défiler vers la suite"><span>Défiler</span><i aria-hidden="true"></i></a>
</section>

<section class="manifesto section" id="manifeste" aria-label="La maison">
  <div class="container manifesto-inner">
    <p class="kicker reveal">{icon('moon', 'icon kicker-icon')}Tiziri · ⵜⵉⵣⵉⵔⵉ</p>
    <p class="manifesto-text split-scroll" data-split-scroll>« Tiziri » signifie <em>clair de lune</em> en tamazight. Une lumière douce, jamais crue&#8239;: c’est ainsi que nous dessinons chaque pièce, entre pudeur et modernité.</p>
    <a class="link-arrow reveal" href="a-propos.html">L’histoire de la maison {icon('arrow')}</a>
  </div>
</section>

<section class="hscroll" data-hscroll aria-labelledby="new-title">
  <div class="hs-sticky">
    <div class="container hs-head">
      <div>{kicker('Hiver ' + str(YEAR), 'reveal')}<h2 class="section-title split" id="new-title">{split_words('Nouvelle *collection*')}</h2></div>
      <div class="hs-side reveal"><p>{len(new)} pièces, en éditions limitées.</p><div class="hs-progress" aria-hidden="true"><span data-hs-bar></span></div>
        <a class="link-arrow" href="boutique.html?nouveautes=1">Tout voir {icon('arrow')}</a></div>
    </div>
    <div class="hs-viewport" data-hs-viewport>
      <ol class="hs-track" data-hs-track>{hcards}
        <li class="hs-item hs-end"><a class="hs-end-link" href="boutique.html?nouveautes=1"><span class="hs-end-title">Toute la<br><em>nouvelle collection</em></span><span class="hs-end-go">{icon('arrow')}</span></a></li>
      </ol>
    </div>
  </div>
</section>

{marquee()}

<section class="categories section" aria-labelledby="cat-title">
  <div class="container">
    {section_head('Les essentiels', 'Par *catégorie*', heading_id='cat-title', link=('boutique.html', 'Toute la boutique'))}
    <ul class="cat-grid">{cat_tiles}</ul>
  </div>
</section>

<section class="bestsellers section tint" aria-labelledby="best-title">
  <div class="container">
    {section_head('Les plus aimées', 'Nos *best-sellers*', 'Les pièces que vous nous redemandez chaque saison, réassorties avec soin.', heading_id='best-title', link=('boutique.html?tri=popularite', 'Voir les incontournables'))}
    <div class="product-grid" data-stagger="0.1">{''.join(product_card(p) for p in best)}</div>
  </div>
</section>

<section class="lb-teaser" aria-labelledby="lb-title">
  <div class="lbt-media img-reveal img-reveal-wide" data-parallax-wrap>
    <picture>
      <source media="(max-width: 767px)" srcset="{srcset('lb-arches')}" sizes="100vw">
      {picture('lb-desert-trio', 'Trois silhouettes en robes longues et voiles sur les dunes', '100vw', 'lbt-img', extra='data-parallax="0.12"')}
    </picture>
  </div>
  <div class="container lbt-text">
    {kicker('Lookbook Hiver ' + str(YEAR))}
    <h2 class="lbt-title split" id="lb-title">{split_words('Sable *&* lumière')}</h2>
    <p class="reveal">Des dunes de Merzouga aux arcades de Casablanca : la collection, en mouvement.</p>
    <a class="btn btn-light reveal" href="lookbook.html">Voir le lookbook {icon('arrow')}</a>
  </div>
</section>

{values_section()}

<section class="insta section" aria-labelledby="insta-title">
  <div class="container">
    {section_head('Sur Instagram', INSTAGRAM, 'Coulisses, essayages et façons de porter : rejoignez-nous.', heading_id='insta-title')}
    <ul class="insta-grid" data-stagger="0.07">{insta}</ul>
  </div>
</section>

{newsletter()}'''
    org = {
        '@context': 'https://schema.org', '@type': 'ClothingStore', '@id': SITE_URL + '#store', 'name': SITE_NAME,
        'description': ('Boutique fictive (projet concept) : ' if DEMO else '') + 'mode féminine et modest fashion à Casablanca : abayas, robes, kimonos, ensembles et accessoires.',
        'url': SITE_URL, 'image': SITE_URL + SHARE_IMAGE, 'priceRange': '290 – 1 590 MAD', 'currenciesAccepted': 'MAD', 'paymentAccepted': 'Cash, Credit Card',
        'address': {'@type': 'PostalAddress', 'streetAddress': ADDRESS[0], 'addressLocality': 'Casablanca', 'addressCountry': 'MA'},
        'openingHoursSpecification': [{'@type': 'OpeningHoursSpecification', 'dayOfWeek': ['Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday'], 'opens': '10:30', 'closes': '20:00'}],
    }
    ld = '\n<script type="application/ld+json">' + json.dumps(org, ensure_ascii=False) + '</script>'
    write('index', 'Accueil', f'{SITE_NAME}, mode féminine et modest fashion à Casablanca : abayas, robes, kimonos, ensembles et accessoires. Livraison partout au Maroc, paiement à la livraison.',
          body, preload=[(HERO_POSTER, '(min-width: 768px)', '100vw'), (HERO_MOBILE, '(max-width: 767px)', '100vw')], extra_head=ld, overlay=True, active='index')


def build_boutique():
    cats = ''.join(f'<li><button class="cat-tab" type="button" data-cat-tab="{k}" aria-pressed="false">{n}<sup>{sum(1 for p in PRODUCTS if p["cat"] == k)}</sup></button></li>'
                   for k, n, _ in CATEGORIES)
    sizes = ''.join(f'<label class="chip"><input type="checkbox" name="taille" value="{s}"><span>{s if s != "TU" else "Taille unique"}</span></label>' for s in SIZES)
    colors = ''.join(f'<label class="swatch-check" title="{n}"><input type="checkbox" name="couleur" value="{k}"><span class="sw" style="--sw:{c}"></span><span class="swatch-name">{n}</span></label>'
                     for k, n, c in FAMILIES)
    pmax = max(p['price'] for p in PRODUCTS)
    pmax = (pmax + 99) // 100 * 100
    grid = ''.join(product_card(p, lazy=i > 5) for i, p in enumerate(PRODUCTS))
    body = f'''<section class="shop-hero">
  <div class="container">
    {breadcrumbs([('Accueil', 'index.html'), ('Boutique', None)])}
    <div class="shop-title-row">
      <h1 class="page-title split" data-shop-title>{split_words('La *boutique*')}</h1>
      <p class="shop-intro anim anim-3">Abayas, robes, kimonos, ensembles et accessoires. Filtrez par taille, couleur ou prix : tout se met à jour sans recharger la page.</p>
    </div>
    <ul class="cat-tabs anim anim-3" aria-label="Catégories"><li><button class="cat-tab" type="button" data-cat-tab="all" aria-pressed="true">Tout<sup>{len(PRODUCTS)}</sup></button></li>{cats}</ul>
  </div>
</section>

<section class="shop section-tight" aria-label="Produits">
  <div class="container shop-layout">
    <aside class="filters" id="filters" aria-label="Filtres" data-filters>
      <div class="filters-head"><h2 class="filters-title">Filtrer</h2><button class="icon-btn filters-close" type="button" data-filters-close aria-label="Fermer les filtres">{icon('close')}</button></div>
      <form class="filters-form" data-filter-form>
        <fieldset class="f-group"><legend>Taille</legend><div class="chips">{sizes}</div>
          <button class="link-btn f-guide" type="button" data-open-size-guide>{icon('ruler')}Guide des tailles</button></fieldset>
        <fieldset class="f-group"><legend>Couleur</legend><div class="swatch-list">{colors}</div></fieldset>
        <fieldset class="f-group f-price"><legend>Prix</legend>
          <div class="range" data-range style="--min:0;--max:{pmax}">
            <div class="range-track"><span class="range-fill" data-range-fill></span></div>
            <label class="sr-only" for="price-min">Prix minimum</label><input id="price-min" type="range" name="prix-min" min="0" max="{pmax}" step="50" value="0">
            <label class="sr-only" for="price-max">Prix maximum</label><input id="price-max" type="range" name="prix-max" min="0" max="{pmax}" step="50" value="{pmax}">
          </div>
          <p class="range-values"><span data-range-min>0 MAD</span><span data-range-max>{mad_plain(pmax)}</span></p>
        </fieldset>
        <label class="toggle"><input type="checkbox" name="nouveautes" value="1"><span class="toggle-ui" aria-hidden="true"></span>Nouveautés uniquement</label>
        <div class="filters-actions"><button class="btn btn-outline" type="button" data-filters-reset>Effacer</button>
          <button class="btn btn-ink filters-apply" type="button" data-filters-close>Voir <span data-result-count-btn>{len(PRODUCTS)}</span> pièces</button></div>
      </form>
    </aside>
    <div class="shop-main">
      <div class="shop-bar">
        <button class="btn btn-outline btn-sm filters-open" type="button" data-filters-open aria-controls="filters" aria-expanded="false">{icon('filter')}Filtres<span class="f-count" data-filter-count hidden></span></button>
        <p class="result-count" role="status" aria-live="polite"><span data-result-count>{len(PRODUCTS)}</span> pièces</p>
        <div class="active-filters" data-active-filters></div>
        <label class="sort"><span>Trier</span><select name="tri" data-sort aria-label="Trier les produits">
          <option value="nouveautes">Nouveautés</option><option value="popularite">Popularité</option>
          <option value="prix-asc">Prix croissant</option><option value="prix-desc">Prix décroissant</option></select>{icon('chevron-down', 'icon sort-chev')}</label>
      </div>
      <h2 class="sr-only">Les pièces</h2>
      <div class="product-grid shop-grid" id="shop-grid" data-shop-grid>{grid}</div>
      <div class="shop-empty" data-shop-empty hidden>
        <p class="shop-empty-title">Aucune pièce ne correspond.</p>
        <p>Essayez une autre taille ou élargissez la fourchette de prix.</p>
        <button class="btn btn-outline" type="button" data-filters-reset>Effacer les filtres</button>
      </div>
    </div>
  </div>
  <div class="filters-scrim" data-filters-close hidden></div>
</section>
{recent_section()}
{values_section('values-compact')}
{size_guide_dialog()}'''
    write('boutique', 'Boutique', f'La boutique {SITE_NAME} : abayas, robes, kimonos, ensembles et accessoires. Filtres par taille, couleur et prix. Livraison partout au Maroc.',
          body, active='boutique')


MONTHS = ['janvier', 'février', 'mars', 'avril', 'mai', 'juin', 'juillet', 'août', 'septembre', 'octobre', 'novembre', 'décembre']


def fr_date(iso):
    y, m, d = (int(x) for x in iso.split('-'))
    return f'{d}{"er" if d == 1 else ""} {MONTHS[m - 1]} {y}'


def delay_label(d):
    """Delivery delay in days (min, max) as shown to customers: 24 h, 24 – 48 h, 48 h, 2 – 4 jours."""
    lo, hi = d
    if hi <= 2:
        return f'{lo * 24} h' if lo == hi else f'{lo * 24} – {hi * 24} h'
    return f'{lo} – {hi} jours'


def zones_text():
    return ' · '.join(f'{z[1]} {mad(z[2])}' for z in ZONES)


def gallery_data(p, c):
    """Photos of one colour for the product page: what app.js needs to swap the gallery."""
    return [{'src': img_src(n), 'srcset': srcset(n), 'full': largest(n), 'thumb': smallest(n)} for n in imgs_of(p, c)]


def recent_section():
    return f'''<section class="recent section-tight" aria-labelledby="recent-title" data-recent hidden>
  <div class="container">
    <div class="recent-head"><h2 class="recent-title" id="recent-title">Vus <em>récemment</em></h2>
      <button class="link-btn" type="button" data-recent-clear>Effacer l’historique</button></div>
    <ul class="recent-list" data-recent-list></ul>
  </div>
</section>'''


def size_advisor_dialog(p):
    fits = [('ajustee', 'Ajustée', 'Près du corps'), ('juste', 'Juste', 'Comme sur les photos'), ('ample', 'Ample', 'Fluide, avec de l’aisance')]
    fit_html = ''.join(f'<label class="fit-card"><input type="radio" name="coupe" value="{k}"{" checked" if k == "juste" else ""}>'
                       f'<span><strong>{t}</strong><small>{d}</small></span></label>' for k, t, d in fits)
    return f'''<dialog class="modal advisor" id="size-advisor" aria-labelledby="sa-title">
  <div class="modal-inner">
    <div class="modal-head"><h2 class="modal-title" id="sa-title">Trouver ma taille</h2>
      <button class="icon-btn" type="button" data-modal-close aria-label="Fermer le conseiller de taille">{icon('close')}</button></div>
    <form class="advisor-form" data-advisor-form data-cat="{p['cat']}" novalidate>
      <p class="modal-lead">Trois questions pour « {p['name']} ». Un conseil indicatif : en cas de doute, écrivez-nous sur WhatsApp.</p>
      <div class="adv-range"><label for="sa-height">Votre taille</label><output for="sa-height" data-out="cm">165 cm</output>
        <input type="range" id="sa-height" name="hauteur" min="145" max="190" step="1" value="165"></div>
      <div class="adv-range"><label for="sa-weight">Votre poids</label><output for="sa-weight" data-out="kg">62 kg</output>
        <input type="range" id="sa-weight" name="poids" min="40" max="120" step="1" value="62"></div>
      <fieldset class="adv-fit"><legend>Votre coupe préférée</legend><div class="fit-cards">{fit_html}</div></fieldset>
      <button class="btn btn-ink btn-block" type="submit">Voir ma taille {icon('arrow')}</button>
    </form>
    <div class="adv-result" data-advisor-result hidden tabindex="-1">
      <p class="kicker">Notre conseil</p>
      <p class="adv-size" data-adv-size></p>
      <p class="adv-text" data-adv-text></p>
      <div class="btn-row"><button class="btn btn-ink" type="button" data-adv-apply></button>
        <button class="btn btn-outline" type="button" data-adv-retry>Recommencer</button></div>
    </div>
  </div>
</dialog>'''


def stock_alert_dialog(p):
    attrs, hidden = netlify_attrs('retour-stock')
    out = [s for s, q in p['stock'].items() if q == 0]
    opts = ''.join(f'<option value="{s}">{s}</option>' for s in out)
    size_ctl = f'<select id="st-size" name="taille" required data-rule="select" {desc_by("st-size")}><option value="">Choisir</option>{opts}</select>'
    email_ctl = '<input id="st-email" name="email" type="email" autocomplete="email" placeholder="prenom@exemple.com" required data-rule="email" ' + desc_by('st-email') + '>'
    return f'''<dialog class="modal" id="stock-alert" aria-labelledby="sta-title">
  <div class="modal-inner">
    <div class="modal-head"><h2 class="modal-title" id="sta-title">Me prévenir du retour</h2>
      <button class="icon-btn" type="button" data-modal-close aria-label="Fermer">{icon('close')}</button></div>
    <p class="modal-lead">« {p['name']} » revient bientôt dans {"cette taille" if len(out) == 1 else "ces tailles"}. Laissez votre e-mail : nous vous écrivons dès son retour, une seule fois.</p>
    <form class="stock-form" id="stock-form" data-form="retour-stock"{attrs} data-success="Merci ! Site de démonstration : aucune alerte n’est enregistrée et aucun e-mail ne sera envoyé." novalidate>
      {hidden}<input type="hidden" name="produit" value="{escape(p['name'])}"><input type="hidden" name="couleur" value="{COLORS[p['colors'][0]][0]}" data-stock-color>
      <div class="form-row">
        {field('st-size', 'Taille', size_ctl)}
        {field('st-email', 'E-mail', email_ctl)}
      </div>
      <button class="btn btn-ink" type="submit">{icon('bell')}Me prévenir</button>
      <p class="form-banner" role="alert" hidden>Certains champs sont à vérifier.</p>
      <div class="form-success" role="status" tabindex="-1" hidden></div>
      <p class="form-note">{FORM_NOTE} <a href="mentions.html#donnees">Confidentialité</a></p>
    </form>
  </div>
</dialog>'''


def review_dialog(p):
    attrs, hidden = netlify_attrs('avis')
    first = ' id="r-note" required data-rule="radio" aria-describedby="r-note-error"'
    stars_in = ''.join(f'<label class="rate-star"><input type="radio" name="note" value="{i}"{first if i == 1 else ""}>'
                       f'{icon("star")}<span class="sr-only">{i} étoile{"s" if i > 1 else ""} sur 5</span></label>' for i in range(1, 6))
    name_ctl = '<input id="r-name" name="nom" autocomplete="given-name" required data-rule="name" ' + desc_by('r-name') + '>'
    size_ctl = '<input id="r-size" name="taille" maxlength="20" data-rule="none" ' + desc_by('r-size') + '>'
    text_ctl = '<textarea id="r-text" name="avis" rows="4" required data-rule="message" ' + desc_by('r-text') + '></textarea>'
    return f'''<dialog class="modal" id="review-dialog" aria-labelledby="rv-title">
  <div class="modal-inner">
    <div class="modal-head"><h2 class="modal-title" id="rv-title">Laisser un avis</h2>
      <button class="icon-btn" type="button" data-modal-close aria-label="Fermer">{icon('close')}</button></div>
    <p class="modal-lead">Votre avis sur « {p['name']} ». Il est lu avant d’être publié.</p>
    <form class="review-form" id="review-form" data-form="avis"{attrs} data-success="Merci ! Site de démonstration : votre avis n’est ni envoyé ni publié." novalidate>
      {hidden}<input type="hidden" name="produit" value="{escape(p['name'])}">
      <fieldset class="field rate-field"><legend>Votre note</legend><div class="rate" data-rate>{stars_in}</div><span class="field-error" id="r-note-error"></span></fieldset>
      <div class="form-row">
        {field('r-name', 'Prénom', name_ctl)}
        {field('r-size', 'Taille commandée', size_ctl, optional=True)}
      </div>
      {field('r-text', 'Votre avis', text_ctl)}
      <button class="btn btn-ink" type="submit">Envoyer mon avis {icon('arrow')}</button>
      <p class="form-banner" role="alert" hidden>Certains champs sont à vérifier.</p>
      <div class="form-success" role="status" tabindex="-1" hidden></div>
    </form>
  </div>
</dialog>'''


def reviews_section(p):
    revs = reviews_of(p)
    avg, n = rating_of(p)
    counts = {k: sum(1 for r in revs if r[3] == k) for k in range(5, 0, -1)}
    bars = ''.join(f'<li><button class="rev-bar" type="button" data-rev-filter="{k}" aria-pressed="false"{" disabled" if not c else ""} '
                   f'aria-label="Afficher les avis {k} étoile{"s" if k > 1 else ""} ({c})"><span class="rev-bar-k">{k}{icon("star", "icon rev-star")}</span>'
                   f'<span class="rev-bar-track"><i style="--p:{c / n:.3f}"></i></span><span class="rev-bar-n">{c}</span></button></li>'
                   for k, c in counts.items())
    items = []
    for who, city, d, r, t, txt, size, fit in revs:
        meta = f'{who}, {city} · {fr_date(d)}' + (f' · Taille commandée : {size}' if size else '') + (f' · Coupe : {fit.lower()}' if fit else '')
        items.append(f'<li class="rev" data-rating="{r}"><div class="rev-head">{stars(r)}<h3 class="rev-title">{t}</h3></div><p>{txt}</p>'
                     f'<p class="rev-meta">{meta}</p><span class="rev-tag">Avis exemple</span></li>')
    avg_txt = f'{avg:.1f}'.replace('.', ',')
    return f'''<section class="reviews section-tight" id="avis" aria-labelledby="rev-title" data-reviews>
  <div class="container rev-grid">
    <div class="rev-side">
      {kicker('Avis clientes', 'reveal')}
      <h2 class="section-title rev-h split" id="rev-title">{split_words('Ce qu’elles *en* *disent*')}</h2>
      <p class="rev-badge">Avis exemples</p>
      <div class="rev-avg"><span class="rev-num">{avg_txt}</span><span>{stars(avg)}<span class="rev-avg-n">{n} avis exemples</span></span></div>
      <ul class="rev-bars" aria-label="Filtrer par note">{bars}</ul>
      <p class="rev-note">Projet concept : ces avis sont des exemples rédigés pour la démonstration, pas de vrais témoignages.</p>
      <button class="btn btn-ink" type="button" data-open-modal="review-dialog">{icon('star')}Laisser un avis</button>
    </div>
    <div class="rev-main">
      <div class="rev-toolbar"><p class="rev-count" role="status" aria-live="polite" data-rev-count>{n} avis exemples</p>
        <button class="link-btn" type="button" data-rev-filter="all" hidden>Voir tous les avis</button></div>
      <ul class="rev-list" data-rev-list>{"".join(items)}</ul>
    </div>
  </div>
</section>'''


def bundle_section(p):
    pieces = [p] + [BY_SLUG[s] for s in LOOK_WITH[p['slug']]]
    rows = []
    for k, q in enumerate(pieces):
        c = q['colors'][0]
        sized = list(q['stock']) != ['TU']
        if sized:
            opts = ''.join(f'<option value="{s}"{" disabled" if n == 0 else ""}>{s}{" (épuisée)" if n == 0 else ""}</option>' for s, n in q['stock'].items())
            size_ctl = (f'<label class="sr-only" for="b-size-{q["slug"]}">Taille pour « {q["name"]} »</label>'
                        f'<select class="bundle-size" id="b-size-{q["slug"]}" data-bundle-size><option value="">Taille</option>{opts}</select>')
        else:
            size_ctl = '<span class="bundle-tu">Taille unique</span>'
        stock = ' '.join(f'{s}:{n}' for s, n in q['stock'].items())
        rows.append(
            f'<li class="bundle-item" data-slug="{q["slug"]}" data-name="{escape(q["name"])}" data-price="{q["price"]}" data-url="{product_url(q)}" '
            f'data-img="{smallest(q["imgs"][0])}" data-color="{c}" data-color-label="{escape(COLORS[c][0])}" data-stock="{stock}"{" data-main" if k == 0 else ""}>'
            f'<label class="bundle-check"><input type="checkbox" checked data-bundle-pick><span class="sr-only">Inclure « {q["name"]} »</span></label>'
            f'<a class="bundle-thumb" href="{product_url(q)}" tabindex="-1" aria-hidden="true">{picture(q["imgs"][0], "", "(max-width: 700px) 30vw, 200px")}</a>'
            f'<div class="bundle-info"><p class="bundle-kicker">{"Cette pièce" if k == 0 else CAT_SINGULAR[q["cat"]]}</p>'
            f'<h3 class="bundle-name"><a href="{product_url(q)}">{q["name"]}</a></h3><p class="bundle-price">{mad(q["price"])}</p>{size_ctl}</div></li>')
    full = sum(q['price'] for q in pieces)
    cut = full - round(full * (100 - BUNDLE_DISCOUNT) / 100)
    intro = f'Les pièces qui vont avec, ajoutées en un clic : −{BUNDLE_DISCOUNT}&nbsp;% sur chacune tant qu’elles restent ensemble dans votre panier.'
    return f'''<section class="bundle section-tight tint" aria-labelledby="bundle-title" data-bundle="look-{p['slug']}" data-rate="{BUNDLE_DISCOUNT}">
  <div class="container">
    {section_head('Compléter le look', 'Le look *complet*', intro, heading_id='bundle-title')}
    <form class="bundle-form" data-bundle-form novalidate>
      <ul class="bundle-items">{''.join(rows)}</ul>
      <div class="bundle-total">
        <p class="bundle-label">Prix du look</p>
        <p class="bundle-prices"><s data-bundle-full>{mad(full)}</s><strong data-bundle-price>{mad(full - cut)}</strong></p>
        <p class="bundle-save" data-bundle-save>Vous économisez {mad(cut)}</p>
        <button class="btn btn-ink btn-block" type="submit" data-bundle-add>{icon('bag')}<span>Ajouter le look</span></button>
        <p class="opt-error" data-bundle-error role="alert" hidden></p>
      </div>
    </form>
  </div>
</section>'''


def build_product(p):
    imgs = p['imgs']
    cat = CAT_NAME[p['cat']]
    c0 = p['colors'][0]
    multi = len(p['colors']) > 1

    def alt(i):
        return f'{p["name"]}, {COLORS[c0][0].lower()}, vue {i + 1}' if multi else f'{p["name"]}, vue {i + 1}'
    slides = ''.join(
        f'<li class="g-slide" data-index="{i}"><button class="g-zoom" type="button" data-zoom data-full="{largest(img)}" aria-label="Agrandir l’image {i + 1} sur {len(imgs)}">'
        f'{picture(img, alt(i), "(max-width: 900px) 100vw, 46vw", "g-img", lazy=i > 0, priority=i == 0)}</button></li>'
        for i, img in enumerate(imgs))
    thumbs = ''.join(
        f'<li><button class="g-thumb" type="button" data-thumb="{i}" aria-label="Voir l’image {i + 1}"{" aria-current=true" if i == 0 else ""}>'
        f'<img src="{smallest(img)}" alt="" width="120" height="160" loading="lazy" decoding="async"></button></li>'
        for i, img in enumerate(imgs))
    color_opts = []
    for i, c in enumerate(p['colors']):
        data = ''
        if multi:
            data = " data-imgs='" + escape(json.dumps(gallery_data(p, c), ensure_ascii=False), quote=False).replace("'", '&#39;') + "'"
        color_opts.append(f'<label class="color-opt"><input type="radio" name="couleur" value="{c}" data-label="{escape(COLORS[c][0])}"{" checked" if i == 0 else ""}{data}>'
                          f'<span class="sw" style="--sw:{COLORS[c][1]}"></span><span class="sr-only">{COLORS[c][0]}</span></label>')
    colors = ''.join(color_opts)
    out_note = '<span class="sr-only"> (épuisée, être prévenue de son retour)</span>'
    size_opts = ''.join(
        f'<label class="size-opt{" is-out" if q == 0 else ""}"><input type="radio" name="taille" value="{s}" data-stock="{q}">'
        f'<span>{s if s != "TU" else "Taille unique"}</span>{out_note if q == 0 else ""}</label>'
        for s, q in p['stock'].items())
    one_size = list(p['stock']) == ['TU']
    any_out = any(q == 0 for q in p['stock'].values())
    details = ''.join(f'<li>{d}</li>' for d in p['details'])
    related = [q for q in PRODUCTS if q['cat'] == p['cat'] and q['slug'] != p['slug']]
    related += [q for q in sorted(PRODUCTS, key=lambda x: -x['pop']) if q not in related and q['slug'] != p['slug']]
    rel = ''.join(product_card(q) for q in related[:4])
    total = stock_total(p)
    stock_msg = ('Épuisé' if total == 0 else f'Plus que {total} pièces' if total <= 4 else 'En stock')
    avg, n_rev = rating_of(p)
    avg_txt = f'{avg:.1f}'.replace('.', ',')
    size_tools = '' if one_size else (
        f'<div class="size-tools"><button class="link-btn" type="button" data-open-modal="size-advisor">{icon("tape")}Trouver ma taille</button>'
        f'<button class="link-btn" type="button" data-open-size-guide>{icon("ruler")}Guide des tailles</button></div>')
    alert_btn = (f'<button class="link-btn stock-alert-btn" type="button" data-open-modal="stock-alert">{icon("bell")}Taille épuisée ? Être prévenue de son retour</button>'
                 if any_out else '')
    size_legend = '' if one_size else ' : <strong data-size-name>à choisir</strong>'
    body = f'''<section class="pdp" data-product data-slug="{p['slug']}" data-name="{escape(p['name'])}" data-price="{p['price']}" data-img="{smallest(imgs[0])}" data-url="{product_url(p)}">
  <div class="container">
    {breadcrumbs([('Accueil', 'index.html'), ('Boutique', 'boutique.html'), (cat, f'boutique.html?categorie={p["cat"]}'), (p['name'], None)])}
    <div class="pdp-grid">
      <div class="gallery" data-gallery-root>
        <ol class="g-track" data-g-track aria-label="Photos de {escape(p['name'])}">{slides}</ol>
        <ol class="g-thumbs" aria-label="Miniatures">{thumbs}</ol>
        <div class="g-dots" aria-hidden="true">{''.join('<span></span>' for _ in imgs)}</div>
        <p class="g-hint" aria-hidden="true">{icon('zoom')}Survolez pour zoomer, cliquez pour agrandir</p>
      </div>
      <div class="pdp-info">
        <div class="pdp-sticky">
          <p class="kicker anim anim-1">{CAT_SINGULAR[p['cat']]} · {p['material']}</p>
          <h1 class="pdp-title split">{split_words(p['name'])}</h1>
          <p class="pdp-price anim anim-2">{mad(p['price'])}<span class="pdp-tax">TTC</span></p>
          <a class="pdp-rating anim anim-2" href="#avis">{stars(avg)}<span>{avg_txt} · {n_rev} avis exemples</span></a>
          <p class="pdp-desc anim anim-2">{p['desc']}</p>
          <form class="pdp-form anim anim-3" data-add-form novalidate>
            <fieldset class="opt-group"><legend>Couleur : <strong data-color-name>{COLORS[c0][0]}</strong></legend><div class="color-opts">{colors}</div></fieldset>
            <fieldset class="opt-group{" is-one-size" if one_size else ""}"><legend>Taille{size_legend}</legend>
              <div class="size-opts">{size_opts}</div>
              {size_tools}{alert_btn}
              <p class="opt-error" data-size-error role="alert" hidden>Choisissez votre taille.</p></fieldset>
            <p class="stock" data-stock-line data-total="{total}"><span class="stock-dot" aria-hidden="true"></span><span data-stock-text>{stock_msg}</span></p>
            <div class="pdp-actions">
              <button class="btn btn-ink btn-block btn-add" type="submit" data-add-btn>{icon('bag')}<span>Ajouter au panier</span></button>
              {heart_button(p, 'heart-btn heart-lg')}
            </div>
          </form>
          <ul class="pdp-reassure">
            <li>{icon('truck')}Livraison 24 – 72 h partout au Maroc, offerte dès {mad(FREE_SHIPPING_FROM)}</li>
            <li>{icon('cash')}Paiement à la livraison</li>
            <li>{icon('return')}Échange ou retour sous {RETURNS_DAYS} jours</li>
          </ul>
          <div class="accordion">
            <details open><summary>Détails &amp; composition{icon('plus', 'icon acc-icon')}</summary><ul class="acc-list">{details}</ul></details>
            <details><summary>Entretien{icon('plus', 'icon acc-icon')}</summary><p>{p['care']}</p></details>
            <details><summary>Livraison &amp; retours{icon('plus', 'icon acc-icon')}</summary><p>Livraison à domicile partout au Maroc en 24 à 72 h : {zones_text()}. Offerte dès {mad(FREE_SHIPPING_FROM)} d’articles, ou retrait gratuit à la boutique de Gauthier. Vous avez {RETURNS_DAYS} jours pour échanger ou retourner une pièce non portée, avec son étiquette. <a href="faq.html#retours">Tout savoir</a></p></details>
          </div>
        </div>
      </div>
    </div>
  </div>
  <div class="sticky-atc" data-sticky-atc role="region" aria-label="Ajout au panier" inert>
    <img src="{smallest(imgs[0])}" alt="" width="48" height="64" loading="lazy" decoding="async" data-sticky-img>
    <div class="sticky-info"><p class="sticky-name">{p['name']}</p><p class="sticky-meta"><span>{mad(p['price'])}</span> · <span data-sticky-size>{"Taille unique" if one_size else "Taille à choisir"}</span></p></div>
    <button class="btn btn-ink btn-sm" type="button" data-sticky-add>{icon('bag')}<span>Ajouter</span></button>
  </div>
</section>

{bundle_section(p)}

{reviews_section(p)}

<section class="related section" aria-labelledby="rel-title">
  <div class="container">
    {section_head('À associer', 'Vous aimerez *aussi*', heading_id='rel-title', link=(f'boutique.html?categorie={p["cat"]}', f'Toutes les {cat.lower()}'))}
    <div class="product-grid" data-stagger="0.1">{rel}</div>
  </div>
</section>
{recent_section()}
{size_guide_dialog() if not one_size else ''}
{size_advisor_dialog(p) if not one_size else ''}
{stock_alert_dialog(p) if any_out else ''}
{review_dialog(p)}
{lightbox()}'''
    offers = {'@type': 'Offer', 'price': str(p['price']), 'priceCurrency': 'MAD', 'url': SITE_URL + product_url(p),
              'availability': 'https://schema.org/InStock' if total else 'https://schema.org/OutOfStock'}
    ld = {'@context': 'https://schema.org', '@type': 'Product', 'name': p['name'], 'description': p['desc'],
          'image': [SITE_URL + largest(i) for i in imgs], 'brand': {'@type': 'Brand', 'name': SITE_NAME}, 'category': cat,
          'sku': p['slug'].upper(), 'offers': offers}
    extra = '\n<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>'
    write(product_url(p)[:-5], p['name'], f'{p["name"]} ({cat.lower()}, {p["material"].lower()}) : {p["desc"]} {mad_plain(p["price"])}, livraison partout au Maroc.',
          body, active='boutique', extra_head=extra, preload=[(imgs[0], None, '(max-width: 900px) 100vw, 46vw')])


LOOKS = [
    # (layout, images, caption, hotspots per image: [(slug or slug:colour, x, y)] with x, y as fractions of the photo)
    ('full', ['lb-desert-trio'], 'Merzouga, au lever du jour',
     {'lb-desert-trio': [('abaya-perle', .445, .72), ('abaya-dentelle', .497, .6), ('robe-plume', .556, .78)]}),
    ('duo', ['lb-porte', 'lb-chambre'], 'Lumière du matin',
     {'lb-porte': [('ensemble-cape', .5, .6)], 'lb-chambre': [('foulard-soie', .69, .28), ('robe-plume', .58, .72)]}),
    ('text', ['lb-arches'], 'Casablanca, sous les arcades', {'lb-arches': [('kimono-sable', .52, .8)]}),
    ('tall', ['lb-desert-blanc'], 'Blanc sur sable', {'lb-desert-blanc': [('etole-douceur', .47, .24), ('robe-dune', .56, .72)]}),
    ('trio', ['lb-duo', 'lb-lilas', 'lb-indigo'], 'Douceurs pastel',
     {'lb-duo': [('kimono-sable', .36, .62), ('abaya-saphir:bordeaux', .6, .6)], 'lb-lilas': [('abaya-perle', .56, .62)],
      'lb-indigo': [('foulard-soie', .44, .24), ('abaya-indigo', .5, .64)]}),
    ('quote', ['lb-soie'], '', {}),
    ('duo', ['lb-duo-2', 'detail-broderie'], 'Détails qui comptent',
     {'lb-duo-2': [('abaya-saphir:bordeaux', .3, .62), ('abaya-perle', .62, .6)], 'detail-broderie': [('abaya-indigo', .35, .55)]}),
]


def spot_ref(ref):
    slug, _, color = ref.partition(':')
    p = BY_SLUG[slug]
    color = color or p['colors'][0]
    url = product_url(p) + (f'?couleur={color}' if color != p['colors'][0] else '')
    return p, color, url


def look_spots(img, spots, look_n):
    out = []
    for k, (ref, x, y) in enumerate(spots, 1):
        p, color, url = spot_ref(ref)
        pid = f'spot-{look_n}-{img}-{k}'
        label = p['name'] + (f' ({COLORS[color][0].lower()})' if len(p['colors']) > 1 else '')
        out.append(
            f'<div class="spot" data-x="{x}" data-y="{y}" style="left:{x * 100:.1f}%;top:{y * 100:.1f}%">'
            f'<button class="spot-dot" type="button" aria-expanded="false" aria-controls="{pid}" aria-label="Voir la pièce : {escape(label)}"><span></span></button>'
            f'<div class="spot-pop" id="{pid}" hidden><a class="spot-card" href="{url}">'
            f'<img src="{smallest(imgs_of(p, color)[0])}" alt="" width="64" height="85" loading="lazy" decoding="async">'
            f'<span class="spot-text"><span class="spot-name">{label}</span><span class="spot-price">{mad(p["price"])}</span>'
            f'<span class="spot-go">Voir la pièce {icon("arrow")}</span></span></a></div></div>')
    return ''.join(out)


def build_lookbook():
    alts = {'lb-desert-trio': 'Trois silhouettes en robes longues et voiles sur les dunes', 'lb-porte': 'Robe fluide franchissant une porte en arche',
            'lb-chambre': 'Robe blanche et voile beige, de dos, dans une chambre lumineuse', 'lb-arches': 'Arcades de la mosquée Hassan II à Casablanca',
            'lb-desert-walk': 'Silhouettes marchant sur les dunes', 'lb-duo': 'Deux abayas pastel devant une villa blanche',
            'lb-lilas': 'Abaya lilas brodée, en pied', 'lb-indigo': 'Abaya indigo aux manches brodées', 'lb-soie': 'Plis d’une soie champagne',
            'lb-duo-2': 'Deux abayas brodées, mauve et gris perle', 'detail-broderie': 'Manche brodée, en détail', 'lb-desert-blanc': 'Tenue blanche dans le désert'}
    sections = []
    for n, (layout, imgs, cap, spots) in enumerate(LOOKS, 1):
        prods = []
        for img in imgs:
            for ref, _, _ in spots.get(img, []):
                if ref not in prods:
                    prods.append(ref)
        shop = ''.join(f'<a class="look-link" href="{spot_ref(r)[2]}">{spot_ref(r)[0]["name"]} {icon("arrow")}</a>' for r in prods)
        meta = (f'<figcaption class="look-cap"><span class="look-num">Look {n:02d}</span><span class="look-title">{cap}</span>'
                f'<span class="look-shop">{shop}</span></figcaption>') if cap else ''

        def media(img, sizes, cls='look-media img-reveal', parallax=None):
            pic = picture(img, alts[img], sizes, 'look-img')
            dots = look_spots(img, spots.get(img, []), n)
            has = ' has-spots' if dots else ''
            if parallax:
                return (f'<div class="{cls}{has}"><div class="look-layer" data-parallax="{parallax}" data-spots-box>{pic}{dots}</div></div>')
            return f'<div class="{cls}{has}" data-spots-box>{pic}{dots}</div>'
        if layout == 'full':
            sections.append(f'<figure class="look look-full">{media(imgs[0], "100vw", "look-media img-reveal img-reveal-wide", "0.1")}{meta}</figure>')
        elif layout == 'duo':
            pics = ''.join(media(i, '(max-width: 700px) 100vw, 50vw') for i in imgs)
            sections.append(f'<figure class="look look-duo container">{pics}{meta}</figure>')
        elif layout == 'trio':
            pics = ''.join(media(i, '(max-width: 700px) 100vw, 33vw') for i in imgs)
            sections.append(f'<figure class="look look-trio container">{pics}{meta}</figure>')
        elif layout == 'text':
            sections.append(f'''<figure class="look look-text container">{media(imgs[0], "(max-width: 700px) 100vw, 45vw")}
<div class="look-copy">{kicker('Casablanca')}<p class="look-quote split-scroll" data-split-scroll>La ville blanche nous a appris l’essentiel&#8239;: la lumière sculpte mieux que l’ornement.</p>{meta}</div></figure>''')
        elif layout == 'quote':
            sections.append(f'''<section class="look look-quote-full"><div class="look-media">{picture(imgs[0], alts[imgs[0]], "100vw", "look-img", extra="data-parallax=0.15")}</div>
<blockquote class="lq container"><p class="split">{split_words('« La pudeur n’est pas une absence. *C’est* *une* *présence* *choisie.* »')}</p><cite class="reveal">Le carnet de l’atelier</cite></blockquote></section>''')
        elif layout == 'tall':
            sections.append(f'<figure class="look look-tall container">{media(imgs[0], "(max-width: 700px) 100vw, 60vw")}{meta}</figure>')
    body = f'''<section class="lb-hero">
  <div class="lb-hero-media">{picture('lb-desert-walk', '', '100vw', 'lb-hero-img', lazy=False, priority=True)}</div>
  <div class="container lb-hero-text">
    {breadcrumbs([('Accueil', 'index.html'), ('Lookbook', None)])}
    {kicker('Lookbook · Hiver ' + str(YEAR), 'anim anim-1')}
    <h1 class="lb-title split">{split_words('Sable *&* lumière')}</h1>
    <p class="anim anim-3">Sept tableaux, du désert de Merzouga aux arcades de Casablanca. Touchez les points sur les photos pour retrouver chaque pièce.</p>
  </div>
</section>
<div class="looks">
{chr(10).join(sections)}
</div>
<section class="section lb-cta">
  <div class="container center">
    {kicker('La collection', 'reveal')}
    <h2 class="section-title split">{split_words('Toutes les pièces *du* *lookbook*')}</h2>
    <a class="btn btn-ink reveal" href="boutique.html?nouveautes=1">Voir la nouvelle collection {icon('arrow')}</a>
  </div>
</section>'''
    write('lookbook', 'Lookbook', f'Lookbook Hiver {YEAR} de {SITE_NAME} : « Sable & lumière », du désert de Merzouga aux arcades de Casablanca.', body, active='lookbook',
          preload=[('lb-desert-walk', None, '100vw')], overlay=True)


def build_about():
    stats = [('2019', 'Ouverture de la boutique de Gauthier'), ('40', 'pièces maximum par modèle'), ('12', 'artisanes partenaires au Maroc'), ('48 h', 'délai moyen de livraison')]
    stats_html = ''.join(f'<li class="stat reveal"><span class="stat-num">{n}</span><span class="stat-label">{l}</span></li>' for n, l in stats)
    steps = [('Le dessin', 'Chaque saison commence par une silhouette : une longueur, une manche, un tombé. Puis on cherche le tissu qui lui ressemble.'),
             ('L’atelier', 'Les patronages sont faits à Casablanca. Broderies et galons sont confiés à des artisanes de Fès et de Salé.'),
             ('Le juste nombre', 'Quarante pièces au plus par modèle : moins de stock, moins de soldes, plus de soin.')]
    steps_html = ''.join(f'<li class="step reveal"><span class="step-num">0{i}</span><h3>{t}</h3><p>{d}</p></li>' for i, (t, d) in enumerate(steps, 1))
    body = page_hero([('Accueil', 'index.html'), ('La Maison', None)], 'La Maison', 'Une maison *de* *Casablanca*',
                     'Tiziri est née d’une envie simple : des vêtements pudiques qui ne renoncent ni à la modernité, ni à la qualité.',
                     'boutique-neutre', 'Vêtements aux tons neutres sur les portants de la boutique') + f'''
<section class="section story">
  <div class="container story-grid">
    <div class="story-text">
      {kicker('Notre histoire', 'reveal')}
      <h2 class="section-title split">{split_words('Le clair de lune, *comme* *boussole*')}</h2>
      <p class="reveal">En tamazight, <em>tiziri</em> désigne le clair de lune. C’est le nom que deux sœurs casablancaises ont choisi en 2019 pour leur petite boutique de Gauthier : une lumière douce, qui révèle sans exposer.</p>
      <p class="reveal">Depuis, la maison dessine des abayas, des robes, des kimonos et des ensembles pour les femmes qui veulent être couvertes sans être effacées. Des coupes amples mais précises, des matières qui tombent bien, des couleurs qui se portent longtemps.</p>
      <ul class="stats" data-stagger="0.1">{stats_html}</ul>
    </div>
    <div class="story-media">
      <div class="img-reveal sm-1">{picture('rack-minimal', 'Portant minimaliste avec chapeau et panier', '(max-width: 900px) 70vw, 30vw')}</div>
      <div class="img-reveal sm-2">{picture('detail-blazer', 'Veste beige, main dans la poche', '(max-width: 900px) 50vw, 22vw')}</div>
    </div>
  </div>
</section>

{marquee(['Dessiné à Casablanca', 'Brodé à Fès', 'Tissé à Salé', 'Porté partout'], 'marquee-alt')}

<section class="section process">
  <div class="container">
    {section_head('Notre façon de faire', 'Moins, *mais* *mieux*', 'Trois règles qui n’ont pas changé depuis le premier jour.', 'center')}
    <ol class="steps" data-stagger="0.12">{steps_html}</ol>
  </div>
</section>

<section class="about-wide">
  <div class="img-reveal img-reveal-wide">{picture('lb-arches', 'Arcades de la mosquée Hassan II à Casablanca', '100vw', extra='data-parallax="0.1"')}</div>
</section>

{values_section()}

<section class="section visit">
  <div class="container visit-grid">
    <div>
      {kicker('La boutique', 'reveal')}
      <h2 class="section-title split">{split_words('Venez *essayer*')}</h2>
      <p class="reveal">Au cœur de Gauthier, notre boutique vous accueille pour essayer, ajuster et retirer vos commandes en ligne. Retouches de longueur offertes.</p>
      <ul class="visit-list reveal">
        <li>{icon('pin')}<span>{ADDRESS[0]}, {ADDRESS[1]}</span></li>
        {''.join(f'<li>{icon("clock")}<span>{d} : {h}</span></li>' for d, h in HOURS)}
      </ul>
      <div class="btn-row reveal"><a class="btn btn-ink" href="contact.html">Nous contacter {icon('arrow')}</a>
        {preview_btn('whatsapp', 'WhatsApp', 'btn btn-outline')}</div>
    </div>
    <div class="img-reveal">{picture('rack-blanc', 'Vestes aux tons neutres sur un portant blanc', '(max-width: 900px) 100vw, 45vw')}</div>
  </div>
</section>'''
    write('a-propos', 'La Maison', f'L’histoire de {SITE_NAME}, maison de mode féminine et modest fashion née en 2019 à Gauthier, Casablanca.', body, active='a-propos')


def contact_form():
    attrs, hidden = netlify_attrs('contact')
    subjects = ''.join(f'<option>{s}</option>' for s in ['Une commande', 'Une taille, un conseil', 'Un échange ou un retour', 'Autre chose'])
    return f'''<form class="form-card" id="contact-form" data-form="contact"{attrs} novalidate>
  {hidden}<h2 class="form-title">Écrivez-nous</h2>
  <p class="form-lead">Réponse sous 24 h, du lundi au samedi.</p>
  <div class="form-row">
    {field('c-name', 'Nom', '<input id="c-name" name="nom" autocomplete="name" required data-rule="name" ' + desc_by('c-name') + '>')}
    {field('c-email', 'E-mail', '<input id="c-email" name="email" type="email" autocomplete="email" required data-rule="email" ' + desc_by('c-email') + '>')}
  </div>
  <div class="form-row">
    {field('c-phone', 'Téléphone', '<input id="c-phone" name="telephone" type="tel" inputmode="tel" maxlength="20" autocomplete="tel" data-rule="phone" ' + desc_by('c-phone') + '>', optional=True)}
    {field('c-subject', 'Sujet', f'<select id="c-subject" name="sujet" required data-rule="select" {desc_by("c-subject")}><option value="">Choisir</option>{subjects}</select>')}
  </div>
  {field('c-message', 'Message', '<textarea id="c-message" name="message" rows="5" required data-rule="message" ' + desc_by('c-message') + '></textarea>')}
  <button class="btn btn-ink form-submit" type="submit">Envoyer le message {icon('arrow')}</button>
  <p class="form-banner" role="alert" hidden>Certains champs sont à vérifier.</p>
  <div class="form-success" role="status" tabindex="-1" hidden></div>
  <p class="form-note">{FORM_NOTE} <a href="mentions.html#donnees">Confidentialité</a></p>
</form>'''


def build_contact():
    map_link = f'<a class="link-arrow" href="https://www.openstreetmap.org/search?query=Gauthier%2C%20Casablanca"{EXT}>Itinéraire {icon("arrow")}</a>'
    cards = [('whatsapp-brands', 'WhatsApp', 'Réponse en quelques minutes', preview_btn('whatsapp', 'Écrire', 'link-arrow', with_icon=False)),
             ('phone', 'Téléphone', 'Numéro non publié', preview_btn('phone', 'Appeler', 'link-arrow', with_icon=False)),
             ('pin', 'Boutique', f'{ADDRESS[0]}, {ADDRESS[1]}', map_link)]
    cards_html = ''.join(
        f'<li class="c-card reveal"><span class="c-icon">{icon(ic)}</span><span class="c-label">{l}</span><span class="c-value">{v}</span>{action}</li>'
        for ic, l, v, action in cards)
    hrs = ''.join(f'<li><span>{d}</span><span>{h}</span></li>' for d, h in HOURS)
    body = page_hero([('Accueil', 'index.html'), ('Contact', None)], 'Contact', 'Parlons *de* *vous*',
                     'Une question sur une taille, une commande ou un échange ? Écrivez-nous, appelez, ou passez à la boutique de Gauthier.') + f'''
<section class="section-tight contact">
  <div class="container contact-grid">
    <div class="contact-side">
      <ul class="c-cards" data-stagger="0.1">{cards_html}</ul>
      <div class="hours reveal"><h2 class="footer-heading">Horaires de la boutique</h2><ul class="hours-list">{hrs}</ul>
        <p class="hours-note">Commandes en ligne et WhatsApp : 7 j / 7.</p></div>
      <div class="contact-img img-reveal">{picture('lb-chambre', 'Robe blanche et voile beige dans une chambre lumineuse', '(max-width: 900px) 100vw, 35vw')}</div>
    </div>
    <div class="reveal">{contact_form()}</div>
  </div>
</section>'''
    write('contact', 'Contact', f'Contacter {SITE_NAME} à Casablanca : WhatsApp, téléphone, adresse de la boutique de Gauthier, horaires et formulaire.', body, active='contact')


FAQ = [
    ('livraison', 'Livraison', [
        ('Livrez-vous partout au Maroc ?', 'Oui, dans toutes les villes, de Tanger à Dakhla : 24 h pour Casablanca, 24 à 48 h pour Rabat, Salé, Témara et Kénitra, 48 h pour Marrakech, 2 à 4 jours ailleurs. Les livraisons ont lieu du lundi au samedi.'),
        ('Combien coûte la livraison ?', f'{zones_text()}. Offerte dès {mad(FREE_SHIPPING_FROM)} d’articles. Le retrait à la boutique de Gauthier est toujours gratuit.'),
        ('Comment se passe le paiement ?', 'Vous payez à la livraison, en espèces ou par carte auprès du livreur. Aucun paiement n’est demandé en ligne.'),
        ('Puis-je suivre ma commande ?', 'Oui : gardez le numéro affiché à la confirmation (il commence par TZ-) et retrouvez son avancement sur la page <a href="suivi.html">Suivre ma commande</a>. Ce site étant un projet concept, le suivi y est une démonstration.'),
    ]),
    ('retours', 'Échanges & retours', [
        (f'Ai-je un délai pour changer d’avis ?', f'Vous avez {RETURNS_DAYS} jours après réception pour échanger ou retourner une pièce non portée, avec son étiquette.'),
        ('Comment faire un échange ?', 'Écrivez-nous sur WhatsApp avec votre numéro de commande : un livreur passe récupérer la pièce et vous apporte la nouvelle taille. Le premier échange est offert.'),
        ('Quand suis-je remboursée ?', 'Dès réception et vérification de la pièce, sous 5 jours ouvrés, par virement ou en espèces à la boutique.'),
        ('Tout est-il échangeable ?', 'Oui, sauf les boucles d’oreilles (pour des raisons d’hygiène) et les pièces retouchées à votre demande.'),
    ]),
    ('tailles', 'Tailles & conseils', [
        ('Comment choisir ma taille ?', 'Consultez le guide ci-dessous. Nos abayas et kimonos sont amples : entre deux tailles, prenez la plus petite.'),
        ('Proposez-vous des retouches ?', 'Oui : la retouche de longueur est offerte pour toute pièce achetée, en boutique ou en ligne (comptez 48 h de plus).'),
        ('Les couleurs sont-elles fidèles aux photos ?', 'Nous photographions à la lumière du jour, mais chaque écran est différent. En cas de doute, demandez-nous une photo ou une vidéo sur WhatsApp.'),
    ]),
    ('commande', 'Commande', [
        ('Dois-je créer un compte ?', 'Non. Votre panier et vos favoris restent enregistrés sur votre appareil, et la commande ne demande que vos coordonnées.'),
        ('Puis-je commander par WhatsApp ?', 'Oui : à la dernière étape, « Commander via WhatsApp » prépare le récapitulatif complet de votre panier. Sur ce site de démonstration, le bouton en affiche un aperçu, sans rien envoyer.'),
        ('Puis-je modifier ma commande ?', 'Tant qu’elle n’est pas expédiée, oui : écrivez-nous sur WhatsApp avec votre numéro de commande.'),
        ('Avez-vous des codes promo ?', f'Inscrivez-vous à notre lettre : le code {WELCOME_CODE} vous offre −10 % sur votre première commande. Un seul code par commande, à saisir à la dernière étape.'),
        ('Proposez-vous un emballage cadeau ?', f'Oui, pour {mad(GIFT_WRAP)} : papier de soie, ruban et carte écrite à la main avec votre message. Il se coche à la dernière étape ; les prix ne figurent pas dans le colis.'),
    ]),
]


def build_faq():
    blocks = []
    for key, title, items in FAQ:
        qs = ''.join(f'<details class="faq-item reveal"><summary>{q.replace(" ?", "&#8239;?")}{icon("plus", "icon acc-icon")}</summary><p>{a}</p></details>' for q, a in items)
        extra = ''
        if key == 'tailles':
            rows = ''.join(f'<tr><th scope="row">{s}</th><td>{fr}</td><td>{c}</td><td>{h}</td><td>{l}</td></tr>' for s, fr, c, h, l in SIZE_GUIDE)
            extra = f'<div class="faq-sizes reveal"><h3 class="faq-sub">Guide des tailles (cm)</h3>{size_table(rows)}</div>'
        blocks.append(f'<section class="faq-block" id="{key}" aria-labelledby="faq-{key}"><h2 class="faq-title reveal" id="faq-{key}">{title}</h2><div class="faq-list">{qs}</div>{extra}</section>')
    toc = ''.join(f'<li><a href="#{k}">{t}</a></li>' for k, t, _ in FAQ)
    body = page_hero([('Accueil', 'index.html'), ('Questions fréquentes', None)], 'Aide', 'Questions *fréquentes*',
                     'Livraison, retours, tailles, commande : l’essentiel en quelques lignes. Et si la réponse n’y est pas, écrivez-nous.') + f'''
<section class="section-tight faq">
  <div class="container faq-layout">
    <nav class="faq-toc" aria-label="Rubriques"><ul>{toc}</ul>
      {preview_btn('whatsapp', 'Poser une question', 'btn btn-outline btn-sm')}</nav>
    <div class="faq-content">{''.join(blocks)}</div>
  </div>
</section>'''
    ld = {'@context': 'https://schema.org', '@type': 'FAQPage', 'mainEntity': [
        {'@type': 'Question', 'name': q, 'acceptedAnswer': {'@type': 'Answer', 'text': a.replace('&nbsp;', ' ').replace('&#8239;', ' ')}}
        for _, _, items in FAQ for q, a in items]}
    write('faq', 'Questions fréquentes', f'FAQ {SITE_NAME} : livraison partout au Maroc, paiement à la livraison, échanges et retours sous {RETURNS_DAYS} jours, guide des tailles.',
          body, active='faq', extra_head='\n<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>')


def build_favoris():
    cards = ''.join(product_card(p, hidden=True) for p in PRODUCTS)
    body = page_hero([('Accueil', 'index.html'), ('Mes favoris', None)], 'Favoris', 'Mes *favoris*',
                     'Les pièces que vous avez aimées, gardées sur cet appareil. Touchez le cœur pour en retirer une.') + f'''
<section class="section-tight wish">
  <div class="container">
    <h2 class="sr-only">Pièces gardées</h2>
    <p class="result-count" role="status" aria-live="polite" data-wish-summary></p>
    <div class="product-grid" data-wish-grid>{cards}</div>
    <div class="wish-empty" data-wish-empty hidden>
      <p class="shop-empty-title">Aucun favori pour l’instant.</p>
      <p>Touchez le {icon('heart', 'icon inline-icon')} sur une pièce pour la retrouver ici.</p>
      <a class="btn btn-ink" href="boutique.html">Parcourir la boutique {icon('arrow')}</a>
    </div>
  </div>
</section>'''
    write('favoris', 'Mes favoris', f'Vos pièces favorites {SITE_NAME}, enregistrées sur cet appareil.', body, active='favoris')


def build_commande():
    attrs, hidden = netlify_attrs('commande')
    names = ('numero', 'articles', 'sous_total', 'remise_look', 'code_promo', 'remise_code', 'livraison_zone', 'livraison_frais',
             'emballage_cadeau', 'total', 'livraison_estimee', 'canal')
    order_fields = ''.join(f'<input type="hidden" name="{n}" data-o="{n}">' for n in names)
    groups = ''.join(f'<optgroup label="{z[1]} · {mad_plain(z[2])}">' + ''.join(f'<option value="{c}" data-zone="{z[0]}">{c}</option>' for c in sorted(z[4])) + '</optgroup>'
                     for z in ZONES)
    zones_json = escape(json.dumps({z[0]: {'label': z[1], 'fee': z[2], 'min': z[3][0], 'max': z[3][1]} for z in ZONES}, ensure_ascii=False))
    promos_json = escape(json.dumps(PROMOS, ensure_ascii=False))
    modes = (f'<label class="mode-card"><input type="radio" name="mode" value="Livraison à domicile" checked>'
             f'<span class="mode-ui">{icon("truck")}<strong>Livraison à domicile</strong><small>24 – 72 h partout au Maroc · dès {mad(MIN_FEE)}, offerte dès {mad(FREE_SHIPPING_FROM)}</small></span></label>'
             f'<label class="mode-card"><input type="radio" name="mode" value="Retrait en boutique">'
             f'<span class="mode-ui">{icon("store")}<strong>Retrait en boutique</strong><small>Gratuit · {ADDRESS[1]}, dès le lendemain</small></span></label>')
    zone_list = ''.join(f'<li><span>{z[1]}</span><span>{mad(z[2])} · {delay_label(z[3])}</span></li>' for z in ZONES)
    city_ctl = f'<select id="o-city" name="ville" autocomplete="address-level2" required data-rule="select" {desc_by("o-city")}><option value="">Choisir votre ville</option>{groups}</select>'
    addr_ctl = '<textarea id="o-address" name="adresse" rows="2" autocomplete="street-address" placeholder="Rue, numéro, quartier, étage…" required data-rule="address" ' + desc_by('o-address') + '></textarea>'
    gift_ctl = f'<textarea id="o-gift" name="message_cadeau" rows="3" maxlength="200" placeholder="Joyeux anniversaire ! Avec toute mon affection…" data-rule="none" {desc_by("o-gift", hint=True)}></textarea>'
    body = f'''<section class="checkout section-tight" data-checkout data-free-from="{FREE_SHIPPING_FROM}" data-shop="{SITE_NAME}"
  data-zones="{zones_json}" data-promos="{promos_json}" data-gift="{GIFT_WRAP}" data-bundle="{BUNDLE_DISCOUNT}">
  <div class="container">
    {breadcrumbs([('Accueil', 'index.html'), ('Panier', None), ('Commande', None)])}
    <ol class="co-steps" aria-label="Étapes de la commande"><li>Panier</li><li data-co-step="form" aria-current="step">Livraison</li><li data-co-step="done">Confirmation</li></ol>
    <div class="co-empty" data-co-empty hidden>
      <h1 class="page-title">Votre panier est vide</h1>
      <p>Ajoutez une pièce pour passer commande.</p>
      <a class="btn btn-ink" href="boutique.html">Découvrir la boutique {icon('arrow')}</a>
    </div>
    <div class="co-grid" data-co-main>
      <div class="co-form-wrap">
        <h1 class="co-title">Finaliser ma commande</h1>
        <form class="co-form" id="order-form" data-order-form{attrs} novalidate>
          {hidden}{order_fields}
          <input type="hidden" name="paiement" value="Paiement à la livraison">
          <fieldset class="co-block"><legend class="co-legend"><span>01</span>Vos coordonnées</legend>
            {field('o-name', 'Nom et prénom', '<input id="o-name" name="nom" autocomplete="name" required data-rule="name" ' + desc_by('o-name') + '>')}
            <div class="form-row">
              {field('o-phone', 'Téléphone', '<input id="o-phone" name="telephone" type="tel" inputmode="tel" maxlength="20" autocomplete="tel" placeholder="06 00 00 00 00" required data-rule="phone" ' + desc_by('o-phone') + '>')}
              {field('o-email', 'E-mail', '<input id="o-email" name="email" type="email" autocomplete="email" placeholder="prenom@exemple.com" required data-rule="email" ' + desc_by('o-email') + '>')}
            </div>
          </fieldset>
          <fieldset class="co-block"><legend class="co-legend"><span>02</span>Livraison ou retrait</legend>
            <div class="mode-cards">{modes}</div>
            <div class="co-address" data-address-wrap>
              {field('o-city', 'Ville', city_ctl)}
              {field('o-address', 'Adresse', addr_ctl)}
              <details class="zones"><summary>Tarifs et délais par ville{icon('plus', 'icon acc-icon')}</summary><ul class="zone-list">{zone_list}</ul>
                <p>Livraison offerte dès {mad(FREE_SHIPPING_FROM)} d’articles. Livraisons du lundi au samedi.</p></details>
            </div>
            <p class="eta" data-eta role="status" aria-live="polite"></p>
            {field('o-notes', 'Notes', '<textarea id="o-notes" name="notes" rows="2" placeholder="Créneau préféré, code d’entrée, retouche de longueur…" data-rule="none" ' + desc_by('o-notes') + '></textarea>', optional=True)}
          </fieldset>
          <fieldset class="co-block"><legend class="co-legend"><span>03</span>Une attention&#8239;?</legend>
            <label class="gift-card"><input type="checkbox" name="cadeau" value="Oui" data-gift-toggle>
              <span class="gift-ui">{icon('gift')}<span><strong>Emballage cadeau</strong><small>Papier de soie, ruban et carte écrite à la main · +{mad(GIFT_WRAP)}</small></span><span class="gift-check" aria-hidden="true">{icon('check')}</span></span></label>
            <div class="gift-msg" data-gift-msg hidden>
              {field('o-gift', 'Message de la carte', gift_ctl, optional=True, hint='<span data-gift-count>200</span> caractères restants. Les prix ne figurent pas dans le colis.')}
            </div>
          </fieldset>
          <fieldset class="co-block"><legend class="co-legend"><span>04</span>Paiement</legend>
            <div class="pay-card">{icon('cash')}<div><strong>Paiement à la livraison</strong><p>En espèces ou par carte, au moment de recevoir (ou de retirer) votre commande. Aucun paiement en ligne.</p></div>{icon('check', 'icon pay-check')}</div>
          </fieldset>
          <div class="co-actions">
            <button class="btn btn-ink btn-block" type="submit" data-order-submit>Confirmer la commande {icon('arrow')}</button>
            <button class="btn btn-wa btn-block" type="button" data-order-wa>{icon('whatsapp-brands')}Commander via WhatsApp<span class="preview-tag">aperçu</span></button>
          </div>
          <p class="form-banner" role="alert" hidden>Certains champs sont à vérifier.</p>
          <p class="form-note">{FORM_NOTE} En confirmant, vous acceptez nos <a href="faq.html#retours">conditions d’échange et de retour</a>.</p>
        </form>
      </div>
      <aside class="co-summary" aria-labelledby="sum-title">
        <h2 class="co-sum-title" id="sum-title">Récapitulatif <span data-co-count></span></h2>
        <ul class="co-items" data-co-items></ul>
        <div class="promo" data-promo>
          <label class="promo-label" for="promo-input">{icon('tag')}Code promo</label>
          <div class="promo-row"><input id="promo-input" type="text" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="20" placeholder="Ex. {WELCOME_CODE}" aria-describedby="promo-msg">
            <button class="btn btn-outline btn-sm" type="button" data-promo-apply>Appliquer</button></div>
          <p class="promo-msg" id="promo-msg" role="status" aria-live="polite" data-promo-msg></p>
        </div>
        <div class="co-totals">
          <div class="sum-row"><span>Sous-total</span><span data-co-subtotal></span></div>
          <div class="sum-row sum-discount" data-co-bundle-row hidden><span>Remise look (−{BUNDLE_DISCOUNT}&nbsp;%)</span><span data-co-bundle></span></div>
          <div class="sum-row sum-discount" data-co-promo-row hidden><span>Code <span data-co-promo-code></span> <button class="link-btn promo-remove" type="button" data-promo-remove>Retirer</button></span><span data-co-promo></span></div>
          <div class="sum-row"><span>Livraison <small data-co-zone></small></span><span data-co-fee></span></div>
          <div class="sum-row" data-co-gift-row hidden><span>Emballage cadeau</span><span>{mad(GIFT_WRAP)}</span></div>
          <p class="co-free" data-co-free></p>
          <div class="sum-row sum-total"><span>Total</span><span data-co-total></span></div>
        </div>
        <p class="cart-note">{icon('cash')}Paiement à la livraison</p>
      </aside>
    </div>
    <div class="co-done" data-co-done hidden tabindex="-1">
      <span class="done-mark" aria-hidden="true">{icon('moon')}</span>
      <p class="kicker">Commande confirmée</p>
      <h1 class="page-title" data-done-title>Merci&#8239;!</h1>
      <p class="done-number">Commande n° <strong data-done-number></strong></p>
      <div class="done-grid">
        <ul class="co-items done-items" data-done-items></ul>
        <dl class="done-details" data-done-details></dl>
      </div>
      <p class="done-note">Site de démonstration : la commande n’est transmise à personne et aucun article ne sera livré.</p>
      <div class="wa-preview" data-done-wa hidden>
        <p class="wa-preview-title">{icon('whatsapp-brands')}Message WhatsApp<span class="preview-tag">aperçu</span></p>
        <pre class="wa-preview-text" data-done-wa-text></pre>
        <p class="wa-preview-note">Voici le message qu’une vraie boutique recevrait. Ici, il n’est envoyé à personne.</p>
      </div>
      <div class="btn-row center">
        <a class="btn btn-outline" data-done-track href="suivi.html">{icon('box')}Suivre ma commande</a>
        <a class="btn btn-ink" href="boutique.html">Continuer mes achats {icon('arrow')}</a>
      </div>
    </div>
  </div>
</section>'''
    write('commande', 'Commande', f'Finaliser votre commande {SITE_NAME} : livraison partout au Maroc ou retrait en boutique, paiement à la livraison.', body,
          active='commande', body_cls='is-checkout', popup=False,
          # Empty cart known before first paint: no layout shift when app.js swaps the form for the empty state
          extra_head='\n<script>try{var c=JSON.parse(localStorage.getItem("tiziri-cart-v1"));if(!c||!c.length)document.documentElement.classList.add("co-pre-empty")}catch(e){}</script>')


def build_recherche():
    cards = ''.join(product_card(p, hidden=True) for p in PRODUCTS)
    chips = ''.join(f'<li><a class="chip-btn" href="recherche.html?q={quote(t)}">{t}</a></li>' for t in ['Abaya', 'Kimono', 'Satin', 'Lin', 'Brodée', 'Foulard', 'Rose poudré'])
    body = f'''<section class="page-hero search-hero">
  <div class="container">
    {breadcrumbs([('Accueil', 'index.html'), ('Recherche', None)])}
    {kicker('Recherche', 'anim anim-1')}
    <h1 class="page-title split" data-results-title>{split_words('Rechercher *une* *pièce*')}</h1>
    <form class="results-form anim anim-3" action="recherche.html" method="get" role="search" data-results-form>
      <label class="sr-only" for="results-input">Rechercher une pièce</label>
      {icon('search', 'icon search-icon')}
      <input id="results-input" name="q" type="search" autocomplete="off" spellcheck="false" maxlength="60" placeholder="Abaya, satin, kimono…">
      <button class="btn btn-ink btn-sm" type="submit">Rechercher</button>
    </form>
  </div>
</section>
<section class="section-tight results">
  <div class="container">
    <p class="result-count" role="status" aria-live="polite" data-results-count></p>
    <h2 class="sr-only">Résultats</h2>
    <div class="product-grid" data-results-grid>{cards}</div>
    <div class="shop-empty" data-results-empty>
      <p class="shop-empty-title">Que cherchez-vous ?</p>
      <p data-results-empty-text>Essayez un autre mot : une catégorie, une matière ou une couleur.</p>
      <ul class="search-chips">{chips}</ul>
      <a class="btn btn-outline" href="boutique.html">Toute la boutique {icon('arrow')}</a>
    </div>
  </div>
</section>
{recent_section()}'''
    write('recherche', 'Recherche', f'Rechercher une pièce {SITE_NAME} : abayas, robes, kimonos, ensembles et accessoires.', body, active='recherche',
          # A query in the URL: keep the footer below the fold until the results are drawn (no layout shift)
          extra_head='\n<script>if(/[?&]q=[^&]/.test(location.search))document.documentElement.classList.add("res-pending")</script>')


def build_suivi():
    body = page_hero([('Accueil', 'index.html'), ('Suivre ma commande', None)], 'Suivi', 'Suivre *ma* *commande*',
                     'Entrez le numéro reçu à la confirmation (il commence par TZ-) pour voir où en est votre commande.') + f'''
<section class="section-tight track" data-track>
  <div class="container track-grid">
    <div class="track-side">
      <form class="form-card track-form" data-track-form novalidate>
        <h2 class="form-title">Votre commande</h2>
        {field('t-number', 'Numéro de commande', '<input id="t-number" name="numero" autocomplete="off" autocapitalize="characters" spellcheck="false" maxlength="16" placeholder="TZ-261212-ABCD" required data-rule="order" ' + desc_by('t-number') + '>')}
        <button class="btn btn-ink btn-block" type="submit">Suivre ma commande {icon('arrow')}</button>
        <p class="track-demo"><span class="rev-badge">Démo</span>Projet concept : le suivi retrouve les commandes passées depuis ce navigateur, et avance en accéléré (une étape toutes les quelques minutes).</p>
      </form>
      <div class="track-recent" data-track-recent hidden>
        <h2 class="footer-heading">Vos commandes sur cet appareil</h2>
        <ul data-track-list></ul>
      </div>
    </div>
    <div class="track-main" aria-live="polite">
      <div class="track-empty" data-track-empty>
        {icon('box', 'icon track-icon')}
        <p class="shop-empty-title">Où en est votre commande&#8239;?</p>
        <p>Votre numéro figure sur l’écran de confirmation.</p>
      </div>
      <div class="track-missing" data-track-missing hidden tabindex="-1">
        <p class="shop-empty-title">Commande introuvable</p>
        <p>Aucune commande n° <strong data-track-missing-no></strong> sur cet appareil. Le suivi de démonstration ne retrouve que les commandes passées depuis ce navigateur.</p>
        {preview_btn('whatsapp', 'Nous écrire', 'btn btn-outline')}
      </div>
      <article class="track-result" data-track-result hidden tabindex="-1">
        <header class="track-head">
          <p class="kicker">Commande <span data-track-no></span></p>
          <h2 class="track-status" data-track-status></h2>
          <p class="track-meta" data-track-meta></p>
        </header>
        <ol class="timeline" data-track-steps></ol>
        <div class="track-items"><h3 class="footer-heading">Contenu</h3><ul class="co-items" data-track-items></ul></div>
      </article>
    </div>
  </div>
</section>'''
    write('suivi', 'Suivre ma commande', f'Suivre une commande {SITE_NAME} : statut, étapes et date de livraison estimée (démonstration).', body, active='suivi', popup=False)


JOURNAL = [
    dict(slug='journal-abaya-au-bureau', kicker='Style', title='L’abaya *au* *bureau,* en cinq gestes', plain='L’abaya au bureau, en cinq gestes',
         minutes=4, date='2026-12-02', hero='detail-blazer', alt='Veste beige ajustée, main dans la poche',
         excerpt='Une abaya peut être aussi nette qu’un tailleur. Matière, superposition, palette, accessoires, longueur : nos cinq gestes pour la porter du lundi au vendredi.',
         body=[
             ('p', 'On l’associe volontiers aux grandes occasions, mais l’abaya est peut-être la pièce la plus pratique d’une garde-robe de travail : elle se passe en dix secondes, ne marque pas et donne d’emblée une allure soignée. Encore faut-il la choisir et la porter comme une pièce de bureau, pas comme une tenue de fête. Voici nos cinq gestes.'),
             ('h2', '1. Choisir une matière mate'),
             ('p', 'Sous les néons, le satin brille trop. Préférez un crêpe léger, au toucher mat, qui tombe droit et ne se froisse pas après deux heures de réunion. Notre Abaya Perle a été pensée pour ça : une coupe évasée, des manches kimono qui laissent les bras libres et un gris qui s’accorde à tout.'),
             ('h2', '2. Structurer la silhouette'),
             ('p', 'Une abaya très ample peut sembler flottante dans un cadre professionnel. Il suffit d’un élément structurant : une ceinture fine nouée bas, une veste longue portée ouverte, ou un kimono en crêpe posé par-dessus. Les épaules se dessinent, la ligne s’allonge, et la tenue passe du salon à la salle de réunion.'),
             ('quote', 'Une seule pièce forte par tenue. Le reste l’accompagne.'),
             ('h2', '3. Une palette courte'),
             ('p', 'Noir, gris perle, sable, ivoire : quatre couleurs suffisent pour composer une semaine entière sans se poser de question. Elles s’associent entre elles, vieillissent bien et laissent la place à un seul accent : un foulard de couleur, une broderie, une créole dorée.'),
             ('h2', '4. Des accessoires choisis'),
             ('p', 'Le foulard est la pièce qui travaille le plus. En soie lavée, il tient sans épingles toute la journée et ne chauffe pas. Ajoutez des créoles discrètes qui dépassent juste ce qu’il faut, un grand cabas pour l’ordinateur et le carnet, et tout est dit.'),
             ('h2', '5. Soigner la longueur'),
             ('p', 'Une abaya de bureau s’arrête à un ou deux centimètres du sol avec vos chaussures de tous les jours, pas avec vos talons du samedi. Trop longue, elle s’use et se salit ; trop courte, elle casse la ligne. En boutique, la retouche de longueur est offerte : venez avec les chaussures que vous porterez le plus.'),
         ],
         products=['abaya-perle', 'kimono-sable', 'foulard-soie', 'creoles-lune']),
    dict(slug='journal-couleurs-saison', kicker='Tendances', title='Les couleurs *de* *l’hiver*', plain='Les couleurs de l’hiver',
         minutes=4, date='2026-11-18', hero='lb-duo-2', alt='Deux abayas brodées, mauve et gris perle',
         excerpt='Bordeaux, émeraude, rose poudré, sauge : quatre teintes, profondes ou douces, pour réchauffer les neutres de la saison, et la façon de les associer.',
         body=[
             ('p', 'L’hiver ne se résume pas au noir. Cette saison, nous avons teint nos pièces phares dans quatre couleurs choisies pour leur profondeur dans la lumière basse de décembre, et pour leur façon de s’accorder aux neutres que vous avez déjà.'),
             ('h2', 'Le bordeaux, la chaleur en profondeur'),
             ('p', 'Plus doux que le noir, plus élégant que le rouge, le bordeaux révèle les reflets du satin à chaque mouvement. L’Abaya Saphir existe désormais dans cette teinte : portez-la avec un voile ivoire pour la lumière, ou ton sur ton pour une silhouette longue et nette.'),
             ('h2', 'L’émeraude, pour les grands soirs'),
             ('p', 'Un vert profond qui fait chanter les broderies écrues de notre Abaya Fès. C’est la couleur des mariages d’hiver et des dîners de fête : elle se suffit à elle-même, avec des bijoux dorés et un foulard clair.'),
             ('quote', 'Une couleur forte se porte avec des neutres chauds : ivoire, sable, or. Jamais avec une autre couleur forte.'),
             ('h2', 'Le rose poudré, tout en douceur'),
             ('p', 'La Robe Céleste, jusqu’ici en céladon, se décline en rose poudré. Une teinte lumineuse sans être sucrée, qui adoucit un kimono sable ou un manteau camel, et qui se porte aussi bien le jour que le soir.'),
             ('h2', 'Sauge et olive, par les accessoires'),
             ('p', 'Pour essayer la couleur sans changer toute sa tenue, commencez par le foulard ou l’étole. Le Foulard Soie en sauge éclaire le teint en hiver ; l’Étole Douceur en olive réchauffe une abaya noire ou grise.'),
             ('h2', 'Comment les associer'),
             ('p', 'Gardez une base neutre (noir, gris perle, sable ou ivoire) et ajoutez une seule couleur de saison. Le bordeaux et l’olive aiment le sable et l’or ; l’émeraude et le rose poudré préfèrent l’ivoire et le gris perle.'),
         ],
         products=['abaya-saphir:bordeaux', 'abaya-indigo:emeraude', 'robe-celeste:rose', 'foulard-soie:sauge']),
    dict(slug='journal-entretien-matieres', kicker='Entretien', title='Satin, crêpe, lin, soie : *le* *guide* *d’entretien*', plain='Satin, crêpe, lin, soie : le guide d’entretien',
         minutes=5, date='2026-10-27', hero='lb-soie', alt='Plis d’une soie champagne',
         excerpt='Bien lavées et bien rangées, vos pièces gardent leur tombé des années. Matière par matière, les gestes qui font la différence.',
         body=[
             ('p', 'Une belle pièce se garde longtemps, à condition de la traiter selon sa matière. Voici les gestes que nous appliquons à l’atelier et que nous vous conseillons à la maison. En cas de doute, l’étiquette a toujours le dernier mot.'),
             ('h2', 'Le satin'),
             ('p', 'Lavage à la main à l’eau froide, ou cycle délicat à 30 °C, toujours à l’envers et dans un filet. Pas d’essorage : roulez la pièce dans une serviette éponge pour retirer l’eau, puis faites-la sécher à plat ou sur un cintre large, loin du soleil. Repassage doux, sur l’envers, ou mieux, à la vapeur.'),
             ('h2', 'Le crêpe'),
             ('p', 'Plus résistant qu’il n’y paraît, le crêpe aime le cycle délicat à 30 °C. Évitez l’assouplissant, qui alourdit la fibre et la fait briller. Un défroissage à la vapeur suffit le plus souvent ; sinon, un fer tiède et une pattemouille.'),
             ('quote', 'La vapeur est l’amie de toutes nos matières : elle défroisse sans écraser la fibre.'),
             ('h2', 'Le lin'),
             ('p', 'Le lin se lave en machine à 30 °C et se froisse joliment : c’est son charme. Sortez-le dès la fin du cycle, secouez-le et faites-le sécher sur un cintre ; la plupart des plis tombent d’eux-mêmes. Pour un rendu net, repassez-le encore légèrement humide.'),
             ('h2', 'La soie'),
             ('p', 'Lavage à la main, à l’eau froide, avec un savon doux. Ne frottez pas, ne tordez pas : pressez doucement. Séchez à plat sur une serviette, à l’ombre. Les foulards se repassent à fer doux, sur l’envers, avant d’être tout à fait secs.'),
             ('h2', 'Ranger ses pièces'),
             ('p', 'Abayas et kimonos se rangent sur des cintres larges, jamais sur des pinces qui marquent l’épaule. Les pièces brodées ou perlées se plient entre deux feuilles de papier de soie pour ne pas s’étirer. Pour l’été, une housse en coton plutôt qu’en plastique : la matière doit respirer.'),
         ],
         products=['robe-celeste', 'abaya-perle', 'robe-lin', 'foulard-soie']),
]


def journal_card(a, heading='h2'):
    return (f'<article class="j-card reveal"><a class="j-media img-reveal" href="{a["slug"]}.html" tabindex="-1" aria-hidden="true">'
            f'{picture(a["hero"], "", "(max-width: 900px) 100vw, 33vw")}</a>'
            f'<p class="j-meta"><span>{a["kicker"]}</span><span>{a["minutes"]} min de lecture</span></p>'
            f'<{heading} class="j-title"><a href="{a["slug"]}.html">{a["plain"]}</a></{heading}><p class="j-excerpt">{a["excerpt"]}</p>'
            f'<a class="link-arrow" href="{a["slug"]}.html" aria-label="Lire « {escape(a["plain"])} »">Lire l’article {icon("arrow")}</a></article>')


def build_journal():
    cards = ''.join(journal_card(a) for a in JOURNAL)
    body = page_hero([('Accueil', 'index.html'), ('Le journal', None)], 'Le journal', 'Le *journal*',
                     'Conseils de style, couleurs de saison et gestes d’entretien : les carnets de l’atelier, pour bien porter et bien garder vos pièces.') + f'''
<section class="section-tight journal">
  <div class="container"><div class="j-grid" data-stagger="0.12">{cards}</div></div>
</section>
{newsletter()}'''
    write('journal', 'Le journal', f'Le journal {SITE_NAME} : conseils de style, couleurs de la saison et guide d’entretien des matières.', body, active='journal')
    for a in JOURNAL:
        build_article(a)


def build_article(a):
    blocks = []
    for kind, text in a['body']:
        if kind == 'p':
            blocks.append(f'<p class="reveal">{text}</p>')
        elif kind == 'h2':
            blocks.append(f'<h2 class="art-h2 reveal">{text}</h2>')
        elif kind == 'quote':
            blocks.append(f'<blockquote class="art-quote reveal"><p>{text}</p></blockquote>')
    cards = []
    for ref in a['products']:
        slug, _, color = ref.partition(':')
        cards.append(product_card(BY_SLUG[slug], color=color or None))
    others = ''.join(journal_card(o, 'h3') for o in JOURNAL if o is not a)
    body = f'''<article class="article">
  <header class="art-head container">
    {breadcrumbs([('Accueil', 'index.html'), ('Le journal', 'journal.html'), (a['plain'], None)])}
    <p class="j-meta anim anim-1"><span>{a['kicker']}</span><span>{a['minutes']} min de lecture</span><span>{fr_date(a['date'])}</span></p>
    <h1 class="page-title art-title split">{split_words(a['title'])}</h1>
    <p class="page-intro anim anim-3">{a['excerpt']}</p>
  </header>
  <div class="art-hero img-reveal">{picture(a['hero'], a['alt'], '100vw', lazy=False, priority=True)}</div>
  <div class="art-body container narrow">{''.join(blocks)}</div>
</article>
<section class="section-tight art-products" aria-labelledby="art-p-title">
  <div class="container">
    {section_head('Shopper l’article', 'Les pièces *de* *l’article*', heading_id='art-p-title')}
    <div class="product-grid" data-stagger="0.1">{''.join(cards)}</div>
  </div>
</section>
<section class="section-tight art-more tint" aria-labelledby="art-more-title">
  <div class="container">
    {section_head('Le journal', 'À lire *aussi*', heading_id='art-more-title', link=('journal.html', 'Tous les articles'))}
    <div class="j-grid j-grid-2">{others}</div>
  </div>
</section>'''
    ld = {'@context': 'https://schema.org', '@type': 'Article', 'headline': a['plain'], 'description': a['excerpt'], 'datePublished': a['date'],
          'image': SITE_URL + largest(a['hero']), 'author': {'@type': 'Organization', 'name': SITE_NAME}, 'publisher': {'@type': 'Organization', 'name': SITE_NAME}}
    write(a['slug'], a['plain'], a['excerpt'], body, active='journal', preload=[(a['hero'], None, '100vw')],
          extra_head='\n<script type="application/ld+json">' + json.dumps(ld, ensure_ascii=False) + '</script>')


CATALOG = 'assets/catalog.json'


def media_ref(name):
    """{n: name, v: [[file width suffix, real width], ...]}: app.js builds src / srcset from it."""
    return {'n': name, 'v': [[int(path.rsplit('-', 1)[1].split('.')[0]), vw] for vw, _, path in variants(name)]}


def build_catalog():
    items = []
    for p in PRODUCTS:
        avg, n = rating_of(p)
        items.append({
            'slug': p['slug'], 'name': p['name'], 'cat': p['cat'], 'catName': CAT_SINGULAR[p['cat']], 'price': p['price'],
            'material': p['material'], 'desc': p['desc'], 'url': product_url(p), 'new': p['new'], 'pop': p['pop'],
            'stock': p['stock'], 'rating': avg, 'reviews': n,
            'colors': [{'key': c, 'label': COLORS[c][0], 'sw': COLORS[c][1], 'family': COLOR_FAMILY[c],
                        'imgs': [media_ref(i) for i in imgs_of(p, c)]} for c in p['colors']],
        })
    (ROOT / CATALOG).write_text(json.dumps({'products': items}, ensure_ascii=False, separators=(',', ':')), encoding='utf-8')


def build_mentions():
    credits = []
    credits_file = ROOT / 'CREDITS.md'
    if credits_file.exists():
        for line in credits_file.read_text(encoding='utf-8').splitlines():
            if line.startswith('- '):
                credits.append(f'<li>{escape(line[2:].replace("`", ""))}</li>')
    blocks = [
        ('editeur', 'Éditeur', f'{SITE_NAME} est une boutique fictive, imaginée pour un projet concept. Conception, design et développement du site : Firdaous. Adresse indiquée à titre d’exemple : {ADDRESS[0]}, {ADDRESS[1]}.'),
        ('hebergement', 'Hébergement', 'Le site est hébergé par GitHub Pages (GitHub, Inc., 88 Colin P. Kelly Jr. Street, San Francisco, CA 94107, États-Unis).'),
        ('commandes', 'Commandes', f'Les commandes passées sur le site ou via WhatsApp sont livrées partout au Maroc ({zones_text()} ; offerte dès {mad(FREE_SHIPPING_FROM)}) ou retirées en boutique. Aucun paiement n’est demandé en ligne : le règlement se fait à la livraison. Ce site étant un projet concept, aucune commande n’est transmise ni expédiée.'),
        ('donnees', 'Données personnelles', 'Site de démonstration : les formulaires (commande, contact, lettre d’information, avis, alerte de retour en stock) n’envoient rien. Ce que vous y saisissez reste dans votre navigateur et n’est transmis à personne.'),
        ('cookies', 'Cookies et stockage', 'Le site ne dépose aucun cookie et ne charge aucun outil de mesure d’audience. Votre panier, vos favoris, les pièces vues récemment, votre code promo et l’historique de vos commandes (pour le suivi de démonstration) sont gardés dans votre navigateur (localStorage) et ne quittent jamais votre appareil.'),
        ('medias', 'Polices, icônes et médias', 'Polices Cormorant et Jost (SIL Open Font License), logos WhatsApp et Instagram de Font Awesome Free (CC BY 4.0), photos Pexels et vidéos Mixkit sous leurs licences gratuites. Tout est servi depuis ce site.'),
    ]
    items = ''.join(f'<section class="legal-block reveal" id="{k}"><h2>{h}</h2><p>{t}</p></section>' for k, h, t in blocks)
    body = page_hero([('Accueil', 'index.html'), ('Mentions légales', None)], 'Informations', 'Mentions *légales*',
                     'Ce qu’il faut savoir sur ce site, vos commandes, vos données et les crédits photo.') + f'''
<section class="section-tight legal">
  <div class="container narrow">
    {items}
    <section class="legal-block reveal" id="credits"><h2>Crédits</h2><ul class="credits">{''.join(credits)}</ul></section>
  </div>
</section>'''
    write('mentions', 'Mentions légales', f'Mentions légales, données personnelles et crédits photo du site {SITE_NAME}.', body, active='mentions')


def build_404():
    picks = [BY_SLUG[s] for s in ('abaya-perle', 'kimono-sable', 'robe-celeste', 'ensemble-cape')]
    body = f'''<section class="nf">
  <div class="container nf-inner">
    <p class="nf-code anim anim-1" aria-hidden="true">4{icon('moon', 'icon nf-moon')}4</p>
    <h1 class="page-title split">{split_words('Cette page s’est égarée *au* *clair* *de* *lune.*')}</h1>
    <p class="page-intro anim anim-3">Le lien est peut-être erroné, ou la pièce n’est plus en ligne. Voici de quoi retrouver votre chemin.</p>
    <div class="btn-row center anim anim-4"><a class="btn btn-ink" href="index.html">Retour à l’accueil {icon('arrow')}</a><a class="btn btn-outline" href="boutique.html">La boutique</a></div>
  </div>
</section>
<section class="section-tight">
  <div class="container"><h2 class="sr-only">Nos pièces les plus aimées</h2><div class="product-grid" data-stagger="0.1">{''.join(product_card(p) for p in picks)}</div></div>
</section>'''
    write('404', 'Page introuvable', 'Cette page n’existe pas (ou plus).', body, active='404', base_href=SITE_ROOT)


def build_seo_files():
    pages = (['index', 'boutique', 'lookbook', 'journal'] + [a['slug'] for a in JOURNAL] + ['a-propos', 'contact', 'faq', 'suivi', 'mentions']
             + [product_url(p)[:-5] for p in PRODUCTS])
    today = date.today().isoformat()
    urls = ''.join(f'  <url><loc>{SITE_URL}{"" if p == "index" else p + ".html"}</loc><lastmod>{today}</lastmod></url>\n' for p in pages)
    (ROOT / 'sitemap.xml').write_text(
        '<?xml version="1.0" encoding="UTF-8"?>\n'
        '<!-- Generated by build.py. Concept site: every page also carries noindex (DEMO = True). -->\n'
        f'<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n{urls}</urlset>\n', encoding='utf-8')
    (ROOT / 'robots.txt').write_text(
        '# Generated by build.py. Crawling is allowed so search engines can read the noindex tag (concept project).\n'
        f'User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n', encoding='utf-8')
    manifest = {'name': SITE_NAME, 'short_name': SITE_NAME, 'lang': 'fr', 'start_url': './', 'display': 'standalone',
                'background_color': '#F6F1E9', 'theme_color': '#F6F1E9',
                'icons': [{'src': 'icon-192.png', 'sizes': '192x192', 'type': 'image/png'},
                          {'src': 'icon-512.png', 'sizes': '512x512', 'type': 'image/png'},
                          {'src': 'favicon.svg', 'sizes': 'any', 'type': 'image/svg+xml'}]}
    (ROOT / 'site.webmanifest').write_text(json.dumps(manifest, ensure_ascii=False, indent=2), encoding='utf-8')


def main():
    build_catalog()
    build_index()
    build_boutique()
    for p in PRODUCTS:
        build_product(p)
    build_lookbook()
    build_about()
    build_contact()
    build_faq()
    build_favoris()
    build_commande()
    build_recherche()
    build_suivi()
    build_journal()
    build_mentions()
    build_404()
    build_seo_files()


if __name__ == '__main__':
    main()
