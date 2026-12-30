"""Generate the routed review harness from terminal and splice definitions."""
import json, math
import numpy as np
from scipy import ndimage as ndi
from scipy.spatial import cKDTree
from terminals import BASE,design
from wire_grid import ORIGIN,STEP,Routing,sample,FIELD,raster


def anchor(p):
    q=np.array(p['point'])
    return np.array([q,q+np.array(p['axis'])*p['exit']])


def smooth(p,router,r):
    q=sample(p,.60)
    # Relax the centreline with fixed terminal exits. Attenuate the Laplacian
    # when a step would move the jacket closer to another circuit or obstacle.
    for i in range(80):
        target=.5*q[1:-1]+.25*(q[2:]+q[:-2])
        pts=((target-ORIGIN)/STEP).T
        gap=np.minimum(ndi.map_coordinates(router.room,pts,order=1,mode='nearest')-.20,
                       ndi.map_coordinates(router.busy,pts,order=1,mode='nearest'))-r
        keep=gap>.09
        q[1:-1][keep]=target[keep]
    return q


def write():
    pins,parts,links,joins=design()
    raster()
    robot=Routing(parts)
    print('assembly raster ready',flush=True)
    rf=next(w for w in json.loads((BASE/'results/loom.json').read_text()) if w['name']=='RF')
    rf.update(start='S3.UFL',end='ANT.RPSMA',net='RF',group='radio',awg=0,core=rf['width'])
    robot.reserve(sample(rf['points']),rf['width'])
    wires=[rf]
    for w in links:
        for n in [w['start'],w['end']]:
            robot.reserve(sample(anchor(pins[n])),w['width']+.08)
    errors=[]
    for w in sorted(links,key=lambda k:(k['awg'],k['name'])):
        u,v=[anchor(pins[w[k]]) for k in ('start','end')]
        r=w['width']
        try:
            path=robot.connect(u[1],v[1],r)
        except ValueError as e:
            errors.append((w['name'],w['start'],w['end'],str(e)))
            print('unrouted',*errors[-1],flush=True)
            continue
        q=smooth(np.vstack((u[1],path,v[1])),robot,r)
        body=np.vstack((u[0],q,v[0]))
        robot.reserve(sample(body),r+.14)
        w.update(points=body.round(4).tolist(),individual=True,conductors=1)
        wires.append(w)
        if len(wires)%20==0: print(len(wires),flush=True)
    print('routed',len(wires),'unrouted',len(errors),flush=True)
    data=dict(terminals=pins,parts=parts,bonds=joins,wires=wires)
    output=BASE/('.cache/partial.json' if errors else '.cache/raw-harness.json')
    output.write_text(json.dumps(data,separators=(',',':'))+'\n')
    assert not errors,errors


if __name__=='__main__':
    write()
