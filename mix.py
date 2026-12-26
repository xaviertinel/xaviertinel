"""Dessine les barres du mix électrique (France, Espagne, monde) à partir des données ouvertes d'Ember.

Usage : python3 mix.py            (télécharge les données)
        python3 mix.py fichier.csv
Aucune dépendance. Lancé chaque mois par .github/workflows/mix.yml.
"""
import collections
import csv
import io
import sys
import urllib.request

URL = 'https://files.ember-energy.org/public-downloads/generation/outputs/release_generation_monthly_global.csv'
ZONES = [('France', 'France'), ('Spain', 'Espagne'), ('World', 'Monde')]
SOURCES = [
    ('Nucléaire', ['Nuclear']), ('Hydro', ['Hydro']), ('Éolien', ['Wind']), ('Solaire', ['Solar']),
    ('Autres', ['Bioenergy', 'Other renewables', 'Other fossil']), ('Gaz', ['Gas']), ('Charbon', ['Coal']),
]
MOIS = 'janvier février mars avril mai juin juillet août septembre octobre novembre décembre'.split()
POLICE = "font-family=\"'Helvetica Neue',Helvetica,Arial,sans-serif\""
THEMES = {
    'light': dict(encre='#18181b', gris='#63636b', gaz='#ea6a2a', charbon='#27272a',
                  c=['#8b5cf6', '#2f7bf0', '#12a594', '#f5c211', '#c3c6cc']),
    'dark': dict(encre='#f4f4f5', gris='#a1a1aa', gaz='#ff8a4c', charbon='#e4e4e7',
                 c=['#a97bff', '#4c8dff', '#2cc5ae', '#ffd43b', '#6b7078']),
}


def lire(flux):
    prod, mois = collections.defaultdict(dict), collections.defaultdict(set)
    for r in csv.DictReader(flux):
        if r['Area'] in [z for z, _ in ZONES]:
            prod[r['Area'], r['Date']][r['Electricity source']] = float(r['Generation (TWh)'] or 0)
            mois[r['Area']].add(r['Date'])
    # Les 12 derniers mois disponibles pour les trois zones à la fois
    communs = sorted(set.intersection(*(mois[z] for z, _ in ZONES)))[-12:]
    n = lambda d: int(d[:4]) * 12 + int(d[5:7])
    if len(communs) < 12 or n(communs[-1]) - n(communs[0]) != 11:
        raise SystemExit('Données incomplètes, les images ne changent pas')
    parts = {}
    for z, _ in ZONES:
        somme = lambda s: sum(prod[z, m].get(s, 0) for m in communs)
        total = somme('Total generation')
        parts[z] = ([sum(map(somme, ss)) / total * 100 for _, ss in SOURCES], 100 - somme('Fossil') / total * 100)
    return communs, parts


def dessiner(mois, parts, theme, large):
    t = THEMES[theme]
    encre, gris = t['encre'], t['gris']
    W, H = (800, 372) if large else (400, 448)
    fond = t['c'] + ['url(#g)', 'url(#c)']
    nom = lambda m: f'{MOIS[int(m[5:7]) - 1]} {m[:4]}'
    trame = lambda i, c: (f'<pattern id="{i}" width="4" height="4" patternUnits="userSpaceOnUse">'
                          f'<path d="M0 0h2v2H0zM2 2h2v2H2z" fill="{c}" shape-rendering="crispEdges"/></pattern>')
    fr = f'{parts["France"][1]:.0f}'
    b = f'<defs>{trame("g", t["gaz"])}{trame("c", t["charbon"])}</defs>'
    if large:
        b += f'<text y="24" {POLICE} font-weight="600" font-size="23" letter-spacing="-.4" fill="{encre}">La France produit {fr} % de son électricité sans énergies fossiles</text>'
    else:
        b += f'<text y="22" {POLICE} font-weight="600" font-size="21" letter-spacing="-.4" fill="{encre}">La France produit {fr} % de son<tspan x="0" dy="25">électricité sans énergies fossiles</tspan></text>'
    for i, (z, titre) in enumerate(ZONES):
        y = (66 if large else 88) + i * 98
        valeurs, propre = parts[z]
        b += (f'<text y="{y}" {POLICE} font-weight="600" font-size="17" fill="{encre}">{titre}</text>'
              f'<text x="{W}" y="{y}" text-anchor="end" {POLICE} font-size="15" fill="{gris}"><tspan font-weight="600" fill="{encre}">{propre:.0f} %</tspan> sans fossiles</text>'
              f'<clipPath id="k{i}"><rect y="{y + 11}" width="{W}" height="22" rx="5"/></clipPath><g clip-path="url(#k{i})">')
        x, noms = 0, ''
        for (source, _), p, f in zip(SOURCES, valeurs, fond):
            w = p * W / 100
            if w > .8:
                b += f'<rect x="{x:.1f}" y="{y + 11}" width="{max(.6, w - 2.5):.1f}" height="22" fill="{f}"/>'
            if w >= (40 if large else 34):
                if not large:
                    noms += f'<text x="{x:.1f}" y="{y + 51}" {POLICE} font-size="14" fill="{encre}">{p:.0f} %</text>'
                elif w >= 95:
                    noms += f'<text x="{x:.1f}" y="{y + 51}" {POLICE} font-size="13" fill="{gris}">{source} <tspan fill="{encre}">{p:.0f} %</tspan></text>'
                else:
                    noms += (f'<text x="{x:.1f}" y="{y + 51}" {POLICE} font-size="13" fill="{gris}">{source}</text>'
                             f'<text x="{x:.1f}" y="{y + 66}" {POLICE} font-size="13" fill="{encre}">{p:.0f} %</text>')
            x += w
        b += '</g>' + noms
    if large:
        b += f'<text y="362" {POLICE} font-size="13" fill="{gris}">Production d’électricité, de {nom(mois[0])} à {nom(mois[-1])}. Trame en pixels : gaz et charbon. Source : Ember, CC BY 4.0</text>'
    else:
        for j, ((source, _), f) in enumerate(zip(SOURCES, fond)):
            X, Y = j % 4 * 100, 378 + j // 4 * 24
            b += f'<rect x="{X}" y="{Y}" width="12" height="12" rx="3" fill="{f}"/><text x="{X + 18}" y="{Y + 11}" {POLICE} font-size="14" fill="{gris}">{source}</text>'
        b += f'<text y="440" {POLICE} font-size="12.5" fill="{gris}">De {nom(mois[0])} à {nom(mois[-1])}. Source : Ember, CC BY 4.0</text>'
    label = 'Mix électrique sur 12 mois. ' + ', '.join(f'{n} : {parts[z][1]:.0f} % sans énergies fossiles' for z, n in ZONES)
    return f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" role="img" aria-label="{label}"><title>{label}</title>{b}</svg>\n'


if __name__ == '__main__':
    if len(sys.argv) > 1:
        flux = open(sys.argv[1], encoding='utf-8-sig')
    else:
        req = urllib.request.Request(URL, headers={'User-Agent': 'Mozilla/5.0'})
        flux = io.TextIOWrapper(urllib.request.urlopen(req, timeout=120), encoding='utf-8-sig')
    mois, parts = lire(flux)
    for theme in THEMES:
        for large, suffixe in ((True, ''), (False, '-mobile')):
            with open(f'assets/mix{suffixe}-{theme}.svg', 'w', encoding='utf-8') as f:
                f.write(dessiner(mois, parts, theme, large))
    print(mois[0], mois[-1], {z: round(p[1], 1) for z, p in parts.items()})
