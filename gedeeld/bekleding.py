"""Bekleding (losse stenen, leien, pannen), gevelfunctie, venstertypen en daken; overgenomen uit ~/Programming/markiezenhof. Wordt met exec ingelezen na gereedschap.py."""
mm=lambda p:tuple(round(c*1000,1) for c in p)
# ================================================================ bekleding: steen, baksteen, leien, pannen (vectorieel)
BUF={}; rng=np.random.default_rng(1485)
TINT={'wit':['steen0','steen1','steen2'],'bak':['kbak0','kbak1','kbak2'],'lei':['lei0','lei1','lei2'],'pan':['pan0','pan1','pan2'],'grs':['grijs0','grijs1','grijs2'],'bru':['bruin0','bruin1','bruin2']}
STEEN={'wit':(290,470,9,16),'bak':(222,222,8,9),'lei':(280,280,4,22),'pan':(240,240,6,48),'grs':(420,820,6,14),'bru':(290,470,9,16)}      # lengte min/max, voeg, dikte
def naar_buf(sleutel,tris): BUF.setdefault(sleutel,[]).append(tris.astype(np.float32))
VLK=[]
def invlak(a_,b_,r_):
    """veelhoek r_ uit vlak b_ omgerekend naar vlak a_; None als de vlakken niet samenvallen"""
    o1,u1,v1,n1=[np.array(tuple(q),float) for q in a_]; o2,u2,v2,n2=[np.array(tuple(q),float) for q in b_]
    if n1@n2<.9999 or abs((o2-o1)@n1)>6: return None
    return shapely.affinity.affine_transform(r_,[u2@u1,v2@u1,u2@v1,v2@v1,(o2-o1)@u1,(o2-o1)@v1])
FASE={}                                          # vaste verspringing (mm) per steensoort, voor metselverbanden
def bekleed(as_,P,rijen,groep):
    """vult veelhoek P (mm, in vlakcoordinaten u,v) met rijen (v0,v1,soort); as_ = (oorsprong, u, v, normaal)"""
    if P.is_empty or P.area<2e4: return
    for b_,r_ in VLK if groep!='x' else ():   # 'x' = los getekend onderdeel, nog niet op zijn plaats
        # deel dat in hetzelfde vlak al bekleed is overslaan
        t_=invlak(as_,b_,r_)
        if t_ is not None and P.intersection(t_).area>5e4: P=P.difference(t_.buffer(1))
    if P.is_empty or P.area<2e4: return
    if groep!='x': VLK.append((as_,P))
    O_,U,V_,N=[np.array(tuple(a),float) for a in as_]; x0,y0,x1,y1=P.bounds; shapely.prepare(P); per={}
    for a,b,s in rijen:
        if b<=y0 or a>=y1: continue
        lo,hi,vg,d=STEEN[s]; n=int((x1-x0)/lo)+4; L=rng.uniform(lo,hi,n) if hi>lo else np.full(n,lo+vg*1.0); e=(x0-rng.uniform(0,hi) if s not in FASE else FASE[s]+(math.floor((x0-FASE[s])/(lo+vg))-1)*(lo+vg))+np.concatenate([[0],np.cumsum(L)])
        per.setdefault(s,[]).append(np.c_[e[:-1]+vg/2,np.full(n,a+vg/2),e[1:]-vg/2,np.full(n,b-vg/2)])
    for s,l in per.items():
        q=np.concatenate(l); d=STEEN[s][3]; b=shapely.box(q[:,0],q[:,1],q[:,2],q[:,3]); vol=shapely.covers(P,b); half=shapely.intersects(P,b)&~vol
        t=rng.integers(0,3,len(q)); dak=s in('lei','pan')
        def punt(u,v,v0=None,h=None): z=d if not dak else d-(d-3)*(v-v0)/h; return O_+np.multiply.outer(u,U)+np.multiply.outer(v,V_)+np.multiply.outer(z*np.ones_like(u),N)
        Q=q[vol]; c=[punt(Q[:,i],Q[:,j],Q[:,1],Q[:,3]-Q[:,1]) for i,j in((0,1),(2,1),(2,3),(0,3))]; tr=np.stack([np.stack([c[0],c[1],c[2]],1),np.stack([c[0],c[2],c[3]],1)],1)
        if dak:                                  # voorkant van lei/pan
            z0=[O_+np.multiply.outer(Q[:,i],U)+np.multiply.outer(Q[:,1],V_) for i in(0,2)]; tr=np.concatenate([tr,np.stack([np.stack([z0[0],z0[1],c[1]],1),np.stack([z0[0],c[1],c[0]],1)],1)],1)
        for k in range(3): naar_buf((groep,TINT[s][k]),tr[t[vol]==k].reshape(-1,3,3))
        ih=np.flatnonzero(half)
        if len(ih):
            g=shapely.get_parts(shapely.intersection(b[ih],P),return_index=True); per_t=[[],[],[]]
            for gg,ii in zip(*g):
                if gg.geom_type!='Polygon' or gg.area<900: continue
                for dd in shapely.constrained_delaunay_triangles(gg).geoms:
                    co=np.array(shapely.geometry.polygon.orient(dd).exterior.coords)[:3]; j=ih[ii]; per_t[t[j]].append(punt(co[:,0],co[:,1],q[j,1],q[j,3]-q[j,1]))
            for k in range(3):
                if per_t[k]: naar_buf((groep,TINT[s][k]),np.array(per_t[k]))
_L=[0.]
while _L[-1]<60000: _L.append(_L[-1]+float(rng.integers(135,175)))
_S=[int(k) for k in rng.choice([4,5,5,6,7],400)]
def rijen(zw,spek=True,per=(4,1),top=40000):
    """wit = blokken Ledesteen tot hoogte zw; daarboven 4-7 lagen baksteen tussen de speklagen"""
    r=[(a,b,'wit') for a,b in zip(_L,_L[1:]) if a<zw]; z=r[-1][1] if r else 0.; i=int(z//500); n=0
    while z<top:
        if spek and n==_S[i%400]: r.append((z,z+135,'wit')); z+=135; n=0; i+=1
        else: r.append((z,z+68,'bak')); z+=68; n+=1
    return r
DAKRIJ={'lei':[(i*175.,(i+1)*175.,'lei') for i in range(150)],'pan':[(i*290.,(i+1)*290.,'pan') for i in range(90)]}
def pp(P,y0,y1):
    """shapely-vlak(ken) in x,z als prisma van y0 tot y1"""
    r=[]
    for g in getattr(P,'geoms',[P]):
        if g.geom_type!='Polygon' or g.area<50: continue
        w=[Part.makePolygon([V(x,y0,z) for x,z in q.coords]) for q in[g.exterior]+list(g.interiors)]; F=Part.Face(w)
        if abs(F.Area-g.area)>.01*g.area+2: print('VLAK FOUT',round(F.Area),round(g.area),g.bounds)
        r.append(F.extrude(V(0,y1-y0,0)))
    return comp(r)
def bpv(w,ztop,h,zb,rond=False): return Polygon([(p.x,p.z) for p in boog(w,ztop,h,zb,rond=rond).discretize(90)])
def ringen(P,maten):
    """geleed profiel rond opening P: maten = [(van, tot, y voor, y achter)]"""
    return [pp(P.buffer(b).difference(P.buffer(a) if a else P.buffer(-4)).intersection(sbox(-9e4,0,9e4,9e4)),y0,y1) for a,b,y0,y1 in maten]
def bloem(x,y,z,r): return [Part.makeSphere(r*.55,V(x,y,z+r*.5))]+[Part.makeSphere(r*.42,V(x+r*.62*math.cos(t),y+r*.62*math.sin(t),z)) for t in[i*math.pi/2+.4 for i in range(4)]]
def pinakel(x,y,z0,z1,z2,r=130):
    """achtkante schacht z0-z1 met kapiteel en spits met hogels tot z2"""
    q=[octp(r,r*.414,z0,z1),octp(r*1.05,r*.435,z1-60,z1+90,r*1.6,r*.66),octp(r*1.6,r*.66,z1+90,z1+150),octp(r*.95,r*.39,z1+150,z2-160,r*.2,r*.08)]
    for k in range(1,5):
        z=z1+150+(z2-z1-310)*k/5; e=r*(.95-.75*k/5)+r*.12; q+=[Part.makeSphere(r*.25,V(e*math.cos(t),e*math.sin(t),z)) for t in[i*math.pi/2+math.pi/4 for i in range(4)]]
    q+=bloem(0,0,z2-140,r*.75); c=comp(q); c.translate(V(x,y,0)); return c
# ================================================================ gevelfunctie
DOOR=[]; MAS={}; GAT={}                                   # massa's en hun openingen
TINT['tuin']=['tuin0','tuin1','tuin2']; STEEN['tuin']=(222,222,8,9)
UN={}                                            # venstertypen: sleutel -> (delen, plaatsingen)
def massa(nm,poly,h,groep,z0=0.): MAS.setdefault(nm,[groep,[]])[1].append(prisma([mm(p) for p in poly],z0*1000,h*1000))
def vlak(A,B):
    """plaatsing met X van A (links) naar B (rechts), gezien van buiten"""
    dx,dy=B[0]-A[0],B[1]-A[1]; L=math.hypot(dx,dy); n=(dy/L,-dx/L,0); return plaats(n,A[0]*1000,A[1]*1000),L*1000,n
def assen(M): return (V(M.A14,M.A24,M.A34),V(M.A11,M.A21,M.A31),V(0,0,1),V(-M.A12,-M.A22,-M.A32))
BG=lambda w,zt,h,zb,y=0,u=0:boog(w,zt,h,zb,y,u,rond=True)      # korfboog
bp=lambda w,h,rond=False,ht=0:Polygon([(p.x,p.z) for p in boog(w,h,ht,0,rond=rond).discretize(60)])
def trapkap(uc,b,z0,t,z1,n):
    """silhouet trapgevel (m): half breed b op z0 naar half breed t op z1 in n treden; geeft (rechterhelft-punten, treden)"""
    p=[]; T=[]
    for i in range(n+1): w=b+(t-b)*i/n; z=z0+(z1-z0)*(i+1)/(n+1); T.append((w,z)); p+=[(w,z0+(z1-z0)*i/(n+1)),(w,z)]
    return [(uc+w,z) for w,z in p]+[(uc-w,z) for w,z in p[::-1]],T
def dekstenen(uc,T,d,uitst=60):
    q=[]
    for (w,z),nx in zip(T,T[1:]+[(0,0)]):
        for e in(-1,1):
            a,b=sorted((uc+e*w,uc+e*nx[0])); a-=.04*(e<0); b+=.04*(e>0); q.append(box(a*1000,b*1000,-uitst,d+uitst,z*1000-10,z*1000+75))
    return comp(q)
def gevel(nm,A,B,h,ops,groep,doel=None,zw=1.,spek=True,sil=None,plint=1.,lijst=(),anker=(),dik=None,klad=True,per=(4,1)):
    """ops: (u hart, z onder, breedte, hoogte, type) in m. sil: silhouet boven h. lijst: waterlijsten. anker: (u,z)."""
    M,L,n=vlak(A,B); pts=[(0,0),(L,0)]+([(L,h*1000)] if h else [])+([mm(p) for p in sil] if sil else [])+([(0,h*1000)] if h else [])
    P=Polygon(pts).buffer(0) if len(pts)>2 else Polygon(); g=[]
    for u,z,w,hh,ty in ops:
        u,z,w,hh=u*1000,z*1000,w*1000,hh*1000
        if ty[0]=='A': f=shapely.affinity.translate(bp(w/2,hh,True,w*.36),u,z); s=pr(BG(w/2,hh,w*.36,0),-900,14000 if ty=='AA' else 700)       # A = boogdeur, AA = doorgang
        elif ty[0]=='S': f=shapely.affinity.translate(bp(w/2,hh,False,w*.55),u,z); s=pr(boog(w/2,hh,w*.55,0),-60,430)
        else: f=sbox(u-w/2,z,u+w/2,z+hh); s=box(-w/2,w/2,-900,380,0,hh)
        g.append(f); s.translate(V(u,0,z)); GAT.setdefault(doel or nm,[]).append(_tr(s,M)); (DOOR if not h else []).append((doel or nm,_tr(s,M)))
        if ty in VENSTER: k=(ty,round(w),round(hh)); UN.setdefault(k,[]).append((M*schuif(u,0,z),groep))
    if klad: bekleed(assen(M),P.difference(shapely.union_all(g)) if g else P,rijen(zw*1000,spek,per),groep)
    pl_=[]
    if plint:
        q=P.intersection(sbox(0,0,L,plint*1000)).difference(shapely.union_all([sbox(x.bounds[0]-30,-1,x.bounds[2]+30,1e4) for x in g if x.bounds[1]<plint*1000]) if g else Polygon())
        for x in getattr(q,'geoms',[q]):
            if x.area>1e4: a=x.bounds; pl_.append(box(a[0],a[2],-42,10,0,a[3]-60)); bekleed(assen(M*schuif(0,-42,0)),sbox(a[0],0,a[2],a[3]-60),rijen(9e3),groep); pl_.append(profiel([(-75,a[3]-60),(10,a[3]-60),(10,a[3]+40),(-20,a[3]+40)],a[0],a[2]))
    for z in lijst:
        z*=1000; e=[0]+sorted(sum([[x.bounds[0]-150,x.bounds[2]+150] for x in g if x.bounds[1]-40<z<x.bounds[3]+40],[]))+[L]
        c=P.intersection(shapely.LineString([(-1,z),(L+1,z)])); lo,hi=(c.bounds[0],c.bounds[2]) if not c.is_empty else (0,L)
        for a,b in zip(e[::2],e[1::2]):
            a,b=max(a,lo),min(b,hi)
            if b-a>100: pl_.append(profiel([(-95,z-20),(-95,z+30),(10,z+95),(10,z-95),(-40,z-95)],a,b))
        for x in g:                              # lijst zakt onder het venster door
            if x.bounds[1]-40<z<x.bounds[3]+40 and x.bounds[1]>1500: pl_.append(profiel([(-95,x.bounds[1]-110),(-95,x.bounds[1]-60),(10,x.bounds[1]),(10,x.bounds[1]-170)],x.bounds[0]-150,x.bounds[2]+150)); pl_+=[box(c-45,c+45,-60,10,x.bounds[1]-110,z+30) for c in(x.bounds[0]-120,x.bounds[2]+120)]
    if pl_: zet(nm+' - plint en waterlijsten',_tr(comp(pl_),M),groep,'lijst')
    for u,z in anker: ANK.append(M*schuif(u*1000,0,z*1000))
    return M
ANK=[]
# ================================================================ venstertypen (1x getekend); oorsprong = midden onder, y=0 muurvlak
VENSTER=('K','R','H','L','G','T','P','Z','A','Ar','X','V')
def ruitjes(x0,x1,z0,z1,y,st=230):               # glas-in-lood, ruitpatroon
    q=[]; w,h=x1-x0,z1-z0; k=int((w+h*.62)/st)+1; R=sbox(x0,z0,x1,z1)
    for e in(-1,1):
        for i in range(-k,k+1):
            l=shapely.LineString([(x0+i*st,z0),(x0+i*st+e*h*.62,z1)]).intersection(R)
            if l.length>120: (a,b),(c,d)=l.coords[0],l.coords[-1]; q.append((a,b,c,d))
    r=[]
    for a,b,c,d in q: L=math.hypot(c-a,d-b); nx,nz=-(d-b)/L*5,(c-a)/L*5; r.append(Part.Face(Part.makePolygon([V(a-nx,y,b-nz),V(c-nx,y,d-nz),V(c+nx,y,d+nz),V(a+nx,y,b+nz),V(a-nx,y,b-nz)])))
    return r
def ontlast(w,h):                                # ontlastingsboog: om en om baksteen en natuursteen
    s,b=[],[]; n=9 if w>1000 else 5
    for i in range(n):
        a=(i+.5)/n*2-1; q=box(-w*1.12/n/2+5,w*1.12/n/2-5,-19,8,0,235); q.rotate(V(0,0,0),V(0,1,0),a*17); q.translate(V(a*w*.53,0,h+95+45*(1-a*a))); (s if i%2==0 else b).append(q)
    return s,b
def venster(ty,w,h):
    """delen: [(naam, vorm, kleur)]"""
    st,hout,gl,ex=[],[],[],[]; f=95 if w>700 else 65; y0,y1=85,240
    if ty=='G':                                  # schuifraam tuingevel 1709
        st=[box(-w/2-110,w/2+110,-25,60,0,h+110).cut(box(-w/2,w/2,-60,80,0,h))]; q=[box(-w/2,w/2,110,190,0,h).cut(box(-w/2+65,w/2-65,100,200,65,h-65)),box(-55,55,105,185,0,h),box(-w/2,w/2,105,185,h*.74-45,h*.74+45)]
        q+=[box(-w/2,w/2,125,180,h*i/8-13,h*i/8+13) for i in range(1,8) if i!=6]+[box(e*w/4-13,e*w/4+13,125,180,0,h) for e in(-1,1)]
        return [('omlijsting',comp(st),'tuinsteen'),('raam',comp(q),'wit'),('glas',box(-w/2,w/2,160,166,0,h),'glaslicht')]
    if ty[0]=='A':                               # boogdeur met natuurstenen omlijsting
        o_=pr(BG(w/2+190,h+190,w*.36+80,0),-30,60).cut(pr(BG(w/2,h,w*.36,-20),-90,120)); d_=pr(BG(w/2,h,w*.36,0),260,320)
        return [('omlijsting',o_,'zandsteen'),('deur',d_.cut([box(x-6,x+6,240,270,0,h) for x in np.arange(-w/2+w/8,w/2,w/8)]),'luikrood' if ty=='Ar' else 'deurgroen')]
    if ty=='V':
        k,m_=round(w/290),round(h/330); return [('omlijsting',box(-w/2-90,w/2+90,-14,30,-90,h+90).cut(box(-w/2,w/2,-30,50,0,h)),'zandsteen'),('kozijn',comp([box(-w/2,w/2,90,170,0,h).cut(box(-w/2+60,w/2-60,80,180,60,h-60))]+[box(-w/2+w*i/k-13,-w/2+w*i/k+13,105,160,0,h) for i in range(1,k)]+[box(-w/2,w/2,105,160,h*i/m_-13,h*i/m_+13) for i in range(1,m_)]),'roede'),('glas',box(-w/2,w/2,140,146,0,h),'glas')]
    if ty=='P': return [('kozijn',box(-w/2,w/2,110,190,0,h).cut(box(-w/2+60,w/2-60,100,200,60,h-60)).fuse([box(-w/2+w*i/3-13,-w/2+w*i/3+13,125,180,0,h) for i in(1,2)]+[box(-w/2,w/2,125,180,h*i/3-13,h*i/3+13) for i in(1,2)]),'wit'),('glas',box(-w/2,w/2,160,166,0,h),'glas')]
    if ty=='Z': return [('luik',box(-w/2,w/2,60,110,0,h),'luikrood'),('omlijsting',box(-w/2-90,w/2+90,-14,30,-90,h+90).cut(box(-w/2,w/2,-30,50,0,h)),'zandsteen')]
    zt=h*.60 if h>1100 else None; st.append(box(-w/2,w/2,y0,y1,0,h).cut(box(-w/2+f,w/2-f,y0-9,y1+9,f*.7,h-f)))
    if zt and ty!='L': st.append(box(-w/2,w/2,y0+5,y1,zt-50,zt+50))
    if ty in'KRT' and w>900: st.append(box(-50,50,y0+2,y1-3,0,h))
    # blokken langs de dagkanten en dorpel
    z=0.; k=0
    while z<h-60:
        a=250 if k%2 else 120; zz=min(z+300,h)
        if ty!='T': st+=[box(e*(w/2+a) if e<0 else w/2,-w/2 if e<0 else w/2+a,-17,30,z+4,zz-4) for e in(-1,1)]
        z=zz; k+=1
    st+=[box(-w/2-120,w/2+120,-75,240,-115,0),box(-w/2-60,w/2+60,-17,30,h,h+95)]
    vak=[(-w/2+f,-50,), (50,w/2-f)] if ty in'KRT' and w>900 else [(-w/2+f,w/2-f)]
    for a,b in vak:
        gl+=ruitjes(a,b,f if not zt else zt+50,h-f,170)
        if zt: ex.append(box(a,b,150,185,f*.7,zt-50)); ex+=[box(a+12,b-12,143,150,z_,z_+16) for z_ in(f+90,zt*.5,zt-170)]; gl+=ruitjes(a+30,b-30,f+60,zt-110,141)
    r=[('natuurstenen kruis en omlijsting',comp(st),'zandsteen'),('glas',box(-w/2+20,w/2-20,190,196,20,h-20),'glas'),('glas-in-lood',comp(gl),'ijzer')]
    if ty=='T': r=[r[0],r[1],r[2]]
    if ty=='X':
        a,b=vak[0]; zz=[Part.Face(Part.makePolygon([V(x,68,z) for x,z in((a,i*230),(0,i*230+w*.42),(b,i*230),(b,i*230+115),(0,i*230+w*.42+115),(a,i*230+115),(a,i*230))])).extrude(V(0,10,0)) for i in range(-2,int(zt/230)+1)]
        r+=[('luik wit',box(a,b,74,110,40,zt-50),'wit'),('luik zigzag',comp(zz).common(box(a,b,0,200,40,zt-50)),'zwart')]
    if ex and ty in'KRH': r.append(('luiken binnen',comp(ex),'luikbinnen'))
    if ty!='T' and w>450: s,b=ontlast(w,h); r+=[('ontlastingsboog steen',comp(s),'steen0'),('ontlastingsboog baksteen',comp(b),'kbak0')]
    if ty=='R':                                  # roodgeverfde vensterkorf
        W,H0,H1=w/2+130,-130,h+110; q=[box(-W+2*W*i/10-11,-W+2*W*i/10+11,-215,-193,H0,H1) for i in range(11)]; nz=max(6,int((H1-H0)/230))
        for i in range(nz+1): z=H0+(H1-H0)*i/nz; q+=[box(-W,W,-222,-200,z-11,z+11)]+[box(min(e*W,e*(W-22)),max(e*W,e*(W-22)),-222,0,z-11,z+11) for e in(-1,1)]
        q+=[box(min(e*W,e*(W-22)),max(e*W,e*(W-22)),-110,-88,H0,H1) for e in(-1,1)]; r.append(('vensterkorf',comp(q),'luikrood'))
    return r
# ================================================================ daken
def dakvlak(pts,soort,groep):
    """plat dakvlak (m) met leien of pannen; pts tegen de klok in van buiten gezien"""
    p=[V(*mm(q)) for q in pts]; n=V(0,0,0)
    for i in range(len(p)): n=n+(p[i]-p[0]).cross(p[(i+1)%len(p)]-p[0])
    n.normalize(); 
    if n.z<0: n=n*-1; p=p[::-1]
    u=V(0,0,1).cross(n); u.normalize(); v=n.cross(u); o=min(p,key=lambda q:q.z); bekleed((o,u,v,n),Polygon([((q-o).dot(u),(q-o).dot(v)) for q in p]).buffer(0),DAKRIJ[soort],groep)
NOK=[]
def zadel(nm,e0,e1,k0,k1,ne0,ne1,soort,groep,plafond=None):
    """dak uit twee gootlijnen e0-e1 (links) en k0-k1 (rechts) en nok ne0-ne1, punten (x,y,z) m; schilden ontstaan als de nok korter is"""
    f=[[e0,e1,ne1,ne0],[k0,k1,ne1,ne0],[e0,k0,ne0],[e1,k1,ne1]]; kl='leidonker' if soort=='lei' else 'pan'
    s=[]
    for q in f+[[e0,e1,k1,k0]]:
        w=[V(*mm(p)) for p in q]
        if len(q)==4:
            s+=[Part.Face(Part.makePolygon([w[0],w[1],w[2],w[0]])),Part.Face(Part.makePolygon([w[0],w[2],w[3],w[0]]))] if (w[3]-w[2]).Length>1 else [Part.Face(Part.makePolygon([w[0],w[1],w[2],w[0]]))]
        else: s.append(Part.Face(Part.makePolygon(w+w[:1])))
    sh=Part.Shell(s); so=Part.Solid(sh); so=so if so.Volume>0 else so.reversed(); zet(nm,so,groep,kl)
    for q in f:
        n=[V(*p) for p in q]; vert=abs((n[1]-n[0]).cross(n[2]-n[0]).normalize().z)
        if vert>.08: dakvlak(q,soort,groep)
    NOK.append((ne0,ne1,groep))
    for a,b in((e0,ne0),(e1,ne1),(k0,ne0),(k1,ne1)):
        if math.dist(a[:2],b[:2])>.3 and any(math.dist(ne0[:2],((e0[0]+k0[0])/2,(e0[1]+k0[1])/2))>.5 and q is ne0 or math.dist(ne1[:2],((e1[0]+k1[0])/2,(e1[1]+k1[1])/2))>.5 and q is ne1 for q in(b,)): NOK.append((a,b,groep))
def vrijgevel(nm,A,B,b,z0,t,z1,n,groep,dak,ops=(),d=.55,h=0,lijst=(),uc=None,zw=0,top=True,anker=(),doel=None,achter=True,plint=0):
    """trapgevel op lijn A-B met dekstenen; achterkant alleen bekleed boven het dak (dak = [(u,z)] profiel)"""
    M,L,_=vlak(A,B); uc=L/2000 if uc is None else uc; r,T=trapkap(uc,b,z0,t,z1,n); d*=1000; full=[(uc-b,0),(uc+b,0)]+r
    s=Part.Face(Part.makePolygon([V(x*1000,0,z*1000) for x,z in full+full[:1]])).extrude(V(0,d,0)); nm2=doel or nm; MAS.setdefault(nm2,[groep,[]])[1].append(_tr(s,M))
    gevel(nm,A,B,0,ops,groep,doel=nm2,sil=None,zw=zw,plint=0,lijst=(),klad=False)
    g=[sbox((u-w/2)*1000,z*1000,(u+w/2)*1000,(z+hh)*1000) if ty[0] not in'AS' else shapely.affinity.translate(bp(w*500,hh*1000,ty[0]=='A',w*(360 if ty[0]=='A' else 550)),u*1000,z*1000) for u,z,w,hh,ty in ops]
    P=Polygon([mm(p) for p in full]).buffer(0); bekleed(assen(M),P.difference(shapely.union_all(g)) if g else P,rijen(zw*1000),groep)
    if achter:
        P2=shapely.affinity.scale(P,-1,1,origin=(0,0)).difference(Polygon([(-u*1000,z*1000) for u,z in dak])); o,u_,v_,n_=assen(M); bekleed((o-n_*d,u_*-1,v_,n_*-1),P2,rijen(0),groep)
    o,u_,v_,n_=assen(M); zk=T[0][1]*1000; bekleed((o+u_*((uc+b)*1000)-n_*0.,n_*-1,v_,u_),sbox(0,0,d,zk),rijen(zw*1000),groep); bekleed((o+u_*((uc-b)*1000)-n_*d,n_,v_,u_*-1),sbox(0,0,d,zk),rijen(zw*1000),groep)
    zet(nm+' - dekstenen',_tr(dekstenen(uc,T,d),M),groep,'lijst'); q=[]
    for z in lijst:
        w=[ww for ww,zz in T if zz>z] or [b]; w=max(w) if z>z0 else b; q.append(profiel([(-95,z*1000-20),(-95,z*1000+30),(10,z*1000+95),(10,z*1000-95),(-40,z*1000-95)],(uc-w)*1000,(uc+w)*1000))
    nis_=[box((u-w/2-.27)*1000,(u+w/2+.27)*1000,-300,300,z*1000,(z+hh+.3)*1000) for u,z,w,hh,ty in ops if ty[0]=='S']      # lijst stopt bij een nis
    if q: zet(nm+' - waterlijsten',_tr(comp(q).cut(nis_) if nis_ else comp(q),M),groep,'lijst')
    for u,z in anker: ANK.append(M*schuif(u*1000,0,z*1000))
    return M
SCH=[]
def schoorsteen(x,y,a,b,z0,z1,vaan=False): SCH.append((x,y,a,b,z0,z1,vaan))

# ================================================================ daken als vereniging van schilddaken
def dakunie(nm,delen,z0,soort,groep,oversteek=0.):
    """delen: lijst van (grondvlak [(x,y)..] m tegen de klok in, [(x,y,z,gx,gy)] vlakken door punt met helling). Tekent solid en bekleedt alleen de zichtbare stukken."""
    S=[]; G=[]; W=1e3
    def hv(p,q):                                 # gebied waar p<=q (halfvlak), p,q=(a,b,c): z=a x+b y+c
        a,b,c=p[0]-q[0],p[1]-q[1],p[2]-q[2]; L=math.hypot(a,b)
        if L<1e-9: return sbox(-W,-W,W,W) if c<=1e-9 else Polygon()
        nx,ny=a/L,b/L; ox,oy=-c/L*nx,-c/L*ny; tx,ty=-ny,nx
        return Polygon([(ox+tx*W,oy+ty*W),(ox-tx*W,oy-ty*W),(ox-tx*W-nx*W,oy-ty*W-ny*W),(ox+tx*W-nx*W,oy+ty*W-ny*W)])
    D=[(Polygon(g).buffer(0),[(gx,gy,z-gx*x-gy*y) for x,y,z,gx,gy in v]) for g,v in delen]
    for g,v in D:
        for p in v:
            r=g
            for q in v:
                if q is not p: r=r.intersection(hv(p,q))
            G.append((g,v,p,r))
    for g,v,p,r in G:
        if r.area<.02: continue
        # solid per vlak: prisma tussen z0 en dakvlak
        for d in shapely.constrained_delaunay_triangles(r).geoms:
            c=list(shapely.geometry.polygon.orient(d).exterior.coords)[:3]; o_=[V(x*1000,y*1000,z0*1000) for x,y in c]; b_=[V(x*1000,y*1000,max(z0+.002,p[0]*x+p[1]*y+p[2])*1000) for x,y in c]
            if d.area<.005: continue
            S.append(veelvlak([[tuple(q) for q in o_],[tuple(q) for q in b_]]+[[tuple(o_[i]),tuple(o_[(i+1)%3]),tuple(b_[(i+1)%3])] for i in range(3)]+[[tuple(o_[i]),tuple(b_[(i+1)%3]),tuple(b_[i])] for i in range(3)]))
        z=r
        for g2,v2 in D:
            if v2 is v: continue
            boven=g2
            for q in v2: boven=boven.intersection(hv(p,(q[0],q[1],q[2]-1e-4)))
            z=z.difference(boven)
        n=V(-p[0],-p[1],1); n.normalize(); u=V(0,0,1).cross(n); u.normalize(); w=n.cross(u)
        for k in getattr(z,'geoms',[z]):
            if k.geom_type!='Polygon' or k.area<.05: continue
            Q=[V(x*1000,y*1000,(p[0]*x+p[1]*y+p[2])*1000) for x,y in k.exterior.coords]; gat=[[V(x*1000,y*1000,(p[0]*x+p[1]*y+p[2])*1000) for x,y in h.coords] for h in k.interiors]; o=min(Q,key=lambda q:q.z)
            bekleed((o,u,w,n),Polygon([((q-o).dot(u),(q-o).dot(w)) for q in Q],[[((q-o).dot(u),(q-o).dot(w)) for q in h] for h in gat]).buffer(0),DAKRIJ[soort],groep)
    zet(nm,comp(S),groep,'leidonker' if soort=='lei' else 'pan')
def schild(x0,x1,y0,y1,ze,nok,z):
    """schilddak-vlakken: rechthoek met goot op ze en noklijn nok=((x,y),(x,y)) op hoogte z; None als kant = rechte gevel"""
    (a,b),(c,d)=nok; r=[]; f=lambda t:(z-ze)/t
    if abs(b-d)<1e-6:                            # nok langs x
        r+=[(0,y0,ze,0,f(b-y0)),(0,y1,ze,0,-f(y1-b))]
        if a>x0+.05: r.append((x0,0,ze,f(a-x0),0))
        if c<x1-.05: r.append((x1,0,ze,-f(x1-c),0))
    else:
        r+=[(x0,0,ze,f(a-x0),0),(x1,0,ze,-f(x1-a),0)]
        if b>y0+.05: r.append((0,y0,ze,0,f(b-y0)))
        if d<y1-.05: r.append((0,y1,ze,0,-f(y1-d)))
    return ([(x0,y0),(x1,y0),(x1,y1),(x0,y1)],r)
