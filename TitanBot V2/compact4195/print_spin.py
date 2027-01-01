"""Sweep the P60 in the four Compact 4195 mounting positions."""
import json
from .print_wheel import OUT
from .landing_fit import spin

# Conservatively bound full revolutions, from the shaft socket out.
# Omit the rotating carrier, pickup and mating shaft from the fixed geometry.
# Confirm shaft fit separately with the double-flat B-rep fixture.
PROFILE=[(0.,5.05,25.96),(5.04,6.62,11.86),(6.59,10.16,12.41),
         (6.6,16.69,10.81),(16.65,30.1,14.25)]

def check():
    result=spin(profile=PROFILE,exclude=("/Drive_","/Wheel_nut_","/Target_","/Magnet_","/Axle_shaft_"),scan_from=32.,refine=.9)
    (OUT/"spin.json").write_text(json.dumps(result,indent=2)+"\n")
    return result

if __name__=="__main__":
    assert min(v[1] for s in check().values() for v in s.values())>0
