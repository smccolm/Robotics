"""AT. Conduction on the four manufactured AG01 layers and plated barrels.

KiCad coordinates in mm, conductances W/K, capacities J/K. See Heat.md for
boundary assumptions. No TI characterization parameter is used as a resistor.
"""
from collections import defaultdict
from dataclasses import dataclass
from hashlib import sha256
from math import pi
import json
import numpy as np
import shapely as sh
from sexpdata import loads
from scipy.sparse import coo_matrix,diags
from scipy.sparse.linalg import splu
from window_copper import fields,field
from design import ROOT,OUT,table,save

SIDES=("F.Cu","In1.Cu","In2.Cu","B.Cu")
W,H=20.32,17.78
PREVIOUS=OUT/"at-7d90656.pcbdata"
KCU,KFR=.400,.00023   # W/mm K
CCU,CFR=.00345,.001665  # volumetric heat capacities J/mm³ K

def path(v):
    return ROOT/f"electronics/ag/{v}/AG{v}.kicad_pcb"

def digest(p):
    return sha256(p.read_bytes().replace(b"\r\n",b"\n")).hexdigest()

def layout(p,*,standard=False):
    """Copper, pads and drills including rotated component instances."""
    b=loads(p.read_text(encoding="utf-8"))
    nets={q[1]:q[2].removeprefix("/") for q in fields(b,"net")}
    lands=defaultdict(list)
    drills={}
    pins={}
    def xy(item,key="at"):
        a,c=field(item,key)[:2]
        return round(a-100,6),round(c-90,6)
    for fp in fields(b,"footprint"):
        ref=fp[1].split(":")[-1]
        x,y=xy(fp)
        deg=field(fp,"at")[2:]
        assert deg in ([],[0],[180])
        sign=-1 if deg==[180] else 1
        for pad in fields(fp,"pad"):
            u,v=field(pad,"at")[:2]
            o=(round(x+sign*u,6),round(y+sign*v,6))
            w,h=field(pad,"size")
            if fields(pad,"drill"):
                d=field(pad,"drill")[0]
                drills[o]=(d,bool(pad[1]))
                if not pad[1]:continue
                shape=sh.Point(o).buffer(w/2)
                layers=SIDES
            else:
                assert str(pad[3])=="roundrect"
                r=field(pad,"roundrect_rratio")[0]*min(w,h)
                shape=sh.box(o[0]-w/2+r,o[1]-h/2+r,o[0]+w/2-r,o[1]+h/2-r).buffer(r)
                layers=SIDES[:1]
            n=nets[field(pad,"net")[0]]
            for layer in layers:lands[layer,n].append(shape)
            pins[ref+"."+pad[1]]=(o,shape)
    for seg in fields(b,"segment"):
        n=nets[field(seg,"net")[0]]
        ends=[xy(seg,k) for k in ("start","end")]
        lands[field(seg,"layer")[0],n].append(sh.LineString(ends).buffer(field(seg,"width")[0]/2))
    for z in fields(b,"zone"):
        n=nets[field(z,"net")[0]]
        assert fields(z,"filled_polygon")
        for f in fields(z,"filled_polygon"):
            polygon=sh.Polygon([(x-100,y-90) for _,x,y in field(f,"pts")]).buffer(0)
            lands[field(z,"layer")[0],n].append(polygon)
    for via in fields(b,"via"):
        o=xy(via)
        drills[o]=(field(via,"drill")[0],True)
        n=nets[field(via,"net")[0]]
        for layer in SIDES:lands[layer,n].append(sh.Point(o).buffer(field(via,"size")[0]/2))
    holes=sh.union_all([sh.Point(q).buffer(d/2) for q,(d,_) in drills.items()])
    ground=sh.union_all(lands[SIDES[0],"GND"])
    foils=[sh.union_all([a for (s,n),regs in lands.items() if s==layer for a in regs]).difference(holes)
           for layer in SIDES]
    if p==PREVIOUS:
        # Match the original build note rather than 35 µm on all layers
        # in the default job. A separate control tests the default job.
        thick=[.035,.07,.07,.035]
        fr=[.16,1.0048,.16]
    else:
        layers=fields(fields(fields(b,"setup")[0],"stackup")[0],"layer")
        thick=[field(f,"thickness")[0] for f in layers if f[1] in SIDES]
        fr=[field(f,"thickness")[0] for f in layers if str(f[1])=="dielectric"]
        if standard:
            assert thick==[.035]*4 and fr==[.16,1.0748,.16]
        else:
            assert thick==[.035,.07,.07,.035] and fr==[.16,1.0048,.16]
    return foils,ground,pins,drills,np.array(thick),np.array(fr)


def footprint(v):
    # Centers from the installed solid. KiCad Y points opposite chassis Y.
    items={k:(np.array(lo)+np.array(stride)*32767.5)
           for k,_,_,_,_,lo,stride,*_ in json.loads((OUT/"af-model.json").read_bytes())["parts"]}
    base=items["AG_"+v+"_Board"]
    ids=(2,7) if v=="L" else (3,8)
    return [(items["Thermal/Bond-"+str(i)]-base)[:2]*[1,-1] for i in ids]


def check_board():
    rows=[]
    for p in [PREVIOUS,path("S"),path("L")]:
        foils,g,pins,drills,thick,fr=layout(p)
        direct=[]
        for n in ("6","11"):
            # Test the full trace width apart from rounding tolerance.
            x,y=pins["U1."+n][0]
            e=pins["U1.19"][0]
            strip=sh.LineString([(x,y),(e[0],y)]).buffer(.11)
            direct.append(int(g.covers(strip)))
        pads=[pins[f"U1.{k}"][1] for k in range(17,21)]
        barrels=sum(plated and d==.2 and any(pad.contains(sh.Point(o)) for pad in pads)
                    for o,(d,plated) in drills.items())
        assert barrels==8
        assert direct==([0,0] if p==PREVIOUS else [1,1])
        if p!=PREVIOUS:
            job=json.loads((ROOT/f"exports/cam/{p.stem}/{p.stem}-job.gbrjob").read_bytes())
            t=job["MaterialStackup"]
            assert [q["Thickness"] for q in t if q["Type"]=="Copper"]==list(thick)
            assert [q["Thickness"] for q in t if q["Type"]=="Dielectric"]==list(fr)
            assert abs(sum(q.get("Thickness",0.) for q in t)-1.5748)<1.e-6
            if p==path("S"):servo=foils
            else:assert all(x.symmetric_difference(y).area<1e-5 for x,y in zip(servo,foils))
        rows.append([p.stem,digest(p),*direct,barrels,round(g.area,4),*[round(s.area,4) for s in foils]])
    table(OUT/"at-copper.csv","board sha256 direct_6 direct_11 via_in_pad top_GND_mm2 F_mm2 In1_mm2 In2_mm2 B_mm2".split(),rows)
    return rows

@dataclass
class Mesh:
    K:object
    C:np.ndarray
    link:np.ndarray
    skin:np.ndarray
    probe:np.ndarray
    xy:tuple
    source:np.ndarray

def grid(p,h,plating=.0175,light=False,diameter=None,*,standard=False):
    """Four cell-centered sheets, distributed FR4 and explicit via bridges.
    Each cell gets half the adjacent laminate on either side. Skip the
    substrate in open drills. A filled via gets resin and its copper wall.
    """
    foils,_,pins,drills,thick,fr=layout(p,standard=standard)
    if light:thick[:]=.035
    nx,ny=round(W/h),round(H/h)
    dx,dy=W/nx,H/ny
    x,y=np.meshgrid((np.arange(nx)+.5)*dx-W/2,(np.arange(ny)+.5)*dy-H/2)
    ids=np.arange(nx*ny*4).reshape((4,ny,nx))
    n=ids.size
    base=dx*dy
    cuvol=np.zeros_like(ids,float)
    i,j,g=[],[],[]
    def resist(a,b,v):
        i.append(a.ravel());j.append(b.ravel());g.append(v.ravel())
    # Open mounting holes have no board material. J1 holes contain pins,
    # represented as a thermal port at the bottom ring.
    material=np.ones_like(x)
    barrels=np.zeros_like(x)
    for (u,v),(d,plated) in drills.items():
        r=np.hypot(x-u,y-v)
        if not plated or d>1:material[r<d/2]=0
        if plated:
            # Spread barrel conduction over the immediate annulus.
            ring=np.maximum(0,1-abs(r-d/2-.5*plating)/max(dx,dy))
            ring*=material
            barrels+=pi*plating*(d+plating)*ring/ring.sum()
    layers=np.array([fr[0],fr[0]+fr[1],fr[1]+fr[2],fr[2]])/2
    for k,sheet in enumerate(foils):
        sh.prepare(sheet)
        # Four samples per cell pitch. Demand continuous copper across each
        # center-to-center lane. The substrate also conducts across slots.
        fx=(np.arange(nx*4+1)/4)*dx-W/2
        fy=(np.arange(ny*4+1)/4)*dy-H/2
        mask=sh.contains_xy(sheet,fx[None,:],fy[:,None])
        cuvol[k]=material*thick[k]*base*mask[1::2,1::2].reshape(ny,2,nx,2).mean((1,3))
        for a,b,r,step,span in ((ids[k],material,mask,dx,dy),(ids[k].T,material.T,mask.T,dy,dx)):
            line=np.logical_and.reduce([r[1::2,t:t+4*(a.shape[1]-1):4] for t in range(2,7)])
            frac=line.reshape(a.shape[0],2,-1).mean(1)
            cond=(KFR*layers[k]+KCU*thick[k]*frac)*np.minimum(b[:,1:],b[:,:-1])
            resist(a[:,:-1],a[:,1:],cond*span/step)
        if k<3:
            resist(ids[k],ids[k+1],(KFR*base*material+KCU*barrels)/fr[k])
    # Bare pin section between top of AF01 at 46 and underside of AG01
    # at 53. The old links were 0.68 mm, AT01 uses 0.81 mm solid copper.
    if diameter is None:diameter=.68 if p==PREVIOUS else .81
    link=np.zeros_like(ids,float)
    for t in range(2,6):
        (u,v),_=pins[f"J1.{t}"]
        r=np.hypot(x-u,y-v)
        ring=(r>=.525)&(r<=.85)
        link[-1]+=ring*(KCU*pi*(diameter/2)**2/7/ring.sum())
    surf=np.zeros_like(ids,float)
    surf[0]=base*material*1e-6
    # Fixed backside h = 3 W/m²K in the recess. No credit for PEEK contact,
    # fasteners, or the exposed module surface. No direct top vent at U1.
    u,v=np.mean([pins[f"U1.{t}"][0] for t in range(17,21)],axis=0)
    surf[0][(abs(x-u)<2.5)&(abs(y-v)<2.75)]=0
    sink=np.zeros_like(ids,float)
    sink[-1]=3*base*material*1e-6
    source=np.zeros_like(ids,float)
    for t in range(17,21):
        patch=sh.contains_xy(pins[f"U1.{t}"][1],x,y)
        source[0]+=patch*(.25/patch.sum())
    traces=[]
    for variant in "LS":
        for u,v in footprint(variant):
            mask=(abs(x-u)<1.15)&(abs(y-v)<.25)
            sense=np.zeros_like(ids,float)
            sense[3]=mask/mask.sum()
            traces.append(sense.ravel())
    capacity=CFR*layers[:,None,None]*material*base+CCU*cuvol
    capacity+=CCU*layers[:,None,None]*barrels
    i,j,g=map(np.concatenate,(i,j,g))
    k=coo_matrix((g,(i,j)),shape=(n,n)).tocsr()
    k.eliminate_zeros()
    k=k+k.T
    # Isolate void cells numerically, with zero source and no measurement.
    holes=capacity.ravel()==0
    k=diags(np.asarray(k.sum(axis=1)).ravel()+sink.ravel()+link.ravel()+holes)-k
    return Mesh(k,np.where(holes,1e-10,capacity.ravel()),link.ravel(),surf.ravel(),
                np.array(traces),(x,y),source.ravel())


def inverse(A):
    return splu(A.tocsc(),permc_spec="MMD_AT_PLUS_A").solve

def steady(m,h):
    """Unit loss on a single module. Host is a fixed reference here."""
    t=inverse(m.K+diags(h*m.skin))(m.source)
    energy=m.K@t+h*m.skin*t
    assert max(abs(energy-m.source))<1e-9 and abs(sum(energy)-1)<1.e-7
    return t


def compare(steps):
    rows=[]
    for h in steps:
        for v,p,light,d in (("previous",PREVIOUS,False,.68),("rerouted",path("S"),False,.68),
                              ("revised",path("S"),False,.81),("thin",PREVIOUS,True,.68)):
            m=grid(p,h,light=light,diameter=d)
            t=steady(m,40)
            rows.append([v,h,len(t),round(float(m.C.sum()),6),round(float(t@m.source),6),
                         round(float(t@m.link),6),*np.round(m.probe@t,6)])
            print(rows[-1][:6],flush=True)
    table(OUT/"at-grid.csv","layout pitch_mm cells J_K pads_K_W to_deck L1_K_W L2_K_W S1_K_W S2_K_W".split(),rows)

def reduce(m,order=10):
    """Galerkin basis for independent heat input and boundary temperature.
    Include fixed-host steady solutions and rapid transients. Use capacity
    orthonormalization to preserve passivity when airflow changes.
    """
    scale=np.sqrt(m.C)
    port=np.column_stack((m.source,m.link))
    basis=[]
    for alpha,count in ((0.,1),(.5,order),(30.,4)):
        solve=inverse(m.K+diags(40*m.skin+alpha*m.C))
        v=port
        for _ in range(count):
            z=solve(v)*scale[:,None]
            # Orthogonalize twice before the next inverse iteration.
            if basis:
                b=np.column_stack(basis)
                for _ in range(2):z-=b@(b.T@z)
            q,_=np.linalg.qr(z)
            basis.append(q)
            v=q*scale[:,None]
        del solve
    V=np.column_stack(basis)/scale[:,None]
    assert np.max(abs((V.T*m.C)@V-np.eye(V.shape[1])))<1.e-6
    data=dict(K=V.T@(m.K@V),air=(V.T*m.skin)@V,port=V.T@port,
              g=float(m.link.sum()),read=m.probe@V)
    return {k:x.tolist() if hasattr(x,"tolist") else x for k,x in data.items()},V


def validate(m,r):
    """Independent full-dimensional backward Euler comparison at 0.1 s."""
    rows=[]
    for h in (10,40,80):
        k=m.K+diags(m.skin*h)
        kr=np.array(r["K"])+h*np.array(r["air"])
        port=np.column_stack((m.source,m.link))
        reduced=np.array(r["port"])
        read=np.vstack((port.T,m.probe))
        small=np.vstack((reduced.T,r["read"]))
        t=inverse(k)(port)
        tr=np.linalg.solve(kr,reduced)
        def check(at):
            err=np.abs(read@t-small@tr)
            rows.append([h,at,*np.max(err,axis=1).tolist()])
        check("steady")
        t[:]=0;tr[:]=0
        step=inverse(k+diags(10*m.C))
        A=np.linalg.inv(kr+10*np.eye(len(kr)))
        for i in range(1,101):
            t=step(10*m.C[:,None]*t+port)
            tr=A@(10*tr+reduced)
            if i in (1,2,5,10,20,50,100):check(i*.1)
        del step
    table(OUT/"at-reduction.csv","h time pads link L1 L2 S1 S2".split(),rows)
    return max(max(r[2:]) for r in rows)


def build():
    check_board()
    models={}
    for name,p,d in (("previous",PREVIOUS,.68),("rerouted",path("S"),.68),("revised",path("S"),.81)):
        m=grid(p,.14,diameter=d)
        models[name],_=reduce(m)
        if name=="revised":
            print("full vs reduced",validate(m,models[name]),flush=True)
        print("projected",name,flush=True)
    save("at-model.json",dict(pitch=.14,logic=digest(path("L")),servo=digest(path("S")),
                              previous=digest(PREVIOUS),models=models))

if __name__=="__main__":
    compare((.30,.2,.14,.1))
    build()
