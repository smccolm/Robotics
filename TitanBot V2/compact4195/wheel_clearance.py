"""Continuous lower bounds against full rotations, including intermediate poses."""
import numpy as np
from .service_motion import DOCKS,CORNERS

# The removable P60 extends 14.18 mm inboard. Preserve extra margin
# on the chassis-side swept cylinder for tolerances and quantisation.
INBOARD = 46.17


def distance(x,y,z):
    # Each full wheel sits inside a round half-infinite cylinder. Round out
    # the envelope for mesh quantisation. The shaft itself is checked as CAD.
    axial=np.maximum(0,INBOARD-y)
    radial=np.maximum(0,np.hypot(60.4-x,z-15.2)-30.01)
    return np.hypot(axial,radial)

def sweep(plan,blob,wires,parts):
    from .check_service import solids,at
    from .flex import jacket
    groups=plan["groups"]
    labels={n:k for k,v in groups.items() for n in v}
    hardware={}
    wheels={k+suffix for k in CORNERS for suffix in (".wheel",".retainer")}
    check=[p for p in parts if p[0].startswith(("Bank/","Dock/")) or labels[p[0]] in wheels]
    for name,v,f in solids(check):
        group=labels[name]
        if group in wheels:
            sx=1 if group[0]=="F" else -1
            sy=1 if group[1]=="L" else -1
            z=15.1 if sx*sy==1 else 15.2
            assert (sy*v[:,1]).min()>=INBOARD
            assert np.hypot(v[:,0]-sx*60.4,v[:,2]-z).max()<=30.01
            assert all(s["move"].get(group,[0,0,0])[1]*sy>=0 and
                       s["move"].get(group,[0,0,0])[::2]==[0,0] for s in plan["steps"])
            continue
        # Bound whole triangles, including intermediate positions of each
        # translation, by their closest possible X, Y and Z coordinates.
        tri=v[f]
        x=np.max(tri[:,:,0],axis=1)
        x=np.clip(60.4,np.min(tri[:,:,0],axis=1),x) if tri[:,:,0].min()>0 else -np.clip(-60.4,np.min(tri[:,:,0],axis=1),x)
        y=np.abs(tri[:,:,1]).max(axis=1)
        z=tri[:,:,2].min(axis=1)
        assert z.min()>15.2
        gap=float(distance(x,y,z).min())
        for s in plan["steps"]:
            if group not in s["move"]:continue
            dx,dy,dz=s["move"][group]
            assert dx==0 and dz>=0
            y+=abs(dy)
            gap=min(gap,float(distance(x,y,z).min()))
            z+=dz
        hardware[name]=round(gap,4)
    # Bound the bilinear segment sweep over adjacent animation knots by
    # the four corner points of its convex hull, then subtract jacket radius.
    data=np.frombuffer(blob,"<f4").astype(float)
    installed={}
    service={}
    for w in wires:
        if w["group"] not in DOCKS:continue
        name=w["name"]
        p=jacket(w)
        def bound(a,b):
            xy=np.maximum(np.abs(a[:,:2]),np.abs(b[:,:2]))
            x,y=np.maximum(xy[1:],xy[:-1]).T
            z=np.minimum(a[:,2],b[:,2])
            return float(distance(np.minimum(x,60.4),y,np.minimum(z[1:],z[:-1])).min()-w["r"])
        origin=np.zeros(3)
        gap=bound(p,p)
        installed[name]=round(gap,4)
        for step in plan["steps"]:
            travel=np.array(step["move"].get(plan["anchors"][name][0],[0,0,0]))
            track=step["curves"].get(name)
            if track:
                a=p+origin
                for t,off in track[1:]:
                    p=data[off:off+p.size].reshape(p.shape)
                    b=p+origin+t*travel
                    gap=min(gap,bound(a,b))
                    a=b
            elif travel.any():
                gap=min(gap,bound(p+origin,p+origin+travel))
            origin+=travel
        service[name]=round(gap,4)
    assert len(installed)==20 and min(hardware.values())>=20 and min(service.values())>0
    return dict(hardware=hardware,installedJackets=installed,movingJackets=service)
