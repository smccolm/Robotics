"""Tessellate once, instance the same triangles in Cycles, the inspector and the drive scene."""
import math, struct, io, json
import numpy as np
import cadquery as cq
from mechanical import *
from functools import lru_cache
from scipy.spatial.transform import Rotation

palette={
'purple':('8036ae',0,.42),
'optic':('122535',.51,.095),'glass':('224a6b',.41,.099),
'onyx':('212930',.03,.37),'rubber':('22242a',0,.61),'black':('101319',.03,.34),
'case':('303942',.13,.33),'steel':('a6b0bb',.85,.26),'zinc':('cad2d7',.7,.25),
'brass':('d89b48',.78,.27),'gold':('efb854',.71,.23),'dark':('4c5864',.9,.26),
'white':('eee9de',0,.39),'cell':('eff2f4',.22,.23),'cap':('2b5ca7',.3,.32),
'mask':('126652',.18,.34),'pico':('1c885c',.16,.37),'trace':('3b9273',.25,.32),
'FR4':('95a06e',.12,.5),'ceramic':('b59875',.22,.38),'led':('79ff80',.08,.18),
'copper':('d77741',.72,.3),'orange':('e46c25',.04,.32),
'brown':('85482a',.08,.45),'red':('cb3927',.01,.42),'blue':('3271b5',.02,.38),'yellow':('f0be45',.04,.4),
'green':('198a69',.03,.39),'wire':('22242a',.02,.42),'ivory':('dfddcd',.04,.42)}
parts=[]; meshes={}; blob=io.BytesIO()
I=np.eye(3)
def rot(axis,degrees):return Rotation.from_euler(axis,degrees,degrees=True).as_matrix()
X=rot('y',90);Y=rot('x',-90)
def pack(key,triangles):
    if key in meshes:return
    a=np.asarray(triangles,dtype='<f4').reshape((-1,3,3))
    a=a[np.linalg.norm(np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0]),axis=1)>1e-9]
    meshes[key]=[blob.tell(),int(a.size),a.min(axis=(0,1)).tolist(),a.max(axis=(0,1)).tolist()]
    blob.write(a.tobytes())
def tri(shape,tol=.032,angular=.18):
    v,t=shape.tessellate(tol,angular)
    return np.array([p.toTuple() for p in v])[t]
def shape(key,func):
    if key not in meshes:
        part=func()
        sz=part.BoundingBox().DiagonalLength
        pack(key,tri(part, .025,.44 if sz<12 else .28 if sz<36 else .145))
    return key
def put(name,mesh,mat,p=(0,0,0),R=I,group='frame',node='fixed',**kw):
    parts.append(dict(name=name,mesh=mesh,mat=mat,p=list(p),rot=np.array(R).reshape(9).round(8).tolist(),
                      group=group,node=node,**kw))
def box(name,mat,p,s,r=0,R=I,**kw):
    def make():
        b=cq.Workplane().box(*s)
        if r:b=b.edges().fillet(r)
        return b.val()
    put(name,shape('box'+str((*s,r)),make),mat,p,R,**kw)
def cyl(name,mat,p,r,h,R=I,bore=0,bevel=0,**kw):
    def make():
        v=cq.Workplane('XY').circle(r)
        if bore:v=v.circle(bore)
        v=v.extrude(h).translate((0,0,-h/2))
        return (v.edges('%Circle').fillet(bevel) if bevel else v).val()
    put(name,shape('round'+str((r,h,bore,bevel)),make),mat,p,R,**kw)
def poly(name,mat,p,af,h,R=I,bore=0,**kw):
    def make():
        v=hexhole(0,0,-h/2,af,h)
        if bore:v=v.cut(hole(0,0,-h,bore,2*h))
        return cq.Workplane(obj=v).edges('not |Z').chamfer(.145).val()
    put(name,shape('hex'+str((af,h,bore)),make),mat,p,R,**kw)
def screw(p,length,group,node,up=1):
    # Under-head plane, +1 means inserted from the top.
    x,y,z=p
    opts=dict(group=group,node=node)
    def head():
        v=cq.Workplane().circle(2.75).extrude(3).edges('>Z').fillet(.22).val()
        return v.cut(hexhole(0,0,1.45,2.5,2))
    put('M3 × %d socket'%length,shape('cap3',head),'steel',p,I if up>0 else rot('x',180),**opts)
    put('M3 shank',threads(3,.5,length),'steel',p,I if up>0 else rot('x',180),**opts)
    cyl('Recess','dark',(x,y,z+up*1.47),1.21,.02,**opts)
def nut(p,group='frame'):
    poly('4708 lock seat','zinc',p,5.5,2.39,bore=1.51,group=group)
def buildframe():
    for code in ['E01','E02','E03','E04']:
        shape(code,lambda:cq.importers.importStep(str(CAD/(code+'.step'))).val())
    put('E01 · chassis','E01','onyx')
    put('E02 · pivot gate','E02','onyx',group='power',node='door')
    screw((23.15,-49.9,21.6),10,'power','pivot')
    nut((23.15,-49.9,12.905),'power')
    for x,y in MOUNTS:
        nut((x,y,57.92),'control')
        screw((x,y,CONFIG['boardZ']+1.6),10,'control','boardScrew')

def motor():
    # Stock CAD uses a single solid. Assign finishes per face region without modifying its surface.
    cache=CACHE/'pololu3.npz'
    if not cache.exists():
        # Classify entire CAD faces to avoid triangular paint patches at seams.
        finish={}
        for face in supplier('motor').Faces():
            x,y,z=face.Center().toTuple()
            b=face.BoundingBox()
            mat=('steel' if x>27.501 else 'brass' if x>18.54 else 'zinc' if x>4.53 or b.xmax>12
                 else 'white' if b.ymin>4.3 and b.xmax<1.51 and max(abs(b.zmin),abs(b.zmax))<4.1
                 else 'mask' if 1.50<b.xmin and b.xmax<2.31 else 'black')
            t=tri(face,.024)
            if len(t):finish.setdefault(mat,[]).append(t)
        np.savez(cache,**{k:np.vstack(t) for k,t in finish.items()})
    for k,v in sorted(np.load(cache).items()):pack('5138'+k,v)
    for name,a,b in STATIONS:
        x=a*CONFIG['axle']
        T=np.array([[0,0,b],[b,0,0],[0,1,0]])
        m=dict(group='drive',node='motor'+name,station=name)
        for k in sorted(np.load(cache).files):put('5138 · '+name,'5138'+k,k,(x,b*24.5,24),T,**m)
        put(name+' · E03 clamp','E03','onyx',(x,b*37,0),group='drive',node='clamp'+name,station=name)
        for c in (-1,1):
            screw((x+c*10,b*37,32.15),18,'drive','clampScrew'+name)
            nut((x+c*10,b*37,15.45),'drive')

def threads(d,pitch,length):
    """Truncated 60 degree helical envelope with lead-in and run-out."""
    key='thread'+str((d,pitch,length))
    if key in meshes:return key
    angle=np.linspace(0,2*math.pi,41)[None,:]
    z=np.linspace(-length,0,int(length/pitch*13)+1)[:,None]
    phase=np.abs(((z/pitch-angle/(2*math.pi)+.5)%1)-.5)
    r=d/2-.028-pitch*.54*np.clip((phase-.065)/.327,0,1)
    r=np.minimum(r,d/2-.26+(z+length))
    v=np.stack([r*np.cos(angle),r*np.sin(angle),z+np.zeros_like(r)],axis=2)
    facets=[np.stack([v[:-1,:-1],v[:-1,1:],v[1:,1:]],axis=2).reshape(-1,3,3),
        np.stack([v[:-1,:-1],v[1:,1:],v[1:,:-1]],axis=2).reshape(-1,3,3)]
    for end in [0,-1]:
        t=v[end] if end else v[end,::-1]
        facets.append(np.stack((t[:-1],t[1:],np.tile([0,0,t[0,2]],(len(t)-1,1))),axis=1))
    pack(key,np.vstack(facets))
    return key

def retainer():
    # Under-head O-ring seat and recessed, tapered four-wing driver socket.
    head=(cq.Workplane('XZ').moveTo(0,0).lineTo(4,0).threePointArc((4.24,.1),(4.345,.36))
          .lineTo(4.345,1.42).threePointArc((4.18,2.02),(3.71,2.41))
          .threePointArc((2.05,2.93),(0,3.05)).close().revolve().val())
    recess=hole(0,0,.9,.63,3)
    for ang in (0,90):
        tool=(cq.Workplane('XY',origin=(0,0,1.05)).rect(2.12,.54).workplane(offset=2.2)
              .rect(4.91,1.04).loft().val().rotate((0,0,0),(0,0,1),ang))
        recess=recess.fuse(tool)
    return head.cut(recess,hole(0,0,-.1,3.19,.47).cut(hole(0,0,-1,2.23,2)))

def coupling():
    body=hole(0,0,-18.75,4.5,6).fuse(hexhole(0,0,-12.75,10,3).rotate((0,0,0),(0,0,1),30),hole(0,0,-9.75,4.5,21.5))
    # In this frame +Y points toward the grub on the motor shaft flat.
    body=body.cut(hole(0,0,-19,1.515,18.75),hole(0,0,-.25,2,12.2),
                   cq.Solid.makeCylinder(1.25,6,(0,0,-15.25),(0,1,0)))
    return body

@lru_cache(None)
def wheel_set(hand):
    # Preserve the original B-reps and poses. Only the rivet joint has a
    # microscopic nominal interference at the tip, trimmed from the cap.
    solids=supplier(hand).Solids()
    assert len(solids)==36 and all(s.isValid() for s in solids)
    off=-(solids[1].BoundingBox().xmin+solids[5].BoundingBox().xmax)/2
    bore=next(f._geomAdaptor().Cylinder().Location().Coord() for f in solids[5].Faces()
              if f.geomType()=='CYLINDER' and abs(f._geomAdaptor().Cylinder().Radius()-2)<.0001)
    result=[]
    for i,s in enumerate(solids):
        key='14209'+hand+'.'+str(i)
        R=I;center=np.array([off,-bore[1],-bore[2]]);r=None
        if i in [0,*range(29,36)]:
            name='TPR barrel';mat='rubber';r=0 if i==0 else i-28
            # A local axis taken from the actual end face is used by verify.py.
            f=next(f for f in s.Faces() if f.geomType()=='PLANE')
            n=np.array(f.normalAt().toTuple())
            if n[0]<0:n=-n
            o=np.array(s.Center().toTuple())
            radial=o.copy();radial[0]=0;radial/=np.linalg.norm(radial)
            t=np.cross(n,radial);t/=np.linalg.norm(t)
            R=np.column_stack([np.cross(t,n),t,n])
            center+=o
            v=(tri(s,.012,.13)-o)@R
        else:
            if i in (1,5):name,mat='Folded stainless plate','steel'
            elif i in (6,13,14):name,mat='Tie screw','zinc'
            elif i in (7,9,10):name,mat='Lock nut','zinc'
            elif i in (8,11,12):name,mat='Threaded spacer','zinc'
            elif i==4:name,mat='Roller bushing','brass'
            elif i==2 or i>=22:
                name,mat='Axle end','zinc'
                s=s.cut(solids[3 if i==2 else i-7])
            else:name,mat='Roller shaft','steel'
            v=tri(s,.02,.20)
        pack(key,v)
        result.append((key,name,mat,center,R,r))
    return result

def wheels():
    for name,a,b in STATIONS:
        c=np.array([a*CONFIG['axle'],b*CONFIG['track'],CONFIG['radius']])
        axis=rot('x',-90*b)
        def at(u):return c+axis[:,2]*u
        hand='L' if a*b>0 else 'R'
        A=rot('z',90*b)
        for key,title,mat,p,R,r in wheel_set(hand):
            args={} if r is None else {'roller':r}
            put(name+' · '+title,key,mat,c+A@p,A@R,'drive','wheel'+name,station=name,**args)
        h=dict(group='drive',node='hub'+name,station=name)
        # Clock the mating hex so it matches the vendor plate.
        # Rotate the hex to put flats on the wheel Y datums. Keep bore aligned to +Z.
        put('18076 · socket and shoulder',shape('18076',coupling),'brass',c,axis@rot('z',180 if b>0 else 0),**h)
        def grub():
            return hole(0,0,0,1.23,3.41).cut(hexhole(0,0,2,1.3,1.6))
        put('M2.5 socket grub',shape('grub',grub),'dark',at(-15.25)+[0,0,1.01],**h)
        cap=dict(group='drive',node='cap'+name,station=name)
        put('E04 · load ring','E04','onyx',at(12.75),axis,**cap)
        put('M4 × 0.7',threads(4,.7,10),'steel',at(15.15),axis,**cap)
        put('RM4X10MM · pan head',shape('RM4',retainer),'zinc',at(15.15),axis,**cap)
        cyl('Sealing ring','black',at(15.33),3.14,.36,axis,2.25,.14,**cap)
