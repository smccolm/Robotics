"""Independent steady check with unreduced AG01 copper and explicit top shadow."""
import numpy as np
from itertools import product
from scipy.sparse import diags
from ag_heat import grid,path,inverse
from ag_plant import FITTED,steady,EXPOSED,AREA
from au_study import WEAK,LOST
from ag_study import heat
from design import OUT,table

def full(m,h,top,localized):
    # Exact elimination onto the four ground lands and link rings.
    x,y=m.xy
    a=m.skin.copy()
    if top:
        if localized:
            inside=(abs(x+1.3)<=7.8)&(abs(y+.35)<=7.8)
            # Same total board convection budget. Concentrate the penalty
            # in the plan view of the retainer.
            face=a[:x.size]
            blocked=inside.ravel()
            factor=(1-top.card)*face.sum()/face[blocked].sum()
            face[blocked]*=1-factor
            assert face.min()>=0
        else:a*=top.card
    assert abs(a.sum()-(top.card if top else 1)*m.skin.sum())<1.e-12
    port=np.column_stack((m.source,m.link))
    z=port.T@inverse(m.K+diags(h*a))(port)
    assert np.max(np.abs(z-z.T))<1.e-8
    return z

def pair(l,s,g,h,q,top,pkg,area):
    # Unknowns are power entering the logic PCB, power into the servo
    # PCB and deck rise. The upper path bypasses both printed boards.
    bypass=0.
    if top and top.contact:
        bypass=1/(1/top.conductance()+1/(h*EXPOSED*top.exchange))
    a=np.array([[1+bypass*(pkg+l[0,0]),0,bypass*l[0,1]],
                [0,1,0],
                [-l[1,0],-s[1,0],AREA*area*(10+h)+2*g-l[1,1]-s[1,1]]])
    wl,ws,d=np.linalg.solve(a,q)
    return np.array([(pkg+l[0,0])*wl+l[0,1]*d,(pkg+s[0,0])*ws+s[0,1]*d,d])

def check():
    m=grid(path("L"),.14)
    print("unknowns per board",len(m.C),flush=True)
    rows=[]
    for h in (10,40,80):
        s=full(m,h,None,False)
        for name,top in (("fitted",FITTED),("lost",LOST),("weak",WEAK)):
            l=full(m,h,top,False)
            actual=full(m,h,top,True)
            for pkg,spread in product((12.,24.),(.5,1.)):
                q=heat("logic",.85)
                predicted=steady(q,h,package=pkg,spread=spread,cooler=top)[:3]
                flat=pair(l,s,m.link.sum(),h,q,top,pkg,spread)
                shadow=pair(actual,s,m.link.sum(),h,q,top,pkg,spread)
                rows.append((name,h,pkg,spread,*np.round([predicted[0]+45,flat[0]+45,shadow[0]+45,
                            max(abs(flat-predicted)),max(abs(shadow-flat))],7)))
                if (pkg,spread)==(12.,1.):print(*rows[-1],flush=True)
    print("worst reduced and shadow",np.max([r[-2:] for r in rows],axis=0),flush=True)
    # Numerical replay gates only. Inspect the signs and threshold
    # classifications separately. No bound on the actual unit is implied.
    assert len(rows)==36
    assert all(row[-2]<.6 and row[-1]<.75 for row in rows)
    table(OUT/"au-grid.csv",("design h package_K_W spread reduced_C direct_C local_C "
                              "max_reduction_error_K max_shadow_change_K").split(),rows)
    return rows

if __name__=="__main__":
    check()