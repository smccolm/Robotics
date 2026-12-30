"""AD01 bridge with two compressible pads on the flat motor case."""
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis, ElementTetP1, ElementVector, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
from mounted_fea import read
from saddle import STEP,POCKET,PAD
from design import OUT,table

FIELDS=("grade pitch_mm stock_mm closure_mm cfd_kPa nodes cells area_mm2 left_N right_N total_N "
        "stop_N land_mean_mm deflect_mm vm99_MPa max_MPa residual_N strain_min_pct strain_max_pct").split()


def solve(grade,size):
    mesh,vol=read(f"AD01-G{grade}",size,"saddle")
    b=Basis(mesh,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=mesh.p
    hold=np.zeros(len(x),dtype=bool)
    for cx in (73,96):
        for cy in (-14.5,14.5):
            hold|=(abs(z-27)<1e-6)&(np.hypot(x-cx,y-cy)<=2.75)
    assert hold.sum()>=16
    free=np.ones(b.N,dtype=bool)
    free[b.nodal_dofs[:,hold]]=False
    K=asm(linear_elasticity(*lame_parameters(69000.,.33)),b)
    factor=splu(K[free][:,free].tocsc())
    # Each patch covers the flat floor of a blind pocket. Lump pressure at
    # nodes by tributary triangle area, normalized to each rounded pad.
    faces=mesh.facets[:,mesh.boundary_facets()]
    fz=27+POCKET+(grade-4)*STEP
    faces=faces[:,(abs(z[faces]-fz)<1e-6).all(axis=0)]
    a,c,d=[mesh.p[:,i].T for i in faces]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    cx,cy,_=(a+c+d).T/3
    f=np.zeros((b.N,2))
    A=8*12-(4-np.pi)*.65**2
    for k,centre in enumerate((61,78)):
        mask=(abs(cx-centre)<=4)&(abs(cy)<=6)
        assert abs(area[mask].sum()/A-1)<.15
        weights=area[mask]/(3*area[mask].sum())
        for side in faces:
            np.add.at(f[:,k],b.nodal_dofs[2,side[mask]],weights)
    np.testing.assert_allclose(f.sum(axis=0),[1,1])
    U=np.zeros_like(f)
    U[free]=factor.solve(f[free])
    # Two uniform pressures solved together. Achieved foam compression
    # equals the assembly interference less the mean bridge motion.
    C=f.T@U
    assert np.allclose(C,C.T) and min(np.linalg.eigvalsh(C))>0
    volumes=b.dx.sum(axis=1)
    assert abs(volumes.sum()/vol-1)<.01
    # Reactions at the outboard flat near the axle under an overload.
    fz=26.355+(grade-4)*STEP
    land=mesh.facets[:,mesh.boundary_facets()]
    land=land[:,(abs(z[land]-fz)<1e-6).all(axis=0)]
    a,c,d=[mesh.p[:,i].T for i in land]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    cx,cy,_=(a+c+d).T/3
    mask=(abs(cx-60.4)<=4)&(cy>0)
    assert 12<area[mask].sum()<20,area[mask].sum()
    pressure_nodes=np.zeros(b.N)
    for side in land:
        np.add.at(pressure_nodes,b.nodal_dofs[2,side[mask]],area[mask]/(3*area[mask].sum()))
    response=np.zeros(b.N)
    response[free]=factor.solve(pressure_nodes[free])
    for pressure in (207,269,415):
        for h,err,stop in ((1.14,0,0),(1.12,.015,0),(1.16,-.015,0),(1.14,0,125)):
            k=A*pressure*.001/(.25*h)
            closure=h-PAD-err
            loads=np.linalg.solve(np.eye(2)/k+C,closure-f.T@response*stop)
            assert loads.min()>0
            u=U@loads+response*stop
            residual=K@u-f@loads-pressure_nodes*stop
            imbalance=abs(residual[b.nodal_dofs[:,hold]].sum(axis=1)+np.array([0,0,loads.sum()+stop])).max()
            assert abs(residual[free]).max()<1e-6 and imbalance<1e-6
            g=b.interpolate(u).grad[:,:,:,0]
            eps=.5*(g+g.swapaxes(0,1))
            dev=69000/1.33*(eps-np.eye(3)[:,:,None]*np.einsum("iik->k",eps)/3)
            vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
            ix=np.argsort(vm)
            p99=vm[ix[np.searchsorted(volumes[ix].cumsum(),.99*volumes.sum())]]
            strain=100*(closure-f.T@u)/h
            defl=np.linalg.norm(u[b.nodal_dofs],axis=0).max()
            yield [grade,size,h,closure,pressure,len(x),len(vm),A,*loads,loads.sum(),
                   stop,pressure_nodes@u,defl,p99,vm.max(),imbalance,*[strain.min(),strain.max()]]


if __name__=="__main__":
    rows=[]
    for grade in (0,4,8):
        for pitch in (1.55,1.1,.8):
            block=list(solve(grade,pitch))
            rows.extend(block)
            print(grade,pitch,np.round(block[-1][8:15],6),flush=True)
    table(OUT/"ad-fea.csv",FIELDS,rows)
