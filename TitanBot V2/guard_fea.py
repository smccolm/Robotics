"""AC versus AE. Same applied resultants on the switch seats and one corner."""
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis,ElementTetP1,ElementVector,asm
from skfem.models.elasticity import lame_parameters,linear_elasticity
from mounted_fea import read
from design import OUT,table

def study(version,h):
    new=version=="AE"
    m,exact=read("AE01-fe" if new else "AC01",h,"guard" if new else "rear")
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=m.p
    # Fix only the local annulus under each deck screw. Bore cylinder
    # substitutes the internal M3 helix for meshing the gross section.
    at=abs(z-(43 if new else 46))<1e-6
    if new:at|=abs(z-3)<1e-6
    at&=np.hypot(x+126,abs(y)-36)<3.1
    assert at.sum()>=10
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,at]]=False
    faces=m.facets[:,m.boundary_facets()]
    a,c,d=[m.p[:,j].T for j in faces]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    X,Y,Z=((a+c+d)/3).T
    def plane(q):return np.all(abs(x[faces]-q)<1e-5,axis=0)
    seats=plane(-205)&(abs(abs(Y)-20)<12.65)&(abs(Z-55)<21)
    corner=plane(-222)&(Y>37.95)&(Z>63)&(Z<76)
    loads=[("seat",seats,2,-.12*5*9.81),("press",seats&(Y>0)&(Z>55),0,10.),
           ("side",corner,1,-15.),("snag",corner,2,-15.),("front",corner,0,25.),
           ("own5g",seats,2,-(.190 if new else .120)*5*9.81)]
    force=np.zeros((b.N,len(loads)))
    for i,(_,mask,axis,value) in enumerate(loads):
        assert mask.sum()>3
        for side in faces:
            np.add.at(force[:,i],b.nodal_dofs[axis,side[mask]],value*area[mask]/(3*area[mask].sum()))
    lam,mu=lame_parameters(69000.,.33)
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
        for v in ("AC","AE"):
            rows.extend(study(v,h))
            print(rows[-1],flush=True)
            table(OUT/"ae-fea.csv",("version case pitch_mm nodes tets mm3 load_N patch_mm2 travel_mm "
                  "max_mm peak_MPa p99_MPa residual_N").split(),rows)
