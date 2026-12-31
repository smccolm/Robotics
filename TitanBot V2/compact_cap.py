"""Compact V2 turbine insert. Millimetres, wheel Z outboard."""
import math
import cadquery as cq
from deck import FAB
from mecanum_cad import tube, O, Z


def section(z,inner,outer,span,bias):
    # Smooth, closed polar section. Vane sweep increases towards the lip.
    pts=[]
    for k in range(36):
        a=2*math.pi*k/36
        t=.5+.5*math.cos(a)
        r=inner+(outer-inner)*t
        w=span*math.sin(a)*(1+.12*math.cos(a)**2)
        phi=math.radians(-4+12*t+10*t*t+bias+w)
        pts.append(cq.Vector(r*math.cos(phi),r*math.sin(phi),z))
    return cq.Wire.assembleEdges([cq.Edge.makeSpline(pts,periodic=True)])


def insert():
    p=tube(14.8,9.6,12.8,1.72).faces(">Z").edges().filter(lambda e:e.Length()>85).fillet(.32)
    p=p.union(tube(4.70,12.6,13.,1.72)).union(tube(4.,13.,13.82,3.25))
    profiles=[
        (10.4,5.95,12.55,6.1,-1.9),
        (10.70,5.63,12.96,8.9,-1.4),
        (11.52,5.38,13.27,11.1,-.9),
        (12.42,5.18,13.57,13.15,-.2),
        (13.06,4.97,13.88,15.4,.55),
    ]
    pocket=cq.Solid.makeLoft([section(*row) for row in profiles])
    print("pocket",pocket.isValid(),pocket.Volume(),flush=True)
    assert pocket.isValid()
    p=p.val().cut(*[pocket.rotate(O,Z,36*i) for i in range(10)])
    print("cut",p.isValid(),p.Volume(),flush=True)
    assert p.isValid() and len(p.Solids())==1
    edges=[e for e in p.Edges() if e.geomType()=="BSPLINE" and abs(e.Center().z-12.8)<1e-5]
    print('edges',len(edges),flush=True)
    p=p.Solids()[0].fillet(.18,edges)
    assert p.isValid() and len(p.Solids())==1 and len(edges)==10
    return p


def check_mesh(path):
    """Check binary STL winding and closure after merging coincident vertices."""
    import numpy as np
    raw=path.read_bytes()
    triangles=np.frombuffer(raw[84:],dtype=[("p","<f4",(4,3)),("tag","<i2")])["p"][:,1:,:]
    vertices,indices=np.unique(triangles.reshape(-1,3),axis=0,return_inverse=True)
    indices=indices.reshape(-1,3)
    edges=np.stack([indices,np.roll(indices,1,axis=1)],axis=-1).reshape(-1,2)
    assert len(np.unique(edges,axis=0))==len(edges)
    assert np.all(np.unique(np.sort(edges,axis=1),axis=0,return_counts=True)[1]==2)
    assert len(vertices)-len(edges)//2+len(triangles)==0  # one through bore
    print("Closed oriented STL",len(triangles),"triangles")


if __name__=="__main__":
    p=insert()
    print("insert",p.Volume(),len(p.Faces()),flush=True)
    dst=FAB/"Compact-cap.step"
    cq.exporters.export(p,str(dst))
    s=cq.importers.importStep(str(dst)).val()
    assert s.isValid() and len(s.Solids())==1 and abs(p.Volume()-s.Volume())<.02
    print('export',s.Volume(),flush=True)
    s.exportStl(str(FAB/"Compact-cap.stl"),tolerance=.002,angularTolerance=.07,relative=False)
    check_mesh(FAB/"Compact-cap.stl")
