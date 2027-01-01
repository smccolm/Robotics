"""Replay 4195 control gains with trial wheel inertia, without publishing assets."""
import json
from unittest.mock import patch
from . import vehicle,viewer_build,landing,drop
from .landing_cad import OUT

def simulate(family,boost=0.):
    import compact_demo as course
    import numpy as np
    extra=(landing.mass(family)[1]-drop.masses()[1])/1000 if family else 0.
    class Trial(vehicle.ImpactDrive):
        @property
        def inertia(self):
            info=super().inertia
            # Upper estimate for unmeasured added inertia. Annular
            # sections dominate. Retain original motor and contact laws.
            r,z=.026,.018
            transverse=extra*(r*r/2+z*z)
            info['assembly_g']+=extra*1000
            info['hub_kg']+=extra
            delta=[transverse,extra*r*r,transverse]
            info["hub_tensor"]=[a+b for a,b in zip(info["hub_tensor"],delta)]
            return info
    result=dict(extra_g=extra*1000,boost=boost)
    simulate_course=course.simulate
    def run(device,factory,command):
        previous=None
        def controller(t,ref,xy,heading):
            nonlocal previous
            u=command(t,ref,xy,heading)
            if boost and ref[-1].endswith("pivot") and ref[2]<=2*np.pi-.10:
                # Short feedforward on the velocity ramp to compensate
                # the extra inertia while keeping the reference unchanged.
                future=course.target(min(course.HALF+course.SPIN-1,t+int(boost)))[3]
                u[2]=float(np.clip(u[2]+(future-ref[3])/1.52,-.8,.8))
            if boost and ref[-1].endswith("pivot") and ref[2]>2*np.pi-.10:
                deviation=ref[2]-heading.yaw
                u[2]=float(np.clip((ref[3]+19*deviation+.44*(ref[3]-heading.rate))/1.52,-.8,.8))
            if boost and previous is not None:
                # Dampen translation through the pivot using sampled
                # position feedback already available to the controller.
                err=(ref[0]-xy)
                if ref[-1].endswith("pivot") or ref[-1]=="Settle":
                    c,s=np.cos(heading.yaw),np.sin(heading.yaw)
                    delta=(err-previous)/course.DT
                    u[0]=float(np.clip(u[0]+.33*(c*delta[0]+s*delta[1])/.24,-.92,.92))
                    u[1]=float(np.clip(u[1]+.33*(c*delta[1]-s*delta[0])/.25,-.92,.92))
            previous=ref[0]-xy
            if boost and t>=course.END-30:
                u=[0.,0.,0.]
            return u
        rows=simulate_course(device,factory,controller)
        xyz=np.asarray([r["xyh"] for r in rows])
        result.update(final_speed=rows[-1]["speed"],
                      yaw_error_deg=float(np.rad2deg(np.max(abs(np.unwrap(xyz[:,2])-
                                np.array([r['goal'][2] for r in rows]))))),
                      pivot_deg=float(np.rad2deg(np.diff(np.unwrap(xyz[:,2])[
                                  [course.HALF,course.HALF+course.SPIN]]))[0]))
        return rows
    def collect(name,record):
        assert name=="compact-demo"
        result.update({k:v for k,v in record.items() if k not in ("frames","sources","model")})
    # Inject at the two boundaries, retaining the real route, IMU,
    # firmware and all the existing course acceptance assertions.
    with patch.object(vehicle,"ImpactDrive",Trial),patch.object(viewer_build,"put",collect),patch.object(course,"simulate",run):
        try:vehicle.replay()
        except AssertionError as e:
            result.update(passed=False,error=str(e) or "course assertion")
        else:result.update(passed=True)
    return result

if __name__=="__main__":
    import sys
    if "--sweep" in sys.argv:
        data={str(k):simulate("rib",k) for k in range(7,11)}
        (OUT/"control.json").write_text(json.dumps(data,indent=2)+"\n")
        print(data)
        sys.exit()
    if len(sys.argv)>1:
        boost=float(sys.argv[1])
        result={name:simulate(name,boost) for name in ("rib",)}
        (OUT/("drive-"+str(boost)+".json")).write_text(json.dumps(result,indent=2)+"\n")
        print(result)
        sys.exit()
    result={str(family):simulate(family) for family in (None,"thin","back")}
    print(result)
    (OUT/"drive.json").write_text(json.dumps(result,indent=2)+"\n")
