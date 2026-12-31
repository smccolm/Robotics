"""Measure all 72 installed bearing seats from the re-imported Compact STEP.

The checks are independent of the blank generator. A tool sweep alone misses
a hidden undercut, so also require solid material throughout each end wall.
"""
from concurrent.futures import ProcessPoolExecutor
from hashlib import sha256
import json
from math import pi
import cadquery as cq
from compact_wheel import parts, HANDS, ORIGIN, Y, Z
from deck import FAB, OUT, save, table
from mecanum_cad import tube

EPS=1e-6
COLUMNS=("wheel roller end missing_mm3 tool_overlap_mm3 bearing_overlap_mm3 "
         "shoulder_gap_mm pin_gap_mm land_gap_mm overtravel_band_mm3").split()


def gauges():
    # In each end frame +Z points from the roller centre towards the post.
    # Volumes traversed by the through drill and the two square-end tools.
    tools=tube(1.20,-14,14).union(tube(2.25,11.20,14)).union(tube(2.50,11.40,14))
    wall=(tube(3.10,10.90,11.20,1.20).union(tube(3.10,11.20,11.40,2.25))
          .union(tube(3.10,11.40,13.80,2.50)))
    return tools.val(),wall.val()


def inspect(w,i,d,tools,wall,reference):
    # Rear wheels count stations the opposite way around their local axis.
    angle=40*(i-1)*HANDS[w]*(1 if w[0]=="F" else -1)
    def local(name):
        s=d[f"{name}_{i}"].rotate(ORIGIN,Z,angle).translate((0,-24.8,0))
        return s.rotate(ORIGIN,Y,-45*HANDS[w])
    core=local("Core")
    assert len(core.Solids())==1 and core.isValid(),(w,i)
    assert abs(core.Volume(1e-7)-reference.Volume(1e-7))<EPS,(w,i,"volume")
    assert abs(core.cut(reference).Volume())<EPS,(w,i,"issued profile or flat alignment")
    tread=local("Roller")
    assert abs(core.intersect(tread).Volume())<EPS and core.distance(tread)<EPS,(w,i,"tread")
    # Independent probes in each silicone key, at both ends and midspan.
    for j in range(6):
        key=tube(.28,-6.90,6.90).val().translate((2.72,0,0)).rotate(ORIGIN,Z,30+60*j)
        assert abs(key.cut(tread).Volume())<EPS,(w,i,j,"unfilled silicone key")
    for end,ring_name,post in (("blind","Blind_bearing","Hub_1"),("threaded","Outer_bearing","Rim_1")):
        body,ring=core,local(ring_name)
        if end=="blind":
            body=body.rotate(ORIGIN,Y,180)
            ring=ring.rotate(ORIGIN,Y,180)
        missing=abs(wall.cut(body).Volume())
        blocked=abs(tools.intersect(body).Volume())
        overlap=abs(ring.intersect(body).Volume())
        shoulder=ring.BoundingBox().zmin-11.40
        installed=d[f"{ring_name}_{i}"]
        elements=sorted(installed.Solids(),key=lambda s:s.Volume())
        assert len(elements)==11 and installed.isValid(),(w,i,end,"MR52ZZ")
        for ball in elements[:6]:
            assert abs(ball.Volume()-4*pi*.4**3/3)<EPS,(w,i,end,"ball")
        inner,outer=elements[-2:]
        pin=inner.distance(d[f"Wheel_pin_{i}"])
        land=inner.distance(d[post])
        # Only the stationary inner ring may approach the post stop.
        assert outer.distance(d[post])>.15,(w,i,end,"outer ring rub")
        # Trim the shoulder to a band inside the flat outer race face.
        # This avoids coincident Ø5 cylinders in the forced-overtravel
        # Boolean, which can return a spurious empty result in OCCT.
        band=body.intersect(tube(2.38,11.25,11.5,2.26).val())
        fault=abs(band.intersect(ring.translate((0,0,-.05))).Volume())
        info=(w,i,end,missing,blocked,overlap,shoulder,pin,land,fault)
        assert max(missing,blocked,overlap)<EPS,info
        assert abs(shoulder)<EPS and ring.distance(body)<EPS,info
        assert abs(pin-.004)<EPS and abs(land-.080)<EPS,info
        assert abs(installed.intersect(d[f"Roller_{i}"]).Volume())<EPS,info
        assert abs(fault-pi*(2.38**2-2.26**2)*.05)<EPS,info
        yield [w,i,end,*(round(v,8) or 0.0 for v in info[3:])]


def station(w):
    d=parts(only=w)[w]
    reference=cq.importers.importStep(str(FAB/"O04.step")).val()
    tools,wall=gauges()
    rows=[]
    for i in range(1,10):
        rows.extend(inspect(w,i,d,tools,wall,reference))
        print(w,i,"both seats checked",flush=True)
    return rows


def main():
    stamp=json.loads((OUT/"af-installed.json").read_bytes())["step"]
    source=FAB/"O04.step"
    reference=cq.importers.importStep(str(source)).val()
    parts(only="FL")  # populate the shared STEP cache once before workers
    with ProcessPoolExecutor(4) as pool:
        rows=[r for batch in pool.map(station,HANDS) for r in batch]
    assert len(rows)==72
    path=OUT/"compact-core.csv"
    table(path,COLUMNS,rows)
    result=dict(step=stamp,sha256=sha256(source.read_bytes()).hexdigest(),
                files={n:sha256((FAB/n).read_bytes()).hexdigest() for n in ("O04.stl","O05.step","MR52ZZ.step")},
                drawing=sha256((FAB/"O04.svg").read_bytes()).hexdigest(),
                csv=sha256(path.read_bytes()).hexdigest(),ends=len(rows),
                keys=216,balls=432,volume_mm3=round(reference.Volume(1e-7),6),max_missing_mm3=max(r[3] for r in rows),
                max_tool_overlap_mm3=max(r[4] for r in rows),max_bearing_overlap_mm3=max(r[5] for r in rows),
                min_fault_band_mm3=min(r[-1] for r in rows))
    save("compact-core.json",result)
    print(result)


if __name__=="__main__":main()
