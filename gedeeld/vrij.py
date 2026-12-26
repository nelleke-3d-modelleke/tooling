"""Vrije vormen voor smeedwerk, dieren en doek: veeg (staaf langs een kromme), krul, klei (vloeiende vorm uit bollen en kegels). Wordt met exec ingelezen na gereedschap.py. Alles geeft driehoeken (n,3,3) in mm."""
def A(*p): return np.array(p,float)
ROND=lambda r,n=8:[(r*math.cos(t),r*math.sin(t)) for t in np.arange(n)*2*math.pi/n]
PLAT=lambda b,d:[(-b/2,-d/2),(b/2,-d/2),(b/2,d/2),(-b/2,d/2)]
def veeg(P,S,vn=None,draai=None,schaal=None,dicht=False):
    """doorsnede S (a,b) langs punten P; a ligt in het vlak van de kromme als vn (normaal van dat vlak) gegeven is; draai = hoek per punt, schaal = factor per punt"""
    P=np.asarray(P,float); n=len(P); T=np.gradient(P,axis=0) if not dicht else np.roll(P,-1,0)-np.roll(P,1,0); T/=np.linalg.norm(T,axis=1)[:,None]+1e-12
    if vn is not None: b=np.tile(np.asarray(vn,float)/np.linalg.norm(vn),(n,1))
    else:
        b=np.zeros((n,3)); q=np.cross(T[0],[0,0,1.] if abs(T[0,2])<.9 else [1.,0,0]); b[0]=q/np.linalg.norm(q)
        for i in range(1,n): q=b[i-1]-T[i]*(b[i-1]@T[i]); b[i]=q/np.linalg.norm(q)
    a=np.cross(b,T); a/=np.linalg.norm(a,axis=1)[:,None]; S=np.asarray(S,float); m=len(S); w=np.zeros(n) if draai is None else np.asarray(draai,float); s=np.ones(n) if schaal is None else np.asarray(schaal,float)
    c,d=np.cos(w)[:,None],np.sin(w)[:,None]; x=(S[:,0]*c-S[:,1]*d)*s[:,None]; y=(S[:,0]*d+S[:,1]*c)*s[:,None]; R=P[:,None]+x[...,None]*a[:,None]+y[...,None]*b[:,None]
    i=np.arange(n if dicht else n-1)[:,None]; j=np.arange(m); k=(j+1)%m; i2=(i+1)%n; q=np.stack([np.stack([R[i,j],R[i2,j],R[i2,k]],2),np.stack([R[i,j],R[i2,k],R[i,k]],2)],2).reshape(-1,3,3)
    # richting van de driehoeken naar buiten
    if not dicht:
        for r,e in((R[0],1),(R[-1],-1)): q=np.concatenate([q,np.stack([np.stack([r[0],r[l+1],r[l]] if e>0 else [r[0],r[l],r[l+1]]) for l in range(1,m-1)])])
    v=np.einsum('ij,ij->i',q[:,0],np.cross(q[:,1],q[:,2])).sum(); return q if v>0 else q[:,::-1]
def pad(x,z,hoek,segs,st=6.):
    """kromme in het vlak: vanaf (x,z), beginrichting in graden, stukken (lengte, bocht begin, bocht eind) met bocht in graden per 100 mm"""
    p=[(x,z)]; h=math.radians(hoek)
    for L,k0,k1 in segs:
        n=max(2,int(L/st)); d=L/n
        for i in range(n): h+=math.radians(k0+(k1-k0)*(i+.5)/n)*d/100; x+=d*math.cos(h); z+=d*math.sin(h); p.append((x,z))
    return p
def krul(x,z,hoek,L,r,kant=1,aanloop=0.): return pad(x,z,hoek,([(aanloop,0,0)] if aanloop else [])+[(L*.45,kant*20,kant*100*57.3/r*.45),(L*.55,kant*100*57.3/r*.45,kant*100*57.3/r*1.6)])
vlk=lambda p,y=0.:[(a,y,b) for a,b in p]                # 2D-kromme (x,z) in het vlak y
spg=lambda p,f=-1:[(f*a,b) for a,b in p]
def boogl(cx,cz,rx,rz,a0,a1,n=24): return [(cx+rx*math.cos(math.radians(t)),cz+rz*math.sin(math.radians(t))) for t in np.linspace(a0,a1,n)]
def bez(*q,n=16):
    q=np.array(q,float); t=np.linspace(0,1,n)[:,None]; m=len(q)-1; return sum(math.comb(m,i)*(1-t)**(m-i)*t**i*q[i] for i in range(m+1))
def van(s,fijn=1.5): p,t=s.tessellate(fijn); a=np.array([tuple(q) for q in p]); return a[np.array(t)]         # FreeCAD-vorm naar driehoeken
def lat(*prof,n=16,o=(0,0,0)):
    """draailichaam: profiel (r,z) om de z-as"""
    r=np.array(prof,float); t=np.arange(n)*2*math.pi/n; R=np.stack([r[:,0,None]*np.cos(t),r[:,0,None]*np.sin(t),np.repeat(r[:,1,None],n,1)],-1)+np.array(o,float); q=[]
    for i in range(len(r)-1):
        for j in range(n): k=(j+1)%n; q+=[(R[i,j],R[i,k],R[i+1,k]),(R[i,j],R[i+1,k],R[i+1,j])]
    q=np.array(q); return q[np.linalg.norm(np.cross(q[:,1]-q[:,0],q[:,2]-q[:,0]),axis=1)>1e-6]
def zetm(T,M): return np.asarray(T)@M[:3,:3].T+M[:3,3]
def naar(o,z,x=None,s=1.):
    """4x4-plaatsing: lokale z wijst naar z, lokale x zo goed mogelijk naar x"""
    z=np.array(z,float); z/=np.linalg.norm(z); x=np.array(x if x is not None else ((1,0,0) if abs(z[0])<.9 else (0,1,0)),float); x-=z*(x@z); x/=np.linalg.norm(x); M=np.eye(4); M[:3,:3]=np.stack([x,np.cross(z,x),z],1)*s; M[:3,3]=o; return M
def mt(M): return App.Matrix(*[float(v) for v in np.asarray(M).ravel()])
def nm4(m): return np.array(m.A).reshape(4,4)
def klei(prims,st,k,marge=None):
    """vloeiende vorm: prims = ('b',midden,(rx,ry,rz)) bol, ('k',a,b,ra,rb) kegel met ronde einden; k = overvloeimaat; roosterstap st"""
    lo=np.min([np.array(p[1])-max(p[2]) if p[0]=='b' else np.minimum(p[1],p[2])-max(p[3:5]) for p in prims],0)-(marge or k+2*st); hi=np.max([np.array(p[1])+max(p[2]) if p[0]=='b' else np.maximum(p[1],p[2])+max(p[3:5]) for p in prims],0)+(marge or k+2*st)
    n=np.ceil((hi-lo)/st).astype(int)+1; G=np.stack(np.meshgrid(*[lo[i]+st*np.arange(n[i]) for i in range(3)],indexing='ij'),-1); F=None
    for p in prims:
        if p[0]=='b': r=np.array(p[2],float); q=(G-np.array(p[1],float)); l=np.linalg.norm(q/r,axis=-1); d=l*(l-1)/(np.linalg.norm(q/r**2,axis=-1)+1e-9); d=np.where(l<1e-6,-r.min(),d)
        else: a,b=np.array(p[1],float),np.array(p[2],float); h=np.clip(((G-a)@(b-a))/((b-a)@(b-a)),0,1); d=np.linalg.norm(G-a-h[...,None]*(b-a),axis=-1)-(p[3]+(p[4]-p[3])*h)
        if len(p)>5 and p[5]=='gat' : F=np.maximum(F,-d); continue
        if F is None: F=d
        else: h=np.maximum(k-abs(F-d),0)/k; F=np.minimum(F,d)-h*h*h*k/6
    return huid(F,lo,st)
def huid(F,lo,st):
    """oppervlak F=0 (surface nets)"""
    s=F<0; c=[(i,j,l) for i in(0,1) for j in(0,1) for l in(0,1)]; N=np.array(F.shape)-1; sn=lambda d:tuple(slice(d[i],N[i]+d[i]) for i in range(3)); som=sum(s[sn(d)].astype(int) for d in c); act=(som>0)&(som<8)
    ix=np.full(tuple(N),-1); w=np.argwhere(act); ix[act]=np.arange(len(w)); P=np.zeros((len(w),3)); m=np.zeros(len(w))
    for a in c:
        for e in range(3):
            if a[e]: continue
            b=list(a); b[e]=1; fa=F[tuple((w+a).T)]; fb=F[tuple((w+np.array(b)).T)]; x=(fa<0)!=(fb<0); t=np.where(x,fa/np.where(x,fa-fb,1),0); q=w+np.array(a,float); q[:,e]+=t; P+=q*x[:,None]; m+=x
    P=lo+st*P/m[:,None]; Q=[]
    for e in range(3):
        u,v=(e+1)%3,(e+2)%3; sl=[slice(None)]*3; sl[e]=slice(0,-1); s0=s[tuple(sl)]; sl[e]=slice(1,None); s1=s[tuple(sl)]; g=np.argwhere(s0!=s1); g=g[(g[:,u]>0)&(g[:,v]>0)&(g[:,u]<N[u])&(g[:,v]<N[v])]; om_=s1[tuple(g.T)]
        def ce(du,dv): h=g.copy(); h[:,u]-=du; h[:,v]-=dv; return ix[tuple(h.T)]
        a,b,c_,d=ce(1,1),ce(0,1),ce(0,0),ce(1,0); q=np.stack([a,b,c_,d],1); q[om_]=q[om_][:,::-1]; Q+=[q[:,[0,1,2]],q[:,[0,2,3]]]
    return P[np.concatenate(Q)]
def reeksm(naam,T,mats,groep,kleur): mesh(naam,np.concatenate(T) if isinstance(T,list) else T,groep,kleur,[m if isinstance(m,App.Matrix) else mt(m) for m in mats])
