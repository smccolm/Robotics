"""Supported plain journal for trial 3, local Z along the O03 screw."""
import numpy as np
from scipy.linalg import solve
from mecanum_cad import tube
from .landing_cad import export,load,OUT

LENGTH=13.80
ID=1.015
RAD=1.80
LAND=13.98
BUSH=1.818
BORE=2.075
THICK=.132

def parts():
    # Keep the existing six keyed faces and the end-seat diameters.
    core=load('O04').cut(tube(BORE,-13,13).val())
    sleeve=tube(RAD,-LENGTH,LENGTH,ID).edges('%Circle').chamfer(.025).val()
    bush=tube(2.50,-1.2,1.2,BUSH).edges('%Circle').chamfer(.045).val()
    washer=tube(2.38,-THICK/2,THICK/2,ID).edges('%Circle').chamfer(.015).val()
    return dict(L15=core,L16=sleeve,L17=bush,L18=washer)

def group():
    return [load('L15'),load('L16'),
           *(load('L17').translate((0,0,s*12.6)) for s in (-1,1)),
           *(load('L18').translate((0,0,s*13.89)) for s in (-1,1))]

if __name__=="__main__":
    for tag,solid in parts().items():export(tag,solid)

def influence(x,y,left,right,ei):
    # Exact Euler-Bernoulli point compliance on a simple span.
    a=np.minimum(x[:,None],y)-left
    b=right-np.maximum(x[:,None],y)
    span=right-left
    return a*b*(span**2-a*a-b*b)/(6*ei*span)

class Bearing:
    """Two beams, two-sided clearance, distributed unilateral contact.

    The simply supported sleeve flexibility is the particular integral.
    Two free rigid-body modes enforce sleeve equilibrium. No supports are
    added at the sleeve ends. A compliant line law regularizes edge load.
    """
    def __init__(self,n=91,k=100000.):
        self.z=z=np.linspace(-LENGTH,LENGTH,n)
        self.w=w=np.full(n,z[1]-z[0])
        w[[0,-1]]*=.5
        self.P=np.column_stack((np.ones(n),z/LENGTH))
        self.k=k*w
        self.j=1.992/2
        self.pin_I=np.pi*self.j**4/4
        self.tube_I=np.pi*(RAD**4-ID**4)/4
        self.gap=ID-self.j
        self.x=np.array([-12.6,12.6])
        self.station=np.vstack([np.ones(2),self.x/LENGTH])
        self.Gp=influence(z,z,-15.03,14.90,190000*self.pin_I)
        self.Gs=influence(z,z,-LENGTH,LENGTH,190000*self.tube_I)
        self.cross=influence(z,self.x,-LENGTH,LENGTH,190000*self.tube_I)
        self.J=self.Gp+self.Gs
        self.response=np.linalg.inv(self.J)
        self.D=np.column_stack((np.eye(n),-self.P))
        self.A=self.D.T@self.response@self.D

    def solve(self,loads):
        n=len(self.z)
        fi=self.cross@loads
        target=self.station@loads
        y=np.r_[self.P@np.array([np.sign(target[0])*self.gap,0]),np.zeros(2)]
        rhs=self.D.T@self.response@fi
        rhs[-2:]+=target
        def energy(y):
            over=np.maximum(abs(y[:n])-self.gap,0)
            return .5*y@self.A@y-rhs@y+.5*(self.k*over)@over
        for i in range(80):
            d=y[:n]
            penetration=d-np.clip(d,-self.gap,self.gap)
            q=self.k*penetration
            residual=self.A@y-rhs
            residual[:n]+=q
            if abs(residual).max()<1e-5:break
            J=self.A.copy()
            J.ravel()[0:n*(n+3):n+3]+=self.k*(abs(d)>=self.gap)
            step=solve(J,-residual,assume_a='sym')
            e=energy(y)
            rate=1.
            while rate>1e-6 and energy(y+rate*step)>e+1e-4*rate*residual@step+1e-8:
                rate*=.5
            y=y+rate*step
        else:raise ArithmeticError('No pin equilibrium')
        assert max(abs(self.P.T@q-target))<.001
        z=self.z
        moments=np.maximum(z[:,None]-z,0)@q
        outer=(target[0]*15.03+target[1]*LENGTH)/29.93
        ends=np.array([target[0]-outer,outer])
        pin_m=ends[0]*(z+15.03)-moments
        tube_m=moments-np.maximum(z[:,None]-self.x,0)@loads
        # Peak section shear and bending, conservative coincident locations.
        pin_s=max(abs(np.r_[ends,ends[0]-q.cumsum()]))
        tube_s=abs(q.cumsum()-(z[:,None]>=self.x)@loads).max()
        u=fi-self.Gs@q+self.P@y[-2:]
        rel=u-np.interp(z,self.x,np.interp(self.x,z,u))
        return dict(pin=abs(pin_m).max()*self.j/self.pin_I,
                    shear=4*pin_s/(3*np.pi*self.j**2),
                    sleeve=np.hypot(abs(tube_m).max()*RAD/self.tube_I,
                        np.sqrt(3)*2*tube_s/(np.pi*(RAD**2-ID**2))),
                    deflection=abs(rel).max(),contact=abs(q/self.w).max()/1.992,
                    residual=max(abs(self.P.T@q-target)),iterations=i)
