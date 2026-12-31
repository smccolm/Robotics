"""Cantilever comparison on a sector of the imported rim. Units mm, N, MPa.
No pretension, friction or contact solution. Use to compare web shapes only.
"""
from hashlib import sha256
import json
import sys
import numpy as np
import cadquery as cq
from scipy.sparse.linalg import splu
from skfem import Basis, ElementVector, ElementTetP1, asm
from skfem.models.elasticity import lame_parameters, linear_elasticity
from mounted_fea import read
from deck import ROOT, FAB, OUT, table
from mecanum_cad import O,Y,Z,tube
from compact_post import SEAT


def sector(src,half,seat):
    # FR/RL, hand +1. Work on a radial slice through one full support.
    rim=cq.importers.importStep(str(src)).val()
    if half=="Inner":rim=rim.rotate(O,Y,180)
    # Align with roller. Replace the tapped portion with the thread major
    # envelope for meshing, leaving the post fillets and counterbore intact.
    if half=="Outer":
        hole=tube(1.325,14.27,seat+.04).val().rotate(O,Y,45).translate((0,24.8,0))
        rim=rim.cut(hole)
    rim=rim.rotate(O,Z,24.38)
    box=cq.Solid.makeBox(11.8,15,10,(-5.9,17.65,6))
    section=rim.intersect(box)
    assert section.isValid() and len(section.Solids())==1
    return section


def run(stem,h,display=None):
    m,volume=read(stem,h,"../.cache")
    b=Basis(m,ElementVector(ElementTetP1()),intorder=1)
    # Fixed cut on the back of the rim. Apply the full resultant on the
    # inboard annulus as a bounding lever arm, not at its sharp edges.
    x,y,z=m.p
    fixed=abs(y-17.65)<1.e-5
    free=np.ones(b.N,bool)
    free[b.nodal_dofs[:,fixed]]=False
    c,s=np.cos(np.radians(24.38)),np.sin(np.radians(24.38))
    w=(c*x+s*y+z)/np.sqrt(2)
    faces=m.facets[:,m.boundary_facets()]
    patch=faces[:,np.all(abs(w[faces]-13.98)<1.e-5,axis=0)]
    a,p,q=[m.p[:,i].T for i in patch]
    area=np.linalg.norm(np.cross(p-a,q-a),axis=1)/2
    assert 1.87<area.sum()<2.19 and fixed.sum()>30,(area.sum(),fixed.sum())
    # Global radial compression, lateral and rolling-direction bending.
    loads=10*np.array([[s,c,0],[-c,s,0],[0,0,1]])
    F=np.zeros((b.N,3))
    for nodes in patch:
        for k,d in enumerate(b.nodal_dofs):
            np.add.at(F,d[nodes],area[:,None]*loads[k]/(3*area.sum()))
    lam,mu=lame_parameters(1600.,.38)
    K=asm(linear_elasticity(lam,mu),b)
    u=np.zeros_like(F)
    u[free]=splu(K[free][:,free].tocsc()).solve(F[free])
    residual=np.max(abs((K@u)[b.nodal_dofs[:,fixed]].sum(axis=1)+loads))
    vol=b.dx.sum(axis=1)
    assert abs(vol.sum()/volume-1)<.025 and residual<1e-6
    # Restrict the stress statistic to the web and the fillet band.
    centroids=m.p[:,m.t].mean(axis=1)
    mask=(np.hypot(*centroids[:2])>18.40)&(centroids[1]<24.4)
    if display is not None:
        # The FE surface comes from the same volume mesh that was solved.
        # Interpolate stress for display only. Report raw element values.
        faces=m.facets[:,m.boundary_facets()].T.copy()
        a,j,k=m.p.T[faces].transpose(1,0,2)
        inside=centroids[:,m.f2t[0,m.boundary_facets()]].T
        flip=np.einsum("ij,ij->i",np.cross(j-a,k-a),inside-a)>0
        faces[flip]=faces[flip,::-1]
        used,index=np.unique(faces,return_inverse=True)
        display.update(points=m.p[:,used].T.round(5).ravel().tolist(),
                       faces=index.ravel().tolist(),origin=m.p[:,patch.ravel()].mean(axis=1).round(5).tolist(),
                       tets=len(vol),pitch=h)
        weights=np.bincount(m.t.ravel(),np.tile(vol,4))
    for i,direction in enumerate(("radial","tangent","lateral")):
        g=b.interpolate(u[:,i]).grad[:,:,:,0]
        eps=.5*(g+g.swapaxes(0,1))
        dev=2*mu*(eps-np.eye(3)[:,:,None]*np.einsum("iik->k",eps)/3)
        stress=np.sqrt(1.5*(dev**2).sum(axis=(0,1)))
        ix=np.where(mask)[0][np.argsort(stress[mask])]
        p99=stress[ix[np.searchsorted(vol[ix].cumsum(),.99*vol[ix].sum())]]
        if display is not None:
            values=np.bincount(m.t.ravel(),np.tile(vol*stress,4))[used]/weights[used]
            display[direction]=dict(level=values.round(4).tolist(),force=loads[:,i].tolist(),
                peak=round(float(stress[mask].max()),4),p99=round(float(p99),4),
                travel=round(float(u[:,i]@F[:,i]/10),6))
        yield [direction,h,len(x),len(vol),round(vol.sum(),4),10,round(u[:,i]@F[:,i]/10,6),
               round(stress[mask].max(),4),round(p99,4),float(residual)]


def study(half,previous=False):
    name="Rim-"+half+"-FR-RL.step"
    stem="post-"+("before-" if previous else "")+half
    src=ROOT/".cache"/("flat-"+name) if previous else FAB/name
    part=sector(src,half,16.8 if previous else SEAT)
    cq.exporters.export(part,str(ROOT/".cache"/(stem+".step")))
    rows=[]
    display=dict(source=src.name,sha256=sha256(src.read_bytes()).hexdigest())
    for h in (.65,.47,.34):
        rows.extend(run(stem,h,display if h==.34 and not previous else None))
        print(half,h,rows[-3:],flush=True)
    table(OUT/(stem+".csv"),"direction pitch_mm nodes tets volume_mm3 load_N travel_mm web_peak_MPa web_p99_MPa residual_N".split(),rows)
    if not previous:
        display["csv"]=sha256((OUT/(stem+".csv")).read_bytes()).hexdigest()
        (OUT/(stem+".json")).write_text(json.dumps(display,separators=(",",":"))+"\n",encoding="utf-8")



if __name__=="__main__":
    for half in sys.argv[1:] or ("Inner","Outer"):
        study(half.removeprefix("before-"),half.startswith("before-"))
