"""Comparative Y11/Y01 plate bending and local torsion. Units are N and mm."""
import json
from pathlib import Path
from tempfile import TemporaryDirectory

import cadquery as cq
import numpy as np

from .service_motion import STATIONS, FRAME_MOUNTS
from .viewer_release import FAB, HERE, keyset

E_MPA,NU=2400*6.894757,.25


def inputs():
    return keyset([HERE/"hatch_fea.py",HERE/"battery_cad.py",HERE/"service_motion.py",
                   HERE/"cad/Y01.step",HERE/"cad/Y11.step"])


def profile(body):
    face=max((f for f in body.Faces() if f.normalAt().z>.99),key=lambda f:f.Area())
    return face

def fe(body,points,meshsize,out,keel=False):
    import gmsh
    import skfem as sk
    from skfem.helpers import dd, ddot, trace
    import scipy.sparse.linalg as sla
    cq.exporters.export(profile(body),str(out/"outline.step"))
    gmsh.initialize()
    try:
        gmsh.option.setNumber("General.Terminal",0)
        gmsh.model.occ.importShapes(str(out/"outline.step"))
        gmsh.model.occ.synchronize()
        gmsh.option.setNumber("Mesh.MeshSizeMax",meshsize)
        gmsh.option.setNumber("Mesh.MeshSizeMin",meshsize*.45)
        gmsh.option.setNumber("Mesh.MinimumCirclePoints",22)
        gmsh.model.mesh.generate(2)
        ids,xyz,_=gmsh.model.mesh.getNodes()
        idx=np.zeros(int(ids.max())+1,dtype=int);idx[ids]=np.arange(len(ids))
        _,tri=gmsh.model.mesh.getElementsByType(2)
        m=sk.MeshTri(xyz.reshape(-1,3)[:,:2].T.copy(),idx[tri].reshape(-1,3).T.copy())
    finally:
        gmsh.finalize()
    b=sk.Basis(m,sk.ElementTriMorley(),intorder=4)
    # Isotropic surrogate, crosswise G10 modulus 2400 ksi. Free outer edge.
    E,nu,t=E_MPA,NU,3.
    D=E*t**3/(12*(1-nu**2))
    @sk.BilinearForm
    def stiffness(u,v,w):
        return D*((1-nu)*ddot(dd(u),dd(v))+nu*trace(dd(u))*trace(dd(v)))
    @sk.LinearForm
    def pressure(v,w):
        return v*((abs(w.x[0])<26.5)&(abs(w.x[1])<35))
    # Collect hole rim nodes and, on the keel, the two cut sections.
    def bolt(x,y):
        r=1.8 if keel and (x,y) in STATIONS else 1.75
        return np.where(abs(np.hypot(m.p[0]-x,m.p[1]-y)-r)<1e-4)[0]
    rings=[bolt(x,y) for x,y in points]
    assert min(map(len,rings))>=12
    if keel:
        rings.append(np.where(abs(abs(m.p[0])-55)<1e-5)[0])
    support=b.nodal_dofs[0,np.concatenate(rings)]
    K=sk.asm(stiffness,b)
    P=sk.asm(pressure,b) if not keel else np.zeros(b.N)
    if not keel:P*=10/P[b.nodal_dofs[0]].sum()
    # Couple only the average vertical displacement on each pair of bolt
    # hole rims. The individual rims are allowed to tilt, without friction.
    from scipy.sparse import csc_matrix, bmat
    tie=np.zeros((b.N,4))
    for i,r in enumerate(rings[:4]):tie[b.nodal_dofs[0,r],i]=1/len(r)
    fixed=b.nodal_dofs[0,rings[-1]] if keel else np.array([],int)
    free=np.setdiff1d(np.arange(b.N),fixed)
    B=csc_matrix(tie[free])
    lu=sla.splu(bmat([[K[free,:][:,free],B],[B.T,None]],format='csc'))
    base=np.zeros((b.N,5))
    if keel:
        edges=rings[-1]
        base[fixed,-1]=np.sign(m.p[0,edges])*m.p[1,edges]*.5
    base[free]=lu.solve(np.vstack((-(K@base)[free],np.eye(4,5))))[:-4]
    assert np.allclose(tie.T@base,np.eye(4,5))
    cond=base.T@(K@base)
    if keel:return cond,m.nelements
    u=lu.solve(np.r_[P,np.zeros(4)])[:b.N]
    assert abs((K@u-P)[support].sum()+10)<1e-4
    central=np.where((abs(m.p[0])<26.5)&(abs(m.p[1])<35))[0]
    flex=float(u[b.nodal_dofs[0,central]].max())
    baseplate=cq.importers.importStep(str(HERE/"cad/Y01.step")).val()
    region=baseplate.intersect(cq.Workplane().box(110,120,12).val())
    endK,keel_triangles=fe(region,points,meshsize,out,True)
    joint=cond+endK
    force=base.T@P
    bolt_drop=np.linalg.solve(joint[:-1,:-1],force[:-1])
    deformed=u+base[:,:-1]@bolt_drop
    def torque(a):
        # For end sections at equal and opposite angles (total twist 1 rad)
        return (a[-1,-1]-a[-1,:-1]@np.linalg.solve(a[:-1,:-1],a[:-1,-1]))/1000
    return dict(h=meshsize,hatch_triangles=m.nelements,keel_triangles=keel_triangles,peak_mm=flex,mean_mm=float(P@u/10),
                keel_Nm_rad=torque(endK),
                coupled_Nm_rad=torque(joint),coupled_peak_mm=float(deformed[b.nodal_dofs[0,central]].max()))


def study():
    from .battery_cad import plate,drill
    reference=drill(plate(54,93,-1.5,3),FRAME_MOUNTS)
    installed=cq.importers.importStep(str(HERE/"cad/Y11.step")).val()
    data=dict(inputs=inputs(),E_MPa=E_MPA,nu=NU,density_g_cm3=1.80,load_N=10,
              footprint_mm=[53,70],keel_span_mm=110,
              assumptions="Linear isotropic plates. Mean displacement ties only. No frame, clamping, friction or face contact.")
    with TemporaryDirectory() as temp:
        for label,body,centers in (("end_reference",reference,FRAME_MOUNTS),("side",installed,STATIONS)):
            assert body.isValid() and len(body.Solids())==1
            sample=data[label]=dict(mass_g=body.Volume()*.00180,mesh=[])
            for h in (2.2,1.45,.95):
                result=fe(body,centers,h,Path(temp))
                sample["mesh"].append(result)
                print(label,result,flush=True)
            prev,last=sample["mesh"][-2:]
            sample["relative_change"]={k:abs(prev[k]/last[k]-1) for k in ("coupled_Nm_rad","coupled_peak_mm")}
            assert max(sample["relative_change"].values())<.01
    old,new=[data[k]["mesh"][-1] for k in ("end_reference","side")]
    data["deflection_reduction_pct"]=100*(1-new["coupled_peak_mm"]/old["coupled_peak_mm"])
    data["stiffness_gain_pct"]=100*(new["coupled_Nm_rad"]/old["coupled_Nm_rad"]-1)
    (FAB/"hatch.json").write_text(json.dumps(data,indent=2)+"\n",encoding="utf8",newline="\n")


if __name__=="__main__":
    study()
