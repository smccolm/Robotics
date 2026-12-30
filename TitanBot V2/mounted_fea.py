"""AB/AC. Independent small-strain solid meshes from the exported STEP files."""
import os
os.environ["OPENBLAS_NUM_THREADS"]="1"
from pathlib import Path

import gmsh
import numpy as np
from scipy.sparse.linalg import splu
from skfem import MeshTet, Basis, ElementTetP1, ElementVector, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
from design import OUT, ROOT, table


def read(name,size,folder=None):
    path=ROOT/"fabrication"/(folder or ("jaw" if name=="AB01" else "rear"))/(name+".step")
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.option.setNumber("General.NumThreads",1)
        gmsh.model.add(name)
        v=gmsh.model.occ.importShapes(str(path))
        gmsh.model.occ.synchronize()
        assert len(v)==1 and v[0][0]==3
        volume=gmsh.model.occ.getMass(*v[0])
        gmsh.option.setNumber("Mesh.MeshSizeMax",size)
        gmsh.option.setNumber("Mesh.MeshSizeMin",.42*size)
        gmsh.option.setNumber("Mesh.MeshSizeFromCurvature",12)
        gmsh.model.mesh.generate(3)
        tags,p,_=gmsh.model.mesh.getNodes()
        _,conn=gmsh.model.mesh.getElementsByType(4)
        order=np.argsort(tags)
        t=order[np.searchsorted(tags[order],conn)]
        mesh=MeshTet(np.ascontiguousarray(p.reshape(-1,3).T),np.ascontiguousarray(t.reshape(-1,4).T))
        return mesh,volume
    finally:
        gmsh.finalize()


def compute(name,size):
    m,v=read(name,size)
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=m.p
    near=lambda a,k:abs(a-k)<1e-5
    # A clamped support idealization. Loads are independent service screens.
    if name=="AB01":
        E,nu=1600.,.38
        hold=(near(z,0)&(x*x+y*y<7**2)) | near(np.hypot(abs(x)-4.35,y),.91)
        faces=[("grip",near(y,-3.5)&(x>=43)&(x<=57)&(z>=0),1,2.5),
               ("toe",near(z,-12.75)&(y<-6.5),2,-2.4525)]
    else:
        E,nu=69000.,.33
        hold=near(z,46)&(x>=-132)&(abs(y)>30)
        seat=near(x,-205)&(abs(abs(y)-20)<12.65)&(abs(z-55)<21)
        faces=[("gravity5g",seat,2,-.12*5*9.81),
               ("press",seat&(y>0)&(z>55),0,10.)]
    f=np.zeros((b.N,len(faces)+1))
    for j,(_,pick,axis,val) in enumerate(faces):
        assert pick.sum()>=4,(name,j,pick.sum())
        f[b.nodal_dofs[axis,pick],j]=val/pick.sum()
    f[:,-1]=f.sum(axis=1)
    free=np.ones(b.N,dtype=bool)
    free[b.nodal_dofs[:,hold]]=False
    lam,mu=lame_parameters(E,nu)
    K=asm(linear_elasticity(lam,mu),b)
    U=np.zeros_like(f)
    U[free]=splu(K[free][:,free].tocsc()).solve(f[free])
    assert np.max(abs((K@U)[free]-f[free]))<1e-6
    residual=(K@U-f)[b.nodal_dofs[:,hold]].sum(axis=1)+f[b.nodal_dofs].sum(axis=1)
    assert abs(residual).max()<1e-6
    vols=b.dx.sum(axis=1)
    assert abs(vols.sum()/v-1)<.02
    out=[]
    for label,u in zip([a[0] for a in faces]+["combined"],U.T):
        g=b.interpolate(u).grad[:,:,:,0]
        eps=.5*(g+g.swapaxes(0,1))
        dev=2*mu*(eps-np.eye(3)[:,:,None]*np.einsum('iik->k',eps)/3)
        vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        ix=np.argsort(vm)
        pct=vm[ix[np.searchsorted(vols[ix].cumsum(),.99*vols.sum())]]
        movement=np.linalg.norm(u[b.nodal_dofs],axis=0)
        out.append([name,label,size,E,nu,len(x),len(vm),vols.sum(),movement.max(),vm.max(),pct,abs(residual).max()])
    print(out[-1],flush=True)
    return out


if __name__=="__main__":
    rows=[]
    for name,sizes in (("AB01",(1.35,1.0,.75)),("AC01",(2.0,1.45,1.1))):
        for size in sizes:
            rows+=compute(name,size)
    table(OUT/"ac-fea.csv","part load pitch_mm modulus_MPa nu nodes tetrahedra mm3 max_mm peak_MPa p99_MPa imbalance_N".split(),rows)
