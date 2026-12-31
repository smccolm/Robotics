"""AT · Shared AF01 deck with two AG01 converters. No sensor or hardware I/O."""
from functools import lru_cache
from pathlib import Path
import json
import numpy as np

DATA=Path(__file__).resolve().parent/"results/at-model.json"
# Characteristic area assigned to the rear converter pair, NOT the full deck.
AREA=.0028
DECK_C=8.4
MODULE_C=.18
LABELS=("logic_die","servo_die","deck","logic_pad","servo_pad","L1","L2","S1","S2")


@lru_cache(None)
def reduced(layout):
    d=json.loads(DATA.read_bytes())["models"][layout]
    return tuple(np.array(d[k]) for k in ("K","air","port","read","g"))


@lru_cache(128)
def system(layout,h,package,spread):
    """Symmetric system in sqrt(capacity)*temperature coordinates.

    The package-to-pad resistance and mass are sensitivities. The last
    source allows independent loading of the shared deck by the motor card.
    """
    base,air,port,read,g=reduced(layout)
    n=len(base)
    N=2*n+3
    mat=np.zeros((N,N))
    sense=np.zeros((9,N))
    cap=np.ones(N)
    cap[-3:]=(MODULE_C,MODULE_C,DECK_C*spread)
    mat[-1,-1]=2*g+AREA*spread*(10+h)
    u,link=port.T
    sense[:3,-3:]=np.eye(3)
    for k in range(2):
        sub=slice(n*k,n*k+n)
        mat[sub,sub]=base+h*air
        mat[sub,-1]=mat[-1,sub]=-link
        # One module junction, distributing heat over all four PGND lands.
        v=np.zeros(N)
        v[sub]=u
        v[-3+k]=-1
        mat+=np.outer(v,v)/package
        sense[3+k,sub]=u
        sense[5+2*k:7+2*k,sub]=read[2*k:2*k+2]
    mat/=np.sqrt(np.outer(cap,cap))
    sense/=np.sqrt(cap)
    rates,modes=np.linalg.eigh((mat+mat.T)*.5)
    assert rates.min()>0
    return rates,modes,sense


@lru_cache(128)
def transition(h,dt=.01,layout="revised",package=12.,spread=1.):
    rates,modes,sense=system(layout,h,package,spread)
    # Exact zero-order hold, without resetting the stored heat on fan changes.
    decay=np.exp(-dt*rates)
    rise=-np.expm1(-dt*rates)/rates
    return (modes*decay)@modes.T,(modes*rise)@(modes.T@sense[:3].T),sense


def steady(heat,h,layout="revised",package=12.,spread=1.):
    rates,modes,sense=system(layout,h,package,spread)
    a=sense@modes
    return (a/rates)@a[:3].T@heat


class Pair:
    def __init__(self,ambient,layout="revised",package=12.,spread=1.):
        self.ambient=float(ambient)
        self.design=(layout,package,spread)
        self.z=np.zeros(len(system(layout,40,package,spread)[0]))
        self.temps=np.full(len(LABELS),float(ambient))

    def advance(self,heat,h,dt=.01):
        a,b,c=transition(h,dt,*self.design)
        self.z=a@self.z+b@heat
        self.temps=c@self.z+self.ambient
        return self.temps
