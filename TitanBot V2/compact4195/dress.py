"""Relax free routes on a virtual loom board before cutting or animating them."""
import numpy as np
from scipy.spatial import cKDTree
import re

def dress(wires,parts):
    # Include archived jackets as stationary obstacles. Leave factory leads,
    # their formed strain reliefs and their separately tested motion intact.
    rest=[]
    elastic=[]
    for w in wires:
        p=np.array(w.get("insulation") or w.get("jacket") or w.get("outer") or w["points"],float)
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        stations=np.linspace(0,s[-1],int(np.ceil(s[-1]/.75))+1)
        rest.append(np.stack([np.interp(stations,s,x) for x in p.T],axis=1))
        elastic.append(("bend" not in w) and w["group"]!="RF")
    points=np.vstack(rest)
    base=points.copy()
    sizes=list(map(len,rest))
    ids=np.repeat(np.arange(len(rest)),sizes)
    radius=np.array([w['r'] for w in wires])[ids]
    free=np.repeat(elastic,sizes)
    free[np.r_[0,np.cumsum(sizes)[:-1]]]=False
    free[np.cumsum(sizes)-1]=False
    seg=np.flatnonzero(ids[1:]==ids[:-1])
    mid=np.flatnonzero(ids[2:]==ids[:-2])+1
    lengths=np.linalg.norm(points[seg+1]-points[seg],axis=1)[:,None]
    # Simple placement envelopes during routing only. The independent
    # verifier reads actual triangle surfaces and the drilled PCB profiles.
    boxes=[]
    for n,_,_,_,_,low,step,*_ in parts:
        if re.match(r"^Base/(M1.6x5|M3x8_5[34]|ACM|Tool_column|Local_reservoir|MG90D_shell|Permit_pillar|M4x25|Monitor_PCB|R2850_PCB)|^Post/|^AG_._Board|^Plug_|^Header_|^([FR][LR])/PH (header|plug)|^Servo/AA01_(laminate|J3_1|U02)|^AW[LR]_(card|bias|component|DRV)|^Dock/\w+/(-1|1|keeper)$|^Decoder/./(J[2-5]|ZH\d)$|^Permit/Permit_PCB|^Thermal/Q01|^AF01$",n):
            boxes.append([low,np.add(low,np.multiply(step,65535))])
    centers=np.mean(boxes,axis=1)
    half=np.diff(boxes,axis=1)[:,0]/2
    distances=np.maximum(np.abs(base[:,None]-centers)-half,0)
    ii,jj=np.nonzero((distances.max(axis=2)<4.5)&free[:,None])
    del distances
    # Prevent constraint impulses at a fixed crimp from deflecting its exit.
    weight=np.concatenate([np.minimum(1,np.minimum(np.arange(n),np.arange(n)[::-1])*.34) for n in sizes])
    weight*=free
    def add(F,idx,c):
        for axis in range(3):
            F[:,axis]+=np.bincount(idx,c[:,axis],minlength=len(F))
    for it in range(220):
        if it%6==0:
            a,b=cKDTree(points).query_pairs(2.7,output_type="ndarray").T
            mask=((ids[a]!=ids[b])|(b-a>5))&(free[a]|free[b])
            a,b=a[mask],b[mask]
        F=(base-points)*.004
        # Low-order bending energy and a soft length constraint. Routing
        # may use spare wire, subject to the unchanged per-circuit cut check.
        bend=(points[mid-1]+points[mid+1]-2*points[mid])*.176
        F[mid]+=bend
        F[mid+1]-=.5*bend
        F[mid-1]-=.5*bend
        edge=points[seg+1]-points[seg]
        force=edge*(1-lengths/np.maximum(1e-7,np.linalg.norm(edge,axis=1,keepdims=True)))*.26
        F[seg]+=force
        F[seg+1]-=force
        u=points[a]-points[b]
        dist=np.maximum(1e-6,np.linalg.norm(u,axis=1))
        gap=np.maximum(0,radius[a]+radius[b]+.35-dist)
        push=u*(gap*.14/dist)[:,None]
        add(F,a,push)
        add(F,b,-push)
        # Closest point on (or shortest way out of) each placement envelope.
        offset=points[ii]-centers[jj]
        dist=np.abs(offset)-half[jj]
        axis=dist.argmax(axis=1)
        k=np.arange(len(ii))
        strength=np.maximum(0,radius[ii]+.33-dist[k,axis])
        force=np.zeros_like(offset)
        force[k,axis]=np.sign(offset[k,axis])*strength*.19
        add(F,ii,force)
        points+=weight[:,None]*np.clip(F,-.13,.13)
    for w,p,change in zip(wires,np.split(points,np.cumsum(sizes)[:-1]),elastic):
        if change:
            w["points"]=p.round(5).tolist()
            w["mm"]=round(float(np.linalg.norm(np.diff(w["points"],axis=0),axis=1).sum()),2)
