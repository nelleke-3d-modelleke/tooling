"""@TITEL@ - FreeCAD-model van de buitenkant.
Draaien: scripts/bouw.sh. Document in mm; hieronder maten in meters. x = oost, y = noord, z = 0 = maaiveld bij het gebouw (zie lokaal/plek.json).
Zet achter elke maat waar hij vandaan komt: [L] laserhoogte, [B] BAG-omtrek, [O] luchtfoto, [F] teruggerekend uit een foto, [T] tekening, [A] aangenomen."""
import os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); NAAM='@NAAM@'
for f_ in('gereedschap','bekleding','vrij'): exec(compile(open(ROOT+'/scripts/%s.py'%f_).read(),f_+'.py','exec'))
sys.path.insert(0,ROOT+'/scripts/lokaal'); import lok
from scipy import ndimage
PLEK=lok.K; OM=Polygon(PLEK['omtrek']).buffer(0)
G0='1 Blokmodel'; G9='9 Erf'
# ================================================================ blokmodel: ruwe vorm uit 3DBAG (CC BY 4.0). Vervang dit stap voor stap door eigen onderdelen.
def blok():
    M=[];D=[]
    for o in json.load(open(ROOT+'/scripts/lokaal/buurt_3dbag.json')):
        if not any(p in o['id'] for p in PLEK['panden']): continue
        v=np.array(o['v']); x,y=lok.lok(v[:,0],v[:,1]); P=np.c_[x,y,v[:,2]-lok.N]*1000; b=o['b']; S=b if isinstance(b[0][0][0],list) else [b]; W=o['sem']['values']; W=W if isinstance(W[0],list) else [W]; T=[s['type'] for s in o['sem']['surfaces']]
        for s,w in zip(S,W):
            for f,i in zip(s,w):
                a=P[f[0]]; n=sum(np.cross(a[k]-a[0],a[(k+1)%len(a)]-a[0]) for k in range(len(a))); L=np.linalg.norm(n)
                if L<1e3: continue
                n=n/L; u=np.cross([0,0,1],n) if abs(n[2])<.99 else np.array([1.,0,0]); u/=np.linalg.norm(u); q=np.cross(n,u); vl=lambda r:[((p-a[0])@u,(p-a[0])@q) for p in P[r]]
                g=Polygon(vl(f[0]),[vl(h) for h in f[1:]]).buffer(0)
                for d in [d for k in getattr(g,'geoms',[g]) if k.geom_type=='Polygon' and k.area>1 for d in shapely.constrained_delaunay_triangles(k).geoms]:
                    (D if i is not None and T[i]=='RoofSurface' else M).append([a[0]+c[0]*u+c[1]*q for c in list(shapely.geometry.polygon.orient(d).exterior.coords)[:3]])
    return M,D
M_,D_=blok() if not PLEK.get('deel') else ([],[])
if M_: mesh('Blok - muren',M_,G0,'blok'); mesh('Blok - dak',D_,G0,'blokdak')
else: zet('Blok - volume',prisma([(1000*x,1000*y) for x,y in list(OM.exterior.coords)[:-1]],0,PLEK['hoog'][0]*1000),G0,'blok')
# ================================================================ erf: maaiveld uit de laserhoogte
def erf(r,st=1.):
    g=ndimage.gaussian_filter(lok.vol(lok.T)-lok.N,4.); xs=np.arange(-r,r+.01,st); X,Y=np.meshgrid(xs,xs); Z=ndimage.map_coordinates(g,[(lok.h-lok.O[1]-Y)*2-.5,(X+lok.O[0]-lok.a)*2-.5],order=1,mode='nearest'); w=np.clip((r-np.maximum(abs(X),abs(Y)))/6,0,1); Z=Z*w-.65*(1-w); q=np.stack([X,Y,Z],-1)*1000
    a,b,c,d=q[:-1,:-1],q[:-1,1:],q[1:,1:],q[1:,:-1]; return np.concatenate([np.stack([a,b,c],2).reshape(-1,3,3),np.stack([a,c,d],2).reshape(-1,3,3)])
mesh('Erf',erf(min(PLEK['straal']-10,max(PLEK['maat'])*.7+15)),G9,'gras')
opslaan()
