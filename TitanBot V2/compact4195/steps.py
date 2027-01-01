"""AK 9-node step model recalculated on 35 um conductors with connector losses."""
from power_review import *
import ak_step as ak
import aj_transient as aj
from functools import lru_cache
import numpy as np
from compact_bus import network, SOURCE_R, LEAK

def sweep():
    params=dict(mj1=True,outer=.5,foil=.8,pack=.15,contact=.02,servo_contact=.02,
                monitor_ohm=.0265+MON_TAIL,return_test=(.01+HOST_DELTA,.01+VS_TAIL))
    # Replace the five-port resistance, retain the existing loop-inductance matrix.
    axes=[19,20,4,5,6]
    z=-network(**params)[0][np.ix_(axes,[14,15,7,8,9])]-SOURCE_R
    z+=.015   # converter output and parallel ground mates
    z[2:,2:]+=.010+VS_TAIL  # servo positive disconnect
    assert np.allclose(z,z.T) and np.linalg.eigvalsh(z).min()>0
    @lru_cache(None)
    def bias(high,amp,i):
        load=amp*aj.SPLITS[i]
        sv=SERVO[-1] if high else SERVO[0]
        x=solve(11.6,1.64,2.,load+LOCAL_LEAK,(sv/9800+1e-6,)*3,3*(sv-.9)/489,
            drive=5.2,servo=sv-.015*(amp+.04),logic_v=max(LOGIC) if high else min(LOGIC),
            eff=.85,eta_vm=.85,reservoir_A=LEAK,**params)
        tip=np.array(x['servos'])-amp*(.01+VS_TAIL)
        return np.r_[x['source_servo_V'],x['reservoir_V'],tip+.0025*load,tip]
    stats=[]
    orig=aj.copper
    try:
        aj.copper=lambda:z
        for bulk,source,internal,scale,local,esr,(stub,lead) in itertools.product(
                (896,1344),(25,50,75),(1,10,47,470/3),(1,2),(6.,12.,17.6,26.4),(.002,.07),((.006,.006),(.012,.018))):
            _,v=ak.transient(bulk,source,internal,scale,local,esr,stub,lead)
            for k,delay in enumerate(aj.DELAY):
                change=v[:,:,3+k,None]+v[:,:,:3]@aj.SPLITS.T
                minimum,maximum=change.min(axis=0),change.max(axis=0)
                for amp in (.5,1.5,3.):
                    lo,hi=10,0
                    for i in range(4):
                        start,end=bias(False,0.,i),bias(True,amp,i)
                        lo=min(lo,(start+amp*minimum[:,i])[-3:].min(),(end-amp*maximum[:,i])[-3:].min())
                        hi=max(hi,(end-amp*minimum[:,i]).max(),(start+amp*maximum[:,i]).max())
                    stats.append((float(lo),float(hi)))
    finally:aj.copper=orig
    return dict(cases=len(stats),pass_count=sum(4.8<=a and b<=5.5 for a,b in stats),
                lowest_V=min(a for a,b in stats),highest_V=max(b for a,b in stats))

if __name__=="__main__":
    study=sweep()
    print(study)
    put(HERE/"checks/steps.json",json.dumps(study,indent=2)+"\n")
