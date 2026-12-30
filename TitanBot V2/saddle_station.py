"""Installed G4 motor reference on a cropped section of D001, X and Z global."""
import cadquery as cq
from hashlib import sha256
from math import sqrt
from design import finish_step,save,PITCH,OUT,table
from mechanics import slab,tapped,screw
from retainer import through_shaft
from saddle_cad import cap,foot,pads,motor,BOLTS,DEST


def station():
    a=cq.Assembly(name="Mount")
    plate=slab(76,35,3,[(x-82,y) for x,y in BOLTS]).translate((82,0,0))
    a.add(plate,name="D001_section")
    a.add(motor(0),name="B01")
    a.add(through_shaft().rotate((0,0,0),(0,1,0),-90).translate((60.4,0,15.15)),name="shaft")
    post=tapped(2.75,24)
    bolt=screw(8)
    for j,(x,y) in enumerate(BOLTS):
        a.add(post,loc=cq.Location((x,y,3)),name="D004_"+str(j))
        a.add(bolt,loc=cq.Location((x,y,22)),name="B06_top_"+str(j))
        a.add(bolt,loc=cq.Location((x,y,8),(1,0,0),180),name="B06_base_"+str(j))
    results=[]
    for i,b in enumerate([cap(0),foot(0),*pads(0)]):
        a.add(b,name=["AD01","AD02","AD03_a","AD03_b"][i])
    # Cylinders bound the pillars throughout a vertical lift. A shank
    # bounding a rotating M3 must clear the entire bridge thickness.
    for code in (-4,0,4):
        upper,lower=cap(code),foot(code)
        for x,y in BOLTS:
            post_path=cq.Solid.makeCylinder(2.75,70,(x,y,0))
            driver=cq.Solid.makeCylinder(2.75,60,(x,y,30))
            shaft=cq.Solid.makeCylinder(1.5,70,(x,y,0))
            clear=[lower.val().distance(post_path),motor(code).val().distance(post_path),
                   upper.val().distance(shaft)]
            assert min(clear)>.18,clear
            assert upper.val().intersect(driver).Volume()<1e-7
            results.append([code,x,y,*clear])
    file=DEST/"Mount.step"
    a.export(str(file))
    finish_step(file)
    checked=cq.importers.importStep(str(file)).val()
    assert checked.isValid()
    data=dict(sha256=sha256(file.read_bytes()).hexdigest(),solids=len(checked.Solids()),
              min_mm=[min(col) for col in list(zip(*results))[3:]],samples=results)
    save("ad-station.json",data)
    print(data["solids"],data["min_mm"])


def tool_fit():
    """Inspect a representative G4 upper joint at fractional turns and withdrawal."""
    top=cap(0).val()
    post=tapped(2.75,24).val().translate((73,14.5,3))
    bolt=screw(8).val()
    driver=cq.Workplane("XY").polygon(6,2*2.48/sqrt(3)).extrude(12).val()
    samples=[]
    for dz in (0,.0625,.125,.1875,2.375,4.9375,5,5.5,10):
        angle=min(5,dz)*360/PITCH
        def pose(shape,z=0):
            return shape.rotate((0,0,0),(0,0,1),angle).translate((73,14.5,22+dz+z))
        bit=pose(driver,9.65)
        body=pose(bolt)
        overlap=[body.intersect(part).Volume() for part in (post,top,bit)]
        pilot=bit.distance(body)
        assert max(overlap)<1e-6 and pilot>.009
        samples.append([dz,angle,*overlap,pilot])
    table(OUT/"ad-driver.csv",
          "withdraw_mm angle_deg post_mm3 cap_mm3 pilot_mm3 pilot_gap_mm".split(),samples)


if __name__=="__main__":
    station()
    tool_fit()
