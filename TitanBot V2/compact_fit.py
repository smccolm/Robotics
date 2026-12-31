"""Finite-radius clearance screen against installed STEP tessellations and other cables."""
import json
from collections import defaultdict
import numpy as np
import vtk
from scipy.spatial import cKDTree
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray
from deck import OUT,FAB,table,save


def surface(v,t):
    data=vtk.vtkPolyData()
    pts=vtk.vtkPoints()
    pts.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=1))
    data.SetPoints(pts)
    cells=vtk.vtkCellArray()
    cells.SetData(numpy_to_vtkIdTypeArray(np.arange(0,t.size+1,3,dtype=np.int64),deep=1),
                  numpy_to_vtkIdTypeArray(t.astype(np.int64),deep=1))
    data.SetPolys(cells)
    test=vtk.vtkImplicitPolyDataDistance()
    test.SetInput(data)
    return test


def screen():
    runs=json.loads((OUT/"af-wires.json").read_bytes())
    # Each overmould/solder joint owns the last 1.5 mm of cable.
    pts=[]
    for w in runs:
        host=w["name"].startswith("AA1.")
        a=np.array(w["insulation"] if host else w.get("jacket",w["points"]))
        s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(a,axis=0),axis=1))]
        r=0. if host or "jacket" in w else 1.5 if w["awg"]!=38 else .7
        q=np.linspace(r,s[-1]-r,int((s[-1]-2*r)/.16)+2)
        pts.append(np.stack([np.interp(q,s,k) for k in a.T],axis=1))
    p=np.vstack(pts)
    ids=np.repeat(np.arange(len(runs)),list(map(len,pts)))
    rr=np.array([w["r"] for w in runs])
    rad=rr[ids,None]
    buf=(FAB/"compact.bin").read_bytes()
    rows=[]
    for i,x in enumerate(pts):
        tree=cKDTree(x)
        for j,y in enumerate(pts[:i]):
            d,k=tree.query(y)
            a=d.argmin()
            rows.append((runs[i]["name"],runs[j]["name"],d[a]-rr[i]-rr[j],*y[a]))
    for n,g,c,nv,nt,lo,step,off,idx in json.loads((OUT/"af-model.json").read_bytes())["parts"]:
        low=np.array(lo)
        high=low+65535*np.array(step)
        keep=((p+rad+.65>=low)&(p-rad-.65<=high)).all(axis=1)
        if not keep.any():continue
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+low
        t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx)
        dist=surface(v,t)
        for i in np.unique(ids[keep]):
            x=p[keep&(ids==i)]
            if n in ("AZ_"+runs[i]["name"]+"_A","AZ_"+runs[i]["name"]+"_B","AZ_"+runs[i]["name"]+"_sleeve"):
                # End faces touch by design. Check the swept solid against
                # both terminals directly in compact_audit instead.
                continue
            if "outer" in runs[i] and n.startswith("AK_"+runs[i]["group"]+"_"):
                # The last 6.6 mm are actual solids in AK01.step. Check their
                # interfaces by solid intersection in ak_cad and ak_fit.
                # Screen the rest of the lead even against its own board.
                x=x[np.linalg.norm(x-runs[i]["points"][-1],axis=1)>6.6+rr[i]]
                if not len(x):continue
            if runs[i]["group"]=="CAM" and n in ("AM_relief_"+runs[i]["net"],"AM_strand_"+runs[i]["net"]):
                # The silicone relief is moulded onto this jacket. Its bore
                # and the full jacket are checked by solid intersection in pan_fit.
                x=x[np.linalg.norm(x-runs[i]["points"][-1],axis=1)>2.5]
                if not len(x):continue
            if runs[i]["name"]=="RF" and n in ("AQ_plug","AQ_crimp","AQ_ferrule"):
                # Flat butt contacts are checked on the swept solid in coax_fit.
                continue
            d=np.array([dist.EvaluateFunction(a) for a in x])-rr[i]
            a=d.argmin()
            rows.append((runs[i]["name"],n,d[a],*x[a]))
    rows.sort(key=lambda a:a[2])
    table(OUT/"af-fit.csv","wire against gap_mm x y z".split(),
          [[a,b,*np.round(v,4)] for a,b,*v in rows if v[0]<.65])
    print("Negative gap",sum(r[2]<0 for r in rows),"of",len(rows),flush=True)

if __name__=="__main__":
    screen()
