"""AD motor saddle. Millimetres relative to the nominal 15.15 mm axle height."""
from dataclasses import dataclass
from math import floor,isfinite
from xml.etree.ElementTree import SubElement
import numpy as np

ORDER=("FL","FR","RL","RR")
SIGNS=(1,-1,-1,1)
STEP=.025
BUDGET=.008   # kg of added mount mass per motor, including manufacturing allowance
NOMINAL=.95   # lower shoe
POCKET=.205   # relief at the nominal motor height
PAD=.855      # selected 1.14 mm stock at 25% compression
SHAFT=15.15


def grade(values):
    """Select a diagonal correction using four measured loaded projections."""
    if len(values)!=4 or not all(isfinite(v) and 13.5<=v<=16.5 for v in values):
        raise ValueError("Need four loaded floor-to-keel readings in mm, FL FR RL RR")
    twist=sum(v*s for v,s in zip(values,SIGNS))/4
    code=(1 if twist>=0 else -1)*floor(abs(twist)/STEP+.5+1e-10)
    if abs(code)>4:
        raise ValueError("Reseat or rematch the wheels. The required correction exceeds 100 um.")
    return code


@dataclass(frozen=True)
class Level:
    code: int
    realized: tuple=()
    kg: float=BUDGET

    def __post_init__(self):
        if type(self.code) is not int or abs(self.code)>4:
            raise ValueError("Invalid AD grade")
        if len(self.offsets)!=4 or not all(isfinite(v) and abs(v)<=.2 for v in self.offsets):
            raise ValueError("Invalid AD mounting error")
        if not 0<self.kg<=.02:
            raise ValueError("Invalid AD mass")

    @property
    def offsets(self):
        return self.realized or tuple(STEP*self.code*s for s in SIGNS)

    def attach(self,chassis,vec):
        for tag in ORDER:
            # Conservative mass allowance centered between the two new parts.
            u=1 if tag[0]=="F" else -1
            v=1 if tag[1]=="L" else -1
            p=SubElement(chassis,"body",name="AD_"+tag,pos=vec(.076*u,.0255*v,.007))
            x,y,z=.045,.036,.027
            SubElement(p,"inertial",mass=str(self.kg),pos="0 0 0",diaginertia=vec(*(
                self.kg*(a*a+b*b)/12 for a,b in ((y,z),(x,z),(x,y)))))


def fit(wheels,seed,*,error=.010,settle=.008,kg=BUDGET):
    """Simulate readings with a master shoe, then independent seating errors."""
    rng=np.random.default_rng(seed+271039)
    projection=np.array([30-SHAFT+w.dr for w in wheels])
    readings=projection+rng.uniform(-error,error,4)
    try:
        code=grade(readings)
        ok=True
    except ValueError:
        code=0  # count an unserviceable kit as failed, still run its diagnostic
        ok=False
    actual=STEP*code*np.array(SIGNS)+rng.uniform(-settle,settle,4)
    return Level(code,tuple(actual),kg),readings,ok
