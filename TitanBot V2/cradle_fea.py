"""AH01 printed clamp. Small-strain STEP tetrahedra, dimensions in mm."""
from mounted_fea import read,np,asm,linear_elasticity,lame_parameters,Basis,ElementVector,ElementTetP1,splu,OUT,table
from pyamg import smoothed_aggregation_solver
from scipy.sparse.linalg import cg

FIELDS="part pitch_mm nodes elements volume_mm3 E_MPa load N contact_mm2 travel_mm maximum_mm vm99_MPa peak_MPa imbalance_N".split()


def solve(tag,size,direct=False):
    mesh,V=read(tag,size,"compact")
    b=Basis(mesh,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=mesh.p
    x=x+76.75
    z=z+3
    # Idealize the four captured nuts as rigid bearing rings in fixed seats.
    hold=np.zeros(len(x),bool)
    for u in (73,96):
        for v in (-14.5,14.5):
            q=(abs(z-5.35)<1e-5)&(np.hypot(x-u,y-v)<=2.75)
            assert q.sum()>=5
            hold|=q
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,hold]]=False
    E,nu=2500.,.36
    K=asm(linear_elasticity(*lame_parameters(E,nu)),b)
    A=K[free][:,free]
    if direct:
        factor=splu(A.tocsc(),permc_spec="MMD_AT_PLUS_A")
    else:
        # Preserve translation and rotation when coarsening the three
        # displacement DOFs together. Verify residuals on the original mesh.
        np.random.seed(17)
        xyz=mesh.p.T-mesh.p.mean(axis=1)
        modes=np.zeros((b.N,6))
        for k,unit in enumerate(np.eye(3)):
            modes[k::3,k]=1.
            modes[:,k+3]=np.cross(xyz,unit).ravel()
        A=A.tobsr(blocksize=(3,3))
        hierarchy=smoothed_aggregation_solver(A,B=modes[free],symmetry="symmetric")
        prec=hierarchy.aspreconditioner()
    faces=mesh.facets[:,mesh.boundary_facets()]
    a,c,d=[np.stack([x,y,z],axis=1)[i] for i in faces]
    area=np.linalg.norm(np.cross(c-a,d-a),axis=1)/2
    cx,cy,cz=((a+c+d)/3).T
    top=26.3 if "FL" in tag else 26.4
    weights=b.dx.sum(axis=1)
    assert abs(weights.sum()/V-1)<.005
    for label,mask,axis,limit in (
        ("outboard",(abs(cz-top)<1.e-5)&(abs(cx-60.4)<4)&(abs(cy-(7 if "FL" in tag else -7))<1.75),2,125),
        ("cross_bolt",(abs(cy)>9.451)&(abs(cy)<12.34)&(abs(cx-81)<1.)&(cz>top-1.55)&(cz<top-1.),2,25),
        ("lateral",(abs(cz-top)<1.e-5)&(abs(cx-60.4)<4)&(abs(cy)<8),1,25)):
        patch=area[mask].sum()
        assert patch>2,(label,patch)
        load=np.zeros(b.N)
        for f in faces:
            np.add.at(load,b.nodal_dofs[axis,f[mask]],area[mask]/(3*patch))
        u=np.zeros(b.N)
        if direct:
            u[free]=factor.solve(load[free])
        else:
            u[free],info=cg(A,load[free],M=prec,rtol=1.e-10,maxiter=600)
            assert info==0,info
        residual=K@u-load
        balance=np.max(abs(residual[b.nodal_dofs[:,hold]].sum(axis=1)+np.eye(3)[axis]))
        assert max(balance,abs(residual[free]).max())<1e-7
        grad=b.interpolate(u).grad[:,:,:,0]
        eps=.5*(grad+grad.swapaxes(0,1))
        dev=E/(1+nu)*(eps-np.eye(3)[:,:,None]*np.einsum("iik->k",eps)/3)
        vm=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        ix=np.argsort(vm)
        p99=vm[ix[np.searchsorted(weights[ix].cumsum(),.99*weights.sum())]]
        displacement=np.linalg.norm(u[b.nodal_dofs],axis=0).max()
        for e in (2500.,1500.):
            for f in ((25,75,limit) if label=="outboard" else (limit,)):
                yield [tag,size,len(x),len(vm),V,e,label,f,patch,load@u*f*E/e,
                       displacement*f*E/e,p99*f,vm.max()*f,balance*f]


if __name__=="__main__":
    data=[]
    for size in (1.95,1.5,1.15):
        for tag in ("AH01-FL-G2","AH01-FR-G6"):
            block=list(solve(tag,size))
            print(tag,size,np.round(block[2][8:],5),flush=True)
            data+=block
    table(OUT/"ah-fea.csv",FIELDS,data)
