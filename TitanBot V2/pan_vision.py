"""Bench projection check in the same AM coordinate system as the browser.
Report target locations and the closest jaw edges as optimistic visibility
bounds. No correction for obscuration, lens distortion or physical board tilt.
"""
import json
import numpy as np
from design import OUT,table
from rig import base
from pan_route import rotation,point


def check():
    data=json.loads((OUT/"am-motion.json").read_bytes())
    parts=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    limits={}
    for n,g,c,nv,nt,lo,step,off,idx in parts:
        if n in ("Jaws/AB01_finger_1","Jaws/AB02_finger_1"):
            limits[n]=np.array([lo,np.array(lo)+np.array(step)*65535])
    assert len(limits)==2
    rows=[]
    for degrees in (50,62,75):
        half=np.tan(np.radians(degrees/2))
        for frame in data["frames"]:
            angle=frame["deg"]
            axes=rotation(angle)
            origin=point(data["eye"],angle)
            # Positive Y is to the left. Min/max of a linear projection
            # onto a frustum plane are attained at a corner of each box.
            def project(p):
                forward,left,up=(np.array(p)-origin)@axes
                if forward<=0:return None
                return .5-.5*left/(half*forward),.5-.5*up/(.75*half*forward)
            # Best possible vertical margin to the lower plane anywhere on
            # either jaw box. A negative result rules both entire boxes out.
            normal=axes@np.array([.75*half,0.,1.])
            best=max((np.where(normal>0,hi,lo)-origin)@normal for lo,hi in limits.values())
            for i,(x,y,w,d,h) in enumerate(base.BLOCKS[4:]):
                xyz=np.array([x,y,h/2])*1000
                # Use the face most nearly normal to the sight line.
                k=np.argmax(abs(xyz[:2]-origin[:2]))
                xyz[k]+=np.sign(origin[k]-xyz[k])*500*(w,d)[k]
                pixel=project(xyz)
                inside=pixel is not None and all(0<=q<=1 for q in pixel)
                rows.append([degrees,angle,i+1,int(inside),*(pixel or ("","")),best,origin[2]/(.75*half)])
    assert all(r[6]<0 for r in rows if r[0]==62)
    assert any(r[:4]==[62,0,1,1] for r in rows)
    assert any(r[:4]==[62,36,4,1] for r in rows)
    table(OUT/"am-view.csv","hfov_deg pan_deg target center_in_frame u v jaw_plane_mm floor_projection_mm".split(),rows)
    for degrees in (50,62,75):
        r=[p for p in rows if p[0]==degrees]
        print(degrees,max(p[6] for p in r),r[0][7],sum(p[3] for p in r))


if __name__=="__main__":
    check()
