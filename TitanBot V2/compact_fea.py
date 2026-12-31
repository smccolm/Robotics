"""AF02 switch guard, N, mm, MPa. Clamped foot surfaces. Linear elastic screen."""
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis,ElementTetP1,ElementVector,asm
from skfem.models.elasticity import lame_parameters,linear_elasticity
from mounted_fea import read
from design import OUT,table

def study(h):
    version="AF02"
    m,exact=read(version,h,"compact")
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=m.p
    at=abs(z)<1e-6
    assert at.sum()>=10
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,at]]=False
    faces=m.facets[:,m.boundary_facets()]
    a,c,d=[m.p[:,j].T for j in faces]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    X,Y,Z=((a+c+d)/3).T
    top=np.all(abs(z[faces]-31)<1e-5,axis=0)
    seat=np.all(abs(z[faces]-13.5)<1e-5,axis=0)&(np.hypot(X+.5,Y-19)<5.4)
    loads=[("guard cross",top&(Y>28),1,-15.),("guard down",top&(Y>28),2,-15.),
           ("switch down",seat,2,-10.),("switch side",seat,0,10.)]
    force=np.zeros((b.N,len(loads)))
    for i,(_,mask,axis,value) in enumerate(loads):
        assert mask.sum()>3
        for side in faces:
            np.add.at(force[:,i],b.nodal_dofs[axis,side[mask]],value*area[mask]/(3*area[mask].sum()))
    lam,mu=lame_parameters(2500.,.35)
    K=asm(linear_elasticity(lam,mu),b)
    print(version,h,len(x),len(m.t.T),flush=True)
    u=np.zeros_like(force)
    u[free]=splu(K[free][:,free].tocsc()).solve(force[free])
    r=K@u-force
    res=r[b.nodal_dofs[:,at]].sum(axis=1)+force[b.nodal_dofs].sum(axis=1)
    vols=b.dx.sum(axis=1)
    assert abs(vols.sum()/exact-1)<.025 and max(abs(res.flatten()))<1e-6
    for j,(key,mask,axis,value) in enumerate(loads):
        g=b.interpolate(u[:,j]).grad[:,:,:,0]
        eps=.5*(g+g.swapaxes(0,1))
        dev=2*mu*(eps-np.eye(3)[:,:,None]*np.einsum("iik->k",eps)/3)
        vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        ix=np.argsort(vm)
        pct=vm[ix[np.searchsorted(vols[ix].cumsum(),.99*vols.sum())]]
        delta=np.linalg.norm(u[b.nodal_dofs,j],axis=0)
        yield [version,key,h,len(x),len(vm),vols.sum(),value,area[mask].sum(),
               u[:,j]@force[:,j]/abs(value),delta.max(),vm.max(),pct,abs(res[:,j]).max()]


if __name__=="__main__":
    rows=[]
    for h in (2.,1.55,1.25):
        rows.extend(study(h))
        print(rows[-1],flush=True)
        table(OUT/"af-fea.csv",("version case pitch_mm nodes tets mm3 load_N patch_mm2 travel_mm "
              "max_mm peak_MPa p99_MPa residual_N").split(),rows)
