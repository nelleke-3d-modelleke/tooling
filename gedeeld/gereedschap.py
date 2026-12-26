"""Gereedschap voor de FreeCAD-modellen (overgenomen uit ~/Programming/peperbus/scripts/bouw_toren.py).
Wordt met exec ingelezen; verwacht ROOT. Eenheden mm, z omhoog."""
import FreeCAD as App, Part, Mesh          # eerst: FreeCAD ruimt namen in __main__ op
import sys, os, math, random, json, time, re, unicodedata
import numpy as np, shapely, shapely.geometry
from shapely.geometry import Polygon, box as sbox
V=App.Vector; T0=time.time()
def log(s): print('%6.1fs %s'%(time.time()-T0,s),flush=True)
# ---------------------------------------------------------------- hulpjes
OB={}                                       # naam -> (shape of None bij mesh, groep 'hoofdgroep/subgroep', kleurnaam)
IN={}                                       # naam -> (plaatsingsmatrices, schalen of None): onderdeel 1x getekend, vaak geplaatst
def zet(naam,shape,groep,kleur): OB[naam]=(shape,groep,kleur); log(naam)
def reeks(naam,shape,mats,groep,kleur,schaal=None):
    """onderdeel een keer tekenen (lokaal, zuidkant = voorkant) en via een App::Link-reeks plaatsen"""
    IN[naam]=(list(mats),schaal); zet(naam,shape,groep,kleur)
def box(x0,x1,y0,y1,z0,z1): return Part.makeBox(x1-x0,y1-y0,z1-z0,V(x0,y0,z0))
def fuse(l): return l[0] if len(l)==1 else l[0].fuse(l[1:])
def comp(l): return Part.makeCompound(l)
def frame(n,o=V(0,0,0)):
    """lokaal: X = rechts gezien van buiten, -Y = naar buiten, Z = omhoog"""
    n=V(*n); n.normalize(); u=V(0,0,1).cross(n); k=n*-1
    return App.Matrix(u.x,k.x,0,o.x, u.y,k.y,0,o.y, u.z,k.z,1,o.z, 0,0,0,1)
def op(s,n,o=V(0,0,0)): return s.transformGeometry(frame(n,o)) if False else _tr(s,frame(n,o))
def _tr(s,m): c=s.copy(); c.transformShape(m); return c
def pl(n,u=0,o=V(0,0,0)):
    """plaatsing op zijde n, u mm naar rechts"""
    U=V(0,0,1).cross(V(*n)); U.normalize(); return frame(n,o+U*u)
def schuif(x,y,z): return App.Matrix(1,0,0,x, 0,1,0,y, 0,0,1,z, 0,0,0,1)
def kwart(k):
    """k x 90 graden om de torenas"""
    c,s=[(1,0),(0,1),(-1,0),(0,-1)][k%4]; return App.Matrix(c,-s,0,0, s,c,0,0, 0,0,1,0, 0,0,0,1)
ZIJ={'W':(-1,0,0),'Z':(0,-1,0),'O':(1,0,0),'N':(0,1,0)}
DIA={'ZW':(-1,-1,0),'ZO':(1,-1,0),'NO':(1,1,0),'NW':(-1,1,0)}
def boog(w,ztop,h,zb,y=0,u=0,rond=False):
    """gesloten draad spitsboog (of rondboog): halve breedte w, booghoogte h"""
    zs=ztop-h; P=lambda a,z:V(u+a,y,z)
    if rond:
        k=math.sin(math.pi/4); e1=Part.Arc(P(w,zs),P(w*k,zs+h*k),P(0,ztop)).toShape() if abs(w-h)<1 else None
        if e1 is None:                       # korfboog als drie punten
            return Part.Wire([Part.makeLine(P(-w,zb),P(w,zb)),Part.makeLine(P(w,zb),P(w,zs)),Part.Arc(P(w,zs),P(0,ztop),P(-w,zs)).toShape(),Part.makeLine(P(-w,zs),P(-w,zb))])
        e2=Part.Arc(P(0,ztop),P(-w*k,zs+h*k),P(-w,zs)).toShape()
    else:
        R=(w*w+h*h)/(2*w); c=w-R; a=math.atan2(h,-c)/2 if c<=0 else math.atan2(h,-c)/2
        m=(c+R*math.cos(a),zs+R*math.sin(a))
        e1=Part.Arc(P(w,zs),P(*m),P(0,ztop)).toShape(); e2=Part.Arc(P(0,ztop),P(-m[0],m[1]),P(-w,zs)).toShape()
    return Part.Wire([Part.makeLine(P(-w,zb),P(w,zb)),Part.makeLine(P(w,zb),P(w,zs)),e1,e2,Part.makeLine(P(-w,zs),P(-w,zb))])
def pr(w,y0,y1):
    """draad (in vlak y=0) als prisma van y0 tot y1"""
    f=Part.Face(w); f.translate(V(0,y0,0)); return f.extrude(V(0,y1-y0,0))
def oct_pts(h,s,z): return [V(x,y,z) for x,y in [(h,-s),(h,s),(s,h),(-s,h),(-h,s),(-h,-s),(-s,-h),(s,-h)]]
def octw(h,s,z): p=oct_pts(h,s,z); return Part.makePolygon(p+[p[0]])
def octp(h,s,z0,z1,h2=None,s2=None):
    if h2 is None: return Part.Face(octw(h,s,z0)).extrude(V(0,0,z1-z0))
    return Part.makeLoft([octw(h,s,z0),octw(h2,s2,z1)],True,True)
def uit(h,s,e): return h+e, s+e*math.tan(math.pi/8)          # achtkant evenwijdig vergroten
def draai(pts,seg=None): 
    p=[V(r,0,z) for r,z in pts]
    if p[0].x>0: p=[V(0,0,p[0].z)]+p
    if p[-1].x>0: p.append(V(0,0,p[-1].z))
    return Part.Face(Part.makePolygon(p+[p[0]])).revolve(V(0,0,0),V(0,0,1),360)
def staaf(a,b,d,e=None):
    """rechthoekige staaf d x e van a naar b"""
    a,b=V(*a),V(*b); t=b-a; L=t.Length; s=box(-d/2,d/2,-(e or d)/2,(e or d)/2,0,L)
    s.Placement=App.Placement(a,App.Rotation(V(0,0,1),t)); return s
def buis(a,b,r): a,b=V(*a),V(*b); return Part.makeCylinder(r,(b-a).Length,a,b-a)

def roede(w,zt,h,zb,u,d):      # spitsboogroede met breedte d (2D)
    return Part.Face(boog(w+d/2,zt+d*.7,h+d*.3,zb,0,u)).cut(Part.Face(boog(w-d/2,zt-d*.7,h-d*.3,zb-50,0,u)))
def tegel(face,rij,lengte,voeg,hoogte,uitv,tint):
    """vult een plat vlak met stenen; uitv: lijst van driehoekenlijsten per tint"""
    n=face.normalAt(0,0); u=V(0,0,1).cross(n)
    if u.Length<.05: return
    u.normalize(); v=n.cross(u); o=face.Vertexes[0].Point; o=o-v*((o.z)/v.z) if v.z>.2 else o
    ax=lambda w:[((p-o).dot(u),(p-o).dot(v)) for p in w.discretize(Deflection=12)] if any(e.Curve.TypeId!='Part::GeomLine' for e in w.Edges) else [((q.Point-o).dot(u),(q.Point-o).dot(v)) for q in w.OrderedVertexes]
    buit=face.OuterWire; P=Polygon(ax(buit),[ax(w) for w in face.Wires if not w.isSame(buit)])
    if not P.is_valid: P=P.buffer(0)
    if P.area<5e4: return
    x0,y0,x1,y1=P.bounds; shapely.prepare(P)
    N=np.array(n); Un=np.array(u); Vn=np.array(v); O_=np.array(o)
    for ya,yb in zip(rij,rij[1:]):
        if yb<y0 or ya>y1: continue
        r=random.Random(int(ya)*7+int(n.x*3)+int(n.y*5)); x=x0-r.uniform(0,lengte[1])
        while x<x1:
            L=r.uniform(*lengte); c=sbox(x+voeg/2,ya+voeg/2,x+L-voeg/2,yb-voeg/2); x+=L
            if P.contains(c): ps=[c]
            elif P.intersects(c):
                c=c.intersection(P.buffer(-4) if False else P); ps=[g for g in getattr(c,'geoms',[c]) if g.geom_type=='Polygon' and g.area>1500]
            else: continue
            h=hoogte+r.uniform(-7,7)*(hoogte>12); t=min(len(uitv)-1,int(r.triangular(0,len(uitv),tint)))
            for g in ps:
                g=shapely.set_precision(g,.5) if g is not None else g
                if g.is_empty or g.geom_type!='Polygon': continue
                co=np.array(shapely.geometry.polygon.orient(g).exterior.coords)[:-1]; m=len(co)
                q=O_+np.outer(co[:,0],Un)+np.outer(co[:,1],Vn); a=q-N*2; b=q+N*h
                if m==4 or g.convex_hull.area-g.area<1: tr=[(b[0],b[i],b[i+1]) for i in range(1,m-1)]
                else:
                    tr=[]
                    for d in shapely.constrained_delaunay_triangles(g).geoms:
                        k=np.array(shapely.geometry.polygon.orient(d).exterior.coords)[:3]; tr.append(tuple(O_+np.outer(k[:,0],Un)+np.outer(k[:,1],Vn)+N*h))
                for i in range(m): j=(i+1)%m; tr+=[(a[i],a[j],b[j]),(a[i],b[j],b[i])]
                uitv[t]+=tr
def tegel_uv(face,uitv,rij=190,lengte=(240,520),voeg=14,h=16):
    """stenen op een gebogen of geregeld vlak: cellen in het parametervlak"""
    u0,u1,v0,v1=face.ParameterRange; f=face.valueAt; um,vm=(u0+u1)/2,(v0+v1)/2
    lu=sum((f(u0+(u1-u0)*(k+1)/8,vm)-f(u0+(u1-u0)*k/8,vm)).Length for k in range(8)); lv=sum((f(um,v0+(v1-v0)*(k+1)/8)-f(um,v0+(v1-v0)*k/8)).Length for k in range(8))
    ruil=lv>lu                                  # rijen langs de langste richting (boogprofiel / dagkant)
    a0,a1,b0,b1,la,lb=(v0,v1,u0,u1,lv,lu) if ruil else (u0,u1,v0,v1,lu,lv)
    if la<150 or lb<60: return
    uv=(lambda a,b:(b,a)) if ruil else (lambda a,b:(a,b)); N=max(1,round(la/rij)); r=random.Random(int(la)+int(face.Area))
    for i in range(N):
        n0=0
        while n0<lb-20:
            L=r.uniform(*lengte); L=lb-n0 if lb-n0-L<120 else L
            aa=[a0+(a1-a0)*(i*la/N+voeg/2)/la,a0+(a1-a0)*((i+1)*la/N-voeg/2)/la]; bb=[b0+(b1-b0)*(n0+voeg/2)/lb,b0+(b1-b0)*(n0+L-voeg/2)/lb]; n0+=L
            c=[uv(aa[0],bb[0]),uv(aa[1],bb[0]),uv(aa[1],bb[1]),uv(aa[0],bb[1])]
            if not all(face.isPartOfDomain(*q) for q in c): continue
            p=[f(*q) for q in c]; n=[face.normalAt(*q) for q in c]; hh=h+r.uniform(-6,6)
            if (p[1]-p[0]).cross(p[3]-p[0]).dot(n[0])<0: p.reverse(); n.reverse()
            A=[np.array(x-y*2) for x,y in zip(p,n)]; Q=[np.array(x+y*hh) for x,y in zip(p,n)]; t=min(len(uitv)-1,int(r.triangular(0,len(uitv),2.2)))
            uitv[t]+=[(Q[0],Q[1],Q[2]),(Q[0],Q[2],Q[3])]
            for k in range(4): m=(k+1)%4; uitv[t]+=[(A[k],A[m],Q[m]),(A[k],Q[m],Q[k])]

rnd=random.Random(1335); lagen=[0]
while lagen[-1]<40000: lagen.append(lagen[-1]+rnd.randint(150,215))
MES={}; tot=0
def mesh(naam,t,groep,kleur,mats=None):
    global tot; MES[naam]=np.array(t,dtype=np.float32); OB[naam]=(None,groep,kleur); tot+=len(t)
    if mats: IN[naam]=(mats,None)
def plaats(n,x,y,z=0): return frame(n,V(x,y,z))
def veelvlak(vl):
    """solid uit een lijst vlakken (elk een lijst punten)"""
    s=Part.Solid(Part.Shell([Part.Face(Part.makePolygon([V(*p) for p in f]+[V(*f[0])])) for f in vl]))
    if s.Volume<0: s.reverse()
    return s
def prisma(pts,z0,z1): return Part.Face(Part.makePolygon([V(x,y,z0) for x,y in pts]+[V(*pts[0],z0)])).extrude(V(0,0,z1-z0))
def profiel(pts,x0,x1): return Part.Face(Part.makePolygon([V(x0,y,z) for y,z in pts]+[V(x0,*pts[0])])).extrude(V(x1-x0,0,0))
def stenen_k(nm,vlakken,groep,mats=None,soort='steen'):
    """losse stenen, baksteen of leien op een lijst vlakken"""
    st=[[] for _ in range(5 if soort=='steen' else 3 if soort=='lei' else 2)]
    for f in vlakken:
        if f.Area<4e4: continue
        if f.Surface.TypeId!='Part::GeomPlane':
            if soort=='steen': tegel_uv(f,st)
        elif soort=='steen': tegel(f,lagen if abs(f.normalAt(0,0).z)<.02 else [i*170 for i in range(400)],(240,560),14,16,st,2.2)
        elif soort=='lei': tegel(f,[i*230 for i in range(330)],(330,400),6,11,st,1.5)
        else: tegel(f,[i*75 for i in range(400)],(225,235),10,7,st,1)
    for i,t in enumerate(st): 
        if t: mesh('%s - %s %d'%(nm,soort,i+1),t,groep,{'steen':'steen','lei':'lei','bak':'kbak'}[soort]+str(i),mats)
def buiten(s,extra=lambda f,c,n:True):
    """zichtbare vlakken van een lokaal getekend muurdeel (voorkant = -y)"""
    r=[]
    for f in s.Faces:
        vl=f.Surface.TypeId=='Part::GeomPlane'; n=f.normalAt(0,0); c=f.CenterOfMass
        if vl and(n.y>.3 or n.z<-.05 or n.z>.93): continue
        if extra(f,c,n): r.append(f)
    return r
def rechthoek(n,o,u0,u1,z0,z1):
    f=Part.Face(Part.makePolygon([V(u0,0,z0),V(u1,0,z0),V(u1,0,z1),V(u0,0,z1),V(u0,0,z0)])); return op(f,n,V(*o))
def opslaan():
    fout=[k for k,(s_,_,_) in OB.items() if s_ is not None and not s_.isValid()]
    print('ongeldige vormen:',fout)
    bb=comp([s_ for k,(s_,_,_) in OB.items() if s_ is not None and k not in IN]).BoundBox; print('omvang',bb)
    KLEUR=json.load(open(ROOT+'/scripts/kleuren.json'))
    doc=App.newDocument(NAAM); doc.License='CC BY-NC 4.0'; doc.LicenseURL='https://creativecommons.org/licenses/by-nc/4.0/'; gr={}; BIB='0 Onderdelen (1x getekend, verborgen)'
    def intern(s): return ''.join(w[:1].upper()+w[1:] for w in re.findall('[A-Za-z0-9]+',unicodedata.normalize('NFKD',s)))
    def groep(pad):
        """geneste groep 'hoofd/sub', wordt zo nodig gemaakt"""
        if pad not in gr:
            ouder,_,nm=pad.rpartition('/'); o=doc.addObject('App::DocumentObjectGroup','Groep_'+intern(pad)); o.Label=nm; gr[pad]=o
            if ouder: groep(ouder).addObject(o)
        return gr[pad]
    for g in [BIB]+sorted({g for _,g,_ in OB.values()}): groep(g)
    for k,(s_,g,kl) in OB.items():
        if s_ is None and not len(MES[k]): continue
        d_='Def_' if k in IN else ''
        if s_ is not None: o=doc.addObject('Part::Feature',d_+intern(k)); o.Shape=s_
        else: o=doc.addObject('Mesh::Feature',d_+intern(k)); o.Mesh=Mesh.Mesh(MES[k].reshape(-1,3).tolist())
        o.addProperty('App::PropertyString','Kleur',NAAM,'Kleurnaam uit scripts/kleuren.json'); o.Kleur=kl
        if k not in IN: o.Label=k; groep(g).addObject(o); continue
        mats,sch=IN[k]; o.Label='Onderdeel - '+k; groep(BIB+'/Onderdelen '+g.split('/')[0]).addObject(o)
        l=doc.addObject('App::Link',intern(k)); l.Label='%s (%dx)'%(k,len(mats)); l.LinkedObject=o; l.ShowElement=False; l.ElementCount=len(mats)
        l.PlacementList=[App.Placement(m) for m in mats]
        if sch: l.ScaleList=sch
        groep(g).addObject(l)
    doc.recompute(); doc.saveAs(os.environ.get('UIT',ROOT+'/model/%s.FCStd'%NAAM)); log('opgeslagen: %d objecten'%len(doc.Objects))
    # scene voor de Blender-render: vorm een keer, met plaatsingen (4x4, mm)
    d={}; meta=[]
    for i,(k,(s_,g,kl)) in enumerate(OB.items()):
        if s_ is None: a=MES[k].reshape(-1,3); fc=np.arange(len(a)).reshape(-1,3)
        else: p,t=s_.tessellate(12 if k!='' else 4); a=np.array([tuple(x) for x in p],dtype=np.float32); fc=np.array(t)
        mats,sch=IN.get(k,([App.Matrix()],None)); m=np.array([x.A for x in mats]).reshape(-1,4,4)
        if sch: m[:,:3,:3]*=np.array([tuple(x) for x in sch])[:,None,:]
        d['v%d'%i]=a; d['f%d'%i]=fc.astype(np.int32); d['m%d'%i]=m; meta.append([k,kl])
    np.savez_compressed(ROOT+'/renders/scene.npz',meta=json.dumps(meta),**d); log('klaar')
