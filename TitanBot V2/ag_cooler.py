"""AU. Retained heat sink over the logic rail only. Chassis axes, mm."""
from itertools import product
import cadquery as cq
from compact_controls import inspect_stl
from deck import FAB,ROOT
from design import finish_step
from mechanics import slab,ring

X,Y=-99.30,-22.15
TOP=53.+1.5748+.055+4.10
TAPE=.125
BASE=TOP+TAPE
GAP=1.40
WALL=1.4
SKIRT=58.25
TRAY=(-88.5,0,69.)
# Fischer specifies plan, overall height, base, pin count and 1 g mass.
# The smooth pin profile and pitch are proxies inside that envelope.
PITCH=3.4
PIN=2.3


def cooler():
    base=slab(10,10,2).val().translate((X,Y,BASE))
    pins=[ring(PIN/2,4.5).val().translate((X+i*PITCH,Y+j*PITCH,BASE+2))
          for i,j in product((-1,0,1),repeat=2)]
    return base.fuse(*pins).clean()


def skirt():
    # Four through windows. Lower closed band overlaps the base on all
    # sides. Full roof above limits travel but is not a bonded clamp.
    inside=10+2*GAP
    outside=inside+2*WALL
    height=TRAY[2]-SKIRT
    tube=slab(outside,outside,height,r=1.8).val().cut(
        slab(inside,inside,height+2,r=.40).val().translate((0,0,-1)))
    vent=cq.Workplane("XZ").rect(8.0,6.5).extrude(12,both=True).edges("|Y").fillet(1).val()
    tube=tube.cut(vent.translate((0,0,5.65)),
                  vent.rotate((0,0,0),(0,0,1),90).translate((0,0,5.65)))
    return tube.translate((X,Y,SKIRT))


def old():
    return cq.importers.importStep(str(ROOT/"fabrication/parts/D027_ACM_plate.step")).val().translate(TRAY)


def section():
    # Closed inspection solids cut from the exports. No detached deck
    # contact rings, open triangle edges or clipping across the pin field.
    from compact_source import mesh
    from design import OUT
    import numpy as np,json
    solids={"wall":skirt()}
    cutter=slab(23,20,12).val().translate((-98,-22.5,43))
    for key,x,z in (("AF01",-10.5,44.4),("AF07",-102,46.)):
        p=cq.importers.importStep(str(FAB/(key+".step"))).val().translate((x,0,z))
        solids[key]=p.intersect(cutter)
    records={}
    for key,p in solids.items():
        assert p.isValid() and p.Volume()>0
        v,t=mesh(p)
        records[key]=dict(v=np.round(v.astype(float),5).ravel().tolist(),t=t.ravel().tolist())
    (OUT/"au-section.json").write_text(json.dumps(records,separators=(',',':'))+"\n",encoding="utf-8",newline="\n")


def parts():
    tray=old()
    guard=skirt()
    combo=tray.fuse(guard).clean()
    assert combo.isValid() and len(combo.Solids())==1
    assert abs(combo.Volume()-tray.Volume()-guard.Volume())<1.e-4
    for ext in ("step","stl"):
        dest=FAB/("AU01."+ext)
        # Keep D027 datums, including the original lower mounting plane.
        cq.exporters.export(combo.translate(tuple(-x for x in TRAY)),str(dest),
                            tolerance=.015,angularTolerance=.1)
        if ext=="stl":inspect_stl(dest,combo.Volume())
        else:finish_step(dest)
    yield "AU01",combo,"#ee962a"
    yield "AU02",cooler(),"#c3c9cd"
    yield "AU03",slab(4,4.5,TAPE).val().translate((X,Y,TOP)),"#f0e9d6"
