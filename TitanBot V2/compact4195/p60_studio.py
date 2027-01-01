"""Export P60 CAD once for Cycles, the WebGL inspector and installed chassis."""
from hashlib import sha256
from math import pi, sin, cos, sqrt
import json
import numpy as np
from .cap_datums import FIELD_Z, FIELD_R
from .viewer_release import HERE, FAB

SHOP=HERE/"print-wheel"
PARTS=SHOP/"parts"
HANDS={"FL":"FL-RR","FR":"FR-RL","RL":"FR-RL","RR":"FL-RR"}
COLORS=dict(rim="#303940",face="#e8eceb",drive="#343d45",target="#444c50",
    magnet="#a3abb1",rod="#b5bec4",screw="#aab6c0",nut="#bbc5cd",shaft="#bfc9ce",
    core="#424e55",silicone="#318e77",bush="#cd9449")
METAL={"magnet","rod","screw","nut","shaft","bush"}
DENSITY=dict(silicone=1.25,bush=7.4,magnet=7.5,rod=7.85,screw=7.85,nut=7.85)


def sources():
    return sorted(PARTS.glob("*.step"))+[SHOP/"budget.json",HERE/"cap_datums.py",
        HERE/"print_wheel.py",HERE/"print_pack.py",HERE/"print_cap.py",HERE/"p60_studio.py"]


def revision():
    return {p.name:sha256(p.read_bytes()).hexdigest() for p in sources()}


def rz(a):
    return np.array([[cos(a),-sin(a),0,0],[sin(a),cos(a),0,0],[0,0,1,0],[0,0,0,1]])


def local(hand):
    # Same local coordinates as print_pack.layout. Mounting poses alone
    # change between stations. Roller index increases about local +Z.
    def item(name,kind,i=0,m=None):
        key=kind+"-"+hand if kind in ("rim","face") else kind
        return dict(name=f"{name}_{i+1}",kind=kind,key=key,index=i,
                    pose=(np.eye(4) if m is None else m)[:3].round(12).ravel().tolist())
    for name,kind in (("Rim","rim"),("Face","face"),("Drive","drive"),("Target","target"),("Axle_shaft","shaft")):
        yield item(name,kind)
    for i in range(32):
        m=rz(i*pi/16)
        m[:2,3]=m[:2,0]*8.375
        yield item("Magnet","magnet",i,m)
    for i in range(3):
        m=rz(2*pi*i/3)
        m[:2,3]=m[:2,1]*13.55
        yield item("Wheel_screw","screw",i,m)
        yield item("Wheel_nut","nut",i,m)
    c=sqrt(.5)
    s=-c if hand=="FL-RR" else c
    for i in range(9):
        m=rz(2*pi*i/9)@np.array([[c,0,s,0],[0,1,0,24.8],[-s,0,c,0],[0,0,0,1]])
        for name,key,offset in [("Core","core",0),("Roller","silicone",0),("Pin","rod",0),
                                ("Inner_bush","bush",-11.55),("Outer_bush","bush",11.55)]:
            p=m.copy()
            p[:3,3]+=offset*m[:3,2]
            yield item(name,key,i,p)


def mount(corner):
    side=1 if corner[1]=="L" else -1
    x=60.4 if corner[0]=="F" else -60.4
    return np.array([[side,0,0,x],[0,0,side,62*side],[0,-1,0,15.1 if side*x>0 else 15.2]])


def installed(w,corner):
    for part in w["parts"][HANDS[corner]]:
        m=mount(corner)@np.vstack((np.reshape(part["pose"],(3,4)),[0,0,0,1]))
        yield corner+"/"+part["name"],w["colors"][part["kind"]],part["key"],m.round(12).ravel().tolist()


def inertia(parts,shapes):
    # Integrate the actual parts in kilograms and metres. Assemble full
    # tensors before reducing to the axisymmetric MuJoCo inertia frames.
    import cadquery as cq
    props={}
    for key,p in shapes.items():
        kind=key.split("-")[0]
        if kind=="shaft":continue
        rho=DENSITY.get(kind,1.12)*1e-6
        props[key]=(p.Volume(1.e-7)*rho,np.array(p.Center().toTuple())*.001,
                    np.array(cq.Shape.matrixOfInertia(p))*rho*1.e-6)
    hub,roller=[],[]
    for part in parts:
        if part["kind"]=="shaft":continue
        m,centre,tensor=props[part["key"]]
        q=np.reshape(part["pose"],(3,4))
        if part["kind"] in ("core","silicone","bush"):
            if part["index"]==0:
                roller.append((m,centre+np.array([0,0,q[:3,2]@q[:3,3]])*.001,tensor))
        else:
            r=q[:,:3]
            hub.append((m,r@centre+q[:,3]*.001,r@tensor@r.T))
    def combine(rows):
        mass=sum(m for m,c,t in rows)
        cg=sum(m*c for m,c,t in rows)/mass
        result=sum(t+m*((v@v)*np.eye(3)-np.outer(v,v)) for m,c,t in rows for v in [c-cg])
        return mass,cg,result.diagonal()
    h,cg,j=combine(hub)
    r,_,k=combine(roller)
    assert abs((h+r*9)*1000-json.loads((SHOP/"budget.json").read_text())["mass_g"])<.001
    return dict(assembly_g=(h+r*9)*1000,hub_kg=h,roller_kg=r,cg_outboard_m=cg[2],
        hub_tensor=j[[0,2,1]].tolist(),roller_tensor=k[[2,0,1]].tolist())


def build(blobs,put):
    import cadquery as cq
    from compact_wheel import surface_normals
    from .print_inspect import load
    from .print_wheel import socket_tool
    from .viewer_release import digest
    b,pack=blobs()
    geometry,normals,shapes={},{},{}
    parts={hand:list(local(hand)) for hand in sorted(set(HANDS.values()))}
    for key in sorted({p["key"] for hand in parts.values() for p in hand}):
        p=socket_tool(2.7,3.7,-47.8,-18.2).val() if key=="shaft" else load(key)
        shapes[key]=p
        v,t=p.tessellate(.006,.105)
        vertices=np.array([pt.toTuple() for pt in v])
        faces=np.asarray(t)
        normal=np.asarray(list(surface_normals(p)))
        assert normal.shape==vertices.shape and np.isfinite(normal).all()
        normals[key]=len(b)
        b.extend(np.rint(normal*32767).astype("<i2").tobytes())
        split=faces.size
        if key.startswith("face-"):
            field=(abs(vertices[:,2]-FIELD_Z)<1.e-5)&(np.hypot(*vertices[:,:2].T)<=FIELD_R+.00001)
            paint=field[faces].all(axis=1)
            assert paint.any()
            faces=np.concatenate((faces[~paint],faces[paint]))
            split=int((~paint).sum())*3
        geometry[key]=pack(vertices,faces)
        geometry[key][-1]=split
        print(key,len(faces),flush=True)
    w=dict(variant="P60",geometry=geometry,parts=parts,stations=HANDS,colors=COLORS,
           metal=sorted(METAL),field="#0c4544",normals=normals,cad=revision(),sha256=sha256(b).hexdigest(),
           inertia=inertia(parts["FL-RR"],shapes))
    (FAB/"wheels.bin").write_bytes(b)
    put("compact-wheels",w)
    print(w["inertia"],len(b))
