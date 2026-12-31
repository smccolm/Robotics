"""Kirchhoff plate estimate for AF01. N, mm. Global flexure only.
The rear doubler, copper, drilling and module stiffening are omitted.
"""
import numpy as np
from skfem import MeshTri, ElementTriMorley, Basis, BilinearForm, asm
from skfem.helpers import dd,ddot,trace
from scipy.sparse.linalg import splu
from design import OUT,table


def solve(h):
    E=18000.
    nu=.18
    D=E*1.6**3/(12*(1-nu**2))
    @BilinearForm
    def bend(u,v,w):
        return D*((1-nu)*ddot(dd(u),dd(v))+nu*trace(dd(u))*trace(dd(v)))
    # Rear span ending just beyond the second pair of pillars.
    grid=lambda a,b:np.linspace(a,b,round((b-a)/h)+1)
    m=MeshTri.init_tensor(grid(-153,-27),grid(-43,43))
    basis=Basis(m,ElementTriMorley())
    x,y=m.p
    fixed=np.minimum(abs(x+126),abs(x+33))**2+(abs(y)-36)**2<=3**2
    free=np.ones(basis.N,bool)
    free[basis.nodal_dofs[0,fixed]]=False
    K=asm(bend,basis)
    solver=splu(K[free][:,free].tocsc())
    loads=[("lever",10,[(-142.5,19)]),("fence",15,[(-147,35),(-136,35)]),
           ("central",10,[(-147,35),(-136,35),(-147,-35),(-136,-35)])]
    for case,newtons,sites in loads:
        F=np.zeros(basis.N)
        for u,v in sites:
            at=np.hypot(x-u,y-v)<3.6
            assert at.any()
            F[basis.nodal_dofs[0,at]]+=newtons/(len(sites)*at.sum())
        z=np.zeros_like(F)
        z[free]=solver.solve(F[free])
        err=abs((K@z-F)[~free].sum()+newtons)
        assert err<1e-4
        yield [case,h,newtons,abs(z[basis.nodal_dofs[0]]).max(),F@z/newtons,err]

if __name__=="__main__":
    rows=[r for h in (2.,1.5,1.,.75) for r in solve(h)]
    table(OUT/"af-flex.csv","case mesh_mm N max_mm loaded_mm residual_N".split(),rows)
    print(rows[-3:])
