"""AF02 printable toggle bridge and switch motion in the chassis frame."""
import cadquery as cq
from math import cos,pi,radians,sin
from hashlib import sha256
from mechanics import slab, ring
from thread import thread, screw
from deck import FAB, MECH, PADS, layout, save
from design import finish_step

FIX=[(-147,-35),(-147,35),(-136,-35),(-136,35)]
TOP=59.5
SWITCHES=[(-142.5,-19),(-142.5,19)]
INK="#202b34"
STEEL="#b3bdc7"
AMBER="#f67526"


def plate(mark=True):
    # Shoulders from switch case and all four posts meet the plate at z56.5.
    a=slab(20,78,3,r=3.5).translate((-142,0,56.5))
    for x,y in FIX:
        a=a.union(ring(3.8,10.8).translate((x,y,46)))
    # A full-height central rib separates the two throws. Rounded end fences
    # protect against a side sweep but leave the actuators accessible from above.
    for y in (-29.5,0,29.5):
        rib=(cq.Workplane("XZ",origin=(0,y+1.25,0))
            .polyline([(-152,59),(-152,71),(-149,77),(-136,77),(-132,69),(-132,59)])
            .close().extrude(2.5))
        rib=rib.edges("|Y").filter(lambda e:e.Center().z>60).fillet(2)
        rib=rib.edges("not |Y").fillet(.45)
        a=a.union(rib)
    # Impact rail and two longitudinal edge ribs.
    for x,h in ((-151,5.4),(-133,2.8)):
        a=a.union(slab(2,60,h+.4,r=.8).edges(">Z").fillet(.52).translate((x,0,59.1)))
    for x,y in FIX+SWITCHES:
        a=a.cut(ring(1.75 if (x,y) in FIX else 3.35,16).translate((x,y,45)))
    if mark:
        for txt,y in (("CUT",7),("MAIN",-7)):
            glyph=cq.Workplane("XY").text(txt,3.6,.65,font="Arial",kind="bold").translate((-142,y,59.1))
            a=a.cut(glyph)
    p=a.val()
    assert p.isValid() and len(p.Solids())==1
    return p


def toggle(angle):
    # 25 degree total travel, pivot approximated at bushing end. Rounded cap.
    return (ring(1.46,9.21).union(cq.Workplane("XY").sphere(1.46).translate((0,0,9.21)))
            .rotate((0,0,0),(0,1,0),angle).translate((0,0,65.39)).val())


def controls():
    yield "AF02",plate(),INK
    for name,y in (("MAIN",-19),("CUT",19)):
        x=-142.5
        case=slab(12.7,11.43,8.89,r=.72).translate((x,y,47.61))
        face=slab(12.7,11.43,.85,r=.72).translate((x,y,55.65))
        yield name+"_case",case.cut(face).val(),"#6b2921"
        yield name+"_cover",face.val(),STEEL
        barrel=thread(8.89,False,6.35,.635)
        yield name+"_bushing",barrel.val().translate((x,y,56.5)),STEEL
        yield name+"_washer",ring(5.4,.65,3.38).val().translate((x,y,TOP)),STEEL
        nut=cq.Workplane("XY").polygon(6,9.53/cos(pi/6)).extrude(2.35)
        tap=thread(2.35,True,6.35,.635).rotate((0,0,0),(0,0,1),-360*(3.65%.635)/.635)
        yield name+"_nut",nut.cut(tap,clean=False).val().translate((x,y,60.15)),STEEL
        # Housing keyway toward -X. Position 1 closes 2-3 and 5-6.
        yield name+"_lever",toggle(12.5).translate((x,y,0)),STEEL
        for i in range(6):
            pin=slab(.76,1.27,6.35).translate((x+(i%3-1)*4.7,y+(-2.415 if i<3 else 2.415),41.26))
            yield name+"_pin_"+str(i+1),pin.val(),"#cba969"
    bolt=screw(20).val()
    nut=cq.Workplane("XY").polygon(6,5.5/cos(pi/6)).extrude(2.4)
    tap=thread(2.4,True).rotate((0,0,0),(0,0,1),-72)
    lock=nut.cut(tap,clean=False).val()
    for i,(x,y) in enumerate(FIX,1):
        yield f"AF03_{i}",bolt.translate((x,y,39.5)),"#434951"
        yield f"AF04_{i}",lock.translate((x,y,40.6)),STEEL


def inspect_stl(path,exact):
    import numpy as np
    from scipy.sparse import coo_matrix
    from scipy.sparse.csgraph import connected_components
    tris=np.fromfile(path,dtype=[("n","3f"),("tri","(3,3)f"),("attr","u2")],offset=84)["tri"].astype(float)
    vertices,indices=np.unique(tris.reshape(-1,3),axis=0,return_inverse=True)
    indices=indices.reshape(-1,3)
    edges=np.stack((indices.ravel(),np.roll(indices,-1,axis=1).ravel()),axis=1)
    _,count=np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)
    assert count.min()==count.max()==2
    assert len(np.unique(edges,axis=0))==len(edges)
    graph=coo_matrix((np.ones(len(edges)),edges.T))
    assert connected_components(graph,directed=False,return_labels=False)==1
    a,b,c=tris.transpose(1,0,2)
    vol=np.einsum("ij,ij",a,np.cross(b,c))/6
    assert abs(vol/exact-1)<.002
    return np.ptp(vertices,axis=0)


def generate():
    FAB.mkdir(exist_ok=True)
    a=cq.Assembly(name="Controls")
    parts=dict()
    for name,p,color in controls():
        assert p.isValid() and len(p.Solids())==1,name
        parts[name]=p
        a.add(p,name=name,color=cq.Color(color))
    plate=parts["AF02"]
    for ext in ("step","stl"):
        cq.exporters.export(plate.translate((142,0,-46)),str(FAB/("AF02."+ext)),tolerance=.018,angularTolerance=.12)
    finish_step(FAB/"AF02.step")
    a.export(str(FAB/"Controls.step"))
    finish_step(FAB/"Controls.step")
    for name,p in parts.items():
        if name=="AF02":continue
        overlap=sum(s.Volume() for s in plate.intersect(p).Solids())
        assert overlap<1e-6,(name,overlap)
    for x,y in SWITCHES:
        for j in range(-25,26):
            lever=toggle(j*.5).translate((x,y,0))
            assert not lever.intersect(plate).Solids()
    extents=inspect_stl(FAB/"AF02.stl",plate.Volume())
    print("STL",extents,plate.Volume(),flush=True)
    save("af-controls.json",dict(volume_mm3=plate.Volume(),grams=plate.Volume()*.00115,
        extent=extents.tolist(),positions=102,qty=len(parts),
        hashes={k:sha256((FAB/k).read_bytes()).hexdigest() for k in ("AF02.step","AF02.stl","Controls.step")}))


if __name__=="__main__":
    generate()
