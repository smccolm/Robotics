"""Surface distances to the triangulated assembly in the neutral pose."""
from wire_grid import meshes,sample
from terminals import BASE
from pathlib import Path
import json
import numpy as np
from harness_check import table
from vtkmodules.vtkCommonCore import vtkPoints,reference
from vtkmodules.vtkCommonDataModel import vtkPolyData,vtkCellArray,vtkStaticCellLocator
from vtkmodules.util.numpy_support import numpy_to_vtk,numpy_to_vtkIdTypeArray


def index_mesh(select=lambda a: True, source=meshes):
    # One locator on the combined triangle set. Caps, leads, overlays and
    # contact regions are reviewed separately. This is a sampled screen.
    polys=[]; names=[]; counts=[]
    for name,p,a in source():
        if not select(a): continue
        names.append(name)
        counts.append(len(p)//3)
        polys.append(p)
    p=np.vstack(polys)
    pt=vtkPoints()
    pt.SetData(numpy_to_vtk(p,deep=True))
    parts=vtkPolyData()
    parts.SetPoints(pt)
    cells=vtkCellArray()
    cells.SetData(3,numpy_to_vtkIdTypeArray(np.arange(len(p),dtype=np.int64),deep=True))
    parts.SetPolys(cells)
    loc=vtkStaticCellLocator()
    loc.SetDataSet(parts)
    loc.BuildLocator()
    ends=np.cumsum(counts)
    print('indexed',ends[-1],flush=True)
    return loc,names,ends


def collisions(data, index=None):
    loc,names,ends=index or index_mesh()
    out=[]
    for w in data['wires']:
        near=[0.,0.,0.]
        cid,sid,d=reference(0),reference(0),reference(.0)
        coords=sample(w['points'][1:-1] if w['name']!='RF' else w['points'],.025)
        seen={}
        for b in data['parts']:
            dist=np.linalg.norm(np.maximum(np.abs(coords-b['at'])-np.array(b['size'])/2,0),axis=1)
            j=np.argmin(dist)
            seen[b['name']]=(float(dist[j])-w['width'],*coords[j])
        for i,x in enumerate(coords):
            loc.FindClosestPoint(x,near,cid,sid,d)
            name=names[np.searchsorted(ends,int(cid),side='right')]
            if name.startswith('UFL mast') and w['name']=='RF': continue
            g=float(d)**.5-w['width']
            if g<seen.get(name,(1e5,))[0]:
                seen[name]=(g,*x)
        for n,(g,x,y,z) in sorted(seen.items(),key=lambda q:q[1][0]):
            if g<1.0 or w['name']=='RF':
                out.append([w['name'],w['start'],w['end'],n,*np.round([g,x,y,z],4)])
    return out


if __name__=='__main__':
    rows=collisions(json.loads((BASE/'results/harness.json').read_text()))
    table(BASE/'results/jacket-clearance.csv',['wire','from','to','solid','surface_gap_mm','x','y','z'],rows)
    print('below 0.02 mm',len([r for r in rows if r[4]<.02]))
    for r in rows:
        if r[4]<.02: print(*r)
