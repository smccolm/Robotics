"""P60 fit and assembly checks on finished B-reps, mm."""
import csv,json,sys
import numpy as np
from .print_wheel import *
from mecanum import radius

@lru_cache(None)
def load(name):
    return cq.importers.importStep(str(CAD/(name+".step"))).val()

def roller_group():
    i=BUSH_END-1.5
    return dict(core=load("core"),silicone=load("silicone"),pin=load("rod"),
            inner=load("bush").translate((0,0,-i)),outer=load("bush").translate((0,0,i)))

def check(obj,p):
    d=obj.distance(p)
    v=0. if d>1e-6 else abs(obj.intersect(p).Volume())
    return [round(d,6),round(v,7)]

def local():
    eyes=[post(False),post(True)]
    blade=ramp(TIP)
    pin=inclined(load("rod"),1)
    sleeve=inclined(tube(1.,-15,64).val(),1)
    tread=inclined(load("silicone"),1)
    for j,e in enumerate([*eyes,blade]):
        p=e.translate((0,-24.8,0)).rotate(O,Y,-45)
        print(j,"volume",p.Volume(),"centre",p.Center().toTuple(),"tread",check(e,tread),"next",check(e,spin(tread,1 if j else -1)),
              "pin",check(e,pin),"sweep", check(e,sleeve),"blade" if j!=2 else "",check(e,blade) if j!=2 else "",flush=True)
        mesh=np.array([p.toTuple() for p in e.tessellate(.01,.1)[0]])
        print("Rmax",np.hypot(*mesh[:,:2].T).max(),"z",mesh[:,2].min(),mesh[:,2].max())
        if j<2:
            d=1 if j else -1
            for s in (13.3,14.3,14.90):
                pts=[p.isInside((1.25*cos(t),1.25*sin(t),d*s)) for t in np.arange(0,2*pi,.1)]
                print(s,sum(pts),len(pts))
    print("cover",check(load("face-FR-RL"),tread),check(load("face-FR-RL"),eyes[1]),check(load("face-FR-RL"),pin),flush=True)

def bridge(hand):
    # Full swept radial feed of the outside profiles, between both caps.
    points=[(radius(z),z) for z in np.linspace(-L,L,49)]
    flip=[(-x,z) for x,z in reversed(points)]
    bridge=(cq.Workplane("XZ").moveTo(*points[0]).spline(points[1:],includeCurrent=True)
        .lineTo(*flip[0]).spline(flip[1:],includeCurrent=True).close().extrude(-35).val())
    for r,h in ((3.04,END),(2.,BUSH_END)):
        bridge=bridge.fuse(cq.Solid.makeBox(2*r,35,2*h,(-r,0,-h)))
    return inclined(bridge,hand)

def inspect(hand,mode):
    key=HANDS[hand]
    rim=load("rim-"+key)
    face=load("face-"+key)
    drive=load("drive")
    placed={k:inclined(p,hand) for k,p in roller_group().items()}
    pin=placed.pop("pin")
    cartridge=cq.Compound.makeCompound(list(placed.values()))
    rows=[]
    def test(name,a,b,limit=0.,fault=False):
        d,v=check(a,b)
        valid=(v>1e-5 if fault else v<1e-5 and d>=limit)
        rows.append([key,mode,name,d,v,limit,int(fault),int(valid)])
        print(*rows[-1],flush=True)
    if mode=="feed":
        sweep=bridge(hand)
        chute=inclined(tube(1.,-15,64).val(),hand)
        test("radial bridge",sweep,rim)
        test("radial start",cartridge.translate((0,35,0)),rim)
        test("radial end",cartridge,rim)
        for n in range(1,9):
            obstacle=spin(cq.Compound.makeCompound([cartridge,pin]),n)
            test("neighbour start "+str(n),cartridge.translate((0,35,0)),obstacle)
            test("neighbour bridge "+str(n),sweep,obstacle)
            test("neighbour end "+str(n),cartridge,obstacle)
            test("pin neighbour "+str(n),chute,obstacle)
        for k,s in placed.items():
            test("pin "+k,chute,s)
        test("pin insertion",chute,rim,.05)
        test("cover blocks exit",chute,face,fault=True)
        for sign,stop in ((1,face),(-1,rim)):
            def shifted(z):return inclined(load("rod").translate((0,0,sign*z)),hand)
            test("free "+str(sign),shifted(.16),stop)
            test("capture "+str(sign),shifted(.35),stop,fault=True)
        test("silicone on core",placed["silicone"],placed["core"])
        for i in [-1,1]:
            insertion=inclined(tube(2.,BUSH_END-3,35,1.).val().rotate(O,Y,180 if i<0 else 0),hand)
            test("bearing feed "+str(i),insertion,placed["core"])
            test("misaligned bush "+str(i),insertion.translate((0,.1,0)),placed["core"],fault=True)
    if mode=="face":
        magnet=load("magnet")
        test("magnet bond",drive,magnet,.099)
        test("magnet swept entry",drive,tube(3.,-15.15,12.).val(),.099)
        test("shaft separation",magnet,socket_tool(2.7,3.7,-30,-18.2).val(),3.04)
        test("off center magnet",drive,magnet.translate((.2,0,0)),fault=True)
        # Sample the axial approach, including final engagement.
        for dz in (6,3.,1.5,.5,.15,0.):
            item=face.translate((0,0,dz))
            test("face on rim "+str(dz),item,rim)
            test("face on roller "+str(dz),item,cartridge)
            test("face on pin "+str(dz),item,pin)
        for dz in (0.,1.,3.2,6.):
            test("drive "+str(dz),drive.translate((0,0,-dz)),rim)
        for n,bolt in enumerate(bolts(load("screw"))):
            for k,p in (("drive",drive),("rim",rim),("face",face),("nut",bolts(load("nut"))[n])):
                test("bolt "+str(n)+" "+k,bolt,p)
            test("nut pocket "+str(n),bolts(load("nut"))[n],drive)
        # Sweep the complete head and a 4.10 mm tool envelope above
        # the seated screw through the turbine, normal to the outer face.
        for n,shaft in enumerate(bolts(tube(2.05,15.70,45).val())):
            test("driver access "+str(n),shaft,face,.2)
        test("shaft fit",socket_tool(2.7,3.7,-30,-18.2).val(),drive,.05)
        test("hex rotated 30 degrees",drive.rotate(O,Z,30),rim,fault=True)
    if mode=="tread":
        for i in range(9):
            t=spin(placed["silicone"],i)
            test("tread rim "+str(i+1),t,rim,1.15)
            test("tread keeper "+str(i+1),t,face,1.15)
        for side in (-1,1):
            t=inclined(load("silicone").translate((0,0,.15*side)),hand)
            test("tread float "+str(side),t,rim,1.0)
            test("tread float cap "+str(side),t,face,1.0)
    with (OUT/(key+"-"+mode+".csv")).open("w",newline="") as f:
        w=csv.writer(f,lineterminator="\n")
        w.writerow("hand mode operation gap_mm overlap_mm3 minimum_mm fault passed".split())
        w.writerows(rows)
    assert rows and all(r[-1] for r in rows),[r for r in rows if not r[-1]]

if __name__=="__main__":
    from concurrent.futures import ProcessPoolExecutor
    with ProcessPoolExecutor(5) as pool:
        tasks=[pool.submit(inspect,h,m) for m in ("feed","face","tread") for h in HANDS]
        for t in tasks:t.result()
