"""AT · Shared AF01 deck with two AG01 converters. No sensor or hardware I/O."""
from functools import lru_cache
from pathlib import Path
from typing import NamedTuple
import json
import numpy as np

DATA=Path(__file__).resolve().parent/"results/at-model.json"
# Characteristic area assigned to the rear converter pair, NOT the full deck.
AREA=.0028
DECK_C=8.4
MODULE_C=.18
LABELS=("logic_die","servo_die","deck","logic_pad","servo_pad","L1","L2","S1","S2")


class Cooler(NamedTuple):
    # Logic ONLY. Temperatures at the top and molded-to-junction path
    # are unknown. Never substitute TI's psi_JT characterization number.
    top:float=30.
    contact:float=1.          # wetted fraction, zero for lost bond
    exchange:float=.75        # fraction of external area seeing h
    card:float=.70            # remaining top convection on the logic PCB

    interface:float=3.2/.18 # interface thermal resistance at full contact, K/W
    dual:bool=False          # second independent sink on the servo module

    def conductance(self):
        return self.contact/(self.contact*self.top+self.interface)

# 10 square base, 2 mm sides, less tape, plus 9 round pins. Pin tips
# replace the same area of the base, which therefore needs no correction.
EXPOSED=(2*100+4*20-18+9*np.pi*2.30*4.50)*1e-6
SINK_C=.90    # J/K, 1 g aluminum
FITTED=Cooler()


@lru_cache(None)
def reduced(layout):
    d=json.loads(DATA.read_bytes())["models"][layout]
    return tuple(np.array(d[k]) for k in ("K","air","port","read","g"))


@lru_cache(128)
def system(layout,h,package,spread,cooler=None):
    """Symmetric system in sqrt(capacity)*temperature coordinates.

    The package-to-pad resistance and mass are sensitivities. The last
    source allows independent loading of the shared deck by the motor card.
    """
    base,air,port,read,g=reduced(layout)
    n=len(base)
    sinks=0 if cooler is None else 1+int(cooler.dual)
    N=2*n+3+sinks
    mat=np.zeros((N,N))
    sense=np.zeros((9+sinks,N))
    cap=np.ones(N)
    cap[-3:]=(MODULE_C,MODULE_C,DECK_C*spread)
    mat[-1,-1]=2*g+AREA*spread*(10+h)
    u,link=port.T
    sense[:3,-3:]=np.eye(3)
    for k in range(2):
        sub=slice(n*k,n*k+n)
        flow=cooler.card if k<sinks else 1.
        mat[sub,sub]=base+h*flow*air
        mat[sub,-1]=mat[-1,sub]=-link
        # One module junction, distributing heat over all four PGND lands.
        v=np.zeros(N)
        v[sub]=u
        v[-3+k]=-1
        mat+=np.outer(v,v)/package
        sense[3+k,sub]=u
        sense[5+2*k:7+2*k,sub]=read[2*k:2*k+2]
    if cooler is not None:
        assert min(cooler.top,cooler.exchange)>0 and 0<=cooler.contact<=1 and 0<=cooler.card<=1
        for k in range(sinks):
            location=-4-k
            cap[location]=SINK_C
            sense[9+k,location]=1.
            mat[location,location]=h*cooler.exchange*EXPOSED
            # The interface links the junction and the aluminum mass, in
            # parallel to the existing path through the four ground lands.
            v=np.zeros(N)
            v[location]=-1.
            v[-3+k]=1.
            mat+=cooler.conductance()*np.outer(v,v)
    mat/=np.sqrt(np.outer(cap,cap))
    sense/=np.sqrt(cap)
    rates,modes=np.linalg.eigh((mat+mat.T)*.5)
    assert rates.min()>0
    return rates,modes,sense


@lru_cache(128)
def transition(h,dt=.01,layout="revised",package=12.,spread=1.,cooler=None):
    rates,modes,sense=system(layout,h,package,spread,cooler)
    # Exact zero-order hold, without resetting the stored heat on fan changes.
    decay=np.exp(-dt*rates)
    rise=-np.expm1(-dt*rates)/rates
    return (modes*decay)@modes.T,(modes*rise)@(modes.T@sense[:3].T),sense


def steady(heat,h,layout="revised",package=12.,spread=1.,cooler=None):
    rates,modes,sense=system(layout,h,package,spread,cooler)
    a=sense@modes
    return (a/rates)@a[:3].T@heat


class Pair:
    def __init__(self,ambient,layout="revised",package=12.,spread=1.,cooler=None):
        self.ambient=float(ambient)
        self.design=(layout,package,spread,cooler)
        self.z=np.zeros(len(system(layout,40,package,spread,cooler)[0]))
        self.temps=np.full(len(LABELS)+(0 if cooler is None else 1+int(cooler.dual)),float(ambient))

    def advance(self,heat,h,dt=.01):
        a,b,c=transition(h,dt,*self.design)
        self.z=a@self.z+b@heat
        self.temps=c@self.z+self.ambient
        return self.temps
