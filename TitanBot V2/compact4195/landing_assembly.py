"""Export the final experimental FL assembly with individually named parts."""
import csv
import cadquery as cq
from compact_wheel import parts
from mecanum_cad import O,Z,tube,inclined
from .landing_cad import OUT,load,HERE
from .landing_journal import group

def pieces():
    parts0=parts("FL")["FL"]
    for n,s in parts0.items():
        if (n.startswith(("Wheel_screw","Spider_")) or n.startswith("Axle_") and
              n not in ("Axle_sleeve","Axle_long_drawbar")):
            yield n,s,"ivory" if n.startswith("Spider_") else "silver"
    stud=cq.importers.importStep(str(HERE/"cad/DriveStud.step")).val().translate((0,0,36.05-62))
    yield "L35_H900",stud,"silver"
    yield "Magnet",tube(10.25,-12.4,-10.9,6.5).val(),"black"
    yield "Bond",tube(10.25,-10.9,-10.8,6.5).val(),"orange"
    for tag in ("B-O01-FL-RR","B-O02-FL-RR","L31","L32","L33","L34"):
        yield tag,load(tag),"black" if tag in ("L33","L34") else "slate"
    roller=[load("O05"),load("O03"),*group()]
    for i in range(9):
        for key,s,color in zip(("O05","O03","L15","L16","L17a","L17b","L18a","L18b"),
                                roller,("black","silver","slate","silver","gold","gold","silver","silver")):
            yield f"{key}_{i+1}",inclined(s,-1).rotate(O,Z,40*i),color

def export():
    assembly=cq.Assembly(name="FL-4195-DROP-TRIAL-HOLD")
    count=0
    extents=[]
    for key,part,color in pieces():
        assembly.add(part,name=key,color=cq.Color({"slate":"gray34","silver":"gray72"}.get(color,color)))
        count+=len(part.Solids())
        box=part.BoundingBox()
        extents.append((key,round(box.zmin,5),round(box.zmax,5)))
    with (OUT/"extents.csv").open("w",newline="") as f:
        writer=csv.writer(f,lineterminator="\n")
        writer.writerow(["name","z_min","z_max"])
        writer.writerows(extents)
    path=OUT/"FL-trial.step"
    assembly.export(str(path))
    result=cq.importers.importStep(str(path))
    print(count,len(result.solids().vals()),flush=True)
    assert count==len(result.solids().vals())

if __name__=="__main__":export()
