"""AH01 inverted motor cradle. Local 3777 coordinates, +X toward terminals."""
import math
from functools import lru_cache
import cadquery as cq
from design import finish_step, save
from deck import FAB
from compact_controls import inspect_stl
from mechanics import slab
from saddle_cad import motor
from thread import screw, thread

STATIONS={"FL":(1,1,-2),"FR":(1,-1,2),"RL":(-1,1,2),"RR":(-1,-1,-2)}
BOLTS=[(x,y) for x in (73,96) for y in (-14.5,14.5)]
STEEL="#a5adb6"
INK="#37424e"


def station(tag):
    x,y,i=STATIONS[tag]
    return f"AH01-{tag}-G{i+4}"


def box(a,b,c,d,e,f,r=0):
    return slab(b-a,d-c,f-e,r=r).translate(((a+b)/2,(c+d)/2,e))


def side(part,hand,y,z,x=81):
    return part.rotate((0,0,0),(1,0,0),-90*hand).translate((x,y*hand,z))


def seats(i):
    return [z+i*.025 for z in (6.35,23.95)]


@lru_cache(None)
def cap(hand,i):
    # One roof datum across the flat portion of the gearbox. Open underside.
    z=26.35+i*.025
    p=box(54,87.5,-12.8,12.8,z,32.5,2.6)
    # The axle and disk turn below the tongue. The peg on the Adafruit
    # housing faces -Y on BOTH sides of the chassis.
    for s in (-1,1):
        def wall(a,b,u,v,h,t,r=0):
            return box(a,b,*sorted([u*s,v*s]),h,t,r)
        p=p.union(wall(70.45,87.5,9.45,14.65,3,31.5,1.1))
        p=p.union(wall(77,99.5,9.45,14.65,3,11,1.))
        if s<0:p=p.union(wall(67.7,75,9.45,12.15,3,29,.45))
        rib=cq.Workplane("XZ").polyline([(85,9),(97.5,9),(97.5,11),(86,30.5),(85,30.5)]).close().extrude(4.3).translate((0,14.25 if s>0 else -9.95,0))
        p=p.union(rib)
        for x in (73,96):
            p=p.union(wall(x-3.9,x+3.9,10.5,18.4,3,10.8,1.25))
        # M3 nut slides in from the side. Parallel flats prevent spinning.
        for x in (73,96):
            p=p.cut(wall(x-2.87,x+2.87,11.16,20,5.35,8.02))
            p=p.cut(cq.Workplane("XY").circle(1.7).extrude(7.5).translate((x,s*14.5,2)))
    # Vertical key with a relieved round end and a 45 degree lead-in.
    key=box(69.45,73.85,-11.65,-8,2,15.15+i*.025)
    key=key.union(side(cq.Workplane("XY").circle(2.2).extrude(3.65),1,-11.65,15.15+i*.025,71.65))
    mouth=cq.Workplane("XZ").polyline([(68.25,2.95),(75.05,2.95),(73.85,4.15),(69.45,4.15)]).close().extrude(3.65).translate((0,-8,0))
    p=p.cut(key.union(mouth))
    for j,h in enumerate(seats(i)):
        p=p.cut(side(cq.Workplane("XY").circle(1.4).extrude(38),hand,-19,h))
        # Five mm AF nut, .12 clearance per flat. Lower trap opens to the
        # keel so no thin unsupported lip remains beneath the nut.
        pocket=cq.Workplane("XY").polygon(6,5.24/math.cos(math.pi/6)).extrude(5.65)
        p=p.cut(side(pocket,hand,-18,h))
        if j==0:
            p=p.cut(side(cq.Workplane("XY").rect(5.4,4).extrude(5.65),hand,-18,3.25))
    p=p.edges(">Z").fillet(.8)
    assert p.val().isValid() and len(p.val().Solids())==1
    return p.val()


def shoe(i):
    # One flat sheet packs the case between roof and keel.
    return slab(30,16.8,.95+.025*i,r=.8).translate((69.5,0,3)).val()


@lru_cache(None)
def nut(diameter):
    af,t,pitch,tip={2.5:(5.,2.,.45,3.),3:(5.5,2.4,.5,2.65)}[diameter]
    b=cq.Workplane("XY").polygon(6,af/math.cos(math.pi/6)).extrude(t).edges("not |Z").chamfer(.17)
    if diameter==3:b=b.rotate((0,0,0),(0,0,1),90)
    # Cut at the same helical phase as the mating screw, in screw coordinates.
    tool=thread(t,True,diameter,pitch).rotate((0,0,0),(0,0,1),360*(tip-t)/pitch)
    n=b.cut(tool,clean=False).val()
    assert n.isValid() and len(n.Solids())==1
    return n


def cross_parts(hand,i):
    for j,z in enumerate(seats(i)):
        # 30 from -15.35 to +14.65, nut face is at -12.35.
        yield f"bolt{j}",side(screw(30,2.5).val(),hand,-15.35,z)
        yield f"nut{j}",side(nut(2.5),hand,-14.35,z)


def world(p,tag,reflect=True):
    sx,sy,i=STATIONS[tag]
    if sx<0 and reflect:p=p.mirror("YZ")
    return p.translate((0,25.5*sy,0))


def installed():
    for tag,(sx,sy,i) in STATIONS.items():
        yield station(tag),world(cap(sy,i),tag),INK
        yield "AH02-"+tag,world(shoe(i),tag),"#bdad8a"
        for n,p in cross_parts(sy,i):
            if sx<0:p=p.translate((-162,0,0))
            yield "AH_"+tag+"_"+n,world(p,tag,False),STEEL
        for j,(x,y) in enumerate(BOLTS):
            n=nut(3).rotate((0,0,0),(1,0,0),180).translate((sx*x,y,7.75))
            yield "AH_"+tag+"_base"+str(j),world(n,tag,False),STEEL


def export(p,name,printable):
    path=FAB/(name+".step")
    cq.exporters.export(p,str(path))
    finish_step(path)
    check=cq.importers.importStep(str(path)).val()
    assert check.isValid() and abs(check.Volume()-p.Volume())<.01
    if printable:
        path=path.with_suffix(".stl")
        cq.exporters.export(p,str(path),tolerance=.01,angularTolerance=.10)
        inspect_stl(path,p.Volume())
    b=p.BoundingBox()
    return dict(volume=p.Volume(),dimensions=[round(k,4) for k in (b.xlen,b.ylen,b.zlen)])


def build():
    info={}
    for tag,(sx,sy,i) in STATIONS.items():
        part=cap(sy,i)
        case=motor(i).val()
        clash=part.intersect(case).Volume()
        print(tag,part.Volume(),clash,flush=True)
        assert abs(clash)<1e-5
        p=part.mirror("YZ") if sx<0 else part
        info[station(tag)]=export(p.translate((-sx*76.75,0,-3)),station(tag),True)
        name="AH02-G"+str(i+4)
        if name not in info:
            s=shoe(i).translate((-69.5,0,-3))
            info[name]=export(s,name,False)
            drawing=FAB/(name+".dxf")
            cq.exporters.export(cq.Workplane(obj=s).faces(">Z").wires(),str(drawing))
            # Match the repository LF convention on both Windows and Linux.
            drawing.write_bytes(drawing.read_bytes().replace(b"\r\n",b"\n"))
    save("ah-shapes.json",info)


if __name__=="__main__":
    build()
