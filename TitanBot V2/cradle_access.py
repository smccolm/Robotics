"""AH01 bench edge, screw starting order and sensitivity to off-axis presentation."""
import math

import cadquery as cq
from design import OUT,table
from motor_cradle import STATIONS,cap,motor,seats,side

# 42424 catalogue dimensions. Blade diameter and hand are clearance envelopes.
BLADE, LENGTH, HANDLE, GRIP = 50.,150.,18.,50.
EDGE = 20.  # wheel side, measured from motor centre
ROOF = 32.5


def check():
    data=[]
    for tag,(_,hand,i) in STATIONS.items():
        # The two rear stations are exact X reflections about the robot origin.
        p=cap(hand,i)
        case=motor(i).val()
        for j,z in enumerate(seats(i)):
            def cylinder(r,start,length):
                return side(cq.Workplane("XY").circle(r).extrude(length),hand,start,z).val()
            # Conservative full sweep from engagement to seating. The other
            # head can be up to 3 mm proud. Axes remain 17.6 apart.
            h=seats(i)[1-j]
            other=side(cq.Workplane("XY").circle(2.25).extrude(5.5),hand,14.65,h).val()
            blade=cylinder(2.5,17.15,BLADE+3)
            grip=cylinder(GRIP/2,16.1+BLADE,LENGTH-BLADE+3)
            edge=cq.Workplane("XY").box(200,180,60).translate((81,hand*(EDGE-90),ROOF+30)).val()
            clearance=min(blade.distance(k) for k in (p,case,other,edge))
            hand_gap=min(grip.distance(k) for k in (p,case,other,edge))
            bench=ROOF-z-HANDLE/2
            assert hand_gap>40 and clearance>=1.59
            assert (bench<0)==(j==1)
            data.append([tag,j,ROOF-z,bench,clearance,hand_gap])
    table(OUT/"ah-tools.csv","station bolt axis_above_bench_mm flat_handle_gap_mm edge_shank_gap_mm edge_grip_gap_mm".split(),data)
    # Straight shank initially centered at the outer head seat. A worst-aligned
    # X error shifts the motor bore toward the shaft. Far faces govern.
    rows=[]
    for shift in (0.,.10,.20,.25,.30):
        for tilt in (0.,.1,.2,.3,.4,.5):
            a=math.radians(tilt)
            extra=1.25*(1/math.cos(a)-1)
            cheek=.15-extra-27*math.tan(a)
            bore=.25-extra-shift-(14.65+9.3)*math.tan(a)
            rows.append([shift,tilt,cheek,bore,int(min(cheek,bore)>0)])
    table(OUT/"ah-start.csv","case_offset_mm screw_tilt_deg cheek_margin_mm bore_margin_mm free_pass".split(),rows)
    print(data,flush=True)


if __name__=="__main__":
    check()
