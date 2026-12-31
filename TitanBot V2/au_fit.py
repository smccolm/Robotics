"""AU · Installed fit, withdrawal and tolerance study. All sizes in mm."""
from itertools import product
import json,math
import numpy as np
from ag_cooler import (X,Y,BASE,TOP,SKIRT,TRAY,GAP,WALL,old,cooler,skirt,
                       ring,slab,cq,ROOT,FAB)
from compact_assembly import jacket
from deck import OUT,table,save,layout
from xh_fit import envelope
from ag_board import HOLES


def imported(path):
    return cq.importers.importStep(str(path)).val()


def fit():
    layout()
    tray=imported(FAB/"AU01.step").translate(TRAY)
    assert tray.isValid() and len(tray.Solids())==1
    plate=old()
    extra=tray.cut(plate)
    assert plate.cut(tray).Volume()<1e-5
    assert abs(extra.Volume()-skirt().Volume())<1.e-4
    assert extra.cut(skirt()).Volume()<1.e-5
    card=imported(FAB/"AG01.step").translate((-98,-22.5,53))
    sink=cooler()
    box=slab(10,10,6.5).val().translate((X,Y,BASE))
    wires=json.loads((OUT/"af-wires.json").read_bytes())
    antenna=jacket(next(w for w in wires if w["name"]=="RF"))
    servo=sink.translate((0,45,0))
    bad=servo.intersect(antenna).Volume()
    assert bad>0
    # Solid tool gauge, roof removed, from the top of each installed head.
    # Also bound the straight sweep of the full head before engagement.
    bolt=imported(ROOT/"exports/M1.6x5.step")
    screws=[]
    openings=[]
    for x,y in HOLES:
        axis=(-98+x,-22.5-y)
        fastener=bolt.translate((*axis,54.5748-5))
        screws.append(fastener)
        driver=ring(1.5,25).val().translate((*axis,54.5748))
        openings.append((axis,driver.distance(box),fastener.distance(sink)))
        assert fastener.distance(sink)>0 and driver.distance(box)>.5
    access=[]
    for ref,w in product(("BLE","FAN"),(0.,1.,2.)):
        shell,_=envelope(ref,w)
        access.append([ref,w,round(tray.distance(shell),6),round(tray.intersect(shell).Volume(),6)])
    table(OUT/"au-plugs.csv","plug extra_each tray_gap common_mm3".split(),access)
    # Translation sweep. The bounding square includes the space between fins.
    # Model the actual window band and the whole mounting footprint.
    lifts=[]
    for z in (0.,.25,.5,1.,2.,3.,4.,5.,6.,8.,10.,12.):
        obj=tray.translate((0,0,z))
        gaps=[obj.distance(v) for v in (box,sink,card,*screws)]
        assert min(gaps)>.55
        lifts.append([z,*np.round(gaps,6)])
    table(OUT/"au-lift.csv","lift full_envelope sink regulator screw1 screw2".split(),lifts)
    # Yaw, in-plane shift, and low tray. Include deliberate miss cases.
    rows=[]
    for shift,deg,sgnx,sgny in product((0.,.55,.85,1.25,1.55),(-4.,0.,4.),(-1,1),(-1,1)):
        envelope3=slab(10.2,10.2,6.7).val().rotate((0,0,0),(0,0,1),deg)
        shape=envelope3.translate((X+sgnx*shift,Y+sgny*shift,BASE))
        guard=extra.translate((0,0,-.4))
        d=guard.distance(shape)
        hit=guard.intersect(shape).Volume() if d<1.e-5 else 0.
        rows.append([shift,deg,sgnx,sgny,round(d,6),round(hit,6)])
    table(OUT/"au-place.csv","offset_each yaw sign_x sign_y gap interference_mm3".split(),rows)
    info=dict(added_mm3=round(extra.Volume(),5),sink_mm3=round(sink.Volume(),4),
              logic_rf_gap=round(sink.distance(antenna),5),servo_rf_clash=round(bad,5),
              top=TOP,base=BASE,skirt=SKIRT,roof=TRAY[2],wall=WALL,radial=GAP,
              tool=[dict(x=x,y=y,gauge=round(a,5),head=round(b,5)) for (x,y),a,b in openings])
    save("au-fit.json",info)
    print(info,flush=True)


def handling():
    # Static stress references, no adhesive strength or shock certification.
    # Apply the inertial force at the centroid of the nominal pin model.
    center=cooler().Center().z-BASE
    rows=[]
    for load,share in product((1.,5.,10.,30.,50.),(1.,.5)):
        force=.001*load*9.80665
        # Lost width is taken symmetrically along the bending direction.
        width=4*share
        stress=force/(4.5*width)
        peel=force*center*6/(4.5*width**2)
        rows.append([load,share,*np.round([force,center,stress,peel],7)])
    table(OUT/"au-bond.csv","accel_g width_fraction force_N lever_mm shear_MPa edge_MPa".split(),rows)


if __name__=="__main__":
    from ag_cooler import section
    section()
    handling()
    fit()
