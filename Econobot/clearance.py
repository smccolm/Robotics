"""Checks on the same triangle soup used by the two renderers."""
import math
import numpy as np
from scipy.spatial import cKDTree
from design import *
import vtk
from vtk.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray

def readmesh():
    scene=json.loads((OUT/'scene.json').read_bytes())
    raw=np.fromfile(OUT/'geometry.bin',dtype='<f4')
    for p in scene['parts']:
        start,n,*_=scene['meshes'][p['mesh']]
        yield p,raw[start//4:start//4+n].reshape(-1,3)@np.array(p['rot']).reshape(3,3).T+p['p']

def surface(v):
    points=vtk.vtkPoints()
    points.SetData(numpy_to_vtk(np.ascontiguousarray(v),deep=True))
    faces=vtk.vtkCellArray()
    cells=np.column_stack((np.full(len(v)//3,3),np.arange(len(v)).reshape(-1,3)))
    faces.SetCells(len(v)//3,numpy_to_vtkIdTypeArray(cells.astype(np.int64).ravel(),deep=True))
    data=vtk.vtkPolyData();data.SetPoints(points);data.SetPolys(faces)
    finder=vtk.vtkStaticCellLocator();finder.SetDataSet(data);finder.BuildLocator()
    pt=[0.,0.,0.]
    ix=vtk.reference(0);sub=vtk.reference(0);d2=vtk.reference(0.)
    def query(xyz):
        finder.FindClosestPoint(xyz,pt,ix,sub,d2)
        return math.sqrt(d2.get()),ix.get()
    return query

def inspect():
    wires=json.loads((OUT/'leads.json').read_bytes())
    harness={w['id'] for w in wires}
    fixed=[];names=[];ix=[]; cloud=[]; structure=[]; nodes=[]
    spun=[];stationary=[];hatch=[];battery=[];clamp=[]
    for p,v in readmesh():
        cloud.append((v.min(0),v.max(0)))
        tag=p['node'];name=p['name']
        if p['mesh'] in harness:continue
        if tag.startswith(('wheel','cap','hub')):
            if p.get('station')=='FL':spun.append(v)
            continue
        if tag.startswith('door'):hatch.append(v)
        if tag.startswith(('tray','cell')):battery.append(v)
        if tag.startswith('clamp'):clamp.append(v)
        if not p['mesh'].startswith(('ink','bare')):
            fixed.append(v);names.append(name);ix.append(len(v)//3);nodes.append(p)
            if tag in ('fixed','door','doorScrew','boardScrew') or tag.startswith(('motor','clamp')):
                structure.append(v)
    bounds=np.cumsum(ix)
    near=surface(np.vstack(fixed))
    physical=surface(np.vstack(structure))
    gaps=[];allw=[];wi=[];struct=[];mates=0
    for w in wires:
        points=np.array(w['path'])
        dense=np.stack([points[:-1]+w0*(points[1:]-points[:-1]) for w0 in (0,.25,.5,.75)],axis=1)
        dense=np.vstack([dense.reshape(-1,3),points[-1:]])
        allw.append(dense);wi.extend([w['id']]*len(dense))
        for xyz in dense:
            pin=w['id']
            head=np.linalg.norm(xyz-points[0]); tail=np.linalg.norm(xyz-points[-1])
            # Only the rendered stripped section may enter its own cage.
            stripped=w['dest'].startswith(('M','VIN')) and tail<3.6
            radius=(.247 if w['station']=='BAT' else .16) if stripped else w['r']
            struct.append((physical(xyz)[0]-radius,pin,xyz.tolist()))
            d,j=near(xyz)
            part=nodes[np.searchsorted(bounds,j,side='right')]
            name=part['name']
            # Record and exclude intentional engagement only in its mating zone.
            # A separate locator checks the frame and screws even in those zones.
            join=(part.get('circuit')==pin and
                  (pin=='B1' and 30<=xyz[2]<=50 or pin in ('C1','C2','C3') and abs(xyz[0]-(40.5 if pin=='C1' else 9))<8))
            join|=name in ('Clamp','Screw terminal','Pressure plate','Terminal liner') and stripped
            join|=name in ('Cable boot',) and w['station']=='BAT' and head<3
            join|=name.startswith('HY') and w['station']=='CAM' and head<2
            join|=name.startswith(('JST SH-6','SH ferrule','SH pin')) and head<2.45 and part.get('station')==w['station']
            join|=name in ('M20 socket','Crimp conductor','Crimp') and (tail<1.15)
            if join:
                mates+=1
                continue
            gaps.append((d-radius,pin,name,xyz.tolist()))
    worst={}
    for d,w,n,v in sorted(gaps):
        if d<.25:worst.setdefault(w+' vs '+n,[round(d,3),[round(x,1) for x in v]])
    wheel=np.vstack(spun)-[53,CONFIG['track'],24]
    r=np.linalg.norm(wheel[:,[0,2]],axis=1)
    # Reserve a full 48 mm rolling envelope over the entire published tread width.
    def clearance(v,sweep=False):
        xyz=np.vstack(v)
        x=np.abs(xyz[:,0])-53
        z=xyz[:,2]-24
        if sweep:z=np.minimum(z,0)
        dr=np.maximum(0,np.hypot(x,z)-max(r))
        dy=np.maximum(0,np.abs(np.abs(xyz[:,1])-CONFIG['track'])-12.75)
        return np.hypot(dr,dy)
    d=clearance(allw)-np.array([w['r'] for w,v in zip(wires,allw) for _ in v])
    print('Wire clashes',worst,flush=True)
    extent=np.max(np.asarray(cloud)[:,1],axis=0)-np.min(np.asarray(cloud)[:,0],axis=0)
    data=dict(length=2*(CONFIG['axle']+max(r)),radius=float(max(r)),leadToTread=float(min(d)),nearest=wi[int(np.argmin(d))],
        doorToTread=float(min(clearance(hatch,True))),packToTread=float(min(clearance(battery,True))),
        leadToSolid=float(min(gaps)[0]),close=worst,checks=len(gaps),matingSamples=mates,
        frameChecks=len(struct),frameMinimum=min(struct),closest=min(gaps),
        width=2*(CONFIG['track']+float(wheel[:,1].max())),height=float(extent[2]))
    save(OUT/'clearance.json',data);print({k:v for k,v in data.items() if k!='close'})
if __name__=='__main__':inspect()
