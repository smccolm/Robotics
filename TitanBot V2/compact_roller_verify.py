"""Inspect the issued Compact roller and rim geometry independently of the viewer."""
from itertools import combinations
from hashlib import sha256
from math import pi, hypot
import cadquery as cq
from deck import FAB, OUT, save, table
from compact_roller import load
from mecanum_cad import O, Y, Z, tube, inclined
from wheel_process import spin, HANDS
from rolling_cad import DEST


def keys():
    core,tread=load("O04"),load("O05")
    # Both the original and the new silicone must fill the same outer
    # envelope. Compare through the same annulus outside the revised core.
    previous=cq.importers.importStep(str(DEST/"O05.step")).val()
    skin=tube(5.5,-14,14,3.11).val()
    old=skin.intersect(previous)
    new=skin.intersect(tread)
    assert old.Volume()>800
    assert abs(old.Volume(1e-7)-new.Volume(1e-7))<1e-5
    assert abs(old.cut(new).Volume())+abs(new.cut(old).Volume())<1e-6
    # The ring contains only the silicone keys. It excludes the tread skin.
    keys=tread.intersect(tube(3.099,-9,9).val()).Solids()
    print("keys",len(keys),[k.Volume() for k in keys],flush=True)
    assert len(keys)==6
    rows=[]
    for i,k in enumerate(keys):
        assert abs(k.intersect(core).Volume())<1e-6
        for operation,parts in (
                ("twist_5deg",[k.rotate(O,Z,a) for a in (-5,5)]),
                ("axial_0.3mm",[k.translate((0,0,z)) for z in (-.30,.30)])):
            for direction,test in zip((-1,1),parts):
                overlap=abs(test.intersect(core).Volume(1e-7))
                assert overlap>.05,(i,operation,direction,overlap)
                rows.append([i+1,operation,direction,round(overlap,6)])
    table(OUT/"compact-keys.csv","key operation sign interference_mm3".split(),rows)
    return dict(keys=len(keys),interlocks=len(rows),min_interlock_mm3=min(r[-1] for r in rows),
                common_skin_mm3=round(new.Volume(1e-7),5),
                min_cover_mm=round(min(hypot(v.X,v.Y) for v in new.Vertices() if hypot(v.X,v.Y)>3.12)-3.10,5))


def bearing():
    # All individual solids from the exchanged supplier-envelope reconstruction.
    parts=sorted(load("MR52ZZ").Solids(),key=lambda s:s.Volume())
    assert len(parts)==11 and all(s.isValid() for s in parts)
    balls=parts[:6]
    shields=parts[6:8]
    cage,inner,outer=parts[8:]
    assert all(abs(b.Volume()-4*pi*.4**3/3)<1e-6 for b in balls)
    for b in balls:
        assert abs(inner.distance(b)-.006)<1e-6 and abs(outer.distance(b)-.006)<1e-6
        assert b.distance(cage)>.044
    assert all(s.distance(inner)>.04 for s in shields)
    pairs=[s.distance(t) for s,t in combinations(parts,2)]
    assert min(pairs)>.0049
    # Revolved rings and shields have no angular variation. Balls and cage
    # advance together. A relative phase error must collide with a pocket.
    jam=abs(cage.intersect(balls[0].rotate(O,Z,10)).Volume())
    assert jam>.01
    print("bearing",len(pairs),min(pairs),jam,flush=True)
    return dict(pairs=len(pairs),min_gap_mm=round(min(pairs),6),jam_mm3=round(jam,6))


def blends(rim):
    from OCP.BRepAdaptor import BRepAdaptor_Curve2d
    from OCP.GeomLProp import GeomLProp_SLProps
    from math import degrees
    # Sample the actual imported p-curves, on both of their supporting
    # surfaces. Do not mistake the seam of a periodic spline for an edge.
    patches=[f for f in rim.Faces() if f.geomType()=="BSPLINE" and f.Area()>115]
    assert len(patches)==9,len(patches)
    results=[]
    for f in patches:
        surf=f._geomAdaptor()
        assert surf.IsUPeriodic() and surf.IsCNu(2) and surf.IsCNv(2)
        angles=[]
        for e in f.Edges():
            for adj in e.ancestors(rim,"Face").Faces():
                # The internal bearing stop is a functional cylindrical land.
                if adj.isSame(f) or adj.geomType()=="CYLINDER":continue
                a,b=[BRepAdaptor_Curve2d(e.wrapped,q.wrapped) for q in (f,adj)]
                for i in range(17):
                    t=a.FirstParameter()+(a.LastParameter()-a.FirstParameter())*(i+.5)/17
                    normals=[GeomLProp_SLProps(q._geomAdaptor(),*p.Value(t).Coord(),1,1e-8).Normal()
                             for q,p in ((f,a),(adj,b))]
                    from OCP.TopAbs import TopAbs_REVERSED
                    for q,n in zip((f,adj),normals):
                        if q.wrapped.Orientation()==TopAbs_REVERSED:n.Reverse()
                    angles.append(degrees(normals[0].Angle(normals[1])))
        assert len(angles)>=51
        results.append(max(angles))
    assert max(results)<.02,max(results)
    return max(results)

def recesses(rim,hand):
    from compact_post import HEAD,HOLE,LIP,SEAT,TOP
    pin=load("O03")
    assert abs(pin.BoundingBox().zmax-TOP)<1e-5
    assert abs(LIP-TOP-.22)<1e-6 and abs(HOLE-HEAD-.10)<1e-6
    # The full 360 degree ring must extend past the seated head.
    collar=inclined(tube(1.94,TOP-.42,TOP+.12,1.795).val(),hand)
    rim_top=inclined(tube(1.85,TOP+.10,LIP-.015,1.80).val(),hand)
    # Constant-diameter head gauge covers the entire axial extraction.
    go=inclined(tube(HEAD+.085,SEAT+.001,24).val(),hand)
    for i in range(9):
        assert abs(spin(collar,i).cut(rim).Volume())<1e-6,(hand,i,"side")
        assert abs(spin(rim_top,i).cut(rim).Volume())<1e-6,(hand,i,"lip")
        assert abs(spin(go,i).intersect(rim).Volume())<1e-6,(hand,i,"tool")
    # A deliberately oversized head must foul the counterbore.
    stop=inclined(tube(HOLE+.05,SEAT+.05,TOP).val(),hand)
    assert rim.intersect(stop).Volume()>.1


def posts():
    rows=[]
    floor={}
    angles={}
    for hand,tag in HANDS.items():
        for side,half in ((-1,"Inner"),(1,"Outer")):
            rim=load("Rim-"+half+"-"+tag)
            # Screen the entire imported part, including the outer tip.
            # A second check cuts off all material inside a 29.65 mm drum.
            pts,_=rim.tessellate(.0025,.05)
            gap=30-max(hypot(q.x,q.y) for q in pts)
            print(tag,half,"floor margin",gap,flush=True)
            assert gap>.35
            assert abs(rim.cut(tube(29.65,-20,20).val()).Volume())<1e-6
            floor[tag+"/"+half]=round(gap,5)
            # Witness lies in the former radius 6.2 recess, below the
            # tread and inside the reinforced web. Use all nine stations.
            added=cq.Solid.makeSphere(.27,(0,-5.25,13.30),angleDegrees1=-90)
            if side<0:added=added.rotate(O,Y,180)
            plug=inclined(added,hand)
            for i in range(9):
                missing=abs(spin(plug,i).cut(rim).Volume())
                assert missing<1e-6,(tag,half,i,missing)
                rows.append([tag,half,i+1,round(missing,8)])
            angles[tag+"/"+half]=round(blends(rim),6)
            if side>0:recesses(rim,hand)
    table(OUT/"compact-webs.csv","hand half post missing_mm3".split(),rows)
    return len(rows),floor,angles


if __name__=="__main__":
    report=dict(keys=keys(),bearing=bearing())
    report["posts"],report["floor_margin_mm"],report["max_slope_change_deg"]=posts()
    report["files"]={p.name:sha256(p.read_bytes()).hexdigest() for p in
                     (FAB/"O03.step",FAB/"O04.step",FAB/"O05.step",FAB/"MR52ZZ.step",*sorted(FAB.glob("Rim-*.step")))}
    save("compact-roller.json",report)
    print(report)
