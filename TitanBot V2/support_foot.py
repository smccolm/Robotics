"""AB support under the 50 g token. All drawing dimensions are in mm."""
from dataclasses import dataclass
from xml.etree.ElementTree import SubElement as add
import numpy as np

from design import LEDGE_LEN, LEDGE_REACH, LEDGE_TOP, SHOE_SECTIONS


@dataclass(frozen=True)
class Foot:
    root: float = 11.1  # proximal edge, at x=43 relative to horn
    tip: float = 9.0    # distal edge, at x=57
    stand: float = 6.0

    def outline(self,s):
        h=LEDGE_LEN/2
        return [(-h,-s*3.5),(h,-s*3.5),(h,-s*self.tip),(-h,-s*self.root)]

    def mass(self,side,radius):
        # Integrate the extra toe as 32 strips. Preserve the earlier finger,
        # horn and pad approximation and its fitted rotary armature.
        h=LEDGE_LEN/2
        dx=2*h/32
        x=np.linspace(-h+dx/2,h-dx/2,32)
        reach=self.root+(x+h)*(self.tip-self.root)/(2*h)
        dy=reach-LEDGE_REACH
        dm=dx*dy*2*1.01e-6
        xyz=np.stack((x+radius-h,-side*(reach+LEDGE_REACH)/2,
                      np.full_like(x,LEDGE_TOP-1)),axis=1)*.001
        mass=.006+sum(dm)
        c0=np.array([.03083,0,-.0016])
        com=(.006*c0+dm@xyz)/mass
        I=np.diag([2e-7,2.22e-6,2.10e-6])
        def shift(m,p):
            return m*((p@p)*np.eye(3)-np.outer(p,p))
        I+=shift(.006,c0-com)
        for mi,p,w in zip(dm,xyz,dy):
            dims=np.array([dx,w,2])*.001
            I+=shift(mi,p-com)+np.diag(mi/12*(dims@dims-dims**2))
        return mass,com,I

    def attach(self,root,arm,i,s,radius,vec):
        mass,com,I=self.mass(s,radius)
        a=arm.find("inertial")
        del a.attrib["diaginertia"]
        a.set("mass",str(mass))
        a.set("pos",vec(*com))
        a.set("fullinertia",vec(*I.diagonal(),I[0,1],I[0,2],I[1,2]))
        asset=root.find("asset")
        if asset is None:
            asset=add(root,"asset")
        key=f"toe{i}"
        vertices=[v*.001 for z in SHOE_SECTIONS[-1][2:] for x,y in self.outline(s)
                  for v in (x,y,z-LEDGE_TOP+1)]
        add(asset,"mesh",name=key,vertex=vec(*vertices))
        add(arm,"geom",name=f"shoe{i}_2",type="mesh",mesh=key,
            pos=vec((radius-LEDGE_LEN/2)*.001,0,(LEDGE_TOP-1)*.001),
            priority="3",friction=".35 .0001 .0001",contype="8",conaffinity="21")


AB=Foot()
