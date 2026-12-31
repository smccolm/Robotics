"""Compact rim posts. Units are mm in wheel coordinates, +Z outboard."""
from functools import lru_cache
import math
import cadquery as cq
import mecanum_cad as m
from mecanum_cad import tube, O, Y, Z, inclined
from wheel_register import male,outer,tap,START as TAP_ORIGIN
from compact_post import START,pin,pocket,support
from wheel_process import spin,HANDS
from rolling_cad import LAND,BORE
from deck import FAB
from compact_roller import load as roller_solid
import mecanum as g

ROLLER=("Wheel_pin_","Core_","Roller_","Blind_bearing_","Outer_bearing_")
REPLACED=("Hub_","Rim_","Spider_",*ROLLER)

@lru_cache(None)
def post(blind):
    p=support(blind)
    return p if blind else p.cut(pocket(),clean=False)


def blank(hand,side):
    # Mirror only the smooth, untapped post. Cut every helix right handed.
    body=post(side<0)
    if hand<0:body=body.mirror("YZ")
    body=body.union(tube(1.30,LAND,14.40),clean=False)
    body=body.cut(tube(BORE/2,13.9,16.89 if side<0 else START),clean=False)
    if side>0:body=body.cut(tap().translate((0,0,START-TAP_ORIGIN)),clean=False)
    body=inclined(body,hand)
    if side<0:body=body.rotate(O,Y,180)
    s=body.val()
    assert s.isValid() and len(s.Solids())==1
    assert s.Volume()>(205.489 if side<0 else 196.709)
    return s


@lru_cache(None)
def fitted_rim(path):
    station,part=path.split("/")
    hand=-1 if station in ("FL","RR") else 1
    side=1 if station[1]=="L" else -1
    key=("Inner" if part.startswith("Hub_") else "Outer")+"-"+HANDS[hand]
    filename="Compact-cap.step" if part.startswith("Spider_") else "Rim-"+key+".step"
    if part.startswith(ROLLER):
        tag="O03" if part.startswith("Wheel_pin_") else "O04" if part.startswith("Core_") else "O05" if part.startswith("Roller_") else "MR52ZZ"
        p=roller_solid(tag)
        if tag=="MR52ZZ":
            p=p.translate((0,0,-12.65 if part.startswith("Blind_") else 12.65))
        i=int(part.rsplit("_",1)[1])-1
        angle=40*i*hand*(-1 if station[0]=="F" else 1)
        p=inclined(p,hand).rotate(O,Z,angle)
    else:
        p=cq.importers.importStep(str(FAB/filename)).val()
    p=p.rotate(O,(1,0,0),-90)
    if side<0:p=p.rotate(O,Z,180)
    return p.translate((60.4 if station[0]=="F" else -60.4,62*side,15.1 if hand<0 else 15.2))


def roots(s):
    for e in s.Edges():
        if e.geomType()!="BSPLINE" or e.Length()>26:continue
        pts=[e.positionAt(t/20).toTuple() for t in range(21)]
        if all(abs(math.hypot(x,y)-18.7)<1e-4 and 7<abs(z)<14.5 for x,y,z in pts):
            yield e


def waist(side):
    # The centre of the barrel sweeps R19.60. Turn the middle band of
    # the rim down by 0.20 and return to the post pad with a C2 quintic.
    cutter=(cq.Workplane("XZ").moveTo(18.50,-.2).lineTo(18.50,1.5)
            .bezier([(18.50,2.4),(18.50,3.3),(18.70,4.2),(18.70,5.1),(18.70,6.0)],includeCurrent=True)
            .lineTo(19.,6.).lineTo(19.,-.2).close().revolve(360,(0,0),(0,1)))
    return cutter.val() if side>0 else cutter.val().mirror("XY")


def make(hand,side):
    key=("Inner" if side<0 else "Outer")+"-"+HANDS[hand]
    print("Start",key,flush=True)
    post=blank(hand,side)
    # Turn the male register with the relief so the spigot has no proud band.
    base=(m.socket() if side<0 else outer()).val().Solids()[0]
    if side>0:
        # Carry the Ø3.44 pilot bore all the way through the outer web.
        # The old Ø8 counterbore ended 1.80 mm behind the thrust face.
        base=cq.Workplane("XY").add(base).union(tube(4.15,7.7,9.6,1.72)).val().Solids()[0]
        assert abs(base.intersect(tube(4,7.8,9.6,1.72).val()).Volume()-math.pi*(16-1.72**2)*1.8)<1.e-5
    base=base.cut(waist(side))
    if side<0:base=base.fuse(male(18.50).val()).clean()
    print("Root overlap",key,post.intersect(base).Volume(),flush=True)
    s=base.fuse(*[spin(post,i) for i in range(9)])
    edges=list(roots(s))
    print(key,"seams",len(edges),s.isValid(),len(s.Solids()),flush=True)
    # The periodic cylinder seam can split one of the nine root loops.
    length=sum(e.Length() for e in edges)
    print("root perimeter",key,length,flush=True)
    assert 9*19.92459<length<9*26 and s.isValid() and len(s.Solids())==1
    s=s.Solids()[0].fillet(.60,edges)
    assert s.isValid() and len(s.Solids())==1
    if side>0:s=s.fuse(*[m.receiver().val().translate((x,y,0)) for x,y in g.positions()])
    assert s.isValid() and len(s.Solids())==1
    path=FAB/("Rim-"+key+".step")
    cq.exporters.export(s,str(path))
    check=cq.importers.importStep(str(path)).val()
    assert check.isValid() and len(check.Solids())==1 and abs(check.Volume(1e-7)-s.Volume(1e-7))<.04
    assert check.Volume(1e-7)>(8712.17 if side<0 else 8032.30)
    print(key,check.Volume(),len(check.Faces()),flush=True)


if __name__=="__main__":
    from concurrent.futures import ProcessPoolExecutor
    cq.exporters.export(pin().val(),str(FAB/"O03.step"))
    with ProcessPoolExecutor(4) as pool:
        tasks=[pool.submit(make,hand,side) for hand in (-1,1) for side in (-1,1)]
        for task in tasks:task.result()
