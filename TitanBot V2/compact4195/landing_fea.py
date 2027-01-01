"""Normal compliance of a turned landing flange. N, mm, MPa."""
import csv
import numpy as np
from scipy.sparse.linalg import splu
from skfem import Basis, ElementVector, ElementTetP1, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
import cadquery as cq
from mounted_fea import read
from . import drop
from .landing_cad import OUT,flange,SEAT,ID

ANGLES=(0,.25,.5,1,1.5,2,3,4,5,7.5,10,15,20,25,30,35,40,45,50,55,60,65,70,75,80,85,88,89,90)
def unilateral(factor,force,spring):
    """Release the tension side of a zero-preload elastic seat.

    Dual variable q = sqrt(k) * max(u,0) cancels the linear foundation
    wherever the joint opens. Solve the positive definite bound QP
    using the same FE factors. Return a true displacement for residuals.
    """
    from scipy.optimize import minimize
    ids=np.flatnonzero(spring)
    scale=np.sqrt(spring[ids])
    rhs=force.copy()
    def displacement(q):
        rhs[ids]=force[ids]+scale*q
        return factor.solve(rhs)
    b=scale*factor.solve(force)[ids]
    def fun(q):
        grad=q-scale*displacement(q)[ids]
        return .5*q@(grad-b),grad
    fit=minimize(fun,b.clip(min=0),jac=True,method="L-BFGS-B",
                 bounds=[(0.,None)]*len(b),options={"ftol":1.e-24,"gtol":1.e-10,"maxiter":500})
    return displacement(fit.x)

def study(side,h,padded=False,allow_open=False):
    # Mirror across x=0. Leave far radial cut traction free. Use the
    # annular shoulder as a clamped boundary in this local component test.
    from . import landing_pad
    blank=landing_pad.flange(side) if padded else flange(side)
    wedge=cq.Workplane("XY").polyline([(0,0),(46,46),(0,46)]).close().extrude(30).val()
    name=f"guard-{padded}-{side}-{h}"
    blank.intersect(wedge).exportStep(str(drop.ROOT/".cache"/(name+".step")))
    def focus(field):
        import gmsh
        gmsh.option.setNumber("Mesh.MeshSizeMin",h)
        box=field.add("Box")
        for k,v in dict(XMin=-1,XMax=3,YMin=16,YMax=31,ZMin=13,ZMax=25,
                        VIn=h,VOut=.87,Thickness=3).items():field.setNumber(box,k,v)
        field.setAsBackgroundMesh(box)
    m,volume=read(name,.87,"../.cache",focus)
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    x,y,z=m.p
    fixed=np.tile(abs(z-SEAT)<1e-6,(3,1))
    fixed[0]|=abs(x)<1e-6
    free=~fixed.T.ravel()
    backed=padded in ("back","rib","wide")
    lam,mu=lame_parameters(190000.,.30) if backed else lame_parameters(drop.E,drop.NU)
    K=asm(linear_elasticity(lam,mu),b).tocsr()
    if not backed:
        factor=splu(K[free][:,free].tocsc())
    ids=m.boundary_facets()
    nodes=m.facets[:,ids].T
    a,p,q=m.p.T[nodes].transpose(1,0,2)
    normal=np.cross(p-a,q-a)/2
    cen=m.p[:,m.t].mean(axis=1).T
    normal[np.sum(normal*(cen[m.f2t[0,ids]]-a),axis=1)>0]*=-1
    mid=(a+p+q)/3
    # Distribute load on the tangent patch. 0.05 mm is a trial seating
    # depth for geometry weighting only. Do not use a pointwise force.
    if backed:
        from scipy.sparse import diags
        from .landing_back import SEAT_RAD,BEARING_FACE
        use=(abs(mid[:,2]-BEARING_FACE)<1.e-5)&(np.hypot(*mid[:,:2].T)<SEAT_RAD)
        area=np.bincount(nodes.ravel(),np.repeat(use*abs(normal[:,2])/3,3),minlength=len(x))
        assert area.sum()>45
        seat=np.zeros(b.N)
        seat[2::3]=drop.E*area/(BEARING_FACE-13.71)
        # Unit lateral land compression. Keep the spring bilateral for
        # this preloaded case and report the required separating reaction.
        K=K+diags(seat)
        factor=splu(K[free][:,free].tocsc())
    for deg in ANGLES:
        angle=np.deg2rad(deg)
        n=np.array([0,np.cos(angle),np.sin(angle)])
        d=mid@n
        high=(m.p.T@n).max()
        depth=.45 if padded else .05
        weight=np.maximum(0,depth+d-high)*np.maximum(0,normal@n)
        if padded:
            # Include only surfaces backed by the bonded liner
            local=np.hypot(*mid[:,:2].T)
            weight[local<landing_pad.TOE]=0
        assert weight.sum()>0
        nodal=np.bincount(nodes.ravel(),np.repeat(weight,3),minlength=len(x))
        nodal/=2*nodal.sum()
        force=-np.outer(nodal,n).ravel()
        u=np.zeros(b.N)
        u[free]=(unilateral(factor,force[free],seat[free]) if allow_open
                 else factor.solve(force[free]))
        residual=K@u-force
        if allow_open:
            residual-=seat*u.clip(min=0)
        assert abs(residual[free]).max()<1e-7
        work=u@force*2
        g=b.interpolate(u).grad[:,:,:,0]
        sigma=mu*(g+g.swapaxes(0,1))+lam*np.eye(3)[:,:,None]*np.einsum("iik->k",g)
        vm=np.sqrt(1.5*((sigma-np.eye(3)[:,:,None]*np.einsum("iik->k",sigma)/3)**2).sum(axis=(0,1)))
        r=np.hypot(*cen[:,:2].T)
        separated=2*max(0,(seat*u).clip(min=0).sum()) if backed and not allow_open else 0.
        yield dict(side=side,h=h,tilt_deg=deg,tets=len(vm),reach_mm=high,opening_N_N=separated,
                   stiffness_N_mm=1/work,peak_MPa_N=vm.max(),root_MPa_N=vm[r<20].max(),
                   band_MPa_N=vm[r>24].max(),balance_N=abs(residual[free]).max())

def main(padded=False):
    if padded=="thin":
        from .landing_pad import select_thin
        select_thin()
    if padded=="rib":
        from .landing_pad import select_rib
        select_rib()
    if padded=="back":
        from .landing_back import select
        select()
    with (OUT/("rib.csv" if padded=="rib" else "back.csv" if padded=="back" else "thin.csv" if padded=="thin" else "padded.csv" if padded else "flange.csv")).open("w",newline="") as f:
        writer=None
        for h in (.52,.38,.285):
            for side in ("inside","outside"):
                for row in study(side,h,padded):
                    if writer is None:
                        writer=csv.DictWriter(f,fieldnames=row,lineterminator="\n")
                        writer.writeheader()
                    writer.writerow(row)
                    if row["tilt_deg"] in (0,15,45,90):print(row,flush=True)
                f.flush()

if __name__=="__main__":
    main()

def check_inboard():
    """Two additional meshes on the side governing trial 5."""
    from .landing_pad import select_rib
    select_rib()
    with (OUT/"inboard.csv").open("w",newline="") as f:
        writer=None
        for h in (.22,.17):
            for row in study("inside",h,"rib"):
                if writer is None:
                    writer=csv.DictWriter(f,fieldnames=row,lineterminator="\n")
                    writer.writeheader()
                writer.writerow(row)
                if row["tilt_deg"] in (65,90):print(row,flush=True)
            f.flush()

def open_face(h=.285,side="inside"):
    from .landing_pad import select_rib
    select_rib()
    with (OUT/f"open-{side}-{h}.csv").open("w",newline="") as f:
        writer=None
        for row in study(side,h,"rib",allow_open=True):
            if writer is None:
                writer=csv.DictWriter(f,fieldnames=row,lineterminator="\n")
                writer.writeheader()
            writer.writerow(row)
            print(side,h,row["tilt_deg"],row["peak_MPa_N"],row["balance_N"],flush=True)
            f.flush()
