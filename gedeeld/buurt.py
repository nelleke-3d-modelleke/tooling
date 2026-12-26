"""Zet na plek.py de buurpanden (3DBAG lod 2.2, lokaal/buurt_3dbag.json) om naar lokaal/buurt.npz voor de renders. Draaien met de python van FreeCAD (shapely)."""
import json,os,sys,numpy as np,shapely
from shapely.geometry import Polygon
R=os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0,R+'/lokaal'); from lok import lok,N,H,HT,K as PLEK
def buiten(G,a,u,w,n):
    """wat van een vlak buiten de omtrek van het model valt"""
    if abs(n[2])>.05:                                 # dak: omtrek langs de helling in het vlak projecteren
        q=[np.array([x,y,a[2]-((x-a[0])*n[0]+(y-a[1])*n[1])/n[2]])-a for x,y in OM_.buffer(.1).exterior.coords]; return G.difference(Polygon([(p@u,p@w) for p in q]).buffer(0))
    x0,y0,x1,y1=G.bounds; l=shapely.LineString([(a+u*x0)[:2],(a+u*x1)[:2]]).difference(OM_.buffer(.45)); s=[]      # muur: stukken naast de omtrek houden
    for k in getattr(l,'geoms',[l]):
        if k.is_empty: continue
        t=[(np.array(c)-a[:2])@u[:2] for c in k.coords]; s.append(shapely.box(min(t),y0,max(t),y1))
    return G.intersection(shapely.union_all(s)) if s else Polygon()
OM_=Polygon(PLEK['omtrek']).buffer(0); B=json.load(open(R+'/lokaal/buurt_3dbag.json')); D=[];K=[];I=[]
for n,o in enumerate(B):
    v=np.array(o['v']); x,y=lok(v[:,0],v[:,1]); P=np.c_[x,y,v[:,2]-N]
    eigen=any(i in o['id'] for i in PLEK['panden'])
    if eigen and not PLEK.get('deel'): print('eigen pand weg',o['id']); continue
    b=o['b']; shells=b if isinstance(b[0][0][0],list) else [b]; vals=o['sem']['values']; vals=vals if isinstance(vals[0],list) else [vals]; sf=[q['type'] for q in o['sem']['surfaces']]
    for sh,va in zip(shells,vals):
        for f,si in zip(sh,va):
            t=sf[si] if si is not None else 'WallSurface'
            if t=='GroundSurface': continue
            a=P[f[0]]; nrm=sum(np.cross(a[i]-a[0],a[(i+1)%len(a)]-a[0]) for i in range(len(a))); L=np.linalg.norm(nrm)
            if L<1e-3: continue
            nrm=nrm/L; u=np.cross([0,0,1],nrm) if abs(nrm[2])<.99 else np.array([1.,0,0]); u=u/np.linalg.norm(u); w=np.cross(nrm,u); pr=lambda q:[((p-a[0])@u,(p-a[0])@w) for p in q]
            G=Polygon(pr(a),[pr(P[h]) for h in f[1:]]); G=G if G.is_valid else G.buffer(0)
            if PLEK.get('deel'): G=buiten(G,a[0],u,w,nrm)               # het gebouw is een deel van dit pand: alleen de rest laten staan
            for g in getattr(G,'geoms',[G]):
                if g.geom_type!='Polygon' or g.area<.01 or(PLEK.get('deel') and eigen and g.buffer(-.25).is_empty): continue      # splinters langs de snede
                for d in shapely.constrained_delaunay_triangles(g).geoms:
                    c=np.array(shapely.geometry.polygon.orient(d).exterior.coords)[:3]; D.append([a[0]+q[0]*u+q[1]*w for q in c]); K.append(0 if t=='WallSurface' else 2 if nrm[2]>.96 else 1); I.append(n)
# gemene muren die tegen het eigen pand liggen weglaten (die staan al in het model)
om=shapely.Polygon(PLEK['omtrek']).buffer(0); EIG=om.boundary; r_=PLEK['straal']-12
D=np.array(D,np.float32).reshape(-1,3,3); K=np.array(K,int); I=np.array(I,int); weg=np.array([k==0 and t[:,2].max()<PLEK.get('gemeen_tot',99) and all(EIG.distance(shapely.Point(*p[:2]))<.45 for p in t) for t,k in zip(D,K)],bool); print('gemene muren weg',weg.sum()); D,K,I=D[~weg],K[~weg],I[~weg]
np.savez_compressed(R+'/lokaal/buurt.npz',t=D,k=np.array(K,np.uint8),i=np.array(I,np.uint16)); print(len(D),'driehoeken buurpanden')
# bomen: hoogste punten in de laserhoogte boven maaiveld, buiten de panden
from scipy import ndimage
dak=shapely.union_all([shapely.Polygon(t[:,:2]).buffer(.4) for t in D[K!=0]]); g=np.arange(-r_,r_,.5); X,Y=np.meshgrid(g,g); g0=float(np.nanmedian(HT(X,Y))); m=np.nan_to_num(HT(X,Y),nan=g0); h_=np.nan_to_num(H(X,Y),nan=g0)-m; shapely.prepare(dak); h_[shapely.contains_xy(dak,X,Y)|shapely.contains_xy(om.buffer(1.),X,Y)]=0
h_=ndimage.median_filter(h_,5); q=(h_==ndimage.maximum_filter(h_,15))&(h_>3.5); uit=[]
for x,y,z,mm in sorted(zip(X[q],Y[q],h_[q],m[q]-N),key=lambda b:-b[2]):
    if all(np.hypot(x-a[0],y-a[1])>.28*(z+a[2])*.8+1. for a in uit): uit.append((x,y,z,mm))
uit+=[tuple(q) for q in PLEK.get('bomen',[])]      # bomen die de laser mist (kaal of te ijl)
np.save(R+'/lokaal/bomen.npy',np.array(uit).reshape(-1,4)); print(len(uit),'bomen')
