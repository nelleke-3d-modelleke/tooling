"""scene.py [map]   leest model/*.FCStd en schrijft renders/scene.npz: het FreeCAD-bestand is de bron voor renders en 3D-weergave.
Draaien met de Python van FreeCAD. Neemt ook handmatige wijzigingen mee: verplaatste, toegevoegde en verwijderde onderdelen."""
import FreeCAD as App, Part, Mesh, numpy as np
import json, os, re, sys, time          # na FreeCAD: dat wist bij het laden namen als time en glob
from glob import glob as zoek
R = os.path.abspath(sys.argv[1] if len(sys.argv) > 1 else '.'); GR = 'App::DocumentObjectGroup'
def pad(o):
    p = [g for g in o.InList if g.isDerivedFrom(GR)]; return (pad(p[0]) + '/' if any(g.isDerivedFrom(GR) for g in p[0].InList) else '') + p[0].Label if p else ''
def vorm(o, plat=True):
    """hoekpunten (mm) en driehoeken, in de coordinaten van het document"""
    if o.isDerivedFrom('Mesh::Feature'):
        p, f = o.Mesh.Topology; return np.array([tuple(q) for q in p], np.float32).reshape(-1, 3), np.array(f, np.int32).reshape(-1, 3)
    s = o.Shape
    if s.isNull(): return np.zeros((0, 3), np.float32), np.zeros((0, 3), np.int32)
    p, f = s.tessellate(12 if 'klok' not in o.Label else 4); return np.array([tuple(q) for q in p], np.float32).reshape(-1, 3), np.array(f, np.int32).reshape(-1, 3)
mat = lambda p: np.array(p.toMatrix().A).reshape(4, 4)
drie = os.path.exists(R + '/scripts/render.py') and '(naam,k,g)' in open(R + '/scripts/render.py').read()
fs = sorted(zoek(R + '/model/*.FCStd')); assert fs, 'geen model/*.FCStd'
for f in fs:
    t = time.time(); doc = App.openDocument(f, True); d = {}; meta = []; ms = {}; zonder = []
    for o in doc.Objects:
        link = o.isDerivedFrom('App::Link'); q = o.LinkedObject if link else o
        if q is None or o.Name.startswith('Def_') or not (q.isDerivedFrom('Mesh::Feature') or hasattr(q, 'Shape')) or q.isDerivedFrom(GR): continue
        if not link and any(not g.isDerivedFrom(GR) for g in o.InList): continue            # hulpvorm van een ander onderdeel (of bron van een link)
        kl = getattr(q, 'Kleur', '')
        if not kl: zonder.append(o.Label); kl = 'overig'
        if q.Name not in ms: ms[q.Name] = vorm(q)
        v, fc = ms[q.Name]
        if not len(fc): continue
        if link:
            n = o.ElementCount; L = [mat(p) for p in o.PlacementList] if n else [np.eye(4)]; m = np.array(L); S = list(o.ScaleList) if n else []
            if len(S) == len(m): m[:, :3, :3] *= np.array([tuple(x) for x in S])[:, None, :]
            m = mat(o.Placement) @ m
        else: m = np.eye(4)[None]
        naam = re.sub(r' \(\d+x\)$', '', o.Label); i = len(meta); d['v%d' % i] = v; d['f%d' % i] = fc; d['m%d' % i] = m; meta.append([naam, kl] + ([pad(o)] if drie else []))
    assert meta, 'niets gevonden in ' + f
    uit = R + '/renders/' + ('scene_kerk' if 'Gertrudiskerk' in f else 'scene') + '.npz'; os.makedirs(R + '/renders', exist_ok=True)
    np.savez_compressed(uit, meta=json.dumps(meta), **d); App.closeDocument(doc.Name)
    print('%s: %d onderdelen, %d driehoeken, %.0f s%s' % (os.path.basename(f), len(meta), sum(len(d['f%d' % i]) * len(d['m%d' % i]) for i in range(len(meta))), time.time() - t, ', zonder kleur: ' + ', '.join(zonder[:8]) if zonder else ''), flush=True)
