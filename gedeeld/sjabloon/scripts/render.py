"""Render van renders/scene.npz met Blender/Cycles. Gebruik: scripts/render.sh --camera straat --zon 250,40, of vrij: --pos x,y,z --doel x,y,z --hoek 40 (m)
Aankleding die NIET in het FreeCAD-model zit: buurpanden (3DBAG), bomen (laserhoogte), grassprieten, voegpatroon van de bestrating, wolken. Uitzetten: --kaal"""
import argparse,json,math,os,bpy,numpy as np
from mathutils import Vector, Matrix
R=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
CAM=@CAM@   # (standpunt), (kijkpunt), hoek; de site leest dit ook
P=lambda t:tuple(map(float,t.split(',')))
a=argparse.ArgumentParser(); a.add_argument('--camera',default='geheel',choices=CAM); a.add_argument('--pos',type=P); a.add_argument('--doel',type=P); a.add_argument('--hoek',type=float); a.add_argument('--schuif',type=float,default=0.);  a.add_argument('--samples',type=int,default=48); a.add_argument('--formaat',default='1400x1000'); a.add_argument('--zon',type=P,default=(215,40)); a.add_argument('--licht',type=float,default=-.12); a.add_argument('--kaal',action='store_true'); a.add_argument('--uit'); A=a.parse_args()
pos,doel,hoek=CAM[A.camera]; pos=A.pos or pos; doel=A.doel or doel; hoek=A.hoek or hoek; rng=np.random.default_rng(7)
bpy.ops.wm.read_factory_settings(use_empty=True); sc=bpy.context.scene
K=json.load(open(R+'/scripts/kleuren.json')); K.update(grond=[.40,.36,.32],gevelb=[.52,.48,.41],herfst=[.56,.40,.13],olijf=[.30,.34,.23],gevelr=[.4,.27,.2],gevelw=[.80,.78,.72],gevelc=[.72,.67,.56],dakrood=[.38,.17,.11],dakplat=[.30,.30,.30],blad=[.19,.28,.085],blad2=[.25,.33,.10],stam=[.25,.21,.17],lavendel=[.36,.27,.55],steel=[.30,.36,.20],roos=[.85,.55,.55],lamp=[.95,.93,.85],lantgroen=[.05,.12,.10],terracotta=[.55,.32,.22])
lin=lambda c:[(x/12.92 if x<=.04045 else ((x+.055)/1.055)**2.4) for x in c]; M={}
class N:                                         # klein hulpje voor shadernodes
    def __init__(s,m): s.t=m.node_tree; s.b=s.t.nodes['Principled BSDF']; s.pos=s.t.nodes.new('ShaderNodeNewGeometry')
    def n(s,ty,inp={},**kw):
        q=s.t.nodes.new(ty)
        for k,v in kw.items(): setattr(q,k,v)
        for k,v in inp.items():
            if hasattr(v,'links'): s.t.links.new(v,q.inputs[k])
            else: q.inputs[k].default_value=v
        return q
    def ruis(s,sch,det=8,ruw=.6,vec=None): return s.n('ShaderNodeTexNoise',{'Vector':vec or s.pos.outputs['Position'],'Scale':sch,'Detail':det,'Roughness':ruw}).outputs[0]
    def rek(s,x,a,b,c,d): return s.n('ShaderNodeMapRange',{0:x,1:a,2:b,3:c,4:d}).outputs[0]
    def maal(s,x,y): return s.n('ShaderNodeMath',{0:x,1:y},operation='MULTIPLY').outputs[0]
    def plus(s,x,y): return s.n('ShaderNodeMath',{0:x,1:y},operation='ADD').outputs[0]
    def hsv(s,col,h=.5,sat=1.,v=1.): return s.n('ShaderNodeHueSaturation',{'Color':col,'Hue':h,'Saturation':sat,'Value':v}).outputs[0]
    def meng(s,f,a,b): q=s.n('ShaderNodeMix',data_type='RGBA'); s.zet(q.inputs[0],f); s.zet(q.inputs[6],a); s.zet(q.inputs[7],b); return q.outputs[2]
    def zet(s,i,v):
        if hasattr(v,'links'): s.t.links.new(v,i)
        else: i.default_value=v
    def bult(s,h,st,d=.01): q=s.n('ShaderNodeBump',{'Height':h,'Strength':st,'Distance':d}); s.t.links.new(q.outputs[0],s.b.inputs['Normal'])
rgba=lambda k:(*lin(K[k]),1)
def mat(k):
    if k in M: return M[k]
    m=bpy.data.materials.new(k); m.use_nodes=True; q=N(m); b=q.b; b.inputs['Base Color'].default_value=rgba(k); isl=q.pos.outputs['Random Per Island']; z=q.n('ShaderNodeSeparateXYZ',{0:q.pos.outputs['Position']}).outputs[2]
    b.inputs['Metallic'].default_value={'goud':1.,'staal':.75,'zink':.35,'zinkdonker':.35,'brons':.6}.get(k,0)
    b.inputs['Roughness'].default_value={'goud':.24,'water':.04,'waterstraal':.05,'ijzergroen':.38,'kikker':.35,'dakleer':.6,'glas':.06,'glaslicht':.05,'lood':.42,'loodwit':.45,'zwart':.35,'koper':.5,'staal':.42,'luikrood':.45,'deurgroen':.4,'deurblauw':.45,'wit':.5,'ijzer':.45,'zuilsteen':.6,'hardsteen':.65,'zink':.5,'zinkdonker':.5,'staaldonker':.5,'groenhout':.5,'deurbruin':.45}.get(k,.85)
    vlek=q.rek(q.ruis(.33,12,.68),.3,.7,.74,1.14); fijn=q.rek(q.ruis(14,5,.7),.3,.7,.88,1.10)
    if (k[-1].isdigit() and k.startswith(('kerk','geel','rood','zwt'))):            # per steen een eigen tint
        r1=q.maal(isl,1.); r2=q.n('ShaderNodeMath',{0:q.maal(isl,57.31)},operation='FRACT').outputs[0]; r3=q.n('ShaderNodeMath',{0:q.maal(isl,913.7)},operation='FRACT').outputs[0]; bk=True
        v=q.maal(q.maal(q.rek(r1,0,1,.66 if bk and k[0] in 'k' else .84,1.30 if bk and k[0] in 'k' else 1.12),vlek),fijn); vocht=q.rek(q.plus(z,q.rek(q.ruis(.8,6),.3,.7,-.7,.7)),0,1.7,.74,1.); v=q.maal(v,vocht)
        c=q.hsv(rgba(k),q.rek(r2,0,1,.484 if bk else .494,.514 if bk else .506),q.rek(r3,0,1,.72,1.18),v); q.zet(b.inputs['Base Color'],c); q.bult(q.ruis(38 if bk else 22,6,.7),.5,.006)
    elif (k.startswith(('lei','pan')) and not k.startswith('leer')):
        r1=isl; v=q.maal(q.rek(r1,0,1,.84,1.14),vlek); mos=q.rek(q.ruis(.9,10,.7),.60,.76,0,.5); c=q.hsv(rgba(k),.5,1.,v); q.zet(b.inputs['Base Color'],q.meng(mos,c,(*lin([.33,.33,.26]),1))); q.zet(b.inputs['Roughness'],q.rek(isl,0,1,.42,.68)) if k.startswith('lei') else None; q.bult(q.ruis(30,5),.35,.004)
    elif k.startswith('tegel') and k!='tegel':
        q.zet(b.inputs['Base Color'],q.hsv(rgba(k),.5,.9,q.maal(q.rek(isl,0,1,.8,1.15),fijn))); b.inputs['Roughness'].default_value=.45
    elif k in('klinker','keien','waaier','bestrating','grond'):                                           # gebakken klinkers en keien
        L,H_,sch=(.21,.052,1.) if k in('klinker','keien','waaier','grond') else (.32,.16,1.); vec=q.n('ShaderNodeVectorRotate',{'Vector':q.pos.outputs['Position'],'Angle':0. if k!='keien' else .32},rotation_type='Z_AXIS').outputs[0]
        t=q.n('ShaderNodeTexBrick',{'Vector':vec,'Color1':(.0,.0,.0,1),'Color2':(1,1,1,1),'Mortar':(.5,.5,.5,1),'Scale':sch,'Mortar Size':.0045,'Mortar Smooth':.3,'Bias':0.,'Brick Width':L,'Row Height':H_*(1.9 if k!='bestrating' else 1)})
        if k=='waaier':                          # segmentbogen van 1,6 m: rijhoogte volgt een cirkelboog
            S_=q.n('ShaderNodeSeparateXYZ',{0:q.pos.outputs['Position']}); W=lambda op,x,y=0.: q.n('ShaderNodeMath',{0:x,1:y},operation=op).outputs[0]
            fx=W('SUBTRACT',W('FRACT',W('DIVIDE',S_.outputs[0],1.6)),.5); yy=W('SUBTRACT',S_.outputs[1],W('MULTIPLY',W('SQRT',W('SUBTRACT',.52,W('MULTIPLY',fx,fx))),1.6)); xx=W('MULTIPLY',W('ARCSINE',W('MULTIPLY',fx,1.38)),1.6)
            cv=q.n('ShaderNodeCombineXYZ',{0:W('ADD',xx,W('MULTIPLY',W('FLOOR',W('DIVIDE',S_.outputs[0],1.6)),7.3)),1:yy,2:0.}).outputs[0]; q.t.links.new(cv,t.inputs['Vector']); t.inputs['Brick Width'].default_value=.12; t.inputs['Row Height'].default_value=.105; t.inputs['Mortar Size'].default_value=.007
        bw=q.n('ShaderNodeSeparateColor',{0:t.outputs[0]}).outputs[0]; v=q.maal(q.maal(q.rek(bw,0,1,.62,1.32),vlek),fijn); c=q.hsv(rgba(k),q.rek(bw,0,1,.485,.512),q.rek(bw,0,1,1.15,.75),v); q.zet(b.inputs['Base Color'],q.meng(t.outputs[1],c,(*lin([.30,.275,.23]),1))); q.zet(b.inputs['Roughness'],q.rek(bw,0,1,.6,.85))
        q.bult(q.plus(q.maal(t.outputs[1],-1.),q.maal(q.ruis(25,5),.5)),.7,.012)
    elif k in('glas','glaslicht'):                                                                # iets bollende ruitjes die de lucht spiegelen
        b.inputs['Specular IOR Level'].default_value=.9; v=q.n('ShaderNodeTexVoronoi',{'Vector':q.pos.outputs['Position'],'Scale':7.}); q.zet(b.inputs['Base Color'],q.hsv(rgba(k),.5,1.,q.rek(q.n('ShaderNodeSeparateColor',{0:v.outputs[1]}).outputs[0],0,1,.55 if k=='glas' else .85,1.5 if k=='glas' else 1.12))); q.bult(q.ruis(5.5,2),.12,.02); b.inputs['Coat Weight'].default_value=.6; b.inputs['Coat Roughness'].default_value=.03
    elif k=='gras':
        c=q.meng(q.rek(q.ruis(.5,8),.35,.65,0,1),rgba(k),(*lin([.29,.36,.13]),1)); q.zet(b.inputs['Base Color'],q.hsv(c,.5,1.,q.rek(q.ruis(60,3,.8),.3,.7,.6,1.35))); q.bult(q.ruis(90,3,.8),1.,.03)
    elif k=='waterstraal': b.inputs['Transmission Weight'].default_value=.85; b.inputs['IOR'].default_value=1.33; b.inputs['Alpha'].default_value=.75
    elif k=='aarde': q.zet(b.inputs['Base Color'],q.hsv(rgba(k),.5,1.,q.rek(q.ruis(3.,8),.3,.7,.6,1.3))); q.bult(q.ruis(20,6),1.,.05)
    elif k=='water': b.inputs['Specular IOR Level'].default_value=.8; q.bult(q.ruis(3.,4),.12,.02)
    elif k in('gevelb','gevelr'):                                                                             # buurpanden: tint per pand
        oi=q.n('ShaderNodeAttribute',attribute_name='pand').outputs[2]; muur=q.hsv(rgba(k),q.rek(oi,0,1,.488,.525),q.rek(q.n('ShaderNodeMath',{0:q.maal(oi,37.7)},operation='FRACT').outputs[0],0,1,.15,1.2),q.maal(vlek,q.rek(q.n('ShaderNodeMath',{0:q.maal(oi,91.3)},operation='FRACT').outputs[0],0,1,.6,1.35)))
        if k=='gevelr':                          # baksteen: het pand ten noorden van de binnenplaats
            sp_=q.n('ShaderNodeSeparateXYZ',{0:q.pos.outputs['Position']}); bv=q.n('ShaderNodeCombineXYZ',{0:q.plus(sp_.outputs[0],sp_.outputs[1]),1:sp_.outputs[2],2:0.}).outputs[0]; tb=q.n('ShaderNodeTexBrick',{'Vector':bv,'Color1':(*lin([.44,.29,.22]),1),'Color2':(*lin([.33,.21,.165]),1),'Mortar':(*lin([.45,.41,.36]),1),'Scale':1.,'Mortar Size':.005,'Brick Width':.22,'Row Height':.068}); muur=q.hsv(tb.outputs[0],.5,1.,vlek)
        W=lambda op,x,y=0.: q.n('ShaderNodeMath',{0:x,1:y},operation=op).outputs[0]; tv=q.n('ShaderNodeVectorMath',{0:q.pos.outputs['Normal'],1:(0,0,1)},operation='CROSS_PRODUCT').outputs[0]; u=q.n('ShaderNodeVectorMath',{0:q.pos.outputs['Position'],1:tv},operation='DOT_PRODUCT').outputs[1]
        fu=W('ABSOLUTE',W('SUBTRACT',W('FRACT',W('ADD',W('DIVIDE',u,2.35),W('MULTIPLY',oi,9.7))),.5)); fz=W('ABSOLUTE',W('SUBTRACT',W('FRACT',W('DIVIDE',W('ADD',z,W('MULTIPLY',oi,.8)),3.15)),.56)); XY=q.n('ShaderNodeSeparateXYZ',{0:q.pos.outputs['Position']}); steeg=W('MULTIPLY',W('MULTIPLY',W('GREATER_THAN',XY.outputs[0],900.),W('LESS_THAN',XY.outputs[0],8.3)),W('MULTIPLY',W('GREATER_THAN',XY.outputs[1],-21.7),W('LESS_THAN',XY.outputs[1],1.))); laag=W('MULTIPLY',W('LESS_THAN',z,9.2),W('SUBTRACT',1.,steeg))
        ruit=W('MULTIPLY',W('MULTIPLY',W('LESS_THAN',fu,.20),W('LESS_THAN',fz,.255)),laag); koz=W('MULTIPLY',W('MULTIPLY',W('LESS_THAN',fu,.232),W('LESS_THAN',fz,.28)),laag); stijl=W('ADD',W('LESS_THAN',fu,.012),W('LESS_THAN',W('ABSOLUTE',W('SUBTRACT',fz,.10)),.010)); glas=W('MULTIPLY',ruit,W('LESS_THAN',stijl,.5))
        q.zet(b.inputs['Base Color'],q.meng(glas,q.meng(koz,muur,(*lin([.86,.85,.80]),1)),(*lin([.12,.14,.15]),1))); q.zet(b.inputs['Roughness'],q.rek(glas,0,1,.85,.08))
    elif k in('dakrood','dakplat'):
        oi=q.n('ShaderNodeAttribute',attribute_name='pand').outputs[2]; q.zet(b.inputs['Base Color'],q.hsv(rgba(k),.5,q.rek(q.n('ShaderNodeMath',{0:q.maal(oi,13.7)},operation='FRACT').outputs[0],0,1,.35,1.1),q.maal(vlek,q.rek(oi,0,1,.7,1.15)))); w=q.n('ShaderNodeTexWave',{'Vector':q.pos.outputs['Position'],'Scale':1.2},bands_direction='Z'); q.bult(w.outputs[1],.5,.05)
    elif k.startswith(('blad','gras0','gras1','gras2','gras3')) or k in('haagblad','olijfgroen','perk','steel','herfst','olijf'):
        q.zet(b.inputs['Base Color'],q.hsv(rgba(k),q.rek(isl,0,1,.48,.52),1.,q.rek(isl,0,1,.6,1.4))); b.inputs['Roughness'].default_value=.55; b.inputs['Transmission Weight'].default_value=.0; b.inputs['Subsurface Weight'].default_value=.0
    elif k in('trottoir','fietspad','asfalt','staaldonker','beschot','zink','zinkdonker','gwit','gbeige','cement','blind','leer','leer0','leer1','leer2','trede','hardbruin','gevelw','creme','plint','zandsteen','lijst','voeg','bruin','grijssteen','beeldsteen','koper','bronsgroen','tuinsteen','bakvoeg','hardsteen','zuilsteen','steendonker','pleister','zinkx','lood','loodwit','rbakmuur'):
        reg=q.rek(q.n('ShaderNodeTexNoise',{'Vector':q.n('ShaderNodeVectorMath',{0:q.pos.outputs['Position'],1:(2.2,2.2,.25)},operation='MULTIPLY').outputs[0],'Scale':1.6,'Detail':8,'Roughness':.65}).outputs[0],.35,.72,1.05,.72 if k not in('pleister','gwit','gbeige') else .93)   # lekstrepen
        q.zet(b.inputs['Base Color'],q.hsv(rgba(k),.5,1.,q.maal(q.maal(vlek if k not in('pleister','gwit','gbeige') else 1.,fijn),reg))); q.bult(q.ruis(26,6,.7),.3,.005)
        if k in('lood','loodwit'): b.inputs['Metallic'].default_value=.25
    if k=='led' : b.inputs['Emission Color'].default_value=(.12,.3,1,1); b.inputs['Emission Strength'].default_value=60. if A.camera=='nacht' else .3
    M[k]=m; return m
def obj(naam,v,f,k,mats=None,attr=None):
    me=bpy.data.meshes.new(naam); me.vertices.add(len(v)); me.vertices.foreach_set('co',np.asarray(v,np.float32).ravel()); me.loops.add(f.size); me.loops.foreach_set('vertex_index',f.ravel().astype(np.int32)); me.polygons.add(len(f)); me.polygons.foreach_set('loop_start',np.arange(0,f.size,f.shape[1])); me.update(); me.validate(); me.shade_flat(); me.materials.append(mat(k))
    if attr is not None: at=me.attributes.new('pand','FLOAT','FACE'); at.data.foreach_set('value',np.asarray(attr,np.float32))
    for m in (mats if mats is not None else [np.eye(4)]): o=bpy.data.objects.new(naam,me); o.matrix_world=Matrix(np.asarray(m).tolist()); sc.collection.objects.link(o)
    return me
GAZON=(@GAZON@,1300,.045,.15,.0032); MIDDEN=(0.,0.)      # straal, sprieten per tegel, laagste en hoogste spriet, halve breedte (m)
Z=np.load(R+'/renders/scene.npz'); GLAD=('Erf','rond','glad')      # onderdelen met zo'n woord in de naam worden vloeiend getekend
for i,(naam,k) in enumerate(json.loads(str(Z['meta']))):
    v,f=Z['v%d'%i]/1000,Z['f%d'%i]
    if not len(f): continue
    if k[-1].isdigit() or any(w in naam for w in GLAD): u,inv=np.unique(np.round(v,4),axis=0,return_inverse=True); f=inv.reshape(-1)[f]; v=u      # losse stenen als eilandjes
    mm=[]
    for m in Z['m%d'%i]: m=m.copy(); m[:3,3]/=1000; mm.append(m)
    me=obj(naam,v,f,k,mm)
    if any(r in naam for r in GLAD) and not k[-1].isdigit(): me.shade_auto_smooth(angle=.7) if hasattr(me,'shade_auto_smooth') else (me.shade_smooth(),me.set_sharp_from_angle(angle=.6))
def vlakje(n,p,k): obj(n,np.array(p,float),np.arange(len(p)).reshape(-1,4),k)
vlakje('ver',[(-900,-900,-.6),(900,-900,-.6),(900,900,-.6),(-900,900,-.6)],'gras')      # grond rondom; bij een plein: 'bestrating' of 'klinker'
def strook(az,b,r0,r1,z,k,o=(0,0)):
    t=math.radians(az); d=(math.sin(t),math.cos(t)); n=(d[1],-d[0]); vlakje('weg',[(o[0]+d[0]*r+n[0]*w,o[1]+d[1]*r+n[1]*w,z) for r,w in((r0,-b),(r0,b),(r1,b),(r1,-b))],k)
# strook(richting vanaf noord, halve breedte, van, tot, z, kleur, beginpunt): een weg, bv. strook(141,4.,-90,140,-.05,'klinker',(-20,-26))
# ---------------------------------------------------------------- aankleding
def rot(t,s=1.,x=0,y=0,z=0): c,q=math.cos(t)*s,math.sin(t)*s; return np.array([[c,-q,0,x],[q,c,0,y],[0,0,s,z],[0,0,0,1.]])
def blaadjes(C,n,maat):                          # n blaadjes (vierhoeken) rond middelpunten C (x,y,z,straal)
    C=np.asarray(C); w=C[:,3]**2; i=rng.choice(len(C),n,p=w/w.sum()); d=rng.normal(size=(n,3)); d/=np.linalg.norm(d,axis=1)[:,None]; p=C[i,:3]+d*(C[i,3]*rng.uniform(.55,1.05,n)**.6)[:,None]
    a=rng.normal(size=(n,3)); a/=np.linalg.norm(a,axis=1)[:,None]; b=np.cross(a,d+rng.normal(size=(n,3))*.5); b/=np.linalg.norm(b,axis=1)[:,None]; s=(maat*rng.uniform(.6,1.3,n))[:,None]; q=np.stack([p-a*s,p-b*s*.55,p+a*s,p+b*s*.55],1); return q.reshape(-1,3),np.arange(4*n).reshape(-1,4)
def tak(a,b,r0,r1,n=7):
    a,b=np.array(a,float),np.array(b,float); d=(b-a)/np.linalg.norm(b-a); u=np.cross(d,[.3,.9,.1]); u/=np.linalg.norm(u); w=np.cross(d,u); t=np.arange(n)*2*math.pi/n; e=np.outer(np.cos(t),u)+np.outer(np.sin(t),w); v=np.r_[a+e*r0,b+e*r1]; return v,np.array([[i,(i+1)%n,n+(i+1)%n,n+i] for i in range(n)])
def samen(l):
    v=[];f=[];o=0
    for a,b in l: v.append(a); f.append(b+o); o+=len(a)
    return np.concatenate(v),np.concatenate(f)
def boom(naam,h,kroon,mats,k='blad',n=26000,bm=.16):
    st=[tak((0,0,0),(0,0,h*.38),.017*h,.013*h,14)]; C=[]
    for i in range(13):
        t=i*2.4+rng.uniform(-.3,.3); el=rng.uniform(.25,1.35); L=kroon*rng.uniform(.55,.8); e=np.array([L*math.cos(t)*math.cos(el),L*math.sin(t)*math.cos(el),h*.62+L*math.sin(el)*.72]); m=np.array([0,0,h*.36])*.45+e*.55; st+=[tak((0,0,h*.33),m,.012*h,.007*h),tak(m,e,.007*h,.002*h)]; C+=[(*e,kroon*.42),(*m,kroon*.30)]
    v,f=samen(st); obj(naam+' stam',v,f,'stam',mats); v,f=blaadjes(C,n,bm); obj(naam+' blad',v,f,k,mats)
def haagje(x0,y0,x1,y1,b,h,k,n,maat,z=0):
    L=math.hypot(x1-x0,y1-y0); m=int(L*n); t=rng.random(m); u=rng.uniform(-b/2,b/2,m); w=rng.uniform(.0,h,m); kant=rng.integers(0,3,m); u=np.where(kant==0,b/2,np.where(kant==1,-b/2,u)); w=np.where(kant==2,h,w); dx,dy=(x1-x0)/L,(y1-y0)/L; p=np.c_[x0+(x1-x0)*t-dy*u,y0+(y1-y0)*t+dx*u,z+w]+rng.normal(size=(m,3))*.02
    a=rng.normal(size=(m,3)); a/=np.linalg.norm(a,axis=1)[:,None]; c=np.cross(a,rng.normal(size=(m,3))); c/=np.linalg.norm(c,axis=1)[:,None]; s=(maat*rng.uniform(.6,1.3,m))[:,None]; q=np.stack([p-a*s,p-c*s*.5,p+a*s,p+c*s*.5],1); obj('haag',q.reshape(-1,3),np.arange(4*m).reshape(-1,4),k)
if not A.kaal:
    B=np.load(R+'/scripts/lokaal/buurt.npz'); t,kk,ii=B['t'],B['k'],B['i']; tint=rng.random(int(ii.max())+1); kk=np.where((kk==0)&(ii%2==1),3,kk); t=t.copy(); g=t[...,2]; lo=np.full(int(ii.max())+1,99.); np.minimum.at(lo,ii,g.min(1)); t[...,2]=np.where(g<lo[ii][:,None]+.4,-1.,g)
    for j,k in enumerate(('gevelb','dakrood','dakplat','gevelr')):
        q=t[kk==j]; obj('buurt '+k,q.reshape(-1,3),np.arange(len(q)*3).reshape(-1,3),k,attr=tint[ii[kk==j]])
    W_=np.load(R+'/scripts/lokaal/bomen.npy'); W_=W_[np.linalg.norm(W_[:,:2]-np.array(pos[:2]),axis=1)>W_[:,2]*.3+1.5]      # bomen uit de laserhoogte
    for j,k in enumerate(('blad','blad2','olijf')): boom('boom %d'%j,10.,3.1,[rot(i*1.7+j,b[2]/10.,b[0],b[1],b[3]-.1) for i,b in enumerate(W_[j::3])],k,30000,.115)
    # gras zoals bij Villa Meilust: echte sprieten in tegels, die met de helling meelopen; alleen waar gras de bovenste laag is
    from mathutils.bvhtree import BVHTree
    VV=[];FF=[];GR=[];n_=0
    def erbij(v,f,g):
        global n_
        f=np.asarray(f); f=np.concatenate([f[:,[0,1,2]],f[:,[0,2,3]]]) if f.shape[1]==4 else f; VV.append(np.asarray(v,float)); FF.append(f+n_); GR.append(np.full(len(f),g)); n_+=len(v)
    for i,(naam,k) in enumerate(json.loads(str(Z['meta']))):
        if naam.startswith(('Begroeiing','Haag','Hek','Bloem','Vlag','Straal')) or len(Z['m%d'%i])>60 or not len(Z['f%d'%i]): continue
        for m in Z['m%d'%i]: erbij(Z['v%d'%i]/1000@m[:3,:3].T+m[:3,3]/1000,Z['f%d'%i],k=='gras')
    for o_ in [o_ for o_ in bpy.data.objects if o_.name.split('.')[0] in('ver','weg') or o_.name.startswith('buurt')]:
        me=o_.data; v=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',v); f=np.empty(len(me.loops),np.int32); me.loops.foreach_get('vertex_index',f); erbij(v.reshape(-1,3),f.reshape(len(me.polygons),-1),o_.name.startswith('ver'))
    GR=np.concatenate(GR); BV=BVHTree.FromPolygons(np.concatenate(VV).tolist(),np.concatenate(FF).tolist())
    zicht=np.array(doel,float)-np.array(pos,float); zicht=zicht[:2]/np.linalg.norm(zicht[:2])
    def raak(x_,y_): h_=BV.ray_cast(Vector((x_,y_,60.)),Vector((0,0,-1))); return (h_[0].z,h_[1]) if h_[0] is not None and GR[h_[2]] and abs(h_[1].z)>.22 else None
    def spriet(n,b_,h0,h1,w):
        p=np.c_[rng.uniform(-b_/2,b_/2,(n,2)),np.zeros(n)]; t=rng.uniform(0,6.28,n); d=np.c_[np.cos(t),np.sin(t),np.zeros(n)]; u=np.c_[-np.sin(t),np.cos(t),np.zeros(n)]*(w*rng.uniform(.7,1.3,n))[:,None]; H_=rng.uniform(h0,h1,n)[:,None]; ne=rng.uniform(.1,.75,n)[:,None]*H_; q=np.array([0,0,1.]); m=p+q*H_*.6+d*ne*.35; e=p+q*H_+d*ne
        v=np.stack([p-u,p+u,m+u*.8,m-u*.8,e],1).reshape(-1,3); i=np.arange(n)[:,None]*5; f=np.concatenate([i+[0,1,2],i+[0,2,3],i+[3,2,4]]); return v,f
    K.update(gras0=[.27,.36,.13],gras1=[.33,.41,.16],gras2=[.22,.31,.11],gras3=[.44,.44,.22],madelief=[.93,.92,.88]); O2=np.array(MIDDEN,float); HM={}
    def hoek_(x_,y_):
        s_=(round(x_*16),round(y_*16))
        if s_ not in HM: HM[s_]=raak(x_,y_)
        return HM[s_]
    def tegels(st,r_min,r_max,r_cam):
        x_,y_=np.meshgrid(np.arange(-round(r_max/st)*st,r_max+.01,st),np.arange(-round(r_max/st)*st,r_max+.01,st)); x_=x_.ravel()+O2[0]; y_=y_.ravel()+O2[1]; r_=np.hypot(x_-O2[0],y_-O2[1]); dx_,dy_=x_-pos[0],y_-pos[1]; c_=np.hypot(dx_,dy_); vz=(dx_*zicht[0]+dy_*zicht[1])/np.maximum(c_,.1); ok=(r_>=r_min)&(r_<r_max)&(c_<r_cam)&((vz>.35)|(c_<4)|(pos[2]>8)); vol=[];rand=[]
        for a,b in zip(x_[ok],y_[ok]):
            m=hoek_(a,b); q=[hoek_(a+i_*st/2,b+j_*st/2) for i_ in(-1,1) for j_ in(-1,1)]
            if m and all(q) and max(abs(t[0]-(m[0]-(m[1].x*i_+m[1].y*j_)*st/2/m[1].z)) for t,(i_,j_) in zip(q,[(i_,j_) for i_ in(-1,1) for j_ in(-1,1)]))<.10*max(st,.6): vol.append((a,b,m))
            elif m or any(q): rand.append((a,b))
        return vol,rand
    def zet_(naam,T_,st,n,h0,h1,w):
        for j_ in range(3):
            ms=[]
            for a,b,(z_,no_) in T_[j_::3]: s_=np.eye(4); s_[2,0]=-no_.x/no_.z; s_[2,1]=-no_.y/no_.z; s_[:3,3]=(a,b,z_-.004); ms.append(s_@rot(math.pi/2*rng.integers(0,4)))
            if ms: [obj('gras',*spriet(max(3,int(n*fr)),st*1.12,h0,h1*hf,w),k_,ms) for k_,fr,hf in(('gras0',.5,1.),('gras1',.28,1.1),('gras2',.17,.9),('gras3',.05,1.25))]
        print('gras',naam,len(T_))
    vol,rand=tegels(.5,0,GAZON[0],60); zet_('tegels',vol,.5,*GAZON[1:]); kl=[]
    for a,b in rand:
        for i_ in range(4):
            for j_ in range(4):
                x_,y_=a-.1875+i_*.125,b-.1875+j_*.125; m=hoek_(x_,y_)
                if m and sum(bool(hoek_(x_+p_*.0625,y_+q_*.0625)) for p_ in(-1,1) for q_ in(-1,1))>1: kl.append((x_,y_,m))
    zet_('rand',kl,.125,GAZON[1]//16,*GAZON[2:]); far,rf=tegels(1.6,max(0,GAZON[0]-1.),*((95,125) if pos[2]>12 else (70,62))); zet_('ver',far,1.6,5200,.06,.17,.0045); kf=[(x_,y_,m) for a,b in rf if math.hypot(a-O2[0],b-O2[1])<GAZON[0]*1.6 for i_ in(-1,0,1) for j_ in(-1,0,1) for x_,y_ in[(a+i_*.5333,b+j_*.5333)] for m in[hoek_(x_,y_)] if m and sum(bool(hoek_(x_+p_*.25,y_+q_*.25)) for p_ in(-1,1) for q_ in(-1,1))>2]; zet_('ver rand',kf,.5333,580,.06,.17,.0045)
    q=[(a+rng.uniform(-.2,.2),b+rng.uniform(-.2,.2)) for a,b,_ in vol if rng.random()<.35 for _ in range(3)]; t_=np.arange(8)*math.pi/4; v=np.r_[np.c_[np.cos(t_)*.011,np.sin(t_)*.011,np.full(8,GAZON[3])],[[0,0,GAZON[3]+.004]]]; mm=[]
    for x_,y_ in q:
        m=raak(x_,y_)
        if m: mm.append(rot(rng.uniform(0,6),rng.uniform(.8,1.3),x_,y_,m[0]))
    if mm: obj('madelief',v,np.array([[i,(i+1)%8,8] for i in range(8)]),'madelief',mm)
# ---------------------------------------------------------------- lucht: Nishita, met wolken in beeld
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; nt=w.node_tree; bg=nt.nodes['Background']; s=nt.nodes.new('ShaderNodeTexSky')
s.sky_type='NISHITA'; s.sun_elevation=math.radians(A.zon[1]); s.sun_rotation=math.radians(A.zon[0]); s.sun_size=math.radians(.9); s.sun_intensity=.75; s.air_density=1.; s.dust_density=1.2   # kompasrichting: 0=N, 90=O
nw=lambda ty,**kw:[setattr(q,k,v) for q in[nt.nodes.new(ty)] for k,v in kw.items()] and q if False else nt.nodes.new(ty)
tc=nw('ShaderNodeTexCoord'); sep=nw('ShaderNodeSeparateXYZ'); nt.links.new(tc.outputs['Generated'],sep.inputs[0]); dz=nw('ShaderNodeMath'); dz.operation='MAXIMUM'; dz.inputs[1].default_value=.06; nt.links.new(sep.outputs[2],dz.inputs[0]); dv=nw('ShaderNodeVectorMath'); dv.operation='DIVIDE'; cb=nw('ShaderNodeCombineXYZ'); [nt.links.new(dz.outputs[0],cb.inputs[i]) for i in range(3)]; nt.links.new(tc.outputs['Generated'],dv.inputs[0]); nt.links.new(cb.outputs[0],dv.inputs[1])
no=nw('ShaderNodeTexNoise'); no.inputs['Scale'].default_value=.62; no.inputs['Detail'].default_value=11; no.inputs['Roughness'].default_value=.58; no.inputs['Distortion'].default_value=.35; nt.links.new(dv.outputs[0],no.inputs['Vector']); mr=nw('ShaderNodeMapRange'); [setattr(mr.inputs[i],'default_value',v) for i,v in((1,.50),(2,.74),(3,0),(4,.85))]; nt.links.new(no.outputs[0],mr.inputs[0])
mx=nw('ShaderNodeMix'); mx.data_type='RGBA'; nt.links.new(mr.outputs[0],mx.inputs[0]); nt.links.new(s.outputs[0],mx.inputs[6]); mx.inputs[7].default_value=(7.2,7.5,8.0,1); lp=nw('ShaderNodeLightPath'); m2=nw('ShaderNodeMix'); m2.data_type='RGBA'; nt.links.new(lp.outputs['Is Diffuse Ray'],m2.inputs[0]); nt.links.new(mx.outputs[2],m2.inputs[6]); nt.links.new(s.outputs[0],m2.inputs[7])
nt.links.new(m2.outputs[2],bg.inputs[0]); bg.inputs[1].default_value=.13
c=bpy.data.cameras.new('c'); o=bpy.data.objects.new('c',c); sc.collection.objects.link(o); sc.camera=o; o.location=pos; o.rotation_euler=(Vector(doel)-Vector(pos)).to_track_quat('-Z','Y').to_euler(); c.sensor_fit='VERTICAL'; c.angle=math.radians(hoek); c.shift_y=A.schuif; c.clip_end=2000
x,y=map(int,A.formaat.split('x')); sc.render.resolution_x=x; sc.render.resolution_y=y; sc.render.engine='CYCLES'; sc.cycles.samples=A.samples; sc.cycles.use_denoising=True; sc.cycles.max_bounces=6; sc.cycles.transparent_max_bounces=12; sc.view_settings.view_transform='AgX'; sc.view_settings.look='AgX - Medium High Contrast'; sc.view_settings.exposure=A.licht; sc.render.filepath=A.uit or R+'/renders/%s.png'%A.camera; bpy.ops.render.render(write_still=True)
