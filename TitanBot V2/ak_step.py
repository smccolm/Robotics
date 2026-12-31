"""AK. Compare local bypass with the same AJ source and servo edge waveforms."""
from itertools import product
from functools import lru_cache
import numpy as np
from scipy.linalg import expm
import json
from math import log,exp
import aj_transient as aj
from ag_profile import SERVO,LOCAL_LEAK
from design import ROOT,OUT,table,save
from drain_study import HOLD,CLOSE,RMAX


@lru_cache(None)
def loops():
    meta=json.loads((OUT/"ak-loops.json").read_bytes())
    assert meta["ports"]==list(aj.LABELS[:3])
    return np.array(meta["levels"][-1]["L_uH"])


def system(bulk,ceramic,internal,scale,local,esr,stub,lead):
    # Branches from source to C4, C5, and the three taps, then from taps to
    # the three motors. R and L include the part common to each pair of paths.
    r,L,c,e=aj.circuit(bulk,ceramic,internal*3,scale,loops())
    D=np.zeros((9,8))
    D[0,:5]=-1
    D[1:6,:5]=np.eye(5)
    D[3:6,5:]=-np.eye(3)
    D[6:,5:]=np.eye(3)
    R=np.zeros((8,8))
    H=np.zeros((8,8))
    # Retain the full hot wire loop impedance, no extra series connector.
    loop=.0025
    R[:5,:5]=r
    R[2:5,2:5]-=loop*np.eye(3)
    R[5:,5:]=loop*np.eye(3)
    H[:5,:5]=L
    H[2:5,2:5]-=stub*scale*np.eye(3)
    H[5:,5:]=stub*scale*np.eye(3)
    H[2:,2:]+=lead*np.kron([[1,-1],[-1,1]],np.eye(3))
    assert np.linalg.eigvalsh(H).min()>0 and np.linalg.eigvalsh(R).min()>0
    return D,R,H,np.r_[c[:3],[local]*3,c[3:]],np.r_[e[:3],[esr]*3,e[3:]]


def transient(bulk=896,ceramic=25,internal=1.,scale=2,local=17.6,esr=.070,stub=.008,lead=.004,dt=.025):
    D,R,H,c,e=system(bulk,ceramic,internal,scale,local,esr,stub,lead)
    # Internal nodes 3:6 represent the local polymer capacitor after its lead.
    # Supply taps are reconstructed with lead*di/dt for direct measurement.
    m=len(c)
    li=np.linalg.inv(H)
    C=np.diag(1/c)
    E=np.diag(e)
    A=np.block([[C*0,C@D],[-li@D.T,-li@(R+D.T@E@D)]])
    B=np.vstack((C,-li@D.T@E))
    h=len(A)
    M=np.zeros((h+2*m,)*2)
    M[:h,:h]=A
    M[:h,h:h+m]=B
    M[h:h+m,h+m:]=np.eye(m)
    F,U,W=np.split(expm(dt*M)[:h],[h,h+m],axis=1)
    t=np.arange(round(50/dt)+1)*dt
    u=np.zeros((len(t),m,3+len(aj.DELAY)))
    u[:,-3:,:3]=-np.minimum(t,1.)[:,None,None]*np.eye(3)
    u[:,0,3:]=np.clip((t[:,None]-aj.DELAY)/2,0,1)
    x=np.zeros((len(t),h,u.shape[-1]))
    b=u[:-1].transpose(0,2,1)@U.T+np.diff(u,axis=0).transpose(0,2,1)@(W.T/dt)
    for k in range(1,len(t)):
        x[k]=F@x[k-1]+b[k-1].T
    v=x[:,:m]+E@(D@x[:,m:]+u)
    v[:,3:6]+=lead*D[3:6]@(A[m:]@x+B[m:]@u)
    return t,v


def waves(v,amp=3.,index=0,delay=8):
    dx=amp*(v[:,:,3+aj.DELAY.index(delay)]+v[:,:,:3]@aj.SPLITS[index])
    def bias(high):
        x=aj.bias(True,high,amp if high else 0,index,LOCAL_LEAK)
        return np.r_[x[:3],x[-3:]+(.0025*amp*high)*aj.SPLITS[index],x[-3:]]
    return bias(False)+dx,bias(True)-dx



def discharge(cap):
    # Single surviving 52 ohm path with 7 mA injection, no QOD.
    v=max(SERVO)+7*CLOSE/cap
    floor=.007*RMAX
    tau=RMAX*cap/1000
    t=HOLD+CLOSE+tau*log((v-floor)/(.5-floor))
    at180=floor+(v-floor)*exp(-(180-HOLD-CLOSE)/tau)
    return t,at180


def sweep():
    rows=[]
    # Retain all earlier endpoints. Mirror the exact loop matrix in both
    # paths. Vary the stub and bypass parasitics together, independent of
    # cable scale and capacitor tolerance. The smallest effective input
    # capacitance is 1 uF per servo in either population.
    for bulk,source,d,scale in product((896,1344),(25,50,75),(3,30,141,470),(1,2)):
        t,base=aj.response(bulk,source,d,scale,loops=loops())
        for local,esr,stub,lead in [(0,0,0,0)]+[
                (c,r,u,l) for c,r,(u,l) in product((17.6,26.4),(.010,.070),((.006,.002),(.012,.008)))]:
            v=transient(bulk,source,d/3,scale,local,esr,stub,lead)[1] if local else base
            # Combine independent rising and falling source/terminal biases
            # with time-domain extrema. Keep every contact split in bounds.
            for k,delay in enumerate(aj.DELAY):
                dx=v[:,:,3+k,None]+v[:,:,:3]@aj.SPLITS.T
                minimum=dx.min(axis=0)
                maximum=dx.max(axis=0)
                for amp in (.5,1.5,3.):
                    low,high=99.,-99.
                    for i in range(4):
                        up=aj.bias(True,False,0,i,LOCAL_LEAK if local else 0.)
                        down=aj.bias(True,True,amp,i,LOCAL_LEAK if local else 0.)
                        if local:
                            up=np.r_[up[:3],up[-3:],up[-3:]]
                            down=np.r_[down[:3],down[-3:]+.0025*amp*aj.SPLITS[i],down[-3:]]
                        low=min(low,(up+amp*minimum[:,i])[-3:].min(),(down-amp*maximum[:,i])[-3:].min())
                        high=max(high,(down-amp*minimum[:,i]).max(),(up+amp*maximum[:,i]).max())
                    rows.append([bulk,source,d,scale,local,esr,stub,lead,amp,delay,low,high,int(low>=4.8 and high<=5.5)])
    table(OUT/"ak-edges.csv","pair_uF source_uF internal_uF L_scale local_each_uF ESR_ohm stub_uH lead_uH step_A delay_us min_terminal_V max_node_V pass".split(),rows)
    def stats(sub):
        return dict(cases=len(sub),passed=sum(r[-1] for r in sub),low=min(r[-3] for r in sub),
                    high=max(r[-2] for r in sub))
    result={}
    for fitted in (False,True):
        group=[r for r in rows if bool(r[4])==fitted]
        result["AK" if fitted else "AJ"]={**stats(group),"by_internal":{
            str(d):stats([r for r in group if r[2]==d]) for d in (3,30,141,470)}}
    result["cut"]=[]
    for each in (0,17.6,22,26.4,39.6,56.4):
        cap=564+3*each
        t,v=discharge(cap)
        result["cut"].append(dict(each_uF=each,total_uF=cap,cross_ms=t,V_180=v,
                  ramp_A=cap*max(SERVO)/2625))
    save("ak-power.json",result)
    print(result,flush=True)


if __name__=="__main__":
    sweep()
