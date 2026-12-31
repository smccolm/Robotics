"""Linear small-strain sensitivity of the printed AM01 rails, mm and MPa."""
from mounted_fea import read,np,asm,linear_elasticity,lame_parameters,Basis,ElementVector,ElementTetP1,splu,OUT,table


from pan_route import ORIGIN,FRAME,BOT

def solve(size,direct=True):
    mesh,vol=read("AM01",size,"compact")
    b=Basis(mesh,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=mesh.p
    z=z+103.68
    # Ideal rigid support below the base plate at the pan spindle.
    hold=z<106.781
    # Project boundary faces to the unpitched guide datum. Stiffness
    # and resultants remain in the global frame.
    z=(np.column_stack((x+106,y,z))-ORIGIN)@FRAME[:,2]+BOT
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,hold]]=False
    E=2500.
    K=asm(linear_elasticity(*lame_parameters(E,.36)),b)
    A=K[free][:,free]
    if direct:
        # The restrained linear stiffness matrix is symmetric positive
        # definite. Keep diagonal pivots to avoid excessive fill on AM01.
        factor=splu(A.tocsc(),permc_spec="MMD_AT_PLUS_A",diag_pivot_thresh=0.,
                    options={"SymmetricMode":True})
    else:
        from pyamg import smoothed_aggregation_solver
        from scipy.sparse.linalg import cg
        np.random.seed(14)
        xyz=mesh.p.T-mesh.p.mean(axis=1)
        modes=np.zeros((b.N,6))
        for k,axis in enumerate(np.eye(3)):
            modes[k::3,k]=1
            modes[:,k+3]=np.cross(xyz,axis).ravel()
        A=A.tobsr(blocksize=(3,3))
        hierarchy=smoothed_aggregation_solver(A,B=modes[free],symmetry="symmetric")
        prec=hierarchy.aspreconditioner()
    faces=mesh.facets[:,mesh.boundary_facets()]
    a,c,d=[np.stack([x,y,z],axis=1)[i] for i in faces]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    cx,cy,cz=((a+c+d)/3).T
    weights=b.dx.sum(axis=1)
    assert abs(weights.sum()/vol-1)<.008
    lip=(abs(abs(y)-12.45)<1e-4)&(z>151.49)
    assert lip.sum()>=4
    for label,mask,axis,unit in (
        ("spread",(abs(abs(cy)-13.7)<1.e-5)&(cz>147)&(cz<150.8),1,1.),
        ("side_5g",(abs(cy-13.7)<1.e-5)&(cz>125)&(cz<139),1,.012*5*9.81),
        ("lift",(abs(cz-151.5)<1.e-5)&(abs(cy)<13.51),2,2.)):
        load=np.zeros(b.N)
        patch=area[mask].sum()
        assert patch>2.,(label,patch)
        coeff=area[mask]/(3*patch)
        if label=="spread":coeff*=np.sign(cy[mask])*2
        direction=FRAME[:,axis]
        for f in faces:
            for i,cpt in enumerate(direction):
                np.add.at(load,b.nodal_dofs[i,f[mask]],cpt*coeff)
        u=np.zeros(b.N)
        if direct:
            u[free]=factor.solve(load[free])
        else:
            u[free],info=cg(A,load[free],M=prec,rtol=1.e-10,maxiter=700)
            assert info==0,info
        residual=K@u-load
        balance=np.max(abs(residual[b.nodal_dofs[:,hold]].sum(axis=1)+load[b.nodal_dofs].sum(axis=1)))
        assert max(balance,abs(residual[free]).max())<1.e-6
        grad=b.interpolate(u).grad[:,:,:,0]
        eps=.5*(grad+grad.swapaxes(0,1))
        dev=E/1.36*(eps-np.eye(3)[:,:,None]*np.einsum("iik->k",eps)/3)
        vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        ix=np.argsort(vm)
        p99=vm[ix[np.searchsorted(weights[ix].cumsum(),.99*weights.sum())]]
        delta=direction@u[b.nodal_dofs[:,lip]]
        travel=min(delta*np.sign(y[lip])) if label=="spread" else max(abs(delta))
        displacement=np.linalg.norm(u[b.nodal_dofs],axis=0).max()
        for modulus in (2500.,1500.):
            f=1.25*modulus/(travel*E) if label=="spread" else unit
            assert f>0
            yield [label,size,len(x),len(vm),modulus,f,patch,travel*f*E/modulus,
                   displacement*f*E/modulus,p99*f,vm.max()*f,balance*f]


def build(output,direct=True):
    data=[]
    for size in (1.35,1.,.72):
        rows=list(solve(size,direct))
        print(size,np.round(np.asarray([r[5:11] for r in rows]),4),flush=True)
        data.extend(rows)
    table(output,
          "case size_mm nodes elements E_MPa N area_mm2 tip_mm displacement_mm vm99_MPa peak_MPa imbalance_N".split(),data)


if __name__=="__main__":
    build(OUT/"am-fea.csv")
