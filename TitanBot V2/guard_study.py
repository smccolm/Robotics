"""AE rear support, service stroke, gravity and local installed checks."""
import json
from itertools import chain
import numpy as np
import cadquery as cq
from design import ROOT,OUT,table,save
from guard import SLIDE,MASS,COM
from guard_cad import DEST
from rear_study import release,reverse
from wire_grid import meshes,sample
from window_fit import limits
from series_fit import spacing,box,gap,bounds
from loop_fit import revision
from mechanics import slab
from mounted_report import rows


def gravity():
    p,t,pen=release(guarded=True)
    q,fine,p2=release(.00003125,guarded=True)
    for kw in (dict(gravity=0),dict(fixed=True)):
        r,hit,_=release(guarded=True,**kw)
        assert hit is None and np.ptp(r[:,3])<1e-6
    assert max(pen,p2)<.15 and 59<t<62 and abs(fine-t)<.3
    assert abs(p[-1,-1]-q[-1,-1])<.05
    wall=reverse("guard")
    assert wall[0].startswith("AE_guard"),wall
    table(OUT/"ae-drop.csv","ms x_mm y_mm z_mm qw qx qy qz cx_mm cy_mm cz_mm".split(),p)
    save("ae-gravity.json",dict(first=t,fine=fine,slide=SLIDE,gravity=[0,0,-9.81],
        max_penetration=pen,fine_penetration=p2,center=COM,kg=MASS,reverse=wall,free=p.tolist()))


def seats():
    a=cq.Assembly.load(str(DEST/"Guard.step"))
    bodies={n.split("/")[-1]:s.moved(loc) for s,n,loc,_ in a}
    part=bodies["AE01_guard_1"]
    data=[]
    for z,surface in ((0,3),(43,43)):
        # The rearmost 16 mm of either deck has two clearance bores and round corners.
        deck=slab(16,86,3,[(-2,-36),(-2,36)],r=3).val().translate((-124,0,z))
        for name,p in bodies.items():
            if not name.startswith("AE06_"):continue
            pos=p.Center()
            if (pos.z>23)!=(z>0): continue
            assert abs(pos.x+126)<.01 and abs(abs(pos.y)-36)<.01
            v=deck.intersect(p)
            assert deck.distance(p)<1e-5 and sum(s.Volume() for s in v.Solids())<1e-6
            # Nominal helical thread clearance allows no contact without preload.
            gd=part.distance(p)
            assert 0<gd<.15,gd
            bearing=[f.Area() for f in part.Faces() if f.geomType()=="PLANE"
                     and f.BoundingBox().zlen<1e-5 and abs(f.Center().z-surface)<1e-5
                     and f.Center().y*pos.y>0]
            data.append([name,z,pos.x,pos.y,gd,sum(bearing),5])
        for dx in np.linspace(0,SLIDE,7):
            moving=part.translate((-dx,0,0))
            vol=sum(s.Volume() for s in deck.intersect(moving).Solids())
            assert vol<1e-6,(dx,z,vol)
            if dx==0:assert deck.distance(moving)<1e-6
            if dx==SLIDE:assert deck.distance(moving)>3.99
    assert len(data)==4
    table(OUT/"ae-seat.csv","bolt deck_z x_mm y_mm nominal_thread_gap_mm post_face_mm2 thread_engagement_mm".split(),data)
    print(data,flush=True)

def clearance():
    envelopes={"guard":box((-212.55,0,55),(19.1,84,64))}
    for sign in (-1,1):
        # Include the 1.65 mm shoulder blends, standoffs and the insertion sweep.
        envelopes[f"web {sign}"]=box((-168.5,38*sign,44),(69,7,82))
        envelopes[f"post {sign}"]=box((-127.5,36*sign,23),(13,9,40))
    for name,p,_ in meshes(DEST/"guard.bin"):
        if not name.startswith(("AE01","AE02")):envelopes[name]=limits(p)
    checks=[]
    for name,p,_ in chain(meshes(ROOT/"exports/assembly.bin"),meshes(ROOT/"fabrication/series/series.bin")):
        if name in ("Pillar40 2","Pillar40 4","M3x8 3","M3x8 4","M3x8 7","M3x8 8"):continue
        if p[:,0].min()>-89:continue
        for k,b in envelopes.items():
            if name in ("Keel 1","Bridge 1","Y01 Keel 1") and k.startswith(("post ","AE06 ")):continue
            checks.append([spacing(b,limits(p)),k,name])
    _,slide=bounds()
    for n,p in slide.items():
        p[0,1]-=116
        checks.extend([spacing(b,p),k,n+" slide"] for k,b in envelopes.items())
    print("parts",sorted(checks)[:6],flush=True)
    table(OUT/"ae-fit.csv","gap_mm envelope adjacent".split(),sorted(checks))
    paths=[]
    for tag,data in (("O",json.loads((OUT/"harness.json").read_bytes())),("AE",revision())):
        wires=data["wires"]+json.loads((OUT/"q-kit.json").read_bytes())["wires"]
        for w in wires:
            p=sample(w["points"],.08)
            allow=.04+w["width"]+(.12 if w["end"].split(".")[0] in ("FL","FR","RL","RR") else 0)
            nearest=min((float(gap(p,b).min()-allow),k) for k,b in envelopes.items()
                        if not k.startswith("AC05 "+w["name"]+" "))
            paths.append([*nearest,tag,w["name"]])
    print("leads",sorted(paths)[:4],flush=True)
    table(OUT/"ae-clearance.csv","lower_mm envelope build lead".split(),sorted(paths))
    assert min(checks)[0]>.9 and min(paths)[0]>1.

if __name__=="__main__":
    gravity()
    seats()
    clearance()
