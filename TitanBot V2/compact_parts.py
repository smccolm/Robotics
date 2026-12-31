"""AF mechanical inserts. All placements in the original installed STEP frame."""
from collections import Counter
from pathlib import Path
from hashlib import sha256
import cadquery as cq
from compact_controls import inspect_stl
from compact_source import ROOT, FAB, CACHE, mesh, np, json
from mechanics import slab,ring
from design import finish_step, save
from deck import layout, MECH, PADS

XH=["FL","FR","RL","RR","ENCF","ENCR","PING","CAM","BLE","FAN"]
METAL="#b2bcc3"
MASK="#085954"
DARK="#242c38"


def pattern():
    return [(x,y,d) for x,y,d,_ in MECH]+[(x,y,d) for _,x,y,_,d,_ in PADS.values()]


def drill(s,holes):
    return s.cut(*[cq.Solid.makeCylinder(d/2,10,(x,y,40)) for x,y,d in holes])


def solid(name):
    return cq.importers.importStep(str(next((ROOT/"fabrication/parts").glob(name+"_*.step")))).val()


def stock():
    # The six rear screws share a stiffening strip. No solder tails bear on it.
    back=[(x,y,d) for x,y,d,_ in MECH if x<=-126]
    strip=slab(29,82,1.4,r=3).translate((-137.5,0,43)).val()
    strip=drill(strip,back+[(x,y,4.0) for k,(_,x,y,*_) in PADS.items() if k.startswith("SW")])
    yield "AF05",strip,"#30515c"
    # Nest the remaining seats in the same G10 sheet as the rear stiffener.
    for i,(x,y,d,_) in enumerate(MECH):
        if x>-126:
            yield "AF06_"+str(i),ring(3.35,1.4,d/2).val().translate((x,y,43)),"#30515c"
    tray=solid("D048").translate((-102,0,46))
    for ref in ("L","M","S"):
        x,y=PADS[ref+".2"][1:3]
        tray=tray.cut(slab(2.25,10.4,10,r=.65).translate((x,y+3.81,45)).val())
    yield "AF07",tray,"#b6976c"
    support=cq.importers.importStep(str(ROOT/"fabrication/monitor/N01-support.step")).val()
    pad=slab(18,18,.2).val().translate((-65,22,46))
    for ref in ("MON","SENSE"):
        for k,v in PADS.items():
            if not k.startswith(ref+"."):continue
            edge=cq.Solid.makeCylinder(.94,7,(*v[1:3],46))
            support=support.cut(edge)
            pad=pad.cut(edge)
    yield "AF08",support,"#b6976c"
    yield "AF09",pad,"#555969"
    yield "AF01",drill(slab(285,86,1.6).translate((-10.5,0,44.4)).val(),pattern()),MASK


def reservoir():
    # Panasonic C9 radial package, underside of AF01. Closed end faces down.
    # The silver stripe faces the negative lead, toward increasing chassis X.
    for ref in ("C4","C5"):
        positive,negative=[PADS[f"{ref}.{j}"] for j in (1,2)]
        x,y=positive[1]+1.25,positive[2]
        assert negative[1:3]==(x+1.25,y)
        origin=(x,y,35.4)
        base=ring(3.15,8.55).edges("<Z").fillet(.16).val().translate(origin)
        stripe=slab(1.2,6.4,.06).val().translate((x+2.30,y,35.4))
        mark=base.intersect(stripe)
        yield ref+"_can",base.cut(mark),"#725087"
        yield ref+"_negative",mark,METAL
        yield ref+"_seal",ring(3.,.45).val().translate((x,y,43.95)),DARK
        for j,pin in enumerate((positive,negative),1):
            yield f"{ref}_post{j}",ring(.30,2.35).val().translate((*pin[1:3],44.4)),METAL


def additions():
    import ag_parts,motor_cradle
    yield from ag_parts.installed()
    yield from motor_cradle.installed()
    yield from reservoir()
    for n,p,c in stock():
        assert p.isValid() and len(p.Solids())==1,n
        yield n,p,c
    # Two matched posts and two pairs of fasteners replace AE's integrated lugs.
    post=solid("D003")
    from thread import screw
    bolt=screw(8).val()
    for i,y in enumerate((-36,36)):
        yield f"Post_{i}",post.translate((-126,y,3)),METAL
        yield f"PostTop_{i}",bolt.translate((-126,y,38)),DARK
        yield f"PostBase_{i}",bolt.rotate((0,0,0),(1,0,0),180).translate((-126,y,8)),DARK
    # Connector package envelopes. The pan and jaw rows remain keyed by
    # channel and conductor order on the original AA01 pin grid.
    for row,y in enumerate((-24.12,-21.58,-19.04)):
        plug=slab(7.55,2.48,5.84,r=.18).val().translate((69.75,y,62.14))
        bores=[cq.Solid.makeCylinder(.48,6,(x,y,62.1)) for x in (67.21,69.75,72.29)]
        yield "ServoPlug_"+str(row),plug.cut(*bores),DARK
    yield "UFL_end",ring(1.54,1.85).val().translate((-26.24,0,62.05)),"#d5b268"
    # U5 with all four channels terminated. Local bypass and pull-downs.
    yield "Buffer",slab(19.2,6.35,4.2,r=.36).val().translate((-6.38,22.81,46.75)),DARK
    yield "Pin1",ring(.54,.04).val().translate((-14,21.25,50.95)),METAL
    yield "C3",slab(5.1,2.45,6,r=.78).val().translate((-12.73,30.5,46.4)),"#bc8743"
    for ref in ("PDL","PDR"):
        x,y=PADS[ref+".1"][1:3]
        yield ref,cq.Solid.makeCylinder(.9,3.4,(x+1.47,y,47.1),(1,0,0)),"#3c8fb2"
    # Pullup stays at the receiving OE pad even when the command is unplugged.
    yield "ROE",cq.Solid.makeCylinder(.95,3.4,(52.,29.21,61),(1,0,0)),"#327c95"
    yield "ROE_join",cq.Solid.makeCylinder(.24,1.67,(55.4,29.21,61),(1,0,0)),METAL
    yield "ROE_pin",cq.Solid.makeCylinder(.24,1.45,(57.065,29.21,59.57)),METAL
    for k,(net,x,y,dia,hole,_) in PADS.items():
        ref,i=k.split(".")
        zmax=None
        if ref in {"L","M","S"} and i!="1":zmax=55.2
        if ref.startswith("DRV"):zmax=49.12
        if ref in ("MON","SENSE"):zmax=51.55
        if ref in ("Z1","Z2"):zmax=62.6
        if ref in ("CL","CR"):zmax=46.1
        if ref=="IMU":zmax=50.
        if ref=="MAG":zmax=67.8
        if ref=="TEMP" or ref.startswith("QT"):zmax=49.1
        if ref in ("PDL","PDR","U5","C3"):zmax=47.1
        if ref=="F1":zmax=50.
        if zmax is not None:
            r=.155 if ref.startswith("QT") else .24 if ref in {"SENSE","TEMP","Z1","Z2"} else .34
            yield "Link_"+k,ring(r,zmax-43.6).val().translate((x,y,43.6)),METAL
            if ref=="U5" or ref.startswith("PD"):
                direction=((1 if int(i)<8 else -1) if ref=="U5" else 0)
                dx=0 if direction else (1 if i=="1" else -1)
                yield "Bend_"+k,cq.Solid.makeCylinder(.27,1.5,(x,y,47.1),(dx,direction,0)),METAL
            if ref=="F1":
                yield "Leg_"+i,cq.Solid.makeCylinder(.32,3,(x,y,50),(-1 if i=="1" else 1,0,0)),METAL
        if ref in XH:
            bottom=ref not in ("CAM","BLE","FAN")
            yield "Pin_"+k,slab(.62,.62,6).val().translate((x,y,41.2 if bottom else 43.2)),METAL
    # XH installed access envelopes (header and mated housing), 9.8 mm tall.
    for ref in XH:
        a=np.array([p[1:3] for k,p in PADS.items() if k.split(".")[0]==ref])
        x,y=a.mean(axis=0)
        w,d=np.ptp(a,axis=0)+[4.9,4.9]
        if w<5:w=5.75
        if d<5:d=5.75
        up=ref in ("CAM","BLE","FAN")
        yield "Header_"+ref,slab(w,d,6.1,r=.42).val().translate((x,y,46 if up else 38.3)),"#cfcbc0"
        yield "Plug_"+ref,slab(w-.6,d-.6,3.7,r=.3).val().translate((x,y,52.1 if up else 34.6)),"#f2ede2"

def generate():
    layout()
    a=cq.Assembly(name="AF")
    folder=ROOT/".cache"/"af-parts"
    folder.mkdir(exist_ok=True,parents=True)
    stats={}
    pieces={}
    def add(n,p,c):
        v,t=mesh(p)
        np.savez(folder/(n+".npz"),v=v,t=t)
        stats[n]=dict(color=c,volume=p.Volume(),low=v.min(axis=0).tolist(),high=v.max(axis=0).tolist())
    for n,p,c in additions():
        pieces[n]=p
        if n in ("AF01","AF05","AF07","AF06_0","AF08","AF09"):
            part=n.split("_")[0]
            print(n,p.Volume(),flush=True)
            box=p.BoundingBox()
            body=p.translate((-box.center.x,-box.center.y,-box.zmin))
            dest=FAB/(part+".step")
            cq.exporters.export(body,str(dest))
            finish_step(dest)
            if part in ("AF07","AF08"):
                dest=dest.with_suffix(".stl")
                cq.exporters.export(body,str(dest),tolerance=.015,angularTolerance=.1)
                inspect_stl(dest,body.Volume())
        add(n,p,c)
        a.add(p,name=n,color=cq.Color(c))
    for p,path,loc,col in cq.Assembly.load(str(FAB/"Controls.step")):
        n=path.split("/")[-1]
        c="#"+"".join("%02x"%round(s*255) for s in col.toTuple()[:3]) if col else METAL
        a.add(p.moved(loc),name=n,color=cq.Color(c))
        add(n,p.moved(loc),c)
    for k,p in pieces.items():
        if k.startswith(("Link_L","Link_M.","Link_S.")):
            assert p.distance(pieces["AF07"])>.15,k
    a.export(str(FAB/"Deck.step"))
    finish_step(FAB/"Deck.step")
    (folder/"index.json").write_text(json.dumps(stats))
    save("af-parts.json",{k:dict(volume_mm3=v["volume"],sha256=sha256((FAB/(k.split("_")[0]+".step")).read_bytes()).hexdigest())
        for k,v in stats.items() if k in ("AF01","AF05","AF06_0","AF07","AF08","AF09")})


if __name__=="__main__":
    generate()
