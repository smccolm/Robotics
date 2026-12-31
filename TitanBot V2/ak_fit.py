"""AK01 clearance against the as-displayed robot and full jaw sweeps."""
import json
import numpy as np
from design import OUT,table,save
from deck import FAB
from compact_fit import surface
from ak_board import SITES


def check():
    geometry=json.loads((OUT/"af-model.json").read_bytes())["parts"]
    buf=(FAB/"compact.bin").read_bytes()
    def mesh(row):
        n,g,c,nv,nt,lo,step,off,idx=row
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+lo
        t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx).reshape(-1,3)
        return v,t
    def distance(lo,hi,a,b):
        return np.linalg.norm(np.maximum(0,np.maximum(a-hi,lo-b)),axis=-1)
    # Rigid bounding boxes for the boards and silicone. Jacket continuations
    # are covered by the full untrimmed wire scan. Check faces, not giant
    # bounding boxes around the servo flanges.
    boxes={}
    for station,(x,y,z) in SITES.items():
        boxes[station]=(np.array([x-2.7,y-3.1,z-.78]),np.array([x+2.7,y+3.1,z+3.6]))
    # Check the nearby signal boots against the actual bypass solids.
    # The axis-aligned envelope includes the space beside the solder mask.
    from compact_ends import joints
    from ak_cad import details
    ws=json.loads((OUT/"af-wires.json").read_bytes())
    boots={key:body for w in ws if w["name"] in ("W042","W045","W048")
           for key,body,_ in joints(w) if key.endswith("_B")}
    tap=list(details())
    fixed=[]
    moving=[]
    for row in geometry:
        n=row[0]
        if n.startswith("AK_"):continue
        v,t=mesh(row)
        if n.startswith("Jaws/"):
            sign=-1 if v[:,1].mean()<0 else 1
            moving.append((n,v,t,sign))
            continue
        for tag,(a,b) in boxes.items():
            d=distance(v.min(0),v.max(0),a,b)
            if d>4:continue
            d=distance(v[t].min(1),v[t].max(1),a,b).min()
            if n in boots:
                d=min(boots[n].distance(body.translate(SITES[tag])) for _,body,_ in tap)
            fixed.append([tag,n,d])
    table(OUT/"ak-station.csv","station other bound_mm".split(),fixed)
    print("fixed",min(fixed,key=lambda r:r[-1]),flush=True)
    # Evaluate the full jacket geometry, keeping a bound on intersample
    # motion. Only upper parts of the harness can approach the fingers.
    samples=[]
    for i,w in enumerate(ws):
        p=np.array(w["points"])
        if p[:,2].max()<61 or p[:,0].max()<100:continue
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
        pts=np.column_stack([np.interp(np.linspace(0,s[-1],int(s[-1]/.10)+2),s,k) for k in p.T])
        near=pts[(pts[:,0]>100)&(pts[:,2]>61)&(pts[:,2]<88)]
        if len(near):samples.append(np.c_[near,np.full(len(near),i),np.full(len(near),w['r'])])
    samples=np.vstack(samples)
    rows=[]
    inc=.25
    for name,v,t,sign in moving:
        # CAD fingers turn around vertical shafts at x116, y +/-22.
        o=np.array([116,sign*22,0])
        radius=np.linalg.norm((v-o)[:,:2],axis=1).max()
        allowance=2*radius*np.sin(np.radians(inc)/4)
        shape=surface(v,t.ravel())
        low,high=v.min(0),v.max(0)
        for angle in np.arange(-10,13.001,inc):
            theta=np.radians(-sign*angle)
            c,s=np.cos(theta),np.sin(theta)
            R=np.array([[c,-s,0],[s,c,0],[0,0,1]])
            q=(v-o)@R.T+o
            a=q[t].min(1);b=q[t].max(1)
            board=min(distance(a,b,u,w).min() for u,w in boxes.values())
            x=(samples[:,:3]-o)@R+o
            mask=distance(low,high,x,x)<=3.1
            gap=2.
            source="outside"
            if np.any(mask):
                j=np.where(mask)[0]
                d=np.array([shape.EvaluateFunction(p) for p in x[j]])-samples[j,4]
                k=d.argmin()
                if d[k]<gap:gap=d[k];source=ws[int(samples[j[k],3])]["name"]
            rows.append([name,angle,board,source,gap,allowance,board-allowance-.006,gap-allowance-.056])
    table(OUT/"ak-sweep.csv","part jaw_deg board_mm wire jacket_mm arc_mm board_margin_mm jacket_margin_mm".split(),rows)
    print("board",min(rows,key=lambda r:r[-2]),flush=True)
    print("cable",min(rows,key=lambda r:r[-1]),flush=True)
    report=dict(station=min(r[-1] for r in fixed),jaw_to_board=min(r[-2] for r in rows),
               jaw_to_wire=min(r[-1] for r in rows),samples=len(rows),degrees=[-10,13])
    save("ak-fit.json",report)


if __name__=="__main__":
    check()
