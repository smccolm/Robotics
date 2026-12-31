"""Compact roller solids. Roller axis Z, origin midway between the bearings, mm."""
from functools import lru_cache
from math import pi,cos,sin
import cadquery as cq
from mecanum_cad import tube,barrel,O,Z
from deck import FAB
from design import finish_step
from compact_cap import check_mesh

# Keep the full tyre spline. The housing extends to the same two end faces.
BORE=1.20
LAND=3.10
FLOOR=2.35

def groove():
    return (cq.Workplane("YZ",origin=(FLOOR,0,0)).slot2D(16,1.50,90)
            .extrude(1.4).faces("<X").edges().fillet(.25).val())


@lru_cache(None)
def core():
    # One straight, drainable bore and opposed front-access bearing seats.
    s=tube(LAND,-13.80,13.80,BORE)
    for radius,z in ((2.25,11.20),(2.50,11.40)):
        s=s.cut(tube(radius,z,14)).cut(tube(radius,-14,-z))
    key=groove()
    return s.val().cut(*[key.rotate(O,Z,30+i*60) for i in range(6)])


@lru_cache(None)
def tread():
    blank=barrel().intersect(tube(6,-13.80,13.80))
    # A straight mandrel closes the bore during casting. The key volumes
    # belong to the soft part, never to both solids.
    return (blank.cut(tube(2.0,-14,14)).cut(tube(2.70,-14,-10))
            .cut(tube(2.70,10,14)).val().cut(core()))


def bearing_parts():
    # EZO MR52ZZ: 2 x 5 x 2.5, 0.10 minimum chamfers, six 0.80 balls.
    # Pitch circle, internal clearance, race curvature, cage and shields
    # are engineering reconstructions. All parts are separated at rest.
    race=cq.Solid.makeTorus(1.75,.406)
    inner=tube(1.51,-1.25,1.25,1.).edges("%Circle").chamfer(.10).val().cut(race)
    outer=tube(2.50,-1.25,1.25,1.99).edges("%Circle").chamfer(.10)
    for sign in (-1,1):
        outer=outer.cut(tube(2.075,sign*.94-.075,sign*.94+.075))
    yield "inner",inner
    yield "outer",outer.val().cut(race)
    for sign in (-1,1):
        yield "shield",tube(2.07,sign*.94-.065,sign*.94+.065,1.555).val()
    cage=tube(1.895,-.56,.56,1.605).val()
    pockets=[]
    for i in range(6):
        a=i*pi/3
        pos=(1.75*sin(a),1.75*cos(a),0)
        yield "ball",cq.Solid.makeSphere(.400,pos,angleDegrees1=-90)
        pockets.append(cq.Solid.makeCylinder(.445,2.2,O,pos))
    yield "cage",cage.cut(*pockets)


@lru_cache(None)
def bearing():
    return cq.Compound.makeCompound([s for _,s in bearing_parts()])


@lru_cache(None)
def load(tag):
    return cq.importers.importStep(str(FAB/(tag+".step"))).val()


def issue():
    for tag,s in (("O04",core()),("O05",tread()),("MR52ZZ",bearing())):
        count=11 if tag=="MR52ZZ" else 1
        print(tag,s.isValid(),len(s.Solids()),s.Volume(),flush=True)
        assert s.isValid() and len(s.Solids())==count
        path=FAB/(tag+".step")
        s.exportStep(str(path))
        finish_step(path)
        check=load(tag)
        assert check.isValid() and len(check.Solids())==count
        assert abs(check.Volume(1.e-7)-s.Volume(1.e-7))<.0001
        if tag=="O04":
            file=FAB/"O04.stl"
            check.exportStl(str(file),tolerance=.002,angularTolerance=.07,relative=False)
            check_mesh(file)
    print("contact",load("O04").intersect(load("O05")).Volume(),flush=True)
    assert abs(load("O04").intersect(load("O05")).Volume())<1.e-6


if __name__=="__main__":issue()
