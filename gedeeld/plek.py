#!/usr/bin/env python3
"""plek.py: haalt alle open meetgegevens van een plek in Nederland op en legt meteen de bronnen vast (bronnen.py).
  plek.py <map> "<adres>"        of "51.47895,4.3059" of een RD-punt "79881,388317" of "rijksmonument 517119"
Resultaat in scripts/lokaal/: plek.json, dsm.npy en dtm.npy (laserhoogte, 0,5 m), lucht_<jaar>_<m>.jpg, buurt_3dbag.json. Daarna maakt buurt.py er de omgeving van.
Nodig: numpy, scipy, pillow, shapely (zitten in het image en in de Python van FreeCAD)."""
import argparse, io, json, math, os, re, sys, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
import numpy as np, shapely, shapely.geometry
from PIL import Image
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import bronnen
get = lambda u: bronnen.haal(u)
q = urllib.parse.urlencode
def rd(lat, lon):
    """WGS84 naar RD (benadering van het Kadaster, ca. 0,3 m)"""
    p = .36 * (lat - 52.15517440); l = .36 * (lon - 5.38720621)
    X = [(0, 1, 190094.945), (1, 1, -11832.228), (2, 1, -114.221), (0, 3, -32.391), (1, 0, -.705), (3, 1, -2.340), (1, 3, -.608), (0, 2, -.008), (2, 3, .148)]
    Y = [(1, 0, 309056.544), (0, 2, 3638.893), (2, 0, 73.077), (1, 2, -157.984), (3, 0, 59.788), (0, 1, .433), (2, 2, -6.439), (1, 1, -.032), (0, 4, .092), (1, 4, -.054)]
    return 155000 + sum(c * p**a * l**b for a, b, c in X), 463000 + sum(c * p**a * l**b for a, b, c in Y)
def wgs(x, y):
    """RD naar WGS84: rd() omkeren in een paar stappen"""
    la, lo = 52.155, 5.387
    for _ in range(8): X, Y = rd(la, lo); la += (y - Y) / 111250; lo += (x - X) / (111320 * math.cos(math.radians(la)))
    return la, lo
def vind(s, R='.'):
    m = re.fullmatch(r'\s*(?:rijksmonument|rm)\s*(\d{3,6})\s*', s, re.I)
    if m: a, t = bronnen.monument(R, m[1]); print(t); s = re.sub(r'\bte\b', '', a)
    m = re.fullmatch(r'\s*(-?[\d.]+)\s*[, ]\s*(-?[\d.]+)\s*', s)
    if m:
        a, b = map(float, m.groups())
        if a < 100: return s, *rd(a, b), a, b
        return s, a, b, *wgs(a, b)
    zoek = lambda **k: json.loads(get('https://api.pdok.nl/bzk/locatieserver/search/v3_1/free?' + q(dict(q=s, rows=5, fl='weergavenaam,type,centroide_rd,centroide_ll,score', **k))))['response']['docs']
    nr = re.search(r'[A-Za-z]\s+(\d+)', s); D = (zoek(fq='type:adres AND huisnummer:' + nr.group(1)) if nr else []) or zoek()      # met huisnummer: liever het adres dan de straat
    if not D: sys.exit('Geen plek gevonden voor: ' + s)
    for d in D: print('  %s (%s)' % (d['weergavenaam'], d['type']))
    g = lambda t: tuple(map(float, re.findall(r'[\d.]+', t))); x, y = g(D[0]['centroide_rd']); lo, la = g(D[0]['centroide_ll'])
    if D[0]['type'] != 'adres': print('LET OP: dit is geen adres maar een %s; controleer de plek of geef coordinaten' % D[0]['type'])
    return D[0]['weergavenaam'], x, y, la, lo
def ahn(D, k, x, y, h):
    b = get('https://service.pdok.nl/rws/ahn/wcs/v1_0?' + q([('service', 'WCS'), ('version', '2.0.1'), ('request', 'GetCoverage'), ('coverageId', k + '_05m'), ('subset', 'x(%d,%d)' % (x - h, x + h)), ('subset', 'y(%d,%d)' % (y - h, y + h)), ('format', 'image/tiff')]))
    a = np.array(Image.open(io.BytesIO(b))).astype(np.float32); a[abs(a) > 1e4] = np.nan; np.save(D + k + '.npy', a); return '%s %s, %.1f tot %.1f m NAP, %d%% leeg' % (k, a.shape, np.nanmin(a), np.nanmax(a), 100 * np.isnan(a).mean())
def lagen():
    """jaargangen met hoge resolutie, nieuwste eerst"""
    c = get('https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0?service=WMS&request=GetCapabilities').decode('utf8', 'replace'); return sorted(set(re.findall(r'<Name>(\d{4}_orthoHR)</Name>', c)), reverse=True)
def foto(D, laag, x, y, h, n=1400):
    b = get('https://service.pdok.nl/hwh/luchtfotorgb/wms/v1_0?' + q(dict(service='WMS', version='1.3.0', request='GetMap', layers=laag, styles='', crs='EPSG:28992', bbox='%f,%f,%f,%f' % (x - h, y - h, x + h, y + h), width=n, height=n, format='image/jpeg')))
    Image.open(io.BytesIO(b)).verify(); f = 'lucht_%s_%d.jpg' % (laag[:4], h); open(D + f, 'wb').write(b); return f
def panden(x, y, h):
    def vak(b):
        u = 'https://api.3dbag.nl/collections/pand/items?bbox=%d,%d,%d,%d&limit=100' % b; uit = {}
        while u:
            d = json.loads(get(u))
            if 'metadata' not in d: break
            t = d['metadata']['transform']
            for f in d['features']:
                v = [[c * s + o for c, s, o in zip(p, t['scale'], t['translate'])] for p in f['vertices']]
                for i, o in f['CityObjects'].items():
                    for g in o.get('geometry', []):
                        if str(g['lod']) == '2.2': uit[i] = dict(id=i, v=v, b=g['boundaries'], sem=g['semantics'])
            u = next((l['href'] for l in d['links'] if l['rel'] == 'next'), None)
        return uit
    A = {}; k = np.arange(-h, h, 100)
    with ThreadPoolExecutor(4) as p:
        for u in p.map(vak, [(int(x + i), int(y + j), int(x + i + 110), int(y + j + 110)) for i in k for j in k]): A.update(u)
    return list(A.values())
def vlakken(o):
    """(soort, ringen) van elk vlak"""
    b = o['b']; S = b if isinstance(b[0][0][0], list) else [b]; W = o['sem']['values']; W = W if isinstance(W[0], list) else [W]; T = [s['type'] for s in o['sem']['surfaces']]
    for s, w in zip(S, W):
        for f, i in zip(s, w): yield (T[i] if i is not None else 'WallSurface'), f
pid = lambda i: re.sub(r'-\d+$', '', i)
def grond(o): v = np.array(o['v']); return shapely.union_all([shapely.Polygon(v[f[0]][:, :2]).buffer(0) for t, f in vlakken(o) if t == 'GroundSurface'])
def bron(R, **k): bronnen.erbij(R, dict(soort='meetgegevens', gebruik=['maten', 'gegevens'], **k))
def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('map'); a.add_argument('plek'); a.add_argument('--straal', type=int, default=100, help='halve breedte van het gebied (m)')
    a.add_argument('--omtrek', help='omtrek van alleen het bedoelde deel, als RD-punten "x,y x,y x,y"; voor een gebouw dat in de BAG vastzit aan een groter pand')
    a.add_argument('--pand', action='append', default=[], help='BAG-nummer van het gebouw (mag vaker), als het adres in een ander pand valt'); a.add_argument('--verdwenen', action='store_true', help='het gebouw bestaat niet meer: geen pand kiezen'); A = a.parse_args(argv)
    R = os.path.abspath(A.map); D = R + '/scripts/lokaal/'; os.makedirs(D, exist_ok=True); naam, x0, y0, la, lo = vind(A.plek, R); x, y, h = round(x0), round(y0), A.straal
    if A.omtrek: m_ = shapely.Polygon([tuple(map(float, p.split(','))) for p in A.omtrek.split()]).centroid; x, y = round(m_.x), round(m_.y)      # kaarten midden op het deel
    print('Plek: %s, RD %.1f %.1f' % (naam, x0, y0))
    if not (0 < x < 300000 and 300000 < y < 630000): sys.exit('Ligt buiten Nederland')
    with ThreadPoolExecutor(8) as p:
        L = lagen(); J = [('lucht_' + l, p.submit(foto, D, l, x, y, r)) for l, r in [(L[0], 25), (L[0], h)] + [(l, 25) for l in L[1:3]]] + [(k, p.submit(ahn, D, k, x, y, h)) for k in ('dsm', 'dtm')]; B = p.submit(panden, x, y, h)
        for n, j in J:
            try: print(' ', j.result())
            except Exception as e:
                if n in ('dsm', 'dtm'): sys.exit('Laserhoogte ophalen mislukt: %s' % e)
                print('  overgeslagen:', n, e)
        B = B.result()
    json.dump(B, open(D + 'buurt_3dbag.json', 'w')); print('  %d gebouwdelen (3DBAG)' % len(B)); P = {}
    for o in B: P.setdefault(pid(o['id']), []).append(grond(o))
    P = {i: shapely.union_all(g) for i, g in P.items()}; pt = shapely.Point(x0, y0); eigen = []
    if not A.verdwenen:
        eigen = ['NL.IMBAG.Pand.' + n.split('.')[-1] for n in A.pand]; mis = [e for e in eigen if e not in P]
        if mis: sys.exit('Pand niet gevonden: %s. Wel in de buurt: %s' % (mis, sorted(P, key=lambda i: P[i].distance(pt))[:6]))
        if not eigen:
            N = sorted((g.distance(pt), i) for i, g in P.items() if g.distance(pt) < 25)
            if N: eigen = [N[0][1]]; print('  gekozen pand %s (%.1f m van het punt, %.0f m2)' % (N[0][1], N[0][0], P[N[0][1]].area)); [print('  ook dichtbij: %s (%.1f m, %.0f m2)' % (i, d, P[i].area)) for d, i in N[1:5]]
            else: print('  geen pand binnen 25 m gevonden')
    deel = shapely.Polygon([tuple(map(float, p.split(','))) for p in A.omtrek.split()]).buffer(0) if A.omtrek else None
    om = deel if deel is not None else shapely.union_all([P[i] for i in eigen]) if eigen else shapely.box(x0 - 5, y0 - 5, x0 + 5, y0 + 5); c = om.centroid; O = (round(c.x, 2), round(c.y, 2)); T = np.load(D + 'dtm.npy'); S = np.load(D + 'dsm.npy')
    gx, gy = np.meshgrid(x - h + .25 + .5 * np.arange(T.shape[1]), y + h - .25 - .5 * np.arange(T.shape[0])); shapely.prepare(om); ring = om.buffer(4); shapely.prepare(ring); alle = shapely.union_all(list(P.values())); shapely.prepare(alle)
    b_ = shapely.contains_xy(ring if deel is None else om.buffer(12), gx, gy) & ~shapely.contains_xy(alle, gx, gy); N_ = round(float(np.nanmedian(T[b_] if np.isfinite(T[b_]).any() else T)), 2); in_ = shapely.contains_xy(om, gx, gy); v = np.array(om.minimum_rotated_rectangle.exterior.coords); e = np.diff(v, axis=0)[:2]; l = np.hypot(*e.T); d = e[l.argmax()]
    hoog = [round(float(z) - N_, 2) for z in np.nanpercentile(S[in_], [50, 99.5])] if eigen or deel is not None else [6., 8.]
    pl = dict(plek=naam, lat=round(la, 6), lon=round(lo, 6), rd=[round(x0, 2), round(y0, 2)], raster=[x - h, y + h], straal=h, O=O, N=N_, panden=eigen, deel=deel is not None, verdwenen=A.verdwenen, omtrek=[[round(p[0] - O[0], 3), round(p[1] - O[1], 3)] for g in getattr(om, 'geoms', [om]) for p in g.exterior.coords] if om.geom_type == 'Polygon' else [[round(p[0] - O[0], 3), round(p[1] - O[1], 3)] for p in om.convex_hull.exterior.coords], maat=[round(float(l.max()), 2), round(float(l.min()), 2)], richting=round(math.degrees(math.atan2(d[1], d[0])) % 180, 2), hoog=hoog)
    json.dump(pl, open(D + 'plek.json', 'w'), ensure_ascii=False, indent=1); print('  oorsprong RD %s, z=0 is NAP %+.2f m; gebouw %.1f x %.1f m, lange kant %.1f graden vanaf oost, dak midden %.1f m, hoogste punt %.1f m' % (O, N_, *pl['maat'], pl['richting'], *hoog))
    bron(R, id='AHN', titel='Actueel Hoogtebestand Nederland (DSM en DTM, 0,5 m)', maker='Het Waterschapshuis / Rijkswaterstaat', licentie='CC0', licentie_url='https://creativecommons.org/publicdomain/zero/1.0/deed.nl', url='https://service.pdok.nl/rws/ahn/wcs/v1_0?service=WCS&request=GetCapabilities', onderdelen='hoogtes, erf en begroeiing')
    bron(R, id='LUCHT', titel='Luchtfoto\'s %s' % ', '.join(l[:4] for l in L[:3]), maker='Beeldmateriaal Nederland', licentie='CC BY 4.0', licentie_url='https://creativecommons.org/licenses/by/4.0/deed.nl', naamsvermelding='Beeldmateriaal.nl, via PDOK (uitsnede)', url='https://www.beeldmateriaal.nl/', onderdelen='plattegrond en daken') if any(f.startswith('lucht_') for f in os.listdir(D)) else None
    bron(R, id='3DBAG', titel='3DBAG, gebouwen lod 2.2', maker='3D geoinformation research group (TU Delft) en 3DGI', licentie='CC BY 4.0', licentie_url='https://creativecommons.org/licenses/by/4.0/', naamsvermelding='© 3DBAG by 3D geoinformation research group and 3DGI', url='https://docs.3dbag.nl/en/copyright/', onderdelen='buurpanden in de renders en het eerste blokmodel')
    bron(R, id='BAG', titel='Basisregistratie Adressen en Gebouwen (via 3DBAG en PDOK Locatieserver)', maker='Kadaster', licentie='CC0', licentie_url='https://creativecommons.org/publicdomain/zero/1.0/deed.nl', url='https://service.pdok.nl/lv/bag/wfs/v2_0?service=WFS&request=GetCapabilities', onderdelen='omtrek')
    return pl
if __name__ == '__main__': main()
