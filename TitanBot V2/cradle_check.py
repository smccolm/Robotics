"""Nominal 3777 desk assembly. Insert along Z before the wheel or keel."""
import math
import numpy as np
import cadquery as cq
from design import OUT,table,save
from motor_cradle import STATIONS,BOLTS,cap,side,shoe,seats,motor,station

def overlap(a,b):
    return sum(s.Volume() for s in a.intersect(b).Solids())


def check():
    records=[]
    for tag in ("FL","FR"):
        _,hand,i=STATIONS[tag]
        case=motor(i).val()
        p=cap(hand,i)
        def measure(name,a,b,blocked=False):
            gap=a.distance(b)
            vol=overlap(a,b) if gap<1e-6 else 0.
            records.append([tag,name,gap,vol,int(blocked)])
            print(tag,name,round(gap,4),round(vol,5),flush=True)
            assert (vol>1.e-5)==blocked,(tag,name,gap,vol)
        # Capture the actual bores independently from the nominal assembly.
        bores=[]
        for f in case.Faces():
            if f.geomType()!="CYLINDER":continue
            g=f._geomAdaptor().Cylinder()
            if abs(g.Radius()-1.5)<1.e-6 and abs(g.Axis().Direction().Y())>.999 and f.BoundingBox().ylen>9:
                x,y,z=g.Location().Coord()
                bores.append((round(x,4),round(z,4),round(f.BoundingBox().ylen,4)))
        assert sorted(bores)==sorted([(81.,round(z,4),9.3) for z in seats(i)]*2)
        # Motor and peg enter from the open underside with the print upside down.
        for travel in (26.,18.,13.,9.,6.,4.,2.,1.,.25,0.):
            measure("insert_"+str(travel),p,case.translate((0,0,-travel)))
        measure("reversed_boss",p,case.mirror("XZ"),True)
        measure("shim_case",case,shoe(i))
        measure("shim_print",p,shoe(i))
        # Bounding cylinder covers the encoder in every angular position.
        disk=side(cq.Workplane("XY").circle(9.24).extrude(5.4),-hand,12.7,15.15+i*.025,60.4)
        measure("encoder_sweep",p,disk.val())
        # Full-diameter swept screw and tool envelopes before the wheel goes on.
        for j,z in enumerate(seats(i)):
            def axis(radius,y,length):
                return side(cq.Workplane("XY").circle(radius).extrude(length),hand,y,z).val()
            bolt=axis(1.25,-15.35,65)
            measure(f"bolt{j}_bore",case,bolt)
            measure(f"bolt{j}_cheeks",p,bolt)
            measure(f"bolt{j}_head_path",p,axis(2.25,14.65,45))
            measure(f"bolt{j}_driver",p,axis(2.5,17.15,60))
            # A complete hex prism swept in from the inboard side.
            hexagon=cq.Workplane("XY").polygon(6,5/math.cos(math.pi/6)).extrude(22.65)
            measure(f"bolt{j}_hex_path",p,side(hexagon,hand,-35,z).val())
        for j,(x,y) in enumerate(BOLTS):
            up=cq.Workplane("XY").circle(1.5).extrude(15).translate((x,y,-7))
            measure(f"keel{j}_screw",p,up.val())
            h=cq.Workplane("XY").polygon(6,5.5/math.cos(math.pi/6)).extrude(2.4).rotate((0,0,0),(0,0,1),90)
            # The pocket has constant width from its inner stop to the entry.
            for delta in (0,3.5):
                measure(f"keel{j}_nut_{delta}",p,h.translate((x,y+np.sign(y)*delta,5.35)).val())
    table(OUT/"ah-fit.csv","side check gap_mm overlap_mm3 expected_block".split(),records)


if __name__=="__main__":
    check()
