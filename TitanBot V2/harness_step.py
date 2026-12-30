"""Exchange geometry in the same frame as Titan-V2-I.step. No internal bus circuitry."""
import cadquery as cq
import numpy as np
from pathlib import Path
import hashlib
import json
from harness_check import SOURCE,BASE,matrix

def export():
    d=json.loads(SOURCE.read_bytes())
    ws=matrix(d)
    path=BASE/'fabrication/harness'
    path.mkdir(exist_ok=True)
    target=path/'Harness-K.step'
    top=cq.Assembly(name='K_Harness')
    count=0
    for k,w in ws.items():
        print(k,flush=True)
        points=w['points']
        if k!='RF':
            for i,(start,end) in enumerate((points[:2],points[-2:])):
                a,b=cq.Vector(*start),cq.Vector(*end)
                stem=cq.Solid.makeCylinder(w['core'],(b-a).Length,a,b-a)
                top.add(stem,name=f'{k}_tail_{i+1}',color=cq.Color('#b9c4cc'))
                count+=1
            points=points[1:-1]
        # Approximation used only by the exchange model. Exact control paths and
        # distances remain the polylines in harness.json.
        for tol,fr in [(.025,False),(.012,False),(.018,True),(.04,False),(.004,False)]:
            try:
                edge=cq.Edge.makeSplineApprox([cq.Vector(*t) for t in points],tol=tol,minDeg=2,maxDeg=6)
                cross=cq.Wire.makeCircle(w['width'],edge.startPoint(),edge.tangentAt(0))
                solid=cq.Solid.sweep(cross,[],cq.Wire.assembleEdges([edge]),makeSolid=True,isFrenet=fr)
                if solid.isValid() and len(solid.Solids())==1: break
            except Exception as error:
                print(k,tol,type(error).__name__,flush=True)
        else: raise ValueError(k)
        top.add(solid,name=k+'_'+w['net'],color=cq.Color(w['color']))
        count+=1
    for i,b in enumerate(d['parts']):
        stock=cq.Workplane('XY').box(*b['size']).translate(b['at'])
        top.add(stock,name=f"J_{i:02}_"+b['name'].replace(' ','_'),color=cq.Color(b['color']))
        count+=1
    top.export(str(target))
    item=cq.importers.importStep(str(target)).val()
    assert item.isValid() and len(item.Solids())==count
    meta=dict(source=hashlib.sha256(SOURCE.read_bytes()).hexdigest(),wires=len(ws),
              solids=count,step=hashlib.sha256(target.read_bytes()).hexdigest())
    (BASE/'results/harness-step.json').write_text(json.dumps(meta,indent=2)+'\n')
    print(meta)

if __name__=='__main__':export()
