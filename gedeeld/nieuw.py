#!/usr/bin/env python3
"""nieuw.py <map> "<adres of coordinaten>" [--titel "Naam van het gebouw"] [--straal 100] [--pand BAG-nummer] [--omtrek "x,y x,y ..."] [--verdwenen]
Begint een nieuw gebouw: mappen en scripts uit het sjabloon, meetgegevens van de plek (plek.py), omgeving (buurt.py) en een lijst met bronnen. Bouwt nog niets.
Bestaat de map al, dan worden alleen ontbrekende bestanden toegevoegd en de meetgegevens ververst."""
import argparse, json, math, os, re, shutil, subprocess, sys, unicodedata
H = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, H); sys.dont_write_bytecode = True
def zoeker(plek, R, P):
    """standpunten zoeken die niet in een buurpand staan en vrij zicht op het gebouw hebben"""
    import shapely, shapely.affinity
    B = [(g.buffer(.6), max(q[2] for q in o['v']) - P['N']) for o in json.load(open(R + '/scripts/lokaal/buurt_3dbag.json')) if plek.pid(o['id']) not in P['panden'] for g in [shapely.affinity.translate(plek.grond(o), -P['O'][0], -P['O'][1])]]; om = shapely.Polygon(P['omtrek']).buffer(0)
    def dicht(p, t):
        """hoeveel van het zicht op het gebouw wordt geblokkeerd (0-1); 9 = in een pand"""
        if any(p[2] < hb + .5 and g.contains(shapely.Point(p[:2])) for g, hb in B): return 9.
        n = 0; Q = [om.exterior.interpolate(i / 12, normalized=True) for i in range(12)]; Q = sorted(Q, key=lambda q: math.dist((q.x, q.y), p[:2]))[:6]
        for q in Q:
            l = shapely.LineString([p[:2], (q.x, q.y)]).difference(om)
            for g, hb in B:
                c = l.intersection(g)
                if not c.is_empty and c.length > .8 and p[2] + (t[2] - p[2]) * min(1, shapely.Point(p[:2]).distance(c) / max(l.length, .1)) < hb: n += 1; break
        return n / len(Q)
    def zoek(g, d, hh, t):
        best = None
        for hoog in (0, max(6, P['hoog'][1] * .8), P['hoog'][1] + 8, P['hoog'][1] + 18):
            for dg in (0, 15, -15, 30, -30):
                for f in (1, 1.25, .8, 1.5, .62):
                    a = math.radians(g + dg); p = (round(d * f * math.sin(a), 1), round(d * f * math.cos(a), 1), round(hh + hoog, 1))
                    if om.distance(shapely.Point(p[:2])) < 3: continue
                    k = dicht(p, t) + abs(dg) / 400 + abs(f - 1) / 6 + (.25 + hoog / 60 if hoog else 0)
                    if best is None or k < best[0]: best = (k, p)
        return best[1]
    return zoek
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('map'); a.add_argument('plek'); a.add_argument('--titel'); a.add_argument('--slug'); a.add_argument('--straal', type=int, default=100); a.add_argument('--pand', action='append', default=[]); a.add_argument('--omtrek'); a.add_argument('--verdwenen', action='store_true'); A = a.parse_args()
    R = os.path.abspath(A.map); slug = A.slug or os.path.basename(R)
    if not re.fullmatch(r'[a-z0-9]+(-[a-z0-9]+)*', slug): sys.exit('Mapnaam mag alleen kleine letters, cijfers en streepjes hebben: ' + slug)
    if os.path.isdir(R) and os.listdir(R) and not os.path.exists(R + '/scripts/lokaal/lok.py'): sys.exit('%s bestaat al en is geen model van dit sjabloon' % R)
    import plek; titel = A.titel or slug.replace('-', ' ').capitalize(); naam = '_'.join(w[:1].upper() + w[1:] for w in re.findall('[A-Za-z0-9]+', unicodedata.normalize('NFKD', titel).encode('ascii', 'ignore').decode()))
    if naam[:1].isdigit(): naam = 'Model_' + naam
    os.makedirs(R, exist_ok=True); P = plek.main([R, A.plek, '--straal', str(A.straal)] + [x for p in A.pand for x in ('--pand', p)] + (['--omtrek', A.omtrek] if A.omtrek else []) + (['--verdwenen'] if A.verdwenen else []))
    # standpunten rond het gebouw, op afstand naar de grootte
    r = math.hypot(*P['maat']) / 2; h = max(3, P['hoog'][1]); d = r + max(11, 1.5 * h, 1.1 * r); z = round(h * .45, 1); vrij = zoeker(plek, R, P)
    hk = lambda p, t: round(min(85, 2 * math.degrees(math.atan(max(h * .62, r * .85) / math.dist(p, t)))) + 5)
    def cam(g, hh, t, f=1.):
        p = vrij(g, d * f, hh, t); return p, t, hk(p, t)
    C = {'geheel': cam(210, 4., (0, 0, z), 1.1), 'zuid': cam(180, 1.7, (0, 0, z)), 'oost': cam(90, 1.7, (0, 0, z)), 'noord': cam(0, 1.7, (0, 0, z)), 'west': cam(270, 1.7, (0, 0, z)), 'lucht': cam(215, round(h + d * .9, 1), (0, 0, round(h * .3, 1)), 1.1)}
    V = {'@SLUG@': slug, '@NAAM@': naam, '@TITEL@': titel, '@NAP@': '%+.2f' % P['N'], '@CAM@': repr(C), '@GAZON@': '%.1f' % min(25, r + 10)}; nieuw = 0
    for m, _, F in os.walk(H + '/sjabloon'):
        for f in F:
            if f.endswith('.pyc'): continue
            q = os.path.relpath(os.path.join(m, f), H + '/sjabloon'); q = '.gitignore' if q == 'gitignore' else q; u = os.path.join(R, q)
            if os.path.exists(u): continue
            os.makedirs(os.path.dirname(u), exist_ok=True); s = open(os.path.join(m, f)).read()
            for a_, b_ in V.items(): s = s.replace(a_, b_)
            open(u, 'w').write(s); shutil.copymode(os.path.join(m, f), u); nieuw += 1
    for f in 'gereedschap.py bekleding.py vrij.py beelden.py contact.py buurt.py plek.py bronnen.py passen.py proef.sh render.sh'.split():
        if not os.path.exists(R + '/scripts/' + f): shutil.copy(H + '/' + f, R + '/scripts/' + f); nieuw += 1
    for m in ('model', 'renders', 'referentie'): os.makedirs(R + '/' + m, exist_ok=True)
    subprocess.run([sys.executable, '-B', R + '/scripts/buurt.py'], check=True)
    import bronnen; open(R + '/referentie/RECHTEN.md', 'w').write(bronnen.rechten(bronnen.lees(R))); print('%d bestanden klaargezet in %s' % (nieuw, R))
    print('Verder:\n  1. bekijk scripts/lokaal/lucht_*.jpg: is dit het goede pand?\n  2. foto\'s zoeken:  scripts/bronnen.py zoek\n  3. bouwen:         nelleke %s bouw   (of scripts/bouw.sh met FreeCAD open)' % A.map)
if __name__ == '__main__': main()
