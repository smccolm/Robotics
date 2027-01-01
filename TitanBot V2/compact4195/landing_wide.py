"""Trial 6. Enlarge only the inboard backing land. Pre-screen before release."""
import csv
import json
import numpy as np
from . import landing as sim, landing_pad, landing_back, landing_fea
from .landing_cad import OUT, load, tube, flip, export, boss, HANDS
from mecanum_cad import inclined

def check(h):
    landing_pad.select_wide()
    data=list(landing_fea.study("inside",h,"wide"))
    with (OUT/f"wide-{h}.csv").open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=data[0],lineterminator="\n")
        w.writeheader()
        w.writerows(data)
    print(h,max(data,key=lambda r:r["peak_MPa_N"]),flush=True)

def land():
    shoulder=tube(landing_back.SEAT_RAD,13.71,landing_back.BEARING_FACE,18.13)
    shoulder=shoulder.faces("<Z").edges().filter(lambda e:e.BoundingBox().xmax>24).fillet(.44)
    return flip(shoulder.val(),"inside")

def design():
    landing_pad.select_wide()
    shoulder=land()
    ring=flip(landing_pad.flange("inside").fuse(boss()),"inside")
    export("L41",ring)
    rows={}
    for hand in HANDS:
        name="O01-"+HANDS[hand]
        base=load(name)
        inner=base.fuse(shoulder)
        export("C-"+name,inner)
        rows[hand]=dict(
            shoulder_tread_mm=shoulder.distance(inclined(load("O05"),hand)),
            shoulder_pin_mm=shoulder.distance(inclined(load("O03"),hand)),
            flange_tread_mm=ring.distance(inclined(load("O05"),hand)),
            overlap_mm3=abs(ring.intersect(inner).Volume()),
            added_g=(ring.Volume()-load("L31").Volume())*.0081+
                        (inner.Volume()-load("B-"+name).Volume())*.00443)
        print(rows[hand],flush=True)
    (OUT/"wide-fit.json").write_text(json.dumps(rows,indent=2)+"\n")

if __name__=="__main__":
    import sys
    if len(sys.argv)>1:check(float(sys.argv[1]))
    else:design()
