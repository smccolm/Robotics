"""AJ01. Passive incremental model from the deck multiport, us, uF, uH, V, A.
The forced current response is a sensitivity, not a TI controller model.
"""
from functools import lru_cache
from itertools import product
from math import log
import numpy as np
from scipy.linalg import expm
from compact_bus import network,solve,SOURCE_R,LEAK
from ag_profile import SERVO,LOGIC
from design import OUT,table,save
from drain_study import HOLD,CLOSE,RMAX

HOT=dict(pack=.15,contact=.02,servo_contact=.02,foil=.8)
DELAY=(0,.5,1,2,4,8)
SPLITS=np.array([[1.5,.75,.75],[.75,1.5,.75],[.75,.75,1.5],[1.,1.,1.]])/3
LABELS=("PAN","JAW_R","JAW_L","balanced")


@lru_cache(None)
def copper():
    rows=network(**HOT)[0]
    z=-rows[np.ix_([19,20,4,5,6],[14,15,7,8,9])]
    # Regulator port is replaced with a commanded current and an output capacitor.
    r=z-SOURCE_R
    assert np.allclose(r,r.T) and np.linalg.eigvalsh(r).min()>0
    assert np.allclose(rows[22,[14,15,7,8,9]],-SOURCE_R)
    return r


@lru_cache(None)
def bias(fitted,high,delta=0.,index=0,leak=0.):
    s=SERVO[-1 if high else 0]
    q=solve(11.2,1.54,2.30,delta*SPLITS[index]+leak,(s/9800+1e-6,)*3,3*(s-.9)/489,
            drive=3.432,servo=s,logic_v=max(LOGIC) if high else min(LOGIC),eff=.85,eta_vm=.85,
            reservoir_A=LEAK if fitted else 0.,**HOT)
    base=np.array([q["source_servo_V"],*q["reservoir_V"],*q["servos"]])
    return base if fitted else base[[0,3,4,5]]


def circuit(bulk,ceramic,downstream,mult,loops=None):
    r=copper() if bulk else copper()[2:,2:]
    # Shared deck, switched flying pair, radial leads and individual leads.
    n=len(r)
    tap=np.r_[np.zeros(n-3),np.ones(3)]
    arms=np.array([.012]*(n-3)+[.105,.085,.115])
    inductance=mult*(.030+.022*np.outer(tap,tap)+np.diag(arms))
    if loops is not None:
        inductance[-3:,-3:]+=mult*(loops-np.diag(arms[-3:]))
    c=np.array([ceramic]+[bulk/2]*(n-3)+[downstream/3]*3)
    e=np.array([.010]+[.007]*(n-3)+[.040]*3)
    return r,inductance,c,e


def response(bulk,ceramic,downstream,mult=1.,dt=.025,loops=None):
    r,L,c,e=circuit(bulk,ceramic,downstream,mult,loops)
    n=len(r)
    # A branch current leaves the regulator node and enters one endpoint.
    D=np.vstack((-np.ones(n),np.eye(n)))
    li=np.linalg.inv(L)
    C=np.diag(1/c)
    E=np.diag(e)
    # states = capacitor voltages then branch currents. Inputs are signed
    # external currents at all nodes. Vterminal = Vcap + ESR * Icap.
    A=np.block([[C*0,C@D],[-li@D.T,-li@(r+D.T@E@D)]])
    B=np.vstack((C,-li@D.T@E))
    h=len(A)
    # Exact integration for piecewise linear input ramps over one sample.
    M=np.zeros((h+2*len(c),)*2)
    M[:h,:h]=A
    M[:h,h:h+len(c)]=B
    M[h:h+len(c),h+len(c):]=np.eye(len(c))
    F,U,W=np.split(expm(dt*M)[:h],[h,h+len(c)],axis=1)
    t=np.arange(round(50/dt)+1)*dt
    # Unit total load change in 1 us. After the specified dead time the
    # converter changes current over 2 us. No subsequent recharge credited.
    # Compute each independent forcing once before combining the columns.
    u=np.zeros((len(t),len(c),3+len(DELAY)))
    u[:,-3:,:3]=-np.minimum(t,1.)[:,None,None]*np.eye(3)
    u[:,0,3:]=np.clip((t[:,None]-DELAY)/2,0,1)
    x=np.zeros((h,u.shape[-1]))
    v=np.zeros_like(u)
    for k in range(1,len(t)):
        x=F@x+U@u[k-1]+W@((u[k]-u[k-1])/dt)
        v[k]=x[:n+1]+E@(D@x[n+1:]+u[k])
    return t,v


def waves(t,v,bulk,delta,index,delay):
    a=v[:,:,3+DELAY.index(delay)]+v[:,:,:3]@SPLITS[index]
    # Rising from zero load. Releasing from a DC operating point at delta.
    # Each pre-edge voltage includes a fresh solution of the shared returns
    # at the applicable input power. Freeze input currents during the edge.
    return bias(bool(bulk),False)+delta*a,bias(bool(bulk),True,delta,index)-delta*a


def envelope(bulk,ceramic,downstream,mult):
    t,v=response(bulk,ceramic,downstream,mult)
    for delta,delay in product((.5,1.5,3.),DELAY):
        pair=[waves(t,v,bulk,delta,j,delay) for j in range(4)]
        low=min(a[:,-3:].min() for a,b in pair)
        high=max(b.max() for a,b in pair)
        yield [bulk,ceramic,downstream,mult,delta,delay,low,high,int(low>=4.8 and high<=5.5)]


def limits():
    # Charge before enabling U7. Assume linear 90% ramp and no actuator draw.
    start=(2*560*1.2+2*47*1.2)*.9*max(SERVO)/3500+2*LEAK
    def cut(cap):
        floor=.007*RMAX
        return HOLD+CLOSE+RMAX*cap/1000*log((max(SERVO)+7*CLOSE/cap-floor)/(.5-floor))
    return dict(start_A=start,cut_ms=cut(564),wrong_side_ms=cut(564+2*560*1.2))


def build():
    data=[]
    for b,c,d,m in product((0,896,1344),(25,50,75),(3,30,141,470),(1,2)):
        data.extend(envelope(b,c,d,m))
    table(OUT/"aj-step.csv","pair_uF source_uF load_uF L_scale step_A delay_us min_terminal_V max_node_V inside".split(),data)
    result=limits()
    result["R_mOhm"]=(1000*copper()).tolist()
    result["groups"]=[]
    for b,d,m in product((0,896,1344),(3,30,141,470),(1,2)):
        rows=[x for x in data if (x[0],x[2],x[3])==(b,d,m)]
        result["groups"].append(dict(pair_uF=b,load_uF=d,L_scale=m,
            cases=len(rows),passed=sum(x[-1] for x in rows),
            low=min(x[-3] for x in rows),high=max(x[-2] for x in rows)))
        print(b,d,m,sum(x[-1] for x in rows),round(min(x[-3] for x in rows),4),round(max(x[-2] for x in rows),4))
    save("aj-power.json",result)
    print(limits())


if __name__=="__main__":
    build()
