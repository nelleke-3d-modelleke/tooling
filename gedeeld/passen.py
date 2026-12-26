#!/usr/bin/env python3
"""passen.py: rekent uit waar een foto is genomen, zodat je er maten uit kunt halen en het model eroverheen kunt leggen.
  passen.py foto.jpg punten.json                 camera berekenen; punten.json = [[x,y,z, u,v], ...] (model in m, foto in pixels), minstens 6, niet allemaal in een vlak
  passen.py foto.jpg punten.json --over uit.jpg  lijnen van het model (renders/scene.npz) over de foto tekenen
  passen.py foto.jpg punten.json --meet u,v --vlak x,y,richting     welk punt in een gevelvlak (door x,y; richting in graden vanaf oost) hoort bij pixel u,v?
  passen.py foto.jpg punten.json --meet u,v --hoogte 0              idem op een horizontaal vlak
Bijgesneden foto of architectuurlens: --uitsnede (minstens 8 punten).
De camera wordt bewaard als punten.json.cam. Restfout onder ca. 0,3% van de fotobreedte is goed; hogere punten verklappen meestal een verkeerd aangewezen hoek."""
import argparse, json, math, os, sys
import numpy as np
from scipy.optimize import least_squares
R = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
def draai(az, el, rol):
    """rijen: rechts, omhoog, vooruit; az = kompasrichting"""
    v = np.array([math.sin(az) * math.cos(el), math.cos(az) * math.cos(el), math.sin(el)]); r = np.array([math.cos(az), -math.sin(az), 0.]); o = np.cross(r, v); c, s = math.cos(rol), math.sin(rol); return np.array([c * r + s * o, -s * r + c * o, v])
def beeld(p, X, wh):
    """p = x,y,z,az,el,rol,ln(f/breedte),hoofdpunt y; geeft pixels en diepte"""
    q = (np.asarray(X, float) - p[:3]) @ draai(*p[3:6]).T; d = np.maximum(q[:, 2], .05); f = math.exp(p[6]) * wh[0]; return np.c_[wh[0] / 2 + f * q[:, 0] / d, wh[1] / 2 + p[7] * wh[1] - f * q[:, 1] / d], q[:, 2]
def pas(X, U, wh, schuif=False):
    m = X.mean(0); r = max(np.ptp(X, axis=0).max(), 3.); best = None; n = 8 if schuif else 7
    def fout(q): p = np.r_[q, [0] * (8 - len(q))]; b, d = beeld(p, X, wh); return np.r_[((b - U) / wh[0] * 1000).ravel(), np.minimum(d - .3, 0) * 300]
    for f in (.8, 1.4):
        for a in range(0, 360, 30):
            t = math.radians(a); s = r * f * 1.6; q = least_squares(fout, np.r_[m[0] - s * math.sin(t), m[1] - s * math.cos(t), 1.7, t, .05, 0, math.log(f), 0][:n], loss='soft_l1', f_scale=4, x_scale=np.array([r, r, 2, .3, .2, .05, .3, .1])[:n], max_nfev=250)
            if best is None or q.cost < best.cost: best = q
    return np.r_[best.x, [0] * (8 - n)]
def straal(p, uv, wh): f = math.exp(p[6]) * wh[0]; d = np.array([(uv[0] - wh[0] / 2) / f, -(uv[1] - wh[1] / 2 - p[7] * wh[1]) / f, 1.]) @ draai(*p[3:6]); return p[:3], d
def lijnen(bestand, hoek=35):
    """scherpe randen van alle onderdelen, in m"""
    Z = np.load(bestand); uit = []
    for i, r in enumerate(json.loads(str(Z['meta']))):
        v, f = Z['v%d' % i] / 1000, Z['f%d' % i]
        if not len(f) or r[1] in ('gras', 'grond', 'bestrating', 'lood', 'haagblad') or r[1][-1].isdigit() or len(f) * len(Z['m%d' % i]) > 60000: continue
        u, inv = np.unique(np.round(v, 4), axis=0, return_inverse=True); f = inv.reshape(-1)[f]; n = np.cross(u[f[:, 1]] - u[f[:, 0]], u[f[:, 2]] - u[f[:, 0]]); n /= np.linalg.norm(n, axis=1)[:, None] + 1e-12; E = {}
        for t, (a, b, c) in enumerate(f):
            for k in ((a, b), (b, c), (c, a)): E.setdefault((min(k), max(k)), []).append(t)
        e = np.array([k for k, t in E.items() if len(t) != 2 or n[t[0]] @ n[t[1]] < math.cos(math.radians(hoek))]).reshape(-1, 2)
        for m in Z['m%d' % i]: q = u @ m[:3, :3].T + m[:3, 3] / 1000; uit.append(np.stack([q[e[:, 0]], q[e[:, 1]]], 1))
    return np.concatenate(uit)
def main():
    from PIL import Image, ImageDraw, ImageOps
    a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter); a.add_argument('foto'); a.add_argument('punten'); a.add_argument('--over'); a.add_argument('--meet'); a.add_argument('--vlak'); a.add_argument('--hoogte', type=float); a.add_argument('--uitsnede', action='store_true', help='foto is bijgesneden of met een technische camera gemaakt: hoofdpunt mag verschuiven'); a.add_argument('--scene', default=R + '/renders/scene.npz'); A = a.parse_args()
    im = ImageOps.exif_transpose(Image.open(A.foto)).convert('RGB'); wh = im.size; Q = np.array(json.load(open(A.punten)), float)
    if len(Q) < 6: sys.exit('Minstens 6 punten nodig')
    X, U = Q[:, :3], Q[:, 3:5]; p = pas(X, U, wh, A.uitsnede); b, d = beeld(p, X, wh); e = np.hypot(*(b - U).T); f = math.exp(p[6]); json.dump(dict(camera=p.tolist(), formaat=wh, rest=e.round(1).tolist()), open(A.punten + '.cam', 'w'))
    print('standpunt %.2f, %.2f, %.2f m; richting %.1f graden, omhoog %.1f, scheef %.1f; beeldhoek %.0f x %.0f graden' % (*p[:3], math.degrees(p[3]) % 360, math.degrees(p[4]), math.degrees(p[5]), 2 * math.degrees(math.atan(.5 / f)), 2 * math.degrees(math.atan(.5 * wh[1] / wh[0] / f)))); print('restfout per punt (pixels):', *e.round(1), '| gemiddeld %.2f%% van de breedte' % (100 * e.mean() / wh[0]))
    v = p[:3] + draai(*p[3:6])[2] * 10; print('render: --pos %.2f,%.2f,%.2f --doel %.2f,%.2f,%.2f --hoek %.1f --schuif %.4f --formaat %dx%d' % (*p[:3], *v, 2 * math.degrees(math.atan(.5 * wh[1] / wh[0] / f)), p[7], 1200, 1200 * wh[1] // wh[0]))
    if e.mean()/wh[0]>.003 and not A.uitsnede and len(Q)>=8: print('LET OP: grote restfout. Bijgesneden foto of verschoven lens (rechte verticalen terwijl de camera omhoog kijkt)? Probeer --uitsnede; kijk anders het punt met de grootste fout na.')
    if A.meet:
        o, r = straal(p, tuple(map(float, A.meet.split(','))), wh)
        if A.hoogte is not None: k = (A.hoogte - o[2]) / r[2]
        elif A.vlak: x, y, g = map(float, A.vlak.split(',')); n = np.array([-math.sin(math.radians(g)), math.cos(math.radians(g)), 0]); k = ((np.array([x, y, 0]) - o) @ n) / (r @ n)
        else: sys.exit('Geef --vlak of --hoogte')
        q = o + k * r; print('punt: %.3f, %.3f, %.3f m%s' % (*q, '' if k > 0 else '  LET OP: ligt achter de camera')); 
        if A.vlak: g = math.radians(g); print('langs het vlak: %.3f m vanaf het beginpunt' % ((q[0] - x) * math.cos(g) + (q[1] - y) * math.sin(g)))
    if A.over:
        L = lijnen(A.scene); s, ds = beeld(p, L[:, 0], wh); t, dt = beeld(p, L[:, 1], wh); D = ImageDraw.Draw(im); w = max(1, wh[0] // 900)
        for q0, q1, k in zip(s, t, (ds > .3) & (dt > .3)):
            if k and max(abs(q0).max(), abs(q1).max()) < 20 * wh[0]: D.line([*q0, *q1], fill=(255, 40, 40), width=w)
        for (x, y), (x2, y2) in zip(U, b): r = 4 * w; D.ellipse([x - r, y - r, x + r, y + r], outline=(0, 220, 255), width=2 * w); D.line([x, y, x2, y2], fill=(255, 230, 0), width=2 * w)
        im.save(A.over); print('getekend:', A.over)
if __name__ == '__main__': main()
