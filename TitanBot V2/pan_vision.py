"""AN optical survey. Camera +X, robot left +Y, Z up. All distances in mm.

The angular screen uses real pad meshes and arena markers. The ray screen
checks first intersections on the installed triangulation. Neither simulates
the lens transfer function, reflected light, image processing or latency.
"""
import json
from itertools import product
from math import radians,tan
import numpy as np
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
from deck import FAB,OUT,table
from rig import base
from pan_route import rotation,point,tilt,ORIGIN,PITCH,PIVOT

PADS=("Jaws/D043","Jaws/D039")
ANGLES=(-7.92,-2.88,0.,4.41,11.7)
FIELDS=(50,54,62,75)
STEPS=range(-36,37)


def joint(v,side,degrees):
    pivot=np.array([116.,22.*side,0.])
    return (v-pivot)@rotation(side*degrees)+pivot


def target(i,eye):
    x,y,w,d,h=base.BLOCKS[i+4]
    p=np.array([x,y,h/2])*1000
    j=np.argmax(abs(p[:2]-eye[:2]))
    p[j]+=np.sign(eye[j]-p[j])*500*(w,d)[j]
    return p


def project(pts,eye,basis,hfov):
    q=(pts-eye)@basis
    depth=q[...,0]
    width=tan(radians(hfov/2))
    uv=.5-.5*q[...,1:]/np.array([width,.75*width])/np.maximum(depth[...,None],.001)
    return np.where((depth>0)[...,None],uv,np.nan)


def margin(uv):
    # Signed distance to the closest frame edge at 320x240.
    return np.min(np.minimum(uv,1-uv)*[320,240],axis=-1)


def triangles():
    buf=(FAB/"compact.bin").read_bytes()
    for n,g,c,nv,nt,lo,step,off,idx in json.loads((OUT/"af-model.json").read_bytes())["parts"]:
        # All lines to the pads lie above z=78 and ahead of the spindle.
        if lo[2]+step[2]*65535<78 or lo[0]+step[0]*65535<105:continue
        v=np.frombuffer(buf,"<u2",3*nv,off).reshape(-1,3)*step+lo
        t=np.frombuffer(buf,"<u2" if nv<65536 else "<u4",nt,idx).reshape(-1,3)
        yield n,v,t


def pad_samples(v,side):
    # One point at the center of every square mm of the inward contact face.
    a,b=v.min(0),v.max(0)
    assert np.allclose(b-a,[14,3,6])
    return np.array(list(product(np.arange(a[0]+.5,b[0]),[a[1] if side==1 else b[1]],
                                 np.arange(a[2]+.5,b[2]))))


def study(pads):
    corners=np.vstack([joint(v,side,j) for j in ANGLES for side,v in pads])
    rows=[]
    for hfov in FIELDS:
        for pitch in np.arange(0.,26.1,.5):
            # Keep the old camera as a measured-model control, separate from
            # the cantilever and pivot used for all proposed tilts.
            basis=tilt(pitch)
            eye=ORIGIN+basis@[11,0,13] if pitch else np.array([115.,0,123.7])
            edge=margin(project(corners,eye,basis,hfov))
            nav=[]
            for k,pan in ((0,0),(3,36)):
                o=point(eye,pan)
                nav.append(margin(project(target(k,o),o,rotation(pan)@basis,hfov)))
            rows.append([hfov,pitch,edge.min(),edge.max(),*nav,min(edge.min(),*nav)])
    table(OUT/"an-pitch.csv","hfov_deg pitch_deg pad_min_px pad_max_px front_px left_px worst_px".split(),rows)
    for field in FIELDS:
        print("best",max((r for r in rows if r[0]==field),key=lambda r:r[-1]),flush=True)


def field_of_view(model,pads):
    rows=[]
    # Preserve the arena comparison at the neutral CAD jaw position.
    corners=np.vstack([v for side,v in pads])
    for field in FIELDS:
        for angle in STEPS:
            eye=point(model["eye"],angle)
            basis=rotation(angle)@tilt(model["pitch"])
            edge=margin(project(corners,eye,basis,field))
            floor=eye[2]/tan(radians(model["pitch"])+np.arctan(.75*tan(radians(field/2))))
            for i in range(4):
                uv=project(target(i,eye),eye,basis,field)
                inside=np.isfinite(uv).all() and margin(uv)>=0
                rows.append([field,angle,i+1,int(inside),*(uv if np.isfinite(uv).all() else ("","")),
                             edge.min(),floor])
    table(OUT/"am-view.csv","hfov_deg pan_deg target center_in_frame u v pad_margin_px floor_projection_mm".split(),rows)


def locator(meshes,degrees):
    points,indices=[],[]
    offset=0
    for n,v,t in meshes:
        if n.startswith("Jaws/") or n in ("Base/MG90D_spline_1","Base/MG90D_spline_2"):
            v=joint(v,np.sign(v[:,1].mean()),degrees)
        points.append(v)
        indices.append(t.astype(np.int64)+offset)
        offset+=len(v)
    vertices=vtk.vtkPoints()
    vertices.SetData(numpy_to_vtk(np.vstack(points),deep=1))
    t=np.vstack(indices).ravel()
    faces=vtk.vtkCellArray()
    faces.SetData(numpy_to_vtkIdTypeArray(np.arange(0,len(t)+1,3,dtype=np.int64),deep=1),
                  numpy_to_vtkIdTypeArray(t,deep=1))
    obj=vtk.vtkPolyData()
    obj.SetPoints(vertices)
    obj.SetPolys(faces)
    index=vtk.vtkCellLocator()
    index.SetDataSet(obj)
    index.BuildLocator()
    return index


def sight(model,meshes,pads):
    # Camera at neutral pan, empty jaws. Bound harness clearance to every
    # ray by covering sampled jacket centerlines with overlapping balls.
    eye=np.array(model["eye"])
    assert np.allclose(model["forward"],tilt(PITCH)[:,0])
    cables=[]
    for wire in json.loads((OUT/"af-wires.json").read_bytes()):
        p=np.asarray(wire["points"])
        reach=wire["r"]+.5*np.linalg.norm(np.diff(p,axis=0),axis=1).max()+.01
        active=p[(p[:,0]>eye[0]-reach)&(p[:,2]>78.95-reach)]
        if len(active):cables.append(np.column_stack([active,np.full(len(active),reach)]))
    cables=np.vstack(cables)
    rows=[]
    t,sub,cid=vtk.reference(0.),vtk.reference(0),vtk.reference(0)
    hit,coord=[0.]*3,[0.]*3
    for jaw in ANGLES:
        mesh=locator(meshes,jaw)
        for side,v in pads:
            pts=joint(pad_samples(v,side),side,jaw)
            # Check that each segment lands on the pad, with no nearer hit.
            visible=[]
            for p in pts:
                d=p-eye
                u=np.clip((cables[:,:3]-eye)@d/(d@d),0,1)
                assert (np.linalg.norm(cables[:,:3]-eye-u[:,None]*d,axis=1)>cables[:,3]).all()
                found=mesh.IntersectWithLine(eye,p+.01*(p-eye),1.e-7,t,hit,coord,sub,cid)
                assert found
                visible.append(np.linalg.norm(np.subtract(hit,p))<.005)
            for hfov in FIELDS:
                for error in (-2,0,2):
                    uv=project(pts,eye,tilt(PITCH+error),hfov)
                    edge=margin(uv)
                    rows.append([hfov,error,jaw,"L" if side==1 else "R",len(pts),sum(visible),
                                 sum(edge>=0),sum(np.array(visible)&(edge>=0)),edge.min(),
                                 *project(pts.mean(0),eye,tilt(PITCH+error),hfov)])
    table(OUT/"an-sight.csv","hfov_deg aim_error_deg jaw_deg pad samples unobstructed in_frame seen min_px u v".split(),rows)
    print("nominal",[(r[2],r[7],round(r[8],2)) for r in rows if r[:2]==[62,0] and r[3]=="L"])


def focus(model,pads):
    """Thin lens sensitivity. Active array 1600x1200 at 2.2 um pitch.
    Nominal field at infinity. Fixed principal plane, vary image distance.
    """
    width=1600*.0022
    basis=tilt(model["pitch"])
    eye=np.array(model["eye"])
    points=np.vstack([joint(v,s,j) for s,v in pads for j in ANGLES])
    near=((points-eye)@basis[:,0]).min()
    front=(target(0,eye)-eye)@basis[:,0]
    origin=point(eye,36)
    left=(target(3,origin)-origin)@(rotation(36)@basis[:,0])
    best=2/(1/near+1/max(front,left))
    rows=[]
    for hfov in FIELDS:
        f=width/(2*tan(radians(hfov/2)))
        for stop,u in product((2.,2.4,2.8),(np.inf,60.,100.,best)):
            image=f/(1-f/u)
            field=np.degrees(2*np.arctan(width/(2*image)))
            # Disk diameter at a 320 px wide output, with no crop.
            def disk(z):
                return f/stop*image*abs(1/u-1/z)*320/width
            edges=[margin(project(points,eye,basis,field)).min(),
                   margin(project(target(0,eye),eye,basis,field)),
                   margin(project(target(3,origin),origin,rotation(36)@basis,field))]
            rows.append([hfov,stop,f,"infinity" if np.isinf(u) else u,image-f,field,
                         near,front,left,disk(near),disk(front),disk(left),min(edges)])
    table(OUT/"an-focus.csv",("hfov_deg f_number focal_mm focus_mm extension_mm actual_deg pad_depth_mm "
          "front_depth_mm left_depth_mm pad_disk_px front_disk_px left_disk_px min_frame_px").split(),rows)


def check():
    model=json.loads((OUT/"am-motion.json").read_bytes())
    meshes=list(triangles())
    pads=[(int(np.sign(v[:,1].mean())),v) for n,v,t in meshes if n in PADS]
    assert len(pads)==2
    study(pads)
    field_of_view(model,pads)
    sight(model,meshes,pads)
    focus(model,pads)


if __name__=="__main__":
    check()
