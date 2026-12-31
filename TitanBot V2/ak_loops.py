"""Quasistatic thin-wire loop sensitivity from the installed three-dimensional routes."""
from hashlib import sha256
import json
import numpy as np
from scipy.spatial.distance import cdist
from design import OUT,save
from aj_transient import LABELS

SOURCE=OUT/"af-wires.json"


def loop(wires,channel,step):
    def side(net):
        return next(r["points"] for r in wires if r["group"]==channel and r["net"]==net)
    # Close at each endpoint in a straight line. Shared planes and switch
    # are separate elements in the transient model.
    path=side("VOUT")+side("GND")[::-1]
    p=np.array(path+[path[0]])
    s=np.r_[0,np.cumsum(np.linalg.norm(np.diff(p,axis=0),axis=1))]
    q=np.linspace(0,s[-1],1+int(np.ceil(s[-1]/step)))
    a=np.column_stack([np.interp(q,s,k) for k in p.T])
    return (a[1:]+a[:-1])/2,np.diff(a,axis=0)


def mutual(a,b,r):
    # 10^-7 H/m = 10^-4 uH/mm. Softened self kernel takes a finite
    # filament radius. Ignore skin redistribution and nearby metal.
    p,dp=a
    q,dq=b
    value=0
    for i in range(0,len(p),128):
        d=cdist(p[i:i+128],q,'sqeuclidean')
        value+=np.sum((dp[i:i+128]@dq.T)/np.sqrt(d+r*r))
    return value*1e-4


def build():
    wires=json.loads(SOURCE.read_bytes())
    rows=[]
    for step in (.4,.2,.1):
        paths=[loop(wires,n,step) for n in LABELS[:3]]
        L=np.zeros((3,3))
        for j,a in enumerate(paths):
            for k,b in enumerate(paths[:j+1]):
                L[j,k]=L[k,j]=mutual(a,b,.205 if j==k else 0.)
        assert np.linalg.eigvalsh(L).min()>0
        rows.append(dict(step_mm=step,L_uH=L.tolist()))
        print(step,np.round(L,6),flush=True)
    save("ak-loops.json",dict(path_hash=sha256(SOURCE.read_bytes().replace(b"\r\n",b"\n")).hexdigest(),ports=LABELS[:3],levels=rows))


if __name__=="__main__":
    build()
