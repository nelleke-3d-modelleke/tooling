#!/usr/bin/env python3
"""bronnen.py: legt van elke bron vast wie de maker is, welke licentie geldt, waar en wanneer hij is opgehaald en waarvoor hij is gebruikt.
Zo kun je bij een vraag of claim over auteursrecht precies laten zien wat er is gebruikt en onder welke voorwaarden. Geen juridisch advies.

Draaien in de map van een model:
  zoek [woorden | Category:...]  foto's op Wikimedia Commons; zonder woorden: foto's rond het gebouw (lokaal/plek.json)
  commons "File:..." ...         foto's ophalen en vastleggen (nummers uit de laatste zoekopdracht mag ook: commons 1 4 7)
  monument <nummer>              omschrijving uit het Rijksmonumentenregister ophalen en vastleggen
  url <adres> --titel --maker --licentie [--soort --datum --gebruik --onderdelen --bestand]     andere bron vastleggen
  gebruik <id> maten,voorbeeld --onderdelen "dakkapel, deur"      waarvoor is de bron gebruikt?
  ontwerper <naam> [--sterfjaar 1931] [--rol architect]           wie ontwierp het gebouw of kunstwerk?
  controle                       is alles vastgelegd en klopt het? Draai dit voor elke publicatie
  lijst                          referentie/RECHTEN.md maken (gaat mee in de repo)
  overzicht uit.csv <map> ...    alle bronnen van meerdere modellen in een tabel

Openbaar: referentie/bronnen.json en RECHTEN.md. Alleen lokaal (.gitignore): de foto's zelf, referentie/bewijs/ en referentie/toestemming/ (mails met makers)."""
import argparse, csv, datetime, hashlib, html, json, os, re, ssl, subprocess, sys, time, urllib.parse, urllib.request
UA = {'User-Agent': 'building-model-script/1.0'}; API = 'https://commons.wikimedia.org/w/api.php?'
GEBRUIK = {'maten': 'maten afgelezen', 'voorbeeld': 'als voorbeeld bij het tekenen', 'feiten': 'feiten overgenomen', 'gegevens': 'meetgegevens in het model',
           'textuur': 'beeld verwerkt in het model', 'overgetrokken': 'overgetrokken', 'tonen': 'getoond of meegeleverd', 'ongebruikt': 'niet gebruikt'}
VERWERKT = {'gegevens', 'textuur', 'overgetrokken', 'tonen'}     # hiervoor is een passende licentie nodig
nu = lambda: datetime.datetime.now(datetime.timezone.utc).strftime('%Y-%m-%dT%H:%M:%SZ')
kaal = lambda s: re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', ' ', re.sub(r'<div style="display: ?none.*?</div>', '', s or '')))).strip()
som = lambda f, h='sha256': hashlib.new(h, open(f, 'rb').read()).hexdigest()
def soort_licentie(l):
    """vrij / naam / gelijk (ShareAlike) / nietcom / dicht / onbekend"""
    s = (l or '').lower().replace('_', '-').replace(' ', '-')
    if not s or 'onbekend' in s: return 'onbekend'
    if 'nd' in s.split('-') or 'nc' in s.split('-'): return 'nietcom'
    if 'by-sa' in s or 'gfdl' in s or 'share' in s: return 'gelijk'
    if 'cc0' in s or 'public-domain' in s or 'publiek-domein' in s or s.startswith('pd') or 'geen-beperkingen' in s: return 'vrij'
    if 'cc-by' in s or 'attribution' in s or 'met-naam' in s: return 'naam'
    return 'dicht' if any(w in s for w in ('voorbehouden', 'reserved', 'copyright', 'eigen-gebruik')) else 'onbekend'
UITLEG = {'vrij': 'vrij te gebruiken', 'naam': 'vrij met naamsvermelding', 'gelijk': 'naamsvermelding, bewerking onder dezelfde licentie', 'nietcom': 'niet commercieel of geen bewerking', 'dicht': 'alle rechten voorbehouden', 'onbekend': 'rechten niet bekend'}
def lees(R):
    f = R + '/referentie/bronnen.json'; return json.load(open(f)) if os.path.exists(f) else {'ontwerpers': [], 'bronnen': []}
def schrijf(R, d):
    os.makedirs(R + '/referentie', exist_ok=True); f = R + '/referentie/bronnen.json'
    open(f + '.nieuw', 'w').write(json.dumps(d, ensure_ascii=False, indent=1) + '\n'); os.replace(f + '.nieuw', f)
def erbij(R, b):
    """bron toevoegen of bijwerken (zelfde id of adres); wat je er zelf bij schreef blijft staan"""
    d = lees(R); b.setdefault('opgehaald', nu())
    oud = next((o for o in d['bronnen'] if (b.get('id') and o['id'] == b['id']) or (b.get('url') and o.get('url') == b['url'])), None)
    if oud: b.pop('id', None); g = oud.get('gebruik'); oud.update({k: v for k, v in b.items() if v not in (None, '', [])}); oud['gebruik'] = g or oud.get('gebruik', []); b = oud
    else: b['id'] = b.get('id') or 'B%02d' % (1 + max([int(o['id'][1:]) for o in d['bronnen'] if re.fullmatch(r'B\d+', o['id'])] or [0])); d['bronnen'].append(b)
    schrijf(R, d); return b
def tls():
    """certificaten van het systeem gebruiken als die er zijn: de Python in de FreeCAD-AppImage kent die niet vanzelf"""
    b = next((b for b in ('/etc/ssl/certs/ca-certificates.crt', '/etc/pki/tls/certs/ca-bundle.crt') if os.path.exists(b)), None); return ssl.create_default_context(cafile=os.environ.get('SSL_CERT_FILE') or b)
def haal(u, n=4):
    for i in range(n):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60, context=tls()).read()
        except Exception as e:
            if i == n - 1 or getattr(e, 'code', 0) in (400, 403, 404) or isinstance(getattr(e, 'reason', None), ssl.SSLError): raise
            time.sleep(4 * (i + 1))
def api(**k):
    for i in range(5):
        d = json.loads(haal(API + urllib.parse.urlencode(dict(k, action='query', format='json', formatversion=2))))
        if 'error' not in d: return d
        if not re.search('busy|maxlag|ratelimit|readonly', d['error'].get('code', '')): break
        time.sleep(5 * (i + 1))
    sys.exit('Wikimedia Commons geeft een fout: %s' % d['error'].get('info'))
def zoek(R, w):
    if w and w[0].lower().startswith('category:'): q = dict(generator='categorymembers', gcmtitle=' '.join(w), gcmtype='file', gcmlimit=200)
    elif w: q = dict(generator='search', gsrsearch=' '.join(w) + ' filetype:bitmap', gsrnamespace=6, gsrlimit=40)
    else:
        p = json.load(open(R + '/scripts/lokaal/plek.json')); q = dict(generator='geosearch', ggscoord='%.6f|%.6f' % (p['lat'], p['lon']), ggsradius=150, ggsnamespace=6, ggslimit=60)
    F = api(prop='imageinfo', iiprop='extmetadata|size', iiextmetadatafilter='Artist|LicenseShortName|DateTimeOriginal', **q).get('query', {}).get('pages', []); T = []
    for n, p in enumerate(sorted((p for p in F if 'imageinfo' in p), key=lambda p: (p.get('index', 0), p['title'])), 1):
        i = p['imageinfo'][0]; m = i['extmetadata']; g = lambda k: kaal(m.get(k, {}).get('value')); T.append(p['title']); print('%2d %-13s %-22s %-12s %s' % (n, g('LicenseShortName')[:13], g('Artist')[:22], g('DateTimeOriginal')[:12], p['title'][5:100]))
    os.makedirs(R + '/referentie/bewijs', exist_ok=True); json.dump(T, open(R + '/referentie/bewijs/laatste_zoekopdracht.json', 'w')); print(len(T), "gevonden. Ophalen: bronnen.py commons 1 4 7")
def commons(R, L, breed=2000):
    f = R + '/referentie/bewijs/laatste_zoekopdracht.json'; T = json.load(open(f)) if os.path.exists(f) else []
    if any(t.isdigit() and not 0 < int(t) <= len(T) for t in L): sys.exit('Zo\'n nummer staat niet in de laatste zoekopdracht (%d resultaten)' % len(T))
    L = [T[int(t) - 1] if t.isdigit() else t if t.startswith('File:') else 'File:' + t for t in L]; os.makedirs(R + '/referentie/bewijs', exist_ok=True)
    for t in L:
        p = api(titles=t, prop='imageinfo|revisions', iiprop='url|size|sha1|timestamp|user|extmetadata', iiurlwidth=breed, rvprop='ids|timestamp')['query']['pages'][0]
        if 'imageinfo' not in p: print('NIET GEVONDEN', t); continue
        i = p['imageinfo'][0]; m = i['extmetadata']; g = lambda k: kaal(m.get(k, {}).get('value')); rev = p['revisions'][0]
        klein = i['width'] > breed and i.get('thumburl'); data = haal(i['thumburl'] if klein else i['url']); n = re.sub(r'[^\w.-]+', '_', p['title'][5:]); n = n[:80] if len(n) < 84 else n[:70] + '_' + hashlib.md5(n.encode()).hexdigest()[:6] + os.path.splitext(n)[1]
        open(R + '/referentie/' + n, 'wb').write(data)
        b = erbij(R, dict(soort='foto', titel=p['title'][5:], maker=g('Artist') or 'Onbekend', licentie=g('LicenseShortName') or 'onbekend', licentie_url=g('LicenseUrl'), naamsvermelding=g('Attribution'), datum=g('DateTimeOriginal'), url=i['descriptionurl'],
            versie='https://commons.wikimedia.org/w/index.php?oldid=%d' % rev['revid'], sha1_origineel=i['sha1'], bestand=n, sha256=hashlib.sha256(data).hexdigest(), verkleind=bool(klein), opgehaald=nu(), gebruik=[]))
        json.dump(p, open(R + '/referentie/bewijs/%s.json' % b['id'], 'w'), ensure_ascii=False, indent=1)     # volledige rechtengegevens zoals ze op dat moment waren
        print(b['id'], b['licentie'], '|', b['maker'][:40], '|', n, '->', UITLEG[soort_licentie(b['licentie'])]); time.sleep(.6)
def monument(R, nr):
    """adres en omschrijving van een rijksmonument; tekst komt in referentie/bewijs/monument_<nr>.txt"""
    u = 'https://monumentenregister.cultureelerfgoed.nl/monumenten/%s' % nr; h = haal(u).decode('utf8', 'replace'); h = re.sub(r'(?is)<(script|style)[^>]*>.*?</\1>', '', h); L = [x for x in (html.unescape(q).strip() for q in re.sub(r'<[^>]+>', '\n', h).split('\n')) if x]
    if 'Monumentnummer' not in L: sys.exit('Monument %s niet gevonden' % nr)
    i = max(n for n, x in enumerate(L) if x == 'Registergegevens'); T = L[i:]; T = T[:T.index('Overige gegevens')] if 'Overige gegevens' in T else T[:80]; adres = L[i - 1]; os.makedirs(R + '/referentie/bewijs', exist_ok=True); open(R + '/referentie/bewijs/monument_%s.txt' % nr, 'w').write('\n'.join([adres] + T) + '\n')
    erbij(R, dict(id='RM' + nr, soort='register', titel='Rijksmonumentenregister %s, %s' % (nr, adres), maker='Rijksdienst voor het Cultureel Erfgoed', licentie='CC0', licentie_url='https://creativecommons.org/publicdomain/zero/1.0/deed.nl', url=u, gebruik=['feiten'])); return adres, '\n'.join(T)
def problemen(R):
    d = lees(R); fout = []; let = []; D = R + '/referentie/'; jaar = datetime.date.today().year; bekend = {b.get('bestand') for b in d['bronnen']}
    if not d['bronnen']: fout.append('geen enkele bron vastgelegd')
    for b in d['bronnen']:
        w = '%s (%s)' % (b['id'], b.get('titel', '')[:45]); g = set(b.get('gebruik') or []); s = soort_licentie(b.get('licentie'))
        for k in ('titel', 'maker', 'licentie', 'opgehaald'):
            if not b.get(k): fout.append('%s: %s ontbreekt' % (w, k))
        if not b.get('url') and not b.get('herkomst'): fout.append(w + ': geen url of herkomst')
        if not g: fout.append(w + ': niet ingevuld waarvoor hij is gebruikt (of: ongebruikt)')
        if g - set(GEBRUIK): fout.append('%s: onbekend gebruik %s' % (w, sorted(g - set(GEBRUIK))))
        if g & VERWERKT and not b.get('toestemming'):
            if s in ('dicht', 'onbekend', 'nietcom'): fout.append('%s: %s, maar de rechten laten dat niet toe (%s)' % (w, ', '.join(GEBRUIK[x] for x in sorted(g & VERWERKT)), UITLEG[s]))
            elif s == 'gelijk' and g & {'textuur', 'overgetrokken', 'gegevens'}: fout.append(w + ': ShareAlike verwerkt in het model past niet onder CC BY-NC; gebruik een andere bron of maak dat onderdeel los onder dezelfde licentie')
        if s in ('dicht', 'onbekend') and not g & VERWERKT and g - {'ongebruikt'}: let.append('%s: %s; alleen %s, dus niet publiceren' % (w, UITLEG[s], ', '.join(sorted(g))))
        if b.get('bestand'):
            f = D + b['bestand']
            if os.path.exists(f) and som(f) != b.get('sha256'): fout.append(w + ': bestand is veranderd sinds het vastleggen')
    if os.path.isdir(D):
        for m, _, F in os.walk(D):
            if os.path.relpath(m, D).split(os.sep)[0] in ('bewijs', 'toestemming'): continue
            for f in F:
                r = os.path.relpath(os.path.join(m, f), D)
                if r not in bekend and r not in ('bronnen.json', 'RECHTEN.md', 'commons.json'): fout.append('referentie/%s: geen bron vastgelegd' % r)
    if os.path.isdir(R + '/.git'):
        T = subprocess.run(['git', '-C', R, 'ls-files', '-co', '--exclude-standard', 'referentie'], capture_output=True, text=True).stdout.split('\n'); op = {b.get('bestand'): b for b in d['bronnen']}
        for t in filter(None, T):
            r = t[len('referentie/'):]; b = op.get(r)
            if r.startswith(('bewijs/', 'toestemming/')): fout.append(t + ': zou mee gaan naar GitHub, hoort alleen lokaal')
            elif b and 'tonen' not in (b.get('gebruik') or []): fout.append(t + ": zou mee gaan naar GitHub, maar 'tonen' staat niet bij het gebruik")
    if not d['ontwerpers']: fout.append('ontwerper van het gebouw niet vastgelegd (bronnen.py ontwerper "Naam" --sterfjaar ..., of ontwerper onbekend)')
    for o in d['ontwerpers']:
        if o['naam'].lower() != 'onbekend' and not o.get('sterfjaar'): let.append('%s %s: sterfjaar niet bekend; ga na of er nog auteursrecht op het ontwerp rust' % (o['rol'], o['naam']))
        elif o.get('sterfjaar') and jaar - o['sterfjaar'] <= 70: let.append('%s %s overleed in %d: het ontwerp is beschermd tot en met %d; toestemming regelen of eerst laten nagaan' % (o['rol'], o['naam'], o['sterfjaar'], o['sterfjaar'] + 70))
    if not os.path.exists(D + 'RECHTEN.md') or open(D + 'RECHTEN.md').read() != rechten(d): fout.append('referentie/RECHTEN.md ontbreekt of is niet bijgewerkt (bronnen.py lijst)')
    return fout, let
def rechten(d):
    e = lambda s: re.sub(r'\s+', ' ', str(s or '')).replace('|', '\\|'); u = ['# Bronnen en rechten', '', 'Gemaakt met `bronnen.py lijst` uit `bronnen.json`. Per bron staat er wie de maker is, onder welke licentie hij is gebruikt en waarvoor. Geen juridisch advies.', '']
    for o in d['ontwerpers']: u.append('- Ontwerp (%s): %s%s' % (e(o['rol']), e(o['naam']), ' (†%d)' % o['sterfjaar'] if o.get('sterfjaar') else ''))
    u += ['', '| | Bron | Maker | Licentie | Gebruikt voor | Opgehaald |', '|---|---|---|---|---|---|']
    for b in d['bronnen']:
        t = '[%s](%s)' % (e(b.get('titel')).replace('[', '(').replace(']', ')'), b['url'].replace(' ', '%20').replace(')', '%29')) if b.get('url') else e(b.get('titel')); l = e(b.get('licentie')); l = '[%s](%s)' % (l, b['licentie_url']) if b.get('licentie_url') else l
        if b.get('versie'): l += ' ([stand bij ophalen](%s))' % b['versie']
        n = e(b.get('naamsvermelding')) or e(b.get('maker')); u.append('| %s | %s | %s | %s | %s | %s |' % (b['id'], t, n, l, ', '.join(GEBRUIK.get(g, g) for g in b.get('gebruik') or []) + (': ' + e(b['onderdelen']) if b.get('onderdelen') else ''), b.get('opgehaald', '')[:10]))
    return '\n'.join(u + ['', 'Foto\'s staan niet in deze repo, tenzij erbij staat dat ze getoond worden. Klopt er iets niet, of wil je dat een bron wordt verwijderd? Open een issue in deze repo.', ''])
def main():
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('taak', choices='zoek commons monument url gebruik ontwerper controle lijst overzicht'.split()); a.add_argument('wat', nargs='*'); a.add_argument('--map', default='.')
    for k in 'titel maker licentie licentie-url soort datum gebruik onderdelen bestand herkomst toestemming rol notitie'.split(): a.add_argument('--' + k)
    a.add_argument('--sterfjaar', type=int); A = a.parse_args(); R = os.path.abspath(A.map); lijst = lambda s: [x.strip() for x in (s or '').split(',') if x.strip()]
    if A.taak != 'overzicht' and not os.path.isdir(R + '/scripts'): sys.exit('Draai dit in de map van een model (of geef --map)')
    if A.taak == 'zoek': zoek(R, A.wat)
    elif A.taak == 'commons': commons(R, A.wat)
    elif A.taak == 'monument': print('\n'.join(monument(R, A.wat[0])))
    elif A.taak == 'url':
        if A.wat and re.match(r'https?://', A.wat[0]) is None: sys.exit('Eerste argument is het webadres')
        if A.bestand and not os.path.exists(R + '/referentie/' + A.bestand): sys.exit('Zet het bestand eerst in referentie/')
        b = erbij(R, dict(soort=A.soort or 'webpagina', titel=A.titel, maker=A.maker or 'Onbekend', licentie=A.licentie or 'onbekend', licentie_url=A.licentie_url, datum=A.datum, url=A.wat[0] if A.wat else None, herkomst=A.herkomst, bestand=A.bestand, sha256=som(R + '/referentie/' + A.bestand) if A.bestand else None, gebruik=lijst(A.gebruik), onderdelen=A.onderdelen, toestemming=A.toestemming, opgehaald=nu())); print(b['id'], UITLEG[soort_licentie(b['licentie'])])
    elif A.taak == 'gebruik':
        d = lees(R); g = lijst(A.wat[-1]) if len(A.wat) > 1 else []
        if not g or set(g) - set(GEBRUIK): sys.exit('Kies uit: ' + ', '.join('%s (%s)' % x for x in GEBRUIK.items()))
        for i in A.wat[:-1]:
            b = next((b for b in d['bronnen'] if b['id'] == i), None) or sys.exit('Geen bron ' + i); b['gebruik'] = g
            for k in ('onderdelen', 'toestemming'):
                if getattr(A, k): b[k] = getattr(A, k)
        schrijf(R, d)
    elif A.taak == 'ontwerper':
        d = lees(R); n = ' '.join(A.wat) or sys.exit('Geef een naam'); d['ontwerpers'] = [o for o in d['ontwerpers'] if o['naam'] != n] + [dict(naam=n, rol=A.rol or 'architect', **({'sterfjaar': A.sterfjaar} if A.sterfjaar else {}))]; schrijf(R, d)
    elif A.taak == 'lijst': open(R + '/referentie/RECHTEN.md', 'w').write(rechten(lees(R))); print('referentie/RECHTEN.md', len(lees(R)['bronnen']), 'bronnen')
    elif A.taak == 'overzicht':
        K = 'id soort titel maker licentie licentie_url url versie datum opgehaald gebruik onderdelen toestemming bestand sha256'.split(); w = csv.writer(open(A.wat[0], 'w', newline='')); w.writerow(['model'] + K); n = 0
        for m in A.wat[1:]:
            for b in lees(m)['bronnen']: w.writerow([os.path.basename(os.path.abspath(m))] + [', '.join(b[k]) if isinstance(b.get(k), list) else b.get(k, '') for k in K]); n += 1
        print(n, 'bronnen naar', A.wat[0])
    else:
        fout, let = problemen(R); [print('LET OP ', x) for x in let]; [print('FOUT   ', x) for x in fout]; print('%d fouten, %d aandachtspunten' % (len(fout), len(let))); sys.exit(1 if fout else 0)
if __name__ == '__main__': main()
