"""P60 post stiffness and stress under distributed journal reactions.
Small strain, MPa, N, mm. No four-wheel landing credit.
"""
import csv
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis,ElementVector,ElementTetP1,asm
from skfem.models.elasticity import lame_parameters,linear_elasticity
from mounted_fea import read,ROOT
from .print_inspect import load,OUT,cq,O,Y,Z,BORE
from math import sin,cos,radians,sqrt

def mesh_source(side):
    wheel=load("rim-FR-RL")
    if side=="inner":wheel=wheel.rotate(O,Y,180)
    name="p60-"+side
    shape=wheel.rotate(O,Z,24.38).intersect(cq.Solid.makeBox(11.8,14,12,(-5.9,17.65,5.9)))
    assert shape.isValid() and len(shape.Solids())==1
    shape.exportStep(str(ROOT/".cache"/(name+".step")))
    return name

def fea(name,h,record=None):
    m,vol=read(name,h,"../.cache")
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,abs(m.p[1]-17.65)<1e-5]]=False
    assert (~free).sum()>100
    c,s=cos(radians(24.38)),sin(radians(24.38))
    y=np.array([-s,c,0.])
    t=np.array([c,s,-1.])/sqrt(2)
    axis=np.array([c,s,1.])/sqrt(2)
    offset=m.p.T-24.8*y
    axial=offset@axis
    transverse=offset-np.outer(axial,axis)
    f=m.facets[:,m.boundary_facets()].T
    # Nodes on the round pin bore, excluding mouth chamfers.
    pick=(abs(np.linalg.norm(transverse,axis=1)-BORE)<1e-5)&(axial>=13.19)&(axial<=15.01)
    f=f[pick[f].all(axis=1)]
    a,p,q=m.p.T[f].transpose(1,0,2)
    area=np.linalg.norm(np.cross(p-a,q-a),axis=1)/2
    normals=transverse[f].mean(axis=1)/BORE
    assert len(f)>10
    # Projected half-bearing loads on the appropriate semicircle.
    cases=[("compression",-20*y),("lateral+",10*t),("lateral-",-10*t),("outward",5*y)]
    F=np.zeros((b.N,len(cases)))
    for i,(_,v) in enumerate(cases):
        w=area*np.maximum(0,normals@v)
        assert w.sum()>0
        for k in range(3):
            F[k::3,i]=np.bincount(f.ravel(),np.repeat(w*v[k]/(3*w.sum()),3),minlength=m.p.shape[1])
    lam,mu=lame_parameters(1600.,.38)
    K=asm(linear_elasticity(lam,mu),b).tocsr()
    u=np.zeros_like(F)
    u[free]=splu(K[free][:,free].tocsc()).solve(F[free])
    residual=abs((K@u-F)[free]).max()
    assert residual<1.e-6
    v=b.dx.sum(axis=1)
    assert abs(v.sum()/vol-1)<.02
    for i,(label,vector) in enumerate(cases):
        g=b.interpolate(u[:,i]).grad[:,:,:,0]
        strain=(g+g.swapaxes(0,1))/2
        dev=2*mu*(strain-np.eye(3)[:,:,None]*np.einsum("iik->k",strain)/3)
        vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        if record is not None:
            record(m,label,u[:,i].reshape(-1,3),dev,v)
        order=np.argsort(vm)
        p99=vm[order[np.searchsorted(v[order].cumsum(),.99*v.sum())]]
        idx=vm.argmax()
        where=m.p[:,m.t[:,idx]].mean(axis=1)
        yield dict(side=name,h=h,load=label,N=np.linalg.norm(vector),tets=len(v),peak_MPa=vm.max(),
             p99_MPa=p99,max_mm=np.linalg.norm(u[:,i].reshape(-1,3),axis=1).max(),
             residual_N=residual,x=where[0],y=where[1],z=where[2])

def run(side,review=False):
    name=mesh_source(side)
    filename=name+"-review.csv" if review else name+".csv"
    with (OUT/filename).open("w",newline="") as f:
        writer=None
        for h in ((.53,.36,.29,.23) if review else (.53,.36,.265,.21)):
            for r in fea(name,h):
                print(r["side"],h,r["load"],r["tets"],r["peak_MPa"],r["max_mm"],flush=True)
                if not writer:
                    writer=csv.DictWriter(f,fieldnames=r,lineterminator="\n")
                    writer.writeheader()
                writer.writerow(r)
            f.flush()

if __name__=="__main__":
    import sys
    for side in sys.argv[1:] or ("inner","outer"):
        run(side)
        if side=="inner":run(side,True)
